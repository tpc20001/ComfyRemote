"""互相守護（buddy/1）：同一台電腦上的幾個程式互相幫忙把對方打開。V0.3.89

規則（每個程式都照這樣做，就能互相救）：
- 每 60 秒把「我是誰、怎麼打開我」寫到 %LOCALAPPDATA%\\AppHandshake\\<app>.launch.json
  {"proto": "buddy/1", "app": "ComfyRemote", "exe": "C:\\...\\ComfyRemote.exe", "args": [], "cwd": "C:\\...", "pid": 1234, "t": 1796900000, "keep": true}
  （先寫 .tmp 再改名；正常關掉時把 "keep" 改成 false，代表「我是被使用者關掉的，不要幫我打開」）
- 每 2 分鐘看一次別人的 .launch.json：
  t 超過 3 分鐘沒更新、keep 是 true、而且那個 pid 已經不在了 → 用 exe＋args＋cwd 把它打開
  同一個程式 10 分鐘內最多幫它開一次；電腦剛醒來（自己也剛恢復）前 3 分鐘不判斷（大家的 t 都會舊）
- 只看本機檔案，不連網路
"""
import json, os, subprocess, sys, threading, time
from pathlib import Path

PROTO = 'buddy/1'
APP = 'ComfyRemote'
EVERY, CHECK, STALE, AGAIN = 60, 120, 180, 600
_S = {'th': None, 'stop': False, 'opened': {}, 'log': None, 'on': lambda: True, 'last_tick': 0}


def folder():
    base = os.environ.get('LOCALAPPDATA') or os.environ.get('TEMP') or '.'
    p = Path(base) / 'AppHandshake'
    try: p.mkdir(parents=True, exist_ok=True)
    except Exception: pass
    return p


def _w(m):
    try: _S['log'] and _S['log'](m)
    except Exception: pass


def me():
    """怎麼打開我：打包好的 EXE 就是它自己；原始碼模式是 pythonw app.py."""
    if getattr(sys, 'frozen', False):
        exe = os.environ.get('AK_LAUNCHER_EXE') or sys.executable
        return {'exe': exe, 'args': [], 'cwd': str(Path(exe).parent)}
    here = Path(__file__).resolve().parent
    py = sys.executable
    if py.lower().endswith('python.exe') and os.path.isfile(py[:-10] + 'pythonw.exe'): py = py[:-10] + 'pythonw.exe'
    return {'exe': py, 'args': [str(here / 'app.py')], 'cwd': str(here.parent)}


def write(keep=True):
    p = folder() / f'{APP}.launch.json'; tmp = p.with_suffix('.ltmp')
    d = {'proto': PROTO, 'app': APP, **me(), 'pid': os.getpid(), 't': int(time.time()), 'keep': bool(keep)}
    try: tmp.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8'); os.replace(tmp, p)
    except Exception: pass


def _alive(pid):
    if not pid: return False
    if os.name != 'nt':
        try: os.kill(int(pid), 0); return True
        except Exception: return False
    try:
        out = subprocess.run(['tasklist', '/FI', f'PID eq {int(pid)}', '/FO', 'CSV', '/NH'], capture_output=True, text=True, timeout=15, creationflags=0x08000000).stdout
        return f'"{int(pid)}"' in out
    except Exception: return True                                              # 查不到就當它還在（寧可不開，不要開兩個）


def _open(d):
    exe = d.get('exe') or ''
    if not os.path.isfile(exe): return False
    a = [exe] + [str(x) for x in d.get('args') or []]
    kw = {'cwd': d.get('cwd') or os.path.dirname(exe), 'close_fds': True}
    if os.name == 'nt': kw['creationflags'] = 0x00000008 | 0x00000200                # DETACHED_PROCESS | NEW_PROCESS_GROUP
    subprocess.Popen(a, **kw); return True


