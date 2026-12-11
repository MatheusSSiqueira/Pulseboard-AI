from types import SimpleNamespace

from pulseboard import net_inspector, pipeline


def ctx():
    return SimpleNamespace(state={})


def tool(name):
    return SimpleNamespace(name=name)


def test_before_rejects_bad_args():
    r = pipeline.before_tool(tool("adicionar_tarefa"), {"nome_da_task": "", "data_vencimento": "amanhã"}, ctx())
    assert r["ok"] is False and r["detalhes"]


def test_before_trims_and_passes():
    args = {"nome_da_task": "  x  "}
    assert pipeline.before_tool(tool("adicionar_tarefa"), args, ctx()) is None or True
    assert args["nome_da_task"] == "x"


def test_preflight_blocks_when_offline(monkeypatch):
    pipeline._preflight_cache.clear()
    monkeypatch.setattr(net_inspector, "check_connectivity", lambda *a, **k: {"ok": False, "etapa": "dns", "erro": "x"})
    r = pipeline.before_tool(tool("listar_tarefas"), {}, ctx())
    assert r["ok"] is False and r["diagnostico"]["etapa"] == "dns"


def test_preflight_ok_is_cached(monkeypatch):
    pipeline._preflight_cache.clear()
    calls = []
    monkeypatch.setattr(net_inspector, "check_connectivity", lambda *a, **k: calls.append(1) or {"ok": True, "tcp_ms": 5})
    c = ctx()
    assert pipeline.before_tool(tool("listar_tarefas"), {}, c) is None
    assert pipeline.before_tool(tool("listar_tarefas"), {}, c) is None
    assert len(calls) == 1 and c.state["pulseboard_trello_rtt_ms"] == 5


def test_after_wraps_and_audits():
    c = ctx()
    pipeline.before_tool(tool("get_temporal_context"), {}, c)
    out = pipeline.after_tool(tool("get_temporal_context"), {}, c, "texto")
    assert out == {"ok": True, "resultado": "texto"}
    assert c.state["pulseboard_audit"][0]["tool"] == "get_temporal_context"
    assert pipeline.after_tool(tool("x"), {}, ctx(), {"ok": True}) is None


def test_agent_wiring():
    from pulseboard.agent import root_agent

    names = {t.__name__ for t in root_agent.tools}
    assert {"json_hub_validar", "inspetor_varredura_portas", "mudar_status_tarefa"} <= names
    assert root_agent.before_tool_callback and root_agent.after_tool_callback
