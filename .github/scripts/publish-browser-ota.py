#!/usr/bin/env python3
"""Publish a small official OTA application catalog, never a factory image."""
import hashlib,json,re,subprocess,sys
from pathlib import Path
from web_factory import validate,version,write_json
site=Path(sys.argv[1])
repo=sys.argv[2]
m=json.loads(Path('version.json').read_text())
assert m['project']=='DISTILLER PRO' and m['board']=='ESP32-C3'
assert m['channel']=='stable' and m['available'] is True
v=m['version']; tag='V'+v
assert re.fullmatch(r'1\.\d{1,3}\.\d{1,3}',v)
assert m['firmware']==f'https://github.com/{repo}/releases/download/{tag}/DISTILLER_Pro.ino.bin'
assert re.fullmatch(r'[0-9a-f]{64}',m['sha256'])
release=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/releases/latest'],text=True))
assert release['tag_name']==tag and not release['draft'] and not release['prerelease']
asset=next(a for a in release['assets'] if a['name']=='DISTILLER_Pro.ino.bin' and a['state']=='uploaded')
dest=site/'ota';dest.mkdir(parents=True,exist_ok=True)
subprocess.run(['gh','release','download',tag,'--repo',repo,'--pattern','DISTILLER_Pro.ino.bin','--dir',str(dest)],check=True)
original=dest/'DISTILLER_Pro.ino.bin'; app=original.read_bytes()
assert len(app)==asset['size'] and hashlib.sha256(app).hexdigest()==m['sha256']
if asset.get('digest'): assert asset['digest']=='sha256:'+m['sha256']
factory=site/'install'/'firmware'/tag/'DISTILLER_Pro.factory.bin'
validate(factory.read_bytes(),tag,app)
name=f'DISTILLER-PRO-V{v}-C3.bin';original.rename(dest/name)
write_json(dest/'manifest.json',{'schema':1,'project':'DISTILLER PRO','board':'ESP32-C3','channel':'stable','version':v,'size':len(app),'sha256':m['sha256'],'file':name,'changelog':m.get('changelog','')})
print(f'PASS: published OTA catalog {tag}, exact release app, factory equivalence, SHA-256 {m["sha256"]}')
