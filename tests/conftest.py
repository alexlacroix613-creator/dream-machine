import json
import pytest


@pytest.fixture
def fake_home(tmp_path, monkeypatch):
    """Redirect Path.home() and $HOME to an isolated tmp dir."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    return tmp_path


@pytest.fixture
def write_config(fake_home):
    def _write(data: dict):
        p = fake_home / ".dream-machine.json"
        p.write_text(json.dumps(data))
        return p
    return _write
