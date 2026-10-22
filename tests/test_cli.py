import argparse
import json

import pytest

from miniscan import cli
from miniscan.scan.scanner import ScanResult
from net.tcp import PortState


def arguments(tmp_path, target="web", web=False):
    return argparse.Namespace(
        target=target,
        ports="80",
        timeout=1.0,
        rate=1_000_000,
        web=web,
        report=str(tmp_path / "report.json"),
        verbose=False,
    )


def test_cli_runs_scan_and_writes_report(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "expand_targets", lambda target: ["172.28.0.20"])
    monkeypatch.setattr(
        cli,
        "scan_hosts",
        lambda targets, **kwargs: [ScanResult(host="172.28.0.20", ports={80: PortState.OPEN})],
    )

    result = cli.run_scan(arguments(tmp_path))

    saved = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert result == saved
    assert saved["hosts"][0]["ports"] == {"80": "OPEN"}
    assert "cible : web" in capsys.readouterr().out


def test_cli_rejects_public_target_before_scanning(tmp_path, monkeypatch):
    monkeypatch.setattr(
        cli,
        "scan_hosts",
        lambda *args, **kwargs: pytest.fail("scan must not start"),
    )

    with pytest.raises(ValueError, match="limitée aux noms et adresses du labo"):
        cli.run_scan(arguments(tmp_path, target="example.com"))
