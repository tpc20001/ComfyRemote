"""🚦 效能調度（Dispatch）：ComfyRemote 接上 1060 TikLive 的調度中心（公版 v3，V0.4.87）.

- app/sched_client.py 是 TikLive 的公版客戶端，一字不差照抄（不要改；要改請 TikLive 改，三套一起換）。
- 這個檔只做 ComfyRemote 自己的部分：
  ・整套只有一個 Dispatch（放在 builtins：熱更新不會多開；每次熱更新把舊的停掉、照新程式重建一個）
  ・回報這套所有的動作（沒在跑的報 idle）：生圖／生影片／放大修復——這台算的一組、丟給幫手那台算的各一組——加上下載模型
  ・每個生圖工作送給 ComfyUI 之前先問中央（wait_go）；分段影片每一段之間再看一次（go）；被叫停就在原地等，叫卸模型就卸
  ・中央沒設定、連不到、或總開關關著 → 全部照原本的方式跑，絕不卡住
- 金鑰只存在這台的設定檔（dsp_key）：不寫進紀錄、不傳回手機、不進備份檔。帶 #v= 的公版畫面網址當場算、不存。
- V0.4.88：舊的 Lv 和上限畫面拿掉（ui 報 3）；每個功能單獨聽中央的：先後（sort_ids）、先停／放行（被停的留在排隊、不佔位子）、先停超過 10 分鐘把模型卸掉。
- V0.4.92（公版 REV 4，「停和繼續」）：先停不用等總開關；forced()＝使用者在調度按了「繼續」→ 自己的暫停通通解開（unlock）；
  每個動作多報 q（還有幾件在等）、block（被誰停著）、for（在幫哪一台）；記得上次被停的（剛開程式、還沒連上中央的那幾十秒照樣停著）。
  use.cpu＝整套含子程式用多少 CPU；子程式照 cpu_share 設硬上限（procs.py）。
- V0.4.93（共用規則 6「老闆的總覽」）：每個動作多報 speed、cur、work、left_s、about（整理在 dspwork.py）；幫手那台自己的下載多一格 dl_model_4080，一樣聽先停／放行。
- 舊的握手（hslink／app_handshake）、自動讓路留在背後當保底：中央在管的時候都不插手。
沒有 Qt。
"""
import builtins
import json
import re
import threading
import time

import dspwork
import procs

try:
    import sched_client as SC
    _ERR = ''
except Exception as _ex:                                                        # 很舊的 EXE 少了它要的模組：整套照原本的方式跑，設定頁會寫原因
    SC = None; _ERR = f'{type(_ex).__name__}: {_ex}'[:120]

APP = 'ComfyRemote'
_S = builtins.__dict__.setdefault('_ak_dsplink', {'D': None, 'ctx': {}, 'linger': {}, 'worked': {}, 'kinds': {}, 'gen': 0})
_S.setdefault('lk', threading.Lock())
BASE = (('gen_image', '生圖'), ('gen_video', '生影片'), ('upscale', '放大／修復'))   # 動作的 id 定了就不要改（公版 7.2）。丟給幫手那台算的：id 後面加 _機器代號（例如 gen_video_4080）、machine 寫那台
URL_RE = r'https?://[\w.\-]{1,120}(:\d{1,5})?'
KEY_RE = r'[0-9a-f]{32,64}'
MACHS = ('1060', '3060', '4080')
HOLD_FREE = 600.0                                                               # 按了「先停」這麼久：把模型從顯示卡卸掉
BOOT_WAIT = 45.0                                                                # 剛開程式、還沒連上中央：上次被按「先停」的先停著，最多等這麼久
LINGER = 8.0                                                                    # 同一台後面還有工作：兩個工作中間這幾秒照樣報「等著」，中央才不會以為做完了、把顯示卡分給別人又馬上要回來


def _E(): return _S['ctx'].get('eng')


def _off(tip=''):
    B = SC.BTN if SC is not None else {'icon': '🚦', 'dot': {'off': '#6b7280'}, 'tip': {'off': '效能調度：還沒設定中央網址和金鑰'}}
    return {'mode': 'off', 'tip': tip or B['tip']['off'], 'dot': B['dot']['off'], 'url': '', 'icon': B['icon']}


def _urls(E):
    L = E.cfg.get('dsp_urls') or []
    return [str(u).strip().rstrip('/') for u in (L if isinstance(L, list) else []) if re.fullmatch(URL_RE + '/?', str(u or '').strip())][:6]


def _machine(E):
    """這台是哪一台：設定裡選了就照選的；沒選問公版客戶端（看顯示卡、電腦名稱），整個程式只問一次（要開 nvidia-smi，可能幾秒）."""
    m = str(E.cfg.get('dsp_machine') or '')
    if m in MACHS: return m
    if 'auto_m' not in _S:
        try: _S['auto_m'] = str(SC.which_machine() or '') if SC is not None else ''
        except Exception: _S['auto_m'] = ''
    return _S['auto_m']


# ---------- 那個唯一的 Dispatch ----------
def bind(**kw):
    """開程式、熱更新都叫這個（eng＝引擎、ver＝版本）：把 Dispatch（重）建起來。在背景做，不卡畫面."""
    _S['ctx'].update({k: v for k, v in kw.items() if v is not None})
    _S['gen'] = int(_S.get('gen') or 0) + 1
    threading.Thread(target=_build, args=(_S['gen'],), name='DispatchBind', daemon=True).start()
    threading.Thread(target=_ticker, args=(_S['gen'],), name='DispatchTick', daemon=True).start()
    threading.Thread(target=_desk_loop, args=(_S['gen'],), name='DispatchDesk', daemon=True).start()


