"""Testes da base da gold (T-23 a T-26): dimensões, fatos, PTAX ASOF, efeitos e filtros.

Dados sintéticos e fixtures reais; sem rede e sem RustFS.
"""

import random
from datetime import date
from decimal import Decimal as D

import pytest

from conftest import real_body
from pfl.gold import (
    GoldError,
    Market,
    SilverData,
    acima_do_corte,
    dim_data,
    dim_produto,
    efeitos,
    fato_efeitos,
    fato_mercado_diario,
    fato_preco_diario,
    load_silver,
    to_decimal,
)
from pfl.gold_io import build_gold, to_parquet_bytes
from pfl.raw_layout import RawLayout
from pfl.silver_build import RawObject
from pfl.silver_io import rebuild_silver

SEX, SAB, DOM, SEG = date(2026, 12, 4), date(2026, 12, 5), date(2026, 12, 6), date(2026, 12, 7)


def cambio(d, compra, venda, boletim="Fechamento"):
    return {"data": d, "cotacao_compra": D(compra), "cotacao_venda": D(venda), "boletim": boletim}


def preco(d, pid, usd, acab="Normal"):
    return {
        "data": d,
        "product_id": pid,
        "acabamento": acab,
        "market_price": None if usd is None else D(usd),
        "chave_raw": f"raw/x/{d}",
    }


def produto(pid, raridade=None, nome=None, numero=None):
    return {
        "product_id": pid,
        "nome": nome or f"P{pid}",
        "raridade": raridade,
        "numero": numero,
        "image_url": f"https://img/{pid}",
        "url": f"https://tcg/{pid}",
    }


MARKET = Market(
    [
        cambio(SEX, "5.0000", "5.0010"),
        cambio(SEG, "5.5000", "5.5010"),
        cambio(SEG, "9", "9", "Abertura"),
    ],
    [{"data": SEX, "taxa_dia": D("0.05")}, {"data": SEG, "taxa_dia": D("0.05")}],
)


def test_to_decimal_sem_ruido_binario():
    assert to_decimal(369.16) == D("369.16")
    assert to_decimal(0.050788) == D("0.050788")
    assert to_decimal(None) is None


# PTAX (CA-09.1 a CA-09.3) -----------------------------------------------------------------


def test_ptax_asof_dia_util_fim_de_semana_e_sem_boletim():
    assert MARKET.ptax(SEX).venda == D("5.0010")  # só Fechamento
    sab = MARKET.ptax(SAB)
    assert sab.data_boletim == SEX  # CA-09.2: D−1, nunca futuro
    assert MARKET.ptax(SEG).venda == D("5.5010")
    assert MARKET.ptax(date(2026, 12, 3)) is None


def test_preco_brl_pela_ptax_de_venda_com_marca_e_nulo():
    silver = SilverData(
        [produto(1)],
        [
            preco(date(2026, 12, 3), 1, "1"),
            preco(SEX, 1, "10"),
            preco(SAB, 1, "12"),
            preco(SEX, 2, None),
        ],
        [],
        [],
    )
    rows = {(r["data"], r["product_id"]): r for r in fato_preco_diario(silver, MARKET)}
    assert rows[(SEX, 1)]["market_price_brl"] == D("10") * D("5.0010")  # CA-09.1
    assert not rows[(SEX, 1)]["ptax_anterior"]
    sab = rows[(SAB, 1)]
    assert sab["ptax_anterior"] and sab["data_boletim"] == SEX  # CA-09.2
    assert sab["market_price_brl"] == D("12") * D("5.0010")
    antes = rows[(date(2026, 12, 3), 1)]
    assert antes["market_price_brl"] is None and antes["ptax_venda"] is None  # CA-09.3
    assert antes["sem_ptax"] and not rows[(SEX, 1)]["sem_ptax"]  # marcado como lacuna
    assert rows[(SEX, 2)]["market_price_usd"] is None  # NULL nunca vira zero
    assert rows[(SEX, 2)]["market_price_brl"] is None


