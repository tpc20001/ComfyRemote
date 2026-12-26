"""V0.4.93 效能調度是老闆的總覽（共用規則 6）：每個功能把「在做什麼、多快、還有多少、大概還要多久」報清楚. 沒有 Qt.

照規則 6 的五欄：speed、cur、work、left_s、about。算不準的不送，不亂填。
ComfyRemote 自己多送三欄（中央還不認得就會忽略，不影響現在的畫面；寫在試算表「對接」給 TikLive 看）：
  still  手上這一個幾分鐘沒動靜了。ComfyUI 有沒有在動，只有這邊知道；而且卡 20～30 分鐘這邊會自己重來，等不到中央的「半小時沒動」
  bad    最近 24 小時失敗幾件（失敗的很快就變成「沒事」，不寫出來就看不到）
  ask    要使用者動手才會好的事（例如打開 4080 的 ComfyUI）：按放行沒有用的那一種
單位用「一小時做出多少」：生圖＝張/小時、生影片＝秒/小時（5 秒的影片算 6 分鐘，寫倍速會變成 0）。同一種功能每一台都用同一個單位，才比得起來。
只放數字和種類：不放檔名、提示詞、路徑、流程名字、網址（種類是固定的那幾個詞，從流程名字認出來的）。"""
import json
import re
import statistics
import time

DAY = 86400.0
MB = 1 << 20
GB = 1e9
UNIT = {'img': '張/小時', 'vid': '秒/小時'}
ABOUT = {'gen_image': '照你打的字、或你給的照片生圖。換衣服、擺姿勢、合併照片都算。速度是一小時做幾張',
         'gen_video': '用照片或影片做短片、例如換人、照著跳舞。速度是一小時做出幾秒的影片',
         'upscale': '把做好的圖或影片放大、變清楚。例如放大到 4K',
         'gen_stable': '在 Stable 分頁生的圖和影片。不用開 ComfyUI',
         'dl_model': '下載生圖要用的模型。缺模型會自己開始抓、抓完工作自己接著做'}
_C = {}                                                                         # 整理過的數字先留著，不用每 5 秒查一次資料庫


def _txt(s, n): return re.sub(r'[^\w\u3000-\u9fff %./+×\-()（）·、:：]', ' ', str(s or ''))[:n].strip()   # 跟中央收的規矩一樣（它不收的字先換成空白）


def about(base, m='', me=''):
    """點功能名字看得到的那一句（60 字內）。派給幫手那台算的前面多一句."""
    if m and base == 'dl_model': return _txt(f'{m} 自己下載生圖要用的模型。那台要開著下載小程式', 60)
    return _txt((f'{me or "這台"} 派給 {m} 算的。' if m else '') + ABOUT.get(base, ''), 60)


# ---------- 影片幾秒 ----------
def mp4_sec(p):
    """MP4／MOV 幾秒：只讀檔頭（moov → mvhd），不用 ffprobe。認不出來回 0."""
    with open(p, 'rb') as f:
        end = f.seek(0, 2); at = 0
        for _ in range(4000):
            if at + 8 > end: break
            f.seek(at); h = f.read(16); n = int.from_bytes(h[:4], 'big'); k = h[4:8]; hd = 8
            if n == 1: n = int.from_bytes(h[8:16], 'big'); hd = 16
            elif n == 0: n = end - at
            if n < hd: break
            if k == b'moov': end = min(end, at + n); at += hd; continue           # 進去裡面找
            if k == b'mvhd':
                f.seek(at + hd); b = f.read(32); i = 20 if b[:1] == b'\x01' else 12; w = 8 if i == 20 else 4
                ts = int.from_bytes(b[i:i + 4], 'big'); return int.from_bytes(b[i + 4:i + 4 + w], 'big') / ts if ts else 0.0
            at += n
    return 0.0


def vid_sec(E, outs, probe=False):
    """這些結果裡的影片一共幾秒；probe＝檔頭看不出來（例如 webm）就問 ffprobe。量不到回 0."""
    s = 0.0
    for o in outs or []:
        try:
            p = E.gen_file(o) if E.is_video_name(o) else None
            if p is None: continue
            v = 0.0 if str(p).lower().endswith(('.webm', '.mkv')) else mp4_sec(p)
            s += v or (float(E.video_info(p).get('dur') or 0) if probe else 0.0)
        except Exception: pass
    return round(s, 2)


