"""CLI do pipeline PFL: `python -m pfl <comando>` (plan.md E11).

Comandos deste bloco:
- `collect` (T-16): coleta idempotente das fontes para a data D em `raw/`.
- `storage-check` (T-17): diagnóstico do RustFS num prefixo de teste.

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
import sys
import time
import uuid
from collections.abc import Callable, Sequence
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, TextIO

from pfl.collectors import SourceUrls, build_targets, collect_target
from pfl.config import ConfigError, Settings, load_settings
from pfl.http import HttpClient, UrllibHttpClient
from pfl.raw_layout import RawLayout, RunManifest, Source, TargetOutcome, collection_date
from pfl.raw_writer import RawWriter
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
    return run_storage_check(args, settings, client_factory=client_factory, out=out)
