"""Resolve a compact sensor specification and its physical IP family."""
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
import re
import yaml

ROOT = Path(__file__).resolve().parents[2]


def read_yaml(path):
    with Path(path).open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a YAML mapping")
    return data


def keys(data, allowed, where):
    extra = set(data) - set(allowed.split())
    if extra:
        raise ValueError(f"{where}: unknown keys {sorted(extra)}")


def integer(v, name):
    if type(v) is not int or v <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return v


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
        raise ValueError(f"Invalid identifier: {value!r}")
    return value


def nm(value):
    result = Decimal(str(value)) * 1000
    if not result.is_finite() or result != result.to_integral_value():
        raise ValueError(f"{value} um is not an integer number of nanometres")
    return int(result)


@dataclass(frozen=True)
class Technology:
    name: str
    unit_nm: int
    layers: dict
    pdk: str
    magicrc: str
    netgen_setup: str

    def units(self, value):
        q, r = divmod(value, self.unit_nm)
        if r:
            raise ValueError(f"{value} nm is off the {self.unit_nm} nm Magic grid")
        return q


@dataclass(frozen=True)
class Access:
    layer: str
    rect: tuple


@dataclass(frozen=True)
class Cell:
    name: str
    size: tuple
    access: dict
    pins: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Config:
    name: str
    technology: Technology
    family: str
    architecture: str
    rows: int
    columns: int
    outputs: int
    rotation: int
    pitch: tuple
    cells: dict
    supplies: dict
    liberty: dict
    layout_dir: Path
    schematic_dir: Path

    @property
    def segment_columns(self):
        return self.columns // self.outputs


@dataclass(frozen=True)
class FamilySelection:
    technology: Technology
    family: str
    layout_dir: Path
    schematic_dir: Path


def load_family(technology, family, technology_root=None):
    """Resolve source IP and PDK without requiring a sensor configuration."""
    root = Path(technology_root or ROOT / "technologies").resolve()
    for value in (technology, family):
        identifier(value)
    t = read_yaml(root / technology / "technology.yaml")
    fpath = root / technology / family / "family.yaml"
    f = read_yaml(fpath)
    pdk = identifier(t.get("pdk", technology))
    tech = Technology(identifier(t["magic"]["name"]), nm(t["magic"]["unit_um"]), t["layers"],
                      pdk, t["magic"].get("rcfile", f"{pdk}/libs.tech/magic/{pdk}.magicrc"),
                      t.get("netgen_setup", f"{pdk}/libs.tech/netgen/{pdk}_setup.tcl"))
    if tech.unit_nm <= 0:
        raise ValueError("Magic coordinate unit must be positive")
    layout_dir = (fpath.parent / f.get("layout_dir", "mag")).resolve()
    schematic_dir = (fpath.parent / f.get("schematic_dir", "xschem")).resolve()
    return FamilySelection(tech, family, layout_dir, schematic_dir), f


def load_config(path, technology_root=None):
    raw = read_yaml(path)
    legacy = "array" not in raw
    if legacy:
        keys(raw, "pitch scale outputs columns rows rotate pixel bottom right column_switch sigproc current_source frame", "legacy config")
        technology, family = "gf180mcuD", "nd2ps_15um"
        rows = integer(raw["rows"], "rows")
        outputs = integer(raw["outputs"], "outputs")
        columns = integer(raw["columns"], "columns") * outputs
        rotation = raw.get("rotate", 0)
        name = "ip_pixel_array"
    else:
        keys(raw, "name technology family array layout", "config")
        technology, family = raw["technology"], raw["family"]
        a = raw["array"]
        keys(a, "rows columns outputs", "array")
        rows, columns, outputs = (integer(a[k], k) for k in ("rows", "columns", "outputs"))
        layout = raw.get("layout", {})
        keys(layout, "rotation", "layout")
        rotation = layout.get("rotation", 0)
        name = identifier(raw.get("name", "ip_pixel_array"))
    if columns % outputs:
        raise ValueError("Total columns must be divisible by outputs")
    if type(rotation) is not int or rotation % 90:
        raise ValueError("Rotation must be a multiple of 90 degrees")
    selection, f = load_family(technology, family, technology_root)
    tech = selection.technology
    pitch = tuple(map(nm, f["pitch_um"]))
    if len(pitch) != 2 or min(pitch) <= 0:
        raise ValueError("Pitch must contain two positive dimensions")
    cells = {}
    for role, definition in f["cells"].items():
        size = tuple(map(nm, definition["size_um"]))
        if len(size) != 2 or min(size) <= 0:
            raise ValueError(f"{role}: invalid footprint")
        accesses = {}
        for port, a in definition.get("access", {}).items():
            rect = tuple(map(nm, a["rect_um"]))
            if len(rect) != 4 or not (0 <= rect[0] < rect[2] <= size[0] and 0 <= rect[1] < rect[3] <= size[1]):
                raise ValueError(f"{role}.{port}: access window outside footprint")
            accesses[port] = Access(tech.layers[a["layer"]], rect)
        for value in (*size, *(v for a in accesses.values() for v in a.rect)):
            tech.units(value)
        cells[role] = Cell(identifier(definition["name"]), size, accesses,
                           {identifier(k): identifier(v) for k,v in definition.get("pins", {}).items()})

    if legacy:
        for key, actual in (("pitch", pitch[0]), ("scale", tech.unit_nm)):
            if nm(raw[key]) != actual:
                raise ValueError(f"Legacy {key} differs from supported family; define a new IP family")
        overrides = {"pixel": raw["pixel"]["ip"], "dummy": raw["pixel"]["ip_dummy"],
                     "bottom": raw["bottom"]["ip"], "right": raw["right"]["ip"],
                     "column_switch": raw["column_switch"]["ip"],
                     "column_switch_first": raw["column_switch"]["ip_first"],
                     "sigproc": raw["sigproc"]["ip"], "current_source": raw["current_source"]["ip"],
                     "top": raw.get("frame", {}).get("top", {}).get("ip", cells["top"].name)}
        for role, cell_name in overrides.items():
            c = cells[role]
            cells[role] = Cell(identifier(cell_name), c.size, c.access, c.pins)
        for role, dim, axis in (("bottom", "height", 1), ("right", "width", 0), ("column_switch", "height", 1)):
            if nm(raw[role][dim]) != cells[role].size[axis]:
                raise ValueError(f"Legacy {role}.{dim} differs from family footprint")
    for value in pitch:
        tech.units(value)
    layout_dir = selection.layout_dir
    schematic_dir = selection.schematic_dir
    if name in {c.name for c in cells.values()}:
        raise ValueError("Macro name collides with an IP cell")
    for c in cells.values():
        mag = layout_dir / (c.name + ".mag")
        if not mag.is_file():
            raise ValueError(f"Missing layout cell: {mag}")
        with mag.open() as stream:
            header = [stream.readline().strip(), stream.readline().strip()]
        if header != ["magic", f"tech {tech.name}"]:
            raise ValueError(f"{mag}: incompatible Magic technology")
    return Config(name, tech, family, f["architecture"], rows, columns, outputs,
                  rotation % 360, pitch, cells, f["supplies"], f["liberty"],
                  layout_dir, schematic_dir)
