"""Build a standalone Windows executable without personal saves or QA files."""
from pathlib import Path
import importlib.util
import os
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def main():
    if os.name!='nt':raise SystemExit('Build the Windows executable on Windows.')
    if importlib.util.find_spec('PyInstaller') is None:
        raise SystemExit('Install build tools first: python -m pip install -r requirements-build.txt')
    for name in ('assets/app/fih.ico','assets/app/fih-icon.png'):
        if not (ROOT/name).is_file():raise SystemExit(f'Missing required game asset: {name}. Restore it from Git.')
    build=ROOT/'build';dist=ROOT/'dist'
    result=subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm',
        '--distpath',str(dist),'--workpath',str(build),str(ROOT/'scripts/FIH.spec')],cwd=ROOT)
    if result.returncode:return result.returncode
    print(f'Executable ready: {dist/"FIH.exe"}')
    print('Share FIH.exe. Personal saves and development artifacts are excluded.')
    return 0


if __name__=='__main__':raise SystemExit(main())
