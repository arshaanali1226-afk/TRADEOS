"""Verify and restore the private TradeOS snapshot offline with Python 3."""
from pathlib import Path
import csv, hashlib, subprocess, sys
root = Path(__file__).resolve().parent
def verify(path, expected):
    if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
        raise SystemExit(f'Missing or changed file: {path}')
for line in (root/'PACKAGE.sha256').read_text(encoding='utf8').splitlines():
    digest,name=line.split('  ',1)
    verify(root/name,digest)
out=root/'restored_originals'
if not out.exists():
    subprocess.run([sys.executable,str(root/'master/restore_originals.py'),'--destination',str(out)],check=True)
with (root/'master/manifests/FILE_INVENTORY.csv').open(encoding='utf8',newline='') as f:
    rows=[r for r in csv.DictReader(f) if r['status']=='recovered']
for r in rows:
    verify(out/r['name'],r['sha256'])
print(f'Checked package and {len(rows)} restored originals. No trading code executed.')
