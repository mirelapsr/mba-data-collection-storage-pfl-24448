"""Testes da T-22 no padrão da silver da turma (decisão de 2026-12-08).

Parquet com os tipos da turma, `preco_diario` particionado por `data=`, gravação local
atômica, publicação create/unchanged/replace com `If-Match` e `rebuild-silver`.
O RustFS é o moto (S3 simulado) e nenhuma fonte é chamada. `raw/` é conferido antes e
depois de cada publicação: listagem e ETags precisam ser idênticos.
"""

import hashlib
import io
import json
import urllib.request
from datetime import date, datetime
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from botocore.exceptions import ClientError

from conftest import BUCKET, FAKE_ACCESS, FAKE_SECRET, real_body, snapshot
from pfl.cli import EXIT_OK, EXIT_USAGE, main
from pfl.config import load_settings
from pfl.raw_layout import RawLayout
from pfl.silver_build import COLECAO, RawObject, build_silver, to_class_tables
from pfl.silver_io import (
    MANIFEST_FILE,
    SilverPublisher,
    SilverWriteError,
    build_files,
    current_build,
    rebuild_silver,
    table_key,
    write_local,
)

LAYOUT = RawLayout(raw_prefix="raw/", bcb_include_group_id=True)
META = {"collected-at-utc": "2026-12-05T03:54:00+00:00"}
RAW = {
    "raw/tcgplayer/group_id=24448/dt=2026-12-05/products.json": "products",
    "raw/tcgplayer/group_id=24448/dt=2026-12-05/prices.json": "prices",
    "raw/bcb_ptax/group_id=24448/dt=2026-12-05/ptax.json": "ptax",
    "raw/bcb_cdi/group_id=24448/dt=2026-12-05/cdi.json": "cdi",
}
REF = date(2026, 12, 4)  # coleta às 03:54 UTC de 05/12 → build TCGCSV de 04/12 (P23)
FIXED = [
    "silver/produto/group_id=24448/produto.parquet",
    "silver/cambio_diario/group_id=24448/cambio.parquet",
    "silver/cdi_diario/group_id=24448/cdi.parquet",
    "silver/colecao/group_id=24448/colecao.parquet",
    "silver/quarentena/group_id=24448/quarentena.parquet",
    "silver/lacunas/group_id=24448/lacunas.parquet",
    "silver/datas_referencia/group_id=24448/datas_referencia.parquet",
]


def raw_objects():
    return [RawObject(k, real_body(name), META) for k, name in RAW.items()]


def seed_raw(s3):
    for k, name in RAW.items():
        s3.put_object(Bucket=BUCKET, Key=k, Body=real_body(name), Metadata=META)


