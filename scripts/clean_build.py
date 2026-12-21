"""Remove generated files from a marked build, preserving nested variants."""
import argparse
import json
from pathlib import Path
import shutil

from generator.output import MARKER, MANAGED_DIRS, MANAGED_FILES, validate_output


def clean(output):
    output = validate_output(output)
    marker = output / MARKER
    if not output.exists():
        return
    if not marker.is_file():
        # A parent directory may contain only independent variant builds.
        if all(p.is_dir() and (p / MARKER).is_file() for p in output.iterdir()):
            return
        raise ValueError(f"Not a generator-owned build directory: {output}")
    info = json.loads(marker.read_text())
    if not isinstance(info.get("identity"), dict) or not isinstance(info.get("sources"), list):
        raise ValueError(f"Invalid build marker: {marker}")
    for key in ("layout_dir", "schematic_dir"):
        validate_output(output, Path(info["identity"][key]))
    for name in MANAGED_DIRS:
        path = output / name
        if path.is_symlink():
            path.unlink()
        elif path.exists():
            shutil.rmtree(path)
    for name in MANAGED_FILES:
        (output / name).unlink(missing_ok=True)
    if not any(output.iterdir()):
        output.rmdir()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        clean(args.output)
    except (ValueError, KeyError, OSError) as exc:
        parser.exit(1, f"clean failed: {exc}\n")
