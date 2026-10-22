"""Read-only HTTP detection driven by small YAML templates."""

import math
from pathlib import Path
from typing import TypedDict

import requests
import yaml

from miniscan.lab_scope import validate_lab_url

MAX_RESPONSE_BYTES = 1_048_576
USER_AGENT = "miniscan/0.1 (labo pedagogique)"


class Finding(TypedDict):
    template_id: str
    name: str
    severity: str
    url: str
    status: int
    evidence: list[str]


def _load_template(path: Path) -> dict:
    try:
        with path.open(encoding="utf-8") as template_file:
            document = yaml.safe_load(template_file)
    except (OSError, yaml.YAMLError) as error:
        raise RuntimeError(f"impossible de charger le template {path}: {error}") from error
    if not isinstance(document, dict):
        raise TypeError(f"template invalide : {path}")
    template_id = document.get("id")
    info = document.get("info")
    request = document.get("request")
    matchers = document.get("matchers")
    if (
        not isinstance(template_id, str)
        or not template_id
        or not isinstance(info, dict)
        or not isinstance(info.get("name"), str)
        or not isinstance(info.get("severity"), str)
        or not isinstance(request, dict)
        or request.get("method") != "GET"
        or not isinstance(request.get("path"), str)
        or not isinstance(matchers, dict)
    ):
        raise ValueError(f"structure de template invalide : {path}")
    request_path = request["path"]
    if (
        not request_path.startswith("/")
        or request_path.startswith("//")
        or "?" in request_path
        or "#" in request_path
        or any(segment in {".", ".."} for segment in request_path.split("/"))
    ):
        raise ValueError(f"chemin de template invalide : {request_path!r}")
    statuses = matchers.get("status")
    words = matchers.get("words", [])
    condition = matchers.get("condition", "and")
    if (
        not isinstance(statuses, list)
        or not statuses
        or any(type(status) is not int or not 100 <= status <= 599 for status in statuses)
        or not isinstance(words, list)
        or any(not isinstance(word, str) or not word for word in words)
        or condition not in {"and", "or"}
    ):
        raise ValueError(f"matchers invalides : {path}")
    return document


def _read_response(response: requests.Response) -> bytes:
    content_length = response.headers.get("Content-Length")
    if content_length is not None:
        try:
            declared_size = int(content_length)
        except ValueError as error:
            raise RuntimeError("en-tête Content-Length invalide") from error
        if declared_size < 0 or declared_size > MAX_RESPONSE_BYTES:
            raise RuntimeError("réponse supérieure à la limite de détection")
    body = bytearray()
    for chunk in response.iter_content(chunk_size=65_536):
        body.extend(chunk)
        if len(body) > MAX_RESPONSE_BYTES:
            raise RuntimeError("réponse supérieure à la limite de détection")
    return bytes(body)


def scan_templates(
    base_url: str,
    template_dir: str | Path | None = None,
    *,
    timeout: float = 5.0,
) -> list[Finding]:
    """Run GET-only detection templates against one approved lab URL."""
    base = validate_lab_url(base_url)
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("le délai doit être strictement positif et fini")
    directory = Path(template_dir) if template_dir is not None else Path(__file__).with_name("templates")
    try:
        template_paths = sorted(
            path for path in directory.iterdir() if path.suffix.casefold() in {".yaml", ".yml"}
        )
    except OSError as error:
        raise RuntimeError(f"impossible de lire les templates dans {directory}: {error}") from error

    findings: list[Finding] = []
    for path in template_paths:
        template = _load_template(path)
        request_spec = template["request"]
        matchers = template["matchers"]
        url = base + request_spec["path"]
        try:
            response = requests.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=timeout,
                allow_redirects=False,
                stream=True,
            )
        except requests.RequestException as error:
            raise RuntimeError(f"échec de détection sur {url}: {error}") from error
        try:
            body = _read_response(response).decode("utf-8", errors="replace").casefold()
            status_match = response.status_code in matchers["status"]
            matched_words = [
                word
                for word in matchers.get("words", [])
                if word.casefold() in body
            ]
            words_match = (
                len(matched_words) == len(matchers.get("words", []))
                if matchers.get("condition", "and") == "and"
                else bool(matched_words)
            )
            if status_match and words_match:
                findings.append(
                    {
                        "template_id": template["id"],
                        "name": template["info"]["name"],
                        "severity": template["info"]["severity"],
                        "url": url,
                        "status": response.status_code,
                        "evidence": matched_words,
                    }
                )
        finally:
            response.close()
    return findings


if __name__ == "__main__":
    print(scan_templates("http://web/"))
