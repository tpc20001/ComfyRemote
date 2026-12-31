#!/usr/bin/env python3
# ComfyRemote 幫手小程式（放在幫手那台，例如 4080 的 ComfyUI 資料夾，跟 run_nvidia_gpu.bat 同一層）
# 作用：一直去問 3060 的 ComfyRemote 有沒有「下載模型」的工作，有就自己連外網（Hugging Face）
#       把模型抓到這台 ComfyUI 的 models 資料夾，邊下載邊回報進度。照片／影片不經過這裡。
# ・斷線會自己從斷的地方接著抓；沒抓完的檔不會被當成完成。
# ・下載時不讓電腦自動睡著（蓋上螢幕還是會睡）。
# ・之後會跟著 3060 的 ComfyRemote 自己更新，不用再手動換這個檔。
# 只用 Python 內建的東西，不用另外裝套件。用法（整行在手機「🖥 兩台GPU」頁最下面，一鍵複製）：
#   .\python_embeded\python.exe -s helper.py --cr <3060 的 ComfyRemote 網址> --key <通關密語>
VER = '0.5.16'
import argparse, hashlib, io, json, os, re, shutil, socket, ssl, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request, zipfile

UA = 'ComfyRemote-helper/' + VER
ME = os.path.abspath(__file__)
CTX = ssl.create_default_context()
OK_EXT = ('.safetensors', '.sft', '.ckpt', '.pt', '.pth', '.bin', '.gguf', '.onnx', '.json', '.yaml', '.txt')   # 只收模型類的檔，別的不存
MB = 1024 ** 2; GB = 1024 ** 3
WAIT = 10                          # 連線斷了，第 n 次重試前等 WAIT×n 秒（最多 120 秒）
LOCAL = 'http://127.0.0.1:'        # 只有本機自己（測試用）可以不走 https
SHOW = 3.0                         # 進度最快幾秒更新一次
TICK = 1.0                         # 背景回報那條線多久看一次


END = []                           # V0.4.98 Windows 要關機了（共用規則 8）：不再開新的程式。抓到一半的 .part 留著，開機後接著抓


def _on_ctrl(k):
    if k in (2, 5, 6): END.append(k); log('Windows 要關了，抓到一半的留著，下次接著抓')
    return False                    # 不擋關機


class Stop(Exception): pass        # 3060 那邊按了停止
class Fatal(Exception): pass       # 重試也沒用（硬碟滿、要先同意授權、網址上沒有這個檔）


def log(*a): print(time.strftime('%H:%M:%S'), '[幫手]', *a, flush=True)


def fmt(n):
    n = float(n or 0)
    return f'{n / GB:.1f} GB' if n >= GB else f'{n / MB:.0f} MB'


def mins(sec):
    sec = int(sec or 0)
    return f'{sec // 3600} 小時 {sec % 3600 // 60} 分' if sec >= 3600 else f'{max(1, sec // 60)} 分'


def short(ex): return (str(ex) or type(ex).__name__)[:160]


def find_models(given):
    if given: return os.path.abspath(given)
    here = os.path.dirname(ME)
    for c in (os.path.join(here, 'ComfyUI', 'models'), os.path.join(here, 'models')):
        if os.path.isdir(c): return c
    return os.path.join(here, 'ComfyUI', 'models')   # 還是回這個，下載時會自己建資料夾


def my_sha():
    try:
        with open(ME, 'rb') as f: return hashlib.sha256(f.read()).hexdigest()
    except Exception: return ''


def safe(p):
    """檔名／資料夾名只留安全的部分，不讓路徑跑出 models 資料夾."""
    parts = [x for x in str(p or '').replace('\\', '/').split('/') if x and x not in ('.', '..') and ':' not in x]
    return os.path.join(*parts) if parts else ''


def awake(on):
    """下載的時候不讓 Windows 自動睡著（做完就還原）."""
    try:
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (0x00000001 if on else 0))
    except Exception: pass


def api(cr, path, data=None, q=None, timeout=30):
    url = cr.rstrip('/') + path
    if q: url += ('&' if '?' in url else '?') + urllib.parse.urlencode({k: v for k, v in q.items() if v not in (None, '')})
    body = json.dumps(data).encode('utf-8') if data is not None else None
    hd = {'User-Agent': UA}
    if body: hd['Content-Type'] = 'application/json'
    with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=hd), timeout=timeout, context=CTX) as r:
        return json.loads(r.read().decode('utf-8') or '{}')


