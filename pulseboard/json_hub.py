"""JSON Hub: validar, formatar, consultar, comparar e checar contratos JSON.

Usado de duas formas: (1) como ferramentas expostas ao agente e (2) direto no pipeline
(`pipeline.py`), validando argumentos e respostas de cada ferramenta contra JSON Schema.
"""

from __future__ import annotations

import json
import re
from typing import Any

from jsonschema import Draft202012Validator

TASK_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "PulseboardTask",
    "type": "object",
    "required": ["nome"],
    "additionalProperties": False,
    "properties": {
        "nome": {"type": "string", "minLength": 1, "maxLength": 200},
        "descricao": {"type": "string", "maxLength": 16384},
        "vencimento": {"type": "string", "pattern": r"^\d{4}[-/]\d{2}[-/]\d{2}$|^\d{2}/\d{2}/\d{4}$"},
        "status": {"type": "string"},
    },
}
TASK_LIST_SCHEMA: dict[str, Any] = {"type": "array", "minItems": 1, "maxItems": 100, "items": TASK_SCHEMA}

ENVELOPE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["ok"],
    "properties": {"ok": {"type": "boolean"}, "mensagem": {"type": "string"}, "erro": {"type": "string"}},
}


def parse(text: str) -> tuple[Any | None, dict | None]:
    """Retorna (valor, None) ou (None, erro com linha/coluna)."""
    try:
        return json.loads(text), None
    except json.JSONDecodeError as e:
        return None, {"mensagem": e.msg, "linha": e.lineno, "coluna": e.colno, "posicao": e.pos}


def validate_json(text: str) -> dict:
    value, err = parse(text)
    if err:
        return {"ok": False, "valido": False, "erro": err}
    return {"ok": True, "valido": True, "tipo": type(value).__name__}


def format_json(text: str, minify: bool = False, sort_keys: bool = False) -> dict:
    value, err = parse(text)
    if err:
        return {"ok": False, "erro": err}
    out = (
        json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=sort_keys)
        if minify
        else json.dumps(value, ensure_ascii=False, indent=2, sort_keys=sort_keys)
    )
    return {"ok": True, "json": out, "bytes": len(out.encode())}


_TOKEN = re.compile(r"[^.\[\]]+|\[\d+\]")


def query(value: Any, path: str) -> Any:
    """Consulta por caminho: `tarefas[0].nome`. Levanta KeyError/IndexError se não existir."""
    cur = value
    for tok in _TOKEN.findall(path):
        cur = cur[int(tok[1:-1])] if tok.startswith("[") else cur[tok]
    return cur


def query_json(text: str, path: str) -> dict:
    value, err = parse(text)
    if err:
        return {"ok": False, "erro": err}
    try:
        return {"ok": True, "resultado": query(value, path)}
    except (KeyError, IndexError, TypeError):
        return {"ok": False, "erro": {"mensagem": f"Caminho '{path}' não encontrado"}}


def diff(a: Any, b: Any, prefix: str = "$") -> list[dict]:
    out: list[dict] = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            p = f"{prefix}.{k}"
            if k not in a:
                out.append({"caminho": p, "tipo": "adicionado", "depois": b[k]})
            elif k not in b:
                out.append({"caminho": p, "tipo": "removido", "antes": a[k]})
            else:
                out += diff(a[k], b[k], p)
    elif isinstance(a, list) and isinstance(b, list):
        for i in range(max(len(a), len(b))):
            p = f"{prefix}[{i}]"
            if i >= len(a):
                out.append({"caminho": p, "tipo": "adicionado", "depois": b[i]})
            elif i >= len(b):
                out.append({"caminho": p, "tipo": "removido", "antes": a[i]})
            else:
                out += diff(a[i], b[i], p)
    elif a != b:
        out.append({"caminho": prefix, "tipo": "alterado", "antes": a, "depois": b})
    return out


def diff_json(a: str, b: str) -> dict:
    va, ea = parse(a)
    vb, eb = parse(b)
    if ea or eb:
        return {"ok": False, "erro": {"A": ea, "B": eb}}
    changes = diff(va, vb)
    return {"ok": True, "iguais": not changes, "diferencas": changes}


def schema_errors(value: Any, schema: dict) -> list[str]:
    v = Draft202012Validator(schema)
    return [
        f"{'/'.join(str(p) for p in e.absolute_path) or '$'}: {e.message}"
        for e in sorted(v.iter_errors(value), key=lambda e: list(e.absolute_path))
    ]


def validate_tasks_json(text: str) -> dict:
    """Valida um JSON de tarefas (objeto ou lista) contra o contrato do Pulseboard."""
    value, err = parse(text)
    if err:
        return {"ok": False, "erro": err}
    tasks = value if isinstance(value, list) else [value]
    errs = schema_errors(tasks, TASK_LIST_SCHEMA)
    return {"ok": not errs, "tarefas": tasks if not errs else None, "erros": errs}
