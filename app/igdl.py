"""V0.3.35 📸 IG 下載（從 TikLive TK_V1.0.83 原封不動搬過來）：貼 IG 貼文／Reels 網址 → 照片存 JPG、影片存 MP4 → 電腦的 IGDownloader 資料夾；
手機頁可以看、篩選、播放、存到手機；「📲 電腦下載好也自動存一份到這支手機」。
只抓「公開」貼文；不登入、不用帳號密碼。IG 擋沒登入的下載時，可以貼自己的 IG sessionid（只存在這台電腦）。"""
import os, re, json, time, shutil, subprocess, threading
from datetime import datetime
from pathlib import Path
import procs

IS_WIN = os.name == 'nt'


def _no_window_kwargs(low_priority=False):
    if not IS_WIN: return {}
    f = 0x08000000
    if low_priority: f |= 0x00004000                                            # BELOW_NORMAL_PRIORITY_CLASS
    return {'creationflags': f}


def ffmpeg_info(ff, path, timeout=60):
    """(width, height, codec, duration_sec) from FFmpeg's stream summary; missing values are 0 / ''."""
    try:
        r = procs.run([ff, '-hide_banner', '-nostdin', '-i', str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=timeout, **_no_window_kwargs())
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

    def _ytdlp_one(self, url, opt=None, no_ck=False):
        """不是 IG 的網址：交給 yt-dlp（YouTube、TikTok、FB、X、Threads、小紅書、B 站、Telegram 公開頻道…都認得）。影片存 MP4、照片存原本的格式."""
        y = self._ytdlp_get()
        if y is None: return {'ok': False, 'url': url, 'message': '沒有 yt-dlp（自動下載失敗，電腦連得到 GitHub 嗎？）'}
        d = self._igdl_dir(); d.mkdir(parents=True, exist_ok=True); site = self._site(url); opt = opt or {}
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S') + '%02d' % (int(time.time() * 100) % 100)
        base = f'{site}_%(uploader_id,uploader,channel_id,id)s_{stamp}_%(autonumber)s'
        a = [str(y), '--no-progress', '--no-warnings', '--restrict-filenames', '--trim-filenames', '120', '--limit-rate', '50M', '-o', str(d / (base + '.%(ext)s')),
             '-o', 'chapter:' + str(d / (base + '_ch%(section_number)02d.%(ext)s')), '-o', 'thumbnail:' + str(d / (base + '.%(ext)s')), '--print', 'after_move:filepath']
        a += self._ytdlp_args(opt)
        ff = self._experiment_ffmpeg()
        if ff: a += ['--ffmpeg-location', str(ff)]
        ck = self._cookies_txt(); tmpck = None
        if no_ck: pass   # V0.4.17 IG：不給 yt-dlp 任何登入
        elif ck.is_file() and ck.stat().st_size > 20: a += ['--cookies', str(ck)]
        a.append(url)
        self.st['prog'] = {'msg': f'{site}：下載中…'}
        try: r = procs.run(a, capture_output=True, timeout=10800 if opt.get('pl') else 3600, **_no_window_kwargs(low_priority=True))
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

    def _ig_cookie_info(self):
        return self.igs().info()   # V0.4.17

    def igs(self):
        g = getattr(self, '_igs', None)
        if g is None:
            import igsafe
            g = self._igs = igsafe.IGSafe(self.E)
        return g

    def _igdl_one(self, url, opt=None):
        """V0.4.17 照搬 YT Download：① 不登入嵌入頁 ② 不登入 yt-dlp ③ 最後才用小號 API；被擋就停、要等很久就回去排隊."""
        import igsafe, urllib.request
        G = self.igs(); k = igsafe.ig_code(url)
        if not k: return {'ok': False, 'url': url, 'message': '✖ 看不懂這個 IG 網址'}
        d = None; why = []
        def cool(e): return {'ok': False, 'url': url, 'cool': getattr(e, 'until', 0) or time.time() + 600, 'message': '⏸ ' + igsafe.friendly(e)}
        if not k.get('pk'):
            try: d = G.pub(url)
            except igsafe.IGErr as e:
                if e.kind == 'IG_COOL': return cool(e)
                why.append('不登入：' + igsafe.friendly(e))
            if not d:
                r = self._ytdlp_one(url.split('?')[0], opt, no_ck=True)   # 不登入的 yt-dlp（IG 的登入不交給 yt-dlp）
                if r.get('ok'): r['message'] = r.get('message', '') + '（不登入）'; return r
                why.append('yt-dlp（不登入）：' + str(r.get('message'))[:120])
        if not d:
            if not G.has(): return {'ok': False, 'url': url, 'message': '✖ IG：' + ('；'.join(why) or '抓不到') + ('。限時動態要登入：' if k.get('pk') else '。') + '要的話到「設定 → ⬇ 下載與 IG 登入」貼小號的三個值'}
            st = G._st()
            if float(st.get('igBlock') or 0) > time.time() + 86400: return {'ok': False, 'url': url, 'message': '✖ ' + (st.get('igWhy') or 'IG 登入停用中') + ('（不登入：' + '；'.join(why) + '）' if why else '')}
            try: d = G.acc(url)
            except igsafe.IGErr as e:
                if e.kind == 'IG_COOL': return cool(e)
                return {'ok': False, 'url': url, 'message': '✖ ' + igsafe.friendly(e)}
        items = d.get('items') or []
        if not items: return {'ok': False, 'url': url, 'message': '✖ 這則沒有照片或影片'}
        user = d.get('user') or 'ig'; ts = float(d.get('t') or 0) or time.time()
        dd = self._igdl_dir(); dd.mkdir(parents=True, exist_ok=True)
        safe = re.sub(r'[^\w.\-]+', '_', user) or 'ig'; stamp = datetime.fromtimestamp(ts).strftime('%Y%m%d_%H%M%S'); n_ = len(items); saved = []; bad = 0
        for i, it in enumerate(items, 1):
            vid = it['video']; ext = '.mp4' if vid else '.jpg'
            out = dd / (f'{safe}_{d.get("code") or stamp}' + (f'_{i:02d}' if n_ > 1 else '') + ext); kk = 2
            while out.exists(): out = out.with_name(out.stem + f'_{kk}' + ext); kk += 1
            tmp = out.with_suffix('.part')
            try:   # 檔案在 CDN：一般下載，不用帶 IG 的 cookie
                with urllib.request.urlopen(urllib.request.Request(it['url'], headers={'User-Agent': igsafe.UA, 'Referer': 'https://www.instagram.com/'}), timeout=60) as r, open(tmp, 'wb') as f:
                    while True:
                        b = r.read(1 << 20)
                        if not b: break
                        f.write(b)
                with open(tmp, 'rb') as fh: h_ = fh.read(12)
                ok = (h_[4:8] == b'ftyp') if vid else (h_[:3] == b'\xff\xd8\xff' or h_[:4] == b'RIFF' or h_[:4] == b'\x89PNG')
                if not ok: bad += 1; continue
                if not vid and h_[:4] == b'RIFF': out = out.with_suffix('.webp')
                elif not vid and h_[:4] == b'\x89PNG': out = out.with_suffix('.png')
                os.replace(tmp, out)
                try: os.utime(out, (ts, ts))
                except Exception: pass
                saved.append(out)
            except Exception: bad += 1
            finally:
                try:
                    if tmp.exists(): tmp.unlink()
                except Exception: pass
        if not saved: return {'ok': False, 'url': url, 'message': f'✖ @{user}：{n_} 個檔案都沒下載成功'}
        nj = sum(1 for p in saved if p.suffix.lower() != '.mp4'); nv = len(saved) - nj; mb = sum(p.stat().st_size for p in saved) / 1e6
        return {'ok': True, 'url': url, 'file': saved[0].name, 'files': [p.name for p in saved], 'mb': round(mb, 1),
                'message': f'✔ IG @{user}：' + '、'.join(x for x in [f'{nj} 張照片' if nj else '', f'{nv} 部影片' if nv else ''] if x) + f'（{mb:.1f} MB）' + ('（用小號）' if not d.get('anon', True) else '') + (f'（另有 {bad} 個沒下載成功）' if bad else '')}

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
                    now_ = time.time(); job = next((x for x in st['q'] if float(x.get('nb') or 0) <= now_), None)
                if job is None: time.sleep(min(60, max(5, min(float(x.get('nb') or 0) for x in st['q']) - time.time()))); continue
                job['msg'] = '下載中'
                ig = bool(self._IGDL_RE.search(job['url']))
                o = job.get('opt') or {}
                if ig and o.get('mode') not in (None, '', 'best'): ig = False   # 選了只要聲音／封面／畫質 → IG 也交給 yt-dlp
                tgl = (not ig) and self._site(job['url']) == 'telegram'
                try:
                    if tgl and self.E.tg().logged_in(): r = self.E.tg().download(job['url'], self._igdl_dir(), lambda m: self.st.__setitem__('prog', {'msg': m}))   # V0.4.14 有登入 Telegram → 私人頻道、大影片都抓得到
                    else: r = self._igdl_one(job['url'], o) if ig else self._ytdlp_one(job['url'], o)
                    if tgl and not r.get('ok') and not self.E.tg().logged_in(): r['message'] = str(r.get('message')) + '（私人頻道要先到「設定 → ⬇ 下載與 IG 登入」登入 Telegram）'
                except Exception as ex: r = {'ok': False, 'url': job['url'], 'message': f'下載失敗：{ex}'}
                if r.get('cool') and job.get('tries', 0) < 4:   # V0.4.17 IG 暫停中：回去排隊，時間到自己繼續（一則最多自動 4 次）
                    job['nb'] = float(r['cool']); job['tries'] = job.get('tries', 0) + 1; job['msg'] = r.get('message', '')
                    with st['lock']: st['q'] = [x for x in st['q'] if x is not job] + [job]
                    continue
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
        try: procs.run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y'] + ([] if img else ['-ss', '1']) + ['-i', str(f), '-frames:v', '1', '-vf', 'scale=-2:480', '-q:v', '4', str(tmp)], stdin=subprocess.DEVNULL, capture_output=True, timeout=60, **_no_window_kwargs())
        except Exception: pass
        if tmp.exists() and tmp.stat().st_size > 0: os.replace(tmp, th); return th
        try: tmp.unlink()
        except Exception: pass
        return f if img else None
