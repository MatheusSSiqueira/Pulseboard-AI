import subprocess

from pulseboard import cli, net_inspector


def test_doctor_success(monkeypatch, fake_trello, capsys):
    monkeypatch.setenv("GOOGLE_API_KEY", "g-key")
    monkeypatch.setenv("TRELLO_API_KEY", "t-key")
    monkeypatch.setenv("TRELLO_TOKEN", "t-tok")
    monkeypatch.setattr(net_inspector, "check_connectivity", lambda h, p: {"ok": True, "tcp_ms": 10.0, "tls": {"versao": "TLSv1.3"}})
    assert cli.doctor() == 0
    assert "Quadro 'DIO'" in capsys.readouterr().out


def test_doctor_fails_without_keys(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "")
    monkeypatch.setenv("TRELLO_API_KEY", "")
    monkeypatch.setenv("TRELLO_TOKEN", "")
    monkeypatch.setattr(net_inspector, "check_connectivity", lambda h, p: {"ok": False, "etapa": "dns", "erro": "offline"})
    assert cli.doctor() == 1


def test_setup_board_success(fake_trello, capsys):
    assert cli.setup_board() == 0
    assert "Quadro 'DIO' pronto" in capsys.readouterr().out


def test_setup_board_friendly_error(monkeypatch, capsys):
    monkeypatch.setenv("TRELLO_API_KEY", "")
    monkeypatch.setenv("TRELLO_TOKEN", "")
    assert cli.setup_board() == 1
    assert "Não foi possível configurar" in capsys.readouterr().out


def test_web_launcher_codespaces_flag(monkeypatch):
    captured = []
    monkeypatch.setattr(subprocess, "call", lambda cmd: captured.extend(cmd) or 0)
    monkeypatch.setenv("CODESPACES", "true")
    assert cli.main(["web", "--port", "9000"]) == 0
    assert "--logo-text" in captured and "Pulseboard AI" in captured
    assert "--allow_origins" in captured and "*" in captured
    assert "--port" in captured and "9000" in captured
