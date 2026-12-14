"""Configuração lida do ambiente (de forma preguiçosa, para facilitar testes)."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

LIST_TODO = "A fazer"
LIST_DOING = "Em andamento"
LIST_DONE = "Concluído"
CANONICAL_LISTS = (LIST_TODO, LIST_DOING, LIST_DONE)


@dataclass(frozen=True)
class Settings:
    api_key: str
    api_secret: str
    token: str
    board_name: str
    model: str
    net_allowlist: tuple[str, ...]

    @property
    def trello_configured(self) -> bool:
        return bool(self.api_key and self.token)


def get_settings() -> Settings:
    allow = os.getenv("NET_INSPECTOR_ALLOWLIST", "")
    return Settings(
        api_key=os.getenv("TRELLO_API_KEY", ""),
        api_secret=os.getenv("TRELLO_API_SECRET", ""),
        token=os.getenv("TRELLO_TOKEN", ""),
        board_name=os.getenv("TRELLO_BOARD_NAME", "DIO"),
        model=os.getenv("PULSEBOARD_MODEL", "gemini-3.5-flash-lite"),
        net_allowlist=tuple(h.strip().lower() for h in allow.split(",") if h.strip()),
    )
