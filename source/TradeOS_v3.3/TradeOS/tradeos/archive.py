"""Explicit opt-in backup. Never called by the replay or web server."""
from pathlib import Path
import os,re,json,hashlib,httpx
def backup():
    ref=os.environ['TRADEOS_PROJECT_REF']
    if not re.fullmatch('[a-z0-9]{20}',ref): raise ValueError('Invalid project reference')
    key=os.environ['TRADEOS_SERVICE_ROLE_JWT']
    raw=Path('state/snapshot.json').read_bytes()
    r=httpx.post(f'https://{ref}.supabase.co/rest/v1/tradeos_snapshots',
        headers={'apikey':key,'Authorization':'Bearer '+key,'Prefer':'resolution=ignore-duplicates'},
        json={'id':hashlib.sha256(raw).hexdigest(),'payload':json.loads(raw)},timeout=20)
    r.raise_for_status()
if __name__=='__main__': backup()
