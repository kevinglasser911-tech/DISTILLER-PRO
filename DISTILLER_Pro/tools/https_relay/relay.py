#!/usr/bin/env python3
"""Private Telegram relay. Expose only via the HTTPS reverse proxy."""
import hmac
import json
import os
import re
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def send_telegram(token, chat, text):
    body = json.dumps({'chat_id': chat, 'text': text}).encode('utf-8')
    req = urllib.request.Request('https://api.telegram.org/bot'+token+'/sendMessage', data=body,
                                 headers={'Content-Type':'application/json'})
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=15) as response:
            result = json.loads(response.read(65536))
            return 200 if isinstance(result,dict) and result.get('ok') is True else 502
    except urllib.error.HTTPError as error:
        return error.code if error.code in (400,401,403,404,429) else 502
    except (OSError, ValueError):
        return 502

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(8)
    def log_message(self, *_):
        pass  # Never log keys, tokens, URLs or payloads.
    def reply(self, status):
        body = json.dumps({'ok': status == 200}).encode()
        self.send_response(status)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        self.reply(404)
    def do_POST(self):
        if self.path != '/send':
            return self.reply(404)
        key = self.headers.get('X-Relay-Key','').encode('utf-8')
        if not hmac.compare_digest(key, self.server.key):
            return self.reply(407)
        try:
            size = int(self.headers.get('Content-Length','0'))
            if not 0 < size <= 2048:
                return self.reply(400)
            data = json.loads(self.rfile.read(size))
            text = data['text']
            if not isinstance(text,str) or not 0 < len(text.encode('utf-8')) <= 512:
                return self.reply(400)
        except (ValueError, KeyError, TypeError, OSError):
            return self.reply(400)
        now = time.monotonic()
        if now - self.server.last_attempt < 1:
            return self.reply(503)
        self.server.last_attempt = now
        self.reply(send_telegram(self.server.token,self.server.chat,text))

def make_server(address, token, chat, key):
    if not re.fullmatch(r'[0-9]+:[A-Za-z0-9_-]+',token) or not re.fullmatch(r'-?[0-9]+',chat):
        raise ValueError('Check TELEGRAM_TOKEN and TELEGRAM_CHAT')
    if key == 'replace_with_random_key' or not re.fullmatch(r'[A-Za-z0-9_-]{16,64}',key):
        raise ValueError('Check RELAY_KEY (16–64 characters)')
    server = HTTPServer(address, Handler)
    server.token, server.chat, server.key = token, chat, key.encode('ascii')
    server.last_attempt = -10.0
    return server

if __name__ == '__main__':
    with make_server(('0.0.0.0',8080),os.environ['TELEGRAM_TOKEN'],os.environ['TELEGRAM_CHAT'],os.environ['RELAY_KEY']) as server:
        server.serve_forever()
