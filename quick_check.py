#!/usr/bin/env python3
"""The quick check: a few minutes, one PASS / FAIL line per part, exit 1 if any part fails. No model, no key, no spend.

    python quick_check.py                 # all five parts
    RSCRIPT=/path/to/Rscript python quick_check.py   # if Rscript is not on the PATH

Parts:
  fast tests   the test suite without the slow end-to-end files (those run in the full suite: python -m pytest tests)
  pool check   pool_check.py: impossible, easy, test, guard, unique, derivable
  derivable    no test answer can be had without opening its record (vt/derivable.py), on its own line
  dry run      40 chats (the first block of the registered order) on scripted agents, in a temporary folder
  R analysis   analysis/export.py then analysis/analysis.R on that dry run: must finish with no failed block

Everything is written to a temporary folder that is removed at the end; nothing in results/ is touched.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable

# Test files that each take more than about half a minute (whole dry runs, R, regenerating the drive). The full suite runs them.
SLOW = ("test_analysis.py", "test_full_run.py", "test_pools.py", "test_golden.py", "test_prefreeze.py", "test_coverage.py")


def rscript() -> str | None:
    r = os.environ.get("RSCRIPT") or shutil.which("Rscript")
    return r if r and Path(r).exists() else None


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, **kw)


def part_tests(_tmp: Path) -> tuple[bool, str]:
    files = sorted(str(p.relative_to(HERE)) for p in (HERE / "tests").glob("test_*.py") if p.name not in SLOW)
    p = run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", *files])
    last = (p.stdout.strip().splitlines() or [""])[-1]
    return p.returncode == 0, last


def part_pools(_tmp: Path) -> tuple[bool, str]:
    p = run([PY, "pool_check.py"])
    lines = [ln for ln in p.stdout.splitlines() if ln.startswith(("PASS", "FAIL"))]
    return p.returncode == 0 and len(lines) == 6, f"{sum(ln.startswith('PASS') for ln in lines)} of 6 checks pass"


def part_derivable(_tmp: Path) -> tuple[bool, str]:
    sys.path.insert(0, str(HERE))
    from vt import derivable
    r = derivable.check()
    return not r["fails"], (f"{len(r['fails'])} test answers can be had without opening the record"
                            + (": " + ", ".join(f[0] for f in r["fails"]) if r["fails"] else ""))


def part_dry(tmp: Path) -> tuple[bool, str]:
    out = tmp / "dry40"
    p = run([PY, "full_run.py", "--dry-run", "--limit", "40", "--out", str(out)])
    n = len(list((out / "chats").glob("*.jsonl"))) if (out / "chats").exists() else 0
    return p.returncode == 0 and n == 40, f"{n} of 40 chats finished"


def part_r(tmp: Path) -> tuple[bool, str]:
    r = rscript()
    if not r:
        return False, "Rscript not found: put it on the PATH or set RSCRIPT"
    out, ai = tmp / "dry40", tmp / "dry40" / "analysis-input"
    if not (out / "run.json").exists():
        return False, "no dry run to analyse"
    p = run([PY, "analysis/export.py", str(out), str(ai)])
    if p.returncode != 0:
        return False, "export failed: " + (p.stderr or p.stdout).strip()[-200:]
    p = run([r, "analysis/analysis.R", str(ai)])
    failed = [ln for ln in p.stdout.splitlines() if "FAILED" in ln]
    return p.returncode == 0 and not failed, (f"exit {p.returncode}, " + (f"{len(failed)} failed block(s): {failed[0][:120]}" if failed
                                                                        else "every block ran"))


PARTS = [("fast tests", part_tests), ("pool check", part_pools), ("derivable", part_derivable), ("dry run", part_dry),
         ("R analysis", part_r)]


def main() -> int:
    ok_all = True
    with tempfile.TemporaryDirectory(prefix="quick-check-") as t:
        for name, fn in PARTS:
            start = time.time()
            try:
                ok, note = fn(Path(t))
            except Exception as e:                  # a part that crashes is a FAIL, and the others still run
                ok, note = False, f"{type(e).__name__}: {e}"
            ok_all &= ok
            print(f"{'PASS' if ok else 'FAIL'}  {name:<11} {note}  ({time.time() - start:.0f} s)", flush=True)
    print("QUICK CHECK:", "PASS" if ok_all else "FAIL")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
