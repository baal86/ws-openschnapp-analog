#!/usr/bin/env python3
"""Resolve a family or array and emit views or settings for Make."""
import argparse
import os
from pathlib import Path
import re

import yaml

from generator.config import ROOT, identifier, load_config, load_family, read_yaml
from generator.outputs import generate
from generator.staging import check_build, stage
from generator.topologies import TOPOLOGIES


def select(args):
    project = identifier(args.project_name) if args.project_name else None
    if args.technology or args.family:
        if not (args.technology and args.family):
            raise ValueError("Select both --technology and --family")
        if not project and args.settings != "family":
            raise ValueError("Direct family selection requires --project-name")
        c, _ = load_family(args.technology, args.family, args.technology_root)
    elif args.settings == "family":
        # Standalone verification needs only the family selectors.
        config = (read_yaml(args.config) if args.config.exists() or args.config != Path("config.yaml")
                  else {"technology": "gf180mcuD", "family": "nd2ps_15um"})
        c, _ = load_family(config["technology"], config["family"], args.technology_root)
    else:
        c = load_config(args.config, args.technology_root)
        project = project or c.name
    return c, project


def settings(c, project, *, staged=False):
    """Emit only literal assignments with fixed keys. Never execute config text."""
    tech = c.technology
    if os.getenv("PDK") and os.environ["PDK"] != tech.pdk:
        raise ValueError("PDK environment disagrees with selected technology")
    values = dict(STAGED="yes" if staged else "no", IP_DIR=c.family_dir,
                  IP_LAYOUT=c.layout_dir, IP_SCHEMATIC=c.schematic_dir,
                  CELL=project or "", PROCESS=tech.pdk, MAGIC_RC_PATH=tech.magicrc,
                  NETGEN_PATH=tech.netgen_setup, DRC_PATH=tech.klayout_drc or "")
    for key, value in values.items():
        if not re.fullmatch(r"[a-zA-Z0-9_./+ -]*", str(value)):
            raise ValueError(f"Unsupported character in {key}: {value!r}")
        print(f"override {key} := {value}")


def build(args):
    c, project = select(args)
    if args.settings == "family":
        return settings(c, project)

    leaf = project != getattr(c, "name", None)
    if leaf:
        if not (c.layout_dir / f"{project}.mag").is_file():
            raise ValueError(f"No layout cell {project!r} in {c.layout_dir}")
        if args.settings == "editor":
            return settings(c, project)
        if "mag" not in args.views:
            raise ValueError("Verilog and Liberty generation are only supported for the array macro")
    elif not isinstance(c.topology, str) or c.topology not in TOPOLOGIES:
        raise ValueError(f"Unknown topology {c.topology!r}. Choose from {', '.join(TOPOLOGIES)}")

    output = args.output.resolve()
    check_build(c, project, leaf, output)
    if leaf:
        stage(c, output)
    else:
        generate(c, TOPOLOGIES[c.topology], output, args.views)
    if args.settings:
        settings(c, project, staged=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config.yaml"))
    parser.add_argument("--output", type=Path, default=ROOT / "build")
    parser.add_argument("--technology-root", type=Path)
    views = ["mag", "v", "nl", "lib"]
    parser.add_argument("--views", nargs="+", choices=views, default=views)
    parser.add_argument("--project-name")
    parser.add_argument("--technology")
    parser.add_argument("--family")
    parser.add_argument("--settings", choices=["family", "layout", "editor"])
    args = parser.parse_args()
    try:
        build(args)
    except (ValueError, KeyError, OSError, yaml.YAMLError) as exc:
        parser.exit(1, f"generation failed: {exc}\n")


if __name__ == "__main__":
    main()
