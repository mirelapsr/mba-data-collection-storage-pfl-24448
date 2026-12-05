"""Testes da T-10: gravador idempotente em `raw/` (RF-04, RNF-01, RNF-03).

Usa o moto (S3 simulado em memória). Nenhum acesso ao RustFS da turma, nenhuma leitura
do `.env`. Credenciais, bucket e chaves são fictícios.
"""

from pathlib import Path

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from pfl import raw_writer as raw_writer_module
from pfl.raw_writer import RawKeyError, RawWriter, WriteStatus

BUCKET = "tcg"
KEY = "tcg/raw/tcgplayer/group_id=24448/dt=2026-12-05/teste.json"
FORBIDDEN_CALLS = {"delete_object", "delete_objects", "copy_object"}


class SpyClient:
    """Repassa as chamadas ao cliente real e registra o nome de cada método usado."""

    def __init__(self, client, put_hook=None):
        self._client = client
        self._put_hook = put_hook
        self.calls: list[str] = []

    def put_object(self, **kwargs):
        self.calls.append("put_object")
        if self._put_hook:
            self._put_hook(kwargs)
        return self._client.put_object(**kwargs)

    def head_object(self, **kwargs):
        self.calls.append("head_object")
        return self._client.head_object(**kwargs)

    def __getattr__(self, name):
        self.calls.append(name)
        return getattr(self._client, name)


