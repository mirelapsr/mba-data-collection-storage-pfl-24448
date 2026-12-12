"""Testes das carteiras (T-27 a T-33, ADR-008 e ADR-009) com dados sintéticos.

Sem rede, sem RustFS e sem escrita remota.
"""

import io
import urllib.request
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest

from pfl.carteiras import (
    CAPITAL,
    STATUS_BLOQUEADA,
    CarteiraError,
    ItemD0,
    Precos,
    adr_aprovado,
    alocar_cesta_raras,
    alocar_dolar,
    alocar_propria,
    alocar_selado,
    avaliar,
    itens_d0,
    simular,
)
from pfl.cli import EXIT_FAILURE, main
from pfl.config import load_settings
from pfl.gold import Market

REPO = Path(__file__).resolve().parents[1]
SEX, SAB, DOM, SEG = date(2026, 12, 4), date(2026, 12, 5), date(2026, 12, 6), date(2026, 12, 7)


def item(pid, brl, tipo="carta", nome=None, numero=None, acab="Holofoil", ptax="5"):
    brl = D(brl)
    return ItemD0(pid, acab, tipo, nome or f"P{pid}", numero, brl / D(ptax), brl)


def sem_adr(_root, _numero):
    return False


def com_adr(_root, _numero):
    return True


# ADR presente e aprovado -----------------------------------------------------------------


def test_adr_aprovado_exige_linha_de_status(tmp_path):
    adr = tmp_path / "docs" / "adr"
    adr.mkdir(parents=True)
    assert not adr_aprovado(tmp_path, "ADR-009")
    (adr / "ADR-009-x.md").write_text("# ADR\n**Status:** Proposto\n", encoding="utf-8")
    assert not adr_aprovado(tmp_path, "ADR-009")
    (adr / "ADR-009-x.md").write_text("# ADR\n**Status:** Aprovado (aluna)\n", encoding="utf-8")
    assert adr_aprovado(tmp_path, "ADR-009")
    assert not adr_aprovado(tmp_path, "ADR-008")


def test_adrs_reais_do_repositorio_estao_aprovados():
    assert adr_aprovado(REPO, "ADR-008")
    assert adr_aprovado(REPO, "ADR-009")


# selado (CA-15.2, CA-15.3, ADR-008) ------------------------------------------------------


def test_selado_booster_box_em_unidades_inteiras():
    aloc = alocar_selado([item(654137, "300", "selado")], adr008=False)
    assert [(p.product_id, p.unidades) for p in aloc.posicoes] == [(654137, 3)]
    assert aloc.caixa_inicial == D("100") and not aloc.fallback_usado  # CA-15.2


@pytest.mark.parametrize("itens", [[item(654137, "1200", "selado")], []])
def test_selado_sem_adr_008_falha_com_mensagem_explicita(itens):
    with pytest.raises(CarteiraError, match="fallback requer ADR-008"):  # CA-15.3
        alocar_selado(itens, adr008=False)


def test_selado_fallback_adr_008_maior_selado_que_cabe_com_desempate():
    itens = [
        item(654137, "1200", "selado"),
        item(2002, "900", "selado"),
        item(2001, "900", "selado"),  # empate: menor productId vence
        item(2003, "1100", "selado"),  # acima do orçamento
        item(3001, "950", "carta"),  # não é selado
        item(2004, "50", "selado"),
    ]
    aloc = alocar_selado(itens, adr008=True)
    assert [(p.product_id, p.unidades) for p in aloc.posicoes] == [(2001, 1)]
    assert aloc.caixa_inicial == D("100") and aloc.fallback_usado
    assert "fallback ADR-008" in aloc.detalhe


def test_selado_fallback_sem_elegivel_falha():
    with pytest.raises(CarteiraError, match="nenhum selado elegível"):
        alocar_selado([item(654137, "1200", "selado"), item(2001, "1001", "selado")], True)


# cesta_raras (CA-15.5) -------------------------------------------------------------------


