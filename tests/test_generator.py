import hashlib
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from generator.config import load_config, Technology, Cell, Access
from generator.nd2ps import compile_sensor, connections
from generator.backends import magic, verilog, liberty
from generate import generate
from clean_build import clean


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        self.c = load_config(ROOT/"config.example.yaml")

    def test_baseline(self):
        macro = compile_sensor(self.c)
        # Golden hashes from original d19a7fa scripts, not the refactor.
        self.assertEqual(hashlib.sha256(magic(macro).encode()).hexdigest(),
                         "553b4c754e27d9859753d5d8f97456d59ef7f2225212fc8181142b24a4af67c0")
        self.assertEqual(hashlib.sha256(verilog(macro).encode()).hexdigest(),
                         "046c42460ae3fa10c86e965d1d5eb8858555653c00512ee437b19f91a7298013")
        normalized = re.sub(r"\s+","",re.sub(r"//[^\n]*","",verilog(macro,True)))
        self.assertEqual(hashlib.sha256(normalized.encode()).hexdigest(),
                         "1b3da6bfbb93b8d2b310a5040adb09e9da52e8fd6efacf7f285378a91e28ec32")

    def test_legacy_config(self):
        old = load_config(ROOT/"config.legacy.example.yaml")
        self.assertEqual(self.c,old)

    def test_rotations(self):
        for rotation in (0,90,180,270):
            with self.subTest(rotation=rotation):
                m = compile_sensor(replace(self.c,rotation=rotation))
                text = magic(m)
                x1,y1,x2,y2 = m.bbox
                w,h = (x2-x1)//50,(y2-y1)//50
                if rotation in (90,270):
                    w,h = h,w
                self.assertIn(f"string FIXED_BBOX 0 0 {w} {h}",text)
                self.assertEqual(text.count("flabel "),self.c.columns*2+self.c.rows+2*self.c.outputs+4)

    def test_minimum_and_filler(self):
        for cols in (13,14,24,64):
            m = compile_sensor(replace(self.c, columns=cols,outputs=1,rows=1))
            self.assertEqual(sum(p.nx for p in m.placements if p.name.startswith("frame_top_array")),cols-13)
            self.assertEqual(len(list(connections(m.config))),cols*2+3)
        with self.assertRaises(ValueError):
            compile_sensor(replace(self.c,columns=12,outputs=1))

    def test_dimensions_and_ports(self):
        for rows,columns,outputs in ((1,13,1),(32,64,2),(96,192,4)):
            c = replace(self.c,rows=rows,columns=columns,outputs=outputs)
            m = compile_sensor(c)
            self.assertEqual(set(m.pins),{name for _,name in m.port_bits()})
            netlist = verilog(m,True)
            self.assertEqual(len(list(connections(c))),rows*columns+columns+3*outputs)
            for p in m.ports:
                if p.bus_type:
                    self.assertIn(f"[{p.width-1}:0] {p.name}",netlist)
            self.assertIn(f"bit_width : {rows}",liberty(m))

    def test_grid(self):
        self.assertEqual(self.c.technology.units(15000),300)
        with self.assertRaises(ValueError):
            self.c.technology.units(15001)

    def test_synthetic_rectangular_family(self):
        # Geometry-only model test, not a physical technology port.
        # Double horizontal footprints and windows; use another Magic unit.
        cells={}
        for k,cell in self.c.cells.items():
            access={name:Access(a.layer,(a.rect[0]*2,a.rect[1],a.rect[2]*2,a.rect[3]))
                    for name,a in cell.access.items()}
            cells[k]=Cell(cell.name,(cell.size[0]*2,cell.size[1]),access)
        c=replace(self.c,cells=cells,pitch=(30000,15000),
                  technology=replace(self.c.technology,name="testtech",unit_nm=25))
        m=compile_sensor(c)
        self.assertIn("tech testtech",magic(m))
        self.assertEqual(m.bbox[2],self.c.columns*30000+10000)

    def test_config_validation(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"config.yaml"
            data=yaml.safe_load((ROOT/"config.example.yaml").read_text())
            data["array"]["columns"]=47
            p.write_text(yaml.safe_dump(data))
            with self.assertRaisesRegex(ValueError,"divisible"):
                load_config(p)
            data["array"]["columns"]=48
            data["layout"]["rotation"]=45
            p.write_text(yaml.safe_dump(data))
            with self.assertRaisesRegex(ValueError,"rotation|Rotation"):
                load_config(p)

    def test_isolated_build_and_idempotence(self):
        with tempfile.TemporaryDirectory() as d:
            output=pathlib.Path(d)/"build"
            m=compile_sensor(self.c)
            generate(self.c,m,output,["mag","v","nl","lib"])
            self.assertTrue((output/"mag/cells").is_dir())
            self.assertTrue((output/"xschem/lvs/ip_sigproc.lvs.spice").is_file())
            path=output/"mag/ip_pixel_array.mag"
            mtime=path.stat().st_mtime_ns
            generate(self.c,m,output,["mag","v","nl","lib"])
            self.assertEqual(mtime,path.stat().st_mtime_ns)
            self.assertTrue((output/"manifest.json").is_file())

    def test_family_sources_and_staged_tooling(self):
        family = ROOT / "technologies/gf180mcuD/nd2ps_15um"
        self.assertEqual(self.c.layout_dir, family/"mag")
        self.assertEqual(self.c.schematic_dir, family/"xschem")
        with tempfile.TemporaryDirectory() as d:
            output = pathlib.Path(d)/"build"
            generate(self.c,compile_sensor(self.c),output,["mag","v","nl","lib"])
            for rel,source in (
                ("mag/.magicrc",family/"mag/.magicrc"),
                ("mag/Makefile",ROOT/"scripts/magic/Makefile"),
                ("mag/tcl/lvs_netgen.tcl",ROOT/"scripts/magic/tcl/lvs_netgen.tcl"),
                ("mag/ip_pixel_nd2ps.mag",family/"mag/ip_pixel_nd2ps.mag"),
                ("xschem/lvs/ip_sigproc.lvs.spice",family/"xschem/lvs/ip_sigproc.lvs.spice"),
            ):
                self.assertEqual((output/rel).read_bytes(),source.read_bytes())

    def test_clean_preserves_variants_and_sources(self):
        with tempfile.TemporaryDirectory() as d:
            build = pathlib.Path(d)/"build"
            variant = build/"other"
            macro=compile_sensor(self.c)
            # Either variant or default build can be generated first.
            generate(self.c,macro,variant,["mag","v","nl","lib"])
            generate(self.c,macro,build,["mag","v","nl","lib"])
            clean(build)
            self.assertFalse((build/"mag").exists())
            self.assertTrue((variant/"mag/ip_pixel_array.mag").is_file())
            self.assertTrue((self.c.layout_dir/"ip_pixel_nd2ps.mag").is_file())
            clean(variant)
            self.assertFalse(variant.exists())

    def test_protect_source_and_unmanaged_output(self):
        macro=compile_sensor(self.c)
        with self.assertRaisesRegex(ValueError,"overlaps"):
            generate(self.c,macro,self.c.layout_dir,["mag"])
        with self.assertRaisesRegex(ValueError,"overlaps"):
            clean(self.c.layout_dir)
        with tempfile.TemporaryDirectory() as d:
            output=pathlib.Path(d)
            (output/"keep.txt").write_text("do not remove")
            with self.assertRaisesRegex(ValueError,"generator-owned"):
                clean(output)
            self.assertTrue((output/"keep.txt").exists())


if __name__ == "__main__":
    unittest.main()