def remote_size(url):
    """問伺服器這個檔總共多大（只要 1 個位元組，看回應裡寫的總長度）。問不到回 0."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA, 'Range': 'bytes=0-0'}), timeout=60, context=CTX) as r:
            m = re.search(r'/(\d+)\s*$', r.headers.get('Content-Range') or '')
            return int(m.group(1)) if m else (int(r.headers.get('Content-Length') or 0) if r.status == 200 else 0)
    except Exception: return 0


def finish(part, dest):
    """半成品改名成正式檔。防毒軟體正在掃的時候會暫時改不了，等一下再試."""
    for k in range(30):
        try: os.replace(part, dest); return
        except PermissionError:
            if k == 29: raise
            time.sleep(2)


CAP = 80 * MB            # 寫硬碟最快每秒多少（共用規則：搬檔案一定要慢，不能讓電腦卡死）
STEP = 64 * MB           # 每寫這麼多就真的寫進硬碟一次，順便看硬碟有沒有變慢


LIM = {'v': 0.0}          # V0.5.08 你在手機放行時選的限速（每秒幾 MB；0＝不限）。抓到一半也改得動


class Slow:
    """每寫一塊叫一次：照上限放慢；硬碟明顯變慢（每秒不到 20 MB）就停下來休息，越來越久、最多 60 秒."""
    def __init__(self): self.t = time.time(); self.n = 0; self.un = 0; self.bad = 0

    def wrote(self, f, n):
        self.n += n; self.un += n
        if self.un >= STEP:
            t0 = time.time(); f.flush(); os.fsync(f.fileno()); dt = time.time() - t0; un = self.un; self.un = 0
            if dt > 1 and un / dt < 20 * MB:
                self.bad += 1; z = min(60, 5 * 2 ** (self.bad - 1)); log(f'硬碟變慢，先休息 {z} 秒再接著下載'); time.sleep(z); self.t = time.time(); self.n = 0
            else: self.bad = 0
        z = self.n / (min(CAP, LIM['v'] * MB) if LIM['v'] > 0 else CAP) - (time.time() - self.t)
        if z > 0: time.sleep(min(z, 5))
        if time.time() - self.t > 3: self.t = time.time(); self.n = 0


def fetch(url, dest, on_prog, hint=0):
    """下載一個檔：先寫 dest.part，整個抓完才改名成 dest。回實際大小。
    連線斷了會丟例外（外面再呼叫一次就從斷的地方接著）；沒抓完絕對不改名。"""
    d = os.path.dirname(dest); os.makedirs(d, exist_ok=True)
    part = dest + '.part'
    have = os.path.getsize(part) if os.path.isfile(part) else 0
    if hint and hint > have and shutil.disk_usage(d).free < (hint - have) + 2 * GB:
        raise Fatal(f'硬碟空間不夠：還要 {fmt(hint - have)}，只剩 {fmt(shutil.disk_usage(d).free)}')
    hd = {'User-Agent': UA}
    if have: hd['Range'] = f'bytes={have}-'
    try: r = urllib.request.urlopen(urllib.request.Request(url, headers=hd), timeout=60, context=CTX)
    except urllib.error.HTTPError as ex:
        if ex.code == 416 and have:                      # 半成品已經跟伺服器上的檔一樣長（上次只差改名）→ 直接完成；比它還長才是壞的
            full = remote_size(url)
            if full and have == full: finish(part, dest); return have
            if full and have > full:
                try: os.remove(part)
                except OSError: pass
                raise RuntimeError('上次下載到一半的檔不對，已刪掉，重新下載')
            raise RuntimeError('伺服器不給接著下載（HTTP 416），等一下再試')
        if ex.code in (401, 403): raise Fatal(f'這個模型要先在 Hugging Face 同意授權才能下載（HTTP {ex.code}）')
        if ex.code == 404: raise Fatal('網址上沒有這個檔（HTTP 404）')
        raise
    with r:
        if have and r.status == 206:
            m = re.match(r'bytes\s+(\d+)-', r.headers.get('Content-Range') or '')
            if m and int(m.group(1)) != have: raise RuntimeError('伺服器接著給的位置不對，等一下再試')
        elif have: have = 0                              # 伺服器不給接著下載：從頭來
        clen = int(r.headers.get('Content-Length') or 0); total = have + clen if clen else 0
        if total and total < MB and hint > 100 * MB: raise Fatal(f'伺服器給的檔只有 {total} 個位元組，不像模型檔（可能被網路擋住了）')
        if total and shutil.disk_usage(d).free < (total - have) + GB:
            raise Fatal(f'硬碟空間不夠：還要 {fmt(total - have)}，只剩 {fmt(shutil.disk_usage(d).free)}')
        t1 = time.time(); g1 = have; speed = 0.0; sl = Slow(); b = r.read(1 << 20)
        if not have and b.lstrip()[:1] == b'<': raise Fatal('拿到的是網頁，不是模型檔（可能被網路擋住，或要先登入）')
        with open(part, 'ab' if have else 'wb') as f:
            while b:
                f.write(b); have += len(b); sl.wrote(f, len(b)); now = time.time()
                if now - t1 >= 2: speed = (have - g1) / (now - t1); t1 = now; g1 = have
                on_prog(have, total, speed)
                b = r.read(1 << 20)
    if total and have < total: raise RuntimeError(f'只下載到 {fmt(have)}／{fmt(total)}，連線中斷')
    if have < 1024: raise RuntimeError('下載到的東西太小，不像模型檔')
    finish(part, dest)
    return have


def have_model(models, folder, name):
    """這台已經有這個模型了嗎（子資料夾、新舊兩種資料夾名字都看）。有就不用再抓一份."""
    for fd in (folder,) + ALIAS.get(folder, ()):
        for d, _s, L in os.walk(os.path.join(models, fd)):
            for x in L:
                if x.lower() == name.lower(): return os.path.join(d, x)
    return ''


def net_info(): return {'ip': lan_ip(), 'nw': net_id(), 'nn': net_name()}


def do_job(a, models, job):
    LIM['v'] = float(job.get('rate') or 0)
    files = [f for f in (job.get('files') or []) if isinstance(f, dict)]; jid = str(job.get('id')); n = len(files)
    log(f'拿到下載工作：共 {n} 個檔')
    sizes = [int(f.get('size') or 0) for f in files]; bad = []
    st = {'stop': False, 'end': False, 'data': None, 'ver': 0}

    def send(data, timeout=10):
        r = api(a.cr, '/api/hwork', data={'key': a.key, 'id': jid, 'data': dict(data, net=net_info())}, timeout=timeout)   # 順便說現在在哪個網路：抓到一半帶去公司，3060 會叫停
        if r.get('stop'): st['stop'] = True
        if 'rate' in r: LIM['v'] = float(r['rate'] or 0)
        if r.get('ctl'): threading.Thread(target=do_ctl, args=(a, r['ctl']), daemon=True).start()   # 正在下載也叫得動

    def say(data): st['data'] = data; st['ver'] += 1      # 進度交給背景那條線去報，下載不會被回報卡住

    def reporter():
        sent = 0; mute = 0.0; last = 0.0
        while not st['end']:
            time.sleep(TICK); now = time.time()
            if st['data'] is None or now < mute or (st['ver'] == sent and now - last < 15): continue   # 沒新進度也每 15 秒報一次平安
            v = st['ver']
            try: send(st['data']); sent = v; last = now
            except Exception: mute = now + 20               # 3060 在更新／重開時會暫時連不到：先不吵它，下載照跑

    def pct_all(i, have):
        if all(sizes): return min(99, int((sum(sizes[:i]) + min(have, sizes[i])) * 100 / sum(sizes)))
        return min(99, int((i + (min(have, sizes[i]) / sizes[i] if sizes[i] else 0)) * 100 / max(1, n)))

    th = threading.Thread(target=reporter, daemon=True); th.start(); awake(True); final = None
    try:
        for i, f in enumerate(files):
            name = safe(os.path.basename(str(f.get('name') or '').replace('\\', '/'))); folder = safe(f.get('folder')); url = str(f.get('url') or '')
            if url == 'cr://model': url = a.cr.rstrip('/') + '/api/hwork?' + urllib.parse.urlencode({'get': 'model', 'key': a.key, 'folder': folder, 'name': name})   # 3060 有這個檔：直接跟它拿
            if not name or not folder or not url.startswith(('https://', LOCAL, a.cr.rstrip('/') + '/api/hwork?get=model')) or not name.lower().endswith(OK_EXT):
                bad.append((name or '?', '這個檔的資料不對，不下載', True)); continue
            dest = os.path.join(models, folder, name)
            if os.path.commonpath([os.path.abspath(models), os.path.abspath(dest)]) != os.path.abspath(models):
                bad.append((name, '路徑不對，不下載', True)); continue
            old = dest if os.path.isfile(dest) else have_model(models, folder, name)
            if old:
                sizes[i] = os.path.getsize(old); log(f'[{i + 1}/{n}] 已經有了，跳過：{name}')
                say({'done': i + 1, 'total': n, 'now': f'{name}（已經有了）', 'pct': pct_all(i, sizes[i])}); continue
            log(f'[{i + 1}/{n}] 下載 {name} → models/{folder}'); tries = 0; shown = [0.0]
            while True:
                if st['stop']: raise Stop()
                try:
                    def prog(have, total, speed, i=i, name=name):
                        if st['stop']: raise Stop()
                        if total: sizes[i] = total
                        if time.time() - shown[0] < SHOW: return
                        shown[0] = time.time(); eta = (total - have) / speed if speed > 0 and total else 0
                        say({'done': i, 'total': n, 'pct': pct_all(i, have),
                             'now': f'{name}　{fmt(have)}／{fmt(total)}' + (f'　{fmt(speed)}/秒' if speed else '') + (f'　約剩 {mins(eta)}' if eta else '')})
                    sizes[i] = fetch(url, dest, prog, sizes[i]); log(f'[{i + 1}/{n}] 好了：{name}（{fmt(sizes[i])}）')
                    say({'done': i + 1, 'total': n, 'now': f'{name}（好了）', 'pct': pct_all(i, sizes[i])}); break
                except Stop: raise
                except Fatal as ex:
                    log(f'[{i + 1}/{n}] 下載不了：{name}：{ex}'); bad.append((name, str(ex), True)); break
                except Exception as ex:
                    tries += 1
                    if tries > 12:
                        log(f'[{i + 1}/{n}] 試了 12 次還是不行：{name}：{short(ex)}'); bad.append((name, short(ex), False)); break
                    w = min(120, WAIT * tries); log(f'[{i + 1}/{n}] 連線中斷（{short(ex)}），{w:.0f} 秒後從斷的地方接著下載（第 {tries} 次）')
                    say({'done': i, 'total': n, 'now': f'{name}：連線中斷，{w:.0f} 秒後接著下載（第 {tries} 次）'}); end = time.time() + w
                    while time.time() < end:
                        if st['stop']: raise Stop()
                        time.sleep(min(1, max(0.01, end - time.time())))
        if bad:
            msg = '；'.join(f'{nm}：{why}' for nm, why, _f in bad)[:300]; log('這個下載工作有沒抓到的：', msg)
            final = {'err': msg, 'final': all(x[2] for x in bad), 'done': n - len(bad), 'total': n}
        else:
            log('這個下載工作全部做完了'); final = {'state': 'done', 'done': n, 'total': n, 'now': '全部好了', 'pct': 100}
    except Stop:
        log('3060 那邊叫停（你按了停止，或這個網路先不抓）。抓到一半的檔留著，下次會接著抓。')
    finally:
        awake(False); st['end'] = True; th.join(timeout=15)
    for _ in range(6):                                       # 最後結果一定要報到（3060 剛好在重開就多試幾次）
        if final is None: break
        try: send(final, timeout=20); break
        except Exception: time.sleep(10)


ALIAS = {'diffusion_models': ('unet',), 'unet': ('diffusion_models',), 'text_encoders': ('clip',), 'clip': ('text_encoders',)}   # ComfyUI 舊名字和新名字的資料夾


def do_delete(a, models, job):
    """刪模型（手機按了「封存」）。只刪這台 ComfyUI 的 models 資料夾裡、名字完全一樣的模型檔；別的東西一律不碰。"""
    files = [f for f in (job.get('files') or []) if isinstance(f, dict)]; n = len(files); done = 0; freed = 0; bad = []; root = os.path.realpath(models)
    log(f'拿到刪除工作：共 {n} 個檔')
    for f in files:
        name = safe(os.path.basename(str(f.get('name') or '').replace('\\', '/'))); folder = safe(f.get('folder')).split(os.sep)[0]
        if not name or not folder or not name.lower().endswith(OK_EXT[:-3]): bad.append(f'{name or "?"}：這個檔的資料不對，不刪'); continue
        for fd in (folder,) + ALIAS.get(folder, ()):
            for d, _s, L in os.walk(os.path.join(root, fd)):
                for x in L:
                    if x.lower() not in (name.lower(), name.lower() + '.part'): continue
                    p = os.path.join(d, x)
                    if os.path.commonpath([root, os.path.realpath(p)]) != root: continue
                    for k in range(5):
                        try: sz = os.path.getsize(p); os.remove(p); freed += sz; log(f'刪掉了：{x}（{fmt(sz)}）'); break
                        except PermissionError:
                            if k == 4: bad.append(f'{x}：ComfyUI 還開著它，把 ComfyUI 重開就刪得掉')
                            else: time.sleep(WAIT / 5)
                        except OSError as ex: bad.append(f'{x}：{short(ex)}'); break
        done += 1
    r = {'err': '；'.join(bad)[:300], 'done': n - len(bad), 'total': n} if bad else {'state': 'done', 'done': n, 'total': n, 'now': f'省下 {fmt(freed)}', 'pct': 100}
    log('刪除做完了，省下', fmt(freed)) if not bad else log('有沒刪掉的：', r['err'])
    for _ in range(6):
        try: api(a.cr, '/api/hwork', data={'key': a.key, 'id': str(job.get('id')), 'data': r}, timeout=20); break
        except Exception: time.sleep(10)


MEDIA = ('.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp', '.mp4', '.mov', '.webm', '.mkv', '.wav', '.mp3', '.m4a', '.ogg', '.flac', '.aac')
OLD = 15      # 剛寫進去不到幾秒的不刪（可能是下一個工作又傳了同一張）


def clean(models, files, now=None):
    """算完就刪：只刪 3060 點名的那幾個檔——它傳過來的照片（cr_ 開頭）、這次做出來的檔。別的檔案一律不碰。
    回 (處理完的, 真的刪掉幾個, 沒刪成的原因)。檔案本來就不在，也算處理完。"""
    base = os.path.dirname(os.path.realpath(models)); ok = []; n = 0; bad = []; now = now or time.time()
    for f in files:
        k = str(f.get('k') or ''); nm = str(f.get('f') or ''); sub = str(f.get('s') or '').replace('\\', '/').strip('/')
        if k not in ('input', 'output', 'temp') or not nm or nm != os.path.basename(nm.replace('\\', '/')) or '..' in sub.split('/') or ':' in sub + nm or not (nm.lower().endswith(MEDIA) or (k == 'output' and sub == 'ComfyRemote_pose' and nm.lower().endswith('.json'))) or (k == 'input' and not nm.startswith('cr_')):
            ok.append(f); continue                                    # 不該刪的：不刪，也不要再問
        wait = False                                                  # 兩個地方都找：run_helper.bat 用的 _work，和 ComfyUI 自己的資料夾
        for root in (os.path.join(os.path.dirname(ME), '_work', {'input': 'in', 'output': 'out'}.get(k, k)), os.path.join(base, k)):
            p = os.path.join(root, *[x for x in sub.split('/') if x], nm); rr = os.path.realpath(root)
            if not os.path.isfile(p) or os.path.commonpath([rr, os.path.realpath(p)]) != rr: continue
            try:
                if 0 <= now - os.path.getmtime(p) < OLD: wait = True; continue      # 太新：下次再刪
                os.remove(p); n += 1
            except OSError as ex: bad.append(short(ex)); wait = True
        if not wait: ok.append(f)
    return ok, n, bad


def do_clean(a, models, job):
    ok, n, bad = clean(models, [f for f in (job.get('files') or []) if isinstance(f, dict)])
    if n: log(f'算完的檔清掉 {n} 個（3060 那邊都收好了）')
    try: api(a.cr, '/api/hwork', data={'key': a.key, 'id': 'clean', 'data': {'ok': ok, 'n': n, 'err': '；'.join(sorted(set(bad)))[:150]}}, timeout=20)
    except Exception: pass                                            # 沒回報成功：3060 會再交代一次，檔案不在了就算完成


AUTO = 'ComfyRemote_4080.bat'      # 開機自己啟動：放在 Windows「啟動」資料夾裡的那個檔


def comfy_up():
    """這台的 ComfyUI（算圖的）開著嗎：看 8188 有沒有人在聽."""
    try:
        with socket.create_connection(('127.0.0.1', 8188), timeout=0.5): return True
    except OSError: return False


def comfy_listen():
    """''＝沒開；'local'＝只聽這台自己（沒加 --listen，3060 連不進來）；'all'＝外面連得進來。問不到區網位址就先當 all，免得誤判。"""
    if not comfy_up(): return ''
    ip = lan_ip()
    if not ip or ip.startswith('127.'): return 'all'
    try:
        with socket.create_connection((ip, 8188), timeout=0.4): return 'all'
    except OSError: return 'local'


RUN_BAT = (                                                          # 跟手機「兩台GPU」頁給的內容一樣：一定要 --listen，3060 才連得進來
    '@echo off\r\n'
    'cd /d "%~dp0"\r\n'
    'if exist "_work" rmdir /s /q "_work"\r\n'
    'mkdir "_work\\in" "_work\\out"\r\n'
    '.\\python_embeded\\python.exe -s ComfyUI\\main.py --windows-standalone-build --listen --disable-auto-launch --input-directory "%~dp0_work\\in" --output-directory "%~dp0_work\\out" --temp-directory "%~dp0_work"\r\n'
    'pause\r\n'
)


def ensure_run_bat():
    """沒有 run_helper.bat 就照標準內容寫一份（含 --listen）。已有但沒寫 --listen 就不要偷改，回原因。回 (路徑, 錯誤)."""
    p = os.path.join(os.path.dirname(ME), 'run_helper.bat')
    if not os.path.isfile(p):
        try:
            with open(p, 'w', encoding='utf-8', newline='') as f: f.write(RUN_BAT)
        except Exception as ex: return p, '寫不出 run_helper.bat：' + short(ex)
        return p, ''
    try: txt = open(p, encoding='utf-8', errors='ignore').read()
    except Exception as ex: return p, '讀不到 run_helper.bat：' + short(ex)
    if '--listen' not in txt: return p, 'run_helper.bat 沒有 --listen，3060 連不進來。請到手機「兩台GPU」頁複製那一段，重做這個檔'
    return p, ''


def open_bat(p):
    """打開 run_helper.bat。Windows 先開新的黑色視窗；不行再試系統的開啟方式。測試裡會換成假的 startfile。"""
    if os.name == 'nt':
        try:
            subprocess.Popen(['cmd.exe', '/c', p], cwd=os.path.dirname(p), creationflags=getattr(subprocess, 'CREATE_NEW_CONSOLE', 0x10)); return
        except Exception: pass
    sf = getattr(os, 'startfile', None)
    if not sf: raise OSError('這台打不開 run_helper.bat（沒有桌面可以開視窗）')
    sf(p)


def lan_ip():
    """這台在區域網路的位址（只是問 Windows 會從哪張網卡出去，不會真的傳東西）。3060 用它看 4080 是不是帶去公司了."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s: s.connect(('8.8.8.8', 80)); return s.getsockname()[0]
    except OSError: return ''


