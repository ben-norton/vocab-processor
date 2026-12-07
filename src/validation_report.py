"""Shared summary-report writer for the validation stages.

Every validation process (``validate-ttl.py``, the workbook checks in
``xlsx-to-ttl.py``, ``build_classification_csvs.py``, ``build_sssom_ttl.py``)
writes a Markdown summary to ``docs/validation_results/`` with a timestamped
filename::

    docs/validation_results/<process>-YYYY-MM-DD-HHMMSS.md

Dates follow the project convention (ISO 8601, ``YYYY-MM-DD``).  The folder is
created on first use.  Each report lists, per file checked, the errors,
warnings and notes found, then a totals line.

Usage from a script in ``src/``::

    import sys; sys.path.insert(0, str(Path(__file__).resolve().parent))
    from validation_report import FileResult, write_report

    results = [FileResult("hazard-type.ttl", errors=[...], warnings=[...])]
    path = write_report("validate-ttl", "SKOS conformance checks", results,
                        scope="data/vocabs/*.ttl")
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "docs" / "validation_results"


@dataclass
class FileResult:
    """Findings for one checked unit (a TTL file, a workbook, a sheet set)."""

    name: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def _md_cell(text: str) -> str:
    """Flatten a finding for a Markdown table cell."""
    return " ".join(str(text).split()).replace("|", "\\|")


def write_report(
    process: str,
    title: str,
    results: list[FileResult],
    scope: str = "",
    extra: list[str] | None = None,
    when: datetime | None = None,
) -> Path:
    """Write the summary report and return its path.

    ``process`` names the script (used in the filename); ``title`` is the
    report heading; ``scope`` says what was checked; ``extra`` lines are
    appended verbatim after the summary (e.g. run-level warnings).
    """
    when = when or datetime.now()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    stem = f"{process}-{when.strftime('%Y-%m-%d-%H%M%S')}"
    path = RESULTS_DIR / f"{stem}.md"
    n = 2
    while path.exists():  # two runs in the same second must not overwrite each other
        path = RESULTS_DIR / f"{stem}-{n}.md"
        n += 1

    n_err = sum(len(r.errors) for r in results)
    n_warn = sum(len(r.warnings) for r in results)
    n_note = sum(len(r.notes) for r in results)
    passing = sum(1 for r in results if r.ok)
    status = "PASS" if n_err == 0 else "FAIL"

    lines: list[str] = [
        f"# {title}",
        "",
        f"**Process:** `{process}`  ",
        f"**Run:** {when.strftime('%Y-%m-%d %H:%M:%S')}  ",
    ]
    if scope:
        lines.append(f"**Scope:** {scope}  ")
    lines += [
        f"**Result:** {status} — {passing}/{len(results)} passed, "
        f"{n_err} error(s), {n_warn} warning(s), {n_note} note(s)",
        "",
        "## Summary",
        "",
        "| File | Result | Errors | Warnings | Notes |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r.name} | {'PASS' if r.ok else 'FAIL'} | "
            f"{len(r.errors)} | {len(r.warnings)} | {len(r.notes)} |"
        )
    if extra:
        lines += ["", "## Run notes", ""]
        lines += [f"- {_md_cell(e)}" for e in extra]

    detailed = [r for r in results if r.errors or r.warnings or r.notes]
    if detailed:
        lines += ["", "## Findings", ""]
        for r in detailed:
            lines += [f"### {r.name}", ""]
            lines += ["| Severity | Finding |", "|---|---|"]
            for e in r.errors:
                lines.append(f"| ERROR | {_md_cell(e)} |")
            for w in r.warnings:
                lines.append(f"| WARN | {_md_cell(w)} |")
            for n in r.notes:
                lines.append(f"| NOTE | {_md_cell(n)} |")
            lines.append("")

    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return path


def relpath(path: Path) -> str:
    """Path relative to the project root, with forward slashes, for messages."""
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)