def _build(g=None):
    E = _E()
    if SC is None or E is None: return None
    try:
        mach = _machine(E)                                                      # 在鎖外面問（可能要幾秒）
        with _S['lk']:
            if g is not None and g != _S.get('gen'): return _S.get('D')         # 又被叫了一次：讓新的那次做
            old = _S.get('D')
            d = SC.Dispatch(app=APP, ver='V' + str(_S['ctx'].get('ver') or ''), urls=_urls(E), key=str(E.cfg.get('dsp_key') or ''), actions=actions,
                            machine=mach or '-', sys_fn=sys_fn, old_ui_removed=True)   # V0.4.88 舊的 Lv 和上限畫面拿掉了（回報 ui=3）
            if not mach: d.machine = ''                                         # 認不出是哪一台：不啟用，設定頁請使用者選
            if old is not None:
                try: old.stop()
                except Exception: pass
            rep0 = d.report                                                     # 公版客戶端沒有 use 這一欄：在外面加，檔案一字不改

            def report():
                o = rep0(); c = procs.use_cpu()
                if c is not None: o['use'] = {'cpu': round(c, 1)}
                return o
            d.report = report; _S['t0'] = time.time(); _S['D'] = d; d.start()
        return d
    except Exception as ex:
        try: E.log.w(f'🚦 效能調度：啟動失敗（照原本的方式跑）：{type(ex).__name__}: {ex}')
        except Exception: pass
        return None


def stop():
    d = _S.get('D'); _S['D'] = None
    if d is not None:
        try: d.stop()
        except Exception: pass


def btn(compact=False):
    """「🚦」按鈕要的東西（公版）：{'mode','tip','dot','url','icon'}。url 帶著只能看的金鑰：當場算，不要存、不要寫進紀錄."""
    d = _S.get('D')
    if SC is None: return _off(f'效能調度：這個版本的程式少了需要的模組（{_ERR}），照原本的方式跑')
    if d is None: return _off()
    try: return d.btn(bool(compact))
    except Exception: return _off()


def view_url(compact=False):
    d = _S.get('D')
    try: return d.view_url(bool(compact)) if d is not None else ''
    except Exception: return ''


def info():
    """設定頁用：現在的狀態和設定。金鑰只回「有沒有設定」."""
    E = _E(); d = _S.get('D'); b = btn()
    o = {'ok': True, 'have': SC is not None, 'err': _ERR, 'mode': b['mode'], 'tip': b['tip'], 'dot': b['dot'], 'spec': getattr(SC, 'SPEC', 0), 'rev': getattr(SC, 'REV', 0),
         'urls': _urls(E) if E is not None else [], 'key_set': bool(E is not None and re.fullmatch(KEY_RE, str(E.cfg.get('dsp_key') or ''))),
         'machine_set': (str(E.cfg.get('dsp_machine') or '') if E is not None else ''), 'machine_auto': str(_S.get('auto_m') or ''), 'machine': '', 'url_now': '', 'peers': [], 'acts': []}
    if d is not None:
        try:
            o.update(machine=d.machine, url_now=d.url if d.linked() else '', peers=list(d.peers), why=str(d.why or '')[:120])
            lab = {a['id']: a['label'] for a in actions()}                       # 畫面上寫中文名字（生圖、生影片…），不寫 id
            o['acts'] = [{'id': k, 'label': lab.get(k, k), 'state': v} for k, v in list((d.mine or {}).items())]
            if d.mode() == 'central': o['cpu_share'] = d.cpu_share()
        except Exception: pass
    return o


def set_conf(d):
    """使用者在設定頁改了中央網址／金鑰／這台是哪一台。金鑰空字串＝清掉；沒帶 key＝不動."""
    E = _E()
    if E is None: return {'ok': False, 'message': '程式還沒準備好'}
    if SC is None: return {'ok': False, 'message': f'這個版本的程式少了需要的模組（{_ERR}）'}
    if 'urls' in d:
        raw = d.get('urls'); L = raw if isinstance(raw, list) else re.split(r'[\s,，、;；]+', str(raw or ''))
        L = list(dict.fromkeys(str(u).strip().rstrip('/') for u in L if str(u).strip()))
        bad = [u for u in L if not re.fullmatch(URL_RE, u)]
        if bad: return {'ok': False, 'message': '網址格式不對：' + bad[0][:60] + '（要像 http://127.0.0.1:9061 這樣，後面不要再加別的）'}
        if len(L) > 6: return {'ok': False, 'message': '網址最多 6 個'}
        E.cfg.set('dsp_urls', L)
    if d.get('key') is not None:
        k = re.sub(r'\s+', '', str(d.get('key') or ''))
        if k and not re.fullmatch(KEY_RE, k): return {'ok': False, 'message': '金鑰格式不對：到 1060 的調度 App 最下面按「🔑」，把整串複製過來（不是公版畫面的網址）'}
        E.cfg.set('dsp_key', k)
    if 'machine' in d:
        m = str(d.get('machine') or ''); E.cfg.set('dsp_machine', m if m in MACHS else '')
    mach = _machine(E); D = _S.get('D')
    try: E.log.w(f'🚦 效能調度：設定改了（中央網址 {len(_urls(E))} 個、金鑰{"有" if E.cfg.get("dsp_key") else "沒有"}、這台是 {mach or "還認不出來"}）')
    except Exception: pass
    if D is None: _build()
    else:
        D.configure(urls=_urls(E), key=str(E.cfg.get('dsp_key') or ''), machine=mach or None)
        if not mach: D.machine = ''
    return {'ok': True, **info()}


def test(url=None):
    """設定頁的「測試連線」：每個網址通不通（問中央的 /api/sched/ping，不用金鑰）。只測格式對的網址."""
    E = _E()
    if SC is None: return {'ok': False, 'message': f'這個版本的程式少了需要的模組（{_ERR}）'}
    L = [str(url).strip().rstrip('/')] if url else (_urls(E) if E is not None else [])
    L = [u for u in L if re.fullmatch(URL_RE, u)][:6]
    if not L: return {'ok': False, 'message': '還沒填中央網址（或格式不對）'}
    R = []
    for u in L:
        try: R.append({'url': u, 'ok': bool(SC.Dispatch.ping(None, u))})
        except Exception: R.append({'url': u, 'ok': False})
    return {'ok': True, 'results': R, 'any': any(x['ok'] for x in R)}


