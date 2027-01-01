import ast
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from importlib.metadata import version

from radon.raw import analyze
from radon.complexity import cc_visit
from radon.metrics import mi_visit

ROOT = Path(r"D:\EMSE_PhaseE1")
SRC = ROOT / "E4Q_New_Candidates" / "candidates"
OUT = ROOT / "JSS_R08_Lifecycle" / "LG4_Results"
OUT.mkdir(parents=True, exist_ok=True)

CONTROL = (
    ast.If, ast.For, ast.AsyncFor, ast.While,
    ast.Try, ast.TryStar, ast.With,
    ast.AsyncWith, ast.Match
)

def nesting(node, depth=0):
    current = depth + int(isinstance(node, CONTROL))
    return max(
        [current] +
        [nesting(child, current)
         for child in ast.iter_child_nodes(node)]
    )

rows = []

for i in range(1, 13):
    path = SRC / f"E4Q-{i:02d}.py"
    source = path.read_text(encoding="utf-8-sig")
    tree = ast.parse(source)
    raw = analyze(source)
    blocks = cc_visit(source)
    complexity = [b.complexity for b in blocks]

    imports = sorted({
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    } | {
        node.module or ""
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    })

    result = subprocess.run(
        [
            sys.executable, "-m", "pylint",
            "--output-format=json",
            "--reports=n", "--score=n",
            str(path)
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120
    )

    (OUT / f"{path.stem}_pylint.json").write_text(
        result.stdout, encoding="utf-8"
    )

    (OUT / f"{path.stem}_pylint_stderr.txt").write_text(
        result.stderr, encoding="utf-8"
    )

    try:
        findings = json.loads(result.stdout)
        if not isinstance(findings, list):
            raise ValueError("Invalid Pylint output")
    except (ValueError, TypeError):
        raise RuntimeError(
            f"Pylint output unavailable: {path.name}"
        )

    if result.returncode & 33:
        raise RuntimeError(
            f"Pylint fatal or usage error: {path.name}"
        )

    row = {
        "candidate": path.stem,
        "sha256": hashlib.sha256(
            path.read_bytes()
        ).hexdigest(),
        "loc": raw.loc,
        "sloc": raw.sloc,
        "lloc": raw.lloc,
        "functions": sum(
            isinstance(n, (
                ast.FunctionDef,
                ast.AsyncFunctionDef
            ))
            for n in ast.walk(tree)
        ),
        "classes": sum(
            isinstance(n, ast.ClassDef)
            for n in ast.walk(tree)
        ),
        "cc_blocks": len(complexity),
        "cc_mean": round(
            sum(complexity) / len(complexity), 4
        ) if complexity else None,
        "cc_max": max(complexity, default=None),
        "control_nesting": nesting(tree),
        "maintainability_index": round(
            mi_visit(source, multi=True), 4
        ),
        "imports": ";".join(imports),
        "pylint_returncode": result.returncode,
        "pylint_errors": sum(
            x.get("type") == "error"
            for x in findings
        ),
        "pylint_warnings": sum(
            x.get("type") == "warning"
            for x in findings
        ),
        "pylint_refactor": sum(
            x.get("type") == "refactor"
            for x in findings
        ),
        "pylint_convention": sum(
            x.get("type") == "convention"
            for x in findings
        )
    }

    rows.append(row)
    print("MEASURED", path.stem)

with (OUT / "structural_metrics.csv").open(
    "w", newline="", encoding="utf-8"
) as f:
    writer = csv.DictWriter(
        f, fieldnames=list(rows[0])
    )
    writer.writeheader()
    writer.writerows(rows)

receipt = {
    "experiment": "JSS-R08.3.3",
    "gate": "LG4",
    "candidates": len(rows),
    "python": sys.version,
    "radon": version("radon"),
    "pylint": version("pylint"),
    "candidate_execution": False,
    "candidate_modification": False,
    "assessment": "descriptive_static_measurement",
    "paired_baseline": False
}

(OUT / "receipt.json").write_text(
    json.dumps(receipt, indent=2),
    encoding="utf-8"
)

print("PASS_LG4_MEASUREMENT", len(rows))
