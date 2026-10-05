import pytest

from net import targets


def test_expand_targets_resolves_hostname(monkeypatch):
    monkeypatch.setattr(targets, "resolve_a", lambda name: ["172.28.0.20"])

    assert targets.expand_targets("web") == ["172.28.0.20"]


def test_expand_targets_rejects_hostname_without_ipv4(monkeypatch):
    monkeypatch.setattr(targets, "resolve_a", lambda name: [])

    with pytest.raises(ValueError, match="aucune adresse IPv4"):
        targets.expand_targets("web")


def test_expand_targets_rejects_large_hostname_answer(monkeypatch):
    addresses = ["192.0.2.1"] * (targets.MAX_ADDRESSES + 1)
    monkeypatch.setattr(targets, "resolve_a", lambda name: addresses)

    with pytest.raises(ValueError, match="Trop d'adresses"):
        targets.expand_targets("web")


def test_expand_targets_keeps_single_ip_and_cidr_behavior():
    assert targets.expand_targets("192.0.2.10") == ["192.0.2.10"]
    assert targets.expand_targets("192.0.2.0/30") == ["192.0.2.1", "192.0.2.2"]


def test_expand_targets_rejects_large_cidr_without_expanding():
    with pytest.raises(ValueError, match="Plage trop grande"):
        targets.expand_targets("192.0.0.0/21")
