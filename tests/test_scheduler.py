"""Testes da T-18: execução diária (`daily`) e comando de registro no Agendador.

Sem rede e sem RustFS: o cliente S3 é o moto e o HTTP é falso. Nenhum teste registra
tarefa no Windows; o comando de registro só é montado e conferido como texto.
"""

import io
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from conftest import FAKE_ACCESS, FAKE_SECRET, FakeHttp, snapshot
from pfl.cli import EXIT_ALREADY_COLLECTED, EXIT_OK, EXIT_USAGE, main, run_schedule_command
from pfl.config import load_settings
from pfl.scheduler import (
    EXIT_FAILURE,
    EXIT_LOCKED,
    LOCK_STALE_AFTER,
    SCHEDULE_TIME,
    TASK_NAME,
    local_offset_warning,
    register_task_command,
    run_daily,
)

# 18:00 em America/Sao_Paulo (UTC−3) = 21:00 UTC: horário decidido na P24.
AT_18H_BRT = datetime(2026, 12, 5, 21, 0, 0, tzinfo=UTC)


class Clock:
    def __init__(self, start=AT_18H_BRT):
        self.now = start

    def __call__(self):
        self.now += timedelta(seconds=1)
        return self.now


def run_cli(argv, *, s3=None, http=None, clock=None, factory_calls=None):
    out = io.StringIO()

    def factory(_settings):
        if factory_calls is not None:
            factory_calls.append(1)
        return s3

    code = main(
        argv,
        settings_loader=lambda: load_settings(env_file=None),
        client_factory=factory,
        http=http or FakeHttp(),
        clock=clock or Clock(),
        out=out,
        sleep=lambda _s: None,
    )
    return code, out.getvalue()


def runs(state_dir: Path):
    path = state_dir / "logs" / "daily_runs.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


# run_daily isolado (collect injetado).


def test_daily_grava_log_e_registro_de_auditoria(tmp_path):
    out = io.StringIO()
    code = run_daily(
        lambda s: print("coletado", file=s) or 0, state_dir=tmp_path, out=out, clock=Clock()
    )
    assert code == EXIT_OK
    log = (tmp_path / "logs" / "daily_2026-12-05.log").read_text(encoding="utf-8")
    assert "daily D=2026-12-05" in log and "coletado" in log and "saída=0" in log
    assert "coletado" in out.getvalue()  # o log também vai para a saída padrão
    [record] = runs(tmp_path)
    assert record["collection_date"] == "2026-12-05"
    assert record["exit_code"] == 0
    assert not (tmp_path / "daily.lock").exists()  # trava liberada


def test_daily_data_d_no_fuso_de_sao_paulo(tmp_path):
    # 02:30 UTC de 06/12 ainda é 05/12 em UTC−3.
    clock = Clock(datetime(2026, 12, 6, 2, 30, tzinfo=UTC))
    run_daily(lambda s: 0, state_dir=tmp_path, out=io.StringIO(), clock=clock)
    assert runs(tmp_path)[0]["collection_date"] == "2026-12-05"


def test_daily_avisa_quando_roda_antes_da_atualizacao_do_tcgcsv(tmp_path):
    out = io.StringIO()
    clock = Clock(datetime(2026, 12, 5, 3, 54, tzinfo=UTC))  # 00:54 BRT, como a lacuna P23
    run_daily(lambda s: 0, state_dir=tmp_path, out=out, clock=clock)
    assert "antes de 20:00 UTC" in out.getvalue()


def test_daily_no_horario_agendado_nao_avisa(tmp_path):
    out = io.StringIO()
    run_daily(lambda s: 0, state_dir=tmp_path, out=out, clock=Clock())
    assert "antes de 20:00 UTC" not in out.getvalue()


def test_daily_recusa_execucao_concorrente(tmp_path):
    (tmp_path / "daily.lock").write_text(AT_18H_BRT.isoformat(), encoding="utf-8")
    calls = []
    code = run_daily(
        lambda s: calls.append(1) or 0, state_dir=tmp_path, out=io.StringIO(), clock=Clock()
    )
    assert code == EXIT_LOCKED
    assert calls == []
    assert (tmp_path / "daily.lock").exists()  # a trava alheia não é removida
    assert runs(tmp_path)[0]["exit_code"] == EXIT_LOCKED


def test_daily_substitui_trava_abandonada(tmp_path):
    old = AT_18H_BRT - LOCK_STALE_AFTER - timedelta(minutes=1)
    (tmp_path / "daily.lock").write_text(old.isoformat(), encoding="utf-8")
    out = io.StringIO()
    code = run_daily(lambda s: 0, state_dir=tmp_path, out=out, clock=Clock())
    assert code == EXIT_OK
    assert "trava antiga" in out.getvalue()
    assert not (tmp_path / "daily.lock").exists()


