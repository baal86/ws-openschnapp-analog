"""GF180MCU D model registry and deterministic verification matrix."""
import os
from pathlib import Path
import re
import sys
import tomllib

# (MOS, resistor, MIM, global, local). Keep the historical zero-switch
# statistical baseline distinct from the foundry deterministic typical deck.
DECKS = {
    "nom": ("statistical", "statistical", "typical", 0, 0),
    "process": ("statistical", "statistical", "typical", 1, 0),
    "mismatch": ("statistical", "statistical", "typical", 0, 1),
    "statistical": ("statistical", "statistical", "typical", 1, 1),
    "tt": ("typical", "typical", "typical", 0, 0),
    "ff": ("ff", "typical", "typical", 0, 0),
    "ss": ("ss", "typical", "typical", 0, 0),
    "fs": ("fs", "typical", "typical", 0, 0),
    "sf": ("sf", "typical", "typical", 0, 0),
    "rmin": ("typical", "ff", "typical", 0, 0),
    "rmax": ("typical", "ss", "typical", 0, 0),
    "cmin": ("typical", "typical", "ff", 0, 0),
    "cmax": ("typical", "typical", "ss", 0, 0),
}


def check_corners(spec, text, *, suffix="", **probe):
    """Separate single-factor model changes from combined operating stress."""
    spec.check(id="MODELS" + suffix, text=text + " across MOS and passive models",
               corners=["tt", "ff", "ss", "fs", "sf", "rmin", "rmax", "cmin", "cmax"],
               informative=True, **probe)
    spec.check(id="PVT" + suffix, text=text + " across supply and temperature",
               corners=["tt", "ff", "ss"],
               over={"vdd": [3.0, 3.6], "temperature": [-20, 85]},
               informative=True, **probe)


def generate(model, sim):
    # Averif e90bd77 requires a local [corners.files] table per project.
    files = {key: f"../../../models/{key}.cir" for key in DECKS}
    for path in sim.glob("*/project.toml"):
        corners = tomllib.loads(path.read_text())["corners"]
        if corners != {"default": ["nom"], "files": files}:
            raise ValueError(f"Check corner registry in {path}")
    sections = set(re.findall(r"(?im)^\.lib\s+(\w+)[ \t]*$", model.read_text()))
    template = Path("models.cir.in").read_text()
    for key, (mos, res, mim, glob, local) in DECKS.items():
        body = template.format(model=model.resolve(), mos=mos, res=res, mim=mim,
                               glob=glob, local=local)
        missing = {line.split()[-1] for line in body.splitlines()
                   if line.startswith(".lib ")} - sections
        if missing:
            raise ValueError(f"{key}: missing GF180 sections {missing}")
        path = Path(key + ".cir")
        if not path.exists() or path.read_text() != body:
            tmp = path.with_suffix(f".{os.getpid()}.tmp")
            tmp.write_text(body)
            tmp.replace(path)


if __name__ == "__main__":
    generate(Path(sys.argv[1]), Path(sys.argv[2]))
