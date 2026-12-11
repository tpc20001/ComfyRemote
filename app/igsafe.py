"""V0.4.17 IG 下載：照搬 YT Download（tpc20001/YTDown app.js／Net.kt）的做法。

順序（5.1）：① 不登入：嵌入頁 /p/{短碼}/embed/captioned/  ② 不登入：yt-dlp（不給 IG 登入）  ③ 最後才用小號打 /api/v1/media/{pk}/info/
限時動態：不登入抓不到，直接用小號。
帳號安全（5.2、5.3）：
  用登入：每次隔 10～20 秒；一小時最多 30 次、一天 150 次；一小時超過 10 次 → 約 96 秒一次
  不登入：每次隔 6～12 秒；一小時 60、一天 300；一小時超過 10 次 → 約 48 秒一次
  要等超過 5 分鐘 → 工作回去排隊（IG_COOL），不卡著
  IG 說太頻繁 → 登入和不登入全部停 2 小時（12 小時內再被說 4、8 小時）
  要驗證／疑似自動化 → 用登入的永久停用，直到重貼（換帳號或處理完）
  不認登入 → 用登入的停用，直到重貼
判斷 IG 回應（第 6 節）照 igCheck 抄：Please wait 常常是 401，要先看內容有沒有 wait。
次數、暫停狀態存在電腦 Data\\ig_safe.json（程式重開也記得）；登入的三個值存在 Data\\ig_cookie.json，只記 sessionid 的指紋做比對。"""
import hashlib, json, os, random, re, threading, time, urllib.error, urllib.parse, urllib.request

UA = 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36'   # Net.kt 的 UA
IG_HDR = {'X-IG-App-ID': '936619743392459', 'X-Requested-With': 'XMLHttpRequest', 'Referer': 'https://www.instagram.com/', 'Accept': '*/*'}
IG_GAP, IG_JIT, IG_HOUR, IG_DAY, IG_COOL = 10, 10, 30, 150, 2 * 3600
PUB_GAP, PUB_JIT, PUB_HOUR, PUB_DAY = 6, 6, 60, 300
FOREVER = 3650 * 86400
CODE_RE = re.compile(r'instagram\.com/(?:[^/?#]+/)?(p|reel|reels|tv)/([A-Za-z0-9_-]+)')
STORY_RE = re.compile(r'instagram\.com/stories/[^/]+/(\d+)')


class IGErr(Exception):
    """kind：IG_LOGIN／IG_VERIFY／IG_RATE／IG_HTTP／IG_NONE／IG_COOL／IG_URL／IG_STORY；det＝IG 回應的前面一小段（給人看）."""
    def __init__(self, kind, det='', until=0):
        super().__init__(kind + (' ' + det if det else '')); self.kind = kind; self.det = det; self.until = until


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None   # IG 不自動跟轉址：跟一次就是問 IG 二十幾次


def ig_code(u):
    u = str(u or ''); m = CODE_RE.search(u)
    if m: return {'code': m.group(2)}
    st = STORY_RE.search(u)
    return {'pk': st.group(1), 'code': st.group(1)} if st else None


def ig_pk(code):
    A = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'; n = 0
    for c in code[:11 if len(code) > 12 else len(code)]: n = n * 64 + A.index(c)
    return str(n)


def ig_check(status, body):
    """照 app.js igCheck 判斷 IG 的回應（順序不能換）."""
    body = body or ''
    det = lambda t: f'[{status}] ' + re.sub(r'\s+', ' ', str(t or ''))[:90]
    if 300 <= status < 400 or re.search(r'follow-up requests|^REDIRECT', body, re.I):
        raise IGErr('IG_VERIFY' if re.search(r'challenge|checkpoint', body, re.I) else 'IG_LOGIN', det(body))
    if re.search(r'challenge_required|checkpoint_required|feedback_required|consent_required|sentry_block|spam|suspicious|automated', body, re.I):
        raise IGErr('IG_VERIFY', det(body))
    try: j = json.loads(body)
    except ValueError:
        raise IGErr('IG_RATE' if status == 429 else 'IG_LOGIN' if (status in (401, 403) or re.search(r'login|<html', body, re.I)) else 'IG_HTTP', det(body))
    if isinstance(j, dict) and (j.get('status') == 'fail' or j.get('require_login')):
        msg = str(j.get('message') or '')
        raise IGErr('IG_RATE' if (status == 429 or re.search(r'wait|few minutes', msg, re.I)) else 'IG_LOGIN' if (j.get('require_login') or re.search(r'login|checkpoint', msg, re.I)) else 'IG_NONE',
                    det(msg or ('require_login' if j.get('require_login') else '')))
    return j


