"""Layout de chaves e metadados de coleta da camada `raw/` (T-11).

Atende RF-05 e RNF-11; plan.md §4.2 e E07. ADR-002 (bruto como recebido) será
registrado na T-41.

Tudo o que ainda depende da mentoria é parâmetro, não constante escondida:
- particionamento `dt=AAAA-MM-DD` pela data D da coleta: [H] H11;
- fuso que define D: [L] L13 (parâmetro `utc_offset_hours`);
- `group_id=24448/` nos prefixos de PTAX e CDI: [L] L23 (`bcb_include_group_id`);
- "tcg/" ser bucket ou parte da chave: [L] L22 (`raw_prefix`);
- extensão do arquivo bruto: [H] JSON, a confirmar em L3/T-12 (`extension`).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, date, datetime, timedelta, timezone
from enum import StrEnum

from pfl import GROUP_ID
from pfl.raw_writer import DEFAULT_RAW_PREFIX


class Source(StrEnum):
    TCGPLAYER = "tcgplayer"
    PTAX = "ptax"
    CDI = "cdi"


# Diretórios de cada fonte sob o prefixo bruto (spec.md F9).
SOURCE_DIRS: dict[Source, str] = {
    Source.TCGPLAYER: "tcgplayer",
    Source.PTAX: "bcb_ptax",
    Source.CDI: "bcb_cdi",
}

# Objetos brutos por fonte e data D (plan.md §4.2, [H] H11).
SOURCE_DATASETS: dict[Source, tuple[str, ...]] = {
    Source.TCGPLAYER: ("products", "prices"),
    Source.PTAX: ("ptax",),
    Source.CDI: ("cdi",),
}


@dataclass(frozen=True)
class RawLayout:
    """Gera chaves determinísticas por (fonte, data D, conjunto de dados)."""

    group_id: int = GROUP_ID
    raw_prefix: str = DEFAULT_RAW_PREFIX
    bcb_include_group_id: bool = False  # [L] L23
    extension: str = "json"  # [H] L3

    def __post_init__(self) -> None:
        if not self.raw_prefix.endswith("/"):
            raise ValueError("raw_prefix deve terminar em '/'")
        if not self.extension.isalnum():
            raise ValueError("extension deve ser alfanumérica")

    def source_prefix(self, source: Source) -> str:
        prefix = f"{self.raw_prefix}{SOURCE_DIRS[Source(source)]}/"
        if source is Source.TCGPLAYER or self.bcb_include_group_id:
            prefix += f"group_id={self.group_id}/"
        return prefix

    def key(self, source: Source, collection_date: date, dataset: str) -> str:
        source = Source(source)
        if dataset not in SOURCE_DATASETS[source]:
            raise ValueError(f"conjunto {dataset!r} não pertence à fonte {source.value}")
        return (
            f"{self.source_prefix(source)}dt={collection_date.isoformat()}/"
            f"{dataset}.{self.extension}"
        )


def collection_date(now_utc: datetime, utc_offset_hours: int) -> date:
    """Data civil D da coleta no fuso indicado ([L] L13)."""
    if now_utc.tzinfo is None:
        raise ValueError("now_utc precisa ter fuso (UTC)")
    tz = timezone(timedelta(hours=utc_offset_hours))
    return now_utc.astimezone(tz).date()


def _ascii(value: str) -> str:
    if not value.isascii():
        raise ValueError("metadados S3 aceitam apenas ASCII")
    return value


def collection_metadata(
    *,
    source: Source,
    collection_date: date,
    collected_at_utc: datetime,
    http_status: int,
    source_url: str,
    run_id: str,
    group_id: int = GROUP_ID,
) -> dict[str, str]:
    """User-metadata de um objeto bruto (plan.md §4.2, regra 4).

    O hash SHA-256 do conteúdo é acrescentado pelo gravador (`raw_writer`).
    """
    return {
        "source": Source(source).value,
        "collection-date": collection_date.isoformat(),
        "collected-at-utc": collected_at_utc.astimezone(UTC).isoformat(timespec="seconds"),
        "http-status": str(http_status),
        "group-id": str(group_id),
        "run-id": _ascii(run_id),
        "source-url": _ascii(source_url),
    }


@dataclass
class TargetOutcome:
    """Resultado de um objeto da execução (uma linha do manifesto)."""

    source: str
    dataset: str
    key: str
    status: str  # created | already_exists | failed | planned
    sha256: str | None = None
    etag: str | None = None
    http_status: int | None = None
    same_content: bool | None = None
    error: str | None = None


@dataclass
class RunManifest:
    """Manifesto de uma execução de coleta (plan.md §4.2, regra 4).

    Fica fora de `raw/` para não alterar a listagem de `raw/` numa reexecução (CA-04.1).
    """

    run_id: str
    collection_date: str
    started_at_utc: str
    mode: str  # write | dry-run
    raw_prefix: str
    finished_at_utc: str | None = None
    outcomes: list[TargetOutcome] = field(default_factory=list)

    def counts(self) -> dict[str, int]:
        result: dict[str, int] = {}
        for outcome in self.outcomes:
            result[outcome.status] = result.get(outcome.status, 0) + 1
        return result

    def to_json(self) -> str:
        data = asdict(self)
        data["counts"] = self.counts()
        return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)
