"""JSON Hub como ferramentas do agente."""

from __future__ import annotations

import json

from .. import json_hub
from .task_tools import _guard, adicionar_tarefa, listar_tarefas


def json_hub_validar(texto_json: str) -> dict:
    """Valida se um texto é JSON válido (indica linha/coluna do erro)."""
    return json_hub.validate_json(texto_json)


def json_hub_formatar(texto_json: str, minificar: bool = False) -> dict:
    """Formata (indentado) ou minifica um JSON."""
    return json_hub.format_json(texto_json, minify=minificar)


def json_hub_consultar(texto_json: str, caminho: str) -> dict:
    """Extrai um valor de um JSON por caminho, ex.: `tarefas[0].nome`."""
    return json_hub.query_json(texto_json, caminho)


def json_hub_comparar(json_a: str, json_b: str) -> dict:
    """Compara dois JSON e lista adições, remoções e alterações."""
    return json_hub.diff_json(json_a, json_b)


@_guard
def exportar_tarefas_json(status: str = "todas", quadro: str = "") -> dict:
    """Exporta as tarefas do quadro como JSON validado pelo contrato do JSON Hub."""
    res = listar_tarefas(status, quadro)
    if not res["ok"]:
        return res
    payload = [
        {k: v for k, v in {"nome": t["nome"], "descricao": t["descricao"], "status": t["status"]}.items() if v} for t in res["tarefas"]
    ]
    return {"ok": True, "total": len(payload), "json": json.dumps(payload, ensure_ascii=False, indent=2)}


@_guard
def importar_tarefas_json(texto_json: str, quadro: str = "") -> dict:
    """Valida um JSON de tarefas (`[{"nome":..., "descricao":..., "vencimento":"AAAA-MM-DD"}]`) e cria os cards."""
    checked = json_hub.validate_tasks_json(texto_json)
    if not checked["ok"]:
        return {"ok": False, "erro": "JSON inválido para o contrato de tarefas", "detalhes": checked.get("erros") or checked.get("erro")}
    created, failed = [], []
    for t in checked["tarefas"]:
        r = adicionar_tarefa(t["nome"], t.get("descricao", ""), t.get("vencimento", ""), quadro)
        (created if r["ok"] else failed).append(t["nome"] if r["ok"] else {"nome": t["nome"], "erro": r["erro"]})
    return {"ok": not failed, "criadas": created, "falhas": failed}


HUB_TOOLS = [json_hub_validar, json_hub_formatar, json_hub_consultar, json_hub_comparar, exportar_tarefas_json, importar_tarefas_json]
