"""A fresh clone must hold everything the tests, tools and documents need."""
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args],
                          capture_output=True, text=True, check=True).stdout


def tracked() -> list[str]:
    """Tracked files that exist in the working tree, relative to the repository root."""
    return [n for n in _git("ls-files", "-z").split("\0") if n and (ROOT / n).is_file()]


def test_no_ignored_file_is_needed():
    # Tracked files must survive "git add -A" in a fresh import.
    assert _git("ls-files", "-ci", "--exclude-standard") == ""


def test_fixture_inputs_are_tracked():
    names = tracked()
    assert "sobol/tests/fixtures/particle_flyby_np300/sobolSink0001N01.ev" in names
    assert "sobol/shapes/apophis_v233s7.obj" in names


def test_machine_files_and_outputs_are_ignored():
    for name in ("Code/local_paths.json", "data/DEMCSVs/x/frames.npz", "runs/b/run_0001/sobol_00000",
                 "sobol_mass_runs/b/x.csv", "sobol/phantom", "sobol/phantomsetup", ".venv/bin/python"):
        r = subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", "--no-index", name])
        assert r.returncode == 0, f"{name} should be ignored"


def test_regenerated_sink_fixture_is_ignored():
    # 26 MB that tests/fixtures/README.md tells a reader to make
    for name in ("sobol_00000", "sobolSink0001N01.ev", "sobol.setup"):
        path = f"sobol/tests/fixtures/sink_np300/{name}"
        r = subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", "--no-index", path])
        assert r.returncode == 0, f"{path} should be ignored"


def test_no_names_of_files_that_were_never_published():
    words = ["bin_" + "demsync", "Shapes/" + "apophis.shape"]
    bad = [f"{n}: {w}" for n in tracked() for w in words
           if w.encode() in (ROOT / n).read_bytes()]
    assert not bad, "\n".join(bad)


def test_no_personal_paths():
    words = ["mbo" + "yle", "22" + "boy"]
    bad = [f"{n}: {w}" for n in tracked() for w in words
           if w.encode() in (ROOT / n).read_bytes()]
    assert not bad, "\n".join(bad)


def test_example_run_is_complete():
    names = tracked()
    assert len([n for n in names if n.startswith("example/flyby/sobol_0")]) == 97
    assert {"example/flyby/sobol.setup", "example/flyby/encounter.json"} <= set(names)


def test_markdown_links_resolve():
    names = set(tracked())
    dirs = {str(p) for n in names for p in Path(n).parents}
    bad = []
    for doc in (n for n in sorted(names) if n.endswith(".md")):
        text = re.sub(r"```.*?```", "", (ROOT / doc).read_text(encoding="utf-8"), flags=re.S)
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if re.match(r"(https?:|mailto:|#)", target):
                continue
            path = os.path.normpath(os.path.join(os.path.dirname(doc), target.split("#")[0]))
            if path not in names and path not in dirs:
                bad.append(f"{doc}: {target}")
    assert not bad, "\n".join(bad)


def test_no_references_to_private_notes():
    words = ["CLAUDE" + ".md", "AGENTS" + ".md", "Thesis" + "Context", "super" + "powers",
             "SHARED" + "_FACTS", "MIA_" + "PACKING", "docs/" + "tui", "DESKTOP" + "_RENDER"]
    bad = [f"{n}: {w}" for n in tracked() for w in words
           if w.encode() in (ROOT / n).read_bytes()]
    assert not bad, "\n".join(bad)


def test_front_page_files_exist():
    assert {"README.md", "LICENSE", "AUTHORS.md", "CITATION.cff"} <= set(tracked())


def test_messages_give_build_commands_that_work():
    # PHANTOM's make stops without SYSTEM=, so a bare "make setup" sends the reader to another error.
    bad = [f"{n}:{i}: {line.strip()}" for n in tracked()
           if n.endswith((".py", ".md")) and "/tests/" not in n
           for i, line in enumerate((ROOT / n).read_text(encoding="utf-8").splitlines(), 1)
           if re.search(r"\bmake (setup|demtools)\b|&& make\b(?! (-C \S+ )?SYSTEM=)", line)]
    assert not bad, "\n".join(bad)