def parse_v1(it):
    """登入 API 的貼文（igParse）→ {user, code, items:[{url, video}]}."""
    area = lambda x: int(x.get('width') or 0) * int(x.get('height') or 0)
    best = lambda a: max(a, key=area) if a else None
    L = it.get('carousel_media') or [it]
    items = []
    for m in L:
        v = best(m.get('video_versions') or []); im = best(((m.get('image_versions2') or {}).get('candidates')) or [])
        s = v or im
        if s and s.get('url'): items.append({'url': s['url'], 'video': bool(v)})
    return {'user': ((it.get('user') or {}).get('username') or ''), 'code': it.get('code') or str(it.get('pk') or it.get('id') or '').split('_')[0], 'items': items, 't': it.get('taken_at') or 0}


def parse_gql(m):
    """公開資料（GraphImage／GraphVideo／GraphSidecar，igParseV1）."""
    kids = [e.get('node') or {} for e in (((m.get('edge_sidecar_to_children') or {}).get('edges')) or [])] or [m]
    items = []
    for n in kids:
        if n.get('is_video') and n.get('video_url'): items.append({'url': n['video_url'], 'video': True}); continue
        rs = sorted(n.get('display_resources') or [], key=lambda r: -int(r.get('config_width') or 0))
        u = (rs[0].get('src') if rs else None) or n.get('display_url')
        if u: items.append({'url': u, 'video': False})
    if not items: raise IGErr('IG_NONE')
    return {'user': ((m.get('owner') or {}).get('username') or ''), 'code': m.get('shortcode') or '', 'items': items, 't': m.get('taken_at_timestamp') or 0}


def _amp(s): return s.replace('&amp;', '&')


def parse_embed(h, code):
    """嵌入頁（igEmbedParse）→ 同樣格式；看不懂回 None."""
    cj = re.search(r'"contextJSON":"((?:\\.|[^"\\])*)"', h)
    if cj:
        try:
            ctx = json.loads(json.loads('"' + cj.group(1) + '"'))
            g = ctx.get('gql_data') or ctx.get('context') or {}
            m = g.get('shortcode_media') or g.get('xdt_shortcode_media') or g.get('media')
            if m: return parse_gql(m)
        except Exception: pass
    vid = re.search(r'<video[^>]+src="(https:[^"]+)"', h)
    im = re.search(r'class="EmbeddedMediaImage"[^>]*src="([^"]+)"', h) or re.search(r'<img[^>]+class="EmbeddedMediaImage"[^>]+src="([^"]+)"', h)
    un = (re.search(r'class="UsernameText"[^>]*>([^<]+)<', h) or [None, ''])[1] if re.search(r'class="UsernameText"[^>]*>([^<]+)<', h) else ''
    one = lambda url, v: {'user': un.strip(), 'code': code, 'items': [{'url': url, 'video': v}], 't': 0}
    if vid: return one(_amp(vid.group(1)), True)
    raw = re.search(r'\\?"video_url\\?":\\?"(https:[^"]+?)\\?"', h)
    if raw:
        try: return one(json.loads('"' + raw.group(1).replace('\\/', '/') + '"'), True)
        except Exception: pass
    isv = re.search(r'"is_video":true|video_url|GraphVideo', h)
    if im and not isv: return one(_amp(im.group(1)), False)
    if not re.search(r'"is_video\\?":true|video_url|GraphVideo', h):
        ri = re.search(r'\\?"display_url\\?":\\?"(https:[^"]+?)\\?"', h)
        if ri:
            try: return one(json.loads('"' + ri.group(1).replace('\\/', '/') + '"'), False)
            except Exception: pass
    return None


