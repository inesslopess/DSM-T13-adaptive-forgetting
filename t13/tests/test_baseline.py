"""The baseline model files must be the unchanged published ones."""
import hashlib
import json
import shutil

import pytest

import t13.core as core


def test_baseline_hashes_match_manifest():
    out = core.verify_baseline()
    manifest = json.loads((core.BASELINE / "manifest.json").read_text())
    assert out["commit"] == manifest["commit"]
    for name in ("ENF_UnimNeuron_Safe.py", "ENF_UnimNeuron_PA.py"):
        assert out[name] == manifest["files"][name]["sha256"]


def test_modified_baseline_is_rejected(tmp_path, monkeypatch):
    # Copy the baseline folder, change one byte of the Safe model, point the check at the copy.
    fake = tmp_path / "baseline"
    shutil.copytree(core.BASELINE, fake)
    path = fake / "ENF_UnimNeuron_Safe.py"
    path.write_bytes(path.read_bytes() + b"\n# edited\n")
    monkeypatch.setattr(core, "BASELINE", fake)
    with pytest.raises(RuntimeError, match="modified"):
        core.verify_baseline()


def test_imported_model_is_the_hash_checked_file():
    # The class actually used in the experiments is loaded from t13/baseline, not elsewhere.
    import inspect
    src = inspect.getsourcefile(core.EvolvingNeuroFuzzyUnimSafe)
    digest = hashlib.sha256(open(src, "rb").read()).hexdigest()
    assert digest == core.verify_baseline()["ENF_UnimNeuron_Safe.py"]