# ---------- 最近 24 小時做了多少 ----------
def day(E, H, me):
    """{(機器, 動作): {'n' 做完幾件, 'bad' 失敗幾件, 'img' 幾張, 'ni' 做圖的幾件, 'it' 做圖花幾秒, 'vs' 影片共幾秒, 'vt' 做影片花幾秒}}。花的時間連讓給別人、傳檔案的都算（公版的平均就是這樣定的）.
    H＝{幫手網址: 機器代號}、me＝這台的代號."""
    import dsplink
    now = time.time(); k = (E.gen_done[0], me, tuple(sorted(H.items()))); c = _C.get('day')
    if c and c[0] == k and now - c[1] < 30: return c[2]
    out = {}; fix = 0
    for r in E.db.q("SELECT id, wf, lane, mach, state, outs, dur, out_s, deleted FROM gen_jobs WHERE t1>? AND state IN ('done','fail') ORDER BY t1 DESC LIMIT 5000", (now - DAY,)):
        u = str(r['mach'] or r['lane'] or ''); m = H.get(u) if u and u != 'local' else me       # 舊版沒記哪一台的：照當初指定的
        if m is None or (r['state'] == 'fail' and r['deleted']): continue       # 那台幫手已經拿掉了；失敗的你已經刪掉了
        x = out.setdefault((m, dsplink._kind(E, r['wf'])), {'n': 0, 'bad': 0, 'img': 0, 'ni': 0, 'it': 0.0, 'vs': 0.0, 'vt': 0.0})
        if r['state'] == 'fail': x['bad'] += 1; continue
        try: L = [str(o) for o in json.loads(r['outs'] or '[]')]
        except Exception: L = []
        x['n'] += 1; t = float(r['dur'] or 0)
        if not any(E.is_video_name(o) for o in L): x['img'] += len(L); x['ni'] += 1; x['it'] += t; continue
        s = float(r['out_s'] or 0)
        if not s and fix < 20: fix += 1; s = _fix(E, r['id'], L)
        if s > 0: x['vs'] += s; x['vt'] += t
    _C['day'] = (k, now, out); return out


def _fix(E, jid, L):
    """舊版做的影片沒記幾秒：補量一次（只讀自己做出來那支的檔頭），量不到記 -1 不再量."""
    s = vid_sec(E, L) or -1.0; E.db.x('UPDATE gen_jobs SET out_s=? WHERE id=?', (s, jid)); return s


def _unit(A, base, vid=False):
    """這種功能用哪個單位：每一台都一樣。放大修復圖和影片都有 → 看最近一天花比較多時間的是哪一種，還沒做過就看手上這一個."""
    if base == 'gen_image': return 'img'
    if base == 'gen_video': return 'vid'
    i = sum(x['it'] for (_m, b), x in A.items() if b == base); v = sum(x['vt'] for (_m, b), x in A.items() if b == base)
    return ('vid' if v > i else 'img') if i or v else 'vid' if vid else 'img'


# ---------- 一個工作：是什麼、要多久 ----------
def _wf(E, name):
    """流程的分析（吃什麼、出什麼）。清單留一分鐘，不要每次回報都去翻流程資料夾；沒看過的名字（剛加的）馬上重讀."""
    c = _C.get('wfs'); now = time.time()
    if not c or now - c[0] > 60 or (name not in c[1] and now - c[0] > 5):
        try: c = _C['wfs'] = (now, {w['name']: w for w in E.gen_workflows()})
        except Exception: return {}
    return c[1].get(name) or {}


def _is_vid(E, name): return bool(_wf(E, name).get('video_out'))


def _word(E, wf, base, vid):
    """流程 → 白話的種類（只會是這幾個詞，不會把流程名字送出去）."""
    n = str(wf or ''); K = _wf(E, wf).get('kinds') or []; g = lambda L, d: next((w for r, w in L if re.search(r, n, re.I)), d)
    if base == 'upscale': return ('影片補幀' if '補幀' in n else '影片放大') if vid else '圖片放大'
    if vid: return g([('換裝|換衣', '影片換衣服'), ('換角色|換人|換掉|換主角|換臉', '影片換人'), ('跳|動作', '照影片跳舞'), ('對嘴', '對嘴影片')], '改影片' if 'video' in K else '照片變影片' if K else '打字做影片')
    return g([('合併|合照|兩張|三張', '合併照片'), ('換裝|換衣|試穿', '換衣服'), ('姿勢|pose', '擺姿勢'), ('去背', '照片去背')], '改照片' if K else '打字生圖')


