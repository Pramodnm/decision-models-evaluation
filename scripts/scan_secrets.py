"""Pre-publish secret / PII scan for this repository.

Scans every file tracked by git (plus untracked, non-ignored files) for:
  * common credential patterns (OpenAI/LiteLLM `sk-` keys, GitHub tokens, AWS keys,
    private keys, bearer tokens, JWTs)
  * the *actual values* of your local secret env vars (LITE_KEY, LITELLM_KEY,
    OMNIROUTER_API_KEY, ...) so a pasted key is caught even if it has no known prefix
  * extra deny-list terms you pass with --deny (internal hostnames, emails, ...)

    python scripts/scan_secrets.py
    python scripts/scan_secrets.py --deny internal.example.com --deny my.name@corp.com

Exit code 0 = clean, 1 = findings.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PATTERNS = {
    "openai/litellm key": re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}"),
    "github token": re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})"),
    "aws access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "bearer literal": re.compile(r"Bearer\s+(?!\{\{|<|\$)[A-Za-z0-9_\-\.]{20,}"),
    "jwt": re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
    "hardcoded secret": re.compile(r"(?i)(api[_-]?key|secret|password)\s*[:=]\s*['\"][A-Za-z0-9/+_\-]{24,}['\"]"),
}

SECRET_ENV_VARS = ("LITE_KEY", "LITELLM_KEY", "OMNIROUTER_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY")


def repo_files() -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    return [ROOT / line for line in out.splitlines() if line]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--deny", action="append", default=[], help="extra literal term to flag (case-insensitive)")
    args = parser.parse_args()

    literals = {f"value of ${name}": os.environ[name] for name in SECRET_ENV_VARS if len(os.environ.get(name, "")) >= 8}
    deny = [term.lower() for term in args.deny if term]

    findings: list[str] = []
    files = repo_files()
    for path in files:
        if path.resolve() == Path(__file__).resolve():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        rel = path.relative_to(ROOT).as_posix()
        for lineno, line in enumerate(text.splitlines(), 1):
            for label, pattern in PATTERNS.items():
                if pattern.search(line):
                    findings.append(f"{rel}:{lineno}: {label}")
            for label, value in literals.items():
                if value in line:
                    findings.append(f"{rel}:{lineno}: {label}")
            lower = line.lower()
            for term in deny:
                if term in lower:
                    findings.append(f"{rel}:{lineno}: deny-listed term '{term}'")

    print(f"Scanned {len(files)} files; checked {len(literals)} secret env var value(s), {len(deny)} deny term(s).")
    if findings:
        print("\n".join(findings))
        print(f"\n{len(findings)} finding(s) - fix before publishing.")
        return 1
    print("No secrets found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
