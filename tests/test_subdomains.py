from pathlib import Path

import pytest

from miniscan.web import subdomains


def test_load_wordlist_skips_comments_blanks_and_duplicates(tmp_path):
    wordlist = tmp_path / "subs.txt"
    wordlist.write_text("# comment\nwww\nAPI\nwww\n\n", encoding="utf-8")

    assert subdomains.load_wordlist(str(wordlist)) == ["www", "api"]


@pytest.mark.parametrize("label", ["../admin", "-bad", "bad-", "a.b"])
def test_subdomain_candidates_reject_invalid_labels(label):
    with pytest.raises(ValueError, match="label de sous-domaine invalide"):
        subdomains.enumerate_subdomains(
            "labo.test",
            [label],
            nameservers=["172.28.0.10"],
        )


def test_enumeration_filters_wildcard_and_finds_lab_records(monkeypatch):
    def resolve(name, timeout, nameservers):
        assert nameservers == ["172.28.0.10"]
        if name.startswith("zz-"):
            return ["172.28.0.99"]
        if name == "admin.labo.test":
            return ["172.28.0.21"]
        if name == "wild.labo.test":
            return ["172.28.0.99"]
        return []

    monkeypatch.setattr(subdomains, "_resolve_a", resolve)
    hits = subdomains.enumerate_subdomains(
        "labo.test",
        ["admin", "wild"],
        nameservers=["172.28.0.10"],
    )

    assert hits == [
        {"hostname": "admin.labo.test", "addresses": ["172.28.0.21"], "source": "wordlist"}
    ]


def test_enumeration_can_include_passive_names(monkeypatch):
    monkeypatch.setattr(subdomains, "subdomains_from_crtsh", lambda domain: {"api.labo.test"})
    monkeypatch.setattr(
        subdomains,
        "_resolve_a",
        lambda name, timeout, nameservers: ["172.28.0.20"] if name == "api.labo.test" else [],
    )

    hits = subdomains.enumerate_subdomains("labo.test", [], include_passive=True)

    assert hits == [
        {"hostname": "api.labo.test", "addresses": ["172.28.0.20"], "source": "passive"}
    ]


def test_enumeration_rejects_public_domains():
    with pytest.raises(ValueError, match="limitées aux cibles du labo"):
        subdomains.enumerate_subdomains("example.com", ["www"])


def test_wordlist_fixture_contains_lab_names():
    path = Path(__file__).parents[1] / "wordlists" / "subdomains-mini.txt"

    assert {"www", "api", "staging"} <= set(subdomains.load_wordlist(str(path)))
