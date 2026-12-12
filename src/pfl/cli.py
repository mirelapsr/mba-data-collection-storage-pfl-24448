"""CLI do pipeline PFL: `python -m pfl <comando>` (plan.md E11).

Comandos deste bloco:
- `collect` (T-16): coleta idempotente das fontes para a data D em `raw/`.
- `storage-check` (T-17): diagnóstico do RustFS num prefixo de teste.
- `daily` (T-18): o `collect` de todas as fontes com trava e log local em `.pfl/`, para o
  Agendador de Tarefas. Saída 4 = outra execução diária em andamento.
- `schedule-command` (T-18): imprime, sem executar, o comando que registra a tarefa
  diária das 18:00 no Agendador de Tarefas do Windows.
- `rebuild-silver` (T-22): reconstrói toda a `silver/` a partir de `raw/` (só leitura),
  sem rede às fontes. Exige `--read-remote` para ler o RustFS; com `--allow-remote-write`
  também publica sob `silver/` com PUT condicional.

Trava de segurança: sem `--allow-remote-write`, nenhum comando acessa a rede nem o
armazenamento; `collect` só mostra o plano (chaves e fontes configuradas).

Códigos de saída de `collect`:
  0 = gravou pelo menos um objeto novo e nada falhou (ou plano em modo dry-run);
  3 = tudo já estava coletado em D (nada gravado, nada falhou);
  1 = pelo menos um alvo falhou (lacuna candidata de D, RF-19);
  2 = erro de configuração ou de uso.
A configuração nunca é impressa; mensagens de erro não contêm valores (T-09).
"""

from __future__ import annotations

import argparse
import shutil
import sys
import time
import uuid
from collections.abc import Callable, Sequence
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, TextIO

from pfl.collectors import SourceUrls, build_targets, collect_target
from pfl.config import ConfigError, Settings, load_settings
from pfl.gold import GoldError, current_silver_dir, load_silver
from pfl.gold_io import DEFAULT_GOLD_DIR, build_gold
from pfl.gold_io import write_local as write_gold_local
from pfl.gold_turma import (
    CONTRACT_KEY,
    DEFAULT_EXPORT_DIR,
    ContratoError,
    PublicacaoError,
    arquivo_oficial,
    exportar,
    publicar,
    validar_arquivo,
)
from pfl.http import HttpClient, UrllibHttpClient
from pfl.raw_layout import RawLayout, RunManifest, Source, TargetOutcome, collection_date
from pfl.raw_writer import RawWriter
from pfl.scheduler import (
    DEFAULT_STATE_DIR,
    local_offset_warning,
    register_task_command,
    run_daily,
    verify_task_command,
)
from pfl.silver_io import (
    DEFAULT_OUT_DIR,
    S3RawSource,
    SilverPublisher,
    SilverWriteError,
    rebuild_silver,
)
from pfl.sources import TCGCSV_MIN_INTERVAL_SECONDS
from pfl.storage import make_s3_client, storage_check

EXIT_OK = 0
EXIT_FAILURE = 1
EXIT_USAGE = 2
EXIT_ALREADY_COLLECTED = 3

DEFAULT_MANIFEST_DIR = Path(".pfl/manifests")