# ---------- 回報：這套所有的動作 ----------
def _helpers(E, d=None):
    """[(幫手網址, 機器代號)]：代號從顯示卡名稱來（RTX 4080 → 4080），認不出來叫 helper；不會跟這台、也不會彼此重複."""
    me = (d.machine if d is not None else '') or ''; out = []; used = {me}
    for h in (E.cfg.get('helpers') or []):
        if not isinstance(h, dict) or not h.get('url'): continue
        m = re.search(r'(?:RTX|GTX)\s*(\d{4})', str(h.get('gpu') or ''), re.I); c = m.group(1) if m else 'helper'
        while c in used: c += 'b'
        used.add(c); out.append((str(h['url']), c))
    return out


def _lane(E, J, d):
    """這個工作在哪一台算 → (id 後面加的字, 機器代號)：這台 ('', '3060')；幫手 ('_4080', '4080')."""
    hu = J.get('helper')
    if not hu: return '', (d.machine if d is not None else '') or ''
    c = dict(_helpers(E, d)).get(str(hu)) or 'helper'
    return '_' + c, c


def _kind(E, name):
    """流程 → 哪一種動作：放大修復／生影片／生圖（一個流程只查一次）."""
    name = str(name or ''); K = _S.setdefault('kinds', {}); k = K.get(name)
    if k: return k
    if re.search(r'放大|修復|補幀|SeedVR|RTX|upscal', name, re.I): k = 'upscale'
    else:
        vid = bool(re.search(r'影片|H3|video|動起來|對嘴|LTX|Wan|SCAIL|Lucy', name, re.I))
        try:
            W = next((w for w in E.gen_workflows() if w['name'] == name), None)
            if W is not None: vid = bool(W.get('video_out')) or 'video' in (W.get('kinds') or [])
        except Exception: pass
        k = 'gen_video' if vid else 'gen_image'
    if len(K) > 500: K.clear()
    K[name] = k; return k


def _queued(E, d):
    """排隊裡每一台各有幾個（指定幫手的算那台；其他算這台）."""
    out = {}
    try:
        Q = list(E.gen_q)[:200]
        if not Q: return out
        me = (d.machine if d is not None else '') or ''; H = dict(_helpers(E, d))
        for r in E.db.q(f'SELECT lane FROM gen_jobs WHERE id IN ({",".join("?" * len(Q))})', Q):
            m = H.get(str((r['lane'] if 'lane' in r.keys() else '') or ''), me); out[m] = out.get(m, 0) + 1
    except Exception: pass
    return out


def central():
    """現在是不是中央在管（是 → 舊的握手、自動讓路都不要插手）."""
    d = _S.get('D')
    try: return d is not None and d.mode() == 'central'
    except Exception: return False


def held(aid):
    """使用者在效能調度按了「先停」（不用等總開關）。剛開程式、還沒連上中央：照上次記得的，最多等 BOOT_WAIT 秒."""
    d = _S.get('D')
    try:
        if d is None: return False
        if d.held(aid): return True
        return bool(d.ready() and not d.ok_t and time.time() - float(_S.get('t0') or 0) < BOOT_WAIT and aid in (_E().cfg.get('dsp_holds') or []))
    except Exception: return False


def now(aid):
    """V0.4.98（TikLive 通知 10）中央說「馬上停」：go＝false 而且 now＝1（1060 在忙、實驗室先用、這張卡調成 0%）."""
    d = _S.get('D')
    try: return bool(d is not None and d.mode() == 'central' and d._a(aid).get('now') and not d.go(aid))
    except Exception: return False


NOW_LEFT = 15                                                                   # 通知 11：確定這麼多秒內做得完的可以讓它做完


def _almost(E, jid, J):
    """now＝1 的時候，這張是不是 15 秒內就好了（照同流程、同設定以前跑過的時間；沒跑過、或已經超過預估太多＝不確定 → 停）."""
    t = time.time()
    if J.get('now_till'): return t < J['now_till']
    try:
        r = E.db.one('SELECT wf, ekey, mkey, params, in_w, in_h FROM gen_jobs WHERE id=?', (jid,)); e = E.gen_estimate(r['wf'], r['ekey'], r['mkey'], json.loads(r['params'] or '{}'), r['in_w'], r['in_h']) or {}
        left = float(e.get('sec') or 0) - (t - float(J['t_start']))
        if NOW_LEFT > 0 and e.get('sec') and '同設定' in str(e.get('how')) and -3 <= left <= NOW_LEFT: J['now_till'] = t + NOW_LEFT; return True
    except Exception: pass
    return False


def _stop_now(E, d):
    """正在算的馬上停、放回排隊最前面，放行後重跑（不算失敗）。圖和影片算到一半沒辦法暫停，只能停掉重來."""
    for jid, J in list(E.gen_active.items()):
        if J.get('dsp') != 'run' or not J.get('dsp_a') or J.get('cancel'): continue
        aid = J['dsp_a'] + _lane(E, J, d)[0]
        if now(aid) and not _almost(E, jid, J): J['requeue'] = True; J['cancel'] = True; E.log.w(f'🚦 效能調度：#{jid} 要馬上停（{_why(d, aid)}）→ 放回排隊，放行後重跑')
    s = E.__dict__.get('_sd')
    if _S.get('sd') == 'run' and s is not None and now('gen_stable') and s.yield_now(): E.log.w('🚦 效能調度：⚡ Stable 要馬上停 → 放回排隊，放行後重跑')


def active():
    """要不要照中央排一下：中央在管，或有任何一個被按了先停（總開關關著也算）."""
    d = _S.get('D')
    return central() or bool(d is not None and any(held(a) for a in (list(d.mine) or _E().cfg.get('dsp_holds') or [])))


# ---------- ▶ 繼續、⏸ 先停：每秒看一次（自己一條線，不管生圖那邊在忙什麼） ----------
def _ticker(g):
    while _S.get('gen') == g:
        time.sleep(1.0)
        try: tick()
        except Exception as ex:
            if time.time() - float(_S.get('tick_err') or 0) > 60:
                _S['tick_err'] = time.time()
                try: _E().log.w(f'🚦 效能調度：看先停／繼續時出錯：{type(ex).__name__}: {ex}')
                except Exception: pass