_NET = {'t': 0.0, 'v': ''}; _NAME = {'t': 0.0, 'k': '', 'v': ''}


def net_id():
    """現在連的是哪個網路：路由器的硬體位址算成的一串代碼（看不出原本是什麼）。3060 用它認「這裡是公司」。問不到就空白，改用區網位址。"""
    if time.time() - _NET['t'] < 15: return _NET['v']
    v = ''
    if os.name == 'nt':
        try:
            run = lambda *c: subprocess.run(c, capture_output=True, timeout=8, creationflags=0x08000000).stdout.decode('ascii', 'ignore')
            v = net_parse(run('route', 'print', '-4', '0.0.0.0'), run('arp', '-a'), lan_ip())
        except Exception: v = ''
    _NET.update(t=time.time(), v=v); return v


def net_name():
    """V0.5.08 現在連的網路叫什麼（Wi-Fi 名稱），手機上才寫得出「連到哪裡」。前面加 wifi: 或 lan:。換網路才重問；問不到就空白。只回報給你自己的 3060。"""
    ip = lan_ip(); k = ip + _NET['v']
    if os.name != 'nt' or not re.fullmatch(r'\d+\.\d+\.\d+\.\d+', ip): return ''
    if k == _NAME['k'] and time.time() - _NAME['t'] < (600 if _NAME['v'] else 60): return _NAME['v']
    v = ''
    try:
        ps = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8;$i=(Get-NetIPAddress -IPAddress '%s').InterfaceIndex;"
              "$m=(Get-NetAdapter -InterfaceIndex $i).PhysicalMediaType;$n=(Get-NetConnectionProfile -InterfaceIndex $i).Name;\"$m|$n\"") % ip
        r = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', ps], capture_output=True, timeout=20, creationflags=0x08000000)
        m, _x, n = r.stdout.decode('utf-8', 'replace').strip().partition('|')
        if n.strip(): v = ('wifi:' if '802.11' in m else 'lan:') + n.strip()[:40]
    except Exception: v = ''
    _NAME.update(t=time.time(), k=k, v=v); return v


