"""Local optimality replay. Supply a directory with metro.zip, upper.zip, 11987906_Timetable.csv."""
import argparse
import io
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from paths import DEFAULT, Metro
from score import compile_groups, emit
from close import check

HERE=Path(__file__).resolve().parent

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path,nargs='?',default=DEFAULT)
    args=parser.parse_args()
    case=Metro(args.root)
    groups=case.expand()
    rules=compile_groups(case,groups)
    data=io.StringIO()
    emit(rules,data)
    with TemporaryDirectory() as work:
        binary=Path(work)/'audit'
        run(['c++','-std=c++17','-O3',str(HERE/'replay.cpp'),'-o',str(binary)],check=True)
        result=run([str(binary)],input=data.getvalue(),text=True,capture_output=True,check=True)
    print(result.stderr,end='')
    print(result.stdout,end='')
    rows=[tuple(map(int,line.split())) for line in result.stdout.splitlines()]
    check(case,groups,rules,rows)