@pytest.fixture(autouse=True)
def fake_aws_env(monkeypatch, tmp_path):
    for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        monkeypatch.setenv(name, "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def s3():
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1")
        client.create_bucket(Bucket=BUCKET)
        yield client


@pytest.fixture
def spy(s3):
    return SpyClient(s3)


@pytest.fixture
def writer(spy):
    return RawWriter(spy, BUCKET)


def snapshot(s3):
    """Listagem completa: chave -> (ETag, LastModified, conteúdo)."""
    listing = s3.list_objects_v2(Bucket=BUCKET).get("Contents", [])
    return {
        o["Key"]: (
            o["ETag"],
            o["LastModified"],
            s3.get_object(Bucket=BUCKET, Key=o["Key"])["Body"].read(),
        )
        for o in listing
    }


def assert_no_forbidden_calls(spy):
    assert not FORBIDDEN_CALLS & set(spy.calls), spy.calls


# CA-04.1: primeira gravação e reexecução no mesmo dia.


def test_primeira_gravacao_cria_objeto(s3, writer, spy):
    result = writer.put_if_absent(KEY, b'{"ok": 1}', metadata={"fonte": "teste"})
    assert result.status is WriteStatus.CREATED
    assert result.used_conditional_put is True
    obj = s3.get_object(Bucket=BUCKET, Key=KEY)
    assert obj["Body"].read() == b'{"ok": 1}'
    assert obj["Metadata"] == {"fonte": "teste", "sha256": result.sha256}
    assert obj["ETag"] == result.etag
    assert_no_forbidden_calls(spy)


def test_reexecucao_mesmo_conteudo_nao_sobrescreve_nem_duplica(s3, writer, spy):
    first = writer.put_if_absent(KEY, b'{"ok": 1}')
    before = snapshot(s3)
    second = writer.put_if_absent(KEY, b'{"ok": 1}')
    assert second.status is WriteStatus.ALREADY_EXISTS
    assert second.same_content is True
    assert second.etag == first.etag
    assert snapshot(s3) == before  # mesma listagem, ETag, data e conteúdo
    assert len(before) == 1
    assert spy.calls.count("put_object") == 1  # a reexecução não tentou gravar
    assert_no_forbidden_calls(spy)


def test_reexecucao_conteudo_diferente_preserva_original(s3, writer, spy):
    writer.put_if_absent(KEY, b"original")
    before = snapshot(s3)
    result = writer.put_if_absent(KEY, b"conteudo novo do mesmo dia")
    assert result.status is WriteStatus.ALREADY_EXISTS
    assert result.same_content is False  # sinaliza a divergência sem escolher em silêncio
    assert snapshot(s3) == before
    assert_no_forbidden_calls(spy)


def test_varias_reexecucoes_mantem_um_unico_objeto(s3, writer):
    results = [writer.put_if_absent(KEY, b"x") for _ in range(5)]
    assert [r.status for r in results] == [WriteStatus.CREATED] + [WriteStatus.ALREADY_EXISTS] * 4
    assert list(snapshot(s3)) == [KEY]


def test_corrida_entre_head_e_put_nao_sobrescreve(s3):
    # Outra execução grava a chave depois do HEAD e antes do PUT: o PUT condicional
    # recebe 412 e o objeto da outra execução fica intacto.
    def concurrent_write(_kwargs):
        s3.put_object(Bucket=BUCKET, Key=KEY, Body=b"da outra execucao")

    spy = SpyClient(s3, put_hook=concurrent_write)
    result = RawWriter(spy, BUCKET).put_if_absent(KEY, b"desta execucao")
    assert result.status is WriteStatus.ALREADY_EXISTS
    assert s3.get_object(Bucket=BUCKET, Key=KEY)["Body"].read() == b"da outra execucao"
    assert_no_forbidden_calls(spy)


# RNF-03: falha no meio da operação não deixa objeto.


def test_falha_no_put_nao_deixa_objeto_e_reexecucao_grava_uma_vez(s3):
    def fail(_kwargs):
        raise ConnectionError("conexão caiu durante o upload (simulado)")

    failing = SpyClient(s3, put_hook=fail)
    with pytest.raises(ConnectionError):
        RawWriter(failing, BUCKET).put_if_absent(KEY, b"dados")
    assert snapshot(s3) == {}
    assert_no_forbidden_calls(failing)

    # CA-04.2: a reexecução, com a fonte e o armazenamento respondendo, grava uma única vez.
    spy = SpyClient(s3)
    result = RawWriter(spy, BUCKET).put_if_absent(KEY, b"dados")
    assert result.status is WriteStatus.CREATED
    assert list(snapshot(s3)) == [KEY]


def test_erro_do_armazenamento_no_put_e_propagado_sem_objeto(s3):
    def denied(_kwargs):
        raise ClientError({"Error": {"Code": "AccessDenied"}}, "PutObject")

    spy = SpyClient(s3, put_hook=denied)
    with pytest.raises(ClientError):
        RawWriter(spy, BUCKET).put_if_absent(KEY, b"dados")
    assert snapshot(s3) == {}


@pytest.mark.parametrize("body", [b"", bytearray()])
def test_conteudo_vazio_e_recusado_sem_chamadas(writer, spy, body):
    with pytest.raises(ValueError):
        writer.put_if_absent(KEY, body)
    assert spy.calls == []


def test_conteudo_em_stream_e_recusado_sem_chamadas(writer, spy):
    with pytest.raises(TypeError):
        writer.put_if_absent(KEY, iter([b"parte 1", b"parte 2"]))
    assert spy.calls == []


# Chaves fora de raw/ são recusadas antes de qualquer chamada.


@pytest.mark.parametrize(
    "key",
    [
        "tcg/silver/precos.parquet",
        "tcg/gold/fato.parquet",
        "gold_turma/carteira/x.parquet",
        "raw/tcgplayer/x.json",
        "/tcg/raw/x.json",
        "tcg/raw/",
        "tcg/raw/../silver/x.json",
        "tcg/raw/a//b.json",
        "tcg/raw/./x.json",
        "tcg/raw\\x.json",
        "TCG/RAW/x.json",
    ],
)
def test_chave_fora_de_raw_e_recusada(writer, spy, key):
    with pytest.raises(RawKeyError):
        writer.put_if_absent(key, b"dados")
    assert spy.calls == []


# Fallback HEAD+PUT quando o PUT condicional não é suportado ([H] H22).


def _unsupported_conditional(kwargs):
    if "IfNoneMatch" in kwargs:
        raise ClientError(
            {"Error": {"Code": "NotImplemented"}, "ResponseMetadata": {"HTTPStatusCode": 501}},
            "PutObject",
        )


def test_fallback_sem_put_condicional_grava_uma_vez(s3):
    spy = SpyClient(s3, put_hook=_unsupported_conditional)
    writer = RawWriter(spy, BUCKET)
    first = writer.put_if_absent(KEY, b"dados")
    assert first.status is WriteStatus.CREATED
    assert first.used_conditional_put is False
    before = snapshot(s3)

    second = writer.put_if_absent(KEY, b"outros dados")
    assert second.status is WriteStatus.ALREADY_EXISTS
    assert snapshot(s3) == before
    assert spy.calls.count("put_object") == 2  # 1 condicional recusado + 1 simples
    assert_no_forbidden_calls(spy)


def test_modo_sem_condicional_usa_head_e_put(s3):
    spy = SpyClient(s3)
    writer = RawWriter(spy, BUCKET, conditional_put=False)
    assert writer.put_if_absent(KEY, b"dados").status is WriteStatus.CREATED
    assert writer.put_if_absent(KEY, b"dados").status is WriteStatus.ALREADY_EXISTS
    assert spy.calls == ["head_object", "put_object", "head_object"]


# Nunca apaga: verificação estática complementar ao spy.


def test_codigo_do_gravador_nao_referencia_operacoes_destrutivas():
    source = Path(raw_writer_module.__file__).read_text(encoding="utf-8")
    code_lines = [
        line
        for line in source.splitlines()
        if not line.strip().startswith("#") and "não chama" not in line
    ]
    code = "\n".join(code_lines)
    for name in FORBIDDEN_CALLS:
        assert f".{name}(" not in code


def test_prefixo_configuravel_continua_restrito(s3):
    writer = RawWriter(SpyClient(s3), BUCKET, raw_prefix="raw/")
    assert writer.put_if_absent("raw/bcb_cdi/dt=2026-12-05/cdi.json", b"1").status == "created"
    with pytest.raises(RawKeyError):
        writer.put_if_absent("silver/cdi.parquet", b"1")
    with pytest.raises(ValueError):
        RawWriter(SpyClient(s3), BUCKET, raw_prefix="silver/")


def test_same_content_com_metadados_em_outra_caixa(s3):
    # O RustFS da turma devolve "Sha256" em vez de "sha256" (verificado em 2026-12-05).
    class CapitalizedMetadata(SpyClient):
        def head_object(self, **kwargs):
            head = super().head_object(**kwargs)
            head["Metadata"] = {k.capitalize(): v for k, v in head["Metadata"].items()}
            return head

    writer = RawWriter(CapitalizedMetadata(s3), BUCKET)
    writer.put_if_absent(KEY, b"igual")
    assert writer.put_if_absent(KEY, b"igual").same_content is True
    assert writer.put_if_absent(KEY, b"diferente").same_content is False
