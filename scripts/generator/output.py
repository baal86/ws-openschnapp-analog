"""Keep generated artifacts separate from source IP."""
from pathlib import Path
from .config import ROOT

MARKER = ".generator-stage.json"
MANAGED_DIRS = ("mag", "gds", "lef", "src", "lib", "lvs", "xschem")
MANAGED_FILES = ("config.resolved.yaml", "manifest.json", MARKER)


def validate_output(output, *sources):
    output = Path(output).resolve()
    for protected in (ROOT / "technologies", ROOT / "scripts", ROOT / "tests", *sources):
        protected = protected.resolve()
        if output.is_relative_to(protected) or protected.is_relative_to(output):
            raise ValueError(f"Output directory overlaps source files: {output}")
    return output