def tick():
    """① 按了「繼續」（forced 的編號變大）→ 自己的暫停解開 ② 被停／放行寫一行紀錄、記下來（重開還記得） ③ 子程式的 CPU 上限照 cpu_share."""
    E = _E(); d = _S.get('D')
    if E is None or d is None or getattr(E, 'stop_all', False): return
    if not (d.ready() and d.linked()): procs.set_cap(100); return
    _stop_now(E, d)
    ids = [a for a in d.mine if not a.startswith('comfy_desk')]; lab = _S.setdefault('lab', {}); SEEN = dict(E.cfg.get('dsp_forced') or {}); ch = False
    for aid in ids:
        f = d.forced(aid); old = SEEN.get(aid)
        if not f or f <= int(old or 0): continue
        SEEN[aid] = f; ch = True; pt = float((E.bg_who(_bgk(aid)) or {}).get('t') or 0)
        if old is None and pt > f: continue                                     # 換新版後第一次看到、但那是在這邊按暫停之前按的：不算
        unlock(E, aid, lab.get(aid, aid))
    if ch: E.cfg.set('dsp_forced', SEEN)
    H = sorted(a for a in ids if d.held(a)); H0 = sorted(E.cfg.get('dsp_holds') or [])
    if ids and H != H0:
        for a in H:
            if a not in H0: E.log.w(f'🚦 {lab.get(a, a)}：使用者在效能調度按了「先停」→ 停（工作留在排隊）')
        for a in H0:
            if a not in H: E.log.w(f'🚦 {lab.get(a, a)}：效能調度放行了 → 接著做')
        E.cfg.set('dsp_holds', H); d.poke()
    if d.mode() == 'central':                                                   # 份量是整套加起來的：先扣掉主程式自己用的
        c = d.cpu_share(); u = procs.use_cpu(); me = procs.self_cpu() if u is not None else 0.0
        procs.set_cap(100 if c >= 100 else max(5, c - (me or 0)))
    else: procs.set_cap(100)


def _bgk(aid): return 'dl' if aid == 'dl_model' else '' if aid.startswith('dl_model_') else 'gen'      # 幫手那台的下載在這邊沒有自己的暫停


def unlock(E, aid, label=''):
    """使用者在效能調度按了「繼續」：這個功能在這套軟體裡的暫停通通解開（跟自己按「繼續」一樣）。保護用的（硬碟滿、模型不知道去哪下載）不算暫停，照舊."""
    k = _bgk(aid); did = []
    if k and aid != 'gen_stable' and E.bg_hold(k): did.append(E.bg_by(k) or '暫停'); E.bg_set_pause(k, False, '效能調度按了繼續')
    H = {c: u for u, c in _helpers(E, _S.get('D'))}
    base, _x, c = aid.rpartition('_'); u = H.get(c) if base in dict(BASE) or base == 'dl_model' else None
    if aid == 'dl_model': n = E.need_release('')
    elif aid == 'gen_stable' or (base == 'dl_model' and not u): n = 0
    elif base == 'dl_model': n = E.need_release(u)
    elif u: n = E.need_release(u, lambda wf: _kind(E, wf) == base); E.__dict__.get('_hbad', {}).pop(u, None)
    else: n = E.need_release('', lambda wf: _kind(E, wf) == aid)
    if n: did.append(f'{n} 個流程按過「先不要下載」')
    E.log.w(f'🚦 {label or aid}：使用者在效能調度按了「繼續」' + ('，解開：' + '、'.join(did) if did else '（這邊沒有東西擋著）'))
    d = _S.get('D'); d is not None and d.poke()


def _boosted(d, base, m):
    b = (d.r or {}).get('boost') or {}
    return b.get('app') == APP and (b.get('action') or base) in (base, base + '_' + m) and (b.get('machine') or m) == m


def _key(d, base, suf, m):
    """先後：⚡ 先做的最前面 → 順位高的前面。一樣的照原本排隊的順序（所以不直接用 rank，它會照動作清單的順序分先後）."""
    return (0 if _boosted(d, base, m) else 1, -d.tier(base + suf))


def _kinds(E, d, m0=None):
    """排隊裡每一台、每一種各有幾個（{機器: {動作: 個數}}）。只算輪到就真的做得了的：模型還在下載的、幫手跑不了的不算
    （不然會跟中央說「在等」、別人都讓開了卻沒人做）."""
    out = {}; me = d.machine or ''; H = dict(_helpers(E, d)); Q = list(E.gen_q)[:200]
    if not Q: return out
    ok = {}
    for r in E.db.q(f'SELECT wf, lane FROM gen_jobs WHERE id IN ({",".join("?" * len(Q))})', Q):
        u = str(r['lane'] or ''); m = H.get(u, me); wf = r['wf']
        if m0 is not None and m != m0: continue
        if (m, wf) not in ok:
            if m == me: ok[(m, wf)] = not E._dl_pending(wf)
            else: ok[(m, wf)] = bool((E.__dict__.get('_hcan', {}).get((u, wf)) or {}).get('ok'))
        if ok[(m, wf)]: k = _kind(E, wf); D_ = out.setdefault(m, {}); D_[k] = D_.get(k, 0) + 1
    return out


