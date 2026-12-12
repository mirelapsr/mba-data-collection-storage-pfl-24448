"""Testes do artefato gold_turma/carteira (RF-18, CA-18.1), só local: sem rede e sem RustFS."""

import io
from decimal import Decimal as D

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from pfl.cli import EXIT_FAILURE, EXIT_OK, main
from pfl.gold_io import build_gold, write_local
from pfl.gold_turma import (
    CONTRACT_KEY,
    CONTRACT_SCHEMA,
    ContratoError,
    carteira_table,
    exportar,
    validar,
)
from test_carteiras import REPO, silver_sintetica


@pytest.fixture
def gold(tmp_path):
    result = build_gold(silver_sintetica(), taxa_venda=D("0.15"), repo_root=REPO)
    return write_local(result, tmp_path / "gold")


def test_exporta_oficial_e_sensibilidade_validos(gold, tmp_path):
    exp = exportar(gold, tmp_path / "export")
    assert exp.oficial.as_posix().endswith(CONTRACT_KEY)
    assert "gold_turma" not in exp.sensibilidade.as_posix()  # sensibilidade nunca vai à turma
    oficial, sens = pq.read_table(exp.oficial), pq.read_table(exp.sensibilidade)
    assert oficial.schema == CONTRACT_SCHEMA and sens.schema == CONTRACT_SCHEMA
    assert set(oficial.column("taxa_venda").to_pylist()) == {0.15}
    assert set(sens.column("taxa_venda").to_pylist()) == {0.0}
    assert set(oficial.column("carteira").to_pylist()) == {
        "selado",
        "cesta_raras",
        "propria",
        "dolar",
        "cdi",
    }
    assert exp.linhas == 5 * 4  # 5 carteiras × 4 datas (D0 a DN)
    for r in oficial.to_pylist():  # CA-18.1
        assert r["group_id"] == 24448
        assert r["retorno_acumulado"] == r["valor_brl"] / 1000.0 - 1
    assert validar(oficial, D("0.15")) == [] and validar(sens, D("0.0")) == []


def test_reexportar_gera_os_mesmos_bytes(gold, tmp_path):
    a = exportar(gold, tmp_path / "a").oficial.read_bytes()
    b = exportar(gold, tmp_path / "b").oficial.read_bytes()
    assert a == b


def _com(table, **mudancas):
    rows = table.to_pylist()
    for r in rows:
        r.update(mudancas)
    return pa.Table.from_pylist(rows, schema=CONTRACT_SCHEMA)


def test_validacao_aponta_cada_violacao(gold):
    ok = carteira_table(gold, D("0.15"))
    assert validar(ok, D("0.15")) == []
    assert any("taxa_venda" in e for e in validar(ok, D("0.0")))
    assert any("group_id" in e for e in validar(_com(ok, group_id=1), D("0.15")))
    assert any("retorno" in e for e in validar(_com(ok, retorno_acumulado=9.9), D("0.15")))
    sem_cdi = ok.filter(pa.compute.not_equal(ok.column("carteira"), "cdi"))
    assert any("carteiras esperadas" in e for e in validar(sem_cdi, D("0.15")))
    duplicado = pa.concat_tables([ok, ok.slice(0, 1)])
    assert any("repetidos" in e for e in validar(duplicado, D("0.15")))
    extra = ok.append_column("x", pa.array([1] * ok.num_rows))
    assert any("colunas" in e for e in validar(extra, D("0.15")))
    assert validar(ok.slice(0, 0), D("0.15")) == ["arquivo vazio"]


def test_sem_cenario_oficial_nao_exporta(tmp_path):
    result = build_gold(silver_sintetica(), taxa_venda=D("0.10"), repo_root=REPO)
    gold = write_local(result, tmp_path / "gold")
    with pytest.raises(ContratoError, match="oficial inválido"):
        exportar(gold, tmp_path / "export")
    assert not (tmp_path / "export").exists()


def test_sem_gold_falha_com_mensagem(tmp_path):
    with pytest.raises(ContratoError, match="build-gold"):
        carteira_table(tmp_path, D("0.15"))


def test_cli_export_gold_turma_so_local(gold, tmp_path):
    def proibido(*_a, **_k):
        raise AssertionError("export-gold-turma não pode acessar o RustFS")

    out = io.StringIO()
    argv = ["export-gold-turma", "--gold-dir", str(gold), "--out-dir", str(tmp_path / "e")]
    code = main(argv, settings_loader=proibido, client_factory=proibido, out=out)
    assert code == EXIT_OK
    assert "contrato válido: 20 linhas" in out.getvalue() and "não publicado" in out.getvalue()
    assert (tmp_path / "e" / CONTRACT_KEY).is_file()
    vazio = ["export-gold-turma", "--gold-dir", str(tmp_path / "x"), "--out-dir", str(tmp_path)]
    assert main(vazio, settings_loader=proibido, client_factory=proibido, out=io.StringIO()) == (
        EXIT_FAILURE
    )


# Publicação no RustFS (T-38) com S3 simulado (moto), sem rede -----------------------------


