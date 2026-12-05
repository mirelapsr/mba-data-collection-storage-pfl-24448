"""Testes da T-22: Parquet, gravação local atômica, publicação condicional e `rebuild-silver`.

O RustFS é o moto (S3 simulado) e nenhuma fonte é chamada. `raw/` é conferido antes e
depois de cada reconstrução: listagem e ETags precisam ser idênticos.
"""

import hashlib
import io
import urllib.request
from datetime import date
from decimal import Decimal
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from conftest import BUCKET, FAKE_ACCESS, FAKE_SECRET, real_body, snapshot
from pfl.cli import EXIT_OK, EXIT_USAGE, main
from pfl.config import load_settings
from pfl.raw_layout import RawLayout
from pfl.silver_build import RawObject, build_silver
from pfl.silver_io import (
    SilverPublisher,
    SilverWriteError,
    build_files,
    current_build,
    manifest_key,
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


# Parquet ----------------------------------------------------------------------------------


def test_parquet_preserva_null_e_decimal(tmp_path):
    result = build_silver(raw_objects(), LAYOUT)
    files = build_files(result)
    body = files[table_key("precos", result.build_id)]
    table = pq.read_table(io.BytesIO(body)).to_pylist()
    by_id = {r["product_id"]: r for r in table}
    assert by_id[685215]["market_price"] is None  # NULL, nunca zero
    assert by_id[654137]["market_price"] == Decimal("369.160000")
    assert by_id[654137]["data_referencia"] == date(2026, 12, 4)
    assert all(r["raw_key"] for r in table)


def test_layout_das_chaves_da_silver():
    result = build_silver(raw_objects(), LAYOUT)
    keys = list(build_files(result))
    bid = result.build_id
    assert f"silver/precos/group_id=24448/build={bid}/precos.parquet" in keys
    assert keys[-1] == manifest_key(bid) == f"silver/_builds/group_id=24448/build={bid}.json"
    assert all(k.startswith("silver/") for k in keys)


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
    assert second.result.counts() == first.result.counts()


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


# Publicação condicional no RustFS (moto) --------------------------------------------------


class NoDeleteClient:
    """Repassa ao moto e falha se qualquer operação de apagar ou copiar for chamada."""

    def __init__(self, s3):
        self._s3 = s3
        self.put_keys = []

    def __getattr__(self, name):
        if name.startswith(("delete", "copy")):
            raise AssertionError(f"chamada proibida: {name}")
        return getattr(self._s3, name)

    def put_object(self, **kwargs):
        self.put_keys.append(kwargs["Key"])
        assert kwargs.get("IfNoneMatch") == "*"
        return self._s3.put_object(**kwargs)


def test_publicacao_condicional_manifesto_por_ultimo_e_idempotente(s3):
    seed_raw(s3)
    raw_before = snapshot(s3, "raw/")
    result = build_silver(raw_objects(), LAYOUT)
    files = build_files(result)
    client = NoDeleteClient(s3)
    publisher = SilverPublisher(client, BUCKET)

    first = publisher.publish(files, result.build_id)
    assert len(first.created) == len(files) and not first.already_exists
    assert client.put_keys[-1] == manifest_key(result.build_id)
    silver_after = snapshot(s3, "silver/")

    second = publisher.publish(files, result.build_id)
    assert len(second.already_exists) == len(files) and not second.created
    assert snapshot(s3, "silver/") == silver_after  # nada sobrescrito
    assert snapshot(s3, "raw/") == raw_before  # raw/ intacto


def test_publicacao_recusa_conteudo_diferente_na_mesma_chave(s3):
    publisher = SilverPublisher(s3, BUCKET)
    k = "silver/precos/group_id=24448/build=abc/precos.parquet"
    publisher.put_if_absent(k, b"original")
    with pytest.raises(SilverWriteError, match="nada foi sobrescrito"):
        publisher.put_if_absent(k, b"diferente")
    assert s3.get_object(Bucket=BUCKET, Key=k)["Body"].read() == b"original"


@pytest.mark.parametrize(
    "bad",
    [
        "raw/tcgplayer/x.parquet",
        "silver/../raw/x.json",
        "silver//x",
        "gold/x.parquet",
        "/silver/x",
    ],
)
def test_publicacao_so_aceita_silver(s3, bad):
    with pytest.raises(SilverWriteError):
        SilverPublisher(s3, BUCKET).put_if_absent(bad, b"x")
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
    assert len(silver) == 8  # 7 tabelas + manifesto
    assert "8 criados" in out and "tempo:" in out

    code2, out2 = run(["rebuild-silver", "--allow-remote-write", "--out-dir", str(out_dir)], s3)
    assert code2 == EXIT_OK and "8 já existiam" in out2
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


def test_raw_novo_gera_build_novo_e_preserva_o_anterior(settings_env, s3, tmp_path):
    seed_raw(s3)
    out_dir = str(tmp_path / "s")
    run(["rebuild-silver", "--allow-remote-write", "--out-dir", out_dir], s3)
    first = snapshot(s3, "silver/")
    s3.put_object(
        Bucket=BUCKET,
        Key="raw/bcb_cdi/group_id=24448/dt=2026-12-06/cdi.json",
        Body=real_body("cdi"),
        Metadata={"collected-at-utc": "2026-12-06T21:00:00+00:00"},
    )
    run(["rebuild-silver", "--allow-remote-write", "--out-dir", out_dir], s3)
    second = snapshot(s3, "silver/")
    assert len(second) == 16  # dois builds completos
    assert {k: v for k, v in second.items() if k in first} == first  # o anterior intacto
