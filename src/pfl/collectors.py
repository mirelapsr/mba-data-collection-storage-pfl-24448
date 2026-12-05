"""Coletores TCGCSV (produtos e preços), PTAX e CDI (T-13, T-14, T-15).

Atende RF-01 a RF-03 e RNF-13; plan.md §4.2 (regras de gravação 1 a 5).

Regras:
1. Se a chave de D já existe em `raw/`, a fonte **não** é chamada ("já coletado").
2. A resposta é baixada inteira, precisa ser JSON válido e ter o envelope confirmado na
   T-12 (`validate_envelope`) **antes** de qualquer escrita. Os registros não são
   interpretados: o bruto é gravado como recebido, inclusive sem boletim (CA-02.2).
3. Erro HTTP, corpo vazio ou inválido: nada é gravado e o alvo fica como `failed`.
4. A gravação usa o `RawWriter` (T-10) com os metadados da T-11.

Os endereços das fontes são modelos configuráveis; os padrões confirmados na T-12,
com a origem citada, ficam em `pfl.sources` e em docs/fontes.md.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from string import Formatter

from pfl.http import HttpClient
from pfl.raw_layout import (
    SOURCE_DATASETS,
    RawLayout,
    Source,
    TargetOutcome,
    collection_metadata,
)
from pfl.raw_writer import RawWriter, WriteStatus

# Placeholders aceitos nos modelos de URL. Os formatos de data cobrem as convenções
# possíveis das fontes sem assumir qual delas cada fonte usa (L3).
TEMPLATE_PLACEHOLDERS = frozenset(
    {
        "group_id",
        "date_iso",  # AAAA-MM-DD (data D)
        "start_iso",
        "end_iso",  # janela: início e fim em AAAA-MM-DD
        "start_br",
        "end_br",  # DD/MM/AAAA
        "start_us",
        "end_us",  # MM-DD-AAAA
    }
)


class SourceConfigError(ValueError):
    """Modelo de URL ausente ou com placeholder desconhecido."""


@dataclass(frozen=True)
class SourceUrls:
    tcgcsv_products: str | None = None
    tcgcsv_prices: str | None = None
    ptax: str | None = None
    cdi: str | None = None
    ptax_window_days: int = 7
    cdi_window_days: int = 7

    def template(self, source: Source, dataset: str) -> tuple[str, str | None, int]:
        """Devolve (nome da variável, modelo, janela em dias)."""
        if source is Source.TCGPLAYER:
            if dataset == "products":
                return "TCGCSV_PRODUCTS_URL_TEMPLATE", self.tcgcsv_products, 1
            return "TCGCSV_PRICES_URL_TEMPLATE", self.tcgcsv_prices, 1
        if source is Source.PTAX:
            return "PTAX_URL_TEMPLATE", self.ptax, self.ptax_window_days
        return "CDI_URL_TEMPLATE", self.cdi, self.cdi_window_days


def validate_template(env_name: str, template: str | None) -> str:
    if template is None:
        raise SourceConfigError(f"{env_name} não configurado (lacuna L3; ver T-12)")
    names = {name for _, name, _, _ in Formatter().parse(template) if name is not None}
    unknown = names - TEMPLATE_PLACEHOLDERS
    if unknown or "" in names:
        raise SourceConfigError(f"{env_name}: placeholder desconhecido {sorted(unknown)}")
    return template


def render_url(template: str, *, collection_date: date, window_days: int, group_id: int) -> str:
    start = collection_date - timedelta(days=window_days - 1)
    end = collection_date
    values = {
        "group_id": group_id,
        "date_iso": collection_date.isoformat(),
        "start_iso": start.isoformat(),
        "end_iso": end.isoformat(),
        "start_br": start.strftime("%d/%m/%Y"),
        "end_br": end.strftime("%d/%m/%Y"),
        "start_us": start.strftime("%m-%d-%Y"),
        "end_us": end.strftime("%m-%d-%Y"),
    }
    return template.format_map(values)


@dataclass(frozen=True)
class CollectTarget:
    source: Source
    dataset: str
    key: str
    url: str | None
    config_error: str | None = None


def build_targets(
    sources: Iterable[Source],
    collection_date: date,
    layout: RawLayout,
    urls: SourceUrls,
) -> list[CollectTarget]:
    """Lista determinística de objetos a coletar em D (sem rede)."""
    targets = []
    for source in sources:
        for dataset in SOURCE_DATASETS[source]:
            key = layout.key(source, collection_date, dataset)
            env_name, template, window = urls.template(source, dataset)
            try:
                url = render_url(
                    validate_template(env_name, template),
                    collection_date=collection_date,
                    window_days=window,
                    group_id=layout.group_id,
                )
                targets.append(CollectTarget(source, dataset, key, url))
            except SourceConfigError as exc:
                targets.append(CollectTarget(source, dataset, key, None, str(exc)))
    return targets


def validate_envelope(source: Source, parsed: object) -> str | None:
    """Confere só o envelope da resposta, conforme o contrato confirmado na T-12.

    TCGCSV: objeto com `success` true e `results` lista (https://tcgcsv.com/docs).
    PTAX (OData): objeto com `value` lista; lista vazia = sem boletim (CA-02.2).
    CDI (SGS): lista de objetos com `data` e `valor`.
    """
    if source is Source.TCGPLAYER:
        if not isinstance(parsed, dict) or parsed.get("success") is not True:
            return "TCGCSV sem success=true"
        if not isinstance(parsed.get("results"), list):
            return "TCGCSV sem lista results"
    elif source is Source.PTAX:
        if not isinstance(parsed, dict) or not isinstance(parsed.get("value"), list):
            return "PTAX sem lista value"
    elif source is Source.CDI:
        if not isinstance(parsed, list) or not all(
            isinstance(r, dict) and "data" in r and "valor" in r for r in parsed
        ):
            return "SGS sem lista de {data, valor}"
    return None


def _is_sgs_no_data(source: Source, response: object) -> bool:
    if source is not Source.CDI or getattr(response, "status", None) != 404:
        return False
    try:
        body = json.loads(getattr(response, "body", b"") or b"{}")
    except ValueError:
        return False
    detail = str((body.get("erro") or {}).get("detail", "")) if isinstance(body, dict) else ""
    return "not found" in detail.lower()


def _short_error(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {str(exc)[:200]}"


def collect_target(
    target: CollectTarget,
    *,
    http: HttpClient,
    writer: RawWriter,
    collection_date: date,
    user_agent: str,
    timeout: float,
    run_id: str,
    group_id: int,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> TargetOutcome:
    """Coleta um alvo. Nunca levanta exceção: o problema vai para o `TargetOutcome`."""
    outcome = TargetOutcome(
        source=target.source.value, dataset=target.dataset, key=target.key, status="failed"
    )
    if target.url is None:
        outcome.error = target.config_error
        return outcome
    try:
        if writer.exists(target.key):
            outcome.status = WriteStatus.ALREADY_EXISTS.value
            return outcome
    except Exception as exc:  # noqa: BLE001 - falha do armazenamento vira resultado
        outcome.error = f"armazenamento: {_short_error(exc)}"
        return outcome

    collected_at = clock()
    try:
        response = http.get(
            target.url,
            headers={"User-Agent": user_agent, "Accept": "application/json"},
            timeout=timeout,
        )
    except Exception as exc:  # noqa: BLE001 - fonte indisponível vira resultado
        outcome.error = f"fonte: {_short_error(exc)}"
        return outcome

    outcome.http_status = response.status
    if response.status != 200:
        outcome.error = f"fonte: HTTP {response.status}"
        if _is_sgs_no_data(target.source, response):
            outcome.error += " (SGS sem dados na janela; tentar de novo depois)"
        return outcome
    if not response.body:
        outcome.error = "fonte: corpo vazio"
        return outcome
    try:
        parsed = json.loads(response.body)
    except ValueError:
        outcome.error = "fonte: corpo não é JSON válido"
        return outcome
    problem = validate_envelope(target.source, parsed)
    if problem:
        outcome.error = f"fonte: {problem}"
        return outcome

    metadata = collection_metadata(
        source=target.source,
        collection_date=collection_date,
        collected_at_utc=collected_at,
        http_status=response.status,
        source_url=target.url,
        run_id=run_id,
        group_id=group_id,
    )
    try:
        result = writer.put_if_absent(
            target.key, response.body, metadata=metadata, content_type="application/json"
        )
    except Exception as exc:  # noqa: BLE001 - falha de escrita vira resultado
        outcome.error = f"armazenamento: {_short_error(exc)}"
        return outcome
    outcome.status = result.status.value
    outcome.sha256 = result.sha256
    outcome.etag = result.etag
    outcome.same_content = result.same_content
    return outcome