def test_cesta_raras_dez_maiores_r100_cada():
    itens = [item(100 + i, str(200 - i), "carta") for i in range(8)]  # R$ 200..193
    itens += [item(301, "150"), item(300, "30"), item(302, "30")]  # 302 empata e sai
    itens += [item(900, "5000", "selado"), item(901, "4000", "code_card")]
    aloc = alocar_cesta_raras(itens)
    por_id = {p.product_id: p for p in aloc.posicoes}
    assert len(por_id) == 10 and 302 not in por_id and 900 not in por_id and 901 not in por_id
    assert por_id[300].unidades == 3  # R$ 30 → 3 unidades e R$ 10 de caixa
    assert por_id[301].unidades == 0  # R$ 150 → 0 unidades e R$ 100 de caixa
    assert aloc.caixa_inicial == CAPITAL - sum(p.custo_brl for p in aloc.posicoes)


def test_cesta_raras_exige_dez_cartas():
    with pytest.raises(CarteiraError):
        alocar_cesta_raras([item(1, "10")])


# propria (ADR-009, CA-16.1) --------------------------------------------------------------


def test_propria_bloqueada_sem_adr_009():
    aloc = alocar_propria([item(1, "10", numero="125/094", nome="Mega Charizard X ex")], False)
    assert aloc.status == STATUS_BLOQUEADA and not aloc.posicoes
    assert avaliar(aloc, None, None, SEX, SEG, D("0.15")) == []


def test_propria_regra_do_adr_009():
    itens = [
        item(10, "500", nome="Mega Charizard X ex - 125/094", numero="125/094"),
        item(
            10,
            "450",
            nome="Mega Charizard X ex - 125/094",
            numero="125/094",
            acab="Reverse Holofoil",
        ),
        item(11, "5", "code_card", nome="Mega Charizard X ex - 130/094", numero="130/094"),
        item(12, "100", nome="Toxtricity - 103/094", numero="103/094"),
        item(13, "9", nome="Outra - 096/094", numero="096/094"),  # número igual, nome não
        item(14, "33.33", nome="Nymble - 096/094", numero="096/094"),
        item(15, "1", nome="Zacian - 045/094", numero="045/094"),  # número diferente
    ]
    aloc = alocar_propria(sorted(itens, key=lambda i: (i.product_id, i.acabamento)), True)
    got = [(p.product_id, p.acabamento, p.unidades) for p in aloc.posicoes]
    # N = 3 (125, 103 e 096); cota = 1000/3 truncada = R$ 333,33
    assert got == [(10, "Holofoil", 0), (12, "Holofoil", 3), (14, "Holofoil", 10)]
    assert aloc.caixa_inicial == D("1000") - D("300") - D("333.30")
    assert "cota R$ 333.33" in aloc.detalhe and "130/094" in aloc.detalhe


def test_propria_sem_nenhuma_carta_elegivel_falha():
    with pytest.raises(CarteiraError):
        alocar_propria([item(1, "10")], True)


def test_itens_d0_ignora_preco_nulo():
    produtos = [{"product_id": 1, "tipo": "carta", "nome": "A", "numero": "1"}]
    precos = [
        {
            "data": SEX,
            "product_id": 1,
            "acabamento": "Normal",
            "market_price_usd": None,
            "market_price_brl": None,
        },
        {
            "data": SEX,
            "product_id": 1,
            "acabamento": "Holofoil",
            "market_price_usd": D("2"),
            "market_price_brl": D("10"),
        },
        {
            "data": SAB,
            "product_id": 1,
            "acabamento": "Normal",
            "market_price_usd": D("3"),
            "market_price_brl": D("15"),
        },
    ]
    assert [(i.acabamento, i.preco_brl) for i in itens_d0(precos, produtos, SEX)] == [
        ("Holofoil", D("10"))
    ]


def test_dolar_em_centavos_de_dolar_com_sobra_no_caixa():
    aloc = alocar_dolar(D("5.6934"))
    assert aloc.usd == D("175.64")
    assert aloc.usd * D("5.6934") + aloc.caixa_inicial == CAPITAL


# Simulação integrada (CA-15.1, CA-15.4, CA-17.1, CA-17.2, CA-16.1) -------------------------

MARKET = Market(
    [
        {
            "data": SEX,
            "cotacao_compra": D("4.9"),
            "cotacao_venda": D("5.0"),
            "boletim": "Fechamento",
        },
        {
            "data": SEG,
            "cotacao_compra": D("5.4"),
            "cotacao_venda": D("5.5"),
            "boletim": "Fechamento",
        },
    ],
    [{"data": SEX, "taxa_dia": D("0.05")}, {"data": SEG, "taxa_dia": D("0.05")}],
)