class ClienteVigiado:
    """Repassa ao moto, registra cada PUT e falha em apagar/copiar ou chave fora do contrato."""

    def __init__(self, s3, falha_if_match=None):
        self._s3 = s3
        self.puts = []
        self._falha = falha_if_match

    def __getattr__(self, nome):
        if nome.startswith(("delete", "copy")):
            raise AssertionError(f"chamada proibida: {nome}")
        return getattr(self._s3, nome)

    def put_object(self, **kw):
        assert kw["Key"] == CONTRACT_KEY  # só a chave do contrato
        assert ("IfNoneMatch" in kw) != ("IfMatch" in kw)  # sempre condicional
        self.puts.append({k: v for k, v in kw.items() if k != "Body"})
        if "IfMatch" in kw and self._falha:
            from botocore.exceptions import ClientError

            raise ClientError(self._falha, "PutObject")
        return self._s3.put_object(**kw)


def _chaves(s3):
    return sorted(o["Key"] for o in s3.list_objects_v2(Bucket="tcg").get("Contents", []))


def test_publica_cria_e_reexecucao_fica_inalterada(gold, tmp_path, s3):
    from pfl.gold_turma import publicar

    s3.put_object(Bucket="tcg", Key="raw/x/dt=2026-12-04/a.json", Body=b"bruto")
    exportar(gold, tmp_path / "export")
    cliente = ClienteVigiado(s3)
    pub = publicar(cliente, "tcg", tmp_path / "export")
    assert pub.status == "created" and pub.key == CONTRACT_KEY and pub.linhas == 20
    assert cliente.puts[0]["IfNoneMatch"] == "*"
    corpo = s3.get_object(Bucket="tcg", Key=CONTRACT_KEY)["Body"].read()
    assert corpo == (tmp_path / "export" / CONTRACT_KEY).read_bytes()
    assert publicar(cliente, "tcg", tmp_path / "export").status == "unchanged"
    assert len(cliente.puts) == 2  # a 2ª tentativa só criaria; nada regravado
    assert _chaves(s3) == [CONTRACT_KEY, "raw/x/dt=2026-12-04/a.json"]
    assert s3.get_object(Bucket="tcg", Key="raw/x/dt=2026-12-04/a.json")["Body"].read() == b"bruto"


def test_novo_dn_substitui_com_if_match(gold, tmp_path, s3):
    from pfl.gold_turma import publicar

    s3.put_object(Bucket="tcg", Key=CONTRACT_KEY, Body=b"versao antiga")
    etag = s3.head_object(Bucket="tcg", Key=CONTRACT_KEY)["ETag"]
    exportar(gold, tmp_path / "export")
    cliente = ClienteVigiado(s3)
    assert publicar(cliente, "tcg", tmp_path / "export").status == "replaced"
    assert cliente.puts[-1]["IfMatch"] == etag


@pytest.mark.parametrize(
    ("erro", "mensagem"),
    [
        ({"Error": {"Code": "PreconditionFailed"}}, "If-Match falhou"),
        ({"Error": {"Code": "NotImplemented"}}, "não suporta If-Match"),
    ],
)
def test_falha_do_if_match_nao_sobrescreve(gold, tmp_path, s3, erro, mensagem):
    from pfl.gold_turma import PublicacaoError, publicar

    s3.put_object(Bucket="tcg", Key=CONTRACT_KEY, Body=b"versao antiga")
    exportar(gold, tmp_path / "export")
    with pytest.raises(PublicacaoError, match=mensagem):
        publicar(ClienteVigiado(s3, falha_if_match=erro), "tcg", tmp_path / "export")
    assert s3.get_object(Bucket="tcg", Key=CONTRACT_KEY)["Body"].read() == b"versao antiga"


def test_arquivo_fora_do_contrato_nao_chega_a_rede(gold, tmp_path):
    from pfl.gold_turma import publicar

    class SemRede:
        def __getattr__(self, nome):
            raise AssertionError(f"rede acessada: {nome}")

    with pytest.raises(ContratoError, match="export-gold-turma"):
        publicar(SemRede(), "tcg", tmp_path / "vazio")
    exp = exportar(gold, tmp_path / "export")
    tabela = pq.read_table(exp.oficial)
    adulterada = tabela.set_column(
        tabela.schema.get_field_index("taxa_venda"),
        "taxa_venda",
        pa.array([0.0] * tabela.num_rows, pa.float64()),
    )
    pq.write_table(adulterada, exp.oficial)
    with pytest.raises(ContratoError, match="taxa_venda"):
        publicar(SemRede(), "tcg", tmp_path / "export")


def test_cli_publish_exige_autorizacao_e_publica(settings_env, gold, tmp_path, s3):
    from pfl.config import load_settings

    exportar(gold, tmp_path / "export")
    chamadas = []

    def rodar(argv):
        out = io.StringIO()

        def fabrica(_settings):
            chamadas.append(1)
            return ClienteVigiado(s3)

        code = main(
            argv,
            settings_loader=lambda: load_settings(env_file=None),
            client_factory=fabrica,
            out=out,
        )
        return code, out.getvalue()

    args = ["publish-gold-turma", "--export-dir", str(tmp_path / "export")]
    code, out = rodar(args)
    assert code == 2 and chamadas == [] and "--allow-remote-write" in out
    assert "contrato válido: 20 linhas" in out and _chaves(s3) == []
    code, out = rodar([*args, "--allow-remote-write"])
    assert code == EXIT_OK and f"{CONTRACT_KEY} created" in out
    assert "fake-secret" not in out and "fake-access" not in out
    code, out = rodar(["publish-gold-turma", "--export-dir", str(tmp_path / "x")])
    assert code == EXIT_FAILURE and "export-gold-turma" in out
