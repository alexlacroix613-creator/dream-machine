"""dream-machine command-line interface: `dream run` and `dream scrub`."""
import sys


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
    print("usage: dream [run|scrub]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
