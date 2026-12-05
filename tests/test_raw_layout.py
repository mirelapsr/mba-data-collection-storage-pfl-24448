"""Testes da T-11: chaves determinísticas, data D e metadados de coleta (RF-05, RNF-11)."""

import json
from datetime import UTC, date, datetime

import pytest

from conftest import BUCKET
from pfl.raw_layout import (
    RawLayout,
    RunManifest,
    Source,
    TargetOutcome,
    collection_date,
    collection_metadata,
)
from pfl.raw_writer import RawKeyError, RawWriter

D = date(2026, 12, 5)


def test_chaves_das_tres_fontes_nos_prefixos_de_f9():
    layout = RawLayout()
    assert layout.key(Source.TCGPLAYER, D, "products") == (
        "tcg/raw/tcgplayer/group_id=24448/dt=2026-12-05/products.json"
    )
    assert layout.key(Source.TCGPLAYER, D, "prices") == (
        "tcg/raw/tcgplayer/group_id=24448/dt=2026-12-05/prices.json"
    )
    assert layout.key(Source.PTAX, D, "ptax") == "tcg/raw/bcb_ptax/dt=2026-12-05/ptax.json"
    assert layout.key(Source.CDI, D, "cdi") == "tcg/raw/bcb_cdi/dt=2026-12-05/cdi.json"


def test_mesma_entrada_gera_sempre_a_mesma_chave():
    keys = {RawLayout().key(Source.PTAX, D, "ptax") for _ in range(10)}
    assert len(keys) == 1


def test_todas_as_chaves_sao_aceitas_pelo_gravador():
    layout = RawLayout()
    writer = RawWriter(object(), BUCKET)
    for source, dataset in [
        (Source.TCGPLAYER, "products"),
        (Source.TCGPLAYER, "prices"),
        (Source.PTAX, "ptax"),
        (Source.CDI, "cdi"),
    ]:
        writer.validate_key(layout.key(source, D, dataset))


def test_l23_group_id_opcional_nos_prefixos_do_bcb():
    layout = RawLayout(bcb_include_group_id=True)
    assert layout.key(Source.PTAX, D, "ptax").startswith("tcg/raw/bcb_ptax/group_id=24448/")
    assert layout.key(Source.CDI, D, "cdi").startswith("tcg/raw/bcb_cdi/group_id=24448/")


def test_l22_prefixo_bruto_parametrizado():
    layout = RawLayout(raw_prefix="raw/")
    assert layout.key(Source.CDI, D, "cdi") == "raw/bcb_cdi/dt=2026-12-05/cdi.json"


def test_conjunto_de_dados_de_outra_fonte_e_recusado():
    with pytest.raises(ValueError):
        RawLayout().key(Source.PTAX, D, "prices")


@pytest.mark.parametrize(
    ("now", "offset", "expected"),
    [
        (datetime(2026, 12, 6, 2, 30, tzinfo=UTC), -3, date(2026, 12, 5)),
        (datetime(2026, 12, 6, 2, 30, tzinfo=UTC), 0, date(2026, 12, 6)),
        (datetime(2026, 12, 5, 3, 0, tzinfo=UTC), -3, date(2026, 12, 5)),
    ],
)
def test_l13_data_d_depende_do_fuso_configurado(now, offset, expected):
    assert collection_date(now, offset) == expected


def test_data_d_exige_horario_com_fuso():
    with pytest.raises(ValueError):
        collection_date(datetime(2026, 12, 5, 12, 0), -3)


def test_metadados_de_coleta_completos_e_ascii():
    meta = collection_metadata(
        source=Source.TCGPLAYER,
        collection_date=D,
        collected_at_utc=datetime(2026, 12, 5, 15, 0, tzinfo=UTC),
        http_status=200,
        source_url="https://fonte-tcg.invalid/24448/produtos",
        run_id="r1",
    )
    assert meta == {
        "source": "tcgplayer",
        "collection-date": "2026-12-05",
        "collected-at-utc": "2026-12-05T15:00:00+00:00",
        "http-status": "200",
        "group-id": "24448",
        "run-id": "r1",
        "source-url": "https://fonte-tcg.invalid/24448/produtos",
    }
    assert all(v.isascii() for v in meta.values())


def test_metadados_recusam_texto_nao_ascii():
    with pytest.raises(ValueError):
        collection_metadata(
            source=Source.CDI,
            collection_date=D,
            collected_at_utc=datetime(2026, 12, 5, tzinfo=UTC),
            http_status=200,
            source_url="https://fonte.invalid/coleção",
            run_id="r1",
        )


def test_metadados_ficam_no_objeto_gravado(s3):
    layout = RawLayout()
    key = layout.key(Source.CDI, D, "cdi")
    meta = collection_metadata(
        source=Source.CDI,
        collection_date=D,
        collected_at_utc=datetime(2026, 12, 5, 15, 0, tzinfo=UTC),
        http_status=200,
        source_url="https://fonte-bcb.invalid/cdi",
        run_id="r1",
    )
    result = RawWriter(s3, BUCKET).put_if_absent(key, b"[]", metadata=meta)
    stored = s3.head_object(Bucket=BUCKET, Key=key)["Metadata"]
    assert stored == {**meta, "sha256": result.sha256}


def test_exists_do_gravador(s3):
    writer = RawWriter(s3, BUCKET)
    key = RawLayout().key(Source.PTAX, D, "ptax")
    assert writer.exists(key) is False
    writer.put_if_absent(key, b"{}")
    assert writer.exists(key) is True
    with pytest.raises(RawKeyError):
        writer.exists("tcg/silver/x.parquet")


def test_manifesto_serializa_com_contagens():
    manifest = RunManifest("r1", "2026-12-05", "2026-12-05T15:00:00+00:00", "write", "tcg/raw/")
    manifest.outcomes += [
        TargetOutcome("cdi", "cdi", "k1", "created"),
        TargetOutcome("ptax", "ptax", "k2", "already_exists"),
        TargetOutcome("tcgplayer", "prices", "k3", "failed", error="fonte: HTTP 503"),
    ]
    data = json.loads(manifest.to_json())
    assert data["counts"] == {"created": 1, "already_exists": 1, "failed": 1}
    assert data["outcomes"][2]["error"] == "fonte: HTTP 503"
