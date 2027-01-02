"""📱 手機網頁：用手機（或別台電腦的瀏覽器）透過 Tailscale 遙控這個程式。

和你的其他程式錯開、不會互相蓋掉（重要規則，換程式也照這樣）：
  - 本機只聽 127.0.0.1:<本機埠>（brand.json 的 web_port，每個程式要不一樣）。
  - Tailscale 用「自己的」HTTPS 埠＝本機埠 + 1000：tailscale serve --bg --https=<本機埠+1000> http://127.0.0.1:<本機埠>
  - 只設定／關掉自己這個埠：從來不碰 443（TikLive 用的根目錄）、從來不跑 tailscale serve reset（會清掉別的程式的設定）。
  - 手機上每個程式是不同的埠＋不同的 manifest id（brand.json 的 phone_id）→ 可以各自安裝成 App、同時開。
伺服器是自己寫的小型 HTTP（只用 socket／threading，啟動器 EXE 裡一定有），每個連線一條背景執行緒；
碰到畫面的動作一律交給畫面執行緒（ui）。新功能的 API：寫一個 api_<名字>(self, req) 方法就好（登入檢查已經做好）。
"""
import os, re, json, time, socket, threading, hashlib, struct, zlib, subprocess, shutil, traceback, urllib.error, urllib.parse, uuid
from pathlib import Path

MAX_BODY = 640 * 1024 * 1024                 # 影片（手機錄的 mp4）可能幾百 MB
NO_WINDOW = 0x08000000 if os.name == 'nt' else 0
HERE = Path(__file__).resolve().parent


def https_port(local_port):
    """規則：Tailscale HTTPS 埠＝本機埠 + 1000."""
    return int(local_port) + 1000


def pin_hash(pin, salt): return hashlib.sha256((salt + '|' + str(pin)).encode('utf-8')).hexdigest()


def pin_ok_format(pin): return bool(re.fullmatch(r'[^\s]{4,20}', str(pin or '')))


def rand_hex(n=16): return os.urandom(n).hex()


def same(a, b):
    a = str(a).encode(); b = str(b).encode()
    if len(a) != len(b): return False
    r = 0
    for x, y in zip(a, b): r |= x ^ y
    return r == 0


def make_icon_png(size, accent=(229, 30, 99)):
    """沒有圖檔時自己畫一個 PNG 圖示（不用 PIL）：深色圓角方塊＋彩色圓點。Android 安裝 App 需要 192／512 的 PNG."""
    S = int(size); rad = S * 0.22; rows = []
    for y in range(S):
        row = bytearray(b'\x00')
        for x in range(S):
            dx = max(rad - x, 0, x - (S - 1 - rad)); dy = max(rad - y, 0, y - (S - 1 - rad))
            if dx * dx + dy * dy > rad * rad: row += b'\x0b\x0f\x14\xff'; continue
            cx, cy = x - S / 2, y - S / 2; d2 = cx * cx + cy * cy
            if d2 <= (S * 0.2) ** 2: row += bytes((*accent, 255))
            elif d2 <= (S * 0.3) ** 2 and d2 >= (S * 0.26) ** 2: row += b'\xe8\xec\xf2\xff'
            else: t = (x + y) / (2 * S); row += bytes((int(16 + 20 * t), int(22 + 30 * t), int(34 + 50 * t), 255))
        rows.append(bytes(row))
    raw = zlib.compress(b''.join(rows), 9)
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', S, S, 8, 6, 0, 0, 0)) + chunk(b'IDAT', raw) + chunk(b'IEND', b'')


def badge_png(png, digit, color, mask=False):
    """V0.4.59 共用規則 1：圖示右下角加這台電腦的顏色數字（跟 SortCut／TikLive 同一個樣子：大圓點、深色邊、深色字）；畫不了就回原圖."""
    try:
        from PySide6.QtGui import QImage, QPainter, QColor, QFont, QPen
        from PySide6.QtCore import Qt, QRectF, QBuffer, QByteArray, QIODevice
        img = QImage.fromData(png)
        if img.isNull(): return png
        S = img.width(); d = S * (0.40 if mask else 0.44); x = S - d - S * (0.12 if mask else 0.02)
        p = QPainter(img); p.setRenderHint(QPainter.Antialiasing); r = QRectF(x, x, d, d)
        p.setPen(QPen(QColor('#0b0e13'), max(2, S * 0.035))); p.setBrush(QColor(color)); p.drawEllipse(r)
        f = QFont(); f.setPixelSize(int(d * 0.56)); f.setBold(True); p.setFont(f); p.setPen(QColor('#0b0e13')); p.drawText(r, Qt.AlignCenter, str(digit)); p.end()
        ba = QByteArray(); buf = QBuffer(ba); buf.open(QIODevice.WriteOnly); img.save(buf, 'PNG'); out = bytes(ba.data())
        return out or png
    except Exception: return png


# ------------------------------------------------------------------ Tailscale（只動自己的埠）
def tailscale_exe():
    exe = shutil.which('tailscale') or ''
    for c in (os.path.expandvars(r'%ProgramFiles%\Tailscale\tailscale.exe'), r'C:\Program Files\Tailscale\tailscale.exe', r'C:\Program Files (x86)\Tailscale\tailscale.exe'):
        if not exe and c and os.path.isfile(c): exe = c
    return exe