def test_daily_excecao_vira_falha_registrada_sem_mensagem(tmp_path):
    def boom(_stream):
        raise RuntimeError(f"detalhe com {FAKE_SECRET}")

    out = io.StringIO()
    code = run_daily(boom, state_dir=tmp_path, out=out, clock=Clock())
    assert code == EXIT_FAILURE
    log = (tmp_path / "logs" / "daily_2026-12-05.log").read_text(encoding="utf-8")
    assert "RuntimeError" in log
    assert FAKE_SECRET not in log and FAKE_SECRET not in out.getvalue()
    assert not (tmp_path / "daily.lock").exists()


# Subcomando `daily` ponta a ponta (moto + HTTP falso).


def test_cli_daily_idempotente_com_log(settings_env, s3, tmp_path):
    code1, out1 = run_cli(["daily", "--allow-remote-write"], s3=s3)
    before = snapshot(s3)
    code2, out2 = run_cli(["daily", "--allow-remote-write"], s3=s3)
    assert code1 == EXIT_OK and code2 == EXIT_ALREADY_COLLECTED
    assert snapshot(s3) == before  # listagem e ETags idênticos
    assert len(before) == 4
    assert all(k.startswith("raw/") for k in before)
    assert "raw/bcb_ptax/group_id=24448/dt=2026-12-05/ptax.json" in before
    assert [r["exit_code"] for r in runs(tmp_path / ".pfl")] == [0, 3]
    log = (tmp_path / ".pfl" / "logs" / "daily_2026-12-05.log").read_text(encoding="utf-8")
    assert log.count("=== daily D=2026-12-05") == 2
    assert list((tmp_path / ".pfl" / "manifests").glob("2026-12-05_*.json"))
    for text in (out1, out2, log):
        assert FAKE_ACCESS not in text and FAKE_SECRET not in text


def test_cli_daily_sem_autorizacao_so_registra_o_plano(settings_env, tmp_path):
    http, calls = FakeHttp(), []
    code, out = run_cli(["daily"], http=http, factory_calls=calls)
    assert code == EXIT_OK
    assert http.calls == [] and calls == []
    assert "[dry-run]" in out
    assert (tmp_path / ".pfl" / "logs" / "daily_2026-12-05.log").exists()


def test_cli_daily_erro_de_configuracao_fica_no_log(monkeypatch, tmp_path):
    monkeypatch.delenv("RUSTFS_ENDPOINT", raising=False)
    code, out = run_cli(["daily", "--allow-remote-write"])
    assert code == EXIT_USAGE
    log = (tmp_path / ".pfl" / "logs" / "daily_2026-12-05.log").read_text(encoding="utf-8")
    assert "Configuração inválida" in log
    assert runs(tmp_path / ".pfl")[0]["exit_code"] == EXIT_USAGE


# Comando de registro no Agendador (só texto; nada é executado).


def test_comando_de_registro_diario_as_18h():
    cmd = register_task_command(Path(r"C:\repo pfl"), r"C:\Users\x\.local\bin\uv.exe")
    assert SCHEDULE_TIME == "18:00"
    assert "New-ScheduledTaskTrigger -Daily -At '18:00'" in cmd
    assert f"-TaskName '{TASK_NAME}'" in cmd
    assert "-Execute 'C:\\Users\\x\\.local\\bin\\uv.exe'" in cmd
    assert "-Argument 'run --frozen python -m pfl daily --allow-remote-write'" in cmd
    assert "-WorkingDirectory 'C:\\repo pfl'" in cmd
    assert "-MultipleInstances IgnoreNew" in cmd
    assert "Unregister" not in cmd and "-Force" not in cmd


def test_comando_de_registro_escapa_aspas_simples():
    cmd = register_task_command(Path("C:/a'b"), "uv.exe")
    assert "'C:\\a''b'" in cmd or "'C:/a''b'" in cmd


def test_aviso_de_fuso_local():
    assert local_offset_warning(timedelta(hours=-3)) is None
    assert "não é UTC−3" in local_offset_warning(timedelta(hours=0))


def test_cli_schedule_command_so_imprime(tmp_path):
    out = io.StringIO()
    code = run_schedule_command(
        out, repo_dir=tmp_path, uv_executable="uv.exe", local_offset=timedelta(hours=-3)
    )
    text = out.getvalue()
    assert code == EXIT_OK
    assert "NÃO foi executado" in text
    assert "Register-ScheduledTask" in text and "Get-ScheduledTaskInfo" in text
    assert "aviso" not in text


def test_cli_schedule_command_sem_uv(tmp_path, monkeypatch):
    monkeypatch.setattr("pfl.cli.shutil.which", lambda _name: None)
    out = io.StringIO()
    assert run_schedule_command(out, repo_dir=tmp_path) == EXIT_USAGE
