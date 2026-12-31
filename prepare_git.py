"""Restore the shared archive blocks packaged for Git and verify the snapshot."""
from pathlib import Path
import hashlib, subprocess, sys, zipfile
root = Path(__file__).resolve().parent
import json
for name,(digest,parts) in json.loads((root/'parts.json').read_text()).items():
    path = root/name
    if path.resolve().parent not in {(root/'archive').resolve(), (root/'master/originals').resolve()} or path.is_symlink():
        raise SystemExit('Invalid archive destination')
    payload = b''.join((root/'archive'/part).read_bytes() for part in parts)
    if hashlib.sha256(payload).hexdigest()!=digest:
        raise SystemExit(f'Part verification failed for {name}')
    if path.exists():
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise SystemExit(f'Changed file {name}')
    else:
        with path.open('xb') as out:
            out.write(payload)
dest = root / 'master' / 'objects'
if dest.is_symlink() or dest.parent.is_symlink():
    raise SystemExit('Unexpected archive symlink')
dest.mkdir(exist_ok=True)
expected = {name.split('/')[-1] for line in (root/'PACKAGE.sha256').read_text().splitlines()
            for digest,name in [line.split('  ',1)] if name.startswith('master/objects/') and name == 'master/objects/'+digest}
seen = set()
for part in sorted((root/'archive').glob('*.zip')):
    with zipfile.ZipFile(part) as z:
        for info in z.infolist():
            key = info.filename
            if key not in expected or key in seen or info.file_size > 20000000:
                raise SystemExit(f'Unexpected archive member in {part}')
            seen.add(key)
            path = dest/key
            if path.exists():
                continue
            data = z.read(info)
            if hashlib.sha256(data).hexdigest()!=key:
                raise SystemExit(f'Corrupt archive member in {part}')
            with path.open('xb') as f:
                f.write(data)
if seen != expected:
    raise SystemExit(f'Missing {len(expected-seen)} objects. Check the Git checkout.')
subprocess.run([sys.executable,str(root/'setup_tradeos.py')],check=True)