class IGSafe:
    def __init__(self, E):
        self.E = E; self.lock = threading.Lock(); self.memo = {}; self.pmemo = {}
        self.sf = E.data / 'ig_safe.json'; self.cf = E.data / 'ig_cookie.json'

    # ---- 狀態（存起來，重開也記得）
    def _st(self):
        try: return json.loads(self.sf.read_text(encoding='utf-8'))
        except Exception: return {}

    def _put(self, **kw):
        with self.lock:
            d = self._st(); d.update(kw); t = self.sf.with_suffix('.tmp'); t.write_text(json.dumps(d), encoding='utf-8'); os.replace(t, self.sf)

    def _log(self, site, why):
        d = self._st(); L = [x for x in d.get('safeLog') or [] if time.time() - x.get('t', 0) < 7 * 86400][-100:]
        L.append({'site': site, 'why': why, 't': time.time()}); self._put(safeLog=L)
        try: self.E.log.w(f'IG 保護：{site}：{why}')
        except Exception: pass

    # ---- 登入資料（三個值）
    def ck(self):
        try: d = json.loads(self.cf.read_text(encoding='utf-8'))
        except Exception: return {}
        return {k: str(d[k]) for k in ('sessionid', 'csrftoken', 'ds_user_id') if d.get(k)}

    def has(self):
        c = self.ck(); return bool(c.get('sessionid') and c.get('csrftoken') and c.get('ds_user_id'))

    @staticmethod
    def fp(sid): return hashlib.sha256(sid.encode()).hexdigest()[:12]

    def set_ck(self, d):
        """igCkText：三格（或第一格貼整串），去引號、去「名稱=」，sessionid 的 : 換成 %3A；少一個就不存."""
        if isinstance(d, str): d = {'sessionid': d}
        def v(k):
            x = str(d.get(k) or '').strip().strip('"\'').strip()
            return re.sub(r'^' + k + r'\s*[=\t]\s*', '', x)
        first = v('sessionid'); vals = {}
        if ';' in first and 'csrftoken=' in first:
            for part in first.split(';'):
                if '=' in part: k, _, val = part.strip().partition('='); vals[k.strip()] = val.strip().strip('"')
        else:
            for k in ('sessionid', 'csrftoken', 'ds_user_id'): vals[k] = v(k)
        if not any(vals.get(k) for k in ('sessionid', 'csrftoken', 'ds_user_id')):
            for f in (self.cf,):
                try: f.unlink()
                except Exception: pass
            self.wipe(); return {'ok': True, 'set': False, 'message': '已刪掉 IG 登入（IG 的次數紀錄、暫停也清掉了）'}
        miss = [k for k in ('sessionid', 'csrftoken', 'ds_user_id') if not vals.get(k)]
        if miss: return {'ok': False, 'message': '還少了：' + '、'.join(miss) + '（三個都要貼）'}
        sid = vals['sessionid'].replace(':', '%3A')
        if not re.fullmatch(r'[A-Za-z0-9%._\-]{20,}', sid) or not re.fullmatch(r'\d{3,}', vals['ds_user_id']) or not re.fullmatch(r'[A-Za-z0-9_\-]{8,}', vals['csrftoken']):
            return {'ok': False, 'message': '格式不對：sessionid 是一長串英數字、csrftoken 是英數字、ds_user_id 是一串數字'}
        old = self._st(); nfp = self.fp(sid)
        t = self.cf.with_suffix('.tmp'); t.write_text(json.dumps({'sessionid': sid, 'csrftoken': vals['csrftoken'], 'ds_user_id': vals['ds_user_id'], 't': time.time()}), encoding='utf-8'); os.replace(t, self.cf)
        # 5.4 重貼：同一個帳號被說太頻繁 → 不解除；換帳號、或之前是要驗證／不認登入 → 解除
        same = old.get('fp') == nfp; kind = old.get('blockKind') or ''
        if not (same and kind == 'IG_RATE'): self._put(igBlock=0, igWhy='', blockKind='')
        self._put(fp=nfp, user='', ckT=time.time())
        return {'ok': True, 'set': True, 'message': '✔ 存好了（只存在這台電腦）。電腦上那個 IG 不要按登出，直接關分頁就好' + ('；這個帳號之前被說太頻繁，暫停時間到了才會再用' if same and kind == 'IG_RATE' and old.get('igBlock', 0) > time.time() else '')}

    def wipe(self):
        """igWipe：只清 IG 的登入紀錄、次數、暫停、快取."""
        self._put(igHitsD=[], igBlock=0, igWhy='', blockKind='', user='', fp='')
        self.memo.clear(); self.pmemo.clear()

    def info(self):
        d = self._st(); now = time.time(); c = self.ck()
        if self.has() and not d.get('user') and not d.get('whoT') and not getattr(self, '_who_run', False):   # V0.4.24 舊版存的登入：自動問一次是哪個帳號
            self._who_run = True; threading.Thread(target=self.whoami, daemon=True, name='IGWho').start()
        try: old_user = json.loads(self.cf.read_text(encoding='utf-8')).get('user') or ''
        except Exception: old_user = ''
        miss = [k for k in ('sessionid', 'csrftoken', 'ds_user_id') if not c.get(k)] if c.get('sessionid') else []
        return {'ok': True, 'set': bool(c.get('sessionid')), 'full': self.has(), 'miss': miss, 'user': d.get('user') or old_user, 't': float(d.get('ckT') or 0),
                'who_err': '' if d.get('user') else (d.get('whoErr') or ''), 'who_t': float(d.get('whoT') or 0), 'asking': bool(getattr(self, '_who_busy', False)),
                'block': max(0, float(d.get('igBlock') or 0) - now) if float(d.get('igBlock') or 0) < now + FOREVER / 2 else -1, 'why': d.get('igWhy') or '',
                'pub_block': max(0, float(d.get('igPubBlock') or 0) - now), 'hits_h': len([t for t in d.get('igHitsD') or [] if now - t < 3600]),
                'hits_d': len([t for t in d.get('igHitsD') or [] if now - t < 86400]), 'pub_h': len([t for t in d.get('igPubHits') or [] if now - t < 3600])}

    # ---- 閘門
    def _ready_at(self, pub):
        d = self._st(); now = time.time()
        day = [t for t in d.get('igPubHits' if pub else 'igHitsD') or [] if now - t < 86400]; hr = [t for t in day if now - t < 3600]
        H, D, gap, slow = (PUB_HOUR, PUB_DAY, PUB_GAP, 48) if pub else (IG_HOUR, IG_DAY, IG_GAP, 96)
        quota = max(hr[0] + 3600 if len(hr) >= H else 0, day[0] + 86400 if len(day) >= D else 0)
        last = day[-1] if day else 0
        block = float(d.get('igPubBlock') or 0) if pub else max(float(d.get('igBlock') or 0), float(d.get('igPubBlock') or 0))   # IG 擋這台電腦時小號也不問
        return max(block, quota, last + (slow if len(hr) >= 10 else gap)), day

    def gate(self, pub):
        at, _ = self._ready_at(pub); w = at - time.time()
        if w > 300: raise IGErr('IG_COOL', until=at)
        if w > 0: time.sleep(w + random.random() * (PUB_JIT if pub else IG_JIT))
        at2, day = self._ready_at(pub)
        if at2 - time.time() > 300: raise IGErr('IG_COOL', until=at2)
        self._put(**{('igPubHits' if pub else 'igHitsD'): day + [time.time()]})

    def _block(self, sec, why, kind):
        self._log('Instagram（用登入）', why.split('：')[0]); self._put(igBlock=time.time() + sec, igWhy=why, blockKind=kind)

    def _pub_cool(self):
        d = self._st(); n = len([x for x in d.get('safeLog') or [] if x.get('site') == 'Instagram（不登入）' and time.time() - x.get('t', 0) < 6 * 3600])
        m = 30 * 2 ** min(n, 3); txt = f'{m // 60} 小時' if m >= 60 else f'{m} 分鐘'
        self._log('Instagram（不登入）', '擋這台電腦的網路，暫停 ' + txt); self._put(igPubBlock=time.time() + m * 60)

    # ---- 送出請求（Net.kt：IG 不跟轉址、3xx 回 REDIRECT）
    def _req(self, url, cookies=False, headers=None, max_=3 << 20):
        H = {'User-Agent': UA}
        H.update(headers or {})
        if cookies:
            c = self.ck(); H['Cookie'] = '; '.join(f'{k}={c[k]}' for k in ('sessionid', 'csrftoken', 'ds_user_id') if c.get(k))
            if c.get('csrftoken'): H['X-CSRFToken'] = c['csrftoken']
        op = urllib.request.build_opener(_NoRedirect)
        try:
            with op.open(urllib.request.Request(url, headers=H), timeout=30) as r: return r.status, r.read(max_).decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            if 300 <= e.code < 400: return e.code, 'REDIRECT ' + (e.headers.get('Location') or '')
            try: b = e.read(max_).decode('utf-8', 'ignore')
            except Exception: b = ''
            return e.code, b

    def ig_get(self, path):
        """igGet：用小號問 IG（先過閘門；被擋就照規則停）."""
        if not self.has(): raise IGErr('IG_LOGIN', '沒有登入資料')
        d = self._st()
        if float(d.get('igBlock') or 0) > time.time(): raise IGErr('IG_COOL', until=float(d['igBlock']))
        self.gate(False)
        st, body = self._req('https://www.instagram.com/api/v1/' + path, cookies=True, headers=IG_HDR)
        try: return ig_check(st, body)
        except IGErr as e:
            if e.kind == 'IG_RATE':
                n = len([x for x in self._st().get('safeLog') or [] if x.get('site') == 'Instagram（用登入）' and '頻繁' in x.get('why', '') and time.time() - x.get('t', 0) < 12 * 3600])
                ms = IG_COOL * 2 ** min(n, 2)
                self._block(ms, f'IG 說太頻繁了：IG 下載先全部暫停 {ms // 3600} 小時，時間到會自己繼續', 'IG_RATE')
                self._put(igPubBlock=max(float(self._st().get('igPubBlock') or 0), time.time() + ms))   # 不登入那條也一起停
            elif e.kind == 'IG_VERIFY': self._block(FOREVER, 'IG 對這個帳號起疑了（要求驗證或警告）：用登入的 IG 全部停止。不登入的公開貼文照常。要繼續請先用 IG App 處理，或換小號重貼', 'IG_VERIFY')
            elif e.kind == 'IG_LOGIN': self._block(FOREVER, 'IG 不認登入資料：用登入的 IG 先停止（不登入的公開貼文照常），到設定重貼三個值才會再用', 'IG_LOGIN')
            raise

    def whoami(self):
        """存好後問一次「這是哪個帳號」（一樣過閘門、照規則）."""
        c = self.ck()
        if not self.has(): return self.info()
        self._who_busy = True; self._put(whoT=time.time(), whoErr='')
        try: return self._whoami(c)
        finally: self._who_busy = False

    def _whoami(self, c):
        try:
            j = self.ig_get(f"users/{c['ds_user_id']}/info/")
            u = ((j.get('user') or {}).get('username')) or ''
            if u: self._put(user=u, whoErr='')
            else: self._put(whoErr='IG 有回應，但沒給帳號名稱')
        except IGErr as e: self._put(whoErr=friendly(e))
        except Exception as e: self._put(whoErr=str(e)[:120])
        return self.info()

    # ---- 抓一則
    def pub(self, url):
        """不登入：嵌入頁（不帶任何 cookie）."""
        k = ig_code(url)
        if k and k.get('pk'): raise IGErr('IG_STORY')
        if not k: raise IGErr('IG_URL')
        m0 = self.pmemo.get(k['code'])
        if m0 and time.time() - m0[0] < 1800: return m0[1]
        self.gate(True)
        st, body = self._req(f"https://www.instagram.com/p/{k['code']}/embed/captioned/", headers={'Referer': 'https://www.instagram.com/'})
        if st == 429 or body.startswith('REDIRECT') or 300 <= st < 400 or (st >= 400 and re.search(r'Please wait a few|Too Many Requests|rate.?limit', body[:2000], re.I)):
            self._pub_cool(); raise IGErr('IG_COOL', until=float(self._st().get('igPubBlock') or 0))
        d = parse_embed(body, k['code'])
        if not d: raise IGErr('IG_NONE')
        d['anon'] = True
        self.pmemo[k['code']] = (time.time(), d); return d

    def acc(self, url):
        """用小號：media/{pk}/info/（同一則 30 分鐘內不再問）."""
        k = ig_code(url)
        if not k: raise IGErr('IG_URL')
        m0 = self.memo.get(k['code'])
        if m0 and time.time() - m0[0] < 1800: return m0[1]
        j = self.ig_get(f"media/{k.get('pk') or ig_pk(k['code'])}/info/")
        it = (j.get('items') or [None])[0]
        if not it: raise IGErr('IG_NONE')
        d = parse_v1(it); d['anon'] = False; self.memo[k['code']] = (time.time(), d); return d


