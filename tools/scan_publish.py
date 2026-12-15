#!/usr/bin/env python3
"""Scan files before they are published (pre-publication review F-08 / M-7, 15 Dec 2026). Record-only: no chat depends on it.

    python tools/scan_publish.py <folder> [<folder> ...]                      # report only
    python tools/scan_publish.py <folder> ... --copy-to <dest> --report <md>  # copy every file that passes; list the rest

A file fails when it holds any of:
  key          an API key or token shape (the usual provider, cloud and code-host key prefixes, a private key block)
  path         a private machine path (a home, mount or user folder)
  internal     a private network address, or any word of a private list kept OUTSIDE this repository (--private-words,
               default ~/.config/p1-vetaline/private-words.txt, one word or phrase per line): the names of the author's
               own machines and projects must not be published, so they cannot be written here either
  email        an e-mail address that is not one of the invented drive's own addresses
Invented drive contents (names, phone numbers, the drive's e-mail addresses) are study material and pass.
Nothing is ever changed or deleted: files that fail are listed, not edited.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# written with [x] classes so this file does not itself match a key scan
KEY = re.compile(r"s[k]-an[t]-[A-Za-z0-9_\-]{6,}|s[k]-pro[j]-[A-Za-z0-9_\-]{6,}|\bs[k]-[A-Za-z0-9]{20,}|\bAKI[A][0-9A-Z]{12,}"
                 r"|\bgh[p]_[A-Za-z0-9]{20,}|-----BEGI[N] [A-Z ]*PRIVATE KEY-----")
PATH = re.compile(r"/(?:home|mnt|root|Users)/|[Cc]:\\\\?Users")
# private network addresses (10/8, 172.16/12, 192.168/16, and 100.64/10, the shared range private overlay networks use)
PRIVATE_NET = re.compile(r"\b(?:10\.\d+|172\.(?:1[6-9]|2\d|3[01])|192\.168|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7]))\.\d+\.\d+\b")
DEFAULT_PRIVATE_WORDS = Path.home() / ".config" / "p1-vetaline" / "private-words.txt"


def private_words(path: Path | None = DEFAULT_PRIVATE_WORDS) -> re.Pattern | None:
    """The private list as one whole-word pattern (case ignored); None when there is no list."""
    if not path or not Path(path).is_file():
        return None
    words = [w.strip() for w in Path(path).read_text(encoding="utf-8").splitlines() if w.strip() and not w.startswith("#")]
    return re.compile(r"(?<![a-z0-9])(?:" + "|".join(re.escape(w) for w in words) + r")(?![a-z0-9])", re.I) if words else None
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
TEXT_SUFFIXES = {".jsonl", ".json", ".csv", ".txt", ".log", ".md", ".py"}


def drive_emails(drive: Path = ROOT / "drive") -> set[str]:
    """Every e-mail address in the invented drive (lower case): these are study material, not anyone's contact."""
    out: set[str] = set()
    for f in drive.rglob("*.txt"):
        out |= {m.lower() for m in EMAIL.findall(f.read_text(encoding="utf-8", errors="replace"))}
    return out


def history_emails(repo: Path) -> set[str]:
    """E-mail addresses of every drive/ version in a git history (the pilots ran on earlier versions of the invented drive)."""
    import subprocess
    revs = subprocess.run(["git", "-C", str(repo), "rev-list", "HEAD", "--", "drive"], capture_output=True, text=True).stdout.split()
    out: set[str] = set()
    for rev in revs:
        p = subprocess.run(["git", "-C", str(repo), "grep", "-ohIE", EMAIL.pattern, rev, "--", "drive"], capture_output=True, text=True)
        out |= {m.lower() for m in p.stdout.split()}
    return out


def scan_text(text: str, allowed_emails: set[str], private: re.Pattern | None = None) -> list[str]:
    """Every reason this text may not be published (empty list = it may)."""
    hits = []
    for name, rx in (("key", KEY), ("path", PATH), ("internal", PRIVATE_NET), ("internal", private)):
        if rx is None:
            continue
        found = sorted({m.group(0) for m in rx.finditer(text)})
        if found:
            hits.append(f"{name}: {', '.join(x if name != 'key' else x[:6] + '...' for x in found[:5])}")
    stray = sorted({e for e in (m.lower() for m in EMAIL.findall(text)) if e not in allowed_emails and not e.endswith("@vetalinesupply.com")})
    if stray:
        hits.append(f"email: {', '.join(stray[:5])}")
    return hits


def scan(folders: list[Path], allowed: set[str], private: re.Pattern | None = None) -> dict[Path, list[str]]:
    """{file: reasons} for every file under the folders. A file that cannot be read as text fails ("not text")."""
    out = {}
    for folder in folders:
        for f in sorted(p for p in Path(folder).rglob("*") if p.is_file()):
            if f.suffix not in TEXT_SUFFIXES:
                out[f] = [f"not a text file ({f.suffix or 'no suffix'}): not scanned, so not published"]
                continue
            out[f] = scan_text(f.read_text(encoding="utf-8", errors="replace"), allowed, private)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folders", nargs="+", type=Path)
    ap.add_argument("--copy-to", type=Path, default=None, help="copy every file that passes here (same relative path)")
    ap.add_argument("--report", type=Path, default=None, help="write a markdown report of the scan here")
    ap.add_argument("--drive-history", type=Path, default=None, help="a git repo whose every drive/ version is study material")
    ap.add_argument("--allow-drive", type=Path, action="append", default=[], help="an older copy of the invented drive (repeatable)")
    ap.add_argument("--private-words", type=Path, default=DEFAULT_PRIVATE_WORDS, help="private list, kept outside the repository")
    a = ap.parse_args(argv)
    allowed = drive_emails() | (history_emails(a.drive_history) if a.drive_history else set())
    for d in a.allow_drive:
        allowed |= drive_emails(d)
    private = private_words(a.private_words)
    if private is None:
        print(f"NOTE: no private word list at {a.private_words}: only keys, paths, network addresses and e-mails are checked.")
    res = scan(a.folders, allowed, private)
    bad = {f: r for f, r in res.items() if r}
    lines = [f"Scanned {len(res)} files in {len(a.folders)} folder(s): {len(res) - len(bad)} pass, {len(bad)} fail."]
    for f, r in bad.items():
        lines.append(f"- FAIL {f.name} ({f.parent.name}): " + "; ".join(r))
    if a.copy_to:
        for folder in a.folders:
            for f, r in res.items():
                if not r and folder in f.parents:
                    dest = a.copy_to / folder.name / f.relative_to(folder)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, dest)
    print("\n".join(lines))
    if a.report:
        a.report.write_text("\n".join(lines) + "\n")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
