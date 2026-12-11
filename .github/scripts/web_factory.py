#!/usr/bin/env python3
"""Validate Arduino ESP32-C3 merged image and produce a same-origin Web Tools catalog."""
import argparse, hashlib, json, re, shutil, struct, subprocess
from pathlib import Path

NAME='DISTILLER_Pro.factory.bin'
APP_OFFSET=0x10000
MAX_FLASH=0x400000
SLOT_SIZE=0x1e0000
TAG_RE=re.compile(r'[vV](\d+\.\d+\.\d+)')

def version(tag):
    m=TAG_RE.fullmatch(tag)
    if not m: raise ValueError(f'Unsupported stable release tag: {tag}')
    return m.group(1)

def validate(data, tag, app=None):
    v=version(tag)
    if not APP_OFFSET+32768 <= len(data) <= MAX_FLASH: raise ValueError('Wrong factory size')
    if data[0]!=0xe9 or data[12:14]!=b'\x05\x00': raise ValueError('Expected C3 bootloader at offset 0')
    if data[0x8000:0x8002]!=b'\xaa\x50': raise ValueError('Missing partition table at 0x8000')
    partitions=[]
    for pos in range(0x8000,0x8c00,32):
        if data[pos:pos+2]!=b'\xaa\x50': break
        typ,sub,off,size=struct.unpack_from('<BBII', data,pos+2)
        if off+size>MAX_FLASH: raise ValueError('Partition outside 4MB flash')
        partitions.append((typ,sub,off,size))
    if (0,0x10,APP_OFFSET,SLOT_SIZE) not in partitions or not any(t==0 and s==0x11 and n==SLOT_SIZE for t,s,o,n in partitions):
        raise ValueError('Expected two Minimal SPIFFS OTA slots')
    if all(b==0xff for b in data[0xe000:0x10000]): raise ValueError('Missing boot_app0/OTA initialization')
    a=data[APP_OFFSET:APP_OFFSET+SLOT_SIZE]
    if a[0]!=0xe9 or not 1<=a[1]<=16 or a[12:14]!=b'\x05\x00' or a[32:36]!=b'\x32\x54\xcd\xab': raise ValueError('Missing C3 application at 0x10000')
    found=set(re.findall(rb'DISTILLER_FW_VERSION:V([0-9]+\.[0-9]+(?:\.[0-9]+)?)-C3\x00',a))
    if found!={v.encode()}: raise ValueError(f'Firmware marker {found!r} does not match {tag}')
    if app is not None and (len(app)>SLOT_SIZE or len(app)<32768 or a[:len(app)]!=app): raise ValueError('Merged image differs from compiled application')
    return {'version':v,'size':len(data),'sha256':hashlib.sha256(data).hexdigest()}

def write_json(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def gh(*args):
    return subprocess.check_output(['gh',*args],text=True)

def recovery_catalog(releases):
    """Two newest stable USB releases plus known-good 1.1.22 recovery.
    Historical releases and their assets remain available on GitHub.
    """
    ordered=sorted(releases,key=lambda r:tuple(map(int,version(r['tag_name']).split('.'))),reverse=True)
    unique=[];seen=set()
    for r in ordered:
        v=version(r['tag_name'])
        if v in seen: raise ValueError(f'Duplicate factory releases for {v}')
        seen.add(v);unique.append(r)
    recovery=next((r for r in unique if version(r['tag_name'])=='1.1.22'),None)
    if recovery is None: raise ValueError('Missing known-good V1.1.22 recovery image')
    selected=unique[:2]
    if recovery not in selected: selected.append(recovery)
    elif len(unique)>2: selected.append(unique[2])
    return selected

def catalog(root,repo):
    pages=json.loads(gh('api','--paginate','--slurp',f'repos/{repo}/releases?per_page=100'))
    releases=[r for page in pages for r in page if not r['draft'] and not r['prerelease'] and TAG_RE.fullmatch(r['tag_name']) and any(a['name']==NAME and a['state']=='uploaded' for a in r['assets'])]
    releases=recovery_catalog(releases)
    root.mkdir(parents=True,exist_ok=True)
    entries=[]; seen=set()
    for r in releases:
        tag=r['tag_name']; v=version(tag)
        if v in seen: raise ValueError(f'Duplicate factory releases for {v}')
        seen.add(v)
        dest=root/'firmware'/tag; dest.mkdir(parents=True,exist_ok=True)
        gh('release','download',tag,'--repo',repo,'--pattern',NAME,'--dir',str(dest))
        info=validate((dest/NAME).read_bytes(),tag)
        write_json(dest/'manifest.json',{'name':'DISTILLER PRO','version':v,'new_install_prompt_erase':True,'new_install_improv_wait_time':0,'builds':[{'chipFamily':'ESP32-C3','parts':[{'path':NAME,'offset':0}]}]})
        entries.append({**info,'tag':tag,'manifest':f'firmware/{tag}/manifest.json','bin':f'firmware/{tag}/{NAME}'})
        if len(entries)>=3: break
    write_json(root/'versions.json',{'versions':entries})
    print(f'Published {len(entries)} validated factory images (latest, previous and recovery): '+', '.join(x['tag'] for x in entries))

if __name__=='__main__':
    p=argparse.ArgumentParser(); subs=p.add_subparsers(dest='cmd',required=True)
    q=subs.add_parser('verify'); q.add_argument('image',type=Path); q.add_argument('--tag',required=True); q.add_argument('--app',type=Path); q.add_argument('--output',type=Path)
    q=subs.add_parser('catalog'); q.add_argument('--root',type=Path,required=True); q.add_argument('--repo',required=True)
    a=p.parse_args()
    if a.cmd=='verify':
        print(json.dumps(validate(a.image.read_bytes(),a.tag,a.app.read_bytes() if a.app else None)))
        if a.output: shutil.copyfile(a.image,a.output)
    else: catalog(a.root,a.repo)
