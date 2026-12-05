"""Testes da T-19 (modelos Pydantic), T-20 (construtor e linhagem) e T-21 (lacunas).

Sem rede e sem armazenamento: os objetos brutos são montados em memória a partir das
fixtures reais da T-12 ou de registros sintéticos.
"""

import json
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from conftest import real_body
from pfl.raw_layout import RawLayout
from pfl.silver_build import RawObject, build_silver, parse_raw_key, tcgcsv_reference_date
from pfl.silver_models import CdiRate, PtaxQuote, TcgPrice, TcgProduct

LAYOUT = RawLayout(raw_prefix="raw/", bcb_include_group_id=True)
AT_0354_UTC = "2026-12-05T03:54:00+00:00"  # coleta real de 05/12 às 00:54 BRT


def key(source, dt, dataset):
    folder = {"tcgplayer": "tcgplayer", "ptax": "bcb_ptax", "cdi": "bcb_cdi"}[source]
    return f"raw/{folder}/group_id=24448/dt={dt}/{dataset}.json"


def obj(source, dt, dataset, body, collected=AT_0354_UTC):
    meta = {"collected-at-utc": collected} if collected else {}
    if not isinstance(body, bytes):
        body = json.dumps(body).encode()
    return RawObject(key(source, dt, dataset), body, meta)


def real_tcg(dt="2026-12-05", collected=AT_0354_UTC):
    return [
        obj("tcgplayer", dt, "products", real_body("products"), collected),
        obj("tcgplayer", dt, "prices", real_body("prices"), collected),
    ]


def prices_body(results):
    return {"success": True, "errors": [], "results": results}


def products_body(ids):
    return {
        "totalItems": len(ids),
        "success": True,
        "errors": [],
        "results": [
            {
                "productId": i,
                "name": f"Carta {i}",
                "categoryId": 3,
                "groupId": 24448,
                "url": f"https://www.tcgplayer.com/product/{i}",
                "extendedData": [{"name": "Rarity", "value": "Rare"}],
            }
            for i in ids
        ],
    }


def price(pid, market="1.50", sub="Normal"):
    return {"productId": pid, "subTypeName": sub, "marketPrice": market and float(market)}


def rows(result, table, **where):
    return [r for r in result.tables[table] if all(r[k] == v for k, v in where.items())]


# T-19: modelos Pydantic -------------------------------------------------------------------


def test_fixtures_reais_passam_nos_modelos():
    for name, model, field in [
        ("products", TcgProduct, "results"),
        ("prices", TcgPrice, "results"),
        ("ptax", PtaxQuote, "value"),
    ]:
        data = json.loads(real_body(name), parse_float=Decimal)
        for record in data[field]:
            model.model_validate(record)
    for record in json.loads(real_body("cdi")):
        assert CdiRate.model_validate(record).valor == Decimal("0.050788")


def test_tipo_do_produto_pelos_dados_reais():
    data = json.loads(real_body("products"))
    kinds = {r["productId"]: TcgProduct.model_validate(r).kind for r in data["results"]}
    assert kinds[654137] == "selado"  # booster box
    assert kinds[662185] == "carta"  # Mega Hyper Rare
    assert kinds[664060] == "code_card"


@pytest.mark.parametrize(
    "record, campo",
    [
        ({"subTypeName": "Normal", "marketPrice": 1}, "productId"),  # campo faltante
        ({"productId": "123", "subTypeName": "Normal"}, "productId"),  # tipo errado
        ({"productId": 1, "subTypeName": "Normal", "marketPrice": Decimal("-1")}, "marketPrice"),
        ({"productId": 1, "subTypeName": "Normal", "lowPrice": Decimal("1.1234567")}, "lowPrice"),
        ({"productId": 1, "subTypeName": ""}, "subTypeName"),
    ],
)
def test_preco_invalido_e_rejeitado_com_motivo(record, campo):
    with pytest.raises(ValidationError) as exc:
        TcgPrice.model_validate(record)
    assert campo in str(exc.value)


def test_market_price_nulo_continua_nulo():
    assert TcgPrice.model_validate({"productId": 1, "subTypeName": "N"}).marketPrice is None


def test_produto_de_outra_colecao_e_rejeitado():
    record = products_body([1])["results"][0] | {"groupId": 99999}
    with pytest.raises(ValidationError, match="groupId"):
        TcgProduct.model_validate(record)


@pytest.mark.parametrize(
    "record", [{"data": "2026-12-01", "valor": "0.05"}, {"data": "01/12/2026", "valor": "abc"}]
)
def test_cdi_invalido(record):
    with pytest.raises(ValidationError):
        CdiRate.model_validate(record)


def test_ptax_com_cotacao_zero_e_rejeitada():
    record = json.loads(real_body("ptax"), parse_float=Decimal)["value"][0] | {"cotacaoVenda": 0}
    with pytest.raises(ValidationError, match="cotacaoVenda"):
        PtaxQuote.model_validate(record)


# Data de referência do TCGCSV (decisão P23) ----------------------------------------------