def _sec(E, wf, ekey):
    """這個流程、這個設定做出來的影片幾秒；不確定就回 0（要用到別的影片的，長度看那支影片，不猜）."""
    k = ('sec', wf, ekey); c = _C.get(k); now = time.time()
    if c and now - c[0] < 120: return c[1]
    s = 0.0
    if 'video' not in (_wf(E, wf).get('kinds') or []):
        r = E.db.one("SELECT id, outs, out_s FROM gen_jobs WHERE state='done' AND wf=? AND ekey=? ORDER BY (out_s>0) DESC, id DESC LIMIT 1", (wf, ekey))
        try: s = max(0.0, float(r['out_s'] or 0) or _fix(E, r['id'], json.loads(r['outs'] or '[]'))) if r else 0.0
        except Exception: s = 0.0
    if len(_C) > 400: _C.clear()
    _C[k] = (now, s); return s


def _what(E, wf, ekey, base, vid):
    w = _word(E, wf, base, vid); s = _sec(E, wf, ekey) if vid else 0
    return w.replace('影片', f' {round(s)} 秒影片', 1).strip() if 0.5 <= s < 600 else w


def _est(E, u, wf, ekey, mkey, P, w, h):
    """大概要幾秒：先看同一台、同樣設定跑過的；沒有就照生圖頁的預估（只差大小的會換算）；設定差太多的不準，回 None."""
    k = ('est', u, wf, ekey); c = _C.get(k); now = time.time(); L = None
    if c and now - c[0] < 60: L = c[1]
    else:
        try: L = [float(r['run_s']) for r in E.db.q("SELECT run_s FROM gen_jobs WHERE state='done' AND wf=? AND ekey=? AND mach=? AND run_s>0 ORDER BY id DESC LIMIT 15", (wf, ekey, u or 'local'))]
        except Exception: L = []
        _C[k] = (now, L)
    if len(L) >= 2: return float(statistics.median(L))
    try:
        if isinstance(P, str): P = json.loads(P or '{}')
        e = E.gen_estimate(wf, ekey, mkey, P or {}, w or 0, h or 0)
        return float(e['sec']) if e and e.get('sec') and '設定不同' not in str(e.get('how') or '') else None
    except Exception: return None


def waits(E, H, me):
    """還在等的：{(機器, 動作): {'n' 幾件, 'wf' 有哪些流程, 'L' {種類: 幾件}, 'left' 全部大概幾秒（有一種算不準就是 None）}}。排隊沒變就一分鐘查一次."""
    import dsplink
    s = E.db.one("SELECT COUNT(*) c, COALESCE(SUM(id*(1+LENGTH(lane))),0) s FROM gen_jobs WHERE state='wait'"); now = time.time(); k = (s['c'], s['s'], me, tuple(sorted(H.items()))); c = _C.get('waits')
    if c and c[0] == k and now - c[1] < 60: return c[2]
    out = {}; g = 0
    for r in E.db.q("SELECT wf, lane, ekey, mkey, params, in_w, in_h, MIN(id) i, COUNT(*) c FROM gen_jobs WHERE state='wait' GROUP BY wf, lane, ekey, mkey ORDER BY i"):
        g += 1; b = dsplink._kind(E, r['wf']); u = str(r['lane'] or ''); u = u if u in H else ''; x = out.setdefault((H.get(u, me), b), {'n': 0, 'wf': set(), 'L': {}, 'left': 0.0}); n = int(r['c'])
        vid = b == 'gen_video' or (b == 'upscale' and _is_vid(E, r['wf'])); w = _what(E, r['wf'], r['ekey'], b, vid) if g <= 40 else _word(E, r['wf'], b, vid)
        x['n'] += n; x['wf'].add(r['wf']); x['L'][w] = x['L'].get(w, 0) + n
        e = _est(E, u, r['wf'], r['ekey'], r['mkey'], r['params'], r['in_w'], r['in_h']) if x['left'] is not None and g <= 40 else None
        x['left'] = None if e is None else x['left'] + e * n
    _C['waits'] = (k, now, out); return out