def check(now=None):
    """看別人：沒在跑、又不是被使用者關掉的 → 幫它打開。回傳這次打開的程式名."""
    now = now or time.time(); out = []
    if not _S['on'](): return out
    for p in folder().glob('*.launch.json'):
        try: d = json.loads(p.read_text(encoding='utf-8'))
        except Exception: continue
        nm = str(d.get('app') or p.name[:-12])
        if d.get('proto') != PROTO or nm == APP or not d.get('keep'): continue
        if now - float(d.get('t') or 0) < STALE: continue
        if now - _S['opened'].get(nm, 0) < AGAIN: continue
        if _alive(d.get('pid')): continue
        _S['opened'][nm] = now
        try:
            if _open(d): _w(f'🤝 互相守護：{nm} 沒在跑（{int((now - float(d.get("t") or 0)) / 60)} 分鐘沒消息），幫它打開：{d.get("exe")}'); out.append(nm)
            else: _w(f'🤝 互相守護：{nm} 沒在跑，但找不到它的程式：{d.get("exe")}')
        except Exception as ex: _w(f'🤝 互相守護：打開 {nm} 失敗：{ex}')
    return out


def _loop():
    t_chk = time.time() + STALE                                                # 剛開：先等大家寫好自己的檔案
    while not _S['stop']:
        now = time.time()
        if _S['last_tick'] and now - _S['last_tick'] > EVERY * 3: t_chk = now + STALE   # 電腦剛睡醒：先等 3 分鐘
        _S['last_tick'] = now
        write(True)
        if now >= t_chk:
            t_chk = now + CHECK
            try: check(now)
            except Exception as ex: _w(f'🤝 互相守護：檢查失敗：{ex}')
        for _ in range(EVERY):
            if _S['stop']: break
            time.sleep(1)


def start(log=None, on=None):
    if log: _S['log'] = log
    if on: _S['on'] = on
    if _S['th'] and _S['th'].is_alive(): return
    _S['stop'] = False
    _S['th'] = threading.Thread(target=_loop, name='Buddy', daemon=True); _S['th'].start()


def stop(user_quit=True):
    """正常關掉：keep=false（使用者自己關的，別人不要幫我打開）."""
    _S['stop'] = True
    write(keep=not user_quit)


# ================= handoff/1 交辦單：app\HANDOFF_to_<程式>_<id>.md → %LOCALAPPDATA%\AppHandshake\handoff\<程式>\（V0.3.92）
def handoff_sync(src_dir, ver):
    """把這版帶的交辦單放到大家看得到的地方；對方讀了寫 <id>.ack。回傳 [{to,id,file,sha}]."""
    import hashlib, re as _re
    out = []; by = {}
    for f in sorted(Path(src_dir).glob('HANDOFF_to_*.md')):
        m = _re.match(r'HANDOFF_to_([A-Za-z0-9]+)_(.+)\.md$', f.name)
        if not m: continue
        to, hid = m.group(1), m.group(2); b = f.read_bytes(); sha = hashlib.sha256(b).hexdigest()[:16]
        d = folder() / 'handoff' / to
        try:
            d.mkdir(parents=True, exist_ok=True); p = d / f.name
            if not p.is_file() or p.read_bytes() != b: tmp = p.with_suffix('.mdtmp'); tmp.write_bytes(b); os.replace(tmp, p)
        except Exception: continue
        by.setdefault(to, []).append({'id': hid, 'file': f.name, 'from': APP, 'ver': ver, 'sha': sha, 't': int(f.stat().st_mtime)}); out.append({'to': to, 'id': hid, 'file': f.name, 'sha': sha})
    for to, L in by.items():
        p = folder() / 'handoff' / to / 'index.json'
        try:
            old = json.loads(p.read_text(encoding='utf-8')) if p.is_file() else []
            keep = [x for x in old if x.get('from') != APP]                       # 別的程式給它的交辦留著
            new = keep + L
            if new != old: tmp = p.with_suffix('.jtmp'); tmp.write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding='utf-8'); os.replace(tmp, p)
        except Exception: pass
    return out


def handoff_status():
    """每份交辦對方處理到哪：none（還沒收到）／logged（進 log 了）／done（做好了）."""
    res = []
    for to_dir in (folder() / 'handoff').glob('*') if (folder() / 'handoff').is_dir() else []:
        try: L = json.loads((to_dir / 'index.json').read_text(encoding='utf-8'))
        except Exception: continue
        for x in L:
            if x.get('from') != APP: continue
            st = 'none'; info = {}
            try:
                info = json.loads((to_dir / f"{x['id']}.ack").read_text(encoding='utf-8'))
                st = info.get('state') or 'logged'
                if info.get('sha') and info.get('sha') != x.get('sha'): st = 'old'
            except Exception: pass
            res.append({'to': to_dir.name, 'id': x['id'], 'file': x['file'], 'state': st, 'ver': info.get('ver', ''), 't': info.get('t', 0)})
    return res
