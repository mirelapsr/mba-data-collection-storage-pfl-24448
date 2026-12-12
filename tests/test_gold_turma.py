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
