import json
import os
import subprocess
import sys

from child_environment import child_environment


def test_child_environment_drops_ambient_values_and_applies_overrides(monkeypatch):
    monkeypatch.setenv("UNRELATED_SYNTHETIC_TEST_VALUE", "ambient-only")
    monkeypatch.setenv("SHOWCASE_T3_SIGNOFF_FILE", "/synthetic/ambient-signoff.yaml")
    monkeypatch.setenv("SHOWCASE_ESTATE_ROOT", "/synthetic/ambient-registry")

    env = child_environment(overrides={"CHILD_OVERRIDE": "explicit-value"})
    code = (
        "import json, os; "
        "print(json.dumps({key: os.environ.get(key) for key in "
        "('UNRELATED_SYNTHETIC_TEST_VALUE', 'SHOWCASE_T3_SIGNOFF_FILE', "
        "'SHOWCASE_ESTATE_ROOT', 'CHILD_OVERRIDE')}))"
    )
    result = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True,
                            text=True, encoding="utf-8", check=True)

    assert json.loads(result.stdout) == {
        "UNRELATED_SYNTHETIC_TEST_VALUE": None,
        "SHOWCASE_T3_SIGNOFF_FILE": None,
        "SHOWCASE_ESTATE_ROOT": None,
        "CHILD_OVERRIDE": "explicit-value",
    }
    assert os.environ["UNRELATED_SYNTHETIC_TEST_VALUE"] == "ambient-only"
    assert os.environ["SHOWCASE_T3_SIGNOFF_FILE"] == "/synthetic/ambient-signoff.yaml"
    assert os.environ["SHOWCASE_ESTATE_ROOT"] == "/synthetic/ambient-registry"
    assert "CHILD_OVERRIDE" not in os.environ
