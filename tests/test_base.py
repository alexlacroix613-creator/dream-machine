from dream_machine.detectors.base import Finding


def test_finding_defaults_to_not_fixable():
    f = Finding(detector="memory_health", severity="critical",
                target="MEMORY.md", message="over cap")
    assert f.fixable is False
    assert f.proposed_fix is None


def test_finding_to_dict_roundtrip():
    f = Finding(detector="broken_paths", severity="warn",
                target="CLAUDE.md", message="missing /x", fixable=True,
                proposed_fix="remove line")
    d = f.to_dict()
    assert d["detector"] == "broken_paths"
    assert d["fixable"] is True
    assert d["proposed_fix"] == "remove line"
