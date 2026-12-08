#!/usr/bin/env python3
"""Generate version.json for an already-tested DISTILLER PRO ESP32-C3 app BIN.
Usage: python tools/make_release_manifest.py path/to/DISTILLER_Pro.ino.bin --notes "Список изменений" --output version.json
Upload the BIN to Releases first, then replace version.json in main. No network or credentials used.
"""
from pathlib import Path
import argparse,hashlib,json,re
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('bin',type=Path);p.add_argument('--notes',required=True);p.add_argument('--tag',help='Exact GitHub release tag (default: v<version>)');p.add_argument('--channel',choices=['stable','rc'],default='stable');p.add_argument('--output',type=Path,default=Path('version.json'))
a=p.parse_args();b=a.bin.read_bytes()
if len(b)<32768 or b[0]!=0xe9 or not 1<=b[1]<=16 or b[12:14]!=b'\x05\x00' or b[32:36]!=b'\x32\x54\xcd\xab':p.error('Expected an ESP32-C3 application BIN, not bootloader/merged/partitions')
versions=set(re.findall(rb'DISTILLER_FW_VERSION:V([0-9]+\.[0-9]+(?:\.[0-9]+)?)-C3\x00',b))
if len(versions)!=1:p.error('Expected exactly one firmware version marker')
version=versions.pop().decode('ascii')
if any(int(n)>=1000 for n in version.split('.')):p.error('Unsupported firmware version')
if not re.fullmatch(r'[A-Za-z0-9_.-]+\.bin',a.bin.name):p.error('Use a simple BIN filename without spaces')
if len(a.notes.encode('utf-8'))>767:p.error('Changelog too long (max 767 UTF-8 bytes)')
tag=a.tag or 'v'+version
if not re.fullmatch(r'[vV]'+re.escape(version)+r'(?:-RC|-C3|-RC-C3|-C3-RC)?',tag,re.IGNORECASE):p.error('Tag must match the version inside the BIN')
manifest={'project':'DISTILLER PRO','board':'ESP32-C3','version':version,'channel':a.channel,'available':True,'firmware':f'https://github.com/kevinglasser911-tech/DISTILLER-PRO/releases/download/{tag}/{a.bin.name}','sha256':hashlib.sha256(b).hexdigest(),'changelog':a.notes}
a.output.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(f'v{version}, {len(b)} bytes, SHA-256 {manifest["sha256"]}\nUpload {a.bin.name} to release {tag} before publishing {a.output}.')
