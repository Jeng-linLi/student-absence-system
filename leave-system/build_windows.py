"""Build the self-contained evaluation executable; never package runtime state."""
import argparse
from pathlib import Path
import subprocess
import sys

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path); args=p.parse_args()
    root=Path(__file__).resolve().parent; out=args.output.resolve()
    if sys.platform != 'win32': p.error('Build on Windows for Windows.')
    out.mkdir(parents=True,exist_ok=True)
    (out/'build').mkdir(exist_ok=True)
    options=['--onefile','--console','--name','AbsencePilot','--noupx',
             '--distpath',str(out),'--workpath',str(out/'build'),'--specpath',str(out/'build'),
             '--exclude-module','pytest','--exclude-module','tkinter','--copy-metadata','flask']
    for asset in ('templates','static','schema.sql','data'):
        dest=asset if (root/asset).is_dir() else '.'
        options+=['--add-data',str(root/asset)+';'+dest]
    options+=['--add-data',str(root.parent/'LICENSE')+';.']
    subprocess.run([sys.executable,'-m','PyInstaller',*options,str(root/'pilot.py')],check=True)