def _parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("use o formato AAAA-MM-DD") from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m pfl")
    sub = parser.add_subparsers(dest="command", required=True)

    collect = sub.add_parser("collect", help="coleta idempotente em raw/ para a data D")
    collect.add_argument("--date", type=_parse_date, help="data D (padrão: hoje no fuso L13)")
    collect.add_argument("--source", choices=["all", *[s.value for s in Source]], default="all")
    collect.add_argument(
        "--allow-remote-write",
        action="store_true",
        help="autoriza rede às fontes e escrita no RustFS (sem ele: só o plano)",
    )
    collect.add_argument("--manifest-dir", type=Path, default=DEFAULT_MANIFEST_DIR)

    check = sub.add_parser("storage-check", help="diagnóstico do RustFS (T-17)")
    check.add_argument("--test-prefix", required=True, help="prefixo de teste autorizado")
    check.add_argument("--allow-remote-write", action="store_true")

    daily = sub.add_parser("daily", help="coleta diária agendada: collect com trava e log")
    daily.add_argument(
        "--allow-remote-write",
        action="store_true",
        help="autoriza rede e escrita no RustFS (sem ele: registra só o plano)",
    )
    daily.add_argument("--state-dir", type=Path, default=DEFAULT_STATE_DIR)

    sub.add_parser(
        "schedule-command",
        help="imprime (sem executar) o comando de registro da tarefa diária das 18:00",
    )

    silver = sub.add_parser("rebuild-silver", help="reconstrói a silver a partir de raw/")
    silver.add_argument(
        "--read-remote",
        action="store_true",
        help="autoriza ler raw/ do RustFS (somente leitura)",
    )
    silver.add_argument(
        "--allow-remote-write",
        action="store_true",
        help="também publica o build sob silver/ no RustFS (PUT condicional)",
    )
    silver.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)

    gold = sub.add_parser(
        "build-gold", help="monta a gold e as carteiras a partir da silver local (sem rede)"
    )
    gold.add_argument("--silver-dir", type=Path, default=DEFAULT_OUT_DIR)
    gold.add_argument("--out-dir", type=Path, default=DEFAULT_GOLD_DIR)
    gold.add_argument("--repo-root", type=Path, default=Path("."), help="onde ficam os ADRs")
    gold.add_argument("--d0", type=_parse_date, help="D0 (padrão: 1ª data com preços, P07)")
    gold.add_argument("--dn", type=_parse_date, help="DN (padrão: última data com preços)")

    turma = sub.add_parser(
        "export-gold-turma",
        help="gera e valida localmente o contrato gold_turma/carteira (não publica)",
    )
    turma.add_argument("--gold-dir", type=Path, default=DEFAULT_GOLD_DIR)
    turma.add_argument("--out-dir", type=Path, default=DEFAULT_EXPORT_DIR)

    pub = sub.add_parser(
        "publish-gold-turma",
        help="publica no RustFS o contrato gold_turma/carteira já exportado (só essa chave)",
    )
    pub.add_argument(
        "--allow-remote-write",
        action="store_true",
        help="autoriza a escrita no RustFS (sem ele: só valida e mostra o plano)",
    )
    pub.add_argument("--export-dir", type=Path, default=DEFAULT_EXPORT_DIR)
    return parser


def _layout(settings: Settings) -> RawLayout:
    return RawLayout(
        group_id=settings.tcg_group_id,
        raw_prefix=settings.raw_prefix,
        bcb_include_group_id=settings.bcb_prefix_include_group_id,
    )


def _urls(settings: Settings) -> SourceUrls:
    return SourceUrls(
        tcgcsv_products=settings.tcgcsv_products_url_template,
        tcgcsv_prices=settings.tcgcsv_prices_url_template,
        ptax=settings.ptax_url_template,
        cdi=settings.cdi_url_template,
        ptax_window_days=settings.ptax_window_days,
        cdi_window_days=settings.cdi_window_days,
    )


def _exit_code(outcomes: list[TargetOutcome]) -> int:
    statuses = {o.status for o in outcomes}
    if "failed" in statuses:
        return EXIT_FAILURE
    if statuses == {"already_exists"}:
        return EXIT_ALREADY_COLLECTED
    return EXIT_OK