def universo():
    produtos = [{"product_id": 654137, "tipo": "selado", "nome": "Booster Box", "numero": None}]
    produtos += [
        {"product_id": 700 + i, "tipo": "carta", "nome": f"Carta {i}", "numero": f"{i:03d}/094"}
        for i in range(10)
    ]
    produtos.append(
        {"product_id": 800, "tipo": "carta", "nome": "Zacian - 100/094", "numero": "100/094"}
    )
    usd = {654137: D("60"), 800: D("4")} | {700 + i: D(10 + i) for i in range(10)}
    precos = []
    for d, fator, ptax in ((SEX, D(1), D("5.0")), (SEG, D("1.1"), D("5.5"))):
        for pid, p in usd.items():
            if d == SEG and pid == 800:
                continue  # sem preço em DN: carry-forward
            precos.append(
                {
                    "data": d,
                    "product_id": pid,
                    "acabamento": "Holofoil",
                    "market_price_usd": p * fator,
                    "market_price_brl": p * fator * ptax,
                }
            )
    return precos, produtos


def rodar(taxa="0.15", adr=com_adr, **kw):
    precos, produtos = universo()
    return simular(
        precos, produtos, MARKET, taxa_venda=D(taxa), repo_root=REPO, adr_check=adr, **kw
    )


def test_d0_e_dn_derivados_e_valor_inicial_de_1000():
    sim = rodar()
    assert (sim.d0, sim.dn) == (SEX, SEG)  # P07
    for a in sim.alocacoes:  # CA-15.1: custo pela PTAX de venda + caixa = R$ 1.000,00
        custo = sum((p.custo_brl for p in a.posicoes), D(0)) + a.usd * D("5.0")
        assert custo + a.caixa_inicial == CAPITAL, a.carteira
    selado = sim.alocacoes[0]
    assert [(p.product_id, p.unidades) for p in selado.posicoes] == [(654137, 3)]
    assert selado.caixa_inicial == D("100")


def test_caixa_rende_cdi_composto_ca_15_4():
    sim = rodar()
    cdi = {r["data"]: r for r in sim.diario if r["carteira"] == "cdi" and r["taxa_venda"] == D(0)}
    esperado = D(1000)
    for d in (SEX, SAB, DOM, SEG):
        assert cdi[d]["caixa_brl"] == esperado
        if d == SEX:  # só a taxa de sexta remunera até segunda
            esperado *= D("1.0005")
    assert cdi[SEG]["valor_ativos_brl"] == 0


def test_dolar_reconverte_pela_ptax_de_compra_diaria():
    sim = rodar()
    dolar = {
        r["data"]: r for r in sim.diario if r["carteira"] == "dolar" and r["taxa_venda"] == D(0)
    }
    usd = sim.alocacoes[3].usd
    assert dolar[SEX]["valor_ativos_brl"] == usd * D("4.9")
    assert dolar[SAB]["valor_ativos_brl"] == usd * D("4.9") and dolar[SAB]["ptax_anterior"]
    assert dolar[SEG]["valor_ativos_brl"] == usd * D("5.4")


def test_taxa_de_venda_e_cenarios_ca_17():
    sim = rodar()
    fim = {(r["carteira"], r["taxa_venda"]): r for r in sim.diario if r["data"] == SEG}
    for c in ("selado", "cesta_raras", "propria"):
        com, sem = fim[(c, D("0.15"))], fim[(c, D(0))]
        assert com["valor_ativos_brl"] == sem["valor_ativos_brl"] * D("0.85")  # CA-17.1
        assert com["caixa_brl"] == sem["caixa_brl"]
    for c in ("dolar", "cdi"):  # isentas
        assert fim[(c, D("0.15"))]["valor_brl"] == fim[(c, D(0))]["valor_brl"]
    outra = rodar(taxa="0.10")  # CA-17.2
    assert {r["taxa_venda"] for r in outra.diario} == {D("0.10"), D(0)}


