from dream_machine.config import load_config, DEFAULTS


def test_load_config_returns_defaults_when_no_file(fake_home):
    cfg = load_config()
    assert cfg["memory_max_bytes"] == DEFAULTS["memory_max_bytes"]
    assert cfg["change_cap"] == DEFAULTS["change_cap"]


def test_user_file_overrides_defaults(write_config):
    write_config({"memory_max_bytes": 18000})
    cfg = load_config()
    assert cfg["memory_max_bytes"] == 18000
    # untouched keys keep defaults
    assert cfg["change_cap"] == DEFAULTS["change_cap"]


def test_defaults_contain_no_personal_data():
    blob = repr(DEFAULTS).lower()
    for banned in ("/users/", "siempre", "optimus", "maton", "@"):
        assert banned not in blob
