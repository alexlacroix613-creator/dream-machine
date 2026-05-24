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
    print("usage: dream [run|scrub|init]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
