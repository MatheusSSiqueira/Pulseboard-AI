import json

from pulseboard import json_hub as h
from pulseboard.tools import hub_tools


def test_validate_and_error_position():
    assert h.validate_json('{"a":1}')["valido"]
    r = h.validate_json('{"a":')
    assert not r["ok"] and r["erro"]["linha"] == 1


def test_format_query_diff():
    assert h.format_json('{"b":1,"a":2}', minify=True)["json"] == '{"b":1,"a":2}'
    assert h.query_json('{"t":[{"n":"x"}]}', "t[0].n")["resultado"] == "x"
    assert not h.query_json('{"t":[]}', "t[3]")["ok"]
    d = h.diff_json('{"a":1,"b":2}', '{"a":2,"c":3}')["diferencas"]
    assert {x["tipo"] for x in d} == {"alterado", "removido", "adicionado"}


def test_task_contract():
    assert h.validate_tasks_json('[{"nome":"a","vencimento":"2026-01-02"}]')["ok"]
    assert not h.validate_tasks_json('[{"nome":""}]')["ok"]
    assert not h.validate_tasks_json('[{"nome":"a","x":1}]')["ok"]


def test_import_export(fake_trello):
    res = hub_tools.importar_tarefas_json(json.dumps([{"nome": "A"}, {"nome": "B", "vencimento": "2026-05-05"}]))
    assert res["ok"] and len(res["criadas"]) == 2
    exported = hub_tools.exportar_tarefas_json()
    assert exported["total"] == 2 and json.loads(exported["json"])[0]["nome"] == "A"
    bad = hub_tools.importar_tarefas_json('[{"nome": 1}]')
    assert not bad["ok"] and bad["detalhes"]
