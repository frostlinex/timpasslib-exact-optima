import sys

suffix = "-protect" if "--protect" in sys.argv else ""
from pathlib import Path

base = {
    int(line.split(";")[0]): int(line.split(";")[1])
    for line in Path("data/Hamburg-140850920-Timetable.csv").read_text().splitlines()
    if not line.startswith("#")
}
with open(f"certificate{suffix}.txt", "w") as f:
    for row in open(f"trace{suffix}.txt"):
        if row.strip() in ("X", "L"):
            print("L", file=f)
        else:
            x, y, s = map(int, row.split())
            print("B", x, y, (s + base[y] - base[x]) % 10, file=f)
