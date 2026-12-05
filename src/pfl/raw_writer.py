"""Gravador idempotente e append-only da camada `raw/` (T-10).

Atende RF-04, RNF-01 e RNF-03; plan.md E06 e §4.2 (regras de gravação 2, 3 e 5).
ADR-001 (idempotência) será registrado na T-41.

Garantias:
- **Nunca sobrescreve:** a gravação só acontece se a chave estiver livre. Primeiro um
  `HEAD`; depois um `PUT` condicional (`If-None-Match: *`), que também protege contra
  uma gravação concorrente entre o `HEAD` e o `PUT`.
- **Fallback:** se o armazenamento recusar o `PUT` condicional como não suportado
  ([H] H22, a confirmar na T-17), grava com `PUT` simples, já protegido pelo `HEAD`
  (seguro com um único executor, plan.md RT-02).
- **Nunca apaga:** este módulo não chama `delete_object`, `delete_objects` nem
  `copy_object` em nenhum caminho.
- **Só `raw/`:** chaves fora do prefixo bruto são recusadas antes de qualquer chamada.
- **Sem objeto parcial:** o conteúdo precisa estar inteiro em memória (`bytes`) antes
  da escrita, e um `PUT` S3 é atômico: se falhar, nenhum objeto fica gravado.

Fora do escopo da T-10: layout das chaves e metadados de coleta (T-11), criação do
cliente a partir da configuração e compatibilidade com o RustFS real (T-16, T-17).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from botocore.exceptions import ClientError

# Prefixo da camada bruta, conforme specs/tasks.md (T-10) e spec.md F9.
# [H] Se "tcg/" é o nome do bucket (RUSTFS_BUCKET=tcg) ou parte da chave ainda depende
# de L22 e L23 (mentoria); por isso o prefixo é um parâmetro do gravador.
DEFAULT_RAW_PREFIX = "tcg/raw/"

SHA256_METADATA_KEY = "sha256"

_NOT_FOUND_CODES = {"404", "NoSuchKey", "NotFound"}
_PRECONDITION_FAILED_CODES = {"412", "PreconditionFailed"}
_CONDITIONAL_UNSUPPORTED_CODES = {"501", "NotImplemented"}


class WriteStatus(StrEnum):
    CREATED = "created"
    ALREADY_EXISTS = "already_exists"


@dataclass(frozen=True)
class WriteResult:
    """Resultado de `put_if_absent`.

    `same_content` compara o SHA-256 do conteúdo oferecido com o do objeto existente:
    `True`/`False` quando o objeto já existia e tinha o hash nos metadados, `None` quando
    não foi possível comparar. O objeto existente nunca é alterado.
    """

    status: WriteStatus
    key: str
    sha256: str
    etag: str | None
    same_content: bool | None = None
    used_conditional_put: bool | None = None


def metadata_value(head: dict[str, Any] | None, name: str) -> str | None:
    """Lê um user-metadata ignorando maiúsculas/minúsculas.

    O RustFS da turma devolve as chaves com outra caixa (ex.: `Check` para `check`),
    verificado no storage-check de 2026-12-05.
    """
    meta = (head or {}).get("Metadata") or {}
    wanted = name.lower()
    for key, value in meta.items():
        if key.lower() == wanted:
            return value
    return None


class RawKeyError(ValueError):
    """Chave recusada: fora do prefixo de `raw/` ou malformada."""


def _error_code(exc: ClientError) -> str:
    error = exc.response.get("Error", {})
    status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
    return str(error.get("Code") or status or "")


def _is(exc: ClientError, codes: set[str]) -> bool:
    status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
    return _error_code(exc) in codes or str(status) in codes


class RawWriter:
    """Grava objetos em `raw/` somente se a chave ainda não existir."""

    def __init__(
        self,
        client: Any,
        bucket: str,
        *,
        raw_prefix: str = DEFAULT_RAW_PREFIX,
        conditional_put: bool = True,
    ) -> None:
        if not bucket:
            raise ValueError("bucket não pode ser vazio")
        if not raw_prefix.endswith("/") or raw_prefix.startswith("/") or "raw" not in raw_prefix:
            raise ValueError("raw_prefix deve ser um prefixo de raw/ terminado em '/'")
        self._client = client
        self._bucket = bucket
        self._raw_prefix = raw_prefix
        self._conditional_put = conditional_put

    @property
    def raw_prefix(self) -> str:
        return self._raw_prefix

    def validate_key(self, key: str) -> None:
        """Recusa chaves fora de `raw_prefix`, com segmentos vazios, `.` ou `..`."""
        if not isinstance(key, str) or not key.startswith(self._raw_prefix):
            raise RawKeyError(f"chave fora de {self._raw_prefix!r}")
        rest = key[len(self._raw_prefix) :]
        segments = rest.split("/")
        if not rest or any(s in ("", ".", "..") for s in segments) or "\\" in key:
            raise RawKeyError("chave malformada (segmento vazio, '.', '..' ou '\\')")

    def exists(self, key: str) -> bool:
        """Indica se a chave já existe (somente leitura; valida a chave antes)."""
        self.validate_key(key)
        return self._head(key) is not None

    def put_if_absent(
        self,
        key: str,
        body: bytes,
        *,
        metadata: dict[str, str] | None = None,
        content_type: str = "application/octet-stream",
    ) -> WriteResult:
        """Grava `body` em `key` se a chave estiver livre; caso contrário, não faz nada.

        Levanta `RawKeyError` para chave inválida, `TypeError`/`ValueError` para conteúdo
        inválido e propaga falhas do armazenamento (nada fica gravado nesses casos).
        """
        self.validate_key(key)
        if not isinstance(body, bytes | bytearray):
            raise TypeError("body deve ser bytes já baixados por inteiro")
        if not body:
            raise ValueError("body vazio não é gravado como coleta válida")
        body = bytes(body)
        digest = hashlib.sha256(body).hexdigest()
        meta = {**(metadata or {}), SHA256_METADATA_KEY: digest}

        existing = self._head(key)
        if existing is not None:
            return self._already_exists(key, digest, existing)

        put_kwargs = {
            "Bucket": self._bucket,
            "Key": key,
            "Body": body,
            "ContentType": content_type,
            "Metadata": meta,
        }
        used_conditional = self._conditional_put
        try:
            if used_conditional:
                response = self._client.put_object(**put_kwargs, IfNoneMatch="*")
            else:
                response = self._client.put_object(**put_kwargs)
        except ClientError as exc:
            if used_conditional and _is(exc, _PRECONDITION_FAILED_CODES):
                # Outra gravação ocupou a chave entre o HEAD e o PUT: nada é sobrescrito.
                return self._already_exists(key, digest, self._head(key))
            if used_conditional and _is(exc, _CONDITIONAL_UNSUPPORTED_CODES):
                # [H] H22: armazenamento sem PUT condicional; o HEAD acima já checou.
                used_conditional = False
                response = self._client.put_object(**put_kwargs)
            else:
                raise
        return WriteResult(
            status=WriteStatus.CREATED,
            key=key,
            sha256=digest,
            etag=response.get("ETag"),
            used_conditional_put=used_conditional,
        )

    def _head(self, key: str) -> dict[str, Any] | None:
        try:
            return self._client.head_object(Bucket=self._bucket, Key=key)
        except ClientError as exc:
            if _is(exc, _NOT_FOUND_CODES):
                return None
            raise

    def _already_exists(self, key: str, digest: str, head: dict[str, Any] | None) -> WriteResult:
        head = head or {}
        existing_digest = metadata_value(head, SHA256_METADATA_KEY)
        return WriteResult(
            status=WriteStatus.ALREADY_EXISTS,
            key=key,
            sha256=digest,
            etag=head.get("ETag"),
            same_content=None if existing_digest is None else existing_digest == digest,
        )