def tree_hashes(root: Path):
    return {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def read(body: bytes) -> pa.Table:
    return pq.read_table(io.BytesIO(body))


# Tabelas e Parquet no padrão da turma -----------------------------------------------------


def test_layout_das_chaves_padrao_turma():
    files = build_files(build_silver(raw_objects(), LAYOUT))
    preco = f"silver/preco_diario/group_id=24448/data={REF.isoformat()}/preco.parquet"
    assert sorted(files) == sorted([*FIXED, preco])
    assert table_key("preco_diario", data=REF) == preco
    with pytest.raises(ValueError):
        table_key("preco_diario")
    with pytest.raises(ValueError):
        table_key("produto", data=REF)


def test_preco_diario_preserva_null_e_usa_tipos_da_turma():
    files = build_files(build_silver(raw_objects(), LAYOUT))
    table = read(files[table_key("preco_diario", data=REF)])
    assert table.schema.field("product_id").type == pa.int32()
    assert table.schema.field("market_price").type == pa.float64()
    assert table.schema.field("data").type == pa.date32()
    rows = table.to_pylist()
    by_id = {r["product_id"]: r for r in rows}
    assert by_id[685215]["market_price"] is None  # NULL, nunca zero (P06)
    assert by_id[654137]["market_price"] == pytest.approx(369.16)
    assert {r["data"] for r in rows} == {REF}
    assert {(r["moeda"], r["fonte"], r["group_id"]) for r in rows} == {("USD", "tcgplayer", 24448)}
    assert all(r["chave_raw"] == list(RAW)[1] for r in rows)


def test_produto_cambio_cdi_e_colecao():
    result = build_silver(raw_objects(), LAYOUT)
    files = build_files(result)
    produto = read(files[FIXED[0]])
    assert produto.schema.field("group_id").type == pa.int32()
    rows = produto.to_pylist()
    assert len({r["product_id"] for r in rows}) == len(rows)  # uma linha por produto
    assert {r["tipo_produto"] for r in rows} <= {"carta", "selado"}
    assert all((r["tipo_produto"] == "carta") == bool(r["raridade"]) for r in rows)

    cambio = read(files[FIXED[1]])
    assert cambio.schema.field("data_hora_cotacao").type == pa.timestamp("us")
    cambio_rows = cambio.to_pylist()
    assert cambio_rows and {r["boletim"] for r in cambio_rows} == {"Fechamento"}
    assert len({r["data"] for r in cambio_rows}) == len(cambio_rows)
    assert all(isinstance(r["data_hora_cotacao"], datetime) for r in cambio_rows)

    cdi_rows = read(files[FIXED[2]]).to_pylist()
    internal = result.tables["cdi"]
    assert [r["taxa_dia"] for r in cdi_rows] == [float(r["taxa_dia_pct"]) for r in internal]

    colecao = read(files[FIXED[3]]).to_pylist()
    assert colecao == [COLECAO]
    assert colecao[0]["responsavel"] == "mirela_psr"


def test_rejeicoes_vao_para_quarentena_e_lacunas():
    bad = json.dumps(
        {"success": True, "errors": [], "results": [{"productId": "x", "subTypeName": None}]}
    ).encode()
    key = "raw/tcgplayer/group_id=24448/dt=2026-12-05/prices.json"
    objs = [o for o in raw_objects() if o.key != key] + [RawObject(key, bad, META)]
    result = build_silver(objs, LAYOUT)
    tables = to_class_tables(result)
    assert len(tables["quarentena"]) == 1
    q = tables["quarentena"][0]
    assert (q["tabela"], q["chave_raw"]) == ("preco_diario", key)
    assert json.loads(q["conteudo"]) == {"productId": "x", "subTypeName": None}
    assert any(r["tipo"] == "registro_rejeitado" for r in tables["lacunas"])
    files = build_files(result)
    assert read(files[FIXED[4]]).num_rows == 1


# Gravação local atômica e determinística (RNF-04, RNF-05) --------------------------------


def test_reconstrucao_deterministica_apos_apagar_a_silver_local(tmp_path):
    out = tmp_path / "silver"
    first = rebuild_silver(raw_objects(), layout=LAYOUT, out_dir=out)
    hashes = tree_hashes(first.local.path)
    # Apagar a silver do ambiente de teste é permitido (spec RF-07); raw/ nunca.
    for p in sorted(out.rglob("*"), reverse=True):
        p.unlink() if p.is_file() else p.rmdir()
    second = rebuild_silver(raw_objects(), layout=LAYOUT, out_dir=out)
    assert second.result.build_id == first.result.build_id
    assert tree_hashes(second.local.path) == hashes  # CA-07.1
    assert second.rows() == first.rows()


def test_manifesto_so_local(tmp_path):
    report = rebuild_silver(raw_objects(), layout=LAYOUT, out_dir=tmp_path / "s")
    assert MANIFEST_FILE not in report.files
    manifest = json.loads((report.local.path / MANIFEST_FILE).read_text(encoding="utf-8"))
    assert manifest["build_id"] == report.result.build_id
    assert set(manifest["files"]) == set(report.files)
    assert [i["raw_key"] for i in manifest["inputs"]] == sorted(RAW)


def test_reexecucao_local_e_idempotente(tmp_path):
    out = tmp_path / "silver"
    a = rebuild_silver(raw_objects(), layout=LAYOUT, out_dir=out)
    b = rebuild_silver(raw_objects(), layout=LAYOUT, out_dir=out)
    assert (a.local.status, b.local.status) == ("created", "already_exists")
    assert current_build(out) == a.result.build_id
    assert [p.name for p in out.iterdir() if p.is_dir()] == [f"build={a.result.build_id}"]


def test_falha_no_meio_mantem_a_silver_anterior(tmp_path, monkeypatch):
    out = tmp_path / "silver"
    before = rebuild_silver(raw_objects(), layout=LAYOUT, out_dir=out)
    snapshot_before = tree_hashes(out)

    calls = {"n": 0}
    original = Path.write_bytes

    def flaky(self, data):
        calls["n"] += 1
        if calls["n"] == 3:
            raise OSError("disco cheio (simulado)")
        return original(self, data)

    monkeypatch.setattr(Path, "write_bytes", flaky)
    more = raw_objects()[:3]  # raw/ diferente: novo build
    with pytest.raises(OSError):
        rebuild_silver(more, layout=LAYOUT, out_dir=out)
    assert current_build(out) == before.result.build_id
    assert tree_hashes(out) == snapshot_before  # nada novo, nada temporário sobrando


def test_build_local_existente_com_conteudo_diferente_nao_e_sobrescrito(tmp_path):
    out = tmp_path / "silver"
    result = build_silver(raw_objects(), LAYOUT)
    files = build_files(result)
    write_local(files, result.build_id, out)
    tampered = dict(files)
    first_key = next(iter(tampered))
    tampered[first_key] = b"outro conteudo"
    with pytest.raises(SilverWriteError, match="nada foi sobrescrito"):
        write_local(tampered, result.build_id, out)
    assert (out / f"build={result.build_id}" / first_key).read_bytes() == files[first_key]


# Publicação no RustFS (moto) --------------------------------------------------------------


class GuardedClient:
    """Repassa ao moto, registra cada PUT e falha em qualquer apagar/copiar ou em raw/."""

    def __init__(self, s3, fail_if_match: dict | None = None):
        self._s3 = s3
        self.puts: list[dict] = []
        self._fail_if_match = fail_if_match

    def __getattr__(self, name):
        if name.startswith(("delete", "copy")):
            raise AssertionError(f"chamada proibida: {name}")
        return getattr(self._s3, name)

    def put_object(self, **kwargs):
        assert not kwargs["Key"].startswith("raw/")
        assert ("IfNoneMatch" in kwargs) != ("IfMatch" in kwargs)  # sempre condicional
        self.puts.append({k: v for k, v in kwargs.items() if k != "Body"})
        if "IfMatch" in kwargs and self._fail_if_match:
            raise ClientError(self._fail_if_match, "PutObject")
        return self._s3.put_object(**kwargs)


def test_publicacao_cria_e_reexecucao_fica_inalterada(s3):
    seed_raw(s3)
    raw_before = snapshot(s3, "raw/")
    files = build_files(build_silver(raw_objects(), LAYOUT))
    client = GuardedClient(s3)
    publisher = SilverPublisher(client, BUCKET)

    first = publisher.publish(files)
    assert sorted(first.created) == sorted(files) and not first.unchanged
    assert all(p["IfNoneMatch"] == "*" for p in client.puts)
    silver_after = snapshot(s3, "silver/")
    assert set(silver_after) == set(files)

    second = publisher.publish(files)
    assert sorted(second.unchanged) == sorted(files)
    assert not second.created and not second.replaced
    assert snapshot(s3, "silver/") == silver_after  # nada regravado
    assert snapshot(s3, "raw/") == raw_before  # raw/ intacto


def test_conteudo_novo_substitui_com_if_match(s3):
    key = FIXED[5]
    s3.put_object(Bucket=BUCKET, Key=key, Body=b"v1", Metadata={"sha256": "x"})
    etag = s3.head_object(Bucket=BUCKET, Key=key)["ETag"]
    client = GuardedClient(s3)
    assert SilverPublisher(client, BUCKET).put(key, b"v2") == "replaced"
    assert client.puts[-1]["IfMatch"] == etag
    assert s3.get_object(Bucket=BUCKET, Key=key)["Body"].read() == b"v2"


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (
            {"Error": {"Code": "PreconditionFailed"}, "ResponseMetadata": {"HTTPStatusCode": 412}},
            "mudou durante a publicação",
        ),
        (
            {"Error": {"Code": "NotImplemented"}, "ResponseMetadata": {"HTTPStatusCode": 501}},
            "não suporta If-Match",
        ),
    ],
)
def test_falha_do_if_match_nao_sobrescreve(s3, error, message):
    key = FIXED[5]
    s3.put_object(Bucket=BUCKET, Key=key, Body=b"v1")
    client = GuardedClient(s3, fail_if_match=error)
    with pytest.raises(SilverWriteError, match=message):
        SilverPublisher(client, BUCKET).put(key, b"v2")
    assert s3.get_object(Bucket=BUCKET, Key=key)["Body"].read() == b"v1"


