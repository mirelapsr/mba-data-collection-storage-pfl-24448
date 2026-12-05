"""Fixtures compartilhadas: HTTP falso, S3 simulado (moto) e configuração fictícia.

Nenhum teste acessa a rede, o RustFS da turma ou o `.env` real.
"""

from __future__ import annotations

from datetime import UTC, datetime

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

# Corpos FICTÍCIOS (JSON válido); não representam o schema real das fontes (L3).
BODIES = {
    "produtos": b'{"ficticio": true, "itens": [{"id": 1}]}',
    "precos": b'{"ficticio": true, "itens": [{"id": 1, "valor": 1.0}]}',
    "ptax": b'{"ficticio": true, "registros": [{"d": "2026-12-04"}]}',
    "cdi": b'[{"ficticio": true, "d": "2026-12-04"}]',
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