def test_carry_forward_marcado_quando_falta_preco():
    sim = rodar()
    propria = {
        r["data"]: r for r in sim.diario if r["carteira"] == "propria" and r["taxa_venda"] == D(0)
    }
    assert propria[SAB]["carry_forward"] and propria[SEG]["carry_forward"]  # 800 sem preço em DN
    assert not propria[SEX]["carry_forward"]
    pos = sim.alocacoes[2].posicoes[0]
    assert (pos.product_id, pos.unidades) == (800, 50)  # N = 1: R$ 1.000 / R$ 20


def test_propria_bloqueada_e_as_outras_simuladas_ca_16_1():
    sim = rodar(adr=lambda _r, numero: numero != "ADR-009")
    carteiras = {r["carteira"] for r in sim.diario}
    assert carteiras == {"selado", "cesta_raras", "dolar", "cdi"}
    status = {d["carteira"]: d["status"] for d in sim.dim_carteira()}
    assert status["propria"] == STATUS_BLOQUEADA


def test_contrato_gold_turma_rf_18():
    sim = rodar()
    rows = sim.gold_turma(D("0.15"))
    assert rows and all(
        list(r) == ["data", "group_id", "carteira", "valor_brl", "retorno_acumulado", "taxa_venda"]
        for r in rows
    )
    assert {r["taxa_venda"] for r in rows} == {0.15}
    assert all(r["retorno_acumulado"] == r["valor_brl"] / 1000.0 - 1 for r in rows)
    assert len(rows) == 5 * 4


def test_sem_precos_ou_sem_ptax_falha_com_mensagem():
    with pytest.raises(Exception, match="D0 e DN"):
        simular([], [], MARKET, taxa_venda=D("0.15"), repo_root=REPO)
    precos, produtos = universo()
    with pytest.raises(Exception, match="sem PTAX"):
        simular(precos, produtos, Market([], []), taxa_venda=D("0.15"), repo_root=REPO)


def test_precos_carry_forward_nunca_usa_data_futura():
    idx = Precos([{"data": SEG, "product_id": 1, "acabamento": "N", "market_price_usd": D(2)}])
    assert idx.em(1, "N", SEX) == (None, False)
    assert idx.em(1, "N", SEG) == (D(2), False)
    assert idx.em(1, "N", date(2026, 12, 9)) == (D(2), True)


# CLI build-gold (local, sem rede e sem RustFS) ----------------------------------------------


def test_cli_build_gold_sem_silver_falha_sem_tocar_rede(settings_env, tmp_path, monkeypatch):
    def proibido(*_a, **_k):
        raise AssertionError("build-gold não pode acessar rede nem RustFS")

    monkeypatch.setattr(urllib.request, "urlopen", proibido)
    out = io.StringIO()
    code = main(
        ["build-gold", "--silver-dir", str(tmp_path / "s"), "--out-dir", str(tmp_path / "g")],
        settings_loader=lambda: load_settings(env_file=None),
        client_factory=proibido,
        out=out,
    )
    assert code == EXIT_FAILURE and "rebuild-silver" in out.getvalue()
    assert not (tmp_path / "g").exists()


# build_gold + gravação local -------------------------------------------------------------


def silver_sintetica():
    from pfl.gold import SilverData

    precos, produtos = universo()
    prod = [
        {
            "product_id": p["product_id"],
            "nome": p["nome"],
            "raridade": None if p["tipo"] == "selado" else "Rare",
            "numero": p["numero"],
            "image_url": None,
            "url": f"https://tcg/{p['product_id']}",
        }
        for p in produtos
    ]
    preco = [
        {
            "data": r["data"],
            "product_id": r["product_id"],
            "acabamento": r["acabamento"],
            "market_price": r["market_price_usd"],
            "chave_raw": "raw/x",
        }
        for r in precos
    ]
    cambio = [
        {
            "data": SEX,
            "cotacao_compra": D("4.9"),
            "cotacao_venda": D("5.0"),
            "boletim": "Fechamento",
        },
        {
            "data": SEG,
            "cotacao_compra": D("5.4"),
            "cotacao_venda": D("5.5"),
            "boletim": "Fechamento",
        },
    ]
    cdi = [{"data": SEX, "taxa_dia": D("0.05")}, {"data": SEG, "taxa_dia": D("0.05")}]
    return SilverData(prod, preco, cambio, cdi)


