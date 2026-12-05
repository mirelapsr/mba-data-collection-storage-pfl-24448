"""Testes das T-13, T-14 e T-15: coletores com HTTP falso e S3 simulado.

O HTTP falso devolve as respostas REAIS da T-12 (tests/fixtures/real); as URLs de
teste são fictícias (.invalid) para garantir que nenhum teste acesse a rede.
"""

from datetime import date

import pytest

from conftest import BODIES, BUCKET, FAKE_TEMPLATES, FIXED_NOW, FakeHttp, real_body, snapshot
from pfl.collectors import (
    SourceConfigError,
    SourceUrls,
    build_targets,
    collect_target,
    render_url,
    validate_template,
)
from pfl.http import HttpResponse
from pfl.raw_layout import RawLayout, Source
from pfl.raw_writer import RawWriter

D = date(2026, 12, 5)
URLS = SourceUrls(
    tcgcsv_products=FAKE_TEMPLATES["TCGCSV_PRODUCTS_URL_TEMPLATE"],
    tcgcsv_prices=FAKE_TEMPLATES["TCGCSV_PRICES_URL_TEMPLATE"],
    ptax=FAKE_TEMPLATES["PTAX_URL_TEMPLATE"],
    cdi=FAKE_TEMPLATES["CDI_URL_TEMPLATE"],
)


def collect(target, s3, http):
    return collect_target(
        target,
        http=http,
        writer=RawWriter(s3, BUCKET),
        collection_date=D,
        user_agent="ua-de-teste-pfl-24448",
        timeout=5,
        run_id="run-teste",
        group_id=24448,
        clock=lambda: FIXED_NOW,
    )


def targets_for(source):
    return build_targets([source], D, RawLayout(), URLS)


# Modelos de URL (L3): sem valor padrão, placeholders controlados.


def test_modelo_ausente_vira_erro_de_configuracao_sem_rede():
    targets = build_targets([Source.TCGPLAYER], D, RawLayout(), SourceUrls())
    assert [t.url for t in targets] == [None, None]
    assert "TCGCSV_PRODUCTS_URL_TEMPLATE" in targets[0].config_error


def test_alvo_sem_url_falha_sem_chamar_fonte_nem_armazenamento(s3):
    http = FakeHttp()
    target = build_targets([Source.CDI], D, RawLayout(), SourceUrls())[0]
    outcome = collect(target, s3, http)
    assert outcome.status == "failed"
    assert "CDI_URL_TEMPLATE" in outcome.error
    assert http.calls == []


@pytest.mark.parametrize("template", ["https://x.invalid/{desconhecido}", "https://x.invalid/{}"])
def test_placeholder_desconhecido_e_recusado(template):
    with pytest.raises(SourceConfigError):
        validate_template("PTAX_URL_TEMPLATE", template)


def test_janela_de_datas_nos_tres_formatos():
    url = render_url(
        "https://x.invalid/?a={start_iso}&b={end_iso}&c={start_br}&d={end_br}"
        "&e={start_us}&f={end_us}&g={date_iso}&h={group_id}",
        collection_date=D,
        window_days=7,
        group_id=24448,
    )
    assert url == (
        "https://x.invalid/?a=2026-11-29&b=2026-12-05&c=29/11/2026&d=05/12/2026"
        "&e=11-29-2026&f=12-05-2026&g=2026-12-05&h=24448"
    )


# T-13: TCGCSV (produtos e preços do group_id 24448).


