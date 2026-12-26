"""Convert offsets of rigid components to an ordinary TimPassLib timetable."""

from pathlib import Path

from model import base, labels

shifts = dict(
    tuple(map(int, line.split()))
    for line in Path("winner.txt").read_text().splitlines()
)
with open("branch-candidate.csv", "w") as f:
    print("# event_id; time", file=f)
    for event, component in labels.items():
        print(f"{event}; {(base[event] + shifts[component]) % 10}", file=f)
