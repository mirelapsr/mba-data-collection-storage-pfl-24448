"""Execução diária agendada da coleta (T-18; plan.md E10; ADR-005 a registrar na T-41).

Duas peças, ambas sem rede nem escrita remota próprias:

- `run_daily`: envolve o `collect` de um dia. Garante uma execução por vez (trava local em
  `.pfl/daily.lock`), grava o log da execução em `.pfl/logs/daily_AAAA-MM-DD.log` e uma
  linha de auditoria em `.pfl/logs/daily_runs.jsonl`. A idempotência de `raw/` continua
  sendo do `collect` (PUT "se ausente"): rodar duas vezes no mesmo dia devolve 3.
- `register_task_command`: monta, **sem executar**, o comando do PowerShell que registra a
  tarefa diária às 18:00 no Agendador de Tarefas do Windows. Registrar a tarefa altera o
  ambiente e exige confirmação da aluna (AGENTS.md §2.2).

Fuso: America/Sao_Paulo, que é UTC−3 fixo desde o fim do horário de verão (Decreto
nº 9.772/2019). O pacote `tzdata` não está instalado no Windows da aluna, por isso o
deslocamento é fixo (`COLLECTION_UTC_OFFSET_HOURS=-3`), decisão registrada na T-07.

Nada aqui lê, imprime ou registra configuração ou credenciais: exceções do `collect` são
registradas só pelo tipo.
"""

from __future__ import annotations

import io
import json
import os
from collections.abc import Callable
from datetime import UTC, datetime, time, timedelta
from pathlib import Path
from typing import TextIO

from pfl.raw_layout import collection_date

DEFAULT_STATE_DIR = Path(".pfl")
TASK_NAME = "PFL-24448-coleta-diaria"
SCHEDULE_TIME = "18:00"  # America/Sao_Paulo (21:00 UTC); decisão P24 da T-06
SAO_PAULO_UTC_OFFSET_HOURS = -3
# O TCGCSV atualiza perto de 20:00 UTC (docs/fontes.md §1.5). Antes disso, o build
# disponível ainda é o do dia anterior (lacuna de 05/12, decisão P23).
TCGCSV_DAILY_UPDATE_UTC = time(20, 0)
LOCK_STALE_AFTER = timedelta(hours=2)

EXIT_FAILURE = 1
EXIT_LOCKED = 4


class _Tee(io.TextIOBase):
    """Escreve ao mesmo tempo no log e na saída padrão."""

    def __init__(self, *streams: TextIO):
        self._streams = streams

    def write(self, text: str) -> int:
        for stream in self._streams:
            stream.write(text)
        return len(text)


