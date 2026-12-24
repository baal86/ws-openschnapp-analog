#!/usr/bin/env python3
"""Generate all views from one validated sensor specification."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import yaml

from generator.config import ROOT, identifier, load_config, load_family, read_yaml
from generator import generic_column, generic_column_nobuffer
from generator.backends import magic, verilog, liberty

TOPOLOGIES = {
    "generic-column": generic_column,
    "generic-column-nobuffer": generic_column_nobuffer,
}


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
    for src in (ROOT / "scripts/magic/tcl").glob("*"):
        if src.is_file():
            sources[Path("mag/tcl") / src.name] = src
    sources[Path("mag/Makefile")] = ROOT / "scripts/magic/Makefile"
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


def family_make(c, target, env=None, project=None):
    """Run the selected family's shared leaf-IP rules."""
    env = dict(os.environ if env is None else env)
    if env.get("PDK") and env["PDK"] != c.technology.pdk:
        raise ValueError("PDK environment disagrees with selected technology")
    env["PDK"] = c.technology.pdk
    if env.get("PDK_ROOT"):
        env["PDK_ROOT"] = str(Path(env["PDK_ROOT"]).resolve())
        env["ARRAY_MAGICRC"] = str(Path(env["PDK_ROOT"]) / c.technology.magicrc)
    command = [os.environ.get("MAKE", "make"), "-C", str(c.family_dir),
               f"PDK={c.technology.pdk}", f"SCHEMATIC_DIR={c.schematic_dir}",
               f"LAYOUT_DIR={c.layout_dir}"]
    if env.get("PDK_ROOT"):
        command.append(f"PDK_ROOT={env['PDK_ROOT']}")
    if project:
        command.append(f"PROJECT_NAME={project}")
    subprocess.run([*command, target], env=env, check=True)


def stage_lvs(c, output, env):
    """Regenerate reference netlists before staging them for Netgen."""
    family_make(c, "lvs", env)
    sources = {p.name: p for p in (c.family_dir / "lvs").glob("*.lvs.spice")}
    if not sources:
        raise ValueError(f"No schematic LVS netlists generated in {c.family_dir / 'lvs'}")
    directory = output / "lvs"
    directory.mkdir(exist_ok=True)
    for dest in directory.glob("*.lvs.spice"):
        if dest.name not in sources:
            raise ValueError(f"Unexpected LVS source {dest}. Use a fresh BUILD_DIR")
    for name, src in sources.items():
        write_if_changed(directory / name, src.read_bytes())