def lines(L):
    """{種類: 幾件} → 規則 6 的 work（多的排前面；超過 6 種，後面的併成一行）."""
    S = sorted(L.items(), key=lambda x: -x[1]); out = [{'what': w, 'n': n} for w, n in S[:6 if len(S) <= 6 else 5]]
    if len(S) > 6: out.append({'what': '其他', 'n': sum(n for _w, n in S[5:])})
    return out


# ---------- 要使用者動手的 ----------
def ask(E, m, url, wfs):
    """這幾件工作要使用者動手才會好的事（按放行沒有用的那種）；沒有就回空的。跟 block 不一樣：block 是「為什麼停著」，也包含等別人、等下載."""
    if url:
        if (E.__dict__.get('_hstat') or {}).get(url) and not E.lane_online(url): return f'打開 {m} 的 ComfyUI'
    elif getattr(E, 'gen_wait', '') and not E.comfy_can(): return f'打開 {m or "這台"} 的 ComfyUI'
    S = {str((E.need.get((url, w)) or {}).get('state') or '') for w in wfs}
    if 'cant' in S: return f'{m} 缺模型 不知道去哪下載 要自己放進去'
    if 'fail' in S: return '模型下載失敗 到 ComfyRemote 按再下載'
    if 'hold' in S: return '缺模型 到 ComfyRemote 按下載'
    if url and 'dl' in S and not E.helper_seen()['on']: return f'打開 {m} 的下載小程式'
    return ''


# ---------- 組起來：生圖、生影片、放大修復 ----------
def add(E, o, base, m, url, J, H, me):
    """把總覽要的加進這個動作 o。J＝輪到的那一個（在算、或在等效能調度放行；沒有就 None）."""
    now = time.time(); A = day(E, H, me); x = A.get((m, base)) or {}; W = waits(E, H, me).get((m, base)) or {'n': 0, 'wf': set(), 'L': {}, 'left': 0.0}
    run = J is not None and o['state'] == 'run'; o['about'] = about(base, m if url else '', me)
    jv = J is not None and (base == 'gen_video' or (base == 'upscale' and _is_vid(E, J.get('wf')))); u = _unit(A, base, jv); L = dict(W['L']); left = W['left']; sp = {}
    if J is not None:
        w = _what(E, J.get('wf'), J.get('ekey'), base, jv); e = _est(E, url, J.get('wf'), J.get('ekey'), J.get('mkey'), J.get('params'), J.get('in_w'), J.get('in_h')); ts = float(J.get('t_start') or 0); el = max(0.0, now - ts) if ts else 0.0
        if run:
            if J.get('seg') and J.get('nseg'): w = f"影片第{int(J['seg'])}段共{int(J['nseg'])}段"
            o['cur'] = {'what': w[:12], 'n': 1}
            if J.get('stall'): o['still'] = max(1, int((now - float(J.get('act_t') or J['stall'])) / 60)); sp['now'] = 0
            elif ts:
                p = E._prog(dict(J, est=None), now).get('prog') or 0; T = max(e, el) if e else el * 100 / p if p >= 10 and el >= 10 else 0   # 這一個照現在的樣子總共要幾秒（比平常久就算久的）
                k = (_sec(E, J.get('wf'), J.get('ekey')) if jv else (x['img'] / x['ni'] if x.get('ni') and x.get('img') else 1)) if (u == 'vid') == jv else 0
                if T and k: sp['now'] = round(k * 3600 / T, 1)
        else: L[w] = L.get(w, 0) + 1                                             # 在等放行的那一個：也是還沒做
        left = None if left is None or e is None else left + (max(e * 0.05, e - el) if run else e)
    a, b = ('vs', 'vt') if u == 'vid' else ('img', 'it')
    if x.get(a) and x.get(b): sp['avg'] = round(x[a] * 3600 / x[b], 1)
    if x.get('n'): sp['n'] = int(x['n'])
    if sp: o['speed'] = dict(sp, unit=UNIT[u])
    if L: o['work'] = lines(L)
    if left and (L or run): o['left_s'] = int(left)
    if x.get('bad'): o['bad'] = int(x['bad'])
    s = ask(E, m, url, W['wf']) if W['n'] and not run else ''
    if s: o['ask'] = _txt(s, 40)
    return o


