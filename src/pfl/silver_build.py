"""Transformação `raw/` → tabelas da `silver/` (T-20 e T-21; spec RF-06, RF-19; plan §4.3).

Função pura: recebe os objetos brutos (chave, conteúdo e user-metadata) e devolve as
linhas de cada tabela, ordenadas de forma determinística. Não acessa rede, armazenamento
nem relógio; não altera `raw/` (só lê o que recebe).

Tabelas:
- `produtos`, `precos`: TCGCSV por data de referência (data de negócio do build);
- `ptax`: todos os boletins, sem duplicata por (data, tipo de boletim, data e hora);
  há 3 boletins Intermediários por dia, por isso a hora entra na chave;
- `cdi`: uma taxa por data (% ao dia);
- `rejeicoes`: registro original e motivo de cada registro ou objeto recusado;
- `lacunas`: datas, fontes e produtos sem dado válido (RF-19), sem nada preenchido;
- `datas_referencia`: auditoria de cada objeto TCGCSV (data da coleta, data de negócio,
  regra usada e se o objeto foi selecionado).

Saída no padrão da turma (decisão da aluna, 2026-12-08): `to_class_tables` projeta as
tabelas internas acima nas tabelas observadas na `silver/` das outras coleções:
`produto`, `preco_diario` (uma partição por `data=`), `cambio_diario` (só Fechamento),
`cdi_diario`, `colecao` e `quarentena` (rejeições). `lacunas` e `datas_referencia` seguem
publicadas como tabelas extras da PFL.

Data de referência do TCGCSV (decisão P23): o TCGCSV atualiza perto de 20:00 UTC
(docs/fontes.md §1.5). Uma coleta antes de 20:00 UTC contém o build do dia UTC anterior;
a partir de 20:00 UTC, o build do próprio dia. Entre 20:00 e 21:00 UTC o resultado é
marcado como incerto. A coleta de 05/12 às 03:54 UTC (`dt=2026-12-05`) recebe a data de
referência 2026-12-04, sem alterar o objeto bruto.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ValidationError

from pfl.raw_layout import SOURCE_DATASETS, RawLayout, Source
from pfl.silver_models import CdiRate, PtaxQuote, TcgPrice, TcgProduct

# Muda sempre que uma regra de transformação mudar: entra no identificador do build,
# para que regras novas nunca reutilizem (nem tentem sobrescrever) um build antigo.
SILVER_RULES_VERSION = "2"  # 2 = padrão da turma (2026-12-08)

TCGCSV_UPDATE_UTC = time(20, 0)
TCGCSV_UNCERTAIN_UNTIL_UTC = time(21, 0)
REFERENCE_RULE = "build_tcgcsv_20h_utc"
REFERENCE_RULE_NO_METADATA = "sem_metadado_usa_dt"
PTAX_CLOSING = "Fechamento"

TABLES = ("produtos", "precos", "ptax", "cdi", "rejeicoes", "lacunas", "datas_referencia")

# Tabelas publicadas, no padrão observado na silver/ da turma (spec §4.2, 2026-12-08).
CLASS_TABLES = (
    "produto",
    "preco_diario",
    "cambio_diario",
    "cdi_diario",
    "colecao",
    "quarentena",
    "lacunas",
    "datas_referencia",
)

# Linha da tabela `colecao`. Nome, sigla e lançamento: resposta real de
# /tcgplayer/3/groups (docs/fontes.md §1.2, `publishedOn` 2025-11-14). Responsável:
# decisão da aluna em 2026-12-08.
COLECAO = {
    "group_id": 24448,
    "nome": "ME02: Phantasmal Flames",
    "sigla": "PFL",
    "data_lancamento": date(2025, 11, 14),
    "responsavel": "mirela_psr",
}

# Nome da tabela da turma para cada conjunto bruto (coluna `tabela` da quarentena).
_QUARANTINE_TABLE = {
    "products": "produto",
    "prices": "preco_diario",
    "ptax": "cambio_diario",
    "cdi": "cdi_diario",
}


@dataclass(frozen=True)
class RawObject:
    """Um objeto de `raw/` como foi lido: chave, bytes e user-metadata."""

    key: str
    body: bytes
    metadata: dict[str, str] = field(default_factory=dict)

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.body).hexdigest()

    def meta(self, name: str) -> str | None:
        wanted = name.lower()
        for key, value in self.metadata.items():
            if key.lower() == wanted:
                return value
        return None

    @property
    def collected_at_utc(self) -> datetime | None:
        value = self.meta("collected-at-utc")
        if not value:
            return None
        try:
            parsed = datetime.fromisoformat(value)
        except ValueError:
            return None
        return parsed.astimezone(UTC) if parsed.tzinfo else None


@dataclass(frozen=True)
class RawRef:
    source: Source
    dataset: str
    collection_date: date


@dataclass
class SilverResult:
    build_id: str
    inputs: list[tuple[str, str]]  # (chave bruta, sha256), em ordem
    tables: dict[str, list[dict[str, Any]]]

    def counts(self) -> dict[str, int]:
        return {name: len(rows) for name, rows in self.tables.items()}

    def lacunas_por_tipo(self) -> dict[str, int]:
        result: dict[str, int] = {}
        for row in self.tables["lacunas"]:
            result[row["tipo"]] = result.get(row["tipo"], 0) + 1
        return dict(sorted(result.items()))


def parse_raw_key(key: str, layout: RawLayout) -> RawRef | None:
    """Interpreta uma chave do layout da T-11; devolve None se ela não pertence a ele."""
    for source in Source:
        prefix = layout.source_prefix(source)
        if not key.startswith(prefix):
            continue
        parts = key[len(prefix) :].split("/")
        if len(parts) != 2 or not parts[0].startswith("dt="):
            return None
        name, _, ext = parts[1].rpartition(".")
        if ext != layout.extension or name not in SOURCE_DATASETS[source]:
            return None
        try:
            d = date.fromisoformat(parts[0][3:])
        except ValueError:
            return None
        return RawRef(source, name, d)
    return None


def tcgcsv_reference_date(collected_at_utc: datetime) -> tuple[date, bool]:
    """Data de negócio do build TCGCSV servido no instante da coleta, e se é incerta."""
    t = collected_at_utc.astimezone(UTC)
    if t.time() < TCGCSV_UPDATE_UTC:
        return t.date() - timedelta(days=1), False
    return t.date(), t.time() < TCGCSV_UNCERTAIN_UNTIL_UTC


def build_id_for(inputs: Iterable[tuple[str, str]]) -> str:
    digest = hashlib.sha256(f"silver-rules={SILVER_RULES_VERSION}\n".encode())
    for key, sha in sorted(inputs):
        digest.update(f"{key}\t{sha}\n".encode())
    return digest.hexdigest()[:16]


def _reason(exc: ValidationError) -> str:
    parts = []
    for err in exc.errors(include_input=False, include_url=False):
        loc = ".".join(str(p) for p in err["loc"]) or "registro"
        parts.append(f"{loc}: {err['msg']}")
    return "; ".join(parts)


def _record_json(record: object) -> str:
    return json.dumps(record, ensure_ascii=False, sort_keys=True, default=str)


def _daterange(start: date, end: date) -> Iterable[date]:
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


class _Builder:
    def __init__(self, layout: RawLayout):
        self.layout = layout
        self.t: dict[str, list[dict[str, Any]]] = {name: [] for name in TABLES}

    # Registro de problemas ------------------------------------------------------------

    def reject(self, fonte, dataset, raw_key, indice, motivo, registro=None, data=None):
        self.t["rejeicoes"].append(
            {
                "fonte": fonte,
                "dataset": dataset,
                "raw_key": raw_key,
                "indice": indice,
                "motivo": motivo,
                "registro": None if registro is None else _record_json(registro),
            }
        )
        product_id = registro.get("productId") if isinstance(registro, dict) else None
        self.gap(
            fonte,
            data,
            "registro_rejeitado",
            f"{dataset}: {motivo}",
            raw_key=raw_key,
            product_id=product_id if isinstance(product_id, int) else None,
        )

    def gap(self, fonte, data, tipo, detalhe, *, raw_key=None, product_id=None):
        self.t["lacunas"].append(
            {
                "fonte": fonte,
                "data": data,
                "tipo": tipo,
                "product_id": product_id,
                "detalhe": detalhe,
                "raw_key": raw_key,
            }
        )

    # Leitura de um objeto -------------------------------------------------------------

    def load(self, obj: RawObject, ref: RawRef, data: date) -> object | None:
        fonte = ref.source.value
        try:
            parsed = json.loads(obj.body, parse_float=Decimal)
        except (ValueError, UnicodeDecodeError):
            self.reject(fonte, ref.dataset, obj.key, None, "corpo não é JSON válido", data=data)
            return None
        if ref.source is Source.TCGPLAYER:
            ok = isinstance(parsed, dict) and parsed.get("success") is True
            results = parsed.get("results") if isinstance(parsed, dict) else None
            if not ok or not isinstance(results, list):
                self.reject(
                    fonte, ref.dataset, obj.key, None, "envelope TCGCSV inválido", data=data
                )
                return None
            return results
        if ref.source is Source.PTAX:
            value = parsed.get("value") if isinstance(parsed, dict) else None
            if not isinstance(value, list):
                motivo = "envelope OData sem 'value'"
                self.reject(fonte, ref.dataset, obj.key, None, motivo, data=data)
                return None
            return value
        if not isinstance(parsed, list):
            self.reject(fonte, ref.dataset, obj.key, None, "resposta SGS não é lista", data=data)
            return None
        return parsed

    def validate(self, model: type[BaseModel], record, obj, ref, indice, data):
        try:
            return model.model_validate(record)
        except ValidationError as exc:
            self.reject(ref.source.value, ref.dataset, obj.key, indice, _reason(exc), record, data)
            return None


def build_silver(objects: Iterable[RawObject], layout: RawLayout | None = None) -> SilverResult:
    layout = layout or RawLayout(raw_prefix="raw/", bcb_include_group_id=True)
    b = _Builder(layout)
    objs = sorted(objects, key=lambda o: o.key)
    inputs = [(o.key, o.sha256) for o in objs]

    tcg: list[tuple[RawObject, RawRef, date, bool, str]] = []
    bcb: list[tuple[RawObject, RawRef]] = []
    for obj in objs:
        ref = parse_raw_key(obj.key, layout)
        if ref is None:
            b.reject("desconhecida", None, obj.key, None, "chave fora do layout de raw/")
            continue
        if ref.source is Source.TCGPLAYER:
            collected = obj.collected_at_utc
            if collected is None:
                d, uncertain, rule = ref.collection_date, True, REFERENCE_RULE_NO_METADATA
            else:
                (d, uncertain), rule = tcgcsv_reference_date(collected), REFERENCE_RULE
            tcg.append((obj, ref, d, uncertain, rule))
        else:
            bcb.append((obj, ref))

    _tcgcsv(b, tcg)
    _bcb(b, bcb)
    _calendar_gaps(b)

    _sort(b.t)
    return SilverResult(build_id_for(inputs), inputs, b.t)


def _collected_or_min(obj: RawObject) -> datetime:
    return obj.collected_at_utc or datetime.min.replace(tzinfo=UTC)


def _tcgcsv(b: _Builder, tcg) -> None:
    # Seleção: uma coleta por (dataset, data de referência); vence a mais recente.
    chosen: dict[tuple[str, date], tuple[RawObject, RawRef]] = {}
    order = sorted(tcg, key=lambda x: (_collected_or_min(x[0]), x[0].key))
    for obj, ref, d, _u, _r in order:
        chosen[(ref.dataset, d)] = (obj, ref)
    for obj, ref, d, uncertain, rule in tcg:
        winner = chosen[(ref.dataset, d)][0]
        selected = winner.key == obj.key
        b.t["datas_referencia"].append(
            {
                "raw_key": obj.key,
                "fonte": ref.source.value,
                "dataset": ref.dataset,
                "data_coleta": ref.collection_date,
                "collected_at_utc": obj.meta("collected-at-utc"),
                "data_referencia": d,
                "regra": rule,
                "incerta": uncertain,
                "selecionado": selected,
                "motivo": (
                    None
                    if selected
                    else f"outra coleta da mesma data de referência foi usada: {winner.key}"
                ),
            }
        )

    for (dataset, d), (obj, ref) in sorted(chosen.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        records = b.load(obj, ref, d)
        if records is None:
            continue
        seen: set[tuple] = set()
        for i, record in enumerate(records):
            if dataset == "products":
                p = b.validate(TcgProduct, record, obj, ref, i, d)
                if p is None:
                    continue
                natural = (p.productId,)
                row = {
                    "data_referencia": d,
                    "data_coleta": ref.collection_date,
                    "product_id": p.productId,
                    "nome": p.name,
                    "nome_limpo": p.cleanName,
                    "tipo": p.kind,
                    "raridade": p.rarity,
                    "numero": p.number,
                    "image_url": p.imageUrl,
                    "url": p.url,
                    "category_id": p.categoryId,
                    "group_id": p.groupId,
                    "modified_on": p.modifiedOn,
                    "raw_key": obj.key,
                }
                table = "produtos"
            else:
                q = b.validate(TcgPrice, record, obj, ref, i, d)
                if q is None:
                    continue
                natural = (q.productId, q.subTypeName)
                row = {
                    "data_referencia": d,
                    "data_coleta": ref.collection_date,
                    "product_id": q.productId,
                    "sub_type_name": q.subTypeName,
                    "low_price": q.lowPrice,
                    "mid_price": q.midPrice,
                    "high_price": q.highPrice,
                    "market_price": q.marketPrice,
                    "direct_low_price": q.directLowPrice,
                    "raw_key": obj.key,
                }
                table = "precos"
            if natural in seen:
                b.reject(
                    ref.source.value,
                    dataset,
                    obj.key,
                    i,
                    "chave natural repetida no mesmo objeto",
                    record,
                    d,
                )
                continue
            seen.add(natural)
            b.t[table].append(row)


def _bcb(b: _Builder, bcb) -> None:
    # Janelas de 7 dias se sobrepõem: deduplica pela chave natural. Valores iguais: fica
    # a primeira ocorrência. Valores diferentes: vence a coleta mais recente e o
    # conflito vai para `lacunas` (nunca escolhido em silêncio).
    order = sorted(bcb, key=lambda x: (_collected_or_min(x[0]), x[0].key))
    best: dict[tuple, dict[str, Any]] = {}
    for obj, ref in order:
        records = b.load(obj, ref, ref.collection_date)
        if records is None:
            continue
        for i, record in enumerate(records):
            if ref.source is Source.PTAX:
                q = b.validate(PtaxQuote, record, obj, ref, i, ref.collection_date)
                if q is None:
                    continue
                key = ("ptax", q.reference_date, q.tipoBoletim, q.dataHoraCotacao)
                row = {
                    "data_referencia": q.reference_date,
                    "tipo_boletim": q.tipoBoletim,
                    "data_hora_cotacao": q.dataHoraCotacao,
                    "cotacao_compra": q.cotacaoCompra,
                    "cotacao_venda": q.cotacaoVenda,
                    "paridade_compra": q.paridadeCompra,
                    "paridade_venda": q.paridadeVenda,
                    "raw_key": obj.key,
                }
            else:
                c = b.validate(CdiRate, record, obj, ref, i, ref.collection_date)
                if c is None:
                    continue
                key = ("cdi", c.data)
                row = {"data_referencia": c.data, "taxa_dia_pct": c.valor, "raw_key": obj.key}
            previous = best.get(key)
            if previous is None:
                best[key] = row
                continue
            same = {k: v for k, v in previous.items() if k != "raw_key"} == {
                k: v for k, v in row.items() if k != "raw_key"
            }
            if not same:
                b.gap(
                    ref.source.value,
                    row["data_referencia"],
                    "conflito",
                    f"valores diferentes para a mesma chave em {previous['raw_key']} e "
                    f"{obj.key}; usado o da coleta mais recente",
                    raw_key=obj.key,
                )
                best[key] = row
    for key, row in best.items():
        b.t[key[0]].append(row)


def _calendar_gaps(b: _Builder) -> None:
    t = b.t
    # TCGCSV: cada data de referência entre a primeira e a última precisa de produtos e
    # de preços (CA-19.1). Nada é preenchido.
    loaded = {
        "products": {r["data_referencia"] for r in t["produtos"]},
        "prices": {r["data_referencia"] for r in t["precos"]},
    }
    all_dates = loaded["products"] | loaded["prices"]
    if all_dates:
        for d in _daterange(min(all_dates), max(all_dates)):
            for dataset in ("products", "prices"):
                if d not in loaded[dataset]:
                    b.gap("tcgplayer", d, "ausencia_coleta", f"sem {dataset} válidos na data")

    # Produto do catálogo sem nenhuma linha de preço na data (CA-19.2).
    priced: dict[date, set[int]] = {}
    price_key: dict[date, str] = {}
    for r in t["precos"]:
        priced.setdefault(r["data_referencia"], set()).add(r["product_id"])
        price_key[r["data_referencia"]] = r["raw_key"]
    for r in t["produtos"]:
        d = r["data_referencia"]
        if d in priced and r["product_id"] not in priced[d]:
            b.gap(
                "tcgplayer",
                d,
                "produto_sem_preco",
                f"{r['nome']}: sem linha de preço na data",
                raw_key=price_key[d],
                product_id=r["product_id"],
            )
    # Preço de referência nulo: fica NULL na tabela e registrado aqui (P06).
    for r in t["precos"]:
        if r["market_price"] is None:
            b.gap(
                "tcgplayer",
                r["data_referencia"],
                "preco_referencia_nulo",
                f"marketPrice nulo ({r['sub_type_name']})",
                raw_key=r["raw_key"],
                product_id=r["product_id"],
            )

    # PTAX (Fechamento) e CDI: dias sem publicação dentro do período coberto.
    last_tcg = max(all_dates) if all_dates else None
    series = {
        "ptax": {r["data_referencia"] for r in t["ptax"] if r["tipo_boletim"] == PTAX_CLOSING},
        "cdi": {r["data_referencia"] for r in t["cdi"]},
    }
    for fonte, dates in series.items():
        if not dates:
            continue
        end = max([max(dates), last_tcg] if last_tcg else [max(dates)])
        for d in _daterange(min(dates), end):
            if d in dates:
                continue
            if d.weekday() >= 5:
                motivo = "fim de semana"
            elif d > max(dates):
                motivo = "ainda não publicado na última coleta"
            else:
                motivo = "dia útil sem publicação (feriado ou ausência na fonte)"
            nome = "boletim de Fechamento" if fonte == "ptax" else "taxa"
            b.gap(fonte, d, "sem_publicacao", f"sem {nome}: {motivo}")


def _sort(t: dict[str, list[dict[str, Any]]]) -> None:
    def k(*names):
        def key(row):
            return tuple(("" if row[n] is None else str(row[n])) for n in names)

        return key

    t["produtos"].sort(key=lambda r: (r["data_referencia"], r["product_id"]))
    t["precos"].sort(key=lambda r: (r["data_referencia"], r["product_id"], r["sub_type_name"]))
    t["ptax"].sort(key=lambda r: (r["data_referencia"], r["data_hora_cotacao"], r["tipo_boletim"]))
    t["cdi"].sort(key=lambda r: r["data_referencia"])
    t["rejeicoes"].sort(key=lambda r: (r["raw_key"], -1 if r["indice"] is None else r["indice"]))
    t["lacunas"].sort(key=k("fonte", "data", "tipo", "product_id", "detalhe", "raw_key"))
    t["datas_referencia"].sort(key=lambda r: r["raw_key"])


def _float(value: Decimal | None) -> float | None:
    return None if value is None else float(value)


def to_class_tables(result: SilverResult) -> dict[str, list[dict[str, Any]]]:
    """Projeta as tabelas internas no padrão da silver da turma (sem perder NULL).

    - `produto`: uma linha por produto, com os atributos da data de referência mais
      recente; `tipo_produto` é `carta` quando há raridade (inclui Code Card, que segue
      identificável por `raridade == "Code Card"`) e `selado` quando não há.
    - `preco_diario`: `data` = data de referência (data de negócio do build, P23);
      `acabamento` = `subTypeName`; preços em USD; `market_price` nulo continua nulo.
    - `cambio_diario`: só o boletim de Fechamento (decisão L17), uma linha por data.
    - `cdi_diario`: taxa em % ao dia (L18).
    - `quarentena`: as rejeições, com o registro original em `conteudo`.
    """
    t = result.tables
    latest: dict[int, dict[str, Any]] = {}
    for r in t["produtos"]:  # já ordenado por (data_referencia, product_id)
        latest[r["product_id"]] = r
    produto = [
        {
            "product_id": r["product_id"],
            "group_id": r["group_id"],
            "nome": r["nome"],
            "tipo_produto": "carta" if r["raridade"] else "selado",
            "raridade": r["raridade"],
            "numero": r["numero"],
            "image_url": r["image_url"],
            "url": r["url"],
        }
        for _, r in sorted(latest.items())
    ]
    preco = [
        {
            "data": r["data_referencia"],
            "product_id": r["product_id"],
            "group_id": COLECAO["group_id"],
            "acabamento": r["sub_type_name"],
            "market_price": _float(r["market_price"]),
            "low_price": _float(r["low_price"]),
            "mid_price": _float(r["mid_price"]),
            "high_price": _float(r["high_price"]),
            "moeda": "USD",
            "fonte": "tcgplayer",
            "chave_raw": r["raw_key"],
        }
        for r in t["precos"]
    ]
    cambio = [
        {
            "data": r["data_referencia"],
            "cotacao_compra": _float(r["cotacao_compra"]),
            "cotacao_venda": _float(r["cotacao_venda"]),
            "data_hora_cotacao": datetime.fromisoformat(r["data_hora_cotacao"]),
            "boletim": r["tipo_boletim"],
            "chave_raw": r["raw_key"],
        }
        for r in t["ptax"]
        if r["tipo_boletim"] == PTAX_CLOSING
    ]
    cdi = [
        {
            "data": r["data_referencia"],
            "taxa_dia": _float(r["taxa_dia_pct"]),
            "chave_raw": r["raw_key"],
        }
        for r in t["cdi"]
    ]
    quarentena = [
        {
            "tabela": _QUARANTINE_TABLE.get(r["dataset"] or "", "desconhecida"),
            "motivo": r["motivo"],
            "chave_raw": r["raw_key"],
            "conteudo": r["registro"],
        }
        for r in t["rejeicoes"]
    ]
    return {
        "produto": produto,
        "preco_diario": preco,
        "cambio_diario": cambio,
        "cdi_diario": cdi,
        "colecao": [dict(COLECAO)],
        "quarentena": quarentena,
        "lacunas": list(t["lacunas"]),
        "datas_referencia": list(t["datas_referencia"]),
    }