def net_parse(rt, arp, me):
    G = re.findall(r'^\s*0\.0\.0\.0\s+0\.0\.0\.0\s+(\d+\.\d+\.\d+\.\d+)\s+(\d+\.\d+\.\d+\.\d+)', rt, re.M); g = next((a for a, b in G if b == me), G[0][0] if len(G) == 1 else '')
    m = re.search(r'(?<![\d.])' + re.escape(g) + r'\s+((?:[0-9a-f]{2}-){5}[0-9a-f]{2})', arp, re.I) if g else None
    return hashlib.sha256(('cr-net:' + m.group(1).lower()).encode()).hexdigest()[:12] if m else ''


def auto_path():
    d = os.path.join(os.environ.get('APPDATA') or '', 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Startup')
    return os.path.join(d, AUTO) if os.environ.get('APPDATA') and os.path.isdir(d) else ''


CN_REPO = 'Fannovel16/comfyui_controlnet_aux'; _INST = {'on': False}


def cn_install(a, models, get=None, pip=None):
    """V0.5.04 手機按了「幫 4080 裝抓骨架的節點」：下載 → 放進 custom_nodes → 裝它要的套件。只裝這一個，名字寫死。原本有同名的先改名備份。"""
    base = os.path.dirname(os.path.realpath(models)); cn = os.path.join(base, 'custom_nodes')
    if not os.path.isfile(os.path.join(base, 'main.py')) or not os.path.isdir(cn): return False, '找不到這台 ComfyUI 的 custom_nodes 資料夾'
    dst = os.path.join(cn, CN_REPO.split('/')[1]); tmp = os.path.join(cn, '.cr_tmp'); shutil.rmtree(tmp, ignore_errors=True)
    get = get or (lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=120, context=CTX).read())
    try:
        z = zipfile.ZipFile(io.BytesIO(get(f'https://codeload.github.com/{CN_REPO}/zip/refs/heads/main'))); root = os.path.realpath(tmp)
        for n in z.namelist():
            if not (os.path.realpath(os.path.join(tmp, n)) + os.sep).startswith(root + os.sep): return False, '下載的檔案怪怪的，沒有裝'
        z.extractall(tmp)
        if os.path.exists(dst): os.rename(dst, dst + time.strftime('.bak_%Y%m%d_%H%M%S'))
        os.rename(os.path.join(tmp, z.namelist()[0].split('/')[0]), dst)
    finally: shutil.rmtree(tmp, ignore_errors=True)
    req = os.path.join(dst, 'requirements.txt'); log('節點放好了，安裝它要的套件（可能要幾分鐘）…')
    run = pip or (lambda: subprocess.run([sys.executable, '-s', '-m', 'pip', 'install', '-r', req, '--disable-pip-version-check'], capture_output=True, text=True, errors='replace', timeout=1800, creationflags=0x08000000 if os.name == 'nt' else 0))
    if os.path.isfile(req):
        r = run()
        if r.returncode: return False, '節點放好了，可是套件沒裝成：' + ((r.stderr or '').strip().splitlines() or ['?'])[-1][:120]
    return True, '抓骨架的節點裝好了。' + ('把 4080 的 ComfyUI 視窗關掉、再打開一次就能用' if comfy_up() else '下次打開 4080 的 ComfyUI 就能用')


