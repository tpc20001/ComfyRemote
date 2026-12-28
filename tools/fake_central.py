"""假的調度中心（測試用）：只有公版客戶端會用到的兩條——GET /api/sched/ping、POST /api/sched/report（要帶對的 X-Sched-Key）。
srv, ST = serve(port, key)。隨時可以改：ST['enabled']（總開關）、ST['go'][動作 id]、ST['unload'][id]、ST['share'][id]、ST['cpu']、ST['boost']、ST['peers']。
ST['reports'] 是收到的每一次回報；ST['n401'] 是金鑰不對的次數。回的欄位跟 TikLive sched.py 的 ingest() 一樣."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def serve(port, key):
    ST = {'enabled': False, 'go': {}, 'unload': {}, 'share': {}, 'hold': {}, 'now': {}, 'force': {}, 'limit': {}, 'tier': {}, 'reports': [], 'cpu': 100, 'peers': [], 'boost': None, 'n401': 0}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def _j(self, code, obj):
            b = json.dumps(obj).encode(); self.send_response(code); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Content-Length', str(len(b)))
            self.send_header('Connection', 'close'); self.end_headers(); self.wfile.write(b)

        def do_GET(self):
            if self.path.split('?')[0] == '/api/sched/ping': return self._j(200, {'ok': True, 'v': 2, 'app': 'Dispatch', 'spec': 3, 'report_s': 5, 'dead_s': 20, 'ver': 'fake'})
            self._j(404, {'ok': False, 'message': '沒有這一頁'})

        def do_POST(self):
            n = int(self.headers.get('Content-Length') or 0); body = self.rfile.read(n) if n else b''
            if self.path != '/api/sched/report': return self._j(404, {'ok': False, 'message': '沒有這一頁'})
            if self.headers.get('X-Sched-Key') != key: ST['n401'] += 1; return self._j(401, {'ok': False, 'message': '金鑰不對'})
            d = json.loads(body.decode('utf-8')); d['_t'] = __import__('time').time(); ST['reports'].append(d); on = bool(ST['enabled'])
            acts = {a['id']: {'hold': bool(ST['hold'].get(a['id'])), 'force': int(ST['force'].get(a['id'], 0)), 'limit': int(ST['limit'].get(a['id'], 0)), 'tier': ST['tier'].get(a['id'], 2), 'rank': 9, 'why': '', 'go': bool(ST['go'].get(a['id'], True) and not ST['hold'].get(a['id'])) if on else True, 'share': int(ST['share'].get(a['id'], 100)), 'unload': bool(on and ST['unload'].get(a['id'], False)), **({'now': 1} if on and ST['now'].get(a['id']) else {})} for a in d.get('actions') or []}
            self._j(200, {'ok': True, 'v': 2, 't': 0, 'enabled': on, 'next_s': 2, 'sys_ok': False, 'reserve_now': 5, 'safe_cap': 80, 'spec': 3, 'cpu_share': ST['cpu'], 'actions': acts, 'boost': ST['boost'], 'peers': list(ST['peers'])})

    ThreadingHTTPServer.allow_reuse_address = True
    srv = ThreadingHTTPServer(('127.0.0.1', port), H); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, name='FakeCentral', daemon=True).start(); return srv, ST
