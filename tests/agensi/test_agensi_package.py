"""Tests for the Agensi build target: stdlib-only engine parity, zip hygiene, offline run."""
from __future__ import annotations

import ast
import contextlib
import copy
import html as _html
import importlib
import json
import re
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ZIP = ROOT / "dist" / "time-travel-agensi.zip"
SAMPLE = ROOT / "examples" / "sample-claims.json"


@pytest.fixture(scope="session")
def built(tmp_path_factory) -> Path:
    subprocess.run(["bash", str(ROOT / "scripts" / "build-agensi-zip.sh")], check=True,
                   capture_output=True)
    out = tmp_path_factory.mktemp("agensi")
    with zipfile.ZipFile(ZIP) as z:
        z.extractall(out)
    return out / "time-travel"


def test_zip_layout_and_hygiene(built):
    with zipfile.ZipFile(ZIP) as z:
        names = z.namelist()
    assert "time-travel/SKILL.md" in names
    assert {n.split("/")[0] for n in names} == {"time-travel"}
    assert not [n for n in names if "__pycache__" in n or n.endswith((".pyc", ".so", ".zip"))]
    assert {Path(n).suffix for n in names} <= {".md", ".py", ".json"}
    fm = (built / "SKILL.md").read_text().split("---")[1]
    assert re.search(r"^name: time-travel$", fm, re.M) and "description:" in fm


def test_no_forbidden_content(built):
    for p in built.rglob("*"):
        if p.is_file():
            text = p.read_text(encoding="utf-8")
            assert "http://" not in text and "https://" not in text, p
            if p.suffix == ".py":
                for bad in ("os.environ", "getenv", "subprocess", "socket", "urllib", "anthropic"):
                    assert bad not in text, (p, bad)


def test_imports_are_stdlib_or_local(built):
    local = {"time_travel"}
    for p in (built / "scripts").rglob("*.py"):
        for node in ast.walk(ast.parse(p.read_text())):
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                mods = [node.module]
            for m in mods:
                top = m.split(".")[0]
                assert top in sys.stdlib_module_names or top in local, (p, m)