# ---------- Stable 分頁 ----------
def stable(E, o):
    """gen_stable：排隊和做完的都在 sdcpp 自己那邊."""
    o['about'] = about('gen_stable'); S = E.__dict__.get('_sd')
    if S is None: return o
    import sdcpp
    now = time.time(); vid = lambda j: (sdcpp.PRESETS.get(j.get('preset')) or {}).get('kind') == 'vid'; sec = lambda j: float(j.get('frames') or 0) / float((sdcpp.PRESETS.get(j.get('preset')) or {}).get('fps') or 16)
    try: mt = (S.home / 'results.json').stat().st_mtime_ns
    except OSError: mt = 0
    c = _C.get('sd')
    if not c or c[0] != mt: c = _C['sd'] = (mt, S._results() if mt else [])
    R = [r for r in c[1] if now - float(r.get('t') or 0) < DAY]; ok = [r for r in R if not r.get('fail') and r.get('secs')]; job = S.job; Q = list(S.q); run = job is not None and o['state'] == 'run'; sp = {}

    def med(j):
        T = [float(r['secs']) for r in c[1] if r.get('secs') and r.get('preset') == j.get('preset') and int(r.get('frames') or 1) == (int(j.get('frames') or 0) if vid(j) else 1)][:15]
        return float(statistics.median(T)) if T else None
    V = [r for r in ok if vid(r)]; P = [r for r in ok if not vid(r)]; tv = sum(float(r['secs']) for r in V); tp = sum(float(r['secs']) for r in P)
    u = ('vid' if tv > tp else 'img') if ok else 'vid' if job is not None and vid(job) else 'img'
    if ok: sp['avg'] = round((sum(sec(r) for r in V) / tv if u == 'vid' else len(P) / tp) * 3600, 1); sp['n'] = len(ok)
    w = lambda j: f'{max(1, round(sec(j)))} 秒影片' if vid(j) else '圖片'; L = {}
    for j in Q + ([job] if job is not None and not run else []): L[w(j)] = L.get(w(j), 0) + 1
    T = [med(j) for j in Q + ([job] if job is not None else [])]
    if run:
        o['cur'] = {'what': w(job), 'n': 1}; el = now - float(job.get('t_run') or now); e = T[-1]
        if e and vid(job) == (u == 'vid'): sp['now'] = round((sec(job) if vid(job) else 1) * 3600 / max(e, el), 1)
        if e: T[-1] = max(e * 0.05, e - el)
    if sp: o['speed'] = dict(sp, unit=UNIT[u])
    if L: o['work'] = lines(L)
    if T and None not in T: o['left_s'] = int(sum(T))
    n = sum(1 for r in R if r.get('fail'))
    if n: o['bad'] = n
    return o


# ---------- 下載模型 ----------
def dl_log(E, b, s):
    """抓完一個檔：記多大、花幾秒（算最近 24 小時平均速度用；只有數字，沒有檔名）."""
    if b < MB or s <= 0: return
    try:
        now = time.time(); L = [x for x in dl_hist(E) if now - x[0] < DAY][-299:] + [[round(now), int(b), round(s, 1)]]
        E.db.x('INSERT OR REPLACE INTO kv(k, v, t) VALUES(?,?,?)', ('dl_hist', json.dumps(L), now))
    except Exception: pass


def dl_hist(E):
    try: r = E.db.one("SELECT v FROM kv WHERE k='dl_hist'"); return [x for x in json.loads(r['v']) if isinstance(x, list) and len(x) == 3] if r else []
    except Exception: return []