def cn_start(a, models):
    if _INST['on']: return True, '正在裝了，等它好'
    _INST['on'] = True
    def go():
        try: ok, msg = cn_install(a, models)
        except Exception as ex: ok, msg = False, '安裝沒成功：' + short(ex)
        _INST['on'] = False; say(a, ok, msg)
    threading.Thread(target=go, daemon=True).start(); return True, '4080 開始裝抓骨架的節點，要幾分鐘，好了會寫在這裡'


def ctl(op):
    """V0.5.01 手機叫這台做的事。只有三種，要開的檔名寫死在這裡（同一個資料夾的 run_helper.bat、run_dl_helper.bat），3060 沒辦法叫它開別的。回 (成功嗎, 一句話)."""
    here = os.path.dirname(ME)
    if op == 'open':
        how = comfy_listen()
        if how == 'all': return True, 'ComfyUI 本來就開著，外面連得進來'
        if how == 'local': return False, '4080 的 ComfyUI 開了，但可能沒加 --listen，3060 連不進來。請關掉那個視窗，再用 run_helper.bat 開'
        p, err = ensure_run_bat()
        if err: return False, err
        if END: return False, '4080 正在關機'
        try: open_bat(p)
        except Exception as ex: return False, '打不開 run_helper.bat：' + short(ex) + '。若 4080 沒有登入桌面，請用 AnyDesk 登入後再按一次'
        return True, 'ComfyUI 正在打開，大約一兩分鐘就會在線'
    a = auto_path()
    if not a: return False, '找不到 Windows 的「啟動」資料夾'
    if op == 'auto_on':
        if not os.path.isfile(os.path.join(here, 'run_dl_helper.bat')): return False, '找不到 run_dl_helper.bat：要跟 helper.py 放在同一個資料夾'
        _p, err = ensure_run_bat()
        if err: return False, err
        with open(a, 'w', encoding='mbcs' if os.name == 'nt' else 'utf-8', newline='\r\n') as f: f.write(f'@echo off\ncd /d "{here.replace("%", "%%")}"\nstart "" /min run_dl_helper.bat\n')
        return True, '好了：以後 4080 開機登入，小程式會自己打開。要用的時候再按「打開 4080」，會用帶 --listen 的 run_helper.bat'
    if op == 'auto_off':
        if os.path.isfile(a): os.remove(a)
        return True, '取消了：開機不會自己打開'
    return False, '不認得的動作'