def test_offline_isolated_run_produces_all_artifacts(built, tmp_path):
    r = subprocess.run(
        [sys.executable, "-I", str(built / "scripts" / "run.py"), "synthesize", str(SAMPLE),
         "--output", str(tmp_path)], capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    out = next(tmp_path.iterdir())
    for name in ("report.html", "report.md", "report.json", "exec.html"):
        assert (out / name).stat().st_size > 500, name
    assert not list(built.rglob("__pycache__"))


def test_bad_claims_fail_loud(built, tmp_path):
    bad = json.loads(SAMPLE.read_text())
    bad["claims"] = bad["claims"][:2]
    f = tmp_path / "bad.json"
    f.write_text(json.dumps(bad))
    r = subprocess.run([sys.executable, "-I", str(built / "scripts" / "run.py"), "synthesize",
                        str(f), "--output", str(tmp_path / "o")], capture_output=True, text=True)
    assert r.returncode == 1 and "at least 5" in r.stderr


# ── parity with the main (jinja2/jsonschema) engine ──────────────────────────────────

@pytest.fixture()
def agensi_engine(built):
    with _agensi_modules(built) as mods:
        yield mods


@contextlib.contextmanager
def _agensi_modules(built):
    """Import the staged stdlib engine in place of the main `time_travel` package."""
    scripts = str(built / "scripts")
    saved = {k: v for k, v in sys.modules.items() if k == "time_travel" or k.startswith("time_travel.")}
    for k in saved:
        del sys.modules[k]
    sys.path.insert(0, scripts)
    try:
        yield {n: importlib.import_module(f"time_travel.{n}")
               for n in ("claims", "orchestrator", "render", "schema_check")}
    finally:
        sys.path.remove(scripts)
        for k in [k for k in sys.modules if k == "time_travel" or k.startswith("time_travel.")]:
            del sys.modules[k]
        sys.modules.update(saved)


def _mutations():
    base = json.loads(SAMPLE.read_text())
    cases = []
    def m(fn):
        d = copy.deepcopy(base); fn(d); cases.append(d)
    m(lambda d: d.pop("plan"))
    m(lambda d: d.__setitem__("mode", "turbo"))
    m(lambda d: d["claims"][0]["severity"].__setitem__("technical", 9))
    m(lambda d: d["claims"][0]["severity"].__setitem__("technical", "high"))
    m(lambda d: d["claims"][0]["severity"].__setitem__("extra", 1))
    m(lambda d: d["claims"][0].__setitem__("likelihood", "certain"))
    m(lambda d: d["claims"][0].__setitem__("id", "X1"))
    m(lambda d: d["claims"][0].__setitem__("name", "x" * 101))
    m(lambda d: d.__setitem__("schema_version", "2.0"))
    m(lambda d: d["personas"].__setitem__(0, {"id": "P1"}))
    m(lambda d: d["plan"].__setitem__("source_type", "robot"))
    m(lambda d: d["plan"].__setitem__("horizons", "3mo"))
    cases.append(base)
    return cases


@pytest.mark.parametrize("data", _mutations())
def test_schema_check_matches_jsonschema(agensi_engine, data):
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads((ROOT / "src/time_travel/schemas/claims-v1.json").read_text())
    expected = bool(list(jsonschema.Draft202012Validator(schema).iter_errors(data)))
    assert bool(agensi_engine["schema_check"].validate(data, schema)) == expected


def _norm_md(t: str) -> str:
    t = re.sub(r"Generated \S+ \S+", "Generated X", t)
    t = re.sub(r"\d{4}-\d\d-\d\dT\d{6}", "RID", t)
    t = re.split(r"\n─+\n\n\*Chris Sood", t)[0].split("\n*Time-Travel premortem*")[0]
    return "\n".join(ln.rstrip() for ln in t.splitlines() if ln.strip() and not ln.startswith("─"))


def _text(html: str) -> str:
    html = re.sub(r"<(style|script)\b.*?</\1>", " ", html, flags=re.S)
    html = re.sub(r"<[^>]+>", " ", html)
    html = _html.unescape(html).replace("&rarr;", "→")  # agensi escapes; jinja report.html does not
    html = re.sub(r"Chris Sood · Agentic AI Strategy|\bX\b\s+Medium\s+LinkedIn|Time-Travel premortem", " ", html)
    html = html.replace("exec.md", "exec.X").replace("exec.html", "exec.X")  # agensi links the file it writes
    html = re.sub(r"\d{4}-\d\d-\d\d(T\d{6}| \d\d:\d\d)", "D", html)
    return " ".join(html.split())


def test_outputs_match_jinja_engine(built, tmp_path):
    pytest.importorskip("jinja2")
    from time_travel import orchestrator as main_orch
    from time_travel.render.exec_pager import render_exec_html
    from time_travel.render.html_matrix import render_html
    from time_travel.render.markdown import render_markdown

    main_report = main_orch.synthesize_from_claims(str(SAMPLE), str(tmp_path / "main"))
    main_report.generated_at = datetime(2026, 1, 1, 12, 0)
    main_report.exec_pager_path = "exec.html"
    expected = (render_markdown(main_report), render_html(main_report), render_exec_html(main_report))
    a = main_report.to_dict()  # type: ignore[attr-defined]

    with _agensi_modules(built) as eng:
        ag_report = eng["orchestrator"].synthesize_from_claims(str(SAMPLE), str(tmp_path / "ag"))
        b = ag_report.to_dict()
        ag_report.generated_at = datetime(2026, 1, 1, 12, 0)
        ag_report.exec_pager_path = "exec.html"
        r = eng["render"]
        got = (r.render_markdown(ag_report), r.render_html(ag_report), r.render_exec_html(ag_report))

    for k in ("generated_at", "report_id", "exec_pager_path"):
        a.pop(k), b.pop(k)
    assert a == b
    assert _norm_md(got[0]) == _norm_md(expected[0])
    assert _text(got[1]) == _text(expected[1])
    assert _text(got[2]) == _text(expected[2])
