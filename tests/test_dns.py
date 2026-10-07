import dns.resolver
import pytest

from miniscan.resolve import dns_custom as dns_module


class FakeResolver:
    def __init__(self, responses):
        self.responses = responses
        self.lifetime = None

    def resolve(self, name, rtype):
        response = self.responses[(str(name), rtype)]
        if isinstance(response, Exception):
            raise response
        return response


def test_resolve_records_returns_values_and_empty_missing_types(monkeypatch):
    resolver = FakeResolver(
        {
            ("example.test", "A"): ["192.0.2.10"],
            ("example.test", "TXT"): ['"v=spf1 -all"'],
            ("example.test", "AAAA"): dns.resolver.NoAnswer(),
        }
    )
    monkeypatch.setattr(dns_module.dns.resolver, "Resolver", lambda: resolver)

    records = dns_module.resolve_records(
        "example.test", rtypes=("A", "AAAA", "TXT"), timeout=1.5
    )

    assert records == {
        "A": ["192.0.2.10"],
        "AAAA": [],
        "TXT": ['"v=spf1 -all"'],
    }
    assert resolver.lifetime == 1.5


def test_resolve_records_nxdomain_raises(monkeypatch):
    resolver = FakeResolver({("missing.test", "A"): dns.resolver.NXDOMAIN()})
    monkeypatch.setattr(dns_module.dns.resolver, "Resolver", lambda: resolver)

    with pytest.raises(ValueError):
        dns_module.resolve_records("missing.test", rtypes=("A",))


def test_resolve_records_propagates_dns_timeouts(monkeypatch):
    resolver = FakeResolver({("example.test", "A"): dns.resolver.NoNameservers()})
    monkeypatch.setattr(dns_module.dns.resolver, "Resolver", lambda: resolver)

    with pytest.raises(dns.resolver.NoNameservers):
        dns_module.resolve_records("example.test", rtypes=("A",))


def test_reverse_returns_ptr_records(monkeypatch):
    resolver = FakeResolver(
        {("7.113.0.203.in-addr.arpa.", "PTR"): ["host.example.test."]}
    )
    monkeypatch.setattr(dns_module.dns.resolver, "Resolver", lambda: resolver)

    assert dns_module.reverse("203.0.113.7", nameservers=["192.0.2.53"]) == [
        "host.example.test."
    ]
    assert resolver.nameservers == ["192.0.2.53"]


def test_reverse_returns_empty_when_no_ptr_exists(monkeypatch):
    resolver = FakeResolver(
        {("7.113.0.203.in-addr.arpa.", "PTR"): dns.resolver.NoAnswer()}
    )
    monkeypatch.setattr(dns_module.dns.resolver, "Resolver", lambda: resolver)

    assert dns_module.reverse("203.0.113.7") == []
