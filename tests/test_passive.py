import json
import subprocess
from types import SimpleNamespace

import pytest
import requests

from miniscan.recon import passive


class FakeResponse:
    def __init__(self, payload=None, error=None):
        self.payload = payload
        self.error = error

    def raise_for_status(self):
        if self.error:
            raise self.error

    def json(self):
        return self.payload


def test_subdomains_from_crtsh_normalizes_deduplicates_and_scopes_names(monkeypatch):
    captured = {}
    response = FakeResponse(
        [
            {"name_value": "*.Example.com\nWWW.example.com.\napi.example.com"},
            {"name_value": "www.example.com"},
            {"name_value": "not-example.com\nother.test"},
            {"name_value": None},
            None,
        ]
    )

    def fake_get(url, **kwargs):
        captured.update(url=url, **kwargs)
        return response

    monkeypatch.setattr(passive.requests, "get", fake_get)

    names = passive.subdomains_from_crtsh("Example.COM.", timeout=4)

    assert names == {"example.com", "www.example.com", "api.example.com"}
    assert captured["url"] == "https://crt.sh/?q=%25.example.com&output=json"
    assert captured["headers"]["User-Agent"] == passive.USER_AGENT
    assert captured["timeout"] == 4


def test_subdomains_from_crtsh_returns_empty_on_http_error(monkeypatch):
    response = FakeResponse(error=requests.HTTPError("service unavailable"))
    monkeypatch.setattr(passive.requests, "get", lambda *args, **kwargs: response)

    assert passive.subdomains_from_crtsh("example.com") == set()


def test_subdomains_from_crtsh_returns_empty_on_invalid_json(monkeypatch):
    response = FakeResponse(error=json.JSONDecodeError("invalid", "x", 0))
    monkeypatch.setattr(passive.requests, "get", lambda *args, **kwargs: response)

    assert passive.subdomains_from_crtsh("example.com") == set()


def test_whois_domain_uses_argument_list_and_returns_stdout(monkeypatch):
    monkeypatch.setattr(passive.shutil, "which", lambda name: "/usr/bin/whois")
    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured.update(kwargs)
        return SimpleNamespace(returncode=0, stdout="Domain Name: EXAMPLE.COM\n", stderr="")

    monkeypatch.setattr(passive.subprocess, "run", fake_run)

    assert passive.whois_domain("example.com") == "Domain Name: EXAMPLE.COM\n"
    assert captured["command"] == ["whois", "example.com"]
    assert captured["capture_output"] is True
    assert captured["text"] is True
    assert captured["timeout"] == 15


def test_whois_domain_reports_missing_command(monkeypatch):
    monkeypatch.setattr(passive.shutil, "which", lambda name: None)

    with pytest.raises(RuntimeError, match="whois.*introuvable"):
        passive.whois_domain("example.com")


def test_whois_domain_reports_timeout(monkeypatch):
    monkeypatch.setattr(passive.shutil, "which", lambda name: "/usr/bin/whois")

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("whois", 15)

    monkeypatch.setattr(passive.subprocess, "run", timeout)

    with pytest.raises(TimeoutError, match="dépassé 15 secondes"):
        passive.whois_domain("example.com")


def test_passive_report_returns_json_serializable_summary(monkeypatch):
    monkeypatch.setattr(passive, "whois_domain", lambda domain: "Registrar: Example\n")
    monkeypatch.setattr(
        passive,
        "subdomains_from_crtsh",
        lambda domain: {"www.example.com", "api.example.com"},
    )

    report = passive.passive_report("Example.COM.")

    assert report == {
        "domain": "example.com",
        "whois_extrait": "Registrar: Example",
        "subdomains": ["api.example.com", "www.example.com"],
    }
    assert json.loads(json.dumps(report)) == report


def test_passive_reports_waits_only_between_domains(monkeypatch):
    calls = []
    sleeps = []
    monkeypatch.setattr(
        passive,
        "passive_report",
        lambda domain: calls.append(domain) or {"domain": domain},
    )
    monkeypatch.setattr(passive.time, "sleep", sleeps.append)

    reports = passive.passive_reports(["example.com", "example.net", "example.org"], 2)

    assert [report["domain"] for report in reports] == [
        "example.com",
        "example.net",
        "example.org",
    ]
    assert calls == ["example.com", "example.net", "example.org"]
    assert sleeps == [2, 2]
