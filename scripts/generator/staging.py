"""Build identity and source staging for Magic and Netgen."""
import json
from pathlib import Path
import shutil
import sys

EDA = Path(__file__).resolve().parents[1] / "eda"


def write_if_changed(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = content.encode() if isinstance(content, str) else content
    if not path.exists() or path.read_bytes() != data:
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_bytes(data)
        tmp.replace(path)


def check_build(c, project, leaf, output):
    """Partial generation has no manifest. Keep its identity separately."""
    stamp = output / ".generator-stage.json"
    identity = dict(family_dir=str(c.family_dir), pdk=c.technology.pdk, name=project, leaf=leaf)
    if not leaf:
        identity.update(topology=c.topology, rows=c.rows, columns=c.columns, outputs=c.outputs,
                        rotation=c.rotation, row_select_side=c.row_select_side)
    managed = [output / name for name in
               "mag src lib lvs gds lef rnm xschem manifest.json config.resolved.yaml".split()]
    if stamp.is_symlink() or any(path.is_symlink() for path in managed):
        raise ValueError("Use a dedicated BUILD_DIR without linked outputs")
    if stamp.exists():
        if json.loads(stamp.read_text()) != identity:
            raise ValueError(f"{output} belongs to another configuration. Use a fresh BUILD_DIR")
    elif any(path.exists() for path in managed):
        raise ValueError(f"Unidentified artifacts in {output}. Use a fresh BUILD_DIR")
    else:
        write_if_changed(stamp, json.dumps(identity, sort_keys=True) + "\n")


def stage(c, output):
    macro_name = getattr(c, "name", None)
    # Stage only source files required by the existing Magic/Netgen flow.
    sources = {}
    for src in c.layout_dir.glob("*.mag"):
        if macro_name and src.name == macro_name + ".mag":
            raise ValueError(f"Macro name collides with source layout: {src}")
        sources[Path("mag") / src.name] = src
    for src in (c.layout_dir / "cells").rglob("*.mag"):
        sources[Path("mag") / src.relative_to(c.layout_dir)] = src
    for src in (EDA / "magic/tcl").glob("*"):
        if src.is_file():
            sources[Path("mag/tcl") / src.name] = src
    sources[Path("mag/Makefile")] = EDA / "magic/Makefile"
    sources[Path("mag/.magicrc")] = c.layout_dir / ".magicrc"
    for dest in (output / "mag").rglob("*.mag"):
        if dest.relative_to(output) not in sources and dest != output / "mag" / f"{macro_name}.mag":
            raise ValueError(f"Unexpected layout {dest}. Use a fresh BUILD_DIR")

    for rel, src in sources.items():
        dest = output / rel
        if not dest.exists() or dest.read_bytes() != src.read_bytes():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            shutil.copymode(src, dest)


def stage_lvs(family, output):
    sources = {p.name: p for p in (family / "lvs").glob("*.lvs.spice")}
    if not sources:
        raise ValueError(f"No schematic LVS netlists generated in {family / 'lvs'}")
    directory = output / "lvs"
    directory.mkdir(exist_ok=True)
    for dest in directory.glob("*.lvs.spice"):
        if dest.name not in sources:
            raise ValueError(f"Unexpected LVS source {dest}. Use a fresh BUILD_DIR")
    for name, src in sources.items():
        write_if_changed(directory / name, src.read_bytes())


if __name__ == "__main__":
    try:
        stage_lvs(Path(sys.argv[1]), Path(sys.argv[2]))
    except (OSError, ValueError) as exc:
        sys.exit(f"LVS staging failed: {exc}")