@pytest.mark.parametrize(
    "instante, esperado, incerta",
    [
        (datetime(2026, 12, 5, 3, 54, tzinfo=UTC), date(2026, 12, 4), False),  # caso real
        (datetime(2026, 12, 5, 21, 0, tzinfo=UTC), date(2026, 12, 5), False),  # 18:00 BRT
        (datetime(2026, 12, 5, 20, 30, tzinfo=UTC), date(2026, 12, 5), True),
        (datetime(2026, 12, 5, 19, 59, tzinfo=UTC), date(2026, 12, 4), False),
    ],
)
def test_data_de_referencia_do_build(instante, esperado, incerta):
    assert tcgcsv_reference_date(instante) == (esperado, incerta)


def test_coleta_de_05_12_vira_data_de_referencia_04_12_sem_alterar_raw():
    objects = real_tcg()
    before = [(o.key, o.body, dict(o.metadata)) for o in objects]
    result = build_silver(objects, LAYOUT)
    assert {r["data_referencia"] for r in result.tables["precos"]} == {date(2026, 12, 4)}
    assert {r["data_coleta"] for r in result.tables["precos"]} == {date(2026, 12, 5)}
    audit = result.tables["datas_referencia"]
    assert len(audit) == 2
    assert all(a["data_referencia"] == date(2026, 12, 4) and a["selecionado"] for a in audit)
    assert all(a["regra"] == "build_tcgcsv_20h_utc" and not a["incerta"] for a in audit)
    assert [(o.key, o.body, dict(o.metadata)) for o in objects] == before


def test_sem_metadado_de_coleta_usa_dt_e_marca_incerta():
    result = build_silver(real_tcg(collected=None), LAYOUT)
    audit = result.tables["datas_referencia"][0]
    assert audit["data_referencia"] == date(2026, 12, 5)
    assert audit["incerta"] and audit["regra"] == "sem_metadado_usa_dt"


def test_duas_coletas_do_mesmo_build_usam_a_mais_recente_e_registram_a_outra():
    early = obj(
        "tcgplayer",
        "2026-12-04",
        "prices",
        prices_body([price(1, "1.00")]),
        "2026-12-04T21:00:00+00:00",
    )
    late = obj("tcgplayer", "2026-12-05", "prices", prices_body([price(1, "2.00")]), AT_0354_UTC)
    result = build_silver([late, early], LAYOUT)
    [row] = result.tables["precos"]
    assert row["market_price"] == Decimal("2.00") and row["raw_key"] == late.key
    audit = {a["raw_key"]: a for a in result.tables["datas_referencia"]}
    assert audit[late.key]["selecionado"] and not audit[early.key]["selecionado"]
    assert late.key in audit[early.key]["motivo"]


# T-20: construtor, rejeições e linhagem --------------------------------------------------


def test_n_menos_k_mais_k_igual_a_n():
    records = [
        price(1),
        price(2, None),
        {"productId": "x", "subTypeName": "Normal"},  # tipo errado
        price(3, "-5"),  # negativo
        price(4),
    ]
    result = build_silver(
        [
            obj("tcgplayer", "2026-12-05", "products", products_body([1, 2, 3, 4])),
            obj("tcgplayer", "2026-12-05", "prices", prices_body(records)),
        ],
        LAYOUT,
    )
    n, k = len(records), 2
    assert len(result.tables["precos"]) == n - k
    rejected = rows(result, "rejeicoes", dataset="prices")
    assert len(rejected) == k
    assert len(result.tables["precos"]) + len(rejected) == n  # CA-06.1
    assert {r["indice"] for r in rejected} == {2, 3}
    assert all(r["motivo"] and r["registro"] for r in rejected)
    assert len(rows(result, "lacunas", tipo="registro_rejeitado")) == k


def test_market_price_nulo_fica_nulo_e_vira_lacuna():
    result = build_silver(real_tcg(), LAYOUT)
    [row] = rows(result, "precos", product_id=685215)
    assert row["market_price"] is None and row["low_price"] == Decimal("995.01")
    [gap] = rows(result, "lacunas", tipo="preco_referencia_nulo")
    assert gap["product_id"] == 685215


def test_linhagem_em_todas_as_linhas():
    objects = real_tcg() + [
        obj("ptax", "2026-12-05", "ptax", real_body("ptax")),
        obj("cdi", "2026-12-05", "cdi", real_body("cdi")),
    ]
    result = build_silver(objects, LAYOUT)
    keys = {o.key for o in objects}
    for table in ("produtos", "precos", "ptax", "cdi", "datas_referencia"):
        assert result.tables[table]
        assert all(r["raw_key"] in keys for r in result.tables[table])  # RNF-11
    [p] = rows(result, "precos", product_id=662185)  # CA-06.2
    assert p["data_referencia"] == date(2026, 12, 4) and p["market_price"] == Decimal("175.76")


