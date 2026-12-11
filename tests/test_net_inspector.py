import socket

import pytest

from pulseboard import net_inspector as ni


@pytest.fixture
def server():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen()
    yield s
    s.close()


def test_parse_ports():
    assert ni.parse_ports("80,443,8000-8002") == [80, 443, 8000, 8001, 8002]
    assert ni.parse_ports("ssh") == [22]
    for bad in ("0", "70000", "1-500", ","):
        with pytest.raises(ValueError):
            ni.parse_ports(bad)


def test_cidr_bound():
    assert len(ni.expand_targets("192.168.0.0/30")) == 2
    with pytest.raises(ValueError):
        ni.expand_targets("10.0.0.0/24")


def test_scan_requires_authorization_and_scope(server):
    port = server.getsockname()[1]
    assert not ni.scan_ports("127.0.0.1", str(port))["ok"]
    assert not ni.scan_ports("8.8.8.8", "53", True)["ok"]
    r = ni.scan_ports("127.0.0.1", str(port), True)
    assert r["ok"] and r["abertas"] == 1


def test_allowlist(monkeypatch):
    monkeypatch.setenv("NET_INSPECTOR_ALLOWLIST", "scanme.example")
    assert ni.is_authorized("scanme.example")


def test_connectivity_local(server):
    assert ni.check_connectivity("127.0.0.1", server.getsockname()[1])["ok"]
    assert not ni.check_connectivity("127.0.0.1", 1, timeout=0.5)["ok"]


def test_listing(server):
    assert ni.list_interfaces()["ok"]
    r = ni.list_connections("LISTEN")
    assert r["ok"] or "Permissão" in r["erro"]
