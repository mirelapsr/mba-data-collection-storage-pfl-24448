"""Configuração segura do pipeline PFL (T-09; plan.md E12, E22; RNF-06, RNF-07).

Lê as variáveis listadas em `.env.example` do ambiente e, opcionalmente, de um `.env`
local (ignorado pelo Git). As credenciais do RustFS são `SecretStr`: não aparecem em
`str`, `repr`, logs nem mensagens de erro, e só são lidas com `.get_secret_value()`
no ponto exato de uso.

Regras:
- Use `load_settings()` em vez de instanciar `Settings` diretamente: ele converte erros
  de validação em `ConfigError`, cuja mensagem cita só o nome da variável e o problema,
  nunca o valor recebido.
- Nunca imprima nem logue a configuração inteira (plan.md RT-06).
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from pydantic import Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from pfl import GROUP_ID, SET_CODE

DEFAULT_ENV_FILE = ".env"


class ConfigError(RuntimeError):
    """Configuração ausente ou inválida. A mensagem nunca contém valores recebidos."""


class Settings(BaseSettings):
    """Configuração do pipeline. Cada campo corresponde a uma variável de `.env.example`."""

    model_config = SettingsConfigDict(
        env_file=None,  # o arquivo é escolhido explicitamente em load_settings()
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )

    # RustFS da turma (S3 compatível). Valores só no ambiente ou no .env local.
    rustfs_endpoint: str = Field(min_length=1)
    rustfs_access_key: SecretStr
    rustfs_secret_key: SecretStr
    rustfs_bucket: str = Field(min_length=1)
    rustfs_region: str | None = None

    # Coleção (fatos do AGENTS.md: groupId 24448, sigla PFL).
    tcg_group_id: int
    tcg_set_code: str = Field(min_length=1)
    tcg_set_name: str = Field(min_length=1)

    # Coleta e parâmetros.
    tcgcsv_user_agent: str = Field(min_length=1)
    sale_fee_rate: Decimal = Field(ge=0, lt=1)

    @field_validator("rustfs_endpoint")
    @classmethod
    def _endpoint_http(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("deve começar com http:// ou https://")
        return v.rstrip("/")

    @field_validator("rustfs_access_key", "rustfs_secret_key")
    @classmethod
    def _secret_not_empty(cls, v: SecretStr) -> SecretStr:
        if not v.get_secret_value().strip():
            raise ValueError("não pode ser vazia")
        return v

    @field_validator("rustfs_region", mode="before")
    @classmethod
    def _empty_region_is_none(cls, v: object) -> object:
        return None if isinstance(v, str) and not v.strip() else v

    @field_validator("tcg_group_id")
    @classmethod
    def _group_id_pfl(cls, v: int) -> int:
        if v != GROUP_ID:
            raise ValueError(f"deve ser {GROUP_ID} (coleção PFL)")
        return v

    @field_validator("tcg_set_code")
    @classmethod
    def _set_code_pfl(cls, v: str) -> str:
        if v != SET_CODE:
            raise ValueError(f"deve ser {SET_CODE}")
        return v


def load_settings(env_file: str | Path | None = DEFAULT_ENV_FILE) -> Settings:
    """Carrega e valida a configuração.

    `env_file=None` usa só as variáveis de ambiente. Variáveis de ambiente têm
    precedência sobre o arquivo. Em caso de erro, levanta `ConfigError` sem valores.
    """
    try:
        return Settings(_env_file=env_file)
    except ValidationError as exc:
        problems = []
        for err in exc.errors(include_input=False, include_url=False):
            name = ".".join(str(p) for p in err["loc"]).upper() or "?"
            problems.append(f"{name}: {err['msg']}")
        raise ConfigError(
            "Configuração inválida ou ausente (veja .env.example): " + "; ".join(problems)
        ) from None
