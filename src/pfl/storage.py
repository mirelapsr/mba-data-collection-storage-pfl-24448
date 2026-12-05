"""Cliente S3 do RustFS e diagnóstico de compatibilidade (preparação da T-17).

- `make_s3_client` monta o cliente a partir da configuração segura (T-09). Criar o
  cliente não faz chamadas de rede. As credenciais só saem do `SecretStr` aqui.
- `storage_check` confere conexão, PUT condicional ([H] H22) e leitura de metadados num
  **prefixo de teste autorizado**, nunca em `raw/`. Ele não apaga nada: os objetos de
  teste ficam no prefixo de teste e são listados no relatório.

A execução contra o RustFS real é a T-17 e exige: L22/L23 respondidas e autorização
explícita de escrita da aluna (AGENTS.md §2.2).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

from botocore.exceptions import ClientError

from pfl.config import Settings
from pfl.raw_writer import metadata_value

# [H] Região usada quando RUSTFS_REGION está vazia; servidores S3 compatíveis
# costumam aceitar qualquer valor, mas isso só é confirmado na T-17.
FALLBACK_REGION = "us-east-1"


def make_s3_client(settings: Settings) -> Any:
    import boto3
    from botocore.config import Config

    return boto3.client(
        "s3",
        endpoint_url=settings.rustfs_endpoint,
        aws_access_key_id=settings.rustfs_access_key.get_secret_value(),
        aws_secret_access_key=settings.rustfs_secret_key.get_secret_value(),
        region_name=settings.rustfs_region or FALLBACK_REGION,
        config=Config(
            s3={"addressing_style": settings.rustfs_addressing_style},
            retries={"max_attempts": 3, "mode": "standard"},
            connect_timeout=10,
            read_timeout=60,
        ),
    )


@dataclass
class StorageCheckReport:
    bucket: str
    test_prefix: str
    connection_ok: bool = False
    write_ok: bool = False
    conditional_put_supported: bool | None = None
    metadata_ok: bool = False
    writer_mode: str | None = None  # "conditional" | "head+put"
    objects_left: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def lines(self) -> list[str]:
        def yn(v: bool | None) -> str:
            return "indefinido" if v is None else ("sim" if v else "não")

        return [
            f"bucket: {self.bucket}",
            f"prefixo de teste: {self.test_prefix}",
            f"conexão: {yn(self.connection_ok)}",
            f"gravação: {yn(self.write_ok)}",
            f"PUT condicional suportado: {yn(self.conditional_put_supported)}",
            f"metadados legíveis: {yn(self.metadata_ok)}",
            f"modo do gravador: {self.writer_mode or 'indefinido'}",
            f"objetos de teste deixados (sem DELETE): {', '.join(self.objects_left) or '-'}",
            *[f"erro: {e}" for e in self.errors],
        ]


def _code(exc: ClientError) -> str:
    err = exc.response.get("Error", {})
    status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
    return str(err.get("Code") or status)


def validate_test_prefix(test_prefix: str, raw_prefix: str) -> None:
    if not test_prefix or not test_prefix.endswith("/") or test_prefix.startswith("/"):
        raise ValueError("prefixo de teste deve ser não vazio, relativo e terminar em '/'")
    if test_prefix.startswith(raw_prefix) or raw_prefix.startswith(test_prefix):
        raise ValueError("prefixo de teste não pode estar dentro de raw/ nem contê-lo")
    if ".." in test_prefix.split("/"):
        raise ValueError("prefixo de teste não pode conter '..'")


def storage_check(
    client: Any, bucket: str, test_prefix: str, raw_prefix: str
) -> StorageCheckReport:
    validate_test_prefix(test_prefix, raw_prefix)
    report = StorageCheckReport(bucket=bucket, test_prefix=test_prefix)
    key = f"{test_prefix}storage-check-{uuid.uuid4().hex[:12]}.txt"

    try:
        client.head_bucket(Bucket=bucket)
        report.connection_ok = True
    except ClientError as exc:
        report.errors.append(f"head_bucket: {_code(exc)}")
        return report
    except Exception as exc:  # noqa: BLE001
        report.errors.append(f"conexão: {type(exc).__name__}")
        return report

    # 1ª gravação condicional numa chave nova.
    try:
        client.put_object(
            Bucket=bucket, Key=key, Body=b"1", Metadata={"check": "1"}, IfNoneMatch="*"
        )
        report.write_ok = True
        report.objects_left.append(key)
    except ClientError as exc:
        if _code(exc) not in {"501", "NotImplemented"}:
            report.errors.append(f"put condicional: {_code(exc)}")
            return report
        report.conditional_put_supported = False
        client.put_object(Bucket=bucket, Key=key, Body=b"1", Metadata={"check": "1"})
        report.write_ok = True
        report.objects_left.append(key)

    try:
        head = client.head_object(Bucket=bucket, Key=key)
        report.metadata_ok = metadata_value(head, "check") == "1"
    except ClientError as exc:
        report.errors.append(f"head_object: {_code(exc)}")

    # 2ª gravação condicional na mesma chave: precisa ser recusada com 412.
    if report.conditional_put_supported is None:
        try:
            client.put_object(Bucket=bucket, Key=key, Body=b"2", IfNoneMatch="*")
            # Aceitou: o servidor ignorou o cabeçalho e sobrescreveu o objeto de teste.
            report.conditional_put_supported = False
        except ClientError as exc:
            report.conditional_put_supported = _code(exc) in {"412", "PreconditionFailed"}
            if not report.conditional_put_supported:
                report.errors.append(f"2º put condicional: {_code(exc)}")

    report.writer_mode = "conditional" if report.conditional_put_supported else "head+put"
    return report
