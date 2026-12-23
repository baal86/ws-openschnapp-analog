"""Split the Xschem simulation deck without duplicating the DUT pin order."""
import re
import sys
from pathlib import Path

models, bench, dut = [], [], []
depth = 0
disabled = set()
deck = Path(sys.argv[1]).read_text()
deck, count = re.subn(r"(?ims)^[ \t]*\.control\b.*?^[ \t]*\.endc\b", "", deck)
if count != 1:
    raise SystemExit("Expected one ngspice control block")

for line in deck.splitlines():
    key = line.strip().lower().split()
    if not key or key[0].startswith("*"):
        continue
    op = key[0]
    if op == ".subckt":
        depth += 1
    if depth:
        dut.append(line)
        if op == ".ends":
            depth -= 1
    elif op in {".lib", ".param", ".include"}:
        match = re.match(r"(?i)\s*\.param\s+(sw_stat_global|sw_stat_mismatch)\s*=", line)
        if match:
            name = match[1].lower()
            disabled.add(name)
            line = f".param {name}=0"
        models.append(line)
    elif op not in {".end", ".save", ".probe", ".global"}:
        bench.append(line)
    elif op == ".global":
        models.append(line)

if depth or len(disabled) != 2 or not any(
    re.match(r"(?i)\s*\.subckt\s+ip_amplifier\b", line) for line in dut
):
    raise SystemExit("Check amplifier hierarchy and statistical switches")
if not {"v2", "v_dd", "x2"} <= {line.split()[0].lower() for line in bench}:
    raise SystemExit("Missing follower instance or stimulus")
for file, lines in [("amp.cir", dut), ("tb.cir", bench), ("nom.cir", models)]:
    Path(file).write_text("\n".join(lines) + "\n")
