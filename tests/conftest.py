"""Fixtures compartilhadas: HTTP falso, S3 simulado (moto) e configuração fictícia.

Nenhum teste acessa a rede, o RustFS da turma ou o `.env` real.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import boto3
import pytest
from moto import mock_aws

from pfl.config import load_settings
from pfl.http import HttpResponse

BUCKET = "tcg"
FIXED_NOW = datetime(2026, 12, 5, 15, 0, 0, tzinfo=UTC)  # 12h00 em UTC-3
FAKE_ACCESS = "fake-access-key-AAAA1111"
FAKE_SECRET = "fake-secret-key-ZZZZ9999"

# Modelos de URL FICTÍCIOS (domínio reservado .invalid). Não são as URLs das fontes.
FAKE_TEMPLATES = {
    "TCGCSV_PRODUCTS_URL_TEMPLATE": "https://fonte-tcg.invalid/{group_id}/produtos",
    "TCGCSV_PRICES_URL_TEMPLATE": "https://fonte-tcg.invalid/{group_id}/precos",
    "PTAX_URL_TEMPLATE": "https://fonte-bcb.invalid/ptax?ini={start_us}&fim={end_us}",
    "CDI_URL_TEMPLATE": "https://fonte-bcb.invalid/cdi?ini={start_br}&fim={end_br}",
}

BASE_ENV = {
    "RUSTFS_ENDPOINT": "http://rustfs.invalid:9000",
    "RUSTFS_ACCESS_KEY": FAKE_ACCESS,
    "RUSTFS_SECRET_KEY": FAKE_SECRET,
    "RUSTFS_BUCKET": BUCKET,
    "RUSTFS_REGION": "",
    "TCG_GROUP_ID": "24448",
    "TCG_SET_CODE": "PFL",
    "TCG_SET_NAME": "ME02: Phantasmal Flames",
    "TCGCSV_USER_AGENT": "ua-de-teste-pfl-24448",
    "SALE_FEE_RATE": "0.15",
}

FIXTURES = Path(__file__).parent / "fixtures" / "real"

# Respostas REAIS e pequenas, obtidas na T-12 (2026-12-05); ver docs/fontes.md.
# As do TCGCSV são recortes de 5 produtos; as do BCB estão inteiras.
REAL = {
    "products": FIXTURES / "tcgcsv_3_24448_products_recorte_2026-12-04.json",
    "prices": FIXTURES / "tcgcsv_3_24448_prices_recorte_2026-12-04.json",
    "ptax": FIXTURES / "ptax_cotacaomoedaperiodo_usd_2026-11-28_a_2026-12-04.json",
    "ptax_dolar": FIXTURES / "ptax_cotacaodolarperiodo_2026-11-28_a_2026-12-04.json",
    "ptax_sem_boletim": FIXTURES
    / "ptax_cotacaodolarperiodo_fim_de_semana_2026-11-28_a_2026-11-29.json",
    "cdi": FIXTURES / "sgs12_cdi_2026-11-28_a_2026-12-04.json",
    "cdi_404": FIXTURES / "sgs12_cdi_404_fim_de_semana_2026-11-28_a_2026-11-29.json",
}


def real_body(name: str) -> bytes:
    return REAL[name].read_bytes()


# Corpo servido pelo HTTP falso para cada trecho das URLs fictícias de teste.
BODIES = {
    "produtos": real_body("products"),
    "precos": real_body("prices"),
    "ptax": real_body("ptax"),
    "cdi": real_body("cdi"),
}


class FakeHttp:
    """HTTP falso: responde pelo trecho da URL e registra as chamadas."""

    def __init__(self, overrides: dict[str, HttpResponse | Exception] | None = None):
        self.overrides = overrides or {}
        self.calls: list[tuple[str, dict[str, str]]] = []

    def get(self, url, *, headers, timeout):
        self.calls.append((url, headers))
        for fragment, response in self.overrides.items():
            if fragment in url:
                if isinstance(response, Exception):
                    raise response
                return response
        for fragment, body in BODIES.items():
            if f"/{fragment}" in url:
                return HttpResponse(200, body)
        return HttpResponse(404, b"")


@pytest.fixture(autouse=True)
def _isolated(monkeypatch, tmp_path):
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
def settings_env(monkeypatch):
    for name, value in {**BASE_ENV, **FAKE_TEMPLATES}.items():
        monkeypatch.setenv(name, value)
    for name in (
        "RAW_PREFIX",
        "BCB_PREFIX_INCLUDE_GROUP_ID",
        "COLLECTION_UTC_OFFSET_HOURS",
        "PTAX_WINDOW_DAYS",
        "CDI_WINDOW_DAYS",
    ):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def settings(settings_env):
    return load_settings(env_file=None)


def snapshot(s3_client, prefix=""):
    listing = s3_client.list_objects_v2(Bucket=BUCKET, Prefix=prefix).get("Contents", [])
    return {o["Key"]: (o["ETag"], o["LastModified"]) for o in listing}