def _dl(o, now_bps, avg_bps, n, cur, rest):
    """下載的四欄一起放：cur／rest＝[(多大, 已經抓了多少)…]（不知道多大的是 0）."""
    sp = {}
    if o['state'] == 'run': sp['now'] = round(now_bps / MB, 1)
    if avg_bps: sp['avg'] = round(avg_bps / MB, 1); sp['n'] = n
    if sp: o['speed'] = dict(sp, unit='MB/s')
    for k, L in (('cur', cur), ('work', rest)):
        if not L: continue
        x = {'what': '模型', 'n': len(L)}; g = sum(z for z, _g in L) / GB
        if g >= 0.05 and all(z for z, _g in L): x['gb'] = round(g, 1)
        o[k] = x if k == 'cur' else [x]
    A = cur + rest; v = now_bps if o['state'] == 'run' and now_bps > MB else avg_bps
    if A and v and all(z for z, _g in A): o['left_s'] = int(sum(max(0, z - g) for z, g in A) / v)
    return o


def dl_local(E, o):
    """這台自己下載的."""
    o['about'] = about('dl_model'); L = list(E.dl.values()); now = time.time(); H = [x for x in dl_hist(E) if now - x[0] < DAY]; s = sum(x[2] for x in H); z = lambda v: (int(v.get('size') or 0), int(v.get('got') or 0))
    rest = [z(v) for v in L if v.get('state') in ('wait', 'retry')] + [(int(f.get('size') or 0), 0) for k, e in list(E.need.items()) if k[0] == '' and e.get('state') == 'hold' for f in e.get('files') or []]
    R = [v for v in L if v.get('state') == 'run']; _dl(o, sum(float(v.get('speed') or 0) for v in R), sum(x[1] for x in H) / s if s else 0, len(H), [z(v) for v in R], rest)
    n = sum(1 for v in L if v.get('state') == 'fail')
    if n: o['bad'] = n; o['ask'] = '模型下載失敗 到 ComfyRemote 按再下載'
    elif E.need_held('') and not R: o['ask'] = '缺模型 到 ComfyRemote 按下載'
    return o


def dl_helper(E, m, url, me, held):
    """幫手那台自己下載的（它的小程式在抓，這邊派的）：自己一格 dl_model_4080。以前沒有報，它在抓幾十 GB 也看不出來."""
    o = {'id': 'dl_model_' + m, 'label': f'下載模型（{m}）', 'kind': 'cpu', 'machine': m, 'state': 'idle', 'q': 0, 'about': about('dl_model', m, me)}
    if me: o['for'] = me
    now = time.time(); J = [dict(j) for j in list(E._hj().get(url) or []) if (j.get('kind') or 'download') == 'download']; live = [j for j in J if E._hj_live(j)]; on = E.helper_seen()['on']
    run = next((j for j in live if j.get('state') == 'run' and now - float(j.get('t') or 0) < E.HJ_STALE), None); cur = []; rest = []; sz = lambda f: int(f.get('size') or 0)
    for j in live:
        F = j.get('files') or []; k = min(len(F), int(j.get('done') or 0))
        if j is run and k < len(F):
            tot = sum(sz(f) for f in F); g = tot * float(j.get('pct') or 0) / 100 - sum(sz(f) for f in F[:k]); cur = [(sz(F[k]), max(0, min(sz(F[k]), int(g))))]; k += 1
        rest += [(sz(f), 0) for f in F[k:]]
    no = E.need_held(url); o['q'] = len(rest) + no; sp = 0.0
    if run:
        o['state'] = 'run'; o['prog'] = max(0, min(100, int(run.get('pct') or 0))); o['note'] = f"{int(run.get('done') or 0)}/{int(run.get('total') or 0)} 個檔"
        x = re.search(r'([\d.]+) (GB|MB)/秒', str(run.get('now') or '')); sp = float(x.group(1)) * (1024 if x.group(2) == 'GB' else 1) * MB if x else 0.0
    elif held: o['state'] = 'wait' if o['q'] else 'idle'
    elif rest and not on: o['block'] = _txt(f'{m} 的下載小程式沒開', 40)
    elif rest: o['state'] = 'wait'
    elif no: o['block'] = '使用者按了先不要下載'
    _dl(o, sp, 0, 0, cur, rest); n = sum(1 for j in J if j.get('state') == 'fail' and not E._hj_live(j) and now - float(j.get('t') or 0) < DAY)
    if n: o['bad'] = n
    if (rest or cur) and not on: o['ask'] = _txt(f'打開 {m} 的下載小程式', 40)
    elif n: o['ask'] = '模型下載失敗 到 ComfyRemote 按再下載'
    elif no and not run: o['ask'] = '缺模型 到 ComfyRemote 按下載'
    return o
