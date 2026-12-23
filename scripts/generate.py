#!/usr/bin/env python3
"""Generate all views from one validated sensor specification."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import yaml

from generator.config import ROOT, identifier, load_config, load_family, read_yaml
from generator.nd2ps import compile_sensor
from generator.backends import magic, verilog, liberty
from generator.output import MARKER, MANAGED_DIRS, MANAGED_FILES, validate_output


def write_if_changed(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = content.encode() if isinstance(content, str) else content
    if not path.exists() or path.read_bytes() != data:
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_bytes(data)
        tmp.replace(path)


def stage(c, output):
    output = validate_output(output, c.layout_dir, c.schematic_dir)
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
    marker = output / MARKER
    identity = {"technology": c.technology.name, "family": c.family,
                "name": macro_name, "layout_dir": str(c.layout_dir), "schematic_dir": str(c.schematic_dir)}
    if marker.exists():
        previous = json.loads(marker.read_text())
        previous_identity = previous["identity"]
        if macro_name is None:
            # Leaf-only builds do not know the macro name; retain an existing one.
            identity["name"] = previous_identity["name"]
        elif previous_identity["name"] is None:
            # A leaf-only directory can subsequently host the configured macro.
            previous_identity["name"] = macro_name
        if previous_identity != identity or set(previous["sources"]) != set(map(str,sources)):
            raise ValueError("Staged family or source set changed; use a fresh build directory")
    elif output.exists():
        # A default build/ may also contain isolated build/<variant>/ directories.
        for child in output.iterdir():
            if (child.name in (*MANAGED_DIRS, *MANAGED_FILES)
                    or not child.is_dir() or not (child / MARKER).is_file()):
                raise ValueError("Output must be empty, previously staged, or contain only variant builds")
    for name in (*MANAGED_DIRS, *MANAGED_FILES):
        if (output / name).is_symlink():
            raise ValueError(f"Managed build path is a symlink: {output / name}")
    for rel,src in sources.items():
        dest = output / rel
        if not dest.resolve().is_relative_to(output) or dest.is_symlink():
            raise ValueError(f"Staged file escapes output directory: {dest}")
        if not dest.exists() or dest.read_bytes() != src.read_bytes():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            shutil.copymode(src, dest)
    write_if_changed(marker, json.dumps({"identity":identity, "sources":sorted(map(str,sources))}, indent=2)+"\n")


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
    if directory.is_symlink() or not directory.resolve().is_relative_to(output):
        raise ValueError(f"Staged LVS directory escapes output: {directory}")
    directory.mkdir(exist_ok=True)
    for dest in directory.glob("*.lvs.spice"):
        if dest.name not in sources:
            dest.unlink()
    for name, src in sources.items():
        dest = directory / name
        if dest.is_symlink() or not src.stat().st_size:
            raise ValueError(f"Invalid staged LVS reference: {src}")
        write_if_changed(dest, src.read_bytes())


def generate(c, macro, output, views):
    stage(c, output)
    paths = {
        "mag": (f"mag/{c.name}.mag", lambda: magic(macro)),
        "v": (f"src/{c.name}.v", lambda: verilog(macro)),
        "nl": (f"src/{c.name}.nl.v", lambda: verilog(macro, True)),
        "lib": (f"lib/{c.name}.lib", lambda: liberty(macro)),
    }
    for view in views:
        path,render = paths[view]
        destination = output/path
        if not destination.resolve().is_relative_to(output) or destination.is_symlink():
            raise ValueError(f"Generated file escapes output directory: {destination}")
        write_if_changed(destination, render())
    resolved = {"name":c.name,"technology":c.technology.name,"family":c.family,
                "array":{"rows":c.rows,"columns":c.columns,"outputs":c.outputs},
                "layout":{"rotation":c.rotation,"row_select_side":c.row_select_side}}
    if set(views) != set(paths):
        (output/"manifest.json").unlink(missing_ok=True)
    if set(views) == set(paths):
        write_if_changed(output/"config.resolved.yaml", yaml.safe_dump(resolved, sort_keys=False))
        files = {path: hashlib.sha256((output/path).read_bytes()).hexdigest()
                 for path,_ in paths.values() if (output/path).exists()}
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
    parser.add_argument("--family-target", choices=["lvs-netlists", "parax", "verify", "verify-plan", "sim-netlist", "clean-family"])
    args = parser.parse_args(argv)
    try:
        if args.family_target:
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
            target = {"lvs-netlists": "lvs", "clean-family": "clean"}.get(args.family_target, args.family_target)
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
        if leaf and not (c.layout_dir / f"{project}.mag").is_file():
            raise ValueError(f"No layout cell {project!r} in {c.layout_dir}")
        output = args.output.resolve()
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
                    output = validate_output(output, c.layout_dir, c.schematic_dir)
                    generate(c,compile_sensor(c),output,args.views)
                    directory = output / "mag"
                if not (directory / ".magicrc").is_file():
                    raise ValueError(f"Missing family Magic startup file: {directory / '.magicrc'}")
                subprocess.run(["magic","-d","CAIRO","-rcfile",".magicrc",f"{project}.mag"],
                               cwd=directory,env=env,check=True)
            else:
                output = validate_output(output, c.layout_dir, c.schematic_dir)
                marker = output / MARKER
                if not marker.is_file():
                    raise ValueError("Prepare the build before invoking EDA")
                if not (output / "mag" / f"{project}.mag").is_file():
                    raise ValueError(f"Layout {project!r} is not staged; prepare the build first")
                if args.eda == "lvs":
                    stage_lvs(c, output, env)
                subprocess.run([os.environ.get("MAKE","make"),"-C",str(output/"mag"),
                                f"PROJECT_NAME={project}",args.eda],env=env,check=True)
        elif leaf:
            stage(c,output)
        else:
            generate(c,compile_sensor(c),output,args.views)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1,f"generation failed: {exc}\n")


if __name__ == "__main__":
    main()
