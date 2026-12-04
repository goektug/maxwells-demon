"""Median time to run one step of 3D Equation Automata backwards, by lattice size, from every result file.
Original rule = equation-3D.py (B = 18, H = 3); Frustrated Ising = B = 12, H = 1; both p = 6/27, CaDiCaL.
Unsolved runs count at their time limit, so a median that includes them is a lower bound (marked >=)."""
import csv, glob, statistics
from collections import defaultdict
rows = defaultdict(list)            # (rule, cells, shape) -> [(status, seconds)]
def add(rule, cells, shape, st, s): rows[(rule, int(cells), shape)].append((st, float(s)))
for f in ("ea_scaling_A.csv", "ea_scaling_E.csv", "ea_scaling_F.csv"):
    for r in csv.DictReader(open(f)):
        if int(r["T"]) == 1 and int(r["d"]) == 3 and abs(float(r["p"]) - 6 / 27) < 1e-4:
            add("original", r["cells"], "cube", r["status"], r["seconds"])
for f in ("ea_decide_9.csv", "ea_decide_10.csv"):
    for r in csv.DictReader(open(f)): add("original", r["cells"], "cube", r["status"], r["seconds"])
for f in sorted(glob.glob("ea_frust_*.csv")):
    for r in csv.DictReader(open(f)): add("frustrated", r["cells"], "cube", r["status"], r["seconds"])
for f in ("ea_middle_150.csv", "ea_middle_180.csv"):
    for r in csv.DictReader(open(f)): add("frustrated", r["cells"], "box", r["status"], r["seconds"])
fmt = lambda s: f"{s:.0f} s" if s < 120 else f"{s / 60:.1f} min"
print("| Cells | Lattice | Original: median | unsolved | Frustrated Ising: median | unsolved |")
print("| --- | --- | --- | --- | --- | --- |")
shape_name = {64: "4³", 125: "5³", 150: "5×5×6", 180: "5×6×6", 216: "6³", 343: "7³", 512: "8³", 729: "9³", 1000: "10³", 1728: "12³"}
for cells in sorted({k[1] for k in rows}):
    cell = []
    for rule in ("original", "frustrated"):
        v = [x for k, x in rows.items() if k[0] == rule and k[1] == cells for x in x]
        if not v: cell += ["–", "–"]; continue
        med = statistics.median(s for _, s in v); uns = sum(st != "found" for st, _ in v)
        cell += [("≥ " if uns * 2 >= len(v) else "") + fmt(med), f"{uns} of {len(v)}"]
    print(f"| {cells} | {shape_name.get(cells, '')} | " + " | ".join(cell) + " |")
