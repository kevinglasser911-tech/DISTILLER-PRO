#!/usr/bin/env python3
"""Local bridge; Python 3 standard library only. Keep on a trusted LAN."""
import os, json, time, urllib.request, urllib.parse, getpass
base=os.environ.get('THERMO_URL') or input('Controller URL (http://192.168.1.50): ').strip()
key=os.environ.get('THERMO_KEY') or getpass.getpass('Gateway key: ')
token=os.environ.get('TELEGRAM_TOKEN') or getpass.getpass('Bot token: ')
chat=os.environ.get('TELEGRAM_CHAT') or input('Chat ID: ').strip()
base=base.rstrip('/')
def local(path, data=None):
    body=urllib.parse.urlencode(data).encode() if data is not None else None
    req=urllib.request.Request(base+path,data=body,headers={'X-Thermo-Key':key})
    with urllib.request.urlopen(req,timeout=4) as r:return json.load(r)
def send(text):
    data=json.dumps({'chat_id':chat,'text':text}).encode()
    req=urllib.request.Request('https://api.telegram.org/bot'+token+'/sendMessage',data=data,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=15) as r:
        if not json.load(r).get('ok'):raise RuntimeError('Telegram rejected message')
last=None
while True:
    try:
        e=local('/api/telegram/next')
        if 'id' in e:
            if last!=e['id']:
                send(e['text']);last=e['id']
            local('/api/telegram/ack',{'id':e['id']});print('Delivered',e['id'],flush=True)
        time.sleep(5)
    except KeyboardInterrupt:break
    except Exception as exc:
        # Avoid printing exception URLs containing bot tokens.
        print('Connection/delivery error:',type(exc).__name__,flush=True);time.sleep(30)
