import json
from types import SimpleNamespace

import pytest

from miniscan.output import report


def test_write_json_report_and_render_summary(tmp_path):
    data = {
        "target": "web",
        "hosts": [
            {
                "host": "172.28.0.20",
                "ports": {"80": "OPEN", "443": "CLOSED"},
                "detections": [{"name": "fixture", "severity": "info"}],
            }
        ],
    }
    path = report.write_json_report(data, tmp_path / "scan.json")

    assert json.loads(path.read_text(encoding="utf-8")) == data
    assert "ports ouverts 80" in report.render_summary(data)
    assert "fixture [info]" in report.render_summary(data)


def test_render_summary_rejects_invalid_hosts_type():
    with pytest.raises(TypeError, match="hosts"):
        report.render_summary({"hosts": "not-a-list"})


def test_notify_discord_posts_only_the_summary(monkeypatch):
    calls = []

    def fake_post(url, **kwargs):
        calls.append((url, kwargs))
        return SimpleNamespace(raise_for_status=lambda: None)

    monkeypatch.setattr(report.requests, "post", fake_post)
    report.notify_discord(
        {"target": "web", "hosts": []},
        "https://discord.com/api/webhooks/123/secret",
    )

    assert calls[0][1]["json"]["content"] == "Miniscan — cible : web"


def test_notify_discord_rejects_non_discord_url():
    with pytest.raises(ValueError, match="webhook Discord invalide"):
        report.notify_discord({}, "https://example.com/api/webhooks/secret")
