"""Guard against committing credentials. Runs with every `pytest` invocation."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".venv", "__pycache__", ".mypy_cache", ".ruff_cache", ".pytest_cache"}

PATTERNS = {
    "GitHub token": re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b"),
    "GitHub fine-grained token": re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "Private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "Token assignment with value": re.compile(r"GITHUB_TOKEN\s*=\s*(?!<)['\"]?[A-Za-z0-9_]{20,}"),
}


def _scannable_files() -> list[Path]:
    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or SKIP_DIRS & set(path.relative_to(ROOT).parts):
            continue
        if path.name == ".env" or (path.name.startswith(".env.") and path.name != ".env.example"):
            continue
        if path.name == "test_no_secrets.py" or path.suffix in {".lock", ".pyc"}:
            continue
        files.append(path)
    return files


def test_no_credentials_in_repo_files() -> None:
    hits = []
    for path in _scannable_files():
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for label, pattern in PATTERNS.items():
            if pattern.search(text):
                hits.append(f"{path.relative_to(ROOT)}: {label}")
    assert not hits, "Possible secrets found:\n" + "\n".join(hits)


def test_gitignore_covers_env_files() -> None:
    lines = (ROOT / ".gitignore").read_text().splitlines()
    assert ".env" in lines
    assert ".env.*" in lines
    assert "!.env.example" in lines


def test_pattern_detects_a_realistic_token() -> None:
    fake = "ghp_" + "A1b2C3d4" * 5  # built at runtime so this file never holds one
    assert PATTERNS["GitHub token"].search(fake)
