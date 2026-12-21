import argparse
from pathlib import Path
from generator.config import ROOT, load_config

parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, required=True)
parser.add_argument("--config", type=Path, required=True)
parser.add_argument("--technology-root", type=Path)
args = parser.parse_args()
c = load_config(args.config,args.technology_root)
out = args.output.resolve()
for rel in [f"mag/{c.name}.mag", f"src/{c.name}.v", f"src/{c.name}.nl.v",
            f"lib/{c.name}.lib", f"gds/{c.name}.gds", f"lef/{c.name}.lef",
            *[f"mag/{c.name}{suffix}" for suffix in (".lvs.spice",".lvs.report",".fb.txt",".gds.lvs.spice",".gds.lvs.report",".gds.fb.txt")]]:
    (out/rel).unlink(missing_ok=True)
if out != ROOT:
    (out/"manifest.json").unlink(missing_ok=True)