def friendly(e):
    """app.js friendly()：給人看的話."""
    k = getattr(e, 'kind', ''); det = getattr(e, 'det', '')
    if k == 'IG_RATE': return 'IG 說太頻繁了。IG 下載全部暫停 2 小時，時間到會自己繼續，不用按重試。' + (f'（IG 回應 {det}）' if det else '')
    if k == 'IG_VERIFY': return 'IG 要你先驗證帳號。先用 IG App 或電腦瀏覽器登入、照指示驗證，再到設定重貼新的三個值。用登入的 IG 下載已全部暫停。'
    if k == 'IG_LOGIN': return 'IG 不認這組登入資料。到「設定 → ⬇ 下載與 IG 登入」重貼 sessionid、csrftoken、ds_user_id 三個值。用登入的 IG 下載已暫停，貼好才會繼續。' + (f'（IG 回應 {det}）' if det else '')
    if k == 'IG_COOL':
        u = getattr(e, 'until', 0); m = max(1, int((u - time.time()) // 60)) if u else 0
        return f'IG 暫停中（保護帳號），約 {m} 分鐘後自動繼續' if m else 'IG 暫停中（保護帳號），晚點自動繼續'
    if k == 'IG_STORY': return '限時動態一定要登入才抓得到：到設定貼 IG 登入（小號）'
    if k == 'IG_NONE': return '找不到這則的照片／影片（私人帳號、已刪除，或 IG 不給）'
    if k == 'IG_URL': return '看不懂這個 IG 網址'
    return f'IG 出錯了：{e}'
