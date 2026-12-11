"""TCP/IP Inspector como ferramentas do agente."""

from __future__ import annotations

from .. import net_inspector as ni


def inspetor_interfaces() -> dict:
    """Mostra interfaces de rede, IPs e estado (ativa/inativa) da máquina."""
    return ni.list_interfaces()


def inspetor_conexoes(estado: str = "LISTEN", limite: int = 30) -> dict:
    """Lista conexões TCP locais. `estado`: LISTEN (portas em escuta), ESTABLISHED ou TODAS."""
    return ni.list_connections(estado, limite)


def inspetor_conectividade(host: str = "api.trello.com", porta: int = 443) -> dict:
    """Testa DNS, TCP e TLS até um host/porta e mede a latência (diagnóstico do Trello/Gemini)."""
    return ni.check_connectivity(host, porta)


def inspetor_varredura_portas(alvo: str, portas: str = "web", autorizado: bool = False) -> dict:
    """Varre portas TCP de um alvo PRÓPRIO (IP/host/CIDR até 16 hosts; loopback e redes privadas).

    Args:
        alvo: IP, hostname ou CIDR (ex.: 127.0.0.1 ou 192.168.0.0/28).
        portas: lista/intervalo ('22,80,8000-8010', máx. 100) ou perfil: web, ssh, db, adk.
        autorizado: só passe true se o usuário confirmou ter autorização para testar o alvo.
    """
    return ni.scan_ports(alvo, portas, autorizado)


INSPECTOR_TOOLS = [inspetor_interfaces, inspetor_conexoes, inspetor_conectividade, inspetor_varredura_portas]