def sort_ids(E, rows, url=''):
    """rows＝[(工作編號, 流程)]，同一台的（url＝幫手網址，空的＝這台）。照中央的先後排好、被「先停」的拿掉，回工作編號清單。中央沒在管 → 原本的順序."""
    d = _S.get('D'); told = _S.setdefault('told', set()); ids = [i for i, _w in rows]
    if not active(): bad = set(); out = ids
    else:
        m = dict(_helpers(E, d)).get(url, 'helper') if url else (d.machine or ''); suf = '_' + m if url else ''
        K = {i: _kind(E, w) for i, w in rows}; bad = {i for i in ids if held(K[i] + suf)}
        out = sorted([i for i in ids if i not in bad], key=lambda i: _key(d, K[i], suf, m))     # sorted 不會打亂一樣的
        busy = any(str(J.get('helper') or '') == url for J in E.gen_active.values()); T = _S.setdefault('hold_t', {})
        if bad and not out and not busy:                                         # 這台剩下的全部被按了先停：太久就把顯示卡還出來
            t0 = T.setdefault(m, time.time())
            if t0 and time.time() - t0 > HOLD_FREE: T[m] = 0; threading.Thread(target=_free, args=(E, url), daemon=True).start()
        else: T.pop(m, None)
    for i in ids:
        if i in bad and i not in told: told.add(i); E.db.x("UPDATE gen_jobs SET msg=? WHERE id=?", ('🚦 在效能調度按了「先停」，放行後自己接著做', i))
        elif i not in bad and i in told: told.discard(i); E.db.x("UPDATE gen_jobs SET msg='' WHERE id=? AND msg LIKE '🚦%'", (i,))
    return out


def _free(E, url=''):
    try:
        import comfy
        u = url or (E.comfy_status() or {}).get('url')
        comfy.Comfy(u).free(); E.log.w('🚦 效能調度：先停超過 10 分鐘，叫 ComfyUI 把模型卸掉')
        setattr(E, '_last_wf_h' if url else '_last_wf', None)
    except Exception: pass


# ---------- ⚡ Stable 分頁（stable-diffusion.cpp）：自己一個動作 gen_stable
def sd_state(s): _S['sd'] = s; d = _S.get('D'); d is not None and d.poke()


def sd_hold(E, J):
    """按了「先停」：在這裡等，不佔顯示卡的位子（Comfy 那邊可以先做）."""
    while held('gen_stable'):
        if J.get('stop'): raise InterruptedError
        E.sd_busy = False
        if _S.get('sd') != 'wait': sd_state('wait')
        J['msg'] = '🚦 在效能調度按了「先停」，放行後自己接著做'; time.sleep(0.5)


def sd_gate(E, J):
    """開始前問中央。True＝可以跑；False＝等的時候被按了先停（回去 sd_hold 等）."""
    d = _S.get('D')
    if not central(): sd_state('run'); return True
    sd_state('wait'); t0 = time.time()

    def chk():
        s = int(time.time() - t0)
        if s >= 2: J['msg'] = f'🚦 等效能調度放行（{_why(d, "gen_stable")}，等了 {s} 秒）'
        return bool(J.get('stop')) or held('gen_stable')
    ok = d.wait_go('gen_stable', cancel=chk)
    if J.get('stop'): raise InterruptedError
    if ok: sd_state('run')
    return ok


def _prog(E, J, now):
    """正在算的這個：整體進度（%）和大概還要幾秒（給中央判斷「快做完的讓它做完」）."""
    try:
        try: P = json.loads(J.get('params') or '{}') if isinstance(J.get('params'), str) else (J.get('params') or {})
        except Exception: P = {}
        try: est = E.gen_estimate(J.get('wf'), J.get('ekey'), J.get('mkey'), P, J.get('in_w'), J.get('in_h'))
        except Exception: est = None
        if J.get('stall'): est = None                                           # V0.4.93 卡住了：進度照 ComfyUI 真的做到哪，不要照時間一直往上爬（看起來像有在動）
        p = E._prog(dict(J, est=est), now).get('prog'); ts = float(J.get('t_start') or 0); sec = (est or {}).get('sec'); eta = None
        if ts and sec: eta = max(0.0, float(sec) - (now - ts))
        elif ts and p and float(p) >= 5: eta = (now - ts) * (100 - float(p)) / float(p)
        return (None if p is None else int(max(0, min(100, round(float(p)))))), (None if eta is None else int(max(0, min(3600, eta))))
    except Exception: return None, None


def _sd_row(E):
    o = {'id': 'gen_stable', 'label': 'Stable 生圖', 'kind': 'compute', 'exclusive': True, 'state': _S.get('sd') or 'idle', 'q': 0}
    try:
        S = E.__dict__.get('_sd'); job = getattr(S, 'job', None); o['q'] = len(getattr(S, 'q', None) or []) + (1 if job is not None and o['state'] != 'run' else 0)
        if o['q'] and o['state'] == 'idle' and E.gen_active: o['block'] = '等 Comfy 生圖那個做完'
    except Exception: pass
    _S.setdefault('lab', {})['gen_stable'] = o['label']; return o


# ---------- V0.5.07 🖥 你自己在電腦版 ComfyUI 按「執行」的 ----------
# 跟 ComfyRemote 用的是同一個 ComfyUI，看它的排隊就知道有沒有「不是我們送的」。報成自己的一格（順位跟 ComfyRemote 一樣，預設高），別套軟體才會讓開。
# 只看有幾個、是不是在跑：不看內容、不碰它（不能停、不能改）。
DESK_KEEP = 60.0                                                                # 做完以後先幫你留著顯示卡這麼久：你可能看一眼就再按一次


def _mine_q(E, x):
    """排隊裡的這一個是不是我們自己送的."""
    try: pid = str(x[1]); cid = str((x[3] or {}).get('client_id') or '') if len(x) > 3 and isinstance(x[3], dict) else ''
    except Exception: return True
    return cid.startswith('cr-') or pid in {str(J.get('pid') or '') for J in list(E.gen_active.values())} or pid in _S.setdefault('pids', [])


