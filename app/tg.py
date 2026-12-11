"""V0.4.14 Telegram 登入版下載（私人頻道、大影片）：用 Telethon（電腦版程式第 4 版起內建）.

登入：設定 → ⬇ 下載與 IG 登入 → Telegram：填 api_id／api_hash（my.telegram.org 申請）→ 手機號碼 → 驗證碼 →（有兩步驟密碼就填）。
登入資料只存在電腦 Data\\tg_session.txt，不寫進日誌。下載：貼 t.me/頻道/123 或 t.me/c/數字/123。"""
import asyncio, json, re, threading, time
from pathlib import Path

try:
    from telethon import TelegramClient, errors as tgerr   # noqa
    from telethon.sessions import StringSession
    HAVE = True
except Exception:   # 舊的電腦版程式（第 3 版以前）沒有 Telethon
    HAVE = False

LINK = re.compile(r'https?://(?:t\.me|telegram\.me)/(?:(c)/(\d+)|([A-Za-z0-9_]{4,}))/(\d+)', re.I)


class TG:
    def __init__(self, E):
        self.E = E; self.loop = None; self.cl = None; self.st = {'step': '', 'msg': ''}; self._ph = ''; self._hash = ''
        self.f = E.data / 'tg.json'; self.sf = E.data / 'tg_session.txt'

    # ---- 背景 asyncio 迴圈
    def _run(self, coro, timeout=120):
        if self.loop is None:
            self.loop = asyncio.new_event_loop()
            threading.Thread(target=self.loop.run_forever, daemon=True, name='tg').start()
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result(timeout)

    def _cfg(self):
        try: return json.loads(self.f.read_text(encoding='utf-8'))
        except Exception: return {}

    async def _client(self):
        c = self._cfg()
        if not (c.get('api_id') and c.get('api_hash')): raise RuntimeError('先填 api_id 和 api_hash')
        if self.cl is None:
            ss = self.sf.read_text(encoding='utf-8').strip() if self.sf.is_file() else ''
            self.cl = TelegramClient(StringSession(ss), int(c['api_id']), str(c['api_hash']))
        if not self.cl.is_connected(): await self.cl.connect()
        return self.cl

    def _save_session(self):
        try: self.sf.write_text(self.cl.session.save(), encoding='utf-8')
        except Exception: pass

    # ---- 給網頁用
    def info(self):
        c = self._cfg()
        out = {'ok': True, 'have': HAVE, 'api': bool(c.get('api_id') and c.get('api_hash')), 'user': c.get('user') or '', 'step': self.st.get('step', ''), 'msg': self.st.get('msg', '')}
        if not HAVE: out['msg'] = '電腦版程式太舊（沒有 Telegram 登入功能）：按「☁ 更新」換新版電腦程式後才能用'
        return out

    def act(self, d):
        if not HAVE: return self.info()
        a = d.get('a')
        try:
            if a == 'api':
                aid = str(d.get('api_id') or '').strip(); ah = str(d.get('api_hash') or '').strip()
                if not aid.isdigit() or not re.fullmatch(r'[0-9a-fA-F]{32}', ah): return {'ok': False, 'message': 'api_id 是數字、api_hash 是 32 個英數字（到 my.telegram.org → API development tools 申請）'}
                c = self._cfg(); c.update(api_id=int(aid), api_hash=ah); self.f.write_text(json.dumps(c), encoding='utf-8'); self.cl = None
                return {**self.info(), 'message': '存好了，接著填手機號碼'}
            if a == 'phone':
                ph = re.sub(r'[^\d+]', '', str(d.get('phone') or ''))
                if len(ph) < 8: return {'ok': False, 'message': '手機號碼要含國碼，例如 +886912345678'}
                async def go():
                    cl = await self._client(); r = await cl.send_code_request(ph); return r.phone_code_hash
                self._hash = self._run(go()); self._ph = ph; self.st = {'step': 'code', 'msg': '驗證碼傳到你的 Telegram 了'}
                return {**self.info(), 'message': '驗證碼傳到你的 Telegram App 了，填進來'}
            if a == 'code':
                code = re.sub(r'\D', '', str(d.get('code') or ''))
                async def go():
                    cl = await self._client()
                    try: await cl.sign_in(phone=self._ph, code=code, phone_code_hash=self._hash); return 'ok'
                    except tgerr.SessionPasswordNeededError: return 'pw'
                r = self._run(go())
                if r == 'pw': self.st = {'step': 'pw', 'msg': '這個帳號有兩步驟驗證密碼'}; return {**self.info(), 'message': '要填兩步驟驗證的密碼'}
                return self._done()
            if a == 'pw':
                pw = str(d.get('pw') or '')
                async def go():
                    cl = await self._client(); await cl.sign_in(password=pw)
                self._run(go()); return self._done()
            if a == 'logout':
                async def go():
                    try: cl = await self._client(); await cl.log_out()
                    except Exception: pass
                try: self._run(go(), 30)
                except Exception: pass
                for f in (self.sf,):
                    try: f.unlink()
                    except Exception: pass
                c = self._cfg(); c.pop('user', None); self.f.write_text(json.dumps(c), encoding='utf-8'); self.cl = None; self.st = {'step': '', 'msg': ''}
                return {**self.info(), 'message': '登出了'}
        except Exception as ex:
            m = type(ex).__name__
            hint = {'PhoneCodeInvalidError': '驗證碼不對', 'PhoneCodeExpiredError': '驗證碼過期了，重新傳一次', 'PasswordHashInvalidError': '兩步驟密碼不對',
                    'ApiIdInvalidError': 'api_id／api_hash 不對', 'PhoneNumberInvalidError': '手機號碼不對（要含國碼）', 'FloodWaitError': 'Telegram 說太頻繁，等一下再試'}.get(m, f'{m}: {str(ex)[:120]}')
            return {**self.info(), 'ok': False, 'message': 'Telegram：' + hint}
        return {'ok': False, 'message': '不知道要做什麼'}

    def _done(self):
        async def go():
            cl = await self._client(); me = await cl.get_me(); return (me.username and '@' + me.username) or (me.first_name or '') or str(me.id)
        u = self._run(go()); self._save_session()
        c = self._cfg(); c['user'] = u; self.f.write_text(json.dumps(c), encoding='utf-8'); self.st = {'step': '', 'msg': ''}
        self.E.log.w(f'Telegram：登入成功 {u}')
        return {**self.info(), 'message': f'✔ Telegram 登入：{u}'}

    def logged_in(self):
        return HAVE and self.sf.is_file() and bool(self._cfg().get('user'))

    def download(self, url, d: Path, prog=None):
        """登入版：抓 t.me 連結的照片／影片／檔案（同一組相簿全部抓）。回傳跟 yt-dlp 一樣的格式."""
        m = LINK.search(url or '')
        if not m: return {'ok': False, 'url': url, 'message': 'Telegram：看不懂這個連結（要像 t.me/頻道/123）'}
        msg_id = int(m.group(4)); ent = int('-100' + m.group(2)) if m.group(1) else m.group(3)
        stamp = time.strftime('%Y%m%d_%H%M%S')

        async def go():
            cl = await self._client()
            if not await cl.is_user_authorized(): raise RuntimeError('Telegram 登入過期了，到設定重新登入')
            msg = await cl.get_messages(ent, ids=msg_id)
            if not msg: raise RuntimeError('找不到這則訊息（沒加入這個頻道？）')
            group = [msg]
            if msg.grouped_id:
                near = await cl.get_messages(ent, ids=list(range(msg_id - 10, msg_id + 11)))
                group = [x for x in near if x and x.grouped_id == msg.grouped_id] or [msg]
            files = []
            for i, x in enumerate(sorted(group, key=lambda y: y.id)):
                if not x.media: continue
                def cb(a, b, _i=i):
                    if prog: prog(f'Telegram：下載中 {a * 100 // max(1, b)}%（{len(files) + 1}/{len(group)}）')
                p = await cl.download_media(x, file=str(d / f'telegram_{stamp}_{i + 1:02d}'), progress_callback=cb)
                if p: files.append(Path(p).name)
            return files
        try: files = self._run(go(), 3600)
        except Exception as ex: return {'ok': False, 'url': url, 'message': f'Telegram：{str(ex)[:200]}'}
        if not files: return {'ok': False, 'url': url, 'message': 'Telegram：這則訊息沒有照片或影片'}
        return {'ok': True, 'url': url, 'file': files[0], 'files': files, 'message': f'✔ Telegram：下載好 {len(files)} 個檔'}