def _write_manifest(manifest: RunManifest, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{manifest.collection_date}_{manifest.run_id}.json"
    path.write_text(manifest.to_json(), encoding="utf-8")
    return path


def run_collect(
    args: argparse.Namespace,
    settings: Settings,
    *,
    client_factory: Callable[[Settings], Any],
    http: HttpClient,
    clock: Callable[[], datetime],
    out: TextIO,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    started = clock()
    d = args.date or collection_date(started, settings.collection_utc_offset_hours)
    sources = list(Source) if args.source == "all" else [Source(args.source)]
    layout = _layout(settings)
    targets = build_targets(sources, d, layout, _urls(settings))
    run_id = f"{started.strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
    manifest = RunManifest(
        run_id=run_id,
        collection_date=d.isoformat(),
        started_at_utc=started.isoformat(timespec="seconds"),
        mode="write" if args.allow_remote_write else "dry-run",
        raw_prefix=layout.raw_prefix,
    )

    if not args.allow_remote_write:
        for t in targets:
            status = "planned" if t.url else "failed"
            manifest.outcomes.append(
                TargetOutcome(t.source.value, t.dataset, t.key, status, error=t.config_error)
            )
        print(f"[dry-run] D={d.isoformat()}: nada foi acessado nem gravado.", file=out)
        for o in manifest.outcomes:
            print(f"  {o.status:8} {o.key}" + (f"  ({o.error})" if o.error else ""), file=out)
        print("Use --allow-remote-write (com autorização) para coletar.", file=out)
        return EXIT_OK if all(t.url for t in targets) else EXIT_USAGE

    writer = RawWriter(
        client_factory(settings), settings.rustfs_bucket, raw_prefix=layout.raw_prefix
    )
    for index, target in enumerate(targets):
        if index:
            sleep(TCGCSV_MIN_INTERVAL_SECONDS)  # regras de uso das fontes (RNF-13)
        outcome = collect_target(
            target,
            http=http,
            writer=writer,
            collection_date=d,
            user_agent=settings.tcgcsv_user_agent,
            timeout=settings.http_timeout_seconds,
            run_id=run_id,
            group_id=settings.tcg_group_id,
            clock=clock,
        )
        manifest.outcomes.append(outcome)
        line = f"  {outcome.status:14} {outcome.key}"
        if outcome.same_content is False:
            line += "  (conteúdo diferente do já gravado; original mantido)"
        if outcome.error:
            line += f"  ({outcome.error})"
        print(line, file=out)

    manifest.finished_at_utc = clock().isoformat(timespec="seconds")
    path = _write_manifest(manifest, args.manifest_dir)
    code = _exit_code(manifest.outcomes)
    print(f"D={d.isoformat()} resumo={manifest.counts()} manifesto={path} saída={code}", file=out)
    return code


def run_storage_check(
    args: argparse.Namespace,
    settings: Settings,
    *,
    client_factory: Callable[[Settings], Any],
    out: TextIO,
) -> int:
    if not args.allow_remote_write:
        print("storage-check grava no prefixo de teste: exige --allow-remote-write.", file=out)
        return EXIT_USAGE
    try:
        report = storage_check(
            client_factory(settings), settings.rustfs_bucket, args.test_prefix, settings.raw_prefix
        )
    except ValueError as exc:
        print(f"erro: {exc}", file=out)
        return EXIT_USAGE
    for line in report.lines():
        print(line, file=out)
    ok = report.connection_ok and report.write_ok and report.metadata_ok and not report.errors
    return EXIT_OK if ok else EXIT_FAILURE


def run_rebuild_silver(
    args: argparse.Namespace,
    settings: Settings,
    *,
    client_factory: Callable[[Settings], Any],
    out: TextIO,
    perf_counter: Callable[[], float] = time.perf_counter,
) -> int:
    if not (args.read_remote or args.allow_remote_write):
        print(
            "rebuild-silver lê raw/ do RustFS: use --read-remote (somente leitura) ou "
            "--allow-remote-write (também publica a silver).",
            file=out,
        )
        return EXIT_USAGE
    started = perf_counter()
    layout = _layout(settings)
    client = client_factory(settings)
    objects = S3RawSource(client, settings.rustfs_bucket, layout).objects()
    publisher = SilverPublisher(client, settings.rustfs_bucket) if args.allow_remote_write else None
    try:
        report = rebuild_silver(objects, layout=layout, out_dir=args.out_dir, publisher=publisher)
    except SilverWriteError as exc:
        print(f"erro: {exc}", file=out)
        return EXIT_FAILURE
    elapsed = perf_counter() - started
    result = report.result
    print(f"build={result.build_id} objetos_brutos={len(result.inputs)}", file=out)
    print(f"  tabelas (padrão da turma): {report.rows()}", file=out)
    partitions = sum(1 for key in report.files if "/data=" in key)
    print(f"  arquivos: {len(report.files)} (preco_diario: {partitions} partições)", file=out)
    print(f"  lacunas por tipo: {result.lacunas_por_tipo()}", file=out)
    print(f"  local: {report.local.path} ({report.local.status})", file=out)
    if report.published is None:
        print("  RustFS: não publicado (sem --allow-remote-write)", file=out)
    else:
        print(
            f"  RustFS: {len(report.published.created)} criados, "
            f"{len(report.published.unchanged)} inalterados, "
            f"{len(report.published.replaced)} substituídos (If-Match)",
            file=out,
        )
    print(f"  tempo: {elapsed:.2f} s", file=out)
    return EXIT_OK


def run_build_gold(args: argparse.Namespace, settings: Settings, *, out: TextIO) -> int:
    started = time.perf_counter()
    try:
        silver = load_silver(current_silver_dir(args.silver_dir))
        result = build_gold(
            silver,
            taxa_venda=settings.sale_fee_rate,
            repo_root=args.repo_root,
            d0=args.d0,
            dn=args.dn,
        )
        path = write_gold_local(result, args.out_dir)
    except GoldError as exc:
        print(f"erro: {exc}", file=out)
        return EXIT_FAILURE
    sim = result.simulacao
    print(f"gold local em {path} (D0={sim.d0}, DN={sim.dn})", file=out)
    print(f"  tabelas: {result.counts()}", file=out)
    final = {
        (r["carteira"], r["taxa_venda"]): r["valor_brl"] for r in sim.diario if r["data"] == sim.dn
    }
    for aloc in sim.alocacoes:
        valores = ", ".join(
            f"taxa {taxa}: R$ {valor:.2f}"
            for (carteira, taxa), valor in final.items()
            if carteira == aloc.carteira
        )
        print(
            f"  {aloc.carteira}: {aloc.status}; caixa D0 R$ {aloc.caixa_inicial:.2f}; "
            f"fallback={aloc.fallback_usado}; DN {valores or '-'}",
            file=out,
        )
    print(f"  tempo: {time.perf_counter() - started:.2f} s", file=out)
    return EXIT_OK


def run_export_gold_turma(args: argparse.Namespace, *, out: TextIO) -> int:
    try:
        exp = exportar(args.gold_dir, args.out_dir)
    except ContratoError as exc:
        print(f"erro: {exc}", file=out)
        return EXIT_FAILURE
    print(f"contrato válido: {exp.linhas} linhas, D0={exp.d0}, DN={exp.dn}", file=out)
    print(f"  oficial (taxa_venda 0.15): {exp.oficial}", file=out)
    print(f"  sensibilidade (taxa_venda 0.0, só local): {exp.sensibilidade}", file=out)
    print(
        f"  RustFS: não publicado; a chave {CONTRACT_KEY} exige gate e autorização explícita",
        file=out,
    )
    return EXIT_OK


def run_publish_gold_turma(
    args: argparse.Namespace,
    settings: Settings,
    *,
    client_factory: Callable[[Settings], Any],
    out: TextIO,
) -> int:
    try:
        table = validar_arquivo(arquivo_oficial(args.export_dir))
    except ContratoError as exc:
        print(f"erro: {exc}", file=out)
        return EXIT_FAILURE
    datas = table.column("data").to_pylist()
    print(f"contrato válido: {table.num_rows} linhas, D0={min(datas)}, DN={max(datas)}", file=out)
    if not args.allow_remote_write:
        print(f"  plano: publicar {CONTRACT_KEY} (use --allow-remote-write para gravar)", file=out)
        return EXIT_USAGE
    try:
        pub = publicar(client_factory(settings), settings.rustfs_bucket, args.export_dir)
    except (ContratoError, PublicacaoError) as exc:
        print(f"erro: {exc}", file=out)
        return EXIT_FAILURE
    print(f"  RustFS: {pub.key} {pub.status} (sha256 {pub.sha256[:12]}…)", file=out)
    return EXIT_OK


def run_schedule_command(
    out: TextIO,
    *,
    repo_dir: Path | None = None,
    uv_executable: str | None = None,
    local_offset: Any = None,
) -> int:
    repo_dir = (repo_dir or Path.cwd()).resolve()
    uv_executable = uv_executable or shutil.which("uv")
    if not uv_executable:
        print("uv não encontrado no PATH; instale o uv ou informe o caminho.", file=out)
        return EXIT_USAGE
    if local_offset is None:
        local_offset = datetime.now().astimezone().utcoffset()
    print("# Registro da coleta diária (T-18). NÃO foi executado: revise e rode no", file=out)
    print("# PowerShell da aluna, a partir de qualquer pasta.", file=out)
    warning = local_offset_warning(local_offset)
    if warning:
        print(f"# {warning}", file=out)
    print(register_task_command(repo_dir, uv_executable), file=out)
    print("# Conferência (só leitura):", file=out)
    print(verify_task_command(), file=out)
    return EXIT_OK


def main(
    argv: Sequence[str] | None = None,
    *,
    settings_loader: Callable[[], Settings] = load_settings,
    client_factory: Callable[[Settings], Any] = make_s3_client,
    http: HttpClient | None = None,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    out: TextIO | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    out = out or sys.stdout
    args = build_parser().parse_args(argv)
    if args.command == "schedule-command":
        return run_schedule_command(out)
    if args.command == "export-gold-turma":
        return run_export_gold_turma(args, out=out)  # só local: não precisa de configuração
    if args.command == "daily":
        collect_args = argparse.Namespace(
            date=None,
            source="all",
            allow_remote_write=args.allow_remote_write,
            manifest_dir=args.state_dir / "manifests",
        )

        def collect(stream: TextIO) -> int:
            try:
                settings = settings_loader()
            except ConfigError as exc:
                print(str(exc), file=stream)
                return EXIT_USAGE
            return run_collect(
                collect_args,
                settings,
                client_factory=client_factory,
                http=http or UrllibHttpClient(),
                clock=clock,
                out=stream,
                sleep=sleep,
            )

        return run_daily(collect, state_dir=args.state_dir, clock=clock, out=out)

    try:
        settings = settings_loader()
    except ConfigError as exc:
        print(str(exc), file=out)
        return EXIT_USAGE

    if args.command == "collect":
        return run_collect(
            args,
            settings,
            client_factory=client_factory,
            http=http or UrllibHttpClient(),
            clock=clock,
            out=out,
            sleep=sleep,
        )
    if args.command == "rebuild-silver":
        return run_rebuild_silver(args, settings, client_factory=client_factory, out=out)
    if args.command == "build-gold":
        return run_build_gold(args, settings, out=out)
    if args.command == "publish-gold-turma":
        return run_publish_gold_turma(args, settings, client_factory=client_factory, out=out)
    return run_storage_check(args, settings, client_factory=client_factory, out=out)
