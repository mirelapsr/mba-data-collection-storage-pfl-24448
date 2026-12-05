"""Testes da T-16 (CLI `collect`) e da preparação da T-17 (`storage-check`).

Integração com moto e HTTP falso. O cliente S3 é injetado; nada vai para o RustFS.
"""

import io
import json
from datetime import timedelta

import pytest
from botocore.exceptions import ClientError

from conftest import (
    FAKE_ACCESS,
    FAKE_SECRET,
    FIXED_NOW,
    FakeHttp,
    snapshot,
)
from pfl.cli import EXIT_ALREADY_COLLECTED, EXIT_FAILURE, EXIT_OK, EXIT_USAGE, main
from pfl.config import ConfigError, load_settings
from pfl.http import HttpResponse


class Clock:
    def __init__(self):
        self.now = FIXED_NOW

    def __call__(self):
        self.now += timedelta(seconds=1)
        return self.now


def run(argv, *, s3=None, http=None, factory_calls=None, sleeps=None):
    out = io.StringIO()
    sleeps = [] if sleeps is None else sleeps

    def factory(_settings):
        if factory_calls is not None:
            factory_calls.append(1)
        return s3

    code = main(
        argv,
        settings_loader=lambda: load_settings(env_file=None),
        client_factory=factory,
        http=http or FakeHttp(),
        clock=Clock(),
        out=out,
        sleep=sleeps.append,
    )
    return code, out.getvalue()


def assert_no_secrets(text):
    assert FAKE_ACCESS not in text
    assert FAKE_SECRET not in text


# Modo padrão: só o plano, sem rede e sem armazenamento.


def test_dry_run_nao_acessa_rede_nem_armazenamento(settings_env, tmp_path):
    http, calls = FakeHttp(), []
    code, out = run(["collect", "--date", "2026-12-05"], http=http, factory_calls=calls)
    assert code == EXIT_OK
    assert http.calls == [] and calls == []
    assert "raw/tcgplayer/group_id=24448/dt=2026-12-05/products.json" in out
    assert "raw/bcb_cdi/group_id=24448/dt=2026-12-05/cdi.json" in out
    assert not (tmp_path / ".pfl").exists()
    assert_no_secrets(out)


def test_modelo_vazio_usa_url_confirmada_na_t12(settings_env, monkeypatch):
    monkeypatch.setenv("PTAX_URL_TEMPLATE", "")
    settings = load_settings(env_file=None)
    assert settings.ptax_url_template.startswith(
        "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaPeriodo("
    )
    code, _ = run(["collect", "--date", "2026-12-05"])
    assert code == EXIT_OK


def test_intervalo_entre_requisicoes(settings_env, s3):
    sleeps = []
    run(["collect", "--date", "2026-12-05", "--allow-remote-write"], s3=s3, sleeps=sleeps)
    assert sleeps == [0.25, 0.25, 0.25]  # 4 alvos, pausa entre eles


def test_data_padrao_usa_o_fuso_configurado(settings_env, monkeypatch):
    # FIXED_NOW = 2026-12-05 15:00 UTC; com +12h já é dia 06.
    monkeypatch.setenv("COLLECTION_UTC_OFFSET_HOURS", "12")
    _, out = run(["collect", "--source", "cdi"])
    assert "dt=2026-12-06" in out


def test_erro_de_configuracao_sai_com_2_sem_segredos(settings_env, monkeypatch):
    monkeypatch.setenv("TCG_GROUP_ID", "1")
    code, out = run(["collect"])
    assert code == EXIT_USAGE
    assert "TCG_GROUP_ID" in out
    assert_no_secrets(out)


# T-16, critério 1: duas execuções em D (CA-04.1, CA-04.3).


def test_collect_duas_vezes_mesma_listagem_e_etags(settings_env, s3, tmp_path):
    argv = ["collect", "--date", "2026-12-05", "--allow-remote-write"]
    http1 = FakeHttp()
    code1, out1 = run(argv, s3=s3, http=http1)
    first = snapshot(s3)
    assert code1 == EXIT_OK
    assert len(first) == 4
    assert len(http1.calls) == 4

    http2 = FakeHttp()
    code2, out2 = run(argv, s3=s3, http=http2)
    assert code2 == EXIT_ALREADY_COLLECTED
    assert snapshot(s3) == first  # mesmas chaves, ETags e datas
    assert http2.calls == []  # a fonte não é chamada de novo
    assert out2.count("  already_exists ") == 4
    assert_no_secrets(out1 + out2)

    manifests = list((tmp_path / ".pfl" / "manifests").glob("2026-12-05_*.json"))
    assert len(manifests) == 2
    texts = [m.read_text(encoding="utf-8") for m in manifests]
    datas = [json.loads(t) for t in texts]
    counts = [d["counts"] for d in datas]
    assert {"created": 4} in counts
    assert {"already_exists": 4} in counts
    assert all(d["mode"] == "write" for d in datas)
    assert_no_secrets("".join(texts))


# T-16, critério 2: falha em D e reexecução que grava uma única vez (CA-04.2).