@pytest.mark.parametrize(
    "bad",
    [
        "raw/tcgplayer/group_id=24448/dt=2026-12-05/prices.json",
        "silver/../raw/x.parquet",
        "silver//produto.parquet",
        "gold/produto/group_id=24448/produto.parquet",
        "/silver/produto/group_id=24448/produto.parquet",
        "silver/produto/group_id=24447/produto.parquet",  # coleção de outro colega
        "silver/produto/produto.parquet",
        "silver/outra/group_id=24448/outra.parquet",
        "silver/produto/group_id=24448/preco.parquet",
        "silver/produto/group_id=24448/data=2026-12-04/produto.parquet",
        "silver/preco_diario/group_id=24448/preco.parquet",
        "silver/preco_diario/group_id=24448/data=2026-12-4/preco.parquet",
        "silver/_builds/group_id=24448/build=abc.json",
    ],
)
def test_publicacao_so_aceita_a_silver_da_colecao(s3, bad):
    with pytest.raises(SilverWriteError):
        SilverPublisher(s3, BUCKET).put(bad, b"x")
    assert snapshot(s3) == {}


def test_publicacao_valida_todas_as_chaves_antes_de_gravar(s3):
    files = {FIXED[0]: b"a", "silver/produto/group_id=1/produto.parquet": b"b"}
    with pytest.raises(SilverWriteError):
        SilverPublisher(s3, BUCKET).publish(files)
    assert snapshot(s3) == {}


