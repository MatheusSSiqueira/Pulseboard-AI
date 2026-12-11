"""Pipeline de ferramentas: JSON Hub + TCP/IP Inspector embutidos no ciclo de cada tool-call.

before_tool_callback
  1. JSON Hub  → valida/limpa os argumentos com JSON Schema (o modelo recebe o erro e se corrige).
  2. Inspector → pré-checagem DNS/TCP/TLS de api.trello.com antes de ferramentas do Trello.
after_tool_callback
  3. JSON Hub  → garante o envelope `{"ok": bool}` e valida a resposta.
  4. Auditoria → registra latência/resultado em `state['pulseboard_audit']` e no log.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from . import json_hub, net_inspector

log = logging.getLogger("pulseboard.pipeline")

TRELLO_TOOLS = {
    "listar_quadros",
    "adicionar_tarefa",
    "listar_tarefas",
    "mudar_status_tarefa",
    "remover_tarefa",
    "exportar_tarefas_json",
    "importar_tarefas_json",
}
_str = {"type": "string"}
ARG_SCHEMAS: dict[str, dict] = {
    "adicionar_tarefa": {
        "type": "object",
        "required": ["nome_da_task"],
        "properties": {
            "nome_da_task": {"type": "string", "minLength": 1, "maxLength": 200},
            "descricao_da_task": {"type": "string", "maxLength": 16384},
            "data_vencimento": {"type": "string", "pattern": r"^$|^\d{4}[-/]\d{2}[-/]\d{2}$|^\d{2}/\d{2}/\d{4}$"},
            "quadro": _str,
        },
    },
    "mudar_status_tarefa": {
        "type": "object",
        "required": ["nome_da_task", "novo_status"],
        "properties": {"nome_da_task": {"type": "string", "minLength": 1}, "novo_status": {"type": "string", "minLength": 1}},
    },
    "remover_tarefa": {"type": "object", "required": ["nome_da_task"], "properties": {"nome_da_task": {"type": "string", "minLength": 1}}},
    "inspetor_conectividade": {
        "type": "object",
        "properties": {"host": {"type": "string", "minLength": 1}, "porta": {"type": "integer", "minimum": 1, "maximum": 65535}},
    },
    "inspetor_varredura_portas": {
        "type": "object",
        "required": ["alvo"],
        "properties": {"alvo": {"type": "string", "minLength": 1}, "autorizado": {"type": "boolean"}},
    },
}
PREFLIGHT_TTL = 30.0
_preflight_cache: dict[str, float] = {}


def _clean(args: dict[str, Any]) -> None:
    for k, v in list(args.items()):
        if isinstance(v, str):
            args[k] = v.strip()


def before_tool(tool, args: dict[str, Any], tool_context) -> dict | None:
    name = tool.name
    _clean(args)
    schema = ARG_SCHEMAS.get(name)
    if schema:
        errors = json_hub.schema_errors(args, schema)
        if errors:
            log.warning("args inválidos em %s: %s", name, errors)
            return {"ok": False, "erro": "Argumentos inválidos (JSON Hub)", "detalhes": errors}
    if name in TRELLO_TOOLS:
        now = time.monotonic()
        if now - _preflight_cache.get("trello", -1e9) > PREFLIGHT_TTL:
            check = net_inspector.check_connectivity("api.trello.com", 443, timeout=3.0)
            if not check["ok"]:
                return {"ok": False, "erro": "Sem conectividade com o Trello (TCP/IP Inspector)", "diagnostico": check}
            _preflight_cache["trello"] = now
            tool_context.state["pulseboard_trello_rtt_ms"] = check.get("tcp_ms")
    tool_context.state[f"temp:t0:{name}"] = time.perf_counter()
    return None


def after_tool(tool, args: dict[str, Any], tool_context, tool_response: Any) -> dict | None:
    name = tool.name
    resp = tool_response
    if not isinstance(resp, dict) or "ok" not in resp:
        resp = {"ok": True, "resultado": tool_response}
    errors = json_hub.schema_errors(resp, json_hub.ENVELOPE_SCHEMA)
    t0 = tool_context.state.get(f"temp:t0:{name}")
    entry = {
        "tool": name,
        "ok": bool(resp.get("ok")) and not errors,
        "ms": round((time.perf_counter() - t0) * 1000, 1) if t0 else None,
    }
    audit = list(tool_context.state.get("pulseboard_audit", []))[-49:]
    tool_context.state["pulseboard_audit"] = [*audit, entry]
    log.info("tool=%s ok=%s ms=%s", name, entry["ok"], entry["ms"])
    return resp if resp is not tool_response else None