def test_mercado_diario_e_dim_data():
    mercado = {r["data"]: r for r in fato_mercado_diario(MARKET, SEX, SEG)}
    assert mercado[DOM]["ptax_compra"] == D("5.0000") and mercado[DOM]["ptax_anterior"]
    assert mercado[SAB]["cdi_taxa_dia"] is None and mercado[SEG]["cdi_taxa_dia"] == D("0.05")
    datas = {r["data"]: r for r in dim_data(MARKET, SEX, SEG)}
    assert [d for d, r in datas.items() if r["fim_de_semana"]] == [SAB, DOM]
    assert datas[SEX]["tem_ptax"] and not datas[SAB]["tem_ptax"]


def test_fator_cdi_composto_so_em_dias_com_taxa():
    fator, pendente = MARKET.fator_cdi(SEX, date(2026, 12, 8))
    assert fator == D("1.0005") * D("1.0005") and not pendente
    _, pendente = MARKET.fator_cdi(SEX, date(2026, 12, 10))  # terça sem taxa
    assert pendente
    assert MARKET.fator_cdi(SEX, SEX) == (D(1), False)


def test_dim_produto_tipos():
    silver = SilverData(
        [produto(3, "Code Card"), produto(1, "Rare"), produto(2)], [preco(SEX, 1, "1")], [], []
    )
    assert [(p["product_id"], p["tipo"]) for p in dim_produto(silver)] == [
        (1, "carta"),
        (2, "selado"),
        (3, "code_card"),
    ]


# Efeitos (CA-10.1, CA-10.2) ----------------------------------------------------------------


def test_efeitos_caso_ca_10_1():
    e = efeitos(D("10"), D("12"), D("5"), D("5.5"))
    assert (e.r_usd, e.r_cambio, e.cruzado, e.r_brl) == (D("0.2"), D("0.1"), D("0.02"), D("0.32"))
    assert e.em_brl == (D("10.0"), D("5.0"), D("1.00"), D("16.00"))


def test_efeitos_somam_o_total_em_pares_aleatorios():
    rng = random.Random(24448)
    for _ in range(500):
        p0, pn = D(rng.randint(1, 100_000)) / 100, D(rng.randint(1, 100_000)) / 100
        f0, fn = D(rng.randint(40_000, 70_000)) / 10_000, D(rng.randint(40_000, 70_000)) / 10_000
        e = efeitos(p0, pn, f0, fn)
        carta, cambio_, cruzado, total = e.em_brl
        assert abs(carta + cambio_ + cruzado - total) <= D("0.01")
        assert abs(total - (pn * fn - p0 * f0)) <= D("0.01")  # CA-10.2


def test_efeitos_exige_base_positiva():
    with pytest.raises(GoldError):
        efeitos(D(0), D(1), D(5), D(5))


def test_fato_efeitos_so_com_preco_em_d0_e_dn():
    silver = SilverData(
        [produto(1), produto(2)],
        [preco(SEX, 1, "10"), preco(SEG, 1, "12"), preco(SEX, 2, "5"), preco(SEG, 2, None)],
        [],
        [],
    )
    rows = fato_efeitos(fato_preco_diario(silver, MARKET), SEX, SEG)
    assert [r["product_id"] for r in rows] == [1]
    assert rows[0]["r_usd"] == D("0.2")


# Filtros (CA-11.1, CA-11.2) ----------------------------------------------------------------


def test_filtros_de_preco_minimo_estrito_e_sem_code_card():
    silver = SilverData(
        [produto(1, "Rare"), produto(2, "Rare"), produto(3, "Rare"), produto(4, "Code Card")],
        [preco(SEX, 1, "1.00"), preco(SEX, 2, "5.00"), preco(SEX, 3, "5.01"), preco(SEX, 4, "50")],
        [],
        [],
    )
    tipos = {p["product_id"]: p["tipo"] for p in dim_produto(silver)}
    precos = fato_preco_diario(silver, MARKET)
    um = {r["product_id"] for r in acima_do_corte(precos, tipos, SEX, D("1"))}
    cinco = {r["product_id"] for r in acima_do_corte(precos, tipos, SEX, D("5"))}
    assert um == {2, 3}  # 1,00 fica fora (estrito); Code Card fora
    assert cinco == {3}
    assert cinco <= um