def test_falha_parcial_e_reexecucao_grava_uma_unica_vez(settings_env, s3):
    argv = ["collect", "--date", "2026-12-05", "--allow-remote-write"]
    code1, out1 = run(argv, s3=s3, http=FakeHttp({"/precos": HttpResponse(503, b"")}))
    assert code1 == EXIT_FAILURE
    assert "HTTP 503" in out1
    after_failure = snapshot(s3)
    assert len(after_failure) == 3
    assert not any(k.endswith("prices.json") for k in after_failure)

    http2 = FakeHttp()
    code2, _ = run(argv, s3=s3, http=http2)
    assert code2 == EXIT_OK
    assert [url for url, _ in http2.calls] == ["https://fonte-tcg.invalid/24448/precos"]
    final = snapshot(s3)
    assert len(final) == 4
    assert {k: v for k, v in final.items() if k in after_failure} == after_failure


# T-16, critério 3: tudo sob raw/ (CA-05.1), com o layout decidido na T-07.


def test_todos_os_objetos_ficam_sob_raw(settings_env, s3):
    run(["collect", "--date", "2026-12-05", "--allow-remote-write"], s3=s3)
    keys = list(snapshot(s3))
    assert keys and all(k.startswith("raw/") for k in keys)


def test_fonte_unica(settings_env, s3):
    code, _ = run(
        ["collect", "--date", "2026-12-05", "--source", "ptax", "--allow-remote-write"], s3=s3
    )
    assert code == EXIT_OK
    assert list(snapshot(s3)) == ["raw/bcb_ptax/group_id=24448/dt=2026-12-05/ptax.json"]


# storage-check (preparação da T-17).


def test_storage_check_exige_autorizacao_explicita(settings_env):
    calls = []
    code, out = run(["storage-check", "--test-prefix", "tmp/pfl-24448-check/"], factory_calls=calls)
    assert code == EXIT_USAGE
    assert calls == []
    assert "--allow-remote-write" in out


@pytest.mark.parametrize("prefix", ["raw/teste/", "raw/", "", "sem-barra", "../fora/"])
def test_storage_check_recusa_prefixo_em_raw_ou_invalido(settings_env, s3, prefix):
    code, out = run(["storage-check", "--test-prefix", prefix, "--allow-remote-write"], s3=s3)
    assert code == EXIT_USAGE
    assert snapshot(s3) == {}


def test_storage_check_com_put_condicional(settings_env, s3):
    code, out = run(
        ["storage-check", "--test-prefix", "tmp/pfl-24448-check/", "--allow-remote-write"], s3=s3
    )
    assert code == EXIT_OK
    assert "PUT condicional suportado: sim" in out
    assert "modo do gravador: conditional" in out
    assert all(k.startswith("tmp/pfl-24448-check/") for k in snapshot(s3))
    assert_no_secrets(out)


def test_storage_check_servidor_que_ignora_o_cabecalho(settings_env, s3):
    class IgnoresIfNoneMatch:
        def __getattr__(self, name):
            return getattr(s3, name)

        def put_object(self, **kwargs):
            kwargs.pop("IfNoneMatch", None)
            return s3.put_object(**kwargs)

    code, out = run(
        ["storage-check", "--test-prefix", "tmp/pfl-24448-check/", "--allow-remote-write"],
        s3=IgnoresIfNoneMatch(),
    )
    assert code == EXIT_OK
    assert "PUT condicional suportado: não" in out
    assert "modo do gravador: head+put" in out


def test_storage_check_servidor_que_recusa_condicional_com_501(settings_env, s3):
    class NoConditional:
        def __getattr__(self, name):
            return getattr(s3, name)

        def put_object(self, **kwargs):
            if "IfNoneMatch" in kwargs:
                raise ClientError(
                    {
                        "Error": {"Code": "NotImplemented"},
                        "ResponseMetadata": {"HTTPStatusCode": 501},
                    },
                    "PutObject",
                )
            return s3.put_object(**kwargs)

    code, out = run(
        ["storage-check", "--test-prefix", "tmp/pfl-24448-check/", "--allow-remote-write"],
        s3=NoConditional(),
    )
    assert code == EXIT_OK
    assert "PUT condicional suportado: não" in out


def test_config_error_e_uma_excecao_de_runtime():
    assert issubclass(ConfigError, RuntimeError)


def test_storage_check_aceita_metadados_com_outra_caixa(settings_env, s3):
    # Comportamento observado no RustFS da turma (2026-12-05): "check" volta como "Check".
    class CapitalizedMetadata:
        def __getattr__(self, name):
            return getattr(s3, name)

        def head_object(self, **kwargs):
            head = s3.head_object(**kwargs)
            head["Metadata"] = {k.capitalize(): v for k, v in head["Metadata"].items()}
            return head

    code, out = run(
        ["storage-check", "--test-prefix", "tmp/pfl-24448-check/", "--allow-remote-write"],
        s3=CapitalizedMetadata(),
    )
    assert code == EXIT_OK
    assert "metadados legíveis: sim" in out