def generate(c, topology, output, views):
    macro = topology.compile_sensor(c)
    models = dict(topology.rnm(macro))
    if not models and any((output / "rnm").glob("*.sv")):
        raise ValueError("Stale RNM without calibration. Use a fresh BUILD_DIR")
    stage(c, output)
    paths = {
        "mag": (f"mag/{c.name}.mag", lambda: magic(macro)),
        "v": (f"src/{c.name}.v", lambda: verilog(macro)),
        "nl": (f"src/{c.name}.nl.v", lambda: verilog(macro, topology)),
        "lib": (f"lib/{c.name}.lib", lambda: liberty(macro)),
    }
    generated = []
    for view in views:
        path, render = paths[view]
        write_if_changed(output / path, render())
        generated.append(path)
    resolved = {"name":c.name,"technology":c.family_dir.parent.name,"family":c.family,"topology":c.topology,
                "array":{"rows":c.rows,"columns":c.columns,"outputs":c.outputs},
                "layout":{"rotation":c.rotation,"row_select_side":c.row_select_side}}
    if set(views) != set(paths):
        (output/"manifest.json").unlink(missing_ok=True)
    else:
        for path, source in models.items():
            write_if_changed(output / path, source)
            generated.append(path)
        write_if_changed(output/"config.resolved.yaml", yaml.safe_dump(resolved, sort_keys=False))
        files = {path: hashlib.sha256((output/path).read_bytes()).hexdigest()
                 for path in generated}
        write_if_changed(output/"manifest.json", json.dumps({"config":resolved,"pitch_nm":c.pitch,
                         "unrotated_bbox_nm":macro.bbox,"files":files,
                         "cell_footprints_nm":{r:cell.size for r,cell in c.cells.items()},
                         "magic_unit_nm":c.technology.unit_nm},indent=2)+"\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config.yaml"))
    parser.add_argument("--output", type=Path, default=ROOT / "build")
    parser.add_argument("--technology-root", type=Path)
    parser.add_argument("--views", nargs="+", choices=["mag","v","nl","lib"], default=["mag","v","nl","lib"])
    parser.add_argument("--project-name", help="Select a family layout cell instead of generating the array")
    parser.add_argument("--technology", help="Select a technology directly for leaf-cell work")
    parser.add_argument("--family", help="Select an IP family directly for leaf-cell work")
    parser.add_argument("--eda", choices=["gds","lvs","gdslvs","drc","magic","klayout_drc","gds2png"])
    parser.add_argument("--family-target", choices=["lvs-netlists", "parax", "rnm-calibrate", "verify", "verify-plan", "verify-view", "sim-netlist", "clean-family"])
    args = parser.parse_args(argv)
    try:
        if args.family_target:
            target = {"lvs-netlists": "lvs", "clean-family": "clean"}.get(args.family_target, args.family_target)
            if args.technology or args.family:
                if not (args.technology and args.family):
                    raise ValueError("Select both --technology and --family")
                c, _ = load_family(args.technology, args.family, args.technology_root)
            elif args.config.is_file() or args.config != Path("config.yaml"):
                config = read_yaml(args.config)
                c, _ = load_family(config["technology"], config["family"], args.technology_root)
            else:
                # Preserve the existing standalone verification defaults.
                c, _ = load_family("gf180mcuD", "nd2ps_15um", args.technology_root)
            family_make(c, target, project=identifier(args.project_name) if args.project_name else None)
            return
        direct = bool(args.technology or args.family)
        if direct:
            if not (args.technology and args.family and args.project_name):
                raise ValueError("Direct family selection requires --technology, --family and --project-name")
            c, _ = load_family(args.technology,args.family,args.technology_root)
            project = identifier(args.project_name)
            leaf = True
        else:
            c = load_config(args.config,args.technology_root)
            project = identifier(args.project_name) if args.project_name else c.name
            leaf = project != c.name
        if not leaf:
            if not isinstance(c.topology, str) or c.topology not in TOPOLOGIES:
                raise ValueError(f"Unknown topology {c.topology!r}. Choose from {', '.join(TOPOLOGIES)}")
            topology = TOPOLOGIES[c.topology]
        if leaf and not (c.layout_dir / f"{project}.mag").is_file():
            raise ValueError(f"No layout cell {project!r} in {c.layout_dir}")
        output = args.output.resolve()
        if not (leaf and args.eda == "magic"):
            check_build(c, project, leaf, output)
        if args.eda:
            env = dict(os.environ)
            if env.get("PDK") and env["PDK"] != c.technology.pdk:
                raise ValueError("PDK environment disagrees with selected technology")
            env["PDK"] = c.technology.pdk
            if not env.get("PDK_ROOT"):
                raise ValueError("Set PDK_ROOT to the installed PDK root")
            env["PDK_ROOT"] = str(Path(env["PDK_ROOT"]).resolve())
            if not Path(env["PDK_ROOT"]).is_dir():
                raise ValueError(f"PDK_ROOT is not a directory: {env['PDK_ROOT']}")
            env["ARRAY_MAGICRC"] = str(Path(env["PDK_ROOT"]) / c.technology.magicrc)
            env["ARRAY_NETGEN_SETUP"] = str(Path(env["PDK_ROOT"]) / c.technology.netgen_setup)
            if args.eda in ("klayout_drc", "gds2png"):
                key, path = (("ARRAY_KLAYOUT_DRC", c.technology.klayout_drc)
                             if args.eda == "klayout_drc" else
                             ("ARRAY_KLAYOUT_LAYER_PROPS", c.technology.klayout_layer_props))
                if not path:
                    raise ValueError(f"Technology does not define the KLayout asset for {args.eda}")
                asset = Path(env["PDK_ROOT"]) / path
                if not asset.is_file():
                    raise ValueError(f"Missing KLayout asset: {asset}")
                env[key] = str(asset)
                if not shutil.which("klayout"):
                    raise ValueError("KLayout is not installed")
            if not shutil.which("magic"):
                raise ValueError("Magic is not installed; enter the wafer.space Nix shell")
            if args.eda in ("lvs","gdslvs") and not shutil.which("netgen"):
                raise ValueError("Netgen is not installed; enter the wafer.space Nix shell")
            if not Path(env["ARRAY_MAGICRC"]).is_file():
                raise ValueError(f"Missing PDK Magic startup: {env['ARRAY_MAGICRC']}")
            if args.eda in ("lvs","gdslvs") and not Path(env["ARRAY_NETGEN_SETUP"]).is_file():
                raise ValueError(f"Missing PDK Netgen setup: {env['ARRAY_NETGEN_SETUP']}")
            if args.eda == "magic":
                if leaf:
                    # Edit the authoritative source cell, never a staged copy.
                    directory = c.layout_dir
                else:
                    # The array is generated IP; open its build copy.
                    generate(c, topology, output, args.views)
                    directory = output / "mag"
                if not (directory / ".magicrc").is_file():
                    raise ValueError(f"Missing family Magic startup file: {directory / '.magicrc'}")
                subprocess.run(["magic","-d","CAIRO","-rcfile",".magicrc",f"{project}.mag"],
                               cwd=directory,env=env,check=True)
            else:
                if not (output / "mag" / f"{project}.mag").is_file():
                    raise ValueError(f"Layout {project!r} is not staged; prepare the build first")
                if args.eda == "lvs":
                    stage_lvs(c, output, env)
                subprocess.run([os.environ.get("MAKE","make"),"-C",str(output/"mag"),
                                f"PROJECT_NAME={project}",args.eda],env=env,check=True)
        elif leaf:
            if "mag" not in args.views:
                raise ValueError("Verilog and Liberty generation are only supported for the array macro")
            stage(c,output)
        else:
            generate(c, topology, output, args.views)
    except (ValueError, KeyError, OSError, yaml.YAMLError, subprocess.CalledProcessError) as exc:
        parser.exit(1,f"generation failed: {exc}\n")


if __name__ == "__main__":
    main()
