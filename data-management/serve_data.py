#!/usr/bin/env python3
"""
serve_data.py — Local HTTP server for Data Management dashboard
Usage:  python serve_data.py
Opens:  http://localhost:8098/Data/data-management.html
Serves: C:\\Users\\AliKhan\\  (parent dir so ../Lookup Table/ and ../Business audit/ resolve)
Proxies: /grafana/<env>/... → Grafana API (bypasses CORS)
"""
import http.server, socketserver, os, webbrowser, threading, time, json, ssl
from urllib.request import Request, urlopen
from urllib.error import URLError

PORT       = 8098
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT       = os.path.dirname(SCRIPT_DIR)   # C:\Users\AliKhan\
TARGET     = f'http://localhost:{PORT}/Data/data-management-v2.html'

GRAFANA = {
    '0002': {
        'base': 'https://grafana-gbobs-gbusw2-d-0002.us-1-dev.aws.ficosoftware.com',
        'token': 'REDACTED_GRAFANA_TOKEN_DEV'
    },
    '0003': {
        'base': 'https://grafana-gbobs-gbusw2-d-0003.us-1-dev.aws.ficosoftware.com',
        'token': 'REDACTED_GRAFANA_TOKEN_PERF'
    }
}

NSA_BASE = 'https://dev-exusw2-d-nspf-0001.us-1-dev.aws.ficosoftware.com'

SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def log_message(self, fmt, *args):
        pass

    def do_POST(self):
        # Proxy: /grafana/0002/api/ds/query → Grafana 0002
        if self.path.startswith('/grafana/'):
            parts = self.path.split('/', 3)  # ['', 'grafana', '0002', 'api/ds/query']
            if len(parts) >= 4:
                env = parts[2]
                api_path = '/' + parts[3]
                if env in GRAFANA:
                    self._proxy_grafana(env, api_path)
                    return
        # Proxy: /nsa-proxy/{deployment-id}/v1/{endpoint} → NSA platform
        if self.path.startswith('/nsa-proxy/'):
            # path: /nsa-proxy/96d0ca92-.../v1/Bank
            nsa_path = self.path[len('/nsa-proxy/'):]  # strip prefix
            self._proxy_nsa(nsa_path)
            return
        self.send_error(404)

    def _proxy_grafana(self, env, api_path):
        g = GRAFANA[env]
        content_len = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_len) if content_len else b''

        url = g['base'] + api_path
        req = Request(url, data=body, headers={
            'Authorization': 'Bearer ' + g['token'],
            'Content-Type': 'application/json'
        })

        try:
            resp = urlopen(req, context=SSL_CTX, timeout=30)
            data = resp.read()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except URLError as e:
            err = json.dumps({'error': str(e)}).encode()
            self.send_response(502)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(err)))
            self.end_headers()
            self.wfile.write(err)

    def _proxy_nsa(self, nsa_path):
        """Proxy smoke test requests to NSA platform endpoint."""
        content_len = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_len) if content_len else b''

        url = NSA_BASE + '/' + nsa_path
        headers = {'Content-Type': 'application/json'}

        # Forward Authorization header from client
        auth = self.headers.get('Authorization')
        if auth:
            headers['Authorization'] = auth

        # Forward X-Dry-Run header
        dry_run = self.headers.get('X-Dry-Run')
        if dry_run:
            headers['X-Dry-Run'] = dry_run

        req = Request(url, data=body, headers=headers)

        try:
            resp = urlopen(req, context=SSL_CTX, timeout=30)
            data = resp.read()
            self.send_response(resp.status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except URLError as e:
            err = json.dumps({'error': str(e)}).encode()
            self.send_response(502)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Length', str(len(err)))
            self.end_headers()
            self.wfile.write(err)

    def do_OPTIONS(self):
        # CORS preflight
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-Dry-Run')
        self.end_headers()

def open_browser():
    time.sleep(0.8)
    webbrowser.open(TARGET)

print(f'[serve_data] Serving  {ROOT}')
print(f'[serve_data] Proxy    /grafana/0002/* -> Grafana Dev')
print(f'[serve_data] Proxy    /grafana/0003/* -> Grafana Perf')
print(f'[serve_data] Open     {TARGET}')
print(f'[serve_data] Ctrl+C to stop')

threading.Thread(target=open_browser, daemon=True).start()
with socketserver.TCPServer(('', PORT), Handler) as httpd:
    httpd.serve_forever()
