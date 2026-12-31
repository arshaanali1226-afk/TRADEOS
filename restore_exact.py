"""Recreate original, byte-verified Git commit in an independent local folder."""
from pathlib import Path
import subprocess, sys, shutil, hashlib, os
root = Path(__file__).resolve().parent
target = root/'original_project'
ref = root/'reference'
commit = '625202b48353020974b46e34a2ba5234083134d4'
tree = 'ed7a3f2ecbb21e557391b8e51843d57a0543a7ae'
def git(*args, data=None):
    return subprocess.check_output(['git','-C',str(target),*args],input=data).decode().strip()
if target.exists():
    raise SystemExit('original_project already exists. Use a clean clone to repeat the import.')
subprocess.run([sys.executable,str(root/'prepare_git.py')],check=True)
names=(ref/'paths.txt').read_text(encoding='utf8').splitlines()
if len(set(names))!=8517 or len(names)!=8517:
    raise SystemExit('Invalid path inventory')
target.mkdir()
git('init','-q','-b','main')
for name in names:
    path=Path(name)
    if path.is_absolute() or '..' in path.parts or '.git' in path.parts:
        raise SystemExit('Invalid path')
    src=(ref if name in {'.gitignore','README.md'} else root)/path
    dst=target/path
    dst.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(src,dst)
git('-c','core.autocrlf=false','add','-f','.')
if git('write-tree')!=tree:
    raise SystemExit('File content, path or mode mismatch')
if git('hash-object','-t','commit','-w','--stdin',data=(ref/'commit.txt').read_bytes())!=commit:
    raise SystemExit('Original commit metadata mismatch')
git('update-ref','refs/heads/main',commit)
if git('status','--porcelain'):
    raise SystemExit('Unexpected working tree differences')
print('Verified all 8,517 paths, blob hashes and file modes. Original commit',commit)
