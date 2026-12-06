"""S7: reproducibility notes on the upstream repository (pinned commit 668ab69 and the current upstream state).

(a) exp_sota_comparison.py imports `enfs_uni0_evolving` outside any try block, and no such module exists in
    the repository, so the script stops with ModuleNotFoundError before it runs (other optional models are
    imported inside try/except).
(b) At the pinned commit the README's Quick Start runs `pip install -r requirements.txt`, but the file is
    not in that commit. Upstream added it on 8 Nov 2026 (it pins numpy==2.2.6).
(c) The eFS baselines (evolvingfuzzysystems 0.1.5) fail with NumPy >= 2.4 when a model is fitted.
    Checked by S7b_efs_numpy_check.py in clean virtual environments (6 Dec 2026):
        numpy 2.2.6 ok, 2.3.5 ok; 2.4.0 (a yanked release), 2.4.6 and 2.5.5 fail
        ("ValueError: setting an array element with a sequence").
    The upstream requirements.txt pin (2.2.6) avoids this.
"""
import ast
import importlib.util
import subprocess

from _common import REPO, header

header("S7", "reproducibility notes")
src = (REPO / "exp_sota_comparison.py").read_text(encoding="utf-8")
tree = ast.parse(src)
in_try = {id(n) for t in ast.walk(tree) if isinstance(t, ast.Try) for b in t.body for n in ast.walk(b)}
for node in ast.walk(tree):
    if isinstance(node, ast.ImportFrom) and node.module == "enfs_uni0_evolving":
        print(f"(a) exp_sota_comparison.py line {node.lineno}: from enfs_uni0_evolving import ... "
              f"(inside try: {id(node) in in_try}); module found: "
              f"{importlib.util.find_spec('enfs_uni0_evolving') is not None}; "
              f"file in repository: {any(REPO.glob('enfs_uni0_evolving*'))}")


def git(*args):
    try:
        return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


PINNED = "668ab69fa7cf121a4be3bda4432b95cbc51c3447"
files = git("ls-tree", "--name-only", PINNED)
readme = git("show", f"{PINNED}:README.md")
if files is None:
    print("(b) git history not available here; see the docstring")
else:
    print(f"(b) pinned commit {PINNED[:7]}: README mentions requirements.txt: {'requirements.txt' in (readme or '')}; "
          f"requirements.txt in the commit: {'requirements.txt' in files.splitlines()}")
    added = git("log", "--diff-filter=A", "--format=%h %ad %s", "--date=short", "--", "requirements.txt")
    print(f"    added upstream in: {added}")
    pin = [l for l in (REPO / "requirements.txt").read_text().splitlines() if l.startswith("numpy")]
    print(f"    current pin: {pin}")
print("(c) NumPy compatibility of evolvingfuzzysystems 0.1.5: see the docstring; rerun with\n"
      "    python supplementary/S7b_efs_numpy_check.py   (in an environment with the NumPy version to test)")