def test_build_gold_grava_parquet_local_atomico_e_deterministico(tmp_path):
    import pyarrow as pa
    import pyarrow.parquet as pq

    from pfl.gold_io import SCHEMAS, build_gold, table_path, write_local

    result = build_gold(silver_sintetica(), taxa_venda=D("0.15"), repo_root=REPO)
    out = write_local(result, tmp_path / "gold")
    hashes = {}
    for table in SCHEMAS:
        path = table_path(out, table)
        assert pq.read_schema(path).equals(SCHEMAS[table]), table
        hashes[table] = path.read_bytes()
    turma = pq.read_table(table_path(out, "carteira_turma"))
    assert turma.schema.field("group_id").type == pa.int32()
    assert turma.schema.field("valor_brl").type == pa.float64()
    assert set(turma.column("taxa_venda").to_pylist()) == {0.15}

    again = write_local(build_gold(silver_sintetica(), taxa_venda=D("0.15"), repo_root=REPO), out)
    assert {t: table_path(again, t).read_bytes() for t in SCHEMAS} == hashes  # RNF-05
    assert [p.name for p in tmp_path.iterdir()] == ["gold"]  # sem temporários sobrando


def test_duckdb_le_a_gold_sem_chaves_orfas_ca_08_1(tmp_path):
    import duckdb

    from pfl.gold_io import build_gold, table_path, write_local

    out = write_local(
        build_gold(silver_sintetica(), taxa_venda=D("0.15"), repo_root=REPO), tmp_path / "gold"
    )

    def p(table):
        return table_path(out, table).as_posix()

    con = duckdb.connect()
    orfaos = con.execute(
        f"""
        SELECT
          (SELECT count(*) FROM read_parquet('{p("fato_preco_diario")}') f
             LEFT JOIN read_parquet('{p("dim_produto")}') d USING (product_id)
             WHERE d.product_id IS NULL)
        + (SELECT count(*) FROM read_parquet('{p("fato_preco_diario")}') f
             LEFT JOIN read_parquet('{p("dim_data")}') d USING (data)
             WHERE d.data IS NULL)
        + (SELECT count(*) FROM read_parquet('{p("fato_carteira_diaria")}') f
             LEFT JOIN read_parquet('{p("dim_carteira")}') d USING (carteira)
             WHERE d.carteira IS NULL)
        + (SELECT count(*) FROM read_parquet('{p("fato_alocacao")}') f
             LEFT JOIN read_parquet('{p("dim_produto")}') d USING (product_id)
             WHERE d.product_id IS NULL)
        """
    ).fetchone()[0]
    assert orfaos == 0
    valor_d0 = con.execute(
        f"""SELECT carteira, valor_brl FROM read_parquet('{p("fato_carteira_diaria")}')
            WHERE data = DATE '2026-12-04' AND taxa_venda = 0 AND carteira = 'cdi'"""
    ).fetchall()
    assert valor_d0 == [("cdi", D("1000.000000"))]


def test_cli_build_gold_usa_sale_fee_rate_da_configuracao_ca_17_2(
    settings_env, tmp_path, monkeypatch
):
    import pyarrow.parquet as pq

    import pfl.cli
    from pfl.gold_io import table_path

    monkeypatch.setenv("SALE_FEE_RATE", "0.10")  # valor fictício de teste
    monkeypatch.setattr(pfl.cli, "current_silver_dir", lambda path: path)
    monkeypatch.setattr(pfl.cli, "load_silver", lambda _path: silver_sintetica())

    def proibido(*_a, **_k):
        raise AssertionError("build-gold não pode acessar rede nem RustFS")

    monkeypatch.setattr(urllib.request, "urlopen", proibido)
    out = io.StringIO()
    gold = tmp_path / "gold"
    code = main(
        ["build-gold", "--repo-root", str(REPO), "--out-dir", str(gold)],
        settings_loader=lambda: load_settings(env_file=None),
        client_factory=proibido,
        out=out,
    )
    assert code == 0, out.getvalue()
    taxas = set(
        pq.read_table(table_path(gold, "fato_carteira_diaria")).column("taxa_venda").to_pylist()
    )
    assert taxas == {D("0.10"), D("0")}  # com taxa = parâmetro; sem taxa = 0
    turma = pq.read_table(table_path(gold, "carteira_turma")).column("taxa_venda").to_pylist()
    assert set(turma) == {0.10}
    assert "selado: ok" in out.getvalue() and "propria: ok" in out.getvalue()