def desk_look(E, url, m, now=None):
    import comfy
    now = now or time.time(); D = _S.setdefault('desk', {}); o = D.setdefault(m, {'run': 0, 'wait': 0, 't0': 0.0, 'end': 0.0}); was = o['run'] or now - o['end'] < DESK_KEEP
    for J in list(E.gen_active.values()):                                       # 我們送過的編號記一下：剛做完、排隊還沒清掉的那一下不要認錯
        p = str(J.get('pid') or ''); L = _S.setdefault('pids', [])
        if p and p not in L: L.append(p); del L[:-200]
    try: q = comfy.Comfy(url).queue() if url else {}; o['bad'] = 0              # url 是空的＝那台的 ComfyUI 關了
    except Exception:                                                           # 載模型的時候會幾秒不回話：先照上次的，連續 10 次才當作沒了
        o['bad'] = o.get('bad', 0) + 1
        if o['bad'] < 10: return False
        q = {}
    r = sum(1 for x in q.get('queue_running') or [] if not _mine_q(E, x)); w = sum(1 for x in q.get('queue_pending') or [] if not _mine_q(E, x))
    if r and not o['run']: o['t0'] = now
    if o['run'] and not r: o['end'] = now
    ch = bool(r) != bool(o['run']); o.update(run=r, wait=w)
    if ch and r and not was: E.log.w(f'🚦 你在 {m or "這台"} 的電腦版 ComfyUI 按了執行：跟調度說，請別套讓開')
    return ch


def _desk_loop(g):
    while _S.get('gen') == g:
        time.sleep(3.0); E = _E(); d = _S.get('D')
        if E is None or d is None or getattr(E, 'stop_all', False): continue
        try:
            if not d.linked(): continue
            st = E.comfy_status_bg() if (E.comfy_st.get('url') or time.time() - E.comfy_st['t'] > 20) else {}; L = ([(st.get('url'), d.machine or '')] if st.get('url') else []) + [(u, c) for u, c in _helpers(E, d) if E.lane_online(u)]; ch = False
            L += [('', m) for m, o in list((_S.get('desk') or {}).items()) if (o['run'] or o['wait']) and m not in {c for _u, c in L}]
            for u, m in L: ch = desk_look(E, u, m) or ch
            if ch: d.poke()                                                     # 一開始、一做完馬上說，不等 5 秒
        except Exception as ex: _warn(E, f'看電腦版 ComfyUI 的排隊出錯：{type(ex).__name__}: {ex}')


def _desk_row(m, suf='', busy=False):
    o = {'id': 'comfy_desk' + suf, 'label': '電腦版 ComfyUI' + (f'（{m}）' if suf else ''), 'kind': 'compute', 'exclusive': True, 'state': 'idle', 'q': 0,
         'about': (f'你自己在 {m} 的 ComfyUI' if suf else '你自己在電腦上的 ComfyUI') + ' 按執行的。做完會多留一分鐘。這裡停不了它'}
    if suf: o['machine'] = m
    D = (_S.get('desk') or {}).get(m) or {}; now_ = time.time(); o['q'] = int(D.get('wait') or 0)
    if D.get('run'): o['state'] = 'run'; o['cur'] = {'what': '生圖或影片', 'n': 1}
    elif D.get('end') and now_ - D['end'] < DESK_KEEP and not busy: o['state'] = 'run'; o['note'] = '做完了 先留著'   # busy＝我們自己有工作在等同一張卡：不用留，直接接著算
    if o['q']: o['work'] = [{'what': '生圖或影片', 'n': o['q']}]
    _S.setdefault('lab', {})[o['id']] = o['label']; return o


def _dl_row(E):
    o = {'id': 'dl_model', 'label': '下載模型', 'kind': 'cpu', 'state': 'idle', 'q': 0}
    try:
        L = list(E.dl.values()); R = [v for v in L if v.get('state') == 'run']; q = sum(1 for v in L if v.get('state') in ('wait', 'retry')); no = E.need_held(''); o['q'] = q + no
        if R:
            o['state'] = 'run'; sz = sum(float(v.get('size') or 0) for v in R); got = sum(float(v.get('got') or 0) for v in R)
            if sz > 0: o['prog'] = int(max(0, min(100, got * 100 / sz)))
            o['note'] = f'{len(R)} 個檔'
        elif held('dl_model') or now('dl_model'): o['state'] = 'wait' if o['q'] else 'idle'
        elif q and E.bg_hold('dl'): o['block'] = E.bg_by('dl')[:40]
        elif q and all(v.get('state') == 'retry' for v in L if v.get('state') in ('wait', 'retry')): o['block'] = '網路斷了 等一下自己再試'
        elif q: o['state'] = 'wait'
        elif no: o['block'] = '使用者按了先不要下載'
        o['limit'] = {'unit': 'MB/s', 'now': round(sum(float(v.get('speed') or 0) for v in R) / (1 << 20), 1), 'cap': dl_limit(), 'set': [0, 10, 25, 50, 80, 100]}
    except Exception: pass
    _S.setdefault('lab', {})['dl_model'] = o['label']; return o


def dl_limit():
    """使用者在調度 App 設的下載速度上限（MB/s）；0＝沒設（照自己的）."""
    d = _S.get('D')
    try: return max(0, int(d._a('dl_model').get('limit') or 0)) if d is not None and d.linked() else 0
    except Exception: return 0


def _waits(E, d):
    """真的還在等的：({(機器, 動作): 幾件}, {(機器, 動作): 有哪些流程})。不管現在做不做得了，全部都算."""
    n = {}; w = {}; me = d.machine if d is not None else ''; H = dict(_helpers(E, d))
    for r in E.db.q("SELECT wf, lane, COUNT(*) c FROM gen_jobs WHERE state='wait' GROUP BY wf, lane"):
        k = (H.get(str(r['lane'] or ''), me or ''), _kind(E, r['wf'])); n[k] = n.get(k, 0) + int(r['c']); w.setdefault(k, set()).add(r['wf'])
    return n, w


def _block(E, m, url, wfs):
    """被誰、為什麼停著（最多 40 字，沒有就回空的）。只寫這套自己的原因；被中央叫停的中央自己知道."""
    if E.bg_hold('gen'): return E.bg_by('gen')
    if url:
        if (E.__dict__.get('_hstat') or {}).get(url) and not E.lane_online(url): return f'{m} 的 ComfyUI 沒開或電腦關著'
    elif getattr(E, 'gen_wait', ''): return 'ComfyUI 沒開'
    elif getattr(E, 'sd_busy', False): return '等 Stable 分頁那個做完'
    N = [E.need.get((url, w)) for w in wfs]
    if N and all(N):
        S = {e['state'] for e in N}
        return '缺模型 使用者按了先不要下載' if 'hold' in S else '缺模型 不知道去哪下載' if 'cant' in S else '缺的模型下載失敗' if 'fail' in S else '缺模型 正在下載'
    return ''


