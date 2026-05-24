"""dream-machine command-line interface: `dream run`, `dream scrub`, and `dream init`."""
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    cmd = argv[1] if len(argv) > 1 else "run"
    if cmd == "run":
        # deferred import — keeps `import cli` cheap and lets tests monkeypatch runner.run
        from .runner import run
        result = run()
        print(f"{len(result['findings'])} finding(s) -> {result['report_path']}")
        return 0
    if cmd == "scrub":
        from .scrub import main as scrub_main
        path = argv[2] if len(argv) > 2 else "."
        return scrub_main(["scrub", path])
    if cmd == "init":
        import json
        import shutil
        from .config import CONFIG_FILENAME, DEFAULTS
        dest = Path.home() / CONFIG_FILENAME
        if dest.exists():
            print(f"config already exists: {dest} (left untouched)")
            return 0
        example = Path(__file__).resolve().parent.parent / "examples" / "dream-machine.example.json"
        if example.exists():
            shutil.copy(example, dest)
        else:
            dest.write_text(json.dumps(DEFAULTS, indent=2) + "\n")
        print(f"wrote default config: {dest}")
        return 0
    if cmd == "fix":
        apply = "--apply" in argv
        from .config import load_config, DEFAULTS
        from .detectors import DETECTORS
        from .safety import AuditLog, AllowList, ChangeCap, ChangeCapExceeded
        from .fixers import run_fixes
        cfg = load_config()
        findings = []
        for det in DETECTORS:
            findings.extend(det.scan(cfg))
        audit = AuditLog(Path(cfg.get("audit_log", DEFAULTS["audit_log"])).expanduser())
        allow = AllowList(cfg.get("allowed_fixes", []))
        cap = ChangeCap(int(cfg.get("change_cap", DEFAULTS["change_cap"])))
        try:
            results = run_fixes(findings, cfg, allow, audit, cap, dry_run=not apply)
        except ChangeCapExceeded as e:
            print(f"change cap reached, stopped before finishing: {e}", file=sys.stderr)
            return 1
        for r in results:
            tag = "APPLIED" if r["applied"] else "proposed"
            if r["applied"]:
                d = r["detail"]
                info = f"archived {d['archived_lines']} line(s) -> {d['archive']} (backup: {d['backup']})"
            else:
                info = r["proposal"]
            print(f"  [{tag}] {r['fixer']} -> {r['target']}: {info}")
        changed = sum(1 for r in results if r["applied"])
        mode = "applied" if apply else "dry-run (add the fix to allowed_fixes and pass --apply to act)"
        print(f"{len(results)} fix(es) proposed; {changed} applied [{mode}]")
        return 0
    print("usage: dream [run|scrub|init|fix]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
