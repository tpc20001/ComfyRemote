"""V0.3.35 📸 IG 下載（從 TikLive TK_V1.0.83 原封不動搬過來）：貼 IG 貼文／Reels 網址 → 照片存 JPG、影片存 MP4 → 電腦的 IGDownloader 資料夾；
手機頁可以看、篩選、播放、存到手機；「📲 電腦下載好也自動存一份到這支手機」。
只抓「公開」貼文；不登入、不用帳號密碼。IG 擋沒登入的下載時，可以貼自己的 IG sessionid（只存在這台電腦）。"""
import os, re, json, time, shutil, subprocess, threading
from datetime import datetime
from pathlib import Path

IS_WIN = os.name == 'nt'


def _no_window_kwargs(low_priority=False):
    if not IS_WIN: return {}
    f = 0x08000000
    if low_priority: f |= 0x00004000                                            # BELOW_NORMAL_PRIORITY_CLASS
    return {'creationflags': f}


def ffmpeg_info(ff, path, timeout=60):
    """(width, height, codec, duration_sec) from FFmpeg's stream summary; missing values are 0 / ''."""
    try:
        r = subprocess.run([ff, '-hide_banner', '-nostdin', '-i', str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=timeout, **_no_window_kwargs())
        txt = r.stderr.decode('utf-8', 'ignore')
    except Exception:
        return 0, 0, '', 0.0
    w = h = 0; codec = ''; dur = 0.0
    m = re.search(r'Video:\s*(\w+)[^\n]*?\b(\d{2,5})x(\d{2,5})\b', txt)
    if m: codec = m.group(1); w = int(m.group(2)); h = int(m.group(3))
    m = re.search(r'Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)', txt)
    if m: dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    return w, h, codec, dur



def _unesc(t):
    """網頁裡的 &amp; 之類換回來。V0.3.88：打包好的 EXE 裡沒有 html 模組（IG 分享出現「No module named html」），能用就用，不能用自己換."""
    try:
        import html
        return html.unescape(t)
    except ImportError:
        import re as _re
        t = _re.sub(r'&#x([0-9a-fA-F]+);', lambda m: chr(int(m.group(1), 16)), t)
        t = _re.sub(r'&#(\d+);', lambda m: chr(int(m.group(1))), t)
        return t.replace('&quot;', '"').replace('&#39;', "'").replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&')

class IGDL:
    IGDL_DIR = 'IGDownloader'
    _IGDL_RE = re.compile(r'https?://(?:www\.|m\.)?instagram\.com/(?:[A-Za-z0-9._]+/)?(p|reels?|tv)/([A-Za-z0-9_-]{5,})[^\s]*')
    _IG_BASE = 'https://www.instagram.com'
    _IG_APP = '936619743392459'
    _TKD_NAME = re.compile(r'^(.+?)_(\d{8})_(\d{6})(?:_\d+)*\.(?:mp4|jpe?g|webp|png)$', re.I)
    _EXT = ('.mp4', '.jpg', '.jpeg', '.webp', '.png')

    def __init__(self, engine):
        self.E = engine; self.st = {'q': [], 'run': False, 'done': [], 'lock': threading.Lock()}

    # ---- 資料夾：預設 Data\IGDownloader；設定可以改（例如跟 TikLive 共用 E:\IGDownloader）
    def _igdl_dir(self):
        p = str(self.E.cfg.get('ig_dir') or '').strip()
        return Path(p) if p else self.E.data / self.IGDL_DIR

    def set_dir(self, p):
        p = str(p or '').strip().strip('"')
        if not p: self.E.cfg.set('ig_dir', ''); return {'ok': True, 'dir': str(self._igdl_dir()), 'message': '改回預設資料夾'}
        if not os.path.isabs(p): return {'ok': False, 'message': '要寫完整路徑，例如 E:\\IGDownloader'}
        try: Path(p).mkdir(parents=True, exist_ok=True)
        except Exception as ex: return {'ok': False, 'message': f'建不了這個資料夾：{ex}'}
        self.E.cfg.set('ig_dir', p); return {'ok': True, 'dir': p, 'message': '✔ 之後下載到 ' + p}

    def _experiment_ffmpeg(self): return self.E._ffmpeg()

    def _ytdlp_paths(self):
        y = shutil.which('yt-dlp') or ''
        nm = 'yt-dlp.exe' if IS_WIN else 'yt-dlp'
        for c in (self.E.root / nm, self.E.data / 'tools' / nm):
            if c.is_file(): y = str(c)
        return (Path(y) if y else None), None

    def _ytdlp_get(self):
        """V0.3.90 ⬇ 下載：沒有 yt-dlp 就從 GitHub 抓官方的 yt-dlp.exe 放到 Data\\tools（第一次大約 18MB）；超過 7 天的順便更新（網站常改，舊版會抓不到）."""
        y, _ = self._ytdlp_paths(); dst = self.E.data / 'tools' / ('yt-dlp.exe' if IS_WIN else 'yt-dlp')
        ch = 'nightly' if self.E.cfg.get('ytdlp_ch') == 'nightly' else 'stable'; mk = dst.with_name('yt-dlp.channel')
        try: same = mk.read_text().strip() == ch
        except Exception: same = ch == 'stable'
        if y is not None and (Path(y) != dst or (same and not getattr(self, '_yt_force', False) and time.time() - dst.stat().st_mtime < 7 * 86400)): return y
        self._yt_force = False
        if not IS_WIN: return y
        try:
            import cloudupd
            self.st['prog'] = {'msg': '第一次用：下載 yt-dlp（約 18MB）…' if y is None else '更新 yt-dlp…'}
            dst.parent.mkdir(parents=True, exist_ok=True); tmp = dst.with_suffix('.part')
            src = 'https://github.com/yt-dlp/yt-dlp-nightly-builds/releases/latest/download/yt-dlp.exe' if ch == 'nightly' else 'https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe'
            with cloudupd._open(src, timeout=60) as r, open(tmp, 'wb') as f: shutil.copyfileobj(r, f, 1 << 20)
            if tmp.stat().st_size < 5_000_000: raise RuntimeError('下載到的檔案太小')
            os.replace(tmp, dst); self.E.log.w(f'下載：yt-dlp（{"測試版" if ch == "nightly" else "穩定版"}）準備好了 {dst}')
            try: mk.write_text(ch)
            except Exception: pass
            return dst
        except Exception as ex:
            try: self.E.log.w(f'下載：抓 yt-dlp 失敗：{ex}')
            except Exception: pass
            if y is not None: os.utime(y) if Path(y) == dst else None
            return y
        finally: self.st['prog'] = None

    _SITES = (('telegram', ('t.me', 'telegram.me')), ('youtube', ('youtube.com', 'youtu.be')), ('tiktok', ('tiktok.com',)), ('facebook', ('facebook.com', 'fb.watch')), ('x', ('x.com', 'twitter.com')),
              ('threads', ('threads.net', 'threads.com')), ('xhs', ('xiaohongshu.com', 'xhslink.com')), ('bilibili', ('bilibili.com', 'b23.tv')), ('douyin', ('douyin.com',)), ('vimeo', ('vimeo.com',)))

    def _site(self, url):
        import urllib.parse
        h = (urllib.parse.urlsplit(url).hostname or '').lower()
        for k, L in self._SITES:
            if any(h == d or h.endswith('.' + d) for d in L): return k
        return re.sub(r'[^a-z0-9]+', '', h.replace('www.', '').split('.')[0]) or 'web'

    def _cookies_txt(self): return self.E.data / 'cookies.txt'

    _SEC_RE = re.compile(r'^\s*(\d{1,2}(?::\d{1,2}){0,2}(?:\.\d+)?)\s*[-~～到]\s*(\d{1,2}(?::\d{1,2}){0,2}(?:\.\d+)?|inf|結尾)?\s*$')

    def _ytdlp_args(self, opt):
        """V0.4.04 從 YT Download 搬過來的選項：畫質／只要聲音／只抓封面／只下載一段／依章節切／跳過贊助／整個播放清單＋限速、代理、自訂參數."""
        opt = opt or {}; m = str(opt.get('mode') or 'best'); a = []
        if m == 'mp3': a += ['-f', 'ba/b', '-x', '--audio-format', 'mp3', '--audio-quality', '0']
        elif m == 'thumb': a += ['--skip-download', '--write-thumbnail', '--convert-thumbnails', 'jpg']
        elif m.isdigit(): h = int(m); a += ['-f', f'bv*[height<={h}][ext=mp4]+ba[ext=m4a]/b[height<={h}][ext=mp4]/bv*[height<={h}]+ba/b[height<={h}]/b', '-S', 'res,ext:mp4:m4a', '--merge-output-format', 'mp4', '--remux-video', 'mp4']
        else: a += ['-f', 'bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b', '--merge-output-format', 'mp4', '--remux-video', 'mp4']
        a.append('--yes-playlist' if opt.get('pl') else '--no-playlist')
        sec = str(opt.get('sec') or '').strip()
        if sec and m != 'thumb':
            mm = self._SEC_RE.match(sec)
            if mm: a += ['--download-sections', f'*{mm.group(1)}-{"inf" if mm.group(2) in (None, "結尾") else mm.group(2)}']
        if opt.get('chap') and m != 'thumb': a.append('--split-chapters')
        if opt.get('sb') and m != 'thumb': a += ['--sponsorblock-remove', 'sponsor,selfpromo,interaction']
        C = self.E.cfg
        if str(C.get('dl_rate') or '').strip(): a += ['-r', str(C.get('dl_rate')).strip()]
        if str(C.get('dl_proxy') or '').strip(): a += ['--proxy', str(C.get('dl_proxy')).strip()]
        if str(C.get('dl_args') or '').strip():
            import shlex
            try: a += shlex.split(str(C.get('dl_args')), posix=not IS_WIN)
            except ValueError: pass
        return a

    def _ytdlp_one(self, url, opt=None, ig_ck=False):
        """不是 IG 的網址：交給 yt-dlp（YouTube、TikTok、FB、X、Threads、小紅書、B 站、Telegram 公開頻道…都認得）。影片存 MP4、照片存原本的格式."""
        y = self._ytdlp_get()
        if y is None: return {'ok': False, 'url': url, 'message': '沒有 yt-dlp（自動下載失敗，電腦連得到 GitHub 嗎？）'}
        d = self._igdl_dir(); d.mkdir(parents=True, exist_ok=True); site = self._site(url); opt = opt or {}
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S') + '%02d' % (int(time.time() * 100) % 100)
        base = f'{site}_%(uploader_id,uploader,channel_id,id)s_{stamp}_%(autonumber)s'
        a = [str(y), '--no-progress', '--no-warnings', '--restrict-filenames', '--trim-filenames', '120', '-o', str(d / (base + '.%(ext)s')),
             '-o', 'chapter:' + str(d / (base + '_ch%(section_number)02d.%(ext)s')), '-o', 'thumbnail:' + str(d / (base + '.%(ext)s')), '--print', 'after_move:filepath']
        a += self._ytdlp_args(opt)
        ff = self._experiment_ffmpeg()
        if ff: a += ['--ffmpeg-location', str(ff)]
        ck = self._cookies_txt(); tmpck = None
        if ig_ck: tmpck = self._ig_netscape()
        if tmpck: a += ['--cookies', str(tmpck)]
        elif ck.is_file() and ck.stat().st_size > 20: a += ['--cookies', str(ck)]
        a.append(url)
        self.st['prog'] = {'msg': f'{site}：下載中…'}
        try: r = subprocess.run(a, capture_output=True, timeout=10800 if opt.get('pl') else 3600, **_no_window_kwargs(low_priority=True))
        except subprocess.TimeoutExpired: return {'ok': False, 'url': url, 'message': f'{site}：下載太久，停掉了'}
        finally:
            self.st['prog'] = None
            if tmpck:
                try: tmpck.unlink()
                except Exception: pass
        out = r.stdout.decode('utf-8', 'ignore'); err = r.stderr.decode('utf-8', 'ignore')
        files = []
        for l in out.splitlines():
            p = Path(l.strip())
            if l.strip() and p.is_file() and p.parent == d and p.name not in files: files.append(p.name)
        try:   # 只抓封面、依章節切的檔不會印出來：用這次的時間戳找
            for p in sorted(d.glob(f'*_{stamp}_*')):
                if p.is_file() and p.name not in files and not p.name.endswith(('.part', '.ytdl', '.webp')): files.append(p.name)
        except Exception: pass
        if opt.get('chap') and len(files) > 1:   # 切好章節，整支的原檔就不加進清單（還在資料夾裡）
            ch = [f for f in files if '_ch' in f]
            if ch: files = ch
        if not files:
            e = (err.strip().splitlines() or ['不知道為什麼'])[-1][:300]
            hint = '（私人、要登入或年齡限制的，到「設定 → ⬇ 下載與 IG 登入」貼 cookies.txt）' if re.search(r'login|sign in|cookies|private|age', e, re.I) else ''
            if site == 'telegram' and not hint: hint = '（Telegram 只能抓「公開頻道」的貼文；私人頻道、大影片要登入 Telegram）'
            return {'ok': False, 'url': url, 'message': f'{site}：抓不到：{e}{hint}'}
        return {'ok': True, 'url': url, 'file': files[0], 'files': files, 'message': f'✔ {site}：下載好 {len(files)} 個檔'}

    def search(self, q, where='yt'):
        """V0.4.04 打字搜尋（YouTube／B 站／SoundCloud），點結果就下載."""
        q = (q or '').strip()
        if not q: return {'ok': False, 'message': '打要找的字'}
        y = self._ytdlp_get()
        if y is None: return {'ok': False, 'message': '沒有 yt-dlp'}
        pre = {'yt': 'ytsearch15', 'bili': 'bilisearch15', 'sc': 'scsearch15'}.get(where, 'ytsearch15')
        try: r = subprocess.run([str(y), '--flat-playlist', '--dump-single-json', '--no-warnings', f'{pre}:{q}'], capture_output=True, timeout=60, **_no_window_kwargs())
        except subprocess.TimeoutExpired: return {'ok': False, 'message': '搜尋太久'}
        try: j = json.loads(r.stdout.decode('utf-8', 'ignore') or '{}')
        except ValueError: return {'ok': False, 'message': '搜尋失敗：' + (r.stderr.decode('utf-8', 'ignore').strip().splitlines() or [''])[-1][:200]}
        out = []
        for e in j.get('entries') or []:
            u = e.get('url') or e.get('webpage_url') or ''
            if where == 'yt' and u and not u.startswith('http'): u = 'https://www.youtube.com/watch?v=' + u
            if not u: continue
            th = e.get('thumbnails') or []; t = (th[-1] or {}).get('url') if th else e.get('thumbnail')
            out.append({'url': u, 'title': e.get('title') or u, 'by': e.get('channel') or e.get('uploader') or '', 'dur': e.get('duration') or 0, 'th': t or ''})
        return {'ok': True, 'items': out}

    @staticmethod
    def _ig_items(media):
        """IG 的貼文資料（GraphQL 或 embed 裡的 shortcode_media）→ [(是影片, 網址)]；多張（輪播）照順序."""
        out = []
        def one_(n):
            if not isinstance(n, dict): return
            if n.get('is_video') and n.get('video_url'): out.append((True, n['video_url'])); return
            rs = n.get('display_resources') or []
            best = max(rs, key=lambda r: int(r.get('config_width') or 0)) if rs else None
            u = (best or {}).get('src') or n.get('display_url') or n.get('display_src')
            if u: out.append((False, u))
        side = ((media.get('edge_sidecar_to_children') or {}).get('edges')) or []
        if side:
            for e in side: one_((e or {}).get('node'))
        else: one_(media)
        return out

    @staticmethod
    def _ig_v1_items(it):
        """TK_V1.0.80 新版（v1 格式）貼文 → [(是影片, 網址)]：media_type 1＝照片、2＝影片、8＝輪播（carousel_media）."""
        out = []
        def one_(x):
            if not isinstance(x, dict): return
            vv = x.get('video_versions') or []
            if vv:
                b = max(vv, key=lambda v: int(v.get('width') or 0) * int(v.get('height') or 0))
                if b.get('url'): out.append((True, b['url'])); return
            cs = ((x.get('image_versions2') or {}).get('candidates')) or []
            if cs:
                b = max(cs, key=lambda v: int(v.get('width') or 0) * int(v.get('height') or 0))
                if b.get('url'): out.append((False, b['url']))
        car = it.get('carousel_media') or []
        if car:
            for x in car: one_(x)
        else: one_(it)
        return out

    def _ig_cookie_path(self): return self.E.data / 'ig_cookie.json'

    def _ig_cookie_get(self):
        try: return str(json.loads(self._ig_cookie_path().read_text(encoding='utf-8')).get('sessionid') or '').strip()
        except Exception: return ''

    def _ig_cookie_extra(self):
        try: d = json.loads(self._ig_cookie_path().read_text(encoding='utf-8'))
        except Exception: return {}
        return {k: str(d[k]) for k in ('csrftoken', 'ds_user_id') if d.get(k)}

    def _ig_cookie_set(self, v):
        """使用者自己貼的 IG sessionid（只存在這台電腦的 _DB_SSD，不會從網頁讀回來；空白＝刪掉）."""
        v = str(v or '').strip().strip('"').strip()
        ex = {}                                                                  # V0.3.94 跟 YT Download 一樣：sessionid＋csrftoken＋ds_user_id（剛改密碼／解鎖的帳號只貼 sessionid 常常不認）
        for k_ in ('csrftoken', 'ds_user_id'):
            m2 = re.search(k_ + r'\s*[=:\t]\s*"?([A-Za-z0-9%:._\-]+)', v)
            if m2: ex[k_] = m2.group(1)
        m_ = re.search(r'sessionid\s*[=:\t]\s*"?([^;\s"]+)', v)
        if m_: v = m_.group(1)
        p_ = self._ig_cookie_path()
        if not v:
            try: p_.unlink()
            except Exception: pass
            return {'ok': True, 'set': False, 'message': '已刪掉 IG 登入 Cookie'}
        if len(v) < 20 or not re.fullmatch(r'[A-Za-z0-9%:._\-]+', v): return {'ok': False, 'message': '這看起來不像 IG 的 sessionid（應該是一長串英數字，中間常有 %3A）'}
        p_.parent.mkdir(parents=True, exist_ok=True); t_ = p_.with_suffix('.tmp'); t_.write_text(json.dumps({'sessionid': v, **ex, 't': time.time()}), encoding='utf-8'); os.replace(str(t_), str(p_))
        threading.Thread(target=self._ig_whoami, name='IGWho', daemon=True).start()
        return {'ok': True, 'set': True, 'message': '✔ 存好了：之後下載 IG 會用這個登入（只存在這台電腦）' + ('' if ex.get('csrftoken') else '。如果還是說過期：連 csrftoken、ds_user_id 一起貼（整串 Cookie 貼進來也可以）')}

    def _ig_netscape(self):
        """V0.4.09 把你貼的 IG 登入（sessionid＋csrftoken＋ds_user_id）暫時寫成 yt-dlp 看得懂的 cookies.txt；用完就刪."""
        sid = self._ig_cookie_get()
        if not sid: return None
        X = {'sessionid': sid, **self._ig_cookie_extra()}
        exp = int(time.time()) + 86400 * 30
        lines = ['# Netscape HTTP Cookie File'] + [f'.instagram.com\tTRUE\t/\tTRUE\t{exp}\t{k}\t{v}' for k, v in X.items() if v]
        f = self.E.data / f'_igck_{os.getpid()}_{int(time.time() * 1000) % 100000}.txt'
        try: f.write_text('\n'.join(lines) + '\n', encoding='utf-8'); return f
        except Exception: return None

    def _ig_cookie_info(self):
        v = self._ig_cookie_get()
        try: d = json.loads(self._ig_cookie_path().read_text(encoding='utf-8'))
        except Exception: d = {}
        return {'ok': True, 'set': bool(v), 't': float(d.get('t') or 0), 'user': d.get('user') or '', 'valid': d.get('valid'), 'ck_t': d.get('ck_t') or 0, 'why': d.get('why') or '', 'chk': bool(getattr(self, '_who_busy', False))}

    def _ig_whoami(self):
        """V0.3.95 用存的登入問 IG「我是誰」：存進去（username、還有效嗎）。只在剛存好、或按「重新檢查」時問一次."""
        import urllib.request, http.cookiejar
        sid = self._ig_cookie_get(); X = self._ig_cookie_extra(); p_ = self._ig_cookie_path()
        if not sid: return
        uid = X.get('ds_user_id') or re.split(r'%3A|:', sid)[0]
        ck = '; '.join(f'{k}={v}' for k, v in {'sessionid': sid, **X}.items())
        H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36', 'X-IG-App-ID': self._IG_APP, 'Cookie': ck, 'Accept': '*/*', 'X-Requested-With': 'XMLHttpRequest', 'Referer': self._IG_BASE + '/'}
        if X.get('csrftoken'): H['X-CSRFToken'] = X['csrftoken']
        user, valid, why = '', None, []
        self._who_busy = True
        try:
            for path, pick in (('/api/v1/accounts/edit/web_form_data/', lambda j: (j.get('form_data') or {}).get('username')),   # V0.4.09 網頁版自己用的「我的帳號」：網頁登入一定認
                               (f'/api/v1/users/{uid}/info/', lambda j: (j.get('user') or {}).get('username'))):
                try:
                    r = urllib.request.urlopen(urllib.request.Request(self._IG_BASE + path, headers=H), timeout=15)
                    raw = r.read().decode('utf-8', 'ignore')
                    try: j = json.loads(raw)
                    except ValueError: why.append('IG 回了網頁不是資料（多半要先在瀏覽器確認「是你本人」）'); continue
                    user = pick(j) or ''
                    if user: valid = True; break
                    why.append('IG 沒給帳號名稱')
                except Exception as ex:
                    code = getattr(ex, 'code', 0)
                    if code in (401, 403): valid = False; why.append(f'IG 回 HTTP {code}（不認這組登入）')
                    elif 'login' in str(getattr(ex, 'url', '') or ''): valid = False; why.append('被轉去登入頁')
                    else: why.append(f'{type(ex).__name__}: {str(ex)[:80]}')
            if user: valid = True
        finally: self._who_busy = False
        try:
            d = json.loads(p_.read_text(encoding='utf-8')); d.update(user=user or d.get('user') or '', valid=valid, ck_t=time.time(), why='' if user else '；'.join(dict.fromkeys(why))[:300])
            t_ = p_.with_suffix('.tmp'); t_.write_text(json.dumps(d), encoding='utf-8'); os.replace(str(t_), str(p_))
        except Exception: pass
        try: self.E.log.w(f'IG 登入：' + (f'@{user}（有效）' if valid else '已過期或被登出，要重新貼' if valid is False else '問不到 IG（網路？），先當作還能用'))
        except Exception: pass

    def _igdl_one(self, url):
        import urllib.request, urllib.parse, http.cookiejar
        m = self._IGDL_RE.search(url or '')
        if not m: return {'ok': False, 'url': url, 'message': '✖ 看不懂這個 IG 網址'}
        code = m.group(2); base = self._IG_BASE
        UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36'
        sid0 = self._ig_cookie_get()
        def _get(use_ck):
            cj = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            H = {'User-Agent': UA, 'Accept-Language': 'zh-TW,zh;q=0.9,en;q=0.8', 'X-IG-App-ID': self._IG_APP, 'Referer': f'{base}/p/{code}/'}
            media = None; why = ''; tries = []
            sid_ = sid0 if use_ck else ''                                            # TK_V1.0.80 使用者自己貼的 IG 登入 Cookie（選用，只存在這台電腦）
            if sid_:
                try:
                    from urllib.parse import urlparse as _up
                    dom = _up(base).hostname or 'www.instagram.com'; dom = '.instagram.com' if dom.endswith('instagram.com') else dom
                    cj.set_cookie(http.cookiejar.Cookie(0, 'sessionid', sid_, None, False, dom, True, dom.startswith('.'), '/', True, base.startswith('https'), None, False, None, None, {}))
                    X_ = self._ig_cookie_extra()
                    for k_, v_ in X_.items(): cj.set_cookie(http.cookiejar.Cookie(0, k_, v_, None, False, dom, True, dom.startswith('.'), '/', True, base.startswith('https'), None, False, None, None, {}))
                    uid_ = X_.get('ds_user_id') or re.split(r'%3A|:', sid_)[0]
                    if uid_.isdigit() and 'ds_user_id' not in X_: cj.set_cookie(http.cookiejar.Cookie(0, 'ds_user_id', uid_, None, False, dom, True, dom.startswith('.'), '/', True, base.startswith('https'), None, False, None, None, {}))
                except Exception: pass
            home = ''
            try: home = op.open(urllib.request.Request(f'{base}/', headers={'User-Agent': UA, 'Accept': 'text/html,application/xhtml+xml', 'Accept-Language': 'zh-TW,zh;q=0.9,en;q=0.8', 'Sec-Fetch-Mode': 'navigate', 'Sec-Fetch-Dest': 'document', 'Sec-Fetch-Site': 'none'}), timeout=20).read(3 << 20).decode('utf-8', 'ignore')   # 拿 csrftoken＋LSD（不登入）
            except Exception: pass
            csrf = (self._ig_cookie_extra().get('csrftoken') if sid_ else '') or next((c.value for c in cj if c.name == 'csrftoken'), '')
            mm_ = re.search(r'\["LSD",\[\],\{"token":"([^"]+)"', home) or re.search(r'"lsd":\{"token":"([^"]+)"', home)
            lsd = mm_.group(1) if mm_ else ''
            if sid_:                                                                # 登入模式：先用 v1 媒體資訊（登入才給）
                try:
                    AL = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'; mid = 0
                    for ch_ in code[:11]: mid = mid * 64 + AL.index(ch_)
                    for host_, ua_, app_ in ((base, UA, self._IG_APP), (base.replace('://www.', '://i.'), 'Instagram 309.1.0.41.113 Android (31/12; 420dpi; 1080x2400; samsung; SM-G991B; o1s; exynos2100; zh_TW; 541635890)', '567067343352427')):
                        try:
                            h4 = {'User-Agent': ua_, 'X-IG-App-ID': app_, 'X-CSRFToken': csrf or 'missing', 'Accept': '*/*', 'Referer': f'{base}/p/{code}/', 'X-Requested-With': 'XMLHttpRequest'}
                            j = json.loads(op.open(urllib.request.Request(f'{host_}/api/v1/media/{mid}/info/', headers=h4), timeout=25).read().decode('utf-8', 'ignore'))
                            it = (j.get('items') or [None])[0]
                            fl = self._ig_v1_items(it) if it else []
                            if fl: media = {'_flat': fl, 'owner': {'username': ((it.get('user') or {}).get('username') or '')}, 'taken_at': it.get('taken_at')}; break
                            tries.append('登入 v1 沒給資料')
                        except Exception as ex: tries.append(f'登入 v1：{ex}')
                except Exception as ex: tries.append(f'登入 v1：{ex}')
            for ep, nm_ in (('/api/graphql', 'PolarisPostActionLoadPostQueryQuery'), ('/graphql/query', 'PolarisPostActionLoadPostQueryQuery')):   # ⓪ 2026 新版（IG 網頁自己用的那個查詢）
                if media: break
                try:
                    vars_ = {'shortcode': code, '__relay_internal__pv__PolarisAIGMMediaWebLabelEnabledrelayprovider': False}
                    bd = {'variables': json.dumps(vars_), 'doc_id': '27128499623469141', 'fb_api_caller_class': 'RelayModern', 'fb_api_req_friendly_name': nm_, 'server_timestamps': 'true'}
                    if lsd: bd['lsd'] = lsd
                    h3 = dict(H, **{'Accept': '*/*', 'Content-Type': 'application/x-www-form-urlencoded', 'Origin': base, 'X-ASBD-ID': '129477', 'X-IG-WWW-Claim': '0', 'X-CSRFToken': csrf or 'missing',
                                    'X-FB-Friendly-Name': nm_, 'X-Requested-With': 'XMLHttpRequest', 'Sec-Fetch-Dest': 'empty', 'Sec-Fetch-Mode': 'cors', 'Sec-Fetch-Site': 'same-origin'})
                    if lsd: h3['X-FB-LSD'] = lsd
                    j = json.loads(op.open(urllib.request.Request(base + ep, data=urllib.parse.urlencode(bd).encode(), headers=h3), timeout=25).read().decode('utf-8', 'ignore'))
                    it = ((((j.get('data') or {}).get('xdt_api__v1__media__shortcode__web_info')) or {}).get('items') or [None])[0]
                    if it:
                        fl = self._ig_v1_items(it)
                        if fl: media = {'_flat': fl, 'owner': {'username': ((it.get('user') or it.get('owner') or {}).get('username') or '')}, 'taken_at': it.get('taken_at')}
                    if not media: tries.append(f'{ep} 沒給資料')
                except Exception as ex: tries.append(f'{ep}：{ex}')
            if not media:
              try:                                                                    # ① 舊版公開貼文 GraphQL（不用登入）
                  body = urllib.parse.urlencode({'variables': json.dumps({'shortcode': code, 'fetch_tagged_user_count': None, 'hoisted_comment_id': None, 'hoisted_reply_id': None}),
                                                 'doc_id': '8845758582119845'}).encode()
                  h2 = dict(H, **{'Content-Type': 'application/x-www-form-urlencoded', 'X-CSRFToken': csrf or 'missing', 'X-Requested-With': 'XMLHttpRequest'})
                  j = json.loads(op.open(urllib.request.Request(f'{base}/graphql/query', data=body, headers=h2), timeout=25).read().decode('utf-8', 'ignore'))
                  media = ((j.get('data') or {}).get('xdt_shortcode_media')) or ((j.get('data') or {}).get('shortcode_media'))
                  if not media: why = 'IG 沒給這則的資料（可能是私人帳號、已刪除，或 IG 暫時擋了）'
              except Exception as ex: why = f'讀不到 IG 資料：{ex}'
            if not media:                                                           # ② 嵌入頁（embed）
                try:
                    pg = op.open(urllib.request.Request(f'{base}/p/{code}/embed/captioned/', headers={'User-Agent': UA, 'Accept-Language': 'zh-TW,zh;q=0.9'}), timeout=25).read().decode('utf-8', 'ignore')
                    mm = re.search(r'"contextJSON"\s*:\s*("(?:\\.|[^"\\])*")', pg)
                    if mm:
                        try:
                            cj_ = json.loads(json.loads(mm.group(1)))
                            media = ((cj_.get('context') or {}).get('media')) or (((cj_.get('gql_data') or {}).get('shortcode_media')))
                        except Exception: media = None
                    if not media:
                        vids = [json.loads('"' + v + '"') for v in re.findall(r'"video_url"\s*:\s*"((?:\\.|[^"\\])*)"', pg)]
                        imgs = [_unesc(u) for u in re.findall(r'class="EmbeddedMediaImage"[^>]*src="([^"]+)"', pg)]
                        us = re.search(r'class="UsernameText"[^>]*>([^<]+)<', pg)
                        if vids or imgs: media = {'_flat': [(True, v) for v in vids] + [(False, i) for i in imgs], 'owner': {'username': (us.group(1).strip() if us else '')}}
                    if not media and not why: why = '嵌入頁也找不到照片／影片'
                except Exception as ex: why = why or f'讀不到 IG 嵌入頁：{ex}'
            return media, why, tries, op
        media = None; why = ''; tries = []; sid_ = ''
        for use_ck in ((False, True) if sid0 else (False,)):                   # TK_V1.0.81 先不登入試（之前不登入抓得到），不行才用你貼的 Cookie
            media, w_, t_, op = _get(use_ck)
            tries += [('〔登入〕' if use_ck else '') + x for x in t_]
            if w_: why = (('〔登入〕' if use_ck else '') + w_) if not why else why
            if media: break
            sid_ = sid0 if use_ck else ''
        if not media:
            tl = '；'.join(x[:70] for x in tries[:5])
            if tries and all('urlopen error' in x for x in tries) and 'urlopen error' in (why or 'urlopen error'):
                return {'ok': False, 'url': url, 'message': f'✖ IG {code}：連不上 IG（網路斷了或被擋），晚點再試'}
            return {'ok': False, 'url': url, 'message': f'✖ IG {code}：{why or "抓不到"}' + (f'（試過：{tl}）' if tl else '') +
                    ('（已用你貼的 IG 登入 Cookie 也抓不到：Cookie 可能過期了，重新貼一次）' if sid_ else '（沒登入抓不到：IG 最近常擋沒登入的下載。可以在「📸 IG」頁下面的「IG 登入（選用）」貼上你的 IG Cookie 再試）')}
        items = media.get('_flat') or self._ig_items(media)
        user = str(((media.get('owner') or {}).get('username')) or 'ig')
        try: ts = float(media.get('taken_at_timestamp') or media.get('taken_at') or 0) or time.time()
        except Exception: ts = time.time()
        if not items: return {'ok': False, 'url': url, 'message': f'✖ @{user} 這則沒有照片或影片'}
        d = self._igdl_dir(); d.mkdir(parents=True, exist_ok=True)
        safe = re.sub(r'[^\w.\-]+', '_', user) or 'ig'; stamp = datetime.fromtimestamp(ts).strftime('%Y%m%d_%H%M%S')
        def good(p, vid):
            try:
                with open(p, 'rb') as fh: h_ = fh.read(12)
                return (h_[4:8] == b'ftyp') if vid else (h_[:3] == b'\xff\xd8\xff' or h_[:4] == b'RIFF' or h_[:8] == b'\x89PNG\r\n\x1a\n')
            except Exception: return False
        saved = []; bad = 0; n_ = len(items)
        for i, (vid, u) in enumerate(items, 1):
            ext = '.mp4' if vid else '.jpg'
            out = d / (f'{safe}_{stamp}' + (f'_{i}' if n_ > 1 else '') + ext); k_ = 2
            while out.exists():
                out = d / (f'{safe}_{stamp}' + (f'_{i}' if n_ > 1 else '') + f'_{k_}{ext}'); k_ += 1
            tmp = out.with_suffix('.part')
            try:
                with op.open(urllib.request.Request(u, headers={'User-Agent': UA, 'Referer': base + '/'}), timeout=60) as r, open(tmp, 'wb') as f:
                    while True:
                        b = r.read(1 << 20)
                        if not b: break
                        f.write(b)
                if good(tmp, vid):
                    if not vid:                                                 # 有時給的是 webp／png：照真正格式存（還是叫 .jpg 會打不開）
                        with open(tmp, 'rb') as fh: h_ = fh.read(12)
                        if h_[:4] == b'RIFF': out = out.with_suffix('.webp')
                        elif h_[:4] == b'\x89PNG': out = out.with_suffix('.png')
                    os.replace(tmp, out)
                    try: os.utime(out, (ts, ts))                                # 檔案時間＝貼文時間
                    except Exception: pass
                    saved.append(out)
                else: bad += 1
            except Exception: bad += 1
            finally:
                try:
                    if tmp.exists(): tmp.unlink()
                except Exception: pass
        if not saved:
            y, _dn = self._ytdlp_paths()
            if y is not None and any(v for v, _ in items):                       # ③ 影片最後試 yt-dlp
                tmpl = str(d / f'{safe}_{stamp}_%(autonumber)s.%(ext)s')
                try: subprocess.run([str(y), '--no-part', '-o', tmpl, url.split('?')[0]], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600, **_no_window_kwargs(low_priority=True))
                except Exception: pass
                saved = [p for p in d.glob(f'{safe}_{stamp}_*') if p.suffix.lower() in ('.mp4', '.jpg', '.webp')]
        if not saved: return {'ok': False, 'url': url, 'message': f'✖ @{user} 這則 {n_} 個檔案都沒下載成功（IG 可能暫時擋了，晚點再試）'}
        nj = sum(1 for p in saved if p.suffix.lower() != '.mp4'); nv = len(saved) - nj; mb = sum(p.stat().st_size for p in saved) / 1e6
        return {'ok': True, 'url': url, 'file': saved[0].name, 'files': [p.name for p in saved], 'mb': round(mb, 1),
                'message': f'✔ IG @{user}：' + '、'.join(x for x in [f'{nj} 張照片' if nj else '', f'{nv} 部影片' if nv else ''] if x) + f'（{mb:.1f} MB）→ {d}' + (f'（另有 {bad} 個沒下載成功）' if bad else '')}

    # ---- 網址 → 排隊下載（跟 TikLive 一樣：一次一個，做完的留 50 筆給手機看）
    _ANY_RE = re.compile(r'https?://[^\s<>"\'，。、）)]+')

    def split(self, text):
        """V0.3.90 任何網址都收（IG 走原本的方法，其他交給 yt-dlp）."""
        urls = [m.group(0).rstrip('.,;!?') for m in self._ANY_RE.finditer(text or '')]
        out = []
        for u in urls:
            if u not in out: out.append(u)
        return out

    def add(self, text, opt=None):
        if isinstance(text, str) and text.lstrip().startswith('{'):
            try: j = json.loads(text); text, opt = j.get('text', ''), j.get('opt') or None
            except ValueError: pass
        urls = self.split(text)
        if not urls: return {'ok': False, 'message': '看不到網址（要 https:// 開頭）'}
        st = self.st; now = time.time()
        with st['lock']:
            for u in urls:
                if not any(x['url'] == u for x in st['q']): st['q'].append({'url': u, 't': now, 'opt': opt or {}})
            run = st['run']; st['run'] = True
        if not run: threading.Thread(target=self._worker, name='IGDL', daemon=True).start()
        return {'ok': True, 'ttdl': True, 'n': len(urls), 'message': f'開始下載 {len(urls)} 個（照片、影片存到電腦的下載資料夾；照片會自動加進生圖）'}

    def info(self):
        st = self.st
        return {'ok': True, 'dir': str(self._igdl_dir()), 'run': st['run'], 'q': [x['url'] for x in st['q']], 'done': st['done'][-20:], 'prog': st.get('prog')}

    def _worker(self):
        st = self.st
        try:
            while True:
                with st['lock']:
                    if not st['q']: st['run'] = False; return
                    job = st['q'][0]
                job['msg'] = '下載中'
                ig = bool(self._IGDL_RE.search(job['url']))
                o = job.get('opt') or {}
                if ig and o.get('mode') not in (None, '', 'best'): ig = False   # 選了只要聲音／封面／畫質 → IG 也交給 yt-dlp
                tgl = (not ig) and self._site(job['url']) == 'telegram'
                try:
                    if tgl and self.E.tg().logged_in(): r = self.E.tg().download(job['url'], self._igdl_dir(), lambda m: self.st.__setitem__('prog', {'msg': m}))   # V0.4.14 有登入 Telegram → 私人頻道、大影片都抓得到
                    else: r = self._igdl_one(job['url']) if ig else self._ytdlp_one(job['url'], o)
                    if tgl and not r.get('ok') and not self.E.tg().logged_in(): r['message'] = str(r.get('message')) + '（私人頻道要先到「設定 → ⬇ 下載與 IG 登入」登入 Telegram）'
                except Exception as ex: r = {'ok': False, 'url': job['url'], 'message': f'下載失敗：{ex}'}
                if ig and not r.get('ok') and '看不懂' not in str(r.get('message')):   # V0.4.09 自己抓不到（401、沒給資料…）→ 換 yt-dlp＋你貼的 IG 登入再試一次
                    try:
                        r2 = self._ytdlp_one(job['url'], o, ig_ck=True)
                        if r2.get('ok'): r2['message'] = r2.get('message', '') + '（IG 自己抓不到，改用 yt-dlp 抓到了）'; r = r2
                        else: r['message'] = str(r.get('message')) + '；yt-dlp 也試了：' + str(r2.get('message'))[:200]
                    except Exception: pass
                r['t'] = time.time(); r['src'] = 'ig' if ig else self._site(job['url'])
                if r.get('ok') and not r.get('files') and r.get('file'): r['files'] = [r['file']]
                if r.get('ok'): self._to_gen(r)
                with st['lock']:
                    st['q'] = [x for x in st['q'] if x is not job]; st['done'] = (st['done'] + [r])[-50:]
                try: self.E.log.w('下載：' + r.get('message', ''))
                except Exception: pass
        finally:
            st['run'] = False

    def _to_gen(self, r):
        """V0.3.90 下載好的照片複製進生圖的照片（每支手機下次問狀態時自動加到照片格，累加不洗掉）."""
        names, vids = [], 0
        for f in r.get('files') or []:
            p = self.file(f)
            if not p: continue
            if p.suffix.lower() == '.mp4': vids += 1; continue
            try: names.append(self.E.gen_save_input(p.read_bytes(), '下載'))
            except Exception: pass
        r['gen_imgs'] = names; r['vids'] = vids
        if names and self.E.cfg.get('dl_to_gen') is not False:
            fd = self.st.setdefault('feed', []); n0 = fd[-1]['id'] if fd else int(time.time())
            for i, nm in enumerate(names): fd.append({'id': n0 + i + 1, 'name': nm, 't': time.time()})
            del fd[:-200]

    def feed(self, since):
        fd = self.st.get('feed') or []
        return {'last': fd[-1]['id'] if fd else 0, 'items': [x['name'] for x in fd if x['id'] > since]}

    # ---- 資料夾清單／縮圖／檔案（手機頁用）
    def file(self, name):
        """只接受 IGDownloader 裡的檔名（不能帶路徑）."""
        n = Path(str(name or '')).name
        if not n or n != str(name) or not n.lower().endswith(self._EXT): return None
        f = self._igdl_dir() / n
        return f if f.is_file() else None

    def list(self):
        """資料夾裡的影片／照片（帳號、時間、大小、長度）；長度用 FFmpeg 讀一次就記住."""
        d = self._igdl_dir(); out = []
        mp = self.E.data / 'ig_meta.json'
        try: meta = json.loads(mp.read_text(encoding='utf-8'))
        except Exception: meta = {}
        changed = False; ff = self._experiment_ffmpeg()
        try: files = [f for f in d.iterdir() if f.is_file() and f.suffix.lower() in self._EXT] if d.is_dir() else []
        except Exception: files = []
        for f in files:
            try: st = f.stat()
            except Exception: continue
            dl_ = int(getattr(st, 'st_birthtime', 0) or st.st_ctime or st.st_mtime)   # 下載時間＝檔案建立時間（修改時間被改成發文時間了）
            m = self._TKD_NAME.match(f.name)
            try: t = datetime.strptime(m.group(2) + m.group(3), '%Y%m%d%H%M%S').timestamp() if m else st.st_mtime
            except Exception: t = st.st_mtime
            if f.suffix.lower() != '.mp4':                                      # 照片：不用 FFmpeg
                out.append({'f': f.name, 'u': (m.group(1) if m else f.stem), 't': int(t), 'mb': round(st.st_size / 1e6, 2), 'd': 0, 'w': 0, 'h': 0, 'k': 'i', 'dl': dl_}); continue
            k = f'{f.name}|{st.st_size}'; x = meta.get(k)
            if x is None and ff:
                try: w_, h_, c_, du = ffmpeg_info(ff, f, timeout=30); x = {'d': round(float(du or 0), 1), 'w': int(w_ or 0), 'h': int(h_ or 0)}
                except Exception: x = {'d': 0}
                meta[k] = x; changed = True
            out.append({'f': f.name, 'u': (m.group(1) if m else f.stem), 't': int(t), 'mb': round(st.st_size / 1e6, 1), 'd': (x or {}).get('d', 0), 'w': (x or {}).get('w', 0), 'h': (x or {}).get('h', 0), 'k': 'v', 'dl': dl_})
        if changed:
            try: mp.parent.mkdir(parents=True, exist_ok=True); mp.write_text(json.dumps(meta, ensure_ascii=False), encoding='utf-8')
            except Exception: pass
        out.sort(key=lambda o: (-o['t'], o['f']))
        return {'ok': True, 'dir': str(d), 'src': 'ig', 'items': out}

    def thumb(self, name):
        """縮圖（影片第 1 秒／照片本身，480 高；快取在 Data\\ig_thumbs）."""
        f = self.file(name)
        if f is None: return None
        try: st = f.stat()
        except Exception: return None
        img = f.suffix.lower() != '.mp4'
        th = self.E.data / 'ig_thumbs' / f'ig_{f.stem}_{f.suffix[1:].lower()}_{st.st_size}.jpg'
        if th.exists() and th.stat().st_size > 0: return th
        ff = self._experiment_ffmpeg()
        if not ff: return f if img else None
        th.parent.mkdir(parents=True, exist_ok=True); tmp = th.with_suffix('.tmp.jpg')
        try: subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y'] + ([] if img else ['-ss', '1']) + ['-i', str(f), '-frames:v', '1', '-vf', 'scale=-2:480', '-q:v', '4', str(tmp)], stdin=subprocess.DEVNULL, capture_output=True, timeout=60, **_no_window_kwargs())
        except Exception: pass
        if tmp.exists() and tmp.stat().st_size > 0: os.replace(tmp, th); return th
        try: tmp.unlink()
        except Exception: pass
        return f if img else None