def actions():
    """這套「所有」的動作（公版客戶端每 5 秒、或狀態一變就來拿一次）。沒在跑的報 idle。
    一台電腦同時只會有一個 ComfyRemote 的動作不是 idle（ComfyUI 一次算一個）。note 只放數字類的：不放檔名、提示詞、路徑."""
    E = _E(); d = _S.get('D'); out = []
    if E is None: return out
    try:
        me = (d.machine if d is not None else '') or ''; now = time.time(); cur = {}
        for J in list(E.gen_active.values()):
            _suf, m = _lane(E, J, d); cur[m] = (J.get('dsp_a') or _kind(E, J.get('wf')), 'run' if J.get('dsp') == 'run' else 'wait', J)
        for m, (base, until) in list(_S['linger'].items()):
            if until <= now: _S['linger'].pop(m, None)
            elif m not in cur: cur[m] = (base, 'wait', None)
        try: WN, WF = _waits(E, d)
        except Exception: WN, WF = {}, {}
        Q = _queued(E, d); KQ = _kinds(E, d) if d is not None and d.mode() == 'central' else {}

        def queued(base, m, suf):
            """沒在做、但排隊裡有這一種：什麼時候報「等著」。① 被按了先停（中央不會為它叫別人讓）② 它該排在現在這個前面（中央才會叫現在這個讓）③ 現在這個被停著。
            其他的照原本的順序輪，不報等著（報了中央會以為兩個搶同一張卡，先後就亂了），只寫排隊幾個."""
            if not (KQ.get(m) or {}).get(base): return False
            if held(base + suf): return True
            c = cur.get(m)
            if c is None or (not suf and getattr(E, 'sd_busy', False)): return False
            return held(c[0] + suf) or _key(d, base, suf, m) < _key(d, c[0], suf, m)

        def row(base, label, m, suf, url=''):
            o = {'id': base + suf, 'label': label + (f'（{m}）' if suf else ''), 'kind': 'compute', 'exclusive': True, 'state': 'idle'}
            if suf: o['machine'] = m
            c = cur.get(m)
            if c and c[0] == base:
                o['state'] = c[1]; J = c[2]; nt = []
                if J is not None and c[1] == 'run':
                    p, eta = _prog(E, J, now)
                    if p is not None: o['prog'] = p
                    if eta is not None: o['eta_s'] = eta
                    if J.get('seg') and J.get('nseg'): nt.append(f"第 {int(J['seg'])}/{int(J['nseg'])} 段")
                if Q.get(m): nt.append(f'排隊 {Q[m]}')
                if nt: o['note'] = ' '.join(nt)[:24]
            elif KQ.get(m, {}).get(base):
                o['note'] = f'排隊 {KQ[m][base]}'
                if queued(base, m, suf): o['state'] = 'wait'
            q = WN.get((m, base), 0)
            if c and c[0] == base and c[2] is not None and c[1] == 'wait': q += 1  # 在等放行的那一個也還沒做
            o['q'] = q
            if suf and me: o['for'] = me                                         # 這台派給那台幫忙算的
            if held(base + suf):
                if q and o['state'] != 'run': o['state'] = 'wait'                  # 被先停的：有東西在等就報 wait（中央不會為它叫別人讓）
            elif q and o['state'] != 'run' and not (c and c[0] == base and c[2] is not None):
                b = _block(E, m, url, WF.get((m, base)) or set())                 # 自己的原因做不了：只報 q 和 block，不報 wait（報了中央會叫別人讓出顯示卡，卻沒人用）
                if b: o['block'] = b[:40]; o['state'] = 'idle'
            _S.setdefault('lab', {})[o['id']] = o['label']
            return more(o, dspwork.add, base, m, url, c[2] if c and c[0] == base else None, HM, me)

        def more(o, f, *a):
            """V0.4.93 加上總覽要的（在做什麼、多快、還有多少）。整理失敗就照原本的報，不能因為這個少報一格."""
            b = dict(o)
            try: return f(E, o, *a)
            except Exception as ex: _warn(E, f'整理 {o["id"]} 的速度和數量出錯（照舊報）：{type(ex).__name__}: {ex}'); return b
        HL = _helpers(E, d); HM = dict(HL)
        for base, label in BASE: out.append(row(base, label, me, ''))
        for _u, code in HL:
            for base, label in BASE: out.append(row(base, label, code, '_' + code, _u))
        out.append(more(_sd_row(E), dspwork.stable))
        out.append(more(_dl_row(E), dspwork.dl_local))
        for _u, code in HL:                                                       # 幫手那台自己的下載（它的小程式在抓）
            a = 'dl_model_' + code
            try: out.append(dspwork.dl_helper(E, code, _u, me, held(a))); _S.setdefault('lab', {})[a] = out[-1]['label']
            except Exception as ex: _warn(E, f'整理 {a} 出錯：{type(ex).__name__}: {ex}')
        busy = lambda m: m in cur or any(v for (x, _b), v in WN.items() if x == m)
        out.append(_desk_row(me, '', busy(me))); out += [_desk_row(code, '_' + code, busy(code)) for _u, code in HL]   # V0.5.07 你自己在電腦上按執行的
    except Exception as ex: _warn(E, f'整理動作清單出錯（這次少報）：{type(ex).__name__}: {ex}')
    return out


def _warn(E, s):
    if time.time() - float(_S.get('act_err_t') or 0) < 60: return
    _S['act_err_t'] = time.time()
    try: E.log.w('🚦 效能調度：' + s)
    except Exception: pass