def _acquire_lock(lock: Path, now: datetime) -> tuple[bool, str | None]:
    """Cria a trava de forma exclusiva. Devolve (adquiriu, aviso)."""
    warning = None
    if lock.exists():
        try:
            started = datetime.fromisoformat(lock.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            started = datetime.fromtimestamp(lock.stat().st_mtime, UTC)
        if now - started < LOCK_STALE_AFTER:
            return False, None
        # Trava abandonada (execução anterior interrompida). É um arquivo local em
        # .pfl/, não um objeto de raw/: pode ser substituída.
        lock.unlink(missing_ok=True)
        warning = f"trava antiga de {started.isoformat(timespec='seconds')} substituída"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:  # outra execução criou a trava entre a checagem e a criação
        return False, None
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(now.isoformat(timespec="seconds"))
    return True, warning


def run_daily(
    collect: Callable[[TextIO], int],
    *,
    state_dir: Path = DEFAULT_STATE_DIR,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    out: TextIO,
) -> int:
    """Executa a coleta do dia com trava, log local e registro de auditoria.

    `collect` recebe o fluxo onde deve escrever e devolve o código de saída do
    `collect` (0 gravou, 3 já coletado, 1 falha, 2 configuração). `run_daily` devolve o
    mesmo código, ou 4 se outra execução diária ainda estiver rodando.
    """
    started = clock()
    d = collection_date(started, SAO_PAULO_UTC_OFFSET_HOURS)
    logs = state_dir / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    log_path = logs / f"daily_{d.isoformat()}.log"
    lock = state_dir / "daily.lock"

    with log_path.open("a", encoding="utf-8") as log:
        tee = _Tee(log, out)
        stamp = started.isoformat(timespec="seconds")
        print(f"=== daily D={d.isoformat()} início={stamp} (UTC) ===", file=tee)

        acquired, lock_warning = _acquire_lock(lock, started)
        if not acquired:
            print("outra execução diária está em andamento; nada foi feito. saída=4", file=tee)
            code = EXIT_LOCKED
        else:
            try:
                if lock_warning:
                    print(f"aviso: {lock_warning}", file=tee)
                if started.time() < TCGCSV_DAILY_UPDATE_UTC:
                    print(
                        "aviso: execução antes de 20:00 UTC; o TCGCSV pode ainda servir o "
                        "build do dia anterior (ver P23 na spec).",
                        file=tee,
                    )
                try:
                    code = collect(tee)
                except Exception as exc:  # noqa: BLE001 - registra só o tipo, sem valores
                    print(f"erro inesperado no collect: {type(exc).__name__}", file=tee)
                    code = EXIT_FAILURE
            finally:
                lock.unlink(missing_ok=True)

        finished = clock()
        print(f"=== fim={finished.isoformat(timespec='seconds')} saída={code} ===", file=tee)

    record = {
        "collection_date": d.isoformat(),
        "started_at_utc": started.isoformat(timespec="seconds"),
        "finished_at_utc": finished.isoformat(timespec="seconds"),
        "exit_code": code,
        "log": log_path.name,
    }
    with (logs / "daily_runs.jsonl").open("a", encoding="utf-8") as runs:
        runs.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    return code


def _ps_quote(value: str) -> str:
    """Aspas simples do PowerShell (literal): ' vira ''."""
    return "'" + value.replace("'", "''") + "'"


def register_task_command(repo_dir: Path, uv_executable: str) -> str:
    """Comando PowerShell que registra a tarefa diária. Só monta o texto; não executa."""
    description = (
        "Coleta diaria PFL 24448 (TCGCSV, PTAX, CDI) em raw/, idempotente. "
        "Log em .pfl/logs/. Saida 3 = ja coletado."
    )
    return "\n".join(
        [
            f"$acao = New-ScheduledTaskAction -Execute {_ps_quote(uv_executable)} "
            "-Argument 'run --frozen python -m pfl daily --allow-remote-write' "
            f"-WorkingDirectory {_ps_quote(str(repo_dir))}",
            f"$gatilho = New-ScheduledTaskTrigger -Daily -At {_ps_quote(SCHEDULE_TIME)}",
            "$ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable "
            "-MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 1)",
            f"Register-ScheduledTask -TaskName {_ps_quote(TASK_NAME)} "
            f"-Description {_ps_quote(description)} "
            "-Action $acao -Trigger $gatilho -Settings $ajustes",
        ]
    )


def verify_task_command() -> str:
    """Comando PowerShell, só de leitura, que mostra a tarefa e o último resultado."""
    return (
        f"Get-ScheduledTask -TaskName {_ps_quote(TASK_NAME)} | "
        "Get-ScheduledTaskInfo | Select-Object LastRunTime, LastTaskResult, NextRunTime"
    )


def local_offset_warning(local_offset: timedelta | None) -> str | None:
    """Aviso quando o relógio do Windows não está em UTC−3 (o gatilho usa a hora local)."""
    if local_offset == timedelta(hours=SAO_PAULO_UTC_OFFSET_HOURS):
        return None
    return (
        "aviso: o fuso local desta máquina não é UTC−3; o gatilho das 18:00 usa a hora "
        "local do Windows. Ajuste o horário do gatilho para 21:00 UTC no fuso local."
    )