# Gold sobre a silver real (fixtures) -------------------------------------------------------


def repo_adrs(root):
    adr = root / "docs" / "adr"
    adr.mkdir(parents=True, exist_ok=True)
    for name in ("ADR-008-x.md", "ADR-009-x.md"):
        (adr / name).write_text("# ADR\n\n**Status:** Aprovado\n", encoding="utf-8")
    return root


@pytest.fixture
def silver_real(tmp_path):
    meta = {"collected-at-utc": "2026-12-05T03:54:00+00:00"}
    raw = {
        "raw/tcgplayer/group_id=24448/dt=2026-12-05/products.json": "products",
        "raw/tcgplayer/group_id=24448/dt=2026-12-05/prices.json": "prices",
        "raw/bcb_ptax/group_id=24448/dt=2026-12-05/ptax.json": "ptax",
        "raw/bcb_cdi/group_id=24448/dt=2026-12-05/cdi.json": "cdi",
    }
    objects = [RawObject(k, real_body(v), meta) for k, v in raw.items()]
    layout = RawLayout(raw_prefix="raw/", bcb_include_group_id=True)
    report = rebuild_silver(objects, layout=layout, out_dir=tmp_path / "silver")
    return load_silver(report.local.path)


def estrela(silver):
    market = Market(silver.cambio, silver.cdi)
    precos = fato_preco_diario(silver, market)
    d0, dn = silver.datas_preco()[0], silver.datas_preco()[-1]
    return {
        "dim_produto": dim_produto(silver),
        "dim_data": dim_data(market, d0, dn),
        "fato_mercado_diario": fato_mercado_diario(market, d0, dn),
        "fato_preco_diario": precos,
        "fato_efeitos": fato_efeitos(precos, d0, dn),
    }


def test_gold_real_sem_chaves_orfas_e_deterministica(silver_real):
    t = estrela(silver_real)
    produtos = {p["product_id"] for p in t["dim_produto"]}
    datas = {d["data"] for d in t["dim_data"]}
    for fato in ("fato_preco_diario", "fato_efeitos"):
        assert {r["product_id"] for r in t[fato]} <= produtos  # CA-08.1
    assert {r["data"] for r in t["fato_preco_diario"]} <= datas
    assert {r["data"] for r in t["fato_mercado_diario"]} == datas
    box = next(r for r in t["fato_preco_diario"] if r["product_id"] == 654137)
    assert box["market_price_usd"] == D("369.16")
    assert box["market_price_brl"] == D("369.16") * D("5.6934")
    nulos = [r for r in t["fato_preco_diario"] if r["market_price_usd"] is None]
    assert [r["product_id"] for r in nulos] == [685215]
    again = estrela(silver_real)
    for name, rows in t.items():  # RNF-05: mesma silver, mesmos bytes
        assert to_parquet_bytes(name, rows) == to_parquet_bytes(name, again[name])


def test_carteiras_sobre_a_fixture_real_exigem_adr_008(silver_real, tmp_path):
    with pytest.raises(GoldError, match="fallback requer ADR-008"):
        build_gold(silver_real, taxa_venda=D("0.15"), repo_root=tmp_path)  # CA-15.3
    with pytest.raises(GoldError, match="nenhum selado eleg"):
        build_gold(silver_real, taxa_venda=D("0.15"), repo_root=repo_adrs(tmp_path))


def test_load_silver_sem_precos_falha(tmp_path):
    with pytest.raises(GoldError, match="rebuild-silver"):
        load_silver(tmp_path)