def sys_fn():
    """這台的用量（給調度 App 畫面看）：CPU、記憶體、顯示卡 %、顯示記憶體 [用掉, 總共] GB."""
    E = _E(); P = getattr(E, 'perf', None)
    if P is None: return None
    try:
        o = {'cpu': round(float(P.cpu or 0)), 'ram': round(float(P.ram or 0)), 'disk': []}; g = P.gpu
        if g:
            o['gpu'] = round(float(g.get('util') or 0))
            if g.get('mem_t'): o['vram'] = [round(float(g.get('mem') or 0) / 1024, 1), round(float(g['mem_t']) / 1024, 1)]
        return o
    except Exception: return None


# ---------- 照中央的：生圖的工作開始前、分段影片每一段之間 ----------
def _why(d, aid=''):
    try:
        if aid and d.reason(aid): return d.reason(aid)
        b = (d.r or {}).get('boost')
        if b and b.get('app') and b.get('app') != APP: return f"⚡ {str(b['app'])[:16]} 絕對優先中"
    except Exception: pass
    return '別的軟體在用這台的顯示卡'


def gate(E, J, C=None, again=False):
    """一個生圖工作送給 ComfyUI 之前（again＝分段影片的下一段之前）問中央可不可以算。回等了幾秒。
    中央沒在管（沒設定／連不到／總開關關著）→ 馬上回，照原本的方式跑。使用者取消 → 丟 InterruptedError（走原本取消的路）."""
    d = _S.get('D'); suf, m = _lane(E, J, d); base = J.get('dsp_a') or _kind(E, J.get('wf')); aid = base + suf
    J['dsp_a'] = base; J['dsp_m'] = m; _S['linger'].pop(m, None); w = _S['worked'].pop(m, 0)
    if d is None or (d.mode() != 'central' and not held(aid)):
        J['dsp'] = 'run'
        if d is not None: d.poke()
        return 0.0
    if again and d.go(aid): return 0.0                                          # 下一段：中央沒叫停就接著算
    t0 = time.time(); J['dsp'] = 'wait'; keep = J.get('msg'); S = {'free': False, 't': 0.0}; jid = J.get('id')
    if w and not again:                                                         # 上一個工作算了多久：照中央給的份量先歇一下（最多 5 秒；份量 100 就不歇）
        J['msg'] = '🚦 照效能調度給的份量歇一下…'
        try: d.pace(aid, float(w))
        except Exception: pass

    def yield_():                                                               # 要不要把位子讓出來（工作放回排隊、不算失敗；分段影片記得做到哪）
        if held(aid):
            if not again: return True                                           # 還沒開始就被按先停：放回排隊
            S['h'] = S.get('h') or time.time()
            if time.time() - S['h'] > HOLD_FREE:
                try: C.free()
                except Exception: pass
                return True
        else: S.pop('h', None)
        if time.time() < S.get('n', 0): return False
        S['n'] = time.time() + 1.0
        for k in (_kinds(E, d, m).get(m) or {}):                                # 排隊裡有另一種該先做、而且中央點頭了 → 換它
            if k != base and d.acked.get(k + suf) == 'wait' and d.go(k + suf) and (held(aid) or _key(d, k, suf, m) < _key(d, base, suf, m)): return True
        return False

    def chk():                                                                  # wait_go 每 0.2 秒來問一次「取消了嗎」：順便更新畫面上的字、照中央說的把模型從顯示卡卸掉
        now = time.time()
        if now - S['t'] >= 1.0:
            S['t'] = now; s = int(now - t0)
            if s >= 2: J['msg'] = f'🚦 等效能調度放行（{_why(d, aid)}，等了 {s} 秒）'
            if not S['free'] and C is not None and d.unload(aid):
                S['free'] = True
                try: C.free(); E.log.w(f'🚦 效能調度：#{jid} 中央請這邊先放掉顯示卡記憶體，已經叫 ComfyUI 把模型卸掉')
                except Exception: pass
        if J.get('cancel') or getattr(E, 'stop_all', False): return True
        if yield_(): J['requeue'] = True; return True
        return False
    ok = d.wait_go(aid, cancel=chk)
    if not ok:
        J['dsp'] = 'idle'; d.poke(); raise InterruptedError
    J['dsp'] = 'run'; J['msg'] = keep or '準備中…'; d.poke(); waited = time.time() - t0
    if waited >= 2:
        try: E.log.w(f'🚦 效能調度：#{jid} 等了 {waited:.0f} 秒才輪到（{aid}）')
        except Exception: pass
    return waited


def rest(E, J, worked_s):
    """分段影片做完一段：照中央給的份量歇一下（最多 5 秒；份量 100、或中央沒在管就不歇）。回歇了幾秒."""
    d = _S.get('D')
    if d is None or d.mode() != 'central' or not J.get('dsp_a'): return 0.0
    suf, _m = _lane(E, J, d)
    try: return d.pace(J['dsp_a'] + suf, float(worked_s))
    except Exception: return 0.0


def leave(E, J, worked=0.0):
    """這個工作結束了（做完、失敗、取消都算；要在它從「正在做」拿掉之後叫）。
    同一台後面還有要做的 → 接下來幾秒照樣報「等著」；沒有 → 報閒著。馬上跟中央講，別人才能馬上接著用."""
    d = _S.get('D'); m = J.get('dsp_m'); base = J.get('dsp_a')
    if base is None or m is None: return
    J['dsp'] = 'idle'
    try:
        if d is not None and d.mode() == 'central':                             # 接下來該做哪一種：linger 就報那一種（被按先停的不算）
            suf, _m = _lane(E, J, d); L = [k for k in (_kinds(E, d, m).get(m) or {}) if not held(k + suf)]
            more = bool(L); L.sort(key=lambda k: (_key(d, k, suf, m), k != base)); base = L[0] if L else base
        else: more = bool(_queued(E, d).get(m))
        if more and (E.bg_pause.get('gen') or (J.get('helper') is None and E.bg_hold('gen'))): more = False  # 生圖暫停中：排隊的不會馬上做，不要佔著
        if more:
            _S['linger'][m] = (base, time.time() + LINGER)
            if worked and worked > 0: _S['worked'][m] = float(worked)
        else: _S['linger'].pop(m, None); _S['worked'].pop(m, None)
    except Exception: pass
    if d is not None: d.poke()
