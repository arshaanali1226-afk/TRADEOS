#!/usr/bin/env python3
"""Offline, standard-library-only restoration and SHA-256 verification."""
import argparse,csv,hashlib,json,pathlib,shutil,sys
BASE=pathlib.Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--destination',default='restored_originals');p.add_argument('--verify-only',action='store_true');a=p.parse_args()
 dst=pathlib.Path(a.destination).resolve()
 if not a.verify_only:dst.mkdir(parents=True,exist_ok=True)
 recipes=json.loads((BASE/'manifests/archive_recipes.json').read_text())
 rows=list(csv.DictReader((BASE/'manifests/FILE_INVENTORY.csv').open(newline='',encoding='utf8')))
 count=0
 for r in rows:
  if r['status']!='recovered':continue
  name=r['name']
  if pathlib.Path(name).name!=name:raise ValueError('unsafe filename')
  target=dst/name
  if not a.verify_only and target.exists():raise FileExistsError(f'{target}; use a fresh destination')
  h=hashlib.sha256();size=0
  def chunks():
   if name in recipes:
    for k in recipes[name]['segments']:
     if len(k)!=64 or any(c not in '0123456789abcdef' for c in k):raise ValueError('invalid object key')
     b=(BASE/'objects'/k).read_bytes()
     if hashlib.sha256(b).hexdigest()!=k:raise ValueError(f'corrupt object {k}')
     yield b
   else:
    with (BASE/'originals'/name).open('rb') as f:
     yield from iter(lambda:f.read(1048576),b'')
  tmp=target.with_suffix(target.suffix+'.partial')
  if not a.verify_only and tmp.exists():raise FileExistsError(tmp)
  f=None if a.verify_only else tmp.open('xb')
  try:
   for b in chunks():
    h.update(b);size+=len(b)
    if f:f.write(b)
   if h.hexdigest()!=r['sha256'] or size!=int(r['size_bytes']):raise ValueError(f'checksum or size mismatch: {name}')
   if f:
    f.close();tmp.rename(target)
  finally:
   if f:
    f.close()
    if tmp.exists():tmp.unlink()
  count+=1
 print(f'Verified {count} original files'+(' (no writes)' if a.verify_only else f'; restored to {dst}'))
if __name__=='__main__':main()
