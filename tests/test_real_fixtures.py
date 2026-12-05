"""Testes da T-12: as respostas reais conferem com o contrato documentado.

As fixtures em tests/fixtures/real foram obtidas em 2026-12-05 (ver docs/fontes.md).
Nenhum teste acessa a rede.
"""

import json
from datetime import date

import pytest

from conftest import BUCKET, FIXED_NOW, FakeHttp, real_body, snapshot
from pfl import sources
from pfl.collectors import build_targets, collect_target, render_url, validate_envelope
from pfl.http import HttpResponse
from pfl.raw_layout import RawLayout, Source
from pfl.raw_writer import RawWriter

D = date(2026, 12, 4)


def load(name):
    return json.loads(real_body(name))


def ext(product):
    return {e["name"]: e["value"] for e in product["extendedData"]}


# TCGCSV (T-13)


def test_tcgcsv_envelope_e_campos_de_produto():
    data = load("products")
    assert validate_envelope(Source.TCGPLAYER, data) is None
    assert data["success"] is True and data["errors"] == []
    for product in data["results"]:
        assert product["groupId"] == 24448
        assert product["categoryId"] == sources.TCGCSV_POKEMON_CATEGORY_ID
        for field in ("productId", "name", "imageUrl", "url", "extendedData"):
            assert field in product
        assert product["url"].startswith("https://www.tcgplayer.com/product/")
        assert product["imageUrl"].startswith("https://tcgplayer-cdn.tcgplayer.com/product/")


def test_tcgcsv_precos_sem_total_items_e_com_chave_composta():
    data = load("prices")
    assert validate_envelope(Source.TCGPLAYER, data) is None
    assert "totalItems" not in data  # documentado em https://tcgcsv.com/docs
    fields = {"productId", "lowPrice", "midPrice", "highPrice", "marketPrice"}
    fields |= {"directLowPrice", "subTypeName"}
    assert all(set(r) == fields for r in data["results"])


def test_l15_code_card_identificado_pela_raridade():
    code_cards = [p for p in load("products")["results"] if ext(p).get("Rarity") == "Code Card"]
    assert [p["productId"] for p in code_cards] == [664060]


def test_l20_booster_box_e_um_produto_selado_sem_raridade():
    box = [p for p in load("products")["results"] if p["productId"] == 654137]
    assert box and box[0]["name"] == "Phantasmal Flames Booster Box"
    assert "Rarity" not in ext(box[0])


def test_lacunas_reais_preco_ausente_e_market_nulo():
    prices = load("prices")["results"]
    priced = {p["productId"] for p in prices}
    assert 688345 not in priced  # produto sem nenhum preço no dia
    assert any(p["productId"] == 685215 and p["marketPrice"] is None for p in prices)


# PTAX (T-14)


def test_ptax_fechamento_igual_a_cotacao_dolar_periodo():
    moeda = load("ptax")["value"]
    dolar = load("ptax_dolar")["value"]
    fechamento = [
        {k: r[k] for k in ("cotacaoCompra", "cotacaoVenda", "dataHoraCotacao")}
        for r in moeda
        if r["tipoBoletim"] == "Fechamento"
    ]
    assert fechamento == dolar
    assert {r["tipoBoletim"] for r in moeda} == {
        "Abertura",
        "Intermediário",
        "Fechamento",
    }


def test_ptax_sem_boletim_e_lista_vazia_valida():
    data = load("ptax_sem_boletim")
    assert data["value"] == []
    assert validate_envelope(Source.PTAX, data) is None


# CDI (T-15)


def test_cdi_lista_de_data_e_valor_como_texto():
    data = load("cdi")
    assert validate_envelope(Source.CDI, data) is None
    assert all(isinstance(r["valor"], str) and len(r["data"]) == 10 for r in data)


def test_cdi_404_sem_dados_nao_grava_e_explica(s3):
    http = FakeHttp({"/cdi": HttpResponse(404, real_body("cdi_404"))})
    target = build_targets(
        [Source.CDI], D, RawLayout(), _urls(cdi="https://fonte-bcb.invalid/cdi")
    )[0]
    outcome = collect_target(
        target,
        http=http,
        writer=RawWriter(s3, BUCKET),
        collection_date=D,
        user_agent="ua",
        timeout=5,
        run_id="r",
        group_id=24448,
        clock=lambda: FIXED_NOW,
    )
    assert outcome.status == "failed"
    assert "SGS sem dados na janela" in outcome.error
    assert snapshot(s3) == {}


@pytest.mark.parametrize(
    ("source", "body", "error"),
    [
        (Source.TCGPLAYER, {"success": False, "errors": ["x"], "results": []}, "success"),
        (Source.TCGPLAYER, {"success": True}, "results"),
        (Source.PTAX, {"@odata.context": "x"}, "value"),
        (Source.CDI, {"erro": {}}, "data, valor"),
        (Source.CDI, [{"data": "01/12/2026"}], "data, valor"),
    ],
)
def test_envelope_invalido_e_recusado(source, body, error):
    assert error in validate_envelope(source, body)


# URLs confirmadas (pfl.sources) geram exatamente as consultas feitas na T-12.


def _urls(**overrides):
    from pfl.collectors import SourceUrls

    base = {
        "tcgcsv_products": sources.TCGCSV_PRODUCTS_URL_TEMPLATE,
        "tcgcsv_prices": sources.TCGCSV_PRICES_URL_TEMPLATE,
        "ptax": sources.PTAX_URL_TEMPLATE,
        "cdi": sources.CDI_URL_TEMPLATE,
    }
    return SourceUrls(**{**base, **overrides})


def test_urls_confirmadas_reproduzem_as_consultas_da_t12():
    kwargs = {"collection_date": D, "window_days": 7, "group_id": 24448}
    assert render_url(sources.TCGCSV_PRODUCTS_URL_TEMPLATE, **kwargs) == (
        "https://tcgcsv.com/tcgplayer/3/24448/products"
    )
    assert render_url(sources.TCGCSV_PRICES_URL_TEMPLATE, **kwargs) == (
        "https://tcgcsv.com/tcgplayer/3/24448/prices"
    )
    assert render_url(sources.PTAX_URL_TEMPLATE, **kwargs) == (
        "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
        "CotacaoMoedaPeriodo(moeda=@moeda,dataInicial=@dataInicial,"
        "dataFinalCotacao=@dataFinalCotacao)"
        "?@moeda='USD'&@dataInicial='11-28-2026'&@dataFinalCotacao='12-04-2026'&$format=json"
    )
    assert render_url(sources.CDI_URL_TEMPLATE, **kwargs) == (
        "https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados"
        "?formato=json&dataInicial=28/11/2026&dataFinal=04/12/2026"
    )
