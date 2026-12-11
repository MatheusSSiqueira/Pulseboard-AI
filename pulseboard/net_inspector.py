"""DaemonCore-style TCP/IP Inspector (multiplataforma, somente stdlib + psutil).

Inspeciona interfaces, conexões TCP, portas em escuta, DNS/conectividade (com evidência
TLS) e faz varredura de portas **limitada e autorizada**. Os alvos da varredura são
restritos a loopback/redes privadas ou hosts em `NET_INSPECTOR_ALLOWLIST`.
"""

from __future__ import annotations

import ipaddress
import socket
import ssl
import time
from concurrent.futures import ThreadPoolExecutor

import psutil

from .config import get_settings

MAX_PORTS = 100
MAX_HOSTS = 16
PROFILES = {
    "web": [80, 443, 8000, 8080, 8443],
    "ssh": [22],
    "db": [3306, 5432, 6379, 27017],
    "adk": [8000, 8080],
}


def parse_ports(spec: str) -> list[int]:
    """'22,80,8000-8005' ou nome de perfil -> lista ordenada e limitada."""
    spec = (spec or "web").strip().lower()
    if spec in PROFILES:
        return list(PROFILES[spec])
    ports: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        lo, _, hi = part.partition("-")
        a, b = int(lo), int(hi or lo)
        if not (1 <= a <= b <= 65535):
            raise ValueError(f"Intervalo de portas inválido: {part}")
        ports.update(range(a, b + 1))
        if len(ports) > MAX_PORTS:
            raise ValueError(f"Máximo de {MAX_PORTS} portas por varredura.")
    if not ports:
        raise ValueError("Nenhuma porta informada.")
    return sorted(ports)


def expand_targets(target: str) -> list[str]:
    """IP, hostname ou CIDR pequeno (<= 16 hosts)."""
    target = target.strip()
    if "/" in target:
        net = ipaddress.ip_network(target, strict=False)
        hosts = list(net.hosts()) or [net.network_address]
        if len(hosts) > MAX_HOSTS:
            raise ValueError(f"CIDR grande demais: máximo de {MAX_HOSTS} hosts (use /28 ou menor).")
        return [str(h) for h in hosts]
    return [target]


def is_authorized(host: str) -> bool:
    """Loopback/privado ou presente na allowlist explícita."""
    if host.lower() in get_settings().net_allowlist:
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        try:
            ip = ipaddress.ip_address(socket.gethostbyname(host))
        except OSError:
            return False
    return ip.is_loopback or ip.is_private


def list_interfaces() -> dict:
    stats = psutil.net_if_stats()
    items = []
    for name, addrs in psutil.net_if_addrs().items():
        st = stats.get(name)
        items.append(
            {
                "interface": name,
                "ativa": bool(st and st.isup),
                "mtu": st.mtu if st else None,
                "enderecos": [
                    {"familia": a.family.name, "endereco": a.address, "mascara": a.netmask}
                    for a in addrs
                    if a.family in (socket.AF_INET, socket.AF_INET6)
                ],
            }
        )
    return {"ok": True, "interfaces": items, "hostname": socket.gethostname()}


def list_connections(state: str = "LISTEN", limit: int = 50) -> dict:
    """Conexões TCP locais filtradas por estado (LISTEN, ESTABLISHED, ...)."""
    try:
        conns = psutil.net_connections(kind="tcp")
    except (psutil.AccessDenied, PermissionError):
        return {"ok": False, "erro": "Permissão negada para listar conexões neste sistema."}
    wanted = state.upper()
    rows = []
    for c in conns:
        if wanted != "TODAS" and c.status != wanted:
            continue
        rows.append(
            {
                "local": f"{c.laddr.ip}:{c.laddr.port}" if c.laddr else None,
                "remoto": f"{c.raddr.ip}:{c.raddr.port}" if c.raddr else None,
                "estado": c.status,
                "pid": c.pid,
            }
        )
    rows.sort(key=lambda r: r["local"] or "")
    return {"ok": True, "total": len(rows), "conexoes": rows[: max(1, min(limit, 200))]}


def check_connectivity(host: str, port: int = 443, timeout: float = 3.0) -> dict:
    """DNS + TCP connect (+ evidência TLS em 443/8443) com tempos em ms."""
    out: dict = {"host": host, "porta": port}
    t0 = time.perf_counter()
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        return {**out, "ok": False, "etapa": "dns", "erro": str(e)}
    ip = infos[0][4][0]
    out.update(ip=ip, dns_ms=round((time.perf_counter() - t0) * 1000, 1))
    t1 = time.perf_counter()
    try:
        with socket.create_connection((ip, port), timeout=timeout) as sock:
            out["tcp_ms"] = round((time.perf_counter() - t1) * 1000, 1)
            if port in (443, 8443):
                ctx = ssl.create_default_context()
                ctx.minimum_version = ssl.TLSVersion.TLSv1_2
                with ctx.wrap_socket(sock, server_hostname=host) as tls:
                    out["tls"] = {"versao": tls.version(), "cifra": tls.cipher()[0]}
    except ssl.SSLError as e:
        return {**out, "ok": False, "etapa": "tls", "erro": str(e)}
    except OSError as e:
        return {**out, "ok": False, "etapa": "tcp", "erro": str(e)}
    return {**out, "ok": True}


def _probe(host: str, port: int, timeout: float) -> dict:
    t = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return {"porta": port, "estado": "aberta", "ms": round((time.perf_counter() - t) * 1000, 1)}
    except TimeoutError:
        return {"porta": port, "estado": "filtrada", "ms": None}
    except OSError:
        return {"porta": port, "estado": "fechada", "ms": None}


def scan_ports(target: str, ports: str = "web", authorized: bool = False, timeout: float = 0.8) -> dict:
    """Varredura TCP connect. Exige confirmação explícita e alvo autorizado."""
    if not authorized:
        return {
            "ok": False,
            "erro": "Confirme que você possui/está autorizado a testar o alvo (autorizado=true).",
        }
    try:
        port_list = parse_ports(ports)
        hosts = expand_targets(target)
    except ValueError as e:
        return {"ok": False, "erro": str(e)}
    blocked = [h for h in hosts if not is_authorized(h)]
    if blocked:
        return {
            "ok": False,
            "erro": f"Alvo fora do escopo permitido (somente loopback/redes privadas ou NET_INSPECTOR_ALLOWLIST): {', '.join(blocked[:3])}",
        }
    results = []
    with ThreadPoolExecutor(max_workers=32) as pool:
        for host in hosts:
            probes = list(pool.map(lambda p, h=host: _probe(h, p, timeout), port_list))
            results.append({"host": host, "portas": [p for p in probes if p["estado"] != "fechada"] or []})
    open_count = sum(1 for r in results for p in r["portas"] if p["estado"] == "aberta")
    return {"ok": True, "hosts": len(hosts), "portas_testadas": len(port_list), "abertas": open_count, "resultado": results}
