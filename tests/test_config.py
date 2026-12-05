"""Testes da T-09: configuração segura (RNF-06, RNF-07).

Todos os valores são fictícios. Os testes nunca leem o `.env` real: o ambiente é
limpo e o diretório de trabalho é trocado por um diretório temporário vazio.
"""

from decimal import Decimal

import pytest

from pfl.config import ConfigError, Settings, load_settings

FAKE_ACCESS = "fake-access-key-AAAA1111"
FAKE_SECRET = "fake-secret-key-ZZZZ9999"

VALID_ENV = {
    "RUSTFS_ENDPOINT": "http://rustfs.invalid:9000/",
    "RUSTFS_ACCESS_KEY": FAKE_ACCESS,
    "RUSTFS_SECRET_KEY": FAKE_SECRET,
    "RUSTFS_BUCKET": "tcg",
    "RUSTFS_REGION": "",
    "TCG_GROUP_ID": "24448",
    "TCG_SET_CODE": "PFL",
    "TCG_SET_NAME": "ME02: Phantasmal Flames",
    "TCGCSV_USER_AGENT": "mba-data-collection-pfl-24448",
    "SALE_FEE_RATE": "0.15",
}


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch, tmp_path):
    """Remove variáveis reais da sessão e sai do diretório do repositório (sem .env)."""
    for name in VALID_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def valid_env(monkeypatch):
    for name, value in VALID_ENV.items():
        monkeypatch.setenv(name, value)


def assert_no_secrets(text: str) -> None:
    assert FAKE_ACCESS not in text
    assert FAKE_SECRET not in text


def test_carrega_configuracao_valida(valid_env):
    cfg = load_settings(env_file=None)
    assert cfg.rustfs_endpoint == "http://rustfs.invalid:9000"
    assert cfg.rustfs_bucket == "tcg"
    assert cfg.rustfs_region is None
    assert cfg.tcg_group_id == 24448
    assert cfg.tcg_set_code == "PFL"
    assert cfg.tcgcsv_user_agent == "mba-data-collection-pfl-24448"


def test_sale_fee_rate_e_decimal_exato(valid_env):
    cfg = load_settings(env_file=None)
    assert isinstance(cfg.sale_fee_rate, Decimal)
    assert cfg.sale_fee_rate == Decimal("0.15")


def test_str_e_repr_nao_contem_segredos(valid_env):
    cfg = load_settings(env_file=None)
    assert_no_secrets(str(cfg))
    assert_no_secrets(repr(cfg))
    assert_no_secrets(cfg.model_dump_json())
    assert_no_secrets(str(cfg.model_dump()))


def test_segredo_so_e_lido_explicitamente(valid_env):
    cfg = load_settings(env_file=None)
    assert cfg.rustfs_access_key.get_secret_value() == FAKE_ACCESS
    assert cfg.rustfs_secret_key.get_secret_value() == FAKE_SECRET


def test_configuracao_e_imutavel(valid_env):
    cfg = load_settings(env_file=None)
    with pytest.raises(Exception):  # noqa: B017 (pydantic levanta ValidationError)
        cfg.rustfs_bucket = "outro"


@pytest.mark.parametrize("missing", ["RUSTFS_SECRET_KEY", "RUSTFS_ENDPOINT", "SALE_FEE_RATE"])
def test_variavel_obrigatoria_ausente_da_erro_claro_sem_valores(valid_env, monkeypatch, missing):
    monkeypatch.delenv(missing)
    with pytest.raises(ConfigError) as info:
        load_settings(env_file=None)
    message = str(info.value)
    assert missing in message
    assert_no_secrets(message)
    assert info.value.__cause__ is None
    assert info.value.__suppress_context__ is True


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("RUSTFS_SECRET_KEY", "   "),
        ("RUSTFS_ACCESS_KEY", ""),
        ("RUSTFS_ENDPOINT", "rustfs.invalid:9000"),
        ("TCG_GROUP_ID", "99999"),
        ("TCG_SET_CODE", "XYZ"),
        ("SALE_FEE_RATE", "1.5"),
        ("SALE_FEE_RATE", "-0.1"),
        ("SALE_FEE_RATE", "quinze"),
    ],
)
def test_valor_invalido_e_recusado_sem_ecoar_valores(valid_env, monkeypatch, name, value):
    monkeypatch.setenv(name, value)
    with pytest.raises(ConfigError) as info:
        load_settings(env_file=None)
    message = str(info.value)
    assert name in message
    assert_no_secrets(message)
    if value.strip():
        assert value not in message


def test_erro_com_segredo_invalido_nao_ecoa_o_segredo(valid_env, monkeypatch):
    # Um valor só com espaços é inválido; a mensagem não pode repeti-lo.
    monkeypatch.setenv("RUSTFS_SECRET_KEY", "  ")
    monkeypatch.setenv("SALE_FEE_RATE", "2")
    with pytest.raises(ConfigError) as info:
        load_settings(env_file=None)
    assert "RUSTFS_SECRET_KEY" in str(info.value)
    assert_no_secrets(str(info.value))


def test_le_arquivo_env_ficticio_e_ambiente_tem_precedencia(tmp_path, monkeypatch):
    # Arquivo fictício criado no diretório temporário; nunca o .env real.
    fake_env = tmp_path / "fake.env"
    fake_env.write_text(
        "\n".join(f"{k}={v}" for k, v in VALID_ENV.items()) + "\n", encoding="utf-8"
    )
    monkeypatch.setenv("RUSTFS_BUCKET", "bucket-do-ambiente")
    cfg = load_settings(env_file=fake_env)
    assert cfg.rustfs_secret_key.get_secret_value() == FAKE_SECRET
    assert cfg.rustfs_bucket == "bucket-do-ambiente"


def test_settings_nao_le_env_implicitamente(valid_env, tmp_path):
    # Mesmo com um .env no diretório atual, Settings() sozinho não o lê.
    (tmp_path / ".env").write_text("RUSTFS_BUCKET=do-arquivo\n", encoding="utf-8")
    assert Settings().rustfs_bucket == "tcg"
