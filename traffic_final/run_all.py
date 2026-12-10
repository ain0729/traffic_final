from pathlib import Path
import subprocess,sys
P=Path(__file__).resolve().parent
for file in ['preprocess.py','merge_daily.py','hypothesis4.py','analysis.py','visualize.py']:
 subprocess.run([sys.executable,str(P/file)],cwd=P,check=True)