def do_ctl(a, op):
    if str(op) == 'open':
        try: api(a.cr, '/api/hwork', data={'key': a.key, 'id': 'ctl', 'data': {'ok': True, 'run': True, 'msg': '4080 收到了，正在打開 ComfyUI…'}}, timeout=20)
        except Exception: pass
    try: ok, msg = cn_start(a, find_models(getattr(a, 'models', ''))) if op == 'cnaux' else ctl(str(op))
    except Exception as ex: ok, msg = False, '沒成功：' + short(ex)
    say(a, ok, msg)


def say(a, ok, msg):
    log('手機叫這台：', msg)
    for _ in range(3):
        try: api(a.cr, '/api/hwork', data={'key': a.key, 'id': 'ctl', 'data': {'ok': ok, 'msg': msg}}, timeout=20); return
        except Exception: time.sleep(3)


def self_update(a):
    """跟 3060 的 ComfyRemote 要新版的自己：驗過內容和語法才換，換好重新啟動。"""
    j = api(a.cr, '/api/hwork', q={'key': a.key, 'get': 'helper'})
    code = j.get('code') or ''; b = code.encode('utf-8'); sha = hashlib.sha256(b).hexdigest()
    if not code or sha != j.get('sha') or 'def do_job(' not in code or 'def main(' not in code: raise RuntimeError('收到的新版不完整，先不換')
    compile(code, 'helper.py', 'exec')                    # 語法先驗過，壞的不換
    try: shutil.copyfile(ME, ME + '.bak')
    except Exception: pass
    with open(ME + '.new', 'wb') as f: f.write(b)
    os.replace(ME + '.new', ME)
    log(f'已經更新到 {j.get("ver") or "新版"}，重新啟動…')
    argv = []; skip = False
    for x in sys.argv[1:]:
        if skip: skip = False; continue
        if x == '--updated': skip = True; continue
        argv.append(x)
    if END: return
    sys.exit(subprocess.call([sys.executable, '-s', ME] + argv + ['--updated', sha[:16]]))


