"""Rebuild the research outputs offline in a disposable copy and check equality."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,shutil,hashlib,sys
import pandas as pd
P=Path(__file__).resolve().parent
def main():
 with TemporaryDirectory() as tmp:
  base=Path(tmp)/'v44'
  shutil.copytree(P.parent,base,ignore=shutil.ignore_patterns('__pycache__'))
  root=base/'v5'
  outputs=['summary.csv','trades.csv','daily.csv.gz','protection.csv','third_summary.csv','horizons.csv','transfer.csv.gz','dev.csv.gz','third_daily.csv','third_trades.csv','protection_trades.csv','horizon_ledger.csv','trigger_check.csv']
  for name in outputs:(root/name).unlink()
  for name in ['signals5','run5','protection','horizons','followup','verify5','paper_tests']:
   res=subprocess.run([sys.executable,name+'.py'],cwd=root,stdout=subprocess.PIPE,text=True)
   res.check_returncode()
   print(name,'OK',flush=True)
  for name in outputs:
   pd.testing.assert_frame_equal(pd.read_csv(root/name),pd.read_csv(P/name),rtol=1e-9,atol=1e-10)
  assert (base/'paper.sqlite').read_bytes()==(P.parent/'paper.sqlite').read_bytes()
  print('All',len(outputs),'result tables match. Forecast database unchanged.')
if __name__=='__main__':main()