def tailscale_run(args, timeout=10):
    exe = tailscale_exe()
    if not exe: return -1, '找不到 tailscale（這台電腦還沒裝 Tailscale？）'
    if args and args[0] == 'serve' and 'reset' in args: return -1, '不准 tailscale serve reset（會清掉別的程式的設定）'
    try:
        p = subprocess.run([exe] + list(args), capture_output=True, timeout=timeout, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
        return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')
    except subprocess.TimeoutExpired: return -9, '逾時（Tailscale 沒回應；如果要登入，請看電腦右下角的 Tailscale）'
    except Exception as ex: return -1, f'{type(ex).__name__}: {ex}'


def tailscale_info(local_port):
    """{'installed', 'dns'（電腦名稱.xxx.ts.net）, 'ip', 'serving'（自己的 HTTPS 埠有沒有設好）, 'url', 'others'（別的程式用的埠，只顯示）}."""
    out = {'installed': bool(tailscale_exe()), 'dns': '', 'ip': '', 'serving': False, 'url': '', 'others': []}
    if not out['installed']: return out
    rc, s = tailscale_run(['status', '--json'], 6)
    if rc == 0 and '{' in s:
        try:
            j = json.loads(s[s.index('{'):]); me = j.get('Self') or {}
            out['dns'] = str(me.get('DNSName') or '').rstrip('.'); ips = me.get('TailscaleIPs') or []; out['ip'] = next((i for i in ips if '.' in i), ips[0] if ips else '')
        except Exception: pass
    hp = https_port(local_port)
    rc, s = tailscale_run(['serve', 'status', '--json'], 6)
    if rc == 0 and '{' in s:
        try:
            j = json.loads(s[s.index('{'):]); tcp = j.get('TCP') or {}
            out['serving'] = str(hp) in {str(k) for k in tcp.keys()}; out['others'] = sorted(str(k) for k in tcp.keys() if str(k) != str(hp))
        except Exception: pass
    if out['dns']: out['url'] = f'https://{out["dns"]}:{hp}/'
    return out


def tailscale_serve_on(local_port):
    return tailscale_run(['serve', '--bg', f'--https={https_port(local_port)}', f'http://127.0.0.1:{int(local_port)}'], 40)


def tailscale_serve_off(local_port):
    return tailscale_run(['serve', f'--https={https_port(local_port)}', 'off'], 20)


# ------------------------------------------------------------------ HTTP
MEDIA_K = ('/api/img', '/api/zip', '/api/igfile', '/api/igthumb', '/api/docget')   # 只有看圖、下載這兩個能用網址裡的 k 登入（<img>/<video>/下載連結帶不了標頭）

class Req:
    def __init__(self, method, path, query, headers, body, peer):
        self.method = method; self.path = path; self.query = query; self.headers = headers; self.body = body; self.peer = peer

    def q(self, k, d=''):
        v = self.query.get(k); return v[0] if v else d

    def json(self):
        try: return json.loads(self.body.decode('utf-8') or '{}')
        except Exception: return {}

    def cookie(self, k):
        for part in (self.headers.get('cookie') or '').split(';'):
            a, _, b = part.strip().partition('=')
            if a == k: return urllib.parse.unquote(b)
        return ''

    def client(self):
        if self.peer in ('127.0.0.1', '::1'): return (self.headers.get('x-forwarded-for') or self.peer or '').split(',')[0].strip()
        return self.peer or ''


class Resp:
    def __init__(self, code=200, body=b'', ctype='application/json; charset=utf-8', headers=None):
        self.code = code; self.body = body; self.ctype = ctype; self.headers = headers or {}


def _nobody(req, what='檔案'):
    return None if req.method == 'POST' and req.body else jresp({'ok': False, 'message': f'沒有收到{what}'})


def jresp(obj, code=200, headers=None):
    return Resp(code, json.dumps(obj, ensure_ascii=False, default=str).encode('utf-8'), headers=headers)


REASON = {200: 'OK', 206: 'Partial Content', 304: 'Not Modified', 416: 'Range Not Satisfiable', 400: 'Bad Request', 401: 'Unauthorized', 403: 'Forbidden', 404: 'Not Found', 413: 'Payload Too Large', 429: 'Too Many Requests', 500: 'Internal Server Error'}


class WebServer:
    """get_eng()／get_win()：目前的引擎和主視窗（熱更新後自動是新的）；ui(fn)：交給畫面執行緒；app_mod()：目前的 app 模組."""

    def __init__(self, get_eng, get_win, ui, app_mod, version, brand):
        self.E = get_eng; self.W = get_win; self.ui = ui; self.app_mod = app_mod; self.version = version; self.brand = dict(brand)
        self.sock = None; self.th = None; self.stop = False; self.port = 0; self.bind = ''; self.err = ''; self.fails = {}; self.n_conn = 0; self.lock = threading.Lock(); self._icons = {}

    def start(self, port, lan=False):
        self.close(); self.port = int(port); self.bind = '0.0.0.0' if lan else '127.0.0.1'; self.err = ''
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            if os.name == 'nt' and hasattr(socket, 'SO_EXCLUSIVEADDRUSE'): s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            else: s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind((self.bind, self.port)); s.listen(32); s.settimeout(1.0)
        except OSError as ex:
            self.err = f'埠 {self.port} 不能用（{ex.strerror or ex}）：可能被別的程式佔用了，請在設定換一個（例如 {self.port + 10}）'
            self._log('⚠ 手機網頁開不起來：' + self.err); return False
        self.sock = s; self.stop = False
        self.th = threading.Thread(target=self._loop, name='Web', daemon=True); self.th.start()
        self._log(f'手機網頁開了：{self.bind}:{self.port}（Tailscale HTTPS 用 {https_port(self.port)}）'); return True

    def close(self):
        self.stop = True; s = self.sock; self.sock = None
        if s is not None:
            try: s.close()
            except Exception: pass
            self._log(f'手機網頁關了（埠 {self.port}）')
        if self.th is not None and self.th is not threading.current_thread():
            try: self.th.join(2.5)
            except Exception: pass
        self.th = None

    @property
    def running(self): return self.sock is not None and not self.stop

    def _log(self, m):
        try: self.E().log.w(m)
        except Exception: pass

    def _loop(self):
        s = self.sock
        while not self.stop and s is not None:
            try: c, addr = s.accept()
            except socket.timeout: continue
            except OSError: break
            if self.n_conn > 48: c.close(); continue
            threading.Thread(target=self._conn, args=(c, addr), name='WebConn', daemon=True).start()

    def _conn(self, c, addr):
        with self.lock: self.n_conn += 1
        try:
            c.settimeout(30); f = c.makefile('rb')
            line = f.readline(65536).decode('latin-1').strip()
            if not line: return
            parts = line.split(' ')
            if len(parts) < 2: return
            method, target = parts[0].upper(), parts[1]; H = {}; t_dead = time.time() + 20; nh = 0
            while True:
                h = f.readline(65536); nh += 1
                if nh > 100 or time.time() > t_dead: return
                if not h or h in (b'\r\n', b'\n'): break
                k, _, v = h.decode('latin-1').partition(':'); H[k.strip().lower()] = v.strip()
            try: n = int(H.get('content-length') or 0)
            except ValueError: n = -1
            if n < 0: self._send(c, Resp(400, b'bad length', 'text/plain')); return
            if n > MAX_BODY: self._send(c, Resp(413, b'too big', 'text/plain')); return
            if n > (1 << 20):                                                   # 還沒登入的不收大的內容
                tk = H.get('x-app-token') or ''
                if not tk:
                    for part in (H.get('cookie') or '').split(';'):
                        a_, _, b_ = part.strip().partition('=')
                        if a_ == 'app_t': tk = urllib.parse.unquote(b_)
                if not (tk and any(same(tk, x) for x in (self.E().cfg.get('web_tokens') or []))): self._send(c, Resp(413, b'too big', 'text/plain')); return
            body = f.read(n) if n else b''
            u = urllib.parse.urlsplit(target); req = Req(method, urllib.parse.unquote(u.path), urllib.parse.parse_qs(u.query), H, body, addr[0] if addr else '')
            try: r = self.route(req)
            except Exception as ex:
                self._log(f'手機網頁錯誤：{method} {req.path}\n{traceback.format_exc()}'); r = jresp({'ok': False, 'message': f'{type(ex).__name__}: {ex}'}, 500)
            self._send(c, r, method == 'HEAD')
        except Exception: pass
        finally:
            try: c.close()
            except Exception: pass
            with self.lock: self.n_conn -= 1

    def _send(self, c, r, head=False):
        H = {'Content-Type': r.ctype, 'Connection': 'close', 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer', 'Cache-Control': 'no-store'}
        F = getattr(r, 'file', None); H.update(r.headers); H['Content-Length'] = str(F[2] if F else len(r.body))
        c.sendall((f'HTTP/1.1 {r.code} {REASON.get(r.code, "OK")}\r\n' + ''.join(f'{k}: {v}\r\n' for k, v in H.items()) + '\r\n').encode('latin-1', 'replace'))
        if head: return
        if not F: return c.sendall(r.body)
        with open(F[0], 'rb') as f:                                                # 大檔一塊一塊送，不整個讀進記憶體（多快由收的那邊控制，最快 80 MB/s）
            f.seek(F[1]); n = F[2]; c.settimeout(120)
            while n > 0 and not self.stop:
                b = f.read(min(n, 1 << 20))
                if not b: break
                c.sendall(b); n -= len(b)

    # ---- 登入（PIN：錯 5 次鎖 5 分鐘；登入後給 token，存在 cookie）
    def authed(self, req):
        toks = self.E().cfg.get('web_tokens') or []
        c = [req.headers.get('x-app-token'), req.cookie('app_t')]                 # V0.3.33 每一個都試：瀏覽器留著「舊的、失效的」cookie 時，不會擋掉有效的登入碼
        if req.method in ('GET', 'HEAD') and req.path in MEDIA_K: c.append(req.q('k'))   # V0.3.31 圖片網址帶 k＝登入碼
        return any(t and any(same(t, x) for x in toks) for t in c)

    def login(self, req):
        E = self.E(); d = req.json(); cl = req.client(); n, t0 = self.fails.get(cl, (0, 0))
        if n >= 5 and time.time() - t0 < 300: return jresp({'ok': False, 'message': '錯太多次，請 5 分鐘後再試'}, 429)
        h = E.cfg.get('web_pin_hash'); salt = E.cfg.get('web_pin_salt') or ''
        if not h: return jresp({'ok': False, 'message': '電腦上還沒設定 PIN：到 設定 → 📱 手機網頁 設一個'}, 403)
        if not same(pin_hash(str(d.get('pin', '')), salt), h):
            self.fails[cl] = (n + 1, time.time()); self._log(f'手機網頁：PIN 錯誤（{cl}，第 {n + 1} 次）')
            return jresp({'ok': False, 'message': 'PIN 不對' + (f'（再錯 {4 - n} 次會鎖 5 分鐘）' if n >= 1 else '')}, 401)
        self.fails.pop(cl, None); tok = rand_hex(24); E.cfg.set('web_tokens', list(E.cfg.get('web_tokens') or [])[-19:] + [tok])
        self._log(f'手機網頁：登入成功（{cl}）')
        return jresp({'ok': True, 'token': tok}, headers={'Set-Cookie': f'app_t={tok}; Path=/; Max-Age=31536000; HttpOnly; SameSite=Strict'})

    # ---- 靜態（頁面、PWA）
    def icon(self, size):
        try:
            mt = (self.E().data / 'icon_512.png').stat().st_mtime
            if mt != getattr(self, '_icon_mt', None): self._icon_mt = mt; self._icons = {}
        except Exception: pass
        if size not in self._icons:
            fn = {512: 'icon_512.png', 192: 'icon_192.png', 'mask': 'icon_512.png'}.get(size)
            try: self._icons[size] = next((d / fn).read_bytes() for d in (self.E().data, HERE) if (d / fn).is_file())   # 設定裡換的圖示（Data）優先
            except Exception:
                a = self.brand.get('accent', '#e51e63').lstrip('#'); rgb = tuple(int(a[i:i + 2], 16) for i in (0, 2, 4)) if len(a) == 6 else (229, 30, 99)
                self._icons[size] = make_icon_png(size if isinstance(size, int) else 512, rgb)
        M = self._pcm(); k = (size, M and M['key'])
        if M and k not in self._icons: self._icons[k] = badge_png(self._icons[size], M['d'], M['c'], size == 'mask')   # V0.4.58 共用規則 1：圖示帶這台電腦的顏色數字
        return Resp(200, self._icons[k] if M else self._icons[size], 'image/png', {'Cache-Control': 'no-cache'})   # V0.4.59 不要讓手機一直用舊圖示（SortCut 也是 no-cache）

    def _iconv(self):
        M = self._pcm(); return f"?v={(M['key'] if M else 'x')}-{self.version}-{int(getattr(self, '_icon_mt', 0) or 0)}"

    def _pcm(self):
        try: return self.E().pc_mark()
        except Exception: return None

    def manifest(self):
        B = self.brand
        M = self._pcm(); pre = f"{M['d']}｜" if M else ''; iv = self._iconv()   # V0.4.60 圖示網址帶版本：手機之前存的舊圖示（沒有 3）不會再被拿來用                    # V0.4.59 共用規則 1：跟 SortCut 一樣「3｜ComfyRemote」（主畫面上的名字最前面就是電腦編號）
        m = {'name': pre + (B.get('title') or '') + (f" {M['key']}" if M else ''), 'short_name': pre + (B.get('name') or ''), 'start_url': './', 'scope': './', 'display': 'standalone', 'orientation': 'any',
             'background_color': '#0b0f14', 'theme_color': '#0b0f14', 'id': B.get('phone_id') or (B.get('id', 'app').lower() + '-phone'), 'lang': 'zh-TW',
             'icons': [{'src': 'icon-192.png' + iv, 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any'}, {'src': 'icon-512.png' + iv, 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'},
                       {'src': 'icon-mask.png' + iv, 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'}],
             'share_target': {'action': './', 'method': 'GET', 'params': {'title': 'sht', 'text': 'shx', 'url': 'shu'}}}   # V0.3.85 出現在手機「分享」選單（IG 貼文按 ✈ 分享 → 選這個 App）
        return Resp(200, json.dumps(m, ensure_ascii=False).encode('utf-8'), 'application/manifest+json; charset=utf-8')

    def sw(self):
        js = ("const V='%s-%s';self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(caches.open(V).then(c=>c.add('/')).catch(()=>{}))});"
              "self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(K=>Promise.all(K.filter(k=>k!==V).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));"
              "self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.pathname.startsWith('/api/'))return;"
              "const nav=e.request.mode==='navigate'||u.pathname==='/';"
              "e.respondWith(fetch(e.request).then(r=>{if(r.ok&&(u.pathname==='/'||u.pathname.endsWith('.png'))){const c=r.clone();caches.open(V).then(x=>x.put(nav?'/':e.request,c));}"
              "if(nav&&r.status>=500)return caches.match('/',{ignoreSearch:true}).then(c=>c||r);return r;})"   # V0.3.96 電腦開著但 ComfyRemote 關了：Tailscale 回 502，也改用手機存的頁面（才看得到喚醒／重開畫面）
              ".catch(()=>caches.match(nav?'/':e.request,{ignoreSearch:true}).then(r=>r||new Response('<h3 style=\"font-family:sans-serif;color:#ccc;background:#0b0f14\">連不到電腦（Tailscale 有開嗎？電腦開著嗎？）</h3>',{headers:{'Content-Type':'text/html; charset=utf-8'}}))));});"
              ) % (self.brand.get('id', 'app'), self.version)
        return Resp(200, js.encode('utf-8'), 'application/javascript; charset=utf-8', {'Service-Worker-Allowed': '/'})

    def page(self, req=None):
        """手機頁：組好、壓縮好的結果記起來（版本或熱更新換了頁面才重做）；帶 ETag，沒變就回 304，重新整理不用再下載 70KB."""
        import webpage, gzip, hashlib
        M = self._pcm(); k = (id(webpage.PAGE), self.version, json.dumps(self.brand, sort_keys=True, default=str), M and M['key'])
        c = getattr(self, '_pgc', None)
        if not c or c[0] != k:
            b = self.brand; html = webpage.PAGE
            for a, v in (('__VER__', self.version), ('__NAME__', b.get('name')), ('__TITLE__', b.get('title')), ('__ACCENT__', b.get('accent', '#e51e63')), ('__PREFIX__', b.get('prefix', 'CR'))): html = html.replace(a, str(v))
            if M:                                                              # V0.4.58 共用規則 1：網頁標題、上面的名字帶這台電腦的顏色數字
                html = html.replace(f"<title>{b.get('name')}</title>", f"<title>{M['d']}｜{b.get('name')} {M['key']}</title>", 1).replace(
                    f'<div class="logo"><i></i>{b.get("name")}</div>', f'<div class="logo"><i></i>{b.get("name")}<b class="pcm" title="這台是 {M["key"]}" style="background:{M["c"]}">{M["d"]}</b></div>', 1)
            iv = self._iconv(); html = html.replace('<link rel="icon" href="icon-192.png">', f'<link rel="icon" href="icon-192.png{iv}">', 1).replace('<link rel="apple-touch-icon" href="apple-touch-icon.png">', f'<link rel="apple-touch-icon" href="apple-touch-icon.png{iv}">', 1).replace('<link rel="manifest" href="manifest.webmanifest">', f'<link rel="manifest" href="manifest.webmanifest{iv}">', 1)
            raw = html.encode('utf-8'); c = self._pgc = (k, raw, gzip.compress(raw, 6), '"' + hashlib.sha1(raw).hexdigest()[:16] + '"')
        H = {'ETag': c[3], 'Cache-Control': 'no-cache', 'Vary': 'Accept-Encoding'}
        if req is not None and (req.headers.get('if-none-match') or '') == c[3]: return Resp(304, b'', 'text/html; charset=utf-8', H)
        if req is not None and 'gzip' in (req.headers.get('accept-encoding') or ''): return Resp(200, c[2], 'text/html; charset=utf-8', {**H, 'Content-Encoding': 'gzip'})
        return Resp(200, c[1], 'text/html; charset=utf-8', H)

    def route(self, req):
        p = req.path
        if p in ('/', '/index.html'): return self.page(req)
        if p == '/manifest.webmanifest': return self.manifest()
        if p == '/sw.js': return self.sw()
        if p in ('/icon-192.png', '/icon-512.png', '/favicon.ico'): return self.icon(512 if '512' in p else 192)
        if p in ('/icon-mask.png', '/apple-touch-icon.png'): return self.icon('mask')
        if p == '/api/hello':
            a = self.authed(req); h = req.headers.get('x-app-token') or ''; hd = {}
            if a and h and req.cookie('app_t') != h and any(same(h, x) for x in (self.E().cfg.get('web_tokens') or [])):   # V0.3.33 舊 cookie 換成現在有效的登入碼
                hd = {'Set-Cookie': f'app_t={h}; Path=/; Max-Age=31536000; HttpOnly; SameSite=Strict'}
            return jresp({'ok': True, 'ver': self.version, 'name': self.brand.get('name'), 'authed': a, 'pin_set': bool(self.E().cfg.get('web_pin_hash'))}, headers=hd)
        if p == '/api/login' and req.method == 'POST': return self.login(req)
        if p == '/api/hwork': return self.api_hwork(req)   # V0.4.79 幫手小程式用自己的密語認證，不走 PIN
        if not p.startswith('/api/'): return Resp(404, b'not found', 'text/plain')
        if not self.authed(req): return jresp({'ok': False, 'message': '要先輸入 PIN', 'login': True}, 401)
        name = p[5:].split('/')[0]; fn = getattr(self, 'api_' + name.replace('-', '_'), None)
        if fn is None: return jresp({'ok': False, 'message': f'沒有這個功能：{name}'}, 404)
        return fn(req)

    def _ui(self, fn):
        try: self.ui(fn)
        except Exception: pass

    # ================================================================ API（新功能照這樣加：def api_xxx(self, req): ... return jresp({...})）
    def api_state(self, req):
        E = self.E(); I = E.info()
        return jresp({'ok': True, 'ver': self.version, 'time': time.strftime('%H:%M:%S'), 'info': I, 'ctl': E.bg_view(),
                      'tasks': [{k: t.get(k) for k in ('title', 'state', 'pct', 'msg', 't0')} for t in E.tasks_list()[-15:]][::-1]})

    def api_perf(self, req):
        return jresp(dict(self.E().perf.view(), ok=True, time=time.strftime('%H:%M:%S')))

    def api_helpers(self, req):   # V0.4.65 🖥 兩台 GPU：本機（3060）＋幫手（4080）的現況；加／刪幫手、要不要自動借
        E = self.E()
        if req.method == 'POST':
            d = req.json() or {}; a = d.get('a')
            try:
                if a == 'add': return jresp({'ok': True, 'helpers': E.helper_add(d.get('url'), d.get('name'), d.get('pc'))})
                if a == 'del': return jresp({'ok': True, 'helpers': E.helper_del(d.get('url'))})
                if a == 'dispatch': E.cfg.set('gpu_dispatch', 'test' if str(d.get('mode')) == 'test' else 'off'); return jresp({'ok': True, 'dispatch': E.cfg.get('gpu_dispatch')})
                if a == 'dl':                                             # V0.4.79 叫某台幫手下載它缺的模型（V0.5.08 預設只跟這台拿）
                    url = str(d.get('url') or '') or next(iter(E._helper_urls()), ''); h = next((x for x in E.helpers_status() if x['url'] == url), None)
                    if not h: return jresp({'ok': False, 'message': '找不到這台幫手'}, 404)
                    files, unknown = E.helper_missing_src(h, str(d.get('wf') or ''), d.get('params'))
                    if not files: return jresp({'ok': False, 'unknown': unknown, 'message': (('這些 3060 也沒有，先在 3060 下載好：' if E.h_only() else 'CR 不知道這些模型的網址，請在 4080 的 ComfyUI 範本頁按「全部下載」：') + '、'.join(unknown[:6])) if unknown else '這個流程要的模型，幫手都有了'})
                    r = E.helper_dl(url, files, wf=str(d.get('wf') or '')); E.arch_touch(url, str(d.get('wf') or '')); sn = E.helper_seen(); L = [x for x in E.helper_jobs(url) if x['away']]
                    try: nd = [x if isinstance(x, str) else str(x.get('n') or '') for x in E.helper_can(h, str(d.get('wf') or '')).get('nodes') or []]
                    except Exception: nd = []
                    msg = (f'下載已擱置：4080 連到「{E.net_label()}」，在下面按放行才會抓' if L else f'4080 開始跟 3060 拿 {len(files)} 個模型，共 {sum(f["size"] for f in files) / 1e9:.1f} GB' if sn['on'] else '排好了，4080 的下載小程式打開就會開始') + (f'。有 {len(unknown)} 個 3060 也沒有，要先在 3060 下載：' + '、'.join(unknown[:3]) if unknown else '') + (f'。4080 還缺 {len(nd)} 個節點，要在 4080 的管理器裝' if nd else '')   # V0.4.89 封存過的又抓回來：那台不算封存了
                    return jresp({'ok': True, 'message': msg, 'queued': r['n'], 'dup': r.get('dup', 0), 'unknown': unknown, 'on': E.helper_seen()['on'], 'old': E.helper_seen()['old']})
                if a == 'memclear':                                          # V0.4.88 🧹 現在就清這一台的記憶體
                    r = E.mem_clear(str(d.get('url') or ''), 8); g = lambda k, w: f'{(r[w][k] or 0) / 2**30:.1f}'
                    return jresp({'ok': True, 'message': f'記憶體剩 {g("ram", "before")} → {g("ram", "after")} GB，顯存剩 {g("vram", "before")} → {g("vram", "after")} GB'})
                if a == 'dlgo': return jresp({'ok': True, 'message': E.helper_dl_go(d.get('url'), d.get('id'), d.get('rate'))})   # V0.5.08 放行／改限速
                if a == 'wifi': return jresp({'ok': True, 'message': E.corp_wifi(d.get('name'), bool(d.get('on')))})
                if a == 'srcdir': return jresp({'ok': True, 'message': E.src_dir_set(d.get('path'))})
                if a == 'srconly': E.cfg.set('h_src_only', bool(d.get('on'))); return jresp({'ok': True, 'message': '4080 只跟 3060 拿模型' if d.get('on') else '4080 也可以自己上網抓（官方來源）'})
                if a == 'corpgb': E.cfg.set('corp_free_gb', max(0.0, min(100.0, float(d.get('gb') or 0)))); return jresp({'ok': True, 'message': f'在公司，{E.corp_gb():g} GB 以下的會自動下載'})
                if a == 'corp': return jresp({'ok': True, 'message': E.helper_corp(bool(d.get('on')))})   # V0.5.03 🏢 這裡是公司
                if a == 'ctl':
                    c = E.helper_ctl(str(d.get('op') or '')); return jresp({'ok': True, 'message': c.get('msg') or (E.CTL[c['op']] + '：已送出'), 'ctl': {k: c.get(k) for k in ('op', 'st', 'msg')}})   # V0.5.16 回每一步，畫面才寫得出送到哪
                if a == 'dlstop': return jresp({'ok': True, 'n': E.helper_dl_stop(d.get('url'), str(d.get('id') or ''))})   # V0.4.83 停掉幫手的下載（抓到一半的留著）
            except Exception as ex: return self._gen_err(ex)
            return jresp({'ok': True})
        if req.q('gethelper'):                                                # V0.4.83 下載幫手小程式（在 4080 用瀏覽器開這頁就能直接存，不用另外傳檔）
            s = E.helper_src()
            if not s: return jresp({'ok': False, 'message': '這版沒有帶小程式'}, 404)
            return Resp(200, s['code'].encode('utf-8'), 'text/x-python; charset=utf-8', {'Content-Disposition': 'attachment; filename=helper.py'})
        if req.q('can'):                                                      # 幫手跑不跑得了這個流程（缺哪些模型／節點）
            wf = str(req.q('can')); out = []
            for h in E.helpers_status():
                if not h.get('online'): out.append({'name': h.get('name'), 'url': h['url'], 'ok': False, 'err': '連不到', 'miss': [], 'nodes': []}); continue
                r = E.helper_can(h, wf, force=True)
                hasurl = any(E.model_src(m['file']) for m in (r['miss'] or []))
                out.append({'name': h.get('name'), 'url': h['url'], 'ok': r['ok'], 'err': r['err'], 'miss': r['miss'], 'nodes': r['nodes'], 'hasurl': hasurl})
            return jresp({'ok': True, 'wf': wf, 'can': out})
        cs = E.comfy_status_bg(); pm = None
        try: pm = E.pc_mark()
        except Exception: pm = None
        me = {'mem': E.mem_last.get(''), 'name': '本機', 'pc': (pm or {}).get('key') or '', 'url': cs.get('url'), 'online': bool(cs.get('ok')),
              'gpu': cs.get('gpu'), 'vram': cs.get('vram'), 'ram': cs.get('ram'), 'ver': cs.get('ver'), 'busy': any(not j.get('helper') for j in E.gen_active.values()), 'me': True}
        hs = E.helpers_status(); hj = {j.get('helper'): i for i, j in E.gen_active.items() if j.get('helper')}
        for h in hs:
            if h['url'] in hj: h['busy'] = True; h['job'] = hj[h['url']]
            h['mem'] = E.mem_last.get(h['url']); h['jobs'] = E.helper_jobs(h['url'])                                 # V0.4.79 這台幫手的下載佇列
            if not h.get('online'): h['why'] = E.helper_off_why(h)
        return jresp({'ok': True, 'me': me, 'helpers': hs, 'dispatch': E.cfg.get('gpu_dispatch') or 'off', 'key': E.helper_key(), 'dlh': E.helper_seen(), 'src': {'only': E.h_only(), 'dirs': E.src_dirs(), 'extra': E.cfg.get('mdl_extra') or '', 'gb': E.corp_gb(), 'wifi': E.cfg.get('corp_wifi') or []}, 'wfs': [w['name'] for w in E.gen_workflows() if not w.get('err') and not w.get('hide')]})

    def api_hwork(self, req):   # V0.4.79 幫手小程式（4080 上跑的 helper.py）來拿下載工作、回報進度。用通關密語認證，不走 PIN
        E = self.E()
        try:
            if req.method == 'POST':
                d = req.json() or {}; return jresp(E.hwork_report(d.get('key'), d.get('id'), d.get('data') or d))
            if req.q('get') == 'model':                                             # V0.4.94 幫手缺的模型、這台有：直接跟這台拿（要密語；只給 ComfyUI 模型資料夾裡的模型檔）
                if not same(req.q('key') or '', E.helper_key()): return jresp({'ok': False, 'message': '密語不對'}, 403)
                p = E.mdl_local(req.q('name'), req.q('folder'))
                if not p or not os.path.isfile(p):
                    if E.h_only(): return Resp(404, b'not found', 'text/plain')     # V0.5.08 只跟這台拿：不轉到外面的網站
                    try: nx = E.hf_signed(req.q('name'), req.q('folder'))           # V0.5.01 要同意授權的：這台用金鑰換臨時網址，幫手自己去抓
                    except urllib.error.HTTPError as ex: return Resp(403 if ex.code in (401, 403) else 502, b'hf', 'text/plain')
                    return Resp(302, b'', 'text/plain', {'Location': nx}) if nx else Resp(404, b'not found', 'text/plain')
                size = os.path.getsize(p); rg = re.match(r'bytes=(\d+)-(\d*)', req.headers.get('range') or ''); a = int(rg.group(1)) if rg else 0
                if a >= size: return Resp(416, b'', 'application/octet-stream', {'Content-Range': f'bytes */{size}'})
                b = min(int(rg.group(2)), size - 1) if rg and rg.group(2) else size - 1; r = Resp(206 if rg else 200, b'', 'application/octet-stream', {'Content-Range': f'bytes {a}-{b}/{size}'} if rg else {}); r.file = (p, a, b - a + 1); return r
            if req.q('get') == 'helper': return jresp(E.hwork_src(req.q('key')))     # V0.4.83 小程式自己更新：跟這邊要新版的自己
            return jresp(E.hwork_take(req.q('key'), req.q('hv'), req.q('hs'), req.q('host'), req.q('nu'), req.q('au'), req.q('cu'), req.q('ip'), req.q('nw'), req.q('nn'), req.q('ls')))
        except Exception as ex: return jresp({'ok': False, 'message': str(ex)}, 403)

    def api_gen_info(self, req):   # V0.5.08 ℹ 這張圖的詳細資料（模型、尺寸、步數、提示詞、每個節點）
        try: return jresp(dict(self.E().gen_info(int(req.q('id') or 0), req.q('f') or '', bool(req.q('nodes'))), ok=True))
        except Exception as ex: return self._gen_err(ex)

    def api_cdisk(self, req):   # V0.4.53 💾 ComfyUI 模型佔硬碟多少（只看模型資料夾裡的檔案大小）
        return jresp(dict(self.E().comfy_disk(bool(req.q('force'))), ok=True))

    def api_bgctl(self, req):
        """後台總控制：a＝pause／resume／stop／up／down／all_pause／all_resume／guard（on、cpu_max、ramp_sec）／demo（排示範工作）."""
        E = self.E(); d = req.json() if req.method == 'POST' else {}; a = d.get('a'); k = d.get('k')
        if a in ('pause', 'resume', 'stop', 'up', 'down') and k not in {x[0] for x in E.BG_KINDS}: return jresp({'ok': False, 'message': '不認得的項目'}, 400)
        if a: E.log.w(f'📱 手機：後台 {a} {k or ""}')
        if a == 'guard':
            if d.get('ramp_sec') is not None: E.cfg.set('bg_ramp_sec', max(0, min(300, int(d['ramp_sec']))))
        elif a == 'pause': E.bg_set_pause(k, True, '手機')
        elif a == 'resume': E.bg_set_pause(k, False, '手機')
        elif a == 'stop': E.bg_stop_now(k)
        elif a == 'all_pause': E.bg_all(True)
        elif a == 'all_resume': E.bg_all(False)
        elif a == 'demo': E.demo_add(int(d.get('n') or 5), float(d.get('sec') or 8))
        self._ui(lambda: getattr(self.W(), 'bgp', None) and self.W().bgp.refresh())
        return jresp({'ok': True, 'ctl': E.bg_view()})

    SETTABLE = {'pc_mark': str, 'lucy_side': int, 'h3_side': int, 'h3_fine': bool, 'lucy_up': bool, 'dl_rate': str, 'dl_proxy': str, 'dl_args': str, 'ytdlp_ch': str, 'ui_theme': str, 'bg_ramp_sec': int, 'demo_n': int, 'close_to_tray': bool, 'auto_restart': bool,
                'comfy_url': str, 'gen_mp': float, 'gen_timeout_min': int, 'keep_awake': bool, 'hf_token': str, 'gen_free_idle': bool, 'gen_auto_retry': bool, 'comfy_restart_h': int, 'comfy_restart_stall': bool, 'comfy_exe': str, 'comfy_direct': bool, 'comfy_autostart': bool, 'buddy_on': bool, 'dl_to_gen': bool, 'comfy_min': bool, 'comfy_cmd': dict}   # 手機可以改的設定（新功能的設定加在這裡）

    def api_settings(self, req):
        E = self.E()
        if req.method == 'POST':
            d = req.json(); ch = []
            for k, v in d.items():
                tp = self.SETTABLE.get(k)
                if tp is None: continue
                try: E.cfg.set(k, tp(v)); ch.append(k)
                except Exception: pass
            self._ui(lambda: getattr(self.W(), 'setp', None) and self.W().setp.load())
            return jresp({'ok': True, 'changed': ch})
        cfg = {k: E.cfg.get(k) for k in self.SETTABLE}
        if cfg.get('hf_token'): cfg['hf_token'] = '••••' + str(cfg['hf_token'])[-4:]          # 金鑰不整個傳回手機
        try: cfg['_cexe'] = E.comfy_exe()                                           # 自動找到的 ComfyUI 程式（給設定頁顯示）
        except Exception: pass
        return jresp({'ok': True, 'cfg': cfg, 'lab': dict(E.cfg.get('lab') or {}), 'labs': getattr(self.app_mod(), 'LAB_LIST', [])})

    def api_lab(self, req):
        E = self.E(); d = req.json(); k = str(d.get('k') or '')
        if k not in {x[0] for x in getattr(self.app_mod(), 'LAB_LIST', [])}: return jresp({'ok': False, 'message': '不認得的實驗功能'}, 400)
        L = dict(E.cfg.get('lab') or {}); L[k] = bool(d.get('on')); E.cfg.set('lab', L)
        self._ui(lambda: getattr(self.W(), 'lab', None) and self.W().lab.load()); return jresp({'ok': True, 'lab': L})

    def api_log(self, req):
        E = self.E(); f = req.q('f', 'app_log.txt')
        if f not in ('app_log.txt', 'error_log.txt', 'ui_freeze_log.txt', 'update_log.txt'): f = 'app_log.txt'
        try:
            p = E.log.d / f; sz = p.stat().st_size
            with open(p, 'rb') as fh: fh.seek(max(0, sz - 60000)); txt = fh.read().decode('utf-8', 'replace')
        except Exception: txt = ''
        return jresp({'ok': True, 'f': f, 'text': txt[-60000:]})

    def api_update(self, req):
        """手機上傳更新包（<前綴>_V….zip）→ 放進 UPDATE → 在電腦上熱更新（程式不用關）."""
        E = self.E(); W = self.W(); M = self.app_mod()
        if (e_ := _nobody(req, '檔案')): return e_
        nm = re.sub(r'[^\w.\-]', '_', req.q('name') or 'update.zip')
        if not nm.lower().endswith('.zip'): nm += '.zip'
        d = E.root / 'UPDATE'; d.mkdir(exist_ok=True); p = d / nm; p.write_bytes(req.body)
        try: pkg = M.load_pkg(p)
        except Exception as ex:
            try: p.unlink()
            except Exception: pass
            return jresp({'ok': False, 'message': f'這個更新包不能用：{ex}'})
        E.log.w(f'📱 手機：上傳更新包 {nm}（V{pkg["version"]}）')
        if not pkg.get('hot_ok'): return jresp({'ok': True, 'message': f'已放進 UPDATE（V{pkg["version"]}），這版要重開程式才會套用'})
        def go():
            try: W.upd.pkg = pkg; M.hot_update(W, pkg)
            except Exception: E.log.err('手機熱更新')
        self._ui(lambda: M.QTimer.singleShot(400, go))
        return jresp({'ok': True, 'message': f'V{pkg["version"]} 熱更新中…（大約 5～10 秒，之後手機會自動重新整理）', 'ver': pkg['version']})

    # ---- 📦 更新包（TK 一樣的流程）：選檔 → 上傳 → 先看這版改了什麼 → 按「確定更新」才更新；⏪ 退回前面的版本
    def _pending(self): d = self.E().root / 'UPDATE' / '_pending'; d.mkdir(parents=True, exist_ok=True); return d

    def api_update_check(self, req):
        E = self.E(); M = self.app_mod()
        if (e_ := _nobody(req, '檔案')): return e_
        nm = re.sub(r'[^\w.\-]', '_', req.q('name') or 'update.zip')
        if not nm.lower().endswith('.zip'): nm += '.zip'
        for o in self._pending().glob('*.zip'):
            try: o.unlink()
            except Exception: pass
        p = self._pending() / nm; p.write_bytes(req.body)
        try: pkg = M.load_pkg(p)
        except Exception as ex:
            try: p.unlink()
            except Exception: pass
            return jresp({'ok': False, 'message': f'這個更新包不能用：{ex}'})
        cur = getattr(M, 'APP_VERSION', self.version); d, c = M.vkey(pkg['version']), M.vkey(cur)
        E.log.w(f'📱 手機：上傳更新包 {nm}（V{pkg["version"]}），等確認')
        return jresp({'ok': True, 'name': nm, 'version': pkg['version'], 'current': cur, 'notes': pkg['notes'], 'hot_ok': pkg['hot_ok'],
                      'way': 'newer' if d > c else ('same' if d == c else 'older')})

    def _hot(self, pkg, what):
        E = self.E(); W = self.W(); M = self.app_mod()
        def go():
            try: W.upd.pkg = pkg; M.hot_update(W, pkg)
            except Exception: E.log.err('手機：' + what)
        self._ui(lambda: M.QTimer.singleShot(400, go))

    def api_update_apply(self, req):
        E = self.E(); M = self.app_mod(); nm = re.sub(r'[^\w.\-]', '_', str(req.json().get('name') or ''))
        p = self._pending() / nm
        if not nm or not p.is_file(): return jresp({'ok': False, 'message': '找不到剛剛上傳的更新包，請重新選一次'})
        try: pkg = M.load_pkg(p)
        except Exception as ex: return jresp({'ok': False, 'message': f'這個更新包不能用：{ex}'})
        if not pkg.get('hot_ok'):
            try: os.replace(str(p), str(E.root / 'UPDATE' / nm))
            except Exception: pass
            return jresp({'ok': True, 'message': f'V{pkg["version"]} 放進 UPDATE 了，這版要重開程式才會套用', 'restart': True})
        E.log.w(f'📱 手機：確定更新到 V{pkg["version"]}'); self._hot(pkg, '熱更新')
        return jresp({'ok': True, 'message': f'V{pkg["version"]} 更新中…（大約 5～10 秒，之後這頁會自動重新整理）', 'ver': pkg['version']})

    def api_update_rollback(self, req):
        E = self.E(); M = self.app_mod()
        L = M.list_backups() if hasattr(M, 'list_backups') else []
        if req.method != 'POST': return jresp({'ok': True, 'current': getattr(M, 'APP_VERSION', self.version), 'items': [{k: x[k] for k in ('version', 'time', 'notes', 'older')} for x in L]})
        try: x = L[int(req.json().get('i'))]
        except Exception: return jresp({'ok': False, 'message': '清單變了，請重新整理'})
        try: pkg = M.backup_pkg(x['path'])
        except Exception as ex: return jresp({'ok': False, 'message': f'這個備份不能用：{ex}'})
        E.log.w(f'📱 手機：退回 V{pkg["version"]}'); self._hot(pkg, '退回版本')
        return jresp({'ok': True, 'message': f'退回 V{pkg["version"]} 中…（大約 5～10 秒，之後這頁會自動重新整理）', 'ver': pkg['version']})

    def api_changelog(self, req):
        try: C = json.loads((HERE / 'CHANGELOG.json').read_text(encoding='utf-8'))[:20]
        except Exception: C = []
        return jresp({'ok': True, 'log': C})

    def api_logout(self, req):
        E = self.E(); t = req.headers.get('x-app-token') or req.cookie('app_t')
        E.cfg.set('web_tokens', [x for x in (E.cfg.get('web_tokens') or []) if not same(x, t)])
        return jresp({'ok': True}, headers={'Set-Cookie': 'app_t=; Path=/; Max-Age=0'})

    # ================================================================ 🎨 生圖
    def _gen_refresh(self):
        self._ui(lambda: getattr(self.W(), 'gen', None) and self.W().gen.refresh(True))

    def _gen_err(self, ex):
        import comfy
        if isinstance(ex, comfy.ComfyError): return jresp({'ok': False, 'message': str(ex)})
        self.E().log.err('手機：生圖'); return jresp({'ok': False, 'message': f'{type(ex).__name__}: {ex}'})

    def api_gen(self, req):
        """狀態：ComfyUI 連線、工作清單；full=1 再加流程清單和設定."""
        E = self.E(); out = {'ok': True, 'comfy': E.comfy_status_bg(), 'jobs': E.gen_jobs(int(req.q('n', '20') or 20)), 'info': E.info(), 'paused': E.bg_hold('gen'), 'pby': E.bg_by('gen'),
                             'now': time.time(), 'wait': getattr(E, 'gen_wait', ''), 'wait_t': getattr(E, 'gen_wait_t', 0), 'cexe': E.comfy_can(), 'cauto': bool(E.cfg.get('comfy_autostart')), 'crh': E.cfg.get('comfy_restart_h'), 'crs': bool(getattr(E, '_comfy_rs_busy', False)), 'qsum': E.gen_qsum(), 'cdown': bool(E.comfy_st.get('t') and not E.comfy_st.get('url')), 'feed': E.igdl().feed(int(req.q('fs') or 0)) if req.q('fs') else None, 'upm': E.up_methods(), 'need': E.need_list(), 'hjs': E.helper_feed()}   # upm：V0.4.86 ✨ 放大到 4K 有哪幾種（NVIDIA RTX 節點有沒有裝）；need：V0.4.89 ⬇ 排隊的工作還缺哪些模型（倒數、下載進度）
        if req.q('full'): out.update(wfs=E.gen_workflows(), wf=E.cfg.get('gen_wf'), mp=E.cfg.get('gen_mp'), spd={k: round(v[0]) for k, v in E._wf_speed().items()}, stars={r[0]: [round(r[1], 1), r[2]] for r in E.db.q('SELECT wf, AVG(vote), COUNT(*) FROM gen_jobs WHERE vote>0 AND deleted=0 GROUP BY wf')}, lineup={n: {'steps': st, 'lic': lic, 'note': note} for n, _t, st, lic, note in E.LINEUP})
        return jresp(out)

    def api_gen_upload(self, req):
        if (e_ := _nobody(req, '照片')): return e_
        try: return jresp({'ok': True, 'img': self.E().gen_save_input(req.body, '手機' + (f'，影片第 {req.q("tag")[1:].lstrip("0") or 0} 格' if req.q('tag') else ''), req.q('tag') or '')})
        except Exception as ex: return self._gen_err(ex)

    def api_vframe(self, req):   # V0.4.21 影片抽一格（例如拿來偵測姿勢）：生圖照片裡的影片＋第幾秒 → 存成一張照片
        E = self.E(); nm = str(req.q('img') or ''); p = E.data / 'inputs' / nm
        if not re.fullmatch(r'[\w.\-]+', nm) or not p.is_file(): return jresp({'ok': False, 'message': '找不到這支影片'})
        try:
            I = E.video_info(p); t = max(0.0, min(float(req.q('t') or 0), max(0.0, I['dur'] - 0.05)))
            b = E.video_frame(p, int(t * I['fps']), I['fps'], side=1280)
            return jresp({'ok': True, 'img': E.gen_save_input(b, f'{p.stem[:20]} 第 {t:.1f} 秒'), 'dur': I['dur']})
        except Exception as ex: return self._gen_err(ex)

    def api_vtrim(self, req):   # V0.4.25 ✂ 影片剪片段：從第幾秒開始、取幾秒（短一點省顯示卡記憶體、比較容易成功）
        E = self.E(); d = req.json() or {}; nm = str(d.get('img') or ''); p = E.data / 'inputs' / nm
        if not re.fullmatch(r'[\w.\-]+', nm) or not p.is_file(): return jresp({'ok': False, 'message': '找不到這支影片'})
        try:
            I = E.video_info(p); st = max(0.0, min(float(d.get('s') or 0), max(0.0, I['dur'] - 0.5))); du = max(0.5, min(float(d.get('d') or 5), I['dur'] - st, 600.0))
            ff = E._ffmpeg()
            if not ff: return jresp({'ok': False, 'message': '找不到 ffmpeg'})
            import tempfile, subprocess as sp
            out = Path(tempfile.mkdtemp()) / 'cut.mp4'
            r = sp.run([str(ff), '-v', 'error', '-y', '-ss', f'{st:.3f}', '-i', str(p), '-t', f'{du:.3f}', *(['-r', '16'] if d.get('f16') else []), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', str(out)],
                       capture_output=True, timeout=600, stdin=sp.DEVNULL, **({'creationflags': 0x08000000} if os.name == 'nt' else {}))
            if not out.is_file() or out.stat().st_size < 1000: return jresp({'ok': False, 'message': '剪不出來：' + r.stderr.decode('utf-8', 'replace')[-200:]})
            nm2 = E.gen_save_input(out.read_bytes(), f'{p.stem[:20]} 第 {st:.1f}～{st + du:.1f} 秒')
            try: out.unlink(); out.parent.rmdir()
            except Exception: pass
            return jresp({'ok': True, 'img': nm2, 's': st, 'd': du, 'dur': I['dur']})
        except Exception as ex: return self._gen_err(ex)

    def api_dl2gen(self, req):   # V0.4.20 「⬇ 下載」的檔（影片、照片）直接放進生圖（例如當跳舞影片）
        p = self.E().igdl().file(str((req.json() or {}).get('f') or ''))
        if not p: return jresp({'ok': False, 'message': '找不到這個檔'})
        try: return jresp({'ok': True, 'img': self.E().gen_save_input(Path(p).read_bytes(), '下載：' + Path(p).stem[:30])})
        except Exception as ex: return self._gen_err(ex)

    def api_gen_run(self, req):
        E = self.E(); d = req.json()
        try:
            import itertools
            P = d.get('params') if isinstance(d.get('params'), dict) else None; ids = []
            lane = str(d.get('lane') or '')                                   # V0.4.76 指定算哪台：''自動／'local'這台／幫手網址
            slots = [[str(x) for x in (sl or []) if x] for sl in (d.get('slots') or []) if isinstance(sl, list)]
            up = d.get('up') if isinstance(d.get('up'), dict) else None       # V0.4.86 ✨ 做完放大到 4K（只有出圖片的流程；出影片的不理）
            if up and next((w for w in E.gen_workflows() if w['name'] == d.get('wf')), {}).get('video_out'): up = None
            if up:
                try: sd = int(up.get('side') or 0)
                except (TypeError, ValueError): sd = 0
                up = {'how': up.get('how') if up.get('how') in ('rtx', 'svr') else 'auto', 'side': max(1024, min(8192, sd or E.UP_SIDE))}
            hd = d.get('hand') if isinstance(d.get('hand'), dict) else None   # V0.5.19 ✋ 做完修手腳（只有出圖片的流程）
            if hd and next((w for w in E.gen_workflows() if w['name'] == d.get('wf')), {}).get('video_out'): hd = None
            if hd: hd = {'m': hd.get('m') if hd.get('m') in ('q25', 'q21', 'f3') else 'q25', 'feat': [x for x in ('hand', 'foot') if x in (hd.get('feat') or [])] or ['hand', 'foot']}
            def chain_of(ch):                                                  # 沒有別的接力：做完就放大；圖片分兩步（mix2）：帶到第二步，最後才放大；其他接力（接影片的）不加
                ch = ch if isinstance(ch, dict) and ch.get('kind') else None
                if hd: return {'kind': 'hand', 'hand': hd, 'up': up} if ch is None else dict(ch, up=up, hand=hd) if ch.get('kind') == 'mix2' else ch
                if not up: return ch
                if ch is None: return {'kind': 'up', 'up': up}
                return dict(ch, up=up) if ch.get('kind') == 'mix2' else ch
            if slots and all(slots):                                            # 好幾格照片（圖一、圖二…）：每格可以多張 → 每種組合各排一次
                k_ = 1
                for sl in slots: k_ *= len(sl)
                if k_ > 5000: raise ValueError(f'這樣搭配起來是 {k_} 張，一次最多 5000 張（怕不小心選錯），先少選一點')   # V0.5.10 以前超過 500 的會默默丟掉
                combos = list(itertools.product(*slots))
                MK = d.get('masks') if isinstance(d.get('masks'), dict) else {}            # V0.2.47 合併也可以只改圖一的某一塊（例如只換衣服那塊，臉和背景一個像素都不動）
                for c in combos: ids += E.gen_add(d.get('wf'), d.get('prompt', ''), c[0], d.get('neg', ''), int(d.get('n') or 1), '手機', params=P, imgs=list(c), mask=str(MK.get(c[0]) or ''), chain=chain_of(d.get('chain') if isinstance(d.get('chain'), dict) and (len(combos) == 1 or d['chain'].get('kind') == 'mix2') else None), lane=lane)   # V0.4.42 🎤 產品介紹：合併好接著做影片。V0.4.85 mix2（圖片分兩步）每一組都接
                imgs = combos
            else:
                imgs = [str(x) for x in d.get('imgs') or [] if x]
                if len(imgs) > 5000: raise ValueError(f'這樣是 {len(imgs)} 張，一次最多 5000 張，先少選一點')
                imgs = imgs or [d.get('img', '')]       # 批量：每張照片各排一次，提示詞一樣
                MK = d.get('masks') if isinstance(d.get('masks'), dict) else {}            # V0.1.90 🖌 每張照片自己的遮罩
                for im in imgs: ids += E.gen_add(d.get('wf'), d.get('prompt', ''), im, d.get('neg', ''), int(d.get('n') or 1), '手機', params=P, mask=str(MK.get(im) or ''), cue=str(d.get('cue') or ''), ref=str(d.get('ref') or ''), chain=chain_of(d.get('chain') if isinstance(d.get('chain'), dict) else None), lane=lane)
            try: jn = int(d.get('join') or 0)
            except (TypeError, ValueError): jn = 0
            for k_ in range(0, len(ids), E.BATCH): E.gen_set_batch(ids[k_:k_ + E.BATCH] + ([jn] if jn > 0 and not k_ else []))   # V0.5.10 很多的時候 500 張一組（1～500、501～1000…）                    # V0.1.92 「🔁 兩個都跑」：兩個流程的工作收成同一批（歷史紀錄放在一起）
            if len(imgs) > 1: E.log.w(f'📱 手機：批量 {len(imgs)} 組照片 → {len(ids)} 個工作')
            self._gen_refresh(); say = E.gen_run_say(ids)
            extra = (f'（{len(imgs)} 張照片）' if len(imgs) > 1 else '') + (f'，分成 {-(-len(ids) // E.BATCH)} 組' if len(ids) > E.BATCH else '') + ('，做好會接著修手腳' if hd else '') + ('，做好會自動放大到 4K' if up else '')
            return jresp({'ok': True, 'ids': ids, 'message': say + extra})
        except Exception as ex: return self._gen_err(ex)

    def api_cmp(self, req):
        """🧪 比較。GET ?a=rows（每個流程）／runs（以前的比較）／run&id=。POST {a:'start', imgs, prompt, wfs, n, same_seed, params}／{a:'dl', wfs}／{a:'vote', id, v}."""
        E = self.E()
        try:
            if req.method == 'POST':
                d = req.json(); a = d.get('a')
                if a == 'start':
                    rid, ids, skip = E.cmp_start(d.get('imgs'), d.get('prompt', ''), d.get('wfs'), int(d.get('n') or 1), d.get('same_seed', True) is not False, d.get('params'), d.get('neg', ''), d.get('cols'), vid=str(d.get('vid') or ''))
                    self._gen_refresh(); return jresp({'ok': True, 'id': rid, 'ids': ids, 'skip': skip, 'message': f'🧪 比較 {rid}：排好 {len(ids)} 張' + (f'（跳過 {len(skip)} 個）' if skip else '')})
                if a == 'setdef':   # V0.4.78 冠軍設成換人預設
                    wf = E.cmp_make_default(int(d.get('id') or 0)); self._gen_refresh(); return jresp({'ok': True, 'wf': wf, 'message': f'冠軍「{wf}」設成換人的預設流程了'})
                if a == 'dl': n = E.cmp_dl([str(x) for x in d.get('wfs') or []]); return jresp({'ok': True, 'n': n, 'message': f'開始下載 {n} 個模型（一個一個下載，進度在每一列和「🖥 背景」）' if n else '勾的流程模型都有了'})
                if a == 'vote': return jresp({'ok': True, 'v': E.cmp_vote(d.get('id'), d.get('v'))})
                if a == 'stop': n = E.cmp_stop(int(d.get('id') or 0)); self._gen_refresh(); return jresp({'ok': True, 'message': f'停掉了 {n} 個（做好的都留著）'})
                if a == 'del': n = E.cmp_del(int(d.get('id') or 0)); self._gen_refresh(); return jresp({'ok': True, 'message': f'刪掉了（{n} 筆放進回收桶，30 天內可以還原）'})
                if a == 'retry':
                    ids, err = E.cmp_retry(int(d.get('id') or 0)); self._gen_refresh()
                    return jresp({'ok': bool(ids) or not err, 'message': (f'重跑 {len(ids)} 張' if ids else '沒有失敗的') + (f'（{len(err)} 個排不進去：{err[0]}）' if err else '')})
                return jresp({'ok': False, 'message': '不認得的動作'}, 400)
            a = req.q('a', 'rows')
            if a == 'runs': return jresp({'ok': True, 'runs': E.cmp_runs()})
            if a == 'recent':                                                    # 最近用過的照片（電腦上已經有，不用再上傳）
                L = []
                for r in E.db.q("SELECT img, imgs, ref FROM gen_jobs WHERE img<>'' AND deleted=0 ORDER BY id DESC LIMIT 400"):   # V0.2.50 也算圖二、參考圖
                    try: X = [r[0]] + [x for x in json.loads(r[1] or '[]') if x] + ([r[2]] if r[2] else [])
                    except Exception: X = [r[0]]
                    for im in X:
                        if im and im not in L and not E.is_video_name(im) and (E.data / 'inputs' / im).is_file(): L.append(im)
                    if len(L) >= 30: break
                return jresp({'ok': True, 'imgs': L})
            if a == 'run': return jresp(dict(E.cmp_run(int(req.q('id', '0') or 0)), ok=True))
            if a == 'swaps': return jresp({'ok': True, 'swaps': E.swap_methods(), 'default': E.cfg.get('swap_default') or ''})   # V0.4.78 換人比較：有哪些換人流程、現在的預設
            return jresp({'ok': True, 'rows': E.cmp_rows(), 'disk': E.disk_free()})
        except Exception as ex: return self._gen_err(ex)

    def api_mdl(self, req):
        """🧩 模型檔：GET 清單；POST {a:'del', path}."""
        E = self.E()
        try:
            if req.method == 'POST':
                d = req.json()
                if d.get('a') == 'slim_plan': return jresp(dict(E.slim_plan(d.get('extra') or []), ok=True))
                if d.get('a') == 'slim':
                    n, fr, err = E.slim_do(d.get('extra') or []); return jresp({'ok': not err, 'message': f'收掉 {n} 個流程、省下 {fr / 1e9:.1f} GB' + (f'（{len(err)} 個沒刪成功：{err[0]}）' if err else '')})
                if d.get('a') == 'cplan': return jresp(dict(E.clean_plan(d.get('m'), d.get('days')), ok=True))   # V0.5.08 🧹 一鍵清理
                if d.get('a') == 'cdo': return jresp({'ok': True, 'message': E.clean_do(d.get('m'), d.get('files'))})
                if d.get('a') == 'arch_plan': return jresp(dict(E.arch_plan([str(x) for x in d.get('names') or []]), ok=True))   # V0.4.88 📦 封存
                if d.get('a') == 'arch': return jresp(E.arch_do([str(x) for x in d.get('names') or []], [str(x) for x in d.get('ms') or []]))
                if d.get('a') == 'back': return jresp(E.arch_back([str(x) for x in d.get('names') or []], [str(x) for x in d.get('ms') or []]))
                if d.get('a') == 'del' and 'm' in d: return jresp({'ok': True, 'message': E.mdl_del_on(d.get('m'), d.get('name'), d.get('kind'), d.get('path'))})   # V0.4.89 🗑 每一台各一顆刪除
                if d.get('a') == 'del': sz = E.mdl_del(d.get('path')); return jresp({'ok': True, 'freed': sz, 'message': f'刪掉了，省下 {sz / 1e9:.1f} GB'})
                if d.get('a') == 'cadd': return jresp({'ok': True, 'file': E.mdl_custom_add(d.get('file'), d.get('folder'), d.get('url'), d.get('auto') is not False), 'message': '加好了'})
                if d.get('a') == 'cdel': return jresp({'ok': True, 'message': E.mdl_custom_del(d.get('file'))})
                if d.get('a') == 'cdl': return jresp({'ok': True, 'message': E.mdl_custom_dl(d.get('file'), d.get('m'))})
                return jresp({'ok': False, 'message': '不認得的動作'}, 400)
            AR = E._arch(); return jresp(dict(E.mdl_all(), ok=True, custom=E.mdl_custom(), folders=list(E.MDL_FOLDERS), wfs=[{'name': w['name'], 'arch': (AR.get(w['name']) or {}).get('m') or [], 'hide': bool(w.get('hide')), 'video_out': bool(w.get('video_out')), 'kinds': w.get('kinds') or []} for w in E.gen_workflows()]))
        except Exception as ex: return self._gen_err(ex)

    def api_prompts(self, req):
        """常用提示詞。POST {a:'save'|'del', p}."""
        E = self.E()
        if req.method == 'POST':
            d = req.json()
            if d.get('a') in ('rsave', 'rdel'): E.recipe_save(d.get('r') or {}, d.get('a') == 'rsave')
            else: E.prompt_save(str(d.get('p') or ''), d.get('a') != 'del')
        return jresp(dict(E.prompts(), recipes=E.recipes(), ok=True))

    def api_diag(self, req):
        try: return jresp({'ok': True, 'items': self.E().diag()})
        except Exception as ex: return self._gen_err(ex)

    def api_gen_act(self, req):
        """a＝cancel／rerun／reuse（拿結果當新照片）／hide（從清單移除，檔案留著）."""
        E = self.E(); d = req.json(); a = d.get('a'); jid = d.get('id')
        try:
            if a == 'cancel': r = {'ok': E.gen_cancel(jid)}
            elif a == 'restart':                                               # V0.3.42 卡住：中斷、清記憶體、放回排隊
                J = E.gen_active.get(jid)
                if J: J['restart'] = True
                r = {'ok': bool(J), 'message': '中斷、清記憶體後重新排（幾秒）' if J else '這個沒有在跑'}
            elif a == 'launch': r = E.comfy_launch('手機按的')                       # V0.3.62
            elif a == 'crestart': r = E.comfy_restart('手機按的')                    # V0.3.72 🔄 重開 ComfyUI
            elif a == 'crdaily': E.cfg.set('comfy_restart_h', max(0, min(168, int(d.get('h') or 0)))); r = {'ok': True, 'message': ('每 %d 小時趁空檔重開 ComfyUI' % int(d.get('h') or 0)) if d.get('h') else '不自動重開 ComfyUI'}
            elif a == 'autostart': E.cfg.set('comfy_autostart', bool(d.get('on'))); r = {'ok': True, 'message': '連不到 ComfyUI 1 分鐘就自動打開／重開：' + ('開' if d.get('on') else '關')}
            elif a == 'recheck':                                               # V0.3.45 連不到 ComfyUI：馬上再找一次
                st = E.comfy_status(force=True); r = {'ok': st['ok'], 'message': ('✔ 連上 ComfyUI 了，繼續做' if st['ok'] else '還是連不到：' + (st.get('err') or ''))}
            elif a == 'cancel_many': r = E.gen_cancel_many(d.get('batch') or 0, bool(d.get('run')))   # V0.3.39 批量取消
            elif a == 'fix': return jresp(dict(E.fix_info(jid), ok=True))        # V0.5.10 🔧 缺的模型：哪台有、哪台沒有
            elif a == 'fixdir': return jresp({'ok': True, 'message': E.src_dir_set(d.get('path'), add=True)})
            elif a == 'fixget': E.dl_add([str(d.get('file') or '')]); return jresp({'ok': True, 'message': '3060 開始抓了'})
            elif a == 'rerun3': ids = E.gen_rerun(jid, '手機', lane='local'); r = {'ok': True, 'ids': ids, 'message': '排好了，用 3060 跑'}
            elif a == 'rerun4':                                                # V0.5.10 失敗的這個改用 4080 跑：缺的模型它自己跟 3060 拿
                u = next(iter(sorted(E._helper_urls())), '')
                if not u: return jresp({'ok': False, 'message': '還沒加 4080：到「兩台GPU」加入'})
                ids = E.gen_rerun(jid, '手機', lane=u); r = {'ok': True, 'ids': ids, 'message': '排給 4080 了。缺模型的話，「製作中」會看到它跟 3060 拿，拿完自己開始'}
            elif a == 'rerun':
                ids = E.gen_rerun(jid, '手機', n=d.get('n') or 1); E.gen_set_batch(ids); r = {'ok': True, 'ids': ids, 'message': f'再排了 {len(ids)} 張（不同的隨機種子）'}
            elif a == 'other':
                wf = str(d.get('wf') or ''); r = {'ok': True, 'ids': E.gen_rerun(jid, '手機', wf=wf, params=d.get('params') or {}), 'message': f'用「{wf}」排好了，做好在下面／歷史紀錄'}
            elif a == 'reuse':
                r = {'ok': True, 'img': E.gen_reuse(jid, d.get('idx') or 0)}
                mr = E.db.one('SELECT mask FROM gen_jobs WHERE id=?', (int(jid),)); r['mask'] = (mr[0] if mr else '') or ''   # V0.2.04 局部改的結果再改：帶著同一個遮罩
            elif a == 'hide': r = {'ok': E.gen_hide(jid)}
            elif a == 'top': r = {'ok': E.gen_top(jid), 'message': '⏫ 下一個就做它'}
            elif a == 'gif': r = {'ok': True, 'file': E.gen_gif(str(d.get('f') or ''), int(d.get('w') or 480))}
            elif a in ('upscale', 'interp'): ids, m = E.gen_post(jid, d.get('idx') or 0, a, '手機'); r = {'ok': True, 'ids': ids, 'message': m + '，做好在歷史紀錄'}
            else: return jresp({'ok': False, 'message': '不認得的動作'}, 400)
            E.log.w(f'📱 手機：生圖 {a} #{jid}'); self._gen_refresh(); return jresp(r)
        except Exception as ex: return self._gen_err(ex)

    def api_wf_lab(self, req):   # V0.4.94 🧪 實驗區：檢查匯入的流程、貼模型連結
        d = req.json() or {}
        try:
            E = self.E()
            if d.get('a') == 'link': E.model_link(d.get('file'), d.get('url'), str(d.get('folder') or ''))
            if d.get('a') == 'pos': E.wf_pos(str(d.get('wf') or ''), d.get('n'), d.get('t')); self._gen_refresh()
            if d.get('a') == 'slot': E.wf_title(str(d.get('wf') or ''), d.get('i'), d.get('title')); self._gen_refresh()
            if d.get('a') == 'hf': r = E.hf_test(d.get('file'), d.get('tok')); return jresp({'ok': r[0], 'message': r[1], 'page': r[2]})
            if d.get('a') == 'graph': return jresp(dict(E.wf_graph(str(d.get('wf') or ''), d.get('params')), ok=True))
            if d.get('a') == 'codes': return jresp({'ok': True, 'items': E.ecodes()})
            if d.get('a') == 'stat': return jresp({'ok': True, 'items': E.fast_stat([str(x) for x in d.get('names') or []][:8])})
            if d.get('a') == 'del':                                                 # 只搬到 workflows\\_old，找得回來
                p = E.gen_wf_path(str(d.get('wf') or ''))
                if not p or not p.exists(): return jresp({'ok': False, 'message': '找不到這個流程'})
                bk = E.data / 'workflows' / '_old'; bk.mkdir(exist_ok=True); p.replace(bk / f'{p.stem}_{time.strftime("%Y%m%d_%H%M%S")}.json'); self._gen_refresh(); return jresp({'ok': True, 'message': '拿掉了（搬到 workflows\\_old）'})
            return jresp(dict(E.wf_check(str(d.get('wf') or '')), ok=True))
        except Exception as ex: return self._gen_err(ex)

    def api_gen_wf(self, req):
        """上傳流程 JSON（ComfyUI 一般存檔或 Export (API) 都可以）."""
        if (e_ := _nobody(req, '檔案')): return e_
        try:
            E = self.E(); p = E.gen_wf_path(re.sub(r'\.(json|png)$', '', req.q('name') or 'workflow', flags=re.I)); new = not (p and p.exists()); nm = E.gen_wf_save(req.q('name') or 'workflow', req.body)
            if new: E.wf_fav(nm)                                              # V0.5.06 自己匯入的放「我的最愛」
            self._gen_refresh(); return jresp({'ok': True, 'name': nm, 'message': f'已匯入流程「{nm}」'})
        except Exception as ex: return self._gen_err(ex)

    # ---- V0.5.06 📤 輸出工作流、📁 Document、⭐ 我的最愛
    def api_wf_export(self, req):
        """{items:[{wf, prompt, neg, params} | {up: true}], text} 或 {job: 歷史編號, text} → 打包成 ZIP 放進 Document."""
        import wfkit
        E = self.E(); d = req.json() or {}
        try:
            it = [x for x in (d.get('items') or []) if isinstance(x, dict)]; note = []; nm = ''
            if d.get('job'):
                r = E.db.one('SELECT * FROM gen_jobs WHERE id=?', (int(d['job']),))
                if not r: return jresp({'ok': False, 'message': '找不到這一筆'})
                try: P = json.loads(r['params'] or '{}')
                except Exception: P = {}
                it = [{'wf': r['wf'], 'prompt': r['prompt'] or '', 'neg': r['neg'] or '', 'params': P, 'seed': r['seed'], 'fix': True}]
                if r['ref']: note.append('那一次另外帶了一張參考圖，這份檔沒有接那一張')
                if r['mask']: note.append('那一次是「只改塗到的地方」，這份檔會改整張')
            up = any(x.get('up') for x in it); it = [x for x in it if not x.get('up')]; nm = str(it[0].get('wf') or '') if it else ''
            if up and it:
                p = E.gen_wf_path(E.RTX_UP)
                try: wfkit.one(E, wfkit.getter(E, E.comfy_status()), {'wf': E.RTX_UP}); it.append({'wf': E.RTX_UP, 'name': '放大到4K'})
                except Exception: note.append('放大到 4K 那一步沒有放進去（3060 的 ComfyUI 沒開，或沒裝那個擴充）')
            n, no = wfkit.export(E, {'items': it, 'text': d.get('text') is not False, 'name': nm}); return jresp({'ok': True, 'name': n, 'notes': list(dict.fromkeys(note + no))})
        except Exception as ex: return self._gen_err(ex)

    def api_document(self, req):
        import wfkit
        E = self.E()
        try:
            if req.q('look'): return jresp(dict(wfkit.doc_look(E, req.q('look')), ok=True))
            return jresp({'ok': True, 'items': wfkit.doc_list(E), 'dir': str(wfkit.docs(E))})
        except Exception as ex: return self._gen_err(ex)

    def api_docget(self, req):
        import wfkit
        try: p = wfkit.doc_path(self.E(), req.q('name') or ''); return Resp(200, p.read_bytes(), 'application/zip', {'Content-Disposition': "attachment; filename*=UTF-8''" + urllib.parse.quote(p.name)})
        except Exception as ex: return self._gen_err(ex)

    def api_wf_pack(self, req):
        """📥 收一包（ZIP／JSON／PNG，或 Document 裡的 {doc}）→ 列出裡面有哪些工作流，等使用者勾."""
        import wfkit, comfy
        E = self.E()
        try:
            if req.q('name') is None or not req.q('name'):
                d = req.json() or {}; nm = str(d.get('doc') or '')
                if d.get('pc'): nm, data = wfkit.pc_get(E, d['pc'])                # V0.5.09 3060 電腦上的
                else: data = wfkit.doc_path(E, nm).read_bytes()
            else:
                if (e_ := _nobody(req)): return e_
                nm, data = req.q('name'), req.body
            L = wfkit.read_pack(nm, data); K = E.__dict__.setdefault('_packs', {}); i = uuid.uuid4().hex[:12]; K[i] = L
            while len(K) > 6: K.pop(next(iter(K)))
            H = {}
            for p in (E.data / 'workflows').glob('*.json'):
                try: H[E._hash(json.loads(p.read_text(encoding='utf-8')))] = p.stem
                except Exception: pass
            return jresp({'ok': True, 'id': i, 'items': [{'i': k, 'name': x['name'], 'err': x['err'], 'nodes': x['nodes'], 'exists': bool(E.gen_wf_path(x['name']).exists()), 'same': bool(x['data']) and E._hash(json.loads(x['data'])) in H} for k, x in enumerate(L)]})
        except Exception as ex: return self._gen_err(ex)

    def api_pc_wf(self, req):
        """V0.5.09 📂 3060 電腦上有哪些工作流（GET）；拿其中一個（GET id=）；多看一個資料夾（POST dir）."""
        import wfkit
        E = self.E()
        try:
            if req.method == 'POST': return jresp({'ok': True, 'message': wfkit.pc_dir_set(E, (req.json() or {}).get('dir'))})
            if req.q('id'): return Resp(200, wfkit.pc_get(E, req.q('id'))[1], 'application/octet-stream')
            return jresp(dict(wfkit.pc_list(E), ok=True))
        except Exception as ex: return self._gen_err(ex)

    def api_wf_fav(self, req):
        E = self.E(); d = req.json() or {}; a = d.get('a'); wf = str(d.get('wf') or '')
        try:
            if a == 'add':
                L = (E.__dict__.get('_packs') or {}).get(str(d.get('id') or ''))
                if not L: return jresp({'ok': False, 'message': '這包放太久了，再選一次檔案'})
                N = E.wf_add([(L[i]['name'], L[i]['data']) for i in d.get('pick') or [] if isinstance(i, int) and 0 <= i < len(L) and L[i]['data']], str(d.get('cat') or '')); self._gen_refresh(); return jresp({'ok': True, 'names': N})
            if a == 'ren': n = E.wf_rename(wf, d.get('name')); self._gen_refresh(); return jresp({'ok': True, 'name': n, 'message': '改好了'})
            if a == 'cat': E.wf_fav(wf, True, str(d.get('cat') or '')); return jresp({'ok': True, 'name': wf, 'message': '分好了'})
            if a in ('on', 'off'): E.wf_fav(wf, a == 'on'); return jresp({'ok': True, 'name': wf, 'message': '移好了'})
            if a == 'del':
                p = E.gen_wf_path(wf)
                if not p or not p.exists() or p.stem not in E.wf_favs(): return jresp({'ok': False, 'message': '「我的最愛」裡沒有這個'})
                bk = E.data / 'workflows' / '_old'; bk.mkdir(exist_ok=True); p.replace(bk / f'{p.stem}_{time.strftime("%Y%m%d_%H%M%S")}.json'); E.wf_fav(wf, False); self._gen_refresh(); return jresp({'ok': True, 'message': '拿掉了（在 _old 找得回來）'})
            return jresp({'ok': False, 'message': '不知道要做什麼'}, 400)
        except Exception as ex: return self._gen_err(ex)

    def api_wf_grok(self, req):
        """V0.5.12 Grok 研發：跟我的最愛同一套動作，清單記在 wf_grok。"""
        E = self.E(); d = req.json() or {}; a = d.get('a'); wf = str(d.get('wf') or '')
        try:
            if a == 'add':
                L = (E.__dict__.get('_packs') or {}).get(str(d.get('id') or ''))
                if not L: return jresp({'ok': False, 'message': '這包放太久了，再選一次檔案'})
                N = []
                for i in d.get('pick') or []:
                    if not (isinstance(i, int) and 0 <= i < len(L) and L[i]['data']): continue
                    b = E.gen_wf_path(L[i]['name']).stem; n = b; k = 2
                    while E.gen_wf_path(n).exists(): n = f'{b} ({k})'; k += 1
                    n = E.gen_wf_save(n, L[i]['data']); E.wf_grok(n, True); N.append(n)
                self._gen_refresh(); return jresp({'ok': True, 'names': N})
            if a == 'ren': n = E.wf_rename(wf, d.get('name')); self._gen_refresh(); return jresp({'ok': True, 'name': n, 'message': '改好了'})
            if a in ('on', 'off'): E.wf_grok(wf, a == 'on'); return jresp({'ok': True, 'name': wf, 'message': '移好了'})
            if a == 'del':
                p = E.gen_wf_path(wf)
                if not p or not p.exists() or p.stem not in E.wf_groks(): return jresp({'ok': False, 'message': '「Grok 研發」裡沒有這個'})
                bk = E.data / 'workflows' / '_old'; bk.mkdir(exist_ok=True); p.replace(bk / f'{p.stem}_{time.strftime("%Y%m%d_%H%M%S")}.json'); E.wf_grok(wf, False); self._gen_refresh(); return jresp({'ok': True, 'message': '拿掉了（在 _old 找得回來）'})
            return jresp({'ok': True, 'items': E.wf_groks()})
        except Exception as ex: return self._gen_err(ex)

    def api_gen_tpl(self, req):
        """從 ComfyUI 內建的官方範本做流程：?tpl=範本名稱&name=流程名字&force=1（同名換掉）."""
        try:
            E = self.E(); nm = E.gen_from_template(req.q('tpl'), req.q('name') or None, force=bool(req.q('force')))
            self._gen_refresh(); return jresp({'ok': True, 'name': nm, 'message': f'✔ 做好流程「{nm}」'})
        except Exception as ex: return self._gen_err(ex)

    def api_bench(self, req):
        """🔬 拿某一筆紀錄的原圖＋提示詞排一組測速：?id=紀錄編號."""
        try:
            E = self.E(); r = E.db.one('SELECT img, prompt FROM gen_jobs WHERE id=?', (int(req.q('id') or 0),))
            if not r: return jresp({'ok': False, 'message': '找不到這筆'})
            ids, note = E.gen_benchmark(r[0], r[1]); self._gen_refresh()
            return jresp({'ok': True, 'message': f'🔬 排了 {len(ids)} 個測速工作{note}，做完在歷史紀錄同一組看秒數'})
        except Exception as ex: return self._gen_err(ex)

    def api_people(self, req):
        """👤 人物庫：GET 列表；POST ?a=new&name= ／ a=add&code=（body＝照片）／ a=name&code=&name= ／ a=del&code=[&f=照片]."""
        E = self.E(); a = req.q('a')
        try:
            if a == 'new': c = E.people_new(req.q('name')); return jresp({'ok': True, 'code': c, 'message': f'✔ 建好 {c}'})
            if a == 'add':
                if (e_ := _nobody(req, '照片')): return e_
                return jresp({'ok': True, 'f': E.people_add_photo(req.q('code'), req.body)})
            if a == 'name': E.people_save(req.q('code'), req.q('name')); return jresp({'ok': True})
            if a == 'cover':
                P = E.people_get(req.q('code')) or {}; f = req.q('f'); o = [f] + [x for x in P.get('photos') or [] if x != f]
                E.people_save(req.q('code'), order=o); return jresp({'ok': True})
            if a == 'del': E.people_del(req.q('code'), req.q('f') or None); return jresp({'ok': True, 'message': '已刪除（搬到 people\\_old）'})
            return jresp({'ok': True, 'people': E.people_list()})
        except Exception as ex: return self._gen_err(ex)

    def api_gen_params(self, req):
        """這個流程可以調的參數（分組：常用打開、其他收合）."""
        try: return jresp({'ok': True, 'groups': self.E().gen_params(req.q('wf'))})
        except Exception as ex: return self._gen_err(ex)

    def api_models(self, req):
        """GET ?wf=：這個流程要的模型、ComfyUI 有沒有、下載進度。POST {a:'dl', files:[…]}／{a:'cancel', file}."""
        E = self.E()
        if req.method == 'POST':
            d = req.json()
            if d.get('a') == 'dl':
                n = E.dl_add([str(x) for x in d.get('files') or []])
                if d.get('wf'): E.arch_touch('', str(d.get('wf')))            # V0.4.89 封存過的又抓回來：這台不算封存了
                return jresp({'ok': True, 'n': n, 'message': f'開始下載 {n} 個模型' if n else '沒有要下載的'})
            if d.get('a') == 'cancel': return jresp({'ok': E.dl_cancel(str(d.get('file') or ''))})
            if d.get('a') == 'need':                                          # V0.4.89 主頁「還缺模型」那張卡：go＝現在下載、hold＝先不要、stop＝停掉正在抓的
                try: return jresp({'ok': True, 'message': E.need_act(d.get('m'), d.get('wf'), str(d.get('op') or ''), d.get('rate'))})
                except Exception as ex: return self._gen_err(ex)
            return jresp({'ok': False, 'message': '不認得的動作'}, 400)
        try:
            m = str(req.q('m') or '')
            if m and m in E._helper_urls():                                   # V0.4.89 「用哪台算」選了幫手：看的是那一台缺什麼（不是這台）
                h = next((x for x in E.helpers_status() if x['url'] == m), None); nm = next((x['name'] for x in E.arch_machines() if x['id'] == m), '幫手')
                if not h or not h.get('online'): return jresp({'ok': True, 'm': m, 'mn': nm, 'off': True, 'items': []})
                c = E.helper_can(h, req.q('wf')); fs, unk = E._need_files(m, c.get('miss') or []); K = {f['name'] for f in fs}; it = []
                for x in c.get('miss') or []:
                    b = os.path.basename(str(x['file']).replace('\\', '/')); j = E._need_hjob(m, b)
                    it.append({'file': b, 'folder': x.get('folder'), 'ok': False, 'known': b in K, 'size': next((f['size'] for f in fs if f['name'] == b), 0) or x.get('size'), 'live': bool(j and E._hj_live(j))})
                return jresp({'ok': True, 'm': m, 'mn': nm, 'items': it, 'nodes': c.get('nodes') or [], 'err': c.get('err') or '', 'on': E.helper_seen()['on']})
            return jresp({'ok': True, 'items': E.gen_models(req.q('wf')), 'disk': E.disk_free()})   # V0.4.36 順便給硬碟剩多少
        except Exception as ex: return self._gen_err(ex)

    def api_gen_hist(self, req):
        E = self.E()
        try: return jresp(dict(E.gen_history(req.q('q'), req.q('state'), req.q('wf'), int(req.q('offset', '0') or 0), int(req.q('limit', '30') or 30), req.q('view')), ok=True, now=time.time()))
        except Exception as ex: return self._gen_err(ex)

    def api_hist_act(self, req):
        """歷史紀錄：{a: hide|unhide|del|restore|purge, ids: [...]}."""
        E = self.E(); d = req.json(); a = d.get('a')
        if a not in ('hide', 'unhide', 'del', 'restore', 'purge'): return jresp({'ok': False, 'message': '不認得的動作'}, 400)
        n = E.gen_hist_act(d.get('ids') or [], a); E.log.w(f'📱 手機：歷史紀錄 {a} {n} 筆')
        self._ui(lambda: getattr(self.W(), 'hist', None) and self.W().hist.isVisible() and self.W().hist.load(self.W().hist.off))
        return jresp({'ok': True, 'n': n})

    def api_gen_stats(self, req):
        return jresp({'ok': True, 'stats': self.E().gen_stats()})

    def api_zip(self, req):
        """V0.3.12 好幾筆結果打包成一個 zip 下載：?ids=1,2,3."""
        import io, zipfile as _zf
        E = self.E(); ids = [int(x) for x in re.findall(r'\d+', req.q('ids') or '')][:300]
        if not ids: return jresp({'ok': False, 'message': '沒有選'}, 400)
        buf = io.BytesIO(); n = 0
        with _zf.ZipFile(buf, 'w', _zf.ZIP_STORED) as z:
            for r in E.db.q(f'SELECT id, outs FROM gen_jobs WHERE id IN ({",".join("?" * len(ids))})', ids):
                for o in json.loads(r['outs'] or '[]'):
                    p = E.gen_file(o)
                    if p: z.write(str(p), f'{r["id"]}_{p.name}'); n += 1
        if not n: return jresp({'ok': False, 'message': '這些紀錄沒有結果檔'}, 404)
        return Resp(200, buf.getvalue(), 'application/zip', {'Content-Disposition': "attachment; filename*=UTF-8''" + urllib.parse.quote(f'ComfyRemote_{n}張_{time.strftime("%m%d_%H%M")}.zip')})

    def api_gen_prev(self, req):
        try: b = self.E().gen_preview(int(req.q('id') or 0))
        except ValueError: b = None
        if not b: return Resp(204, b'', 'text/plain')
        return Resp(200, b, 'image/png' if b[:4] == b'\x89PNG' else 'image/jpeg', {'Cache-Control': 'no-store'})

    # ---- V0.3.41 🏷 提示詞積木＋📚 整篇範本：存在電腦的 Data\prompt_kit.json（每支手機都看得到同一份）
    def api_pkit(self, req):
        f = Path(self.E().data) / 'prompt_kit.json'
        if req.method != 'POST':
            try: return jresp({'ok': True, **json.loads(f.read_text(encoding='utf-8'))})
            except Exception: return jresp({'ok': True, 'cats': [], 'docs': [], 't': 0})
        d = req.json() or {}
        cats = d.get('cats'); docs = d.get('docs')
        if not isinstance(cats, list) or not isinstance(docs, list): return jresp({'ok': False, 'message': '格式不對'}, 400)
        K = {'cats': [{'id': str(c.get('id') or ''), 'name': str(c.get('name') or '')[:40], 'multi': bool(c.get('multi')), 'each': bool(c.get('each')), 'rand': bool(c.get('rand')),
                       'opts': [{'id': str(o.get('id') or ''), 't': str(o.get('t') or '')[:2000]} for o in (c.get('opts') or [])[:300] if str(o.get('t') or '').strip()]}
                      for c in cats[:100] if str(c.get('name') or '').strip()],
             'docs': [{'id': str(x.get('id') or ''), 'title': str(x.get('title') or '')[:80], 'text': str(x.get('text') or '')[:60000], 't': float(x.get('t') or 0)}
                      for x in docs[:300] if str(x.get('text') or '').strip()], 't': time.time()}
        tmp = f.with_suffix('.tmp')
        try:
            if f.exists(): shutil.copy2(f, f.with_suffix('.bak.json'))                 # 存之前留一份上一版
            tmp.write_text(json.dumps(K, ensure_ascii=False), encoding='utf-8'); os.replace(tmp, f)
        except Exception as ex: return jresp({'ok': False, 'message': f'存不進去：{ex}'}, 500)
        return jresp({'ok': True, **K})

    # ---- V0.3.40 🤝 握手（SortCut／FusionStitch）：右上角 Lv 畫面
    def api_hs(self, req):
        import hslink
        if hslink._S.get('hs') is None: hslink.bind(eng=self.E(), ver=self.version, port=0)   # 沒有桌面視窗（測試）時
        if req.method != 'POST': return jresp(hslink.info())
        return jresp({'ok': False, 'message': '這裡不能調了：到 1060 的「效能調度」調'}, 400)   # V0.4.88 舊的 Lv 拿掉；握手留在背後當保底，只能看

    def api_dispatch(self, req):
        """V0.4.87 🚦 效能調度（公版 v3）。GET /api/dispatch/btn＝公版按鈕要的東西（mode、tip、dot、url；url 帶只能看的金鑰，當場算、不存）；
        GET /api/dispatch＝設定頁看狀態；POST op=set 改中央網址／金鑰／這台是哪一台、op=test 測試連線。金鑰只進不出."""
        import dsplink
        if dsplink._E() is None:                                               # 沒有桌面視窗（測試）時
            dsplink._S['ctx'].update(eng=self.E(), ver=self.version); dsplink._build()
        sub = req.path[len('/api/dispatch'):].strip('/')
        if sub == 'btn': return jresp(dsplink.btn(bool(req.q('griddeck'))))
        if req.method != 'POST': return jresp(dsplink.info())
        d = req.json() or {}; op = str(d.get('op') or 'set')
        if op == 'test': return jresp(dsplink.test(d.get('url')))
        if op == 'set': return jresp(dsplink.set_conf({k: d[k] for k in ('urls', 'key', 'machine') if k in d}))
        return jresp({'ok': False, 'message': '不認得的動作'}, 400)

    # ---- V0.3.36 ☁ 雲端更新（GitHub Releases）：看狀態／檢查／更新／略過／取消
    def api_cloud(self, req):
        import cloudupd
        if not cloudupd.C('ver'): cloudupd.bind(ver=self.version, eng=self.E(), brand=self.brand)   # 沒有桌面視窗（測試）時
        if req.method != 'POST': return jresp(cloudupd.info())
        d = req.json() or {}
        try: self.E().log.w(f"📱 手機：雲端更新 {d.get('op')}" + ('（堅持現在更新）' if d.get('force') else ''))
        except Exception: pass
        return jresp(cloudupd.op(d))

    # ---- V0.3.35 📸 IG 下載（跟 TikLive 一樣）
    def api_igadd(self, req):
        if req.method != 'POST': return jresp({'ok': False, 'message': '要用 POST'}, 400)
        return jresp(self.E().igdl().add(req.body.decode('utf-8', 'ignore')))

    def api_iginfo(self, req): return jresp(self.E().igdl().info())

    def api_outfits(self, req):   # V0.4.16 👗 衣服庫：衣服照片（存在 inputs）＋名字＋分類，點一下當參考圖換衣服
        E = self.E(); f = E.data / 'outfits.json'
        try: L = json.loads(f.read_text(encoding='utf-8'))
        except Exception: L = []
        if req.method != 'POST': return jresp({'ok': True, 'items': L})
        d = req.json() or {}; op = d.get('op')
        if op == 'save':
            img = str(d.get('img') or '')
            if not re.fullmatch(r'[\w.\-]+', img) or not (E.data / 'inputs' / img).is_file(): return jresp({'ok': False, 'message': '找不到這張照片'})
            it = {'id': uuid.uuid4().hex[:10], 'name': str(d.get('name') or '衣服')[:40], 'cat': str(d.get('cat') or '其他')[:20], 'img': img, 't': time.time()}
            L.insert(0, it); msg = f'👗 存進衣服庫「{it["cat"]}」'
        elif op == 'merge':   # V0.4.21 備份還原：加回沒有的（照片要還在這台電腦）
            have = {x.get('id') for x in L}; n = 0
            for x in (d.get('items') or [])[:5000]:
                if isinstance(x, dict) and x.get('id') not in have and re.fullmatch(r'[\w.\-]+', str(x.get('img') or '')) and (E.data / 'inputs' / x['img']).is_file():
                    L.append({k: x.get(k) for k in ('id', 'name', 'cat', 'img', 't')}); n += 1
            msg = f'加回 {n} 件衣服'
        elif op == 'file':   # V0.4.19 從「⬇ 下載」或歷史紀錄的結果存進衣服庫
            src = d.get('src'); fn = str(d.get('f') or '')
            p = E.igdl().file(fn) if src == 'dl' else E.gen_file(fn) if src == 'out' else None
            if not p or not Path(p).is_file(): return jresp({'ok': False, 'message': '找不到這張'})
            img = E.gen_save_input(Path(p).read_bytes(), Path(p).stem[:30])
            it = {'id': uuid.uuid4().hex[:10], 'name': str(d.get('name') or Path(p).stem)[:40], 'cat': str(d.get('cat') or '其他')[:20], 'img': img, 't': time.time()}
            L.insert(0, it); msg = f'👗 存進衣服庫「{it["cat"]}」'
        elif op == 'del': L = [x for x in L if x.get('id') != d.get('id')]; msg = '刪掉了'
        elif op == 'edit':
            for x in L:
                if x.get('id') == d.get('id'):
                    if d.get('name'): x['name'] = str(d['name'])[:40]
                    if d.get('cat'): x['cat'] = str(d['cat'])[:20]
            msg = '改好了'
        else: return jresp({'ok': False, 'message': '不知道要做什麼'})
        tmp = f.with_suffix('.tmp'); tmp.write_text(json.dumps(L, ensure_ascii=False), encoding='utf-8'); os.replace(tmp, f)
        return jresp({'ok': True, 'message': msg, 'items': L})

    def api_poses(self, req):   # V0.4.06 🦴 骨架庫：存在電腦 Data\poses.json，每支手機都看得到
        E = self.E(); f = E.data / 'poses.json'
        try: L = json.loads(f.read_text(encoding='utf-8'))
        except Exception: L = []
        if req.method != 'POST': return jresp({'ok': True, 'items': L})
        d = req.json() or {}; op = d.get('op')
        if op == 'save':
            P = d.get('P')
            if not (isinstance(P, list) and len(P) == 18 and all(isinstance(q, list) and len(q) == 3 for q in P)): return jresp({'ok': False, 'message': '骨架資料不對'})
            th = str(d.get('th') or '')
            if not th.startswith('data:image/') or len(th) > 200_000: th = ''
            X = {}
            for k, n in (('rh', 21), ('lh', 21), ('face', 70)):   # V0.4.13 手指、臉（相對手腕／鼻子的位置）
                v = (d.get('X') or {}).get(k) if isinstance(d.get('X'), dict) else None
                if isinstance(v, list) and len(v) == n and all(isinstance(q, list) and len(q) == 3 for q in v): X[k] = [[round(float(t), 1) for t in q] for q in v]
            it = {'id': uuid.uuid4().hex[:10], 'name': str(d.get('name') or '姿勢')[:40], 'cat': str(d.get('cat') or '其他')[:20], 'P': [[round(float(v), 1) for v in q] for q in P],
                  'cw': int(d.get('cw') or 720), 'ch': int(d.get('ch') or 900), 'th': th, 't': time.time(),
                  'X': X, 'src': (str(d.get('src')) if re.fullmatch(r'[\w.\-]+', str(d.get('src') or '')) and (E.data / 'inputs' / str(d.get('src'))).is_file() else '')}   # V0.4.10 用照片建的：記原圖
            L.insert(0, it); msg = f'💾 存進骨架庫「{it["cat"]}」'
        elif op == 'merge':   # V0.4.15 還原備份：加回沒有的（照 id）
            have = {x.get('id') for x in L}; n = 0
            for x in (d.get('items') or [])[:5000]:
                if not isinstance(x, dict) or x.get('id') in have or not (isinstance(x.get('P'), list) and len(x['P']) == 18): continue
                L.append({k: x.get(k) for k in ('id', 'name', 'cat', 'P', 'cw', 'ch', 'th', 't', 'X', 'src')}); n += 1
            L.sort(key=lambda y: -float(y.get('t') or 0)); msg = f'加回 {n} 個骨架'
        elif op == 'del': L = [x for x in L if x.get('id') != d.get('id')]; msg = '刪掉了'
        elif op == 'edit':
            for x in L:
                if x.get('id') == d.get('id'):
                    if d.get('name'): x['name'] = str(d['name'])[:40]
                    if d.get('cat'): x['cat'] = str(d['cat'])[:20]
            msg = '改好了'
        else: return jresp({'ok': False, 'message': '不知道要做什麼'})
        tmp = f.with_suffix('.tmp'); tmp.write_text(json.dumps(L, ensure_ascii=False), encoding='utf-8'); os.replace(tmp, f)
        return jresp({'ok': True, 'message': msg, 'items': L})

    def api_joblog(self, req):   # V0.4.33 下載一個工作的紀錄（設定＋過程＋每 5 秒的 CPU／記憶體／顯示卡）
        E = self.E()
        try: jid = int(req.q('id') or 0)
        except Exception: jid = 0
        p = E.joblog_path(jid)
        if not jid or not p.is_file(): return jresp({'ok': False, 'message': '這個工作還沒有紀錄（V0.4.33 之後跑的才有）'})
        return Resp(200, p.read_bytes(), 'text/plain; charset=utf-8', {'Content-Disposition': f"attachment; filename=job_{jid}.txt"})

    def api_tts(self, req):   # V0.4.47 🗣 電腦內建語音念稿：GET＝有哪些語音；POST {text, lang, voice, rate} → 存成 WAV
        E = self.E()
        if req.method != 'POST': return jresp({'ok': True, 'voices': E.tts_voices()})
        d = req.json() or {}
        try: nm, dur, v = E.tts(d.get('text'), str(d.get('lang') or 'zh'), str(d.get('voice') or ''), d.get('rate') or 0); return jresp({'ok': True, 'audio': nm, 'dur': dur, 'voice': v})
        except Exception as ex: return self._gen_err(ex)

    def api_sd(self, req):   # V0.4.29 ⚡ Stable 分頁：stable-diffusion.cpp（安裝要按、跑之前讓 ComfyUI 清顯示卡）
        S = self.E().sd()
        if req.method != 'POST': return jresp(S.info())
        d = req.json() or {}
        if d.get('a') in ('install', 'uninstall', 'run'): self.E().log.w(f'📱 手機：Stable {d.get("a")} {d.get("preset") or ""}')
        return jresp(S.act(d))

    def api_tg(self, req):   # V0.4.14 Telegram 登入（api_id／api_hash、手機、驗證碼、兩步驟密碼；只存在電腦，不寫日誌）
        t = self.E().tg()
        if req.method != 'POST': return jresp(t.info())
        return jresp(t.act(req.json() or {}))

    def api_poseimp(self, req):   # V0.4.12 📥 匯入骨架檔：OpenPoses 等下載的 .zip／.json（OpenPose 格式），資料夾名＝分類
        if req.method != 'POST': return jresp({'ok': False}, 400)
        import posedet, zipfile, io
        b = req.body or b''; name = req.q('n') or 'pose.json'; out = []
        def one(nm, raw, cat):
            try: j = json.loads(raw.decode('utf-8-sig', 'ignore'))
            except ValueError: return
            r = posedet.parse(j)
            if r.get('ok'): out.append({'name': re.sub(r'\.json$', '', nm.rsplit('/', 1)[-1], flags=re.I)[:40], 'cat': cat[:20] or '匯入', 'w': r['w'] or 512, 'h': r['h'] or 768, 'kps': r['kps']})
        if b[:2] == b'PK':
            try: z = zipfile.ZipFile(io.BytesIO(b))
            except zipfile.BadZipFile: return jresp({'ok': False, 'message': '壓縮檔壞了'})
            for zi in z.infolist()[:3000]:
                if zi.is_dir() or not zi.filename.lower().endswith('.json') or zi.file_size > 2_000_000: continue
                parts = [x for x in zi.filename.replace('\\', '/').split('/') if x][:-1]
                one(zi.filename, z.read(zi), parts[-1] if parts else '匯入')
        else: one(name, b, '匯入')
        if not out: return jresp({'ok': False, 'message': '裡面找不到 OpenPose 骨架 JSON（要有 pose_keypoints_2d）'})
        return jresp({'ok': True, 'items': out[:2000]})

    def api_posemark(self, req):   # V0.5.03 🦴 照片抓出來的骨架圖：POST 記下來（原照片、關節）；GET ?img= 拿回來（存進骨架庫用）
        E = self.E()
        try:
            if req.method == 'POST': d = req.json() or {}; E.pose_mark(str(d.get('img') or ''), d); return jresp({'ok': True})
            m = E.pose_marks().get(str(req.q('img') or '')); return jresp(dict(m, ok=True)) if m else jresp({'ok': False, 'message': '這張骨架的資料不在了'})
        except Exception as ex: return self._gen_err(ex)

    def api_shared(self, req):
        """V0.5.03 📁 共用資料夾：GET ?p=資料夾&s=排序&q=找名字 ／ ?a=tree ／ ?a=trash；POST ?a=up&p=&n=（body＝照片）；POST {a: mkdir|ren|mv|del|back|purge|use|keep, …}."""
        import shelf
        E = self.E(); S = E.shelf()
        try:
            if req.method != 'POST':
                a = req.q('a')
                if a == 'tree': return jresp({'ok': True, 'dirs': S.tree()})
                if a == 'dups': return jresp({'ok': True, 'groups': S.dups()})
                if a == 'trash': return jresp({'ok': True, 'items': S.trash(), 'days': shelf.KEEP_DAYS})
                return jresp(dict(S.view(req.q('p') or '', req.q('s') or 'new', req.q('q') or ''), ok=True))
            if req.q('a') == 'up':
                if (e_ := _nobody(req, '照片')): return e_
                try: return jresp({'ok': True, 'p': S.add(S.ensure(req.q('p')) if req.q('mk') else req.q('p') or '', req.q('n') or '', req.body)})
                except shelf.Dup as ex: return jresp({'ok': True, 'dup': ex.where})
            d = req.json() or {}; a = d.get('a'); it = [str(x) for x in (d.get('items') or [])][:3000]
            if a == 'have': return jresp({'ok': True, 'have': S.have([x for x in (d.get('files') or []) if isinstance(x, dict)])})
            if a == 'mkdir': return jresp({'ok': True, 'p': S.mkdir(str(d.get('p') or ''), d.get('name')), 'message': '建好了'})
            if a == 'ren': return jresp({'ok': True, 'p': S.rename(str(d.get('p') or ''), d.get('name')), 'message': '改好了'})
            if a == 'mv': n = S.move(it, str(d.get('to') or '')); return jresp({'ok': True, 'n': n, 'message': f'搬了 {n} 個'})
            if a == 'del': n = S.delete(it); return jresp({'ok': True, 'n': n, 'message': f'{n} 個放進回收桶了，{shelf.KEEP_DAYS} 天內可以還原'})
            if a == 'back': n = S.restore(it); return jresp({'ok': True, 'n': n, 'message': f'還原 {n} 個'})
            if a == 'purge': n = S.purge(it); return jresp({'ok': True, 'n': n, 'message': f'永久刪掉 {n} 個'})
            if a == 'use': return jresp({'ok': True, 'imgs': S.use(it, float(d.get('mp') or 0))})
            if a == 'keep':                                                       # 做好的圖存一份進來（歷史那份還在）
                got = []; old = []; to = str(d.get('p') or ''); S.path(to, 'd')
                for f in it[:200]:
                    p = E.gen_file(f) if f.split('/')[0] == 'outputs' else None
                    if p and p.suffix.lower() in shelf.EXT:
                        try: got.append(S.add(to, p.stem, p.read_bytes()))
                        except shelf.Dup as ex: old.append(ex.where)
                n = len(got)
                if not n and old: return jresp({'ok': True, 'n': 0, 'items': [], 'message': f'已經存過了，在「{old[0]}」'})
                if not n: raise shelf.ShelfError('沒有可以存的圖（影片不放這裡）')
                return jresp({'ok': True, 'n': n, 'items': got, 'message': f'📁 {n} 張存到「{to.split("/")[-1] or "最上層"}」'})
            return jresp({'ok': False, 'message': '不知道要做什麼'}, 400)
        except (shelf.ShelfError, OSError) as ex: return jresp({'ok': False, 'message': str(ex) if isinstance(ex, shelf.ShelfError) else f'檔案動不了：{ex.strerror or ex}'})
        except Exception as ex: return self._gen_err(ex)

    def api_pwrite(self, req):   # V0.5.19 ✍ 一句話 → 好幾種寫法。POST {t, n, s, m} 開始；GET ?id= 問好了沒
        import pwriter
        if req.method != 'POST': return jresp(pwriter.poll(self.E(), req.q('id') or ''))
        d = req.json() or {}; t = re.sub(r'\s+', ' ', str(d.get('t') or '')).strip()[:400]
        im = str(d.get('img') or '')
        if im:                                                                 # V0.5.21 👗 補穿著：看圖二寫衣服
            if not re.fullmatch(r'[\w.\-]+', im) or not (self.E().data / 'inputs' / im).is_file() or self.E().is_video_name(im): return jresp({'ok': False, 'message': '找不到這張衣服圖，重新選一次'})
            return jresp(pwriter.start(self.E(), '', 3, '', str(d.get('m') or ''), im))
        if not t: return jresp({'ok': False, 'message': '先寫一句想要的感覺'})
        try: n = max(2, min(10, int(d.get('n') or 5)))
        except (TypeError, ValueError): n = 5
        return jresp(pwriter.start(self.E(), t, n, str(d.get('s') or ''), str(d.get('m') or '')))

    def api_posedet(self, req):   # V0.4.05 🔍 偵測原圖姿勢（ComfyUI 的 DWPose）
        import posedet
        try: return jresp(posedet.pick(self.E(), req.q('img') or '', req.q('m') or ''))
        except Exception as ex: return jresp({'ok': False, 'message': f'抓骨架失敗：{ex}'})

    def api_dlsearch(self, req):   # V0.4.04 打字搜尋 YouTube／B 站／SoundCloud
        return jresp(self.E().igdl().search(req.q('q') or '', req.q('w') or 'yt'))

    def api_ytupd(self, req):   # V0.4.04 馬上更新 yt-dlp（換穩定版／測試版也用這個）
        if req.method != 'POST': return jresp({'ok': False}, 400)
        g = self.E().igdl(); g._yt_force = True
        def go():
            try: g._ytdlp_get()
            except Exception: pass
        threading.Thread(target=go, daemon=True).start()
        return jresp({'ok': True, 'message': '背景更新 yt-dlp 中（約 18MB），1 分鐘內好'})

    def api_nodes(self, req):
        """V0.3.98 🧩 手機一鍵裝 ComfyUI 節點：GET 清單＋進度＋哪些裝好了；POST {id} 或 {id:'custom', repo} 開始裝."""
        import nodes
        E = self.E()
        if req.method == 'POST':
            d = req.json() or {}
            return jresp(nodes.install(E, str(d.get('id') or ''), d.get('repo')))
        r = nodes.info(E); r['have'] = nodes.installed(E) if not r['busy'] else {}
        cn, py = nodes.comfy_paths(E); r['where'] = str(cn or ''); r['py'] = bool(py)
        return jresp(r)

    def api_handoff(self, req):
        """V0.3.92 交辦給 TikLive 的事情處理到哪（設定頁看）."""
        try:
            import buddy
            return jresp({'ok': True, 'items': buddy.handoff_status()})
        except Exception as ex: return jresp({'ok': False, 'message': str(ex), 'items': []})

    def api_ytck(self, req):
        """V0.3.90 ⬇ 下載用的 cookies.txt（私人、要登入的網站用）：GET 看有沒有、POST {v} 存（空的＝刪掉）。只存在這台電腦，不回傳內容."""
        g = self.E().igdl(); p = g._cookies_txt()
        if req.method == 'POST':
            v = str((req.json() or {}).get('v', ''))
            if not v.strip():
                try: p.unlink()
                except Exception: pass
                return jresp({'ok': True, 'message': '刪掉了'})
            if 'Netscape' not in v[:200] and '\t' not in v: return jresp({'ok': False, 'message': '這不像 cookies.txt（要用「Get cookies.txt LOCALLY」之類的擴充功能匯出）'})
            p.write_text(v, encoding='utf-8'); n = sum(1 for l in v.splitlines() if l.count('\t') >= 6)
            return jresp({'ok': True, 'message': f'存好了（{n} 筆）'})
        ok = p.is_file()
        return jresp({'ok': True, 'has': ok, 'msg': f'已存（{time.strftime("%m/%d", time.localtime(p.stat().st_mtime))}）' if ok else '沒有'})

    def api_igshare(self, req):
        """V0.3.85 IG 分享進來：POST {text} 開始下載 → GET ?u=網址|網址&t=開始時間 問好了沒；好了把照片放進生圖的照片（回傳檔名）."""
        E = self.E(); g = E.igdl()
        if req.method == 'POST':
            text = str((req.json() or {}).get('text', ''))
            urls = g.split(text)
            if not urls: return jresp({'ok': False, 'message': '分享進來的東西裡沒有網址'})
            t = time.time(); r = g.add(text)
            return jresp({**r, 'urls': urls, 't': t})
        urls = [u for u in (req.q('u') or '').split('|') if u]; t0 = float(req.q('t') or 0) - 2
        done = {}
        for r in g.st['done']:
            if r.get('url') in urls and r.get('t', 0) >= t0: done[r['url']] = r
        if len(done) < len(urls): return jresp({'ok': True, 'done': False, 'prog': g.st.get('prog'), 'n_done': len(done), 'n': len(urls)})
        imgs, vids, bad = [], 0, []
        for u in urls:
            r = done[u]
            if not r.get('ok'): bad.append(r.get('message') or '下載失敗'); continue
            imgs += r.get('gen_imgs') or []; vids += r.get('vids') or 0
        return jresp({'ok': True, 'done': True, 'imgs': imgs, 'vids': vids, 'message': '；'.join(bad)})

    def api_iglist(self, req): return jresp(self.E().igdl().list())

    def api_igdir(self, req):
        if req.method != 'POST': return jresp({'ok': True, 'dir': str(self.E().igdl()._igdl_dir())})
        return jresp(self.E().igdl().set_dir((req.json() or {}).get('dir', '')))

    def api_igck(self, req):
        g = self.E().igdl()
        if req.method != 'POST': return jresp(g._ig_cookie_info())               # 只回「有沒有存」，不回內容
        d = req.json() or {}; G = g.igs()   # V0.4.17 照搬 YT Download：三個值一起貼，問帳號也過閘門
        if d.get('recheck'): threading.Thread(target=G.whoami, daemon=True).start(); return jresp({**G.info(), 'chk': True})
        r = G.set_ck({k: d.get(k) for k in ('sessionid', 'csrftoken', 'ds_user_id')} if any(d.get(k) for k in ('sessionid', 'csrftoken', 'ds_user_id')) else {'sessionid': d.get('v', '')})
        if r.get('ok') and r.get('set'): threading.Thread(target=G.whoami, daemon=True).start()
        return jresp({**G.info(), **r})

    def api_igthumb(self, req):
        t = self.E().igdl().thumb(req.q('f'))
        if t is None: return Resp(404, b'not found', 'text/plain')
        ct = {'.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4', '.png': 'image/png', '.webp': 'image/webp'}.get(t.suffix.lower(), 'image/jpeg')
        return Resp(200, t.read_bytes(), ct, {'Cache-Control': 'private, max-age=2592000'})

    def api_igfile(self, req):
        p = self.E().igdl().file(req.q('f'))
        if p is None: return Resp(404, b'not found', 'text/plain')
        return self._send_file(req, p)

    def _send_file(self, req, p):
        ct = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.gif': 'image/gif', '.mp4': 'video/mp4', '.webm': 'video/webm', '.mov': 'video/quicktime', '.mkv': 'video/x-matroska'}.get(p.suffix.lower(), 'application/octet-stream')
        H = {'Cache-Control': 'private, max-age=31536000, immutable', 'Accept-Ranges': 'bytes'}
        if req.q('dl'): H['Content-Disposition'] = "attachment; filename*=UTF-8''" + urllib.parse.quote(p.name)
        size = p.stat().st_size; rg = re.match(r'bytes=(\d*)-(\d*)', req.headers.get('range') or '')
        if rg and (rg.group(1) or rg.group(2)):                                # 影片一段一段要（iPhone 一定要這樣才播得了）
            a = int(rg.group(1)) if rg.group(1) else max(0, size - int(rg.group(2))); b = int(rg.group(2)) if rg.group(1) and rg.group(2) else size - 1
            b = min(b, size - 1, a + 8 * 1024 * 1024 - 1)
            if a >= size: return Resp(416, b'', ct, {'Content-Range': f'bytes */{size}'})
            with open(p, 'rb') as f: f.seek(a); data = f.read(b - a + 1)
            H['Content-Range'] = f'bytes {a}-{a + len(data) - 1}/{size}'; return Resp(206, data, ct, H)
        return Resp(200, p.read_bytes(), ct, H)

    def api_img(self, req):
        p = self.E().gen_file(req.q('f'))
        if p is None: return Resp(404, b'not found', 'text/plain')
        if req.q('w') and not req.q('dl'):                                       # V0.1.96 清單用縮圖（省流量、手機滑起來順）
            try: t = self.E().gen_thumb(p, int(req.q('w')))
            except ValueError: t = None
            if t: return Resp(200, t.read_bytes(), 'image/jpeg', {'Cache-Control': 'private, max-age=31536000, immutable'})
        return self._send_file(req, p)
