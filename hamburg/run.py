"""Run the Hamburg optimality replay offline. Optional checks fetch hashed public artifacts."""

import argparse
import shutil
import subprocess
import sys
import tempfile
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
BASE = "Hamburg-140850920-Timetable.csv"
URL = "https://timpasslib.aalto.fi/data/"
INPUTS = {
    "data/Activities.csv": "0a2dfb76c245999901681933a1f0f056ca9e9d92e5e6d11d679a6903b22593db",
    "data/Config.csv": "efb78034ac0344145f4a1d05066d86d9a2108c53389302fe19ba1f92039de329",
    "data/Events.csv": "eae85929e53010a87c7d1bcc8b907d4cd966e6456d9c3c97ee87e7225226f2ba",
    "data/OD.csv": "605a204104554b0e4b2963e70d762c5e646909080534a1c6b6440426b0fa2157",
    "140833625_Timetable.csv": "30e34754e02b38bb2ab5e7a16755124eaf4dd8c6e6428bd498d748216404b14e",
    "certificate.txt": "41a269e0d4cba456afa3c27e35109a9f3746ff228a2a8c2904df9acf193e2e02",
}


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def public_file(archive, member, digest, local=None):
    if local is not None:
        data = Path(local).read_bytes()
    else:
        with urlopen(URL + archive, timeout=30) as response:
            with ZipFile(BytesIO(response.read())) as z:
                data = z.read(member)
    require(sha256(data).hexdigest() == digest, "Check failed for " + member)
    return data


def run(folder, *cmd, reject=False, save=None, expect=None):
    result = subprocess.run(
        list(map(str, cmd)), cwd=folder, capture_output=True, text=True
    )
    log = result.stdout + result.stderr
    if reject:
        require(result.returncode == 1, "Expected rejection: " + str(cmd))
        print("Negative control passed:", log.splitlines()[-1], flush=True)
        return
    require(result.returncode == 0, log)
    if expect is not None:
        require(expect in log, "Unexpected result: " + log[-500:])
    if save:
        (folder / save).write_text(result.stdout)
    elif "Routing OD source" in log:
        print(log.splitlines()[0], log.splitlines()[-1], flush=True)
    else:
        print(log.rstrip(), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--extended",
        action="store_true",
        help="Download the listed reference and check the no-worsening result.",
    )
    parser.add_argument(
        "--regenerate",
        action="store_true",
        help="Also regenerate the witness and both certificates. Implies extended.",
    )
    parser.add_argument(
        "--official",
        action="store_true",
        help="Also download and run the official verifier with NetworkX. Implies extended.",
    )
    parser.add_argument(
        "--baseline",
        help="Use this local official timetable CSV instead of downloading it.",
    )
    parser.add_argument(
        "--verifier",
        help="Use this local official verify.py instead of downloading it.",
    )
    args = parser.parse_args()
    py = sys.executable
    with tempfile.TemporaryDirectory(prefix="hamburg-") as work:
        wd = Path(work)
        shutil.copytree(ROOT / "data", wd / "data")
        for pattern in ("*.py", "*.cpp", "*.csv", "certificate*.txt"):
            for src in ROOT.glob(pattern):
                shutil.copy(src, wd / src.name)
        for file, digest in INPUTS.items():
            require(
                sha256((wd / file).read_bytes()).hexdigest() == digest,
                "Unexpected input " + file,
            )
        print("Pinned input hashes passed.", flush=True)
        run(wd, "c++", "-O3", "-std=c++17", "replay.cpp", "-o", "replay")
        (wd / "empty.txt").write_text("L\n")
        (wd / "truncated.txt").write_text("B 9 19 4\n")
        (wd / "corrupt.csv").write_text(
            (wd / "140833625_Timetable.csv").read_text().replace("1; 9\n", "1; 0\n", 1)
        )
        replay = ["./replay", "data", "140833625_Timetable.csv"]
        run(wd, *replay, "empty.txt", reject=True)
        run(wd, *replay, "truncated.txt", reject=True)
        run(wd, "./replay", "data", "corrupt.csv", "certificate.txt", reject=True)
        run(wd, *replay, "certificate-protect.txt", reject=True)
        run(wd, *replay, "certificate.txt", expect="ACCEPT minimum 140833625")
        if not (args.extended or args.regenerate or args.official):
            return
        (wd / "data" / BASE).write_bytes(
            public_file(
                "Hamburg/140850920_Timetable.zip",
                BASE,
                "aee78b5fc0d1015de2ca2ea31d8f03f699c843740d0e842eeeceee5f5cbd770a",
                args.baseline,
            )
        )
        prior = ["./replay", "data", "data/" + BASE]
        run(wd, *prior, "certificate.txt", reject=True)
        run(
            wd,
            *prior,
            "certificate-protect.txt",
            "--protect",
            expect="ACCEPT minimum 140850920",
        )
        run(wd, py, "compare.py")
        require(
            (wd / "passengers.csv").read_bytes()
            == (ROOT / "passengers.csv").read_bytes(),
            "OD comparison changed",
        )
        if args.official:
            (wd / "verify.py").write_bytes(
                public_file(
                    "verify.zip",
                    "verify.py",
                    "51d10d2ad6ad681657f0756285cb06234339c8a7d7490c059ccccfdee5ed9991",
                    args.verifier,
                )
            )
            for path, score in (
                ("data/" + BASE, "140850920"),
                ("140833625_Timetable.csv", "140833625"),
            ):
                run(wd, py, "verify.py", "data", path, expect="Objective: " + score)
        if args.regenerate:
            run(wd, py, "export.py", save="reduced.txt")
            run(wd, "c++", "-O3", "-std=c++17", "search.cpp", "-o", "search")
            for mode in ("solve", "prove", "protect"):
                with (wd / "reduced.txt").open() as inputs:
                    result = subprocess.run(
                        ["./search", mode],
                        stdin=inputs,
                        cwd=wd,
                        capture_output=True,
                        text=True,
                        check=True,
                    )
                print(mode, result.stderr.splitlines()[-1], flush=True)
                if mode == "solve":
                    run(wd, py, "unpack_winner.py")
                    expected = "140833625_Timetable.csv"
                    actual = "branch-candidate.csv"
                else:
                    flags = ["--protect"] if mode == "protect" else []
                    run(wd, py, "certificate.py", *flags)
                    expected = actual = (
                        "certificate-protect.txt" if flags else "certificate.txt"
                    )
                require(
                    (wd / actual).read_bytes() == (ROOT / expected).read_bytes(),
                    "Output differs: " + actual,
                )
                print("Exact byte match", actual, flush=True)


if __name__ == "__main__":
    main()
