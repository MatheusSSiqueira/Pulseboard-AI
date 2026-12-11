"""Camada única de acesso ao Trello (uma conexão, status normalizados, datas corretas)."""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timezone

from trello import TrelloClient

from .config import LIST_DOING, LIST_DONE, LIST_TODO, get_settings


class TrelloError(Exception):
    """Erro de domínio com mensagem amigável ao usuário."""


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text).strip().lower()


_STATUS_ALIASES = {
    LIST_TODO: {"a fazer", "afazer", "todo", "to do", "pendente", "backlog", "novo"},
    LIST_DOING: {"em andamento", "andamento", "doing", "in progress", "fazendo", "wip"},
    LIST_DONE: {"concluido", "concluida", "done", "finalizado", "finalizada", "pronto", "feito"},
}


def normalize_status(value: str) -> str | None:
    """Converte variações ("conduído", "CONCLUIDO", "done"...) para o nome canônico."""
    folded = _fold(value or "")
    folded = folded.replace("conduido", "concluido")  # typo recorrente do enunciado
    for canonical, aliases in _STATUS_ALIASES.items():
        if folded in aliases:
            return canonical
    return None


def to_trello_due(value: str) -> str | None:
    """Converte `AAAA-MM-DD` / `AAAA/MM/DD` / `DD/MM/AAAA` em ISO ao meio-dia UTC.

    O meio-dia evita o bug clássico do cartão aparecer com um dia a menos no fuso local.
    """
    value = (value or "").strip()
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y"):
        try:
            d = datetime.strptime(value[:10], fmt)
            return d.replace(hour=12, tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    except ValueError as exc:
        raise TrelloError(f"Data inválida: '{value}'. Use AAAA-MM-DD.") from exc


class TrelloService:
    def __init__(self, client: TrelloClient | None = None):
        s = get_settings()
        if client is None:
            if not s.trello_configured:
                raise TrelloError("Credenciais do Trello ausentes. Preencha TRELLO_API_KEY e TRELLO_TOKEN no .env.")
            client = TrelloClient(api_key=s.api_key, api_secret=s.api_secret, token=s.token)
        self.client = client
        self.default_board = s.board_name

    def boards(self):
        return [b for b in self.client.list_boards() if not b.closed]

    def board(self, name: str = ""):
        wanted = _fold(name or self.default_board)
        for b in self.boards():
            if _fold(b.name) == wanted:
                return b
        names = ", ".join(b.name for b in self.boards()) or "nenhum"
        raise TrelloError(f"Quadro '{name or self.default_board}' não encontrado. Disponíveis: {names}.")

    def lists(self, board) -> dict[str, object]:
        found: dict[str, object] = {}
        for lst in board.list_lists():
            canonical = normalize_status(lst.name)
            if canonical and canonical not in found:
                found[canonical] = lst
        missing = [n for n in (LIST_TODO, LIST_DOING, LIST_DONE) if n not in found]
        if missing:
            raise TrelloError(f"Listas ausentes no quadro '{board.name}': {', '.join(missing)}.")
        return found

    def find_card(self, board, title: str):
        wanted = _fold(title)
        matches = []
        for lst in board.list_lists():
            for card in lst.list_cards():
                if _fold(card.name) == wanted:
                    matches.append((lst, card))
        if not matches:
            raise TrelloError(f"Card '{title}' não encontrado.")
        if len(matches) > 1:
            raise TrelloError(f"Há {len(matches)} cards chamados '{title}'. Seja mais específico.")
        return matches[0]

    @staticmethod
    def card_dict(card, list_name: str) -> dict:
        return {
            "id": card.id,
            "nome": card.name,
            "descricao": card.desc,
            "vencimento": str(card.due) if card.due else None,
            "status": normalize_status(list_name) or list_name,
            "url": getattr(card, "url", None),
        }