def test_tcgcsv_sucesso_grava_bruto_com_metadados_e_user_agent(s3):
    http = FakeHttp()
    outcomes = [collect(t, s3, http) for t in targets_for(Source.TCGPLAYER)]
    assert [o.status for o in outcomes] == ["created", "created"]
    keys = set(snapshot(s3))
    assert keys == {
        "tcg/raw/tcgplayer/group_id=24448/dt=2026-12-05/products.json",
        "tcg/raw/tcgplayer/group_id=24448/dt=2026-12-05/prices.json",
    }
    obj = s3.get_object(Bucket=BUCKET, Key=outcomes[0].key)
    assert obj["Body"].read() == BODIES["produtos"]  # bruto como recebido
    assert obj["ContentType"] == "application/json"
    meta = obj["Metadata"]
    assert meta["source"] == "tcgplayer"
    assert meta["collection-date"] == "2026-12-05"
    assert meta["http-status"] == "200"
    assert meta["group-id"] == "24448"
    assert meta["sha256"] == outcomes[0].sha256
    assert all(h["User-Agent"] == "ua-de-teste-pfl-24448" for _, h in http.calls)
    assert http.calls[0][0] == "https://fonte-tcg.invalid/24448/produtos"


@pytest.mark.parametrize(
    ("response", "error"),
    [
        (HttpResponse(503, b"indisponivel"), "HTTP 503"),
        (HttpResponse(404, b""), "HTTP 404"),
        (HttpResponse(200, b""), "corpo vazio"),
        (HttpResponse(200, b"<html>nao e json</html>"), "JSON"),
        (HttpResponse(200, b'{"truncado": [1, 2'), "JSON"),
        (TimeoutError("tempo esgotado"), "TimeoutError"),
    ],
)
def test_tcgcsv_erro_ou_corpo_invalido_nao_grava_nada(s3, response, error):
    http = FakeHttp({"/produtos": response})
    outcome = collect(targets_for(Source.TCGPLAYER)[0], s3, http)
    assert outcome.status == "failed"
    assert error in outcome.error
    assert snapshot(s3) == {}


def test_ja_coletado_nao_chama_a_fonte(s3):
    target = targets_for(Source.TCGPLAYER)[0]
    collect(target, s3, FakeHttp())
    before = snapshot(s3)
    http = FakeHttp()
    outcome = collect(target, s3, http)
    assert outcome.status == "already_exists"
    assert http.calls == []
    assert snapshot(s3) == before


def test_falha_do_armazenamento_vira_resultado_sem_excecao(s3):
    class Broken:
        def head_object(self, **_):
            raise ConnectionError("sem conexão (simulado)")

    outcome = collect_target(
        targets_for(Source.CDI)[0],
        http=FakeHttp(),
        writer=RawWriter(Broken(), BUCKET),
        collection_date=D,
        user_agent="ua",
        timeout=5,
        run_id="r",
        group_id=24448,
    )
    assert outcome.status == "failed"
    assert outcome.error.startswith("armazenamento: ConnectionError")


# T-14: PTAX com janela de datas.


def test_ptax_dia_util_grava_objeto_com_janela(s3):
    http = FakeHttp()
    outcome = collect(targets_for(Source.PTAX)[0], s3, http)
    assert outcome.status == "created"
    assert outcome.key == "tcg/raw/bcb_ptax/dt=2026-12-05/ptax.json"
    assert http.calls[0][0] == "https://fonte-bcb.invalid/ptax?ini=11-29-2026&fim=12-05-2026"


def test_ptax_sem_boletim_grava_bruto_como_recebido_sem_erro(s3):
    sem_boletim = real_body("ptax_sem_boletim")  # resposta real de um fim de semana
    http = FakeHttp({"/ptax": HttpResponse(200, sem_boletim)})
    outcome = collect(targets_for(Source.PTAX)[0], s3, http)
    assert outcome.status == "created"
    assert outcome.error is None
    assert s3.get_object(Bucket=BUCKET, Key=outcome.key)["Body"].read() == sem_boletim


# T-15: CDI (SGS 12) com janela de datas.


def test_cdi_grava_objeto_com_metadados(s3):
    http = FakeHttp()
    outcome = collect(targets_for(Source.CDI)[0], s3, http)
    assert outcome.status == "created"
    assert outcome.key == "tcg/raw/bcb_cdi/dt=2026-12-05/cdi.json"
    meta = s3.head_object(Bucket=BUCKET, Key=outcome.key)["Metadata"]
    assert meta["source"] == "cdi"
    assert meta["source-url"] == "https://fonte-bcb.invalid/cdi?ini=29/11/2026&fim=05/12/2026"