def main():
    try: sys.stdout.reconfigure(errors='replace')
    except Exception: pass
    ap = argparse.ArgumentParser()
    ap.add_argument('--cr', required=True, help='3060 的 ComfyRemote 網址（跟手機連的那個一樣）')
    ap.add_argument('--key', required=True, help='通關密語（手機「🖥 兩台GPU」頁面給）')
    ap.add_argument('--models', default='', help='這台 ComfyUI 的 models 資料夾（不填會自己找）')
    ap.add_argument('--every', type=float, default=5.0, help='幾秒問一次')
    ap.add_argument('--updated', default='', help=argparse.SUPPRESS)
    a = ap.parse_args()
    models = find_models(a.models); sha = my_sha()[:16]; host = os.environ.get('COMPUTERNAME') or ''
    try:
        import ctypes; ctypes.windll.kernel32.SetConsoleTitleW('ComfyRemote 下載小幫手')
    except Exception: pass
    try:
        global _CB
        _CB = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_uint)(_on_ctrl); ctypes.windll.kernel32.SetConsoleCtrlHandler(_CB, 1)
    except Exception: pass
    log(f'ComfyRemote 下載小幫手 {VER}'); log('連回', a.cr); log('模型放到', models)
    up = False; nag = 0.0
    while True:
        try:
            job = api(a.cr, '/api/hwork', q={'key': a.key, 'hv': VER, 'hs': sha, 'host': host, 'nu': 1 if a.updated and a.updated != sha else '',
                                                 'au': int(bool(auto_path()) and os.path.isfile(auto_path())), 'cu': int(comfy_up()),
                                                 'ls': {'': '', 'local': '0', 'all': '1'}.get(comfy_listen(), ''), **net_info()})   # nu＝更新試過了沒成，先照舊做事；ls＝有沒有 --listen
            if not up: up = True; log('連上 3060 了。這個視窗開著就好，手機那邊按「叫 4080 下載」就會開始。')
            new = job.get('selfupdate') or ''
            if job.get('kind') == 'ctl': do_ctl(a, job.get('op'))
            elif job.get('kind') == 'download': do_job(a, models, job)
            elif job.get('kind') == 'delete': do_delete(a, models, job)
            elif job.get('kind') == 'clean': do_clean(a, models, job)
            elif new and new not in (sha, a.updated):
                a.updated = new                              # 這一版只試一次，不成功就先用現在的
                if not a.cr.lower().startswith(('https://', LOCAL)): log('3060 那邊有新版的小程式。這條連線不是 https，不自動換；請到手機「🖥 兩台GPU」頁重新下載 helper.py。')
                else:
                    try: self_update(a)
                    except Exception as ex: log('自己更新沒成功（先用現在這版）：', short(ex))
            else: time.sleep(a.every)
        except KeyboardInterrupt:
            log('結束'); return
        except urllib.error.HTTPError as ex:
            up = False
            if time.time() - nag > 60:
                nag = time.time()
                if ex.code == 403: log('3060 不認這個通關密語。請到手機「🖥 兩台GPU」頁最下面，重新複製那一段存成 run_dl_helper.bat。')
                elif ex.code == 404: log('3060 的 ComfyRemote 版本太舊（沒有遠端下載），請先在 3060 按「☁ 更新」。')
                else: log(f'3060 回了錯誤（HTTP {ex.code}），等一下再試。')
            time.sleep(a.every * 2)
        except Exception as ex:
            up = False
            if time.time() - nag > 60: nag = time.time(); log('連不到 3060，會一直再試（3060 的 ComfyRemote 有開嗎？兩台的 Tailscale 有開嗎？）：', short(ex))
            time.sleep(a.every * 2)


if __name__ == '__main__':
    main()
