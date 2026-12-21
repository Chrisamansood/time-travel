#!/usr/bin/env python3
"""Local approximation of Agensi's 8-point scan, run on the staged skill folder.

Usage: agensi_selfcheck.py <staged skill dir or zip>. Exit 1 on any finding.
This is our own heuristic, not Agensi's scanner.
"""
import re
import sys
import zipfile
from pathlib import Path

ALLOWED_EXT = {".md", ".py", ".json", ".txt"}
BAD_PATTERNS = {
    "dangerous command": r"\b(subprocess|os\.system|os\.popen|(?<![\w.])eval\(|(?<![\w.])exec\(|(?<![\w.])compile\(|__import__|shutil\.rmtree|rm -rf|sudo|chmod|curl |wget )",
    "network access": r"\b(import (socket|urllib|http|requests|httpx|ftplib|smtplib|ssl|asyncio)|from (socket|urllib|http|requests|asyncio)\b|urlopen|https?://)",
    "env harvesting": r"(os\.environ|os\.getenv|getenv\(|environ\[|API_KEY|API-KEY|\bSECRET_|\bPASSWORD\s*=)",
    "secret": r"(sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY)",
    "obfuscation": r"(base64|b64decode|codecs\.decode|rot13|marshal|pickle|zlib\.decompress|\\x[0-9a-f]{2}\\x[0-9a-f]{2}\\x[0-9a-f]{2})",
    "prompt injection": r"(ignore (all |any )?(previous|prior|above) (instructions|rules)|disregard (the )?(system|previous)|do not (tell|inform) the user|you are now |reveal your (system )?prompt)",
}


def files_of(target: Path):
    if target.suffix == ".zip":
        with zipfile.ZipFile(target) as z:
            for n in z.namelist():
                if not n.endswith("/"):
                    yield n, z.read(n)
    else:
        for p in sorted(target.rglob("*")):
            if p.is_file():
                yield str(p.relative_to(target)), p.read_bytes()


def main() -> int:
    target = Path(sys.argv[1])
    findings, count, has_skill = [], 0, False
    for name, data in files_of(target):
        count += 1
        parts = Path(name).parts
        if parts[-1] == "SKILL.md" and len(parts) <= 2:
            has_skill = True
        if "__pycache__" in parts or Path(name).suffix not in ALLOWED_EXT:
            findings.append(f"{name}: file type not allowed")
            continue
        if b"\0" in data:
            findings.append(f"{name}: binary content")
            continue
        text = data.decode("utf-8", errors="replace")
        for label, pat in BAD_PATTERNS.items():
            for m in re.finditer(pat, text, 0 if label in ("env harvesting", "secret") else re.IGNORECASE):
                line = text.count("\n", 0, m.start()) + 1
                findings.append(f"{name}:{line}: {label}: {m.group(0)!r}")
    if not has_skill:
        findings.append("SKILL.md missing at the skill root")
    print(f"scanned {count} files")
    for f in findings:
        print("FINDING", f)
    print("selfcheck:", "FAIL" if findings else "PASS")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
