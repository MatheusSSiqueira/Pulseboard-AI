from pulseboard.tools import task_tools as t
from pulseboard.trello_service import normalize_status, to_trello_due


def test_normalize_status_variants():
    assert normalize_status("conduído") == "Concluído"
    assert normalize_status("CONCLUIDO") == "Concluído"
    assert normalize_status("done") == "Concluído"
    assert normalize_status("Em Andamento") == "Em andamento"
    assert normalize_status("todo") == "A fazer"
    assert normalize_status("xyz") is None


def test_due_date_is_noon_utc_to_avoid_off_by_one():
    assert to_trello_due("2026-12-11") == "2026-12-11T12:00:00.000Z"
    assert to_trello_due("11/12/2026") == "2026-12-11T12:00:00.000Z"
    assert to_trello_due("") is None


def test_full_flow(fake_trello):
    assert t.adicionar_tarefa("Estudar ADK", "capítulo 1", "2026-12-11")["ok"]
    assert t.listar_tarefas("a fazer")["total"] == 1
    assert t.mudar_status_tarefa("estudar adk", "conduído")["ok"]
    assert t.listar_tarefas("concluido")["total"] == 1
    assert t.listar_tarefas("a fazer")["total"] == 0
    assert t.remover_tarefa("Estudar ADK")["ok"]
    assert t.listar_tarefas()["total"] == 0


def test_errors_are_enveloped(fake_trello):
    assert not t.mudar_status_tarefa("nada", "concluido")["ok"]
    assert not t.mudar_status_tarefa("x", "invalido")["ok"]
    assert not t.listar_tarefas("invalido")["ok"]
    assert not t.listar_tarefas(quadro="Outro")["ok"]


def test_missing_credentials(monkeypatch):
    monkeypatch.setenv("TRELLO_API_KEY", "")
    monkeypatch.setenv("TRELLO_TOKEN", "")
    assert "Credenciais" in t.listar_quadros()["erro"]
