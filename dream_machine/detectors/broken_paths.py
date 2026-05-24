import glob
import re
from pathlib import Path
from .base import Finding

# Home paths (~/...), absolute paths (/...), and markdown links to .md files.
_HOME = re.compile(r"~\/[\w.\-\/]+")
_ABS = re.compile(r"(?<![\w~/:])\/[\w.\-\/]+\.[\w]+")
_MD_LINK = re.compile(r"\]\(([\w.\-\/]+\.md)\)")


def _space_truncated(target: Path) -> bool:
    """True if `target` looks like a path that a regex truncated at a space —
    i.e. a sibling exists whose name starts with target.name + ' ' (e.g. '~/CLAUDE'
    truncated from '~/CLAUDE BRAIN'). Used to suppress false-positive 'missing' findings."""
    try:
        return any(child.name.startswith(target.name + " ") for child in target.parent.iterdir())
    except OSError:
        return False


def extract_paths(text: str) -> list[str]:
    out: list[str] = []
    out += _HOME.findall(text)
    out += _ABS.findall(text)
    out += _MD_LINK.findall(text)
    # de-dupe, preserve order
    seen = set()
    result = []
    for p in out:
        if p not in seen:
            seen.add(p)
            result.append(p)
    return result


def _docs(config: dict) -> list[Path]:
    docs: list[Path] = []
    for p in config.get("claude_md_paths", []):
        docs += [Path(g) for g in glob.glob(str(Path(p).expanduser()))]
    for pattern in config.get("memory_dirs", []):
        for d in glob.glob(str(Path(pattern).expanduser())):
            docs += list(Path(d).glob("*.md"))
    return docs


class BrokenPathsDetector:
    name = "broken_paths"

    def scan(self, config: dict) -> list[Finding]:
        findings: list[Finding] = []
        for doc in _docs(config):
            try:
                text = doc.read_text()
            except (OSError, UnicodeDecodeError):
                continue
            base = doc.parent
            for ref in extract_paths(text):
                if ref.endswith(".md") and not ref.startswith(("~", "/")):
                    target = (base / ref)  # relative markdown link
                else:
                    target = Path(ref).expanduser()
                if not target.exists() and not _space_truncated(target):
                    findings.append(Finding(
                        detector=self.name,
                        severity="warn",
                        target=str(target),
                        message=f"{doc.name} references a path that does not exist: {ref}",
                    ))
        return findings
