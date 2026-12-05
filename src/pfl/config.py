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
from typing import Literal

from pydantic import Field, SecretStr, ValidationError, field_validator
from pydantic_core import PydanticUseDefault
from pydantic_settings import BaseSettings, SettingsConfigDict

from pfl import GROUP_ID, SET_CODE, sources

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

    # Endereços das fontes: confirmados na T-12 (pfl.sources e docs/fontes.md, com a
    # origem citada). Uma variável vazia usa o padrão confirmado. Placeholders aceitos
    # estão em pfl.collectors.TEMPLATE_PLACEHOLDERS.
    tcgcsv_products_url_template: str = sources.TCGCSV_PRODUCTS_URL_TEMPLATE
    tcgcsv_prices_url_template: str = sources.TCGCSV_PRICES_URL_TEMPLATE
    ptax_url_template: str = sources.PTAX_URL_TEMPLATE
    cdi_url_template: str = sources.CDI_URL_TEMPLATE

    # Janela de datas pedida a PTAX e CDI (plan.md §4.2). Tamanho: [H], ajustável.
    ptax_window_days: int = Field(default=7, ge=1, le=366)
    cdi_window_days: int = Field(default=7, ge=1, le=366)
    http_timeout_seconds: float = Field(default=60, gt=0, le=600)

    # Layout de raw/ (T-11). Padrões = decisões consolidadas na T-06/T-07 (spec.md §4.1).
    # Fuso America/Sao_Paulo = UTC−3 fixo desde 2019 (sem horário de verão). [F] L13
    collection_utc_offset_hours: int = Field(default=-3, ge=-12, le=14)
    # Bucket `tcg` (RUSTFS_BUCKET); `raw/` é o prefixo da chave dentro dele. [F] L22
    raw_prefix: str = Field(default="raw/", min_length=1)
    # PTAX e CDI por coleção: raw/bcb_ptax/group_id=24448/ e raw/bcb_cdi/group_id=24448/. [F] L23
    bcb_prefix_include_group_id: bool = True
    rustfs_addressing_style: Literal["path", "virtual"] = "path"  # confirmado na T-17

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

    @field_validator(
        "tcgcsv_products_url_template",
        "tcgcsv_prices_url_template",
        "ptax_url_template",
        "cdi_url_template",
        mode="before",
    )
    @classmethod
    def _empty_template_uses_default(cls, v: object) -> object:
        if isinstance(v, str) and not v.strip():
            raise PydanticUseDefault()
        return v

    @field_validator(
        "tcgcsv_products_url_template",
        "tcgcsv_prices_url_template",
        "ptax_url_template",
        "cdi_url_template",
    )
    @classmethod
    def _template_https(cls, v: str) -> str:
        if not v.startswith("https://"):
            raise ValueError("deve começar com https://")
        return v

    @field_validator("raw_prefix")
    @classmethod
    def _raw_prefix_shape(cls, v: str) -> str:
        if not v.endswith("/") or v.startswith("/") or "raw" not in v.split("/"):
            raise ValueError("deve terminar em '/' e conter o segmento 'raw'")
        return v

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
