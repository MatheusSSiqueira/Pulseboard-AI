"""CLI: `python -m pulseboard.cli doctor|setup-board`."""

from __future__ import annotations

import argparse
import base64
import os
import sys

from . import __version__, net_inspector
from .config import CANONICAL_LISTS, get_settings

G, R, Y, B, X = "\033[32m", "\033[31m", "\033[33m", "\033[1m", "\033[0m"
if not sys.stdout.isatty() or os.getenv("NO_COLOR"):
    G = R = Y = B = X = ""


def _line(ok: bool | None, text: str) -> bool:
    icon = f"{G}✔{X}" if ok else (f"{Y}•{X}" if ok is None else f"{R}✘{X}")
    print(f" {icon} {text}")
    return bool(ok)


def doctor() -> int:
    s = get_settings()
    print(f"{B}Pulseboard-AI v{__version__} — doctor{X}\n")
    results = [
        _line(sys.version_info >= (3, 10), f"Python {sys.version.split()[0]} (mínimo 3.10)"),
        _line(bool(os.getenv("GOOGLE_API_KEY")), "GOOGLE_API_KEY (Gemini)"),
        _line(bool(s.api_key), "TRELLO_API_KEY"),
        _line(bool(s.token), "TRELLO_TOKEN"),
    ]
    for host, port in (("api.trello.com", 443), ("generativelanguage.googleapis.com", 443)):
        c = net_inspector.check_connectivity(host, port)
        results.append(
            _line(
                c["ok"],
                f"{host}:{port} "
                + (f"({c['tcp_ms']} ms, {c.get('tls', {}).get('versao', '')})" if c["ok"] else f"falhou em {c['etapa']}: {c['erro']}"),
            )
        )
    if s.trello_configured:
        try:
            from .trello_service import TrelloService

            svc = TrelloService()
            board = svc.board()
            svc.lists(board)
            results.append(_line(True, f"Quadro '{board.name}' com listas {', '.join(CANONICAL_LISTS)}"))
        except Exception as e:  # noqa: BLE001
            results.append(_line(False, f"Quadro: {e}"))
    print()
    return 0 if all(results) else 1


def setup_board() -> int:
    from .trello_service import TrelloService, normalize_status

    s = get_settings()
    try:
        svc = TrelloService()
        existing = [b for b in svc.boards() if b.name == s.board_name]
        board = existing[0] if existing else svc.client.add_board(s.board_name, default_lists=False)
        have = {normalize_status(l.name) for l in board.list_lists()}
        for name in CANONICAL_LISTS:
            if name not in have:
                board.add_list(name, pos="bottom")
                print(f"+ lista '{name}' criada")
        print(f"Quadro '{board.name}' pronto: {board.url}")
        return 0
    except Exception as e:  # noqa: BLE001
        _line(False, f"Não foi possível configurar o quadro '{s.board_name}': {e}")
        return 1


_LOGO_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#6ee7b7"/><stop offset="1" stop-color="#60a5fa"/></linearGradient></defs>'
    '<rect width="64" height="64" rx="14" fill="#0b1020"/><path d="M8 34h12l6-16 10 30 7-20 4 6h9" fill="none" '
    'stroke="url(#g)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
)
LOGO_URL = "data:image/svg+xml;base64," + base64.b64encode(_LOGO_SVG.encode()).decode()  # sem hospedagem externa


def web(extra: list[str] | None = None) -> int:
    """Sobe o `adk web` com a marca Pulseboard AI (e ajustes automáticos para o Codespaces)."""
    import subprocess

    cmd = [sys.executable, "-m", "google.adk.cli", "web", "--logo-text", "Pulseboard AI", "--logo-image-url", LOGO_URL]
    if os.getenv("CODESPACES") == "true":  # proxy do Codespaces reescreve Origin/Host
        cmd += ["--allow_origins", "*"]
    return subprocess.call([*cmd, *(extra or [])])  # noqa: S603


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="pulseboard", description="Utilitários do Pulseboard-AI")
    p.add_argument("command", choices=["doctor", "setup-board", "web"])
    args, extra = p.parse_known_args(argv)
    if args.command == "web":
        return web(extra)
    return doctor() if args.command == "doctor" else setup_board()


if __name__ == "__main__":
    raise SystemExit(main())