def test_chave_fora_do_layout_e_corpo_invalido_sao_rejeitados():
    result = build_silver(
        [
            RawObject("raw/tcgplayer/group_id=24448/sem-dt/prices.json", b"{}", {}),
            obj("cdi", "2026-12-05", "cdi", b"nao-e-json"),
        ],
        LAYOUT,
    )
    motivos = sorted(r["motivo"] for r in result.tables["rejeicoes"])
    assert motivos == ["chave fora do layout de raw/", "corpo não é JSON válido"]


def test_parse_raw_key():
    ref = parse_raw_key(key("ptax", "2026-12-05", "ptax"), LAYOUT)
    assert ref.dataset == "ptax" and ref.collection_date == date(2026, 12, 5)
    assert parse_raw_key("raw/bcb_ptax/dt=2026-12-05/ptax.json", LAYOUT) is None


def test_ptax_de_janelas_sobrepostas_sem_duplicata():
    result = build_silver(
        [
            obj("ptax", "2026-12-04", "ptax", real_body("ptax"), "2026-12-04T21:00:00+00:00"),
            obj("ptax", "2026-12-05", "ptax", real_body("ptax")),
        ],
        LAYOUT,
    )
    assert len(result.tables["ptax"]) == 25  # 5 dias úteis x 5 boletins
    assert not rows(result, "lacunas", tipo="conflito")
    assert len(rows(result, "ptax", tipo_boletim="Fechamento")) == 5


def test_build_id_deterministico_e_sensivel_ao_conteudo():
    objects = real_tcg()
    a = build_silver(objects, LAYOUT)
    b = build_silver(list(reversed(objects)), LAYOUT)
    assert a.build_id == b.build_id and a.tables == b.tables
    changed = [objects[0], obj("tcgplayer", "2026-12-05", "prices", prices_body([price(1)]))]
    assert build_silver(changed, LAYOUT).build_id != a.build_id


# T-21: registro de lacunas ---------------------------------------------------------------


def test_data_sem_coleta_tcgcsv_vira_lacuna_e_nao_tem_preco():
    def day(dt, collected):
        return [
            obj("tcgplayer", dt, "products", products_body([1]), collected),
            obj("tcgplayer", dt, "prices", prices_body([price(1)]), collected),
        ]

    # Coletas às 21:00 UTC de 04/12 e 06/12: falta a data de referência 05/12.
    result = build_silver(
        day("2026-12-04", "2026-12-04T21:00:00+00:00")
        + day("2026-12-06", "2026-12-06T21:00:00+00:00"),
        LAYOUT,
    )
    gaps = rows(result, "lacunas", tipo="ausencia_coleta")
    assert {(g["fonte"], g["data"]) for g in gaps} == {("tcgplayer", date(2026, 12, 5))}
    assert len(gaps) == 2  # produtos e preços
    assert not rows(result, "precos", data_referencia=date(2026, 12, 5))  # CA-19.1


def test_produto_sem_preco_vira_lacuna_sem_preco_atribuido():
    result = build_silver(real_tcg(), LAYOUT)
    [gap] = rows(result, "lacunas", tipo="produto_sem_preco")
    assert gap["product_id"] == 688345 and gap["data"] == date(2026, 12, 4)
    assert not rows(result, "precos", product_id=688345)  # CA-19.2


def test_valores_divergentes_da_ptax_geram_conflito():
    original = json.loads(real_body("ptax"))
    altered = json.loads(real_body("ptax"))
    altered["value"][-1]["cotacaoVenda"] = 9.9999
    result = build_silver(
        [
            obj("ptax", "2026-12-04", "ptax", original, "2026-12-04T21:00:00+00:00"),
            obj("ptax", "2026-12-05", "ptax", altered),
        ],
        LAYOUT,
    )
    [gap] = rows(result, "lacunas", tipo="conflito")
    assert gap["fonte"] == "ptax" and gap["data"] == date(2026, 12, 4)
    [closing] = rows(result, "ptax", data_referencia=date(2026, 12, 4), tipo_boletim="Fechamento")
    assert closing["cotacao_venda"] == Decimal("9.9999")  # vence a coleta mais recente


def test_fim_de_semana_e_cdi_nao_publicado_viram_lacunas():
    result = build_silver(
        real_tcg("2026-12-07", "2026-12-07T03:00:00+00:00")  # data de referência 06/12
        + [
            obj("ptax", "2026-12-05", "ptax", real_body("ptax")),
            obj("cdi", "2026-12-05", "cdi", real_body("cdi")),
        ],
        LAYOUT,
    )
    ptax = {g["data"]: g["detalhe"] for g in rows(result, "lacunas", fonte="ptax")}
    assert set(ptax) == {date(2026, 12, 5), date(2026, 12, 6)}
    assert all("fim de semana" in d for d in ptax.values())
    cdi = {g["data"]: g["detalhe"] for g in rows(result, "lacunas", fonte="cdi")}
    assert "ainda não publicado" in cdi[date(2026, 12, 4)]
    assert not rows(result, "ptax", data_referencia=date(2026, 12, 5))  # nada preenchido
