"""Ferramentas de tarefas no Trello. Todas retornam um envelope `{"ok": bool, ...}`."""

from __future__ import annotations

from datetime import datetime

from ..trello_service import TrelloError, TrelloService, normalize_status, to_trello_due


def _guard(fn):
    """try/except uniforme: nenhuma ferramenta levanta exceção para o modelo."""
    import functools

    @functools.wraps(fn)
    def wrapper(*a, **kw):
        try:
            return fn(*a, **kw)
        except TrelloError as e:
            return {"ok": False, "erro": str(e)}
        except Exception as e:  # noqa: BLE001 - fronteira de ferramenta
            return {"ok": False, "erro": f"Falha inesperada ({type(e).__name__}): {e}"}

    return wrapper


def get_temporal_context() -> dict:
    """Retorna data e hora atuais para contextualizar as tarefas do dia."""
    now = datetime.now().astimezone()
    return {
        "ok": True,
        "data": now.strftime("%Y-%m-%d"),
        "hora": now.strftime("%H:%M:%S"),
        "dia_da_semana": now.strftime("%A"),
        "fuso": str(now.tzinfo),
    }


@_guard
def listar_quadros() -> dict:
    """Lista os quadros do Trello disponíveis (útil quando há mais de um quadro)."""
    svc = TrelloService()
    return {"ok": True, "quadros": [b.name for b in svc.boards()], "padrao": svc.default_board}


@_guard
def adicionar_tarefa(nome_da_task: str, descricao_da_task: str = "", data_vencimento: str = "", quadro: str = "") -> dict:
    """Cria um card na lista 'A fazer'.

    Args:
        nome_da_task: título da tarefa.
        descricao_da_task: descrição opcional.
        data_vencimento: data AAAA-MM-DD (opcional).
        quadro: nome do quadro; vazio usa o quadro padrão.
    """
    svc = TrelloService()
    board = svc.board(quadro)
    todo = svc.lists(board)["A fazer"]
    card = todo.add_card(name=nome_da_task, desc=descricao_da_task, due=to_trello_due(data_vencimento) or "")
    return {"ok": True, "mensagem": f"✅ Card '{nome_da_task}' criado em A fazer", "tarefa": svc.card_dict(card, "A fazer")}


@_guard
def listar_tarefas(status: str = "todas", quadro: str = "") -> dict:
    """Lista tarefas. `status`: 'todas', 'a fazer', 'em andamento' ou 'concluido' (aceita variações)."""
    svc = TrelloService()
    board = svc.board(quadro)
    lists = svc.lists(board)
    wanted = None
    if status.strip().lower() not in ("", "todas", "todos", "all"):
        wanted = normalize_status(status)
        if not wanted:
            return {"ok": False, "erro": f"Status inválido: '{status}'. Use: a fazer, em andamento, concluído ou todas."}
    tarefas = [svc.card_dict(c, name) for name, lst in lists.items() if wanted in (None, name) for c in lst.list_cards()]
    return {"ok": True, "quadro": board.name, "total": len(tarefas), "tarefas": tarefas}


@_guard
def mudar_status_tarefa(nome_da_task: str, novo_status: str, quadro: str = "") -> dict:
    """Move um card entre 'A fazer', 'Em andamento' e 'Concluído' (aceita 'conduído', 'done', etc.)."""
    target = normalize_status(novo_status)
    if not target:
        return {"ok": False, "erro": f"Status inválido: '{novo_status}'. Use: a fazer, em andamento ou concluído."}
    svc = TrelloService()
    board = svc.board(quadro)
    dest = svc.lists(board)[target]
    origin, card = svc.find_card(board, nome_da_task)
    card.change_list(dest.id)
    return {"ok": True, "mensagem": f"✅ '{card.name}': {origin.name} → {dest.name}"}


@_guard
def remover_tarefa(nome_da_task: str, quadro: str = "") -> dict:
    """Remove (arquiva) um card pelo nome. O card pode ser restaurado no Trello."""
    svc = TrelloService()
    board = svc.board(quadro)
    _, card = svc.find_card(board, nome_da_task)
    card.set_closed(True)
    return {"ok": True, "mensagem": f"🗑️ '{card.name}' arquivado"}


TASK_TOOLS = [get_temporal_context, listar_quadros, adicionar_tarefa, listar_tarefas, mudar_status_tarefa, remover_tarefa]