# CLI rebuild-silver ponta a ponta ---------------------------------------------------------


def run(argv, s3=None, calls=None):
    out = io.StringIO()

    def factory(_settings):
        if calls is not None:
            calls.append(1)
        return s3

    code = main(
        argv,
        settings_loader=lambda: load_settings(env_file=None),
        client_factory=factory,
        out=out,
    )
    return code, out.getvalue()


def test_cli_exige_autorizacao_para_ler_o_rustfs(settings_env):
    calls = []
    code, out = run(["rebuild-silver"], calls=calls)
    assert code == EXIT_USAGE and calls == []
    assert "--read-remote" in out


def test_cli_rebuild_silver_sem_rede_sem_tocar_raw(settings_env, s3, tmp_path, monkeypatch):
    def no_network(*_a, **_k):
        raise AssertionError("rebuild-silver não pode acessar a rede")

    monkeypatch.setattr(urllib.request, "urlopen", no_network)
    seed_raw(s3)
    raw_before = snapshot(s3, "raw/")
    out_dir = tmp_path / "silver-local"

    code, out = run(["rebuild-silver", "--allow-remote-write", "--out-dir", str(out_dir)], s3)
    assert code == EXIT_OK
    silver = snapshot(s3, "silver/")
    assert len(silver) == 8  # 7 tabelas fixas + 1 partição de preco_diario
    assert "8 criados, 0 inalterados, 0 substituídos" in out and "tempo:" in out

    code2, out2 = run(["rebuild-silver", "--allow-remote-write", "--out-dir", str(out_dir)], s3)
    assert code2 == EXIT_OK and "0 criados, 8 inalterados, 0 substituídos" in out2
    assert snapshot(s3, "silver/") == silver
    assert snapshot(s3, "raw/") == raw_before
    for text in (out, out2):
        assert FAKE_ACCESS not in text and FAKE_SECRET not in text


def test_cli_somente_leitura_nao_publica(settings_env, s3, tmp_path):
    seed_raw(s3)
    code, out = run(["rebuild-silver", "--read-remote", "--out-dir", str(tmp_path / "s")], s3)
    assert code == EXIT_OK
    assert snapshot(s3, "silver/") == {}
    assert "não publicado" in out
    assert current_build(tmp_path / "s")


def test_raw_novo_cria_particao_e_substitui_so_o_que_mudou(settings_env, s3, tmp_path):
    seed_raw(s3)
    out_dir = str(tmp_path / "s")
    run(["rebuild-silver", "--allow-remote-write", "--out-dir", out_dir], s3)
    first = snapshot(s3, "silver/")
    s3.put_object(
        Bucket=BUCKET,
        Key="raw/tcgplayer/group_id=24448/dt=2026-12-06/prices.json",
        Body=real_body("prices"),
        Metadata={"collected-at-utc": "2026-12-06T03:00:00+00:00"},  # build de 05/12
    )
    raw_before = snapshot(s3, "raw/")
    code, out = run(["rebuild-silver", "--allow-remote-write", "--out-dir", out_dir], s3)
    assert code == EXIT_OK
    second = snapshot(s3, "silver/")
    new = "silver/preco_diario/group_id=24448/data=2026-12-05/preco.parquet"
    assert set(second) == set(first) | {new}
    old_partition = table_key("preco_diario", data=REF)
    assert second[old_partition] == first[old_partition]  # partição antiga intocada
    assert second[FIXED[5]] != first[FIXED[5]]  # lacunas mudou: substituída com If-Match
    assert "1 criados" in out and "substituídos (If-Match)" in out
    assert snapshot(s3, "raw/") == raw_before
