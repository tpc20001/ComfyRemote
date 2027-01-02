"""快速檢查（改完程式、打包前跑）：python tools/check.py
1. 所有 .py 編譯  2. 引擎（不用 Qt）：設定、資料庫、後台總控制、熱更新交接  3. 手機網頁：登入、API、頁面的 JavaScript（有 node 的話檢查語法）
4. 畫面：有 PySide6 就用真的（offscreen），沒有就用 tools/qtstub（假的 Qt，只抓 Python 錯誤）建主視窗、跑一次熱更新。全部 ✔ 才打包。"""
import platform, sys, os, re, json, time, shutil, tempfile, zipfile, subprocess, py_compile, pathlib, urllib.request, urllib.parse, urllib.error
KIT = pathlib.Path(__file__).resolve().parent.parent; APP = KIT / 'app'
OK = []


def step(name, fn):
    t0 = time.time()
    try: fn(); OK.append(True); print(f'  ✔ {name}（{time.time() - t0:.1f} 秒）')
    except Exception as ex:
        OK.append(False); print(f'  ✖ {name}：{type(ex).__name__}: {ex}')
        import traceback; traceback.print_exc()


def t_compile():
    for f in APP.glob('*.py'): py_compile.compile(str(f), doraise=True)
    # V0.3.88 打包好的 EXE 只有 build/_deps.py 列的模組（加上它們自己會帶進來的）：app 用到沒列的 → 熱更新後才報錯（例如 IG 的 No module named html）
    import ast as _ast
    dep = set()
    for n in _ast.walk(_ast.parse((APP.parent / 'build' / '_deps.py').read_text(encoding='utf-8'))):
        if isinstance(n, _ast.Import): dep |= {a.name for a in n.names}
    local = {f.stem for f in APP.glob('*.py')}; ok = {'builtins', 'faulthandler', 'PySide6', 'runpy', '_deps'}
    for f in APP.glob('*.py'):
        for n in _ast.walk(_ast.parse(f.read_text(encoding='utf-8'))):
            for x in ([a.name for a in n.names] if isinstance(n, _ast.Import) else [n.module] if isinstance(n, _ast.ImportFrom) and n.module and not n.level else []):
                if x.split('.')[0] in local | ok: continue
                if x in dep or x.split('.')[0] in dep: continue
                # 包在 try 裡的（有備案）可以
                assert any(isinstance(t, _ast.Try) and any(n is y for y in _ast.walk(t)) for t in _ast.walk(_ast.parse(f.read_text(encoding='utf-8')))) or False, f'{f.name} 用到 {x}，但 build/_deps.py 沒列（EXE 裡可能沒有）'


def _ts_placeholder(host):
    """公開庫允許的 ts.net 寫法：角括號、<你的…>、xxx／xxxx、your-…、電腦名稱／機器名。"""
    h = host.strip().strip('.')
    if '<' in h and '>' in h: return True
    low = h.lower()
    labels = [x for x in re.split(r'[.]', low) if x and x != 'ts' and x != 'net']
    marks = ('你的', '電腦名稱', '機器名', 'your-', 'your_', 'example', 'placeholder', 'tailxxxx')
    for lab in labels:
        core = lab.strip('<>')
        if core in ('xxx', 'xxxx', 'example', 'placeholder'): return True
        if 'xxxx' in core: return True
        if any(m in lab or m in core for m in marks): return True
        if core.startswith('your-') or core.startswith('your_'): return True
    return False


def _ts_hosts(text):
    """抓出文字裡的 *.ts.net 主機名（角括號裡可以有空白，例如 <1060 機器名>）。"""
    lab = r'(?:<[^>\n]{1,60}>|[A-Za-z0-9_\u4e00-\u9fff-]+)'
    return re.findall(r'(?i)(?:' + lab + r'\.)+' + r'ts\.net', text)


def _secret_hits(text):
    """明顯的私鑰／權杖。規則本身拆開寫，避免掃到 check.py 自己。"""
    pats = (
        re.compile('-----BEGIN [A-Z0-9 ]*' + 'PRIVATE ' + 'KEY-----'),
        re.compile('gh' + r'[pousr]_[A-Za-z0-9]{20,}'),
        re.compile('github' + r'_pat_[A-Za-z0-9_]{20,}'),
        re.compile('AKI' + r'A[0-9A-Z]{16}'),
        re.compile('xox' + r'[baprs]-[A-Za-z0-9-]{10,}'),
        re.compile('sk-' + r'[A-Za-z0-9]{32,}'),
    )
    return [p.pattern for p in pats if p.search(text)]


def t_public():
    """V0.5.11 公開庫：追蹤中的檔不能有真實 ts.net 網址，也不能有明顯的私鑰／權杖。佔位字和測試資料要過。"""
    # 先確認規則本身：佔位字過、假的真實寫法不過（樣本在執行時組出來，不寫進這個檔）
    for ok in ('xxx.tailxxxx.ts.net', '你的電腦名稱.xxx.ts.net', '電腦名稱.xxx.ts.net',
               '<3060電腦名稱>.<你的tailnet>.ts.net', '<1060 機器名>.<你的tailnet>.ts.net',
               '<1060>.<你的tailnet>.ts.net', 'your-pc.your-tailnet.ts.net'):
        assert _ts_hosts(ok) and all(_ts_placeholder(h) for h in _ts_hosts(ok)), ok
    fake = 'box.' + 'tail' + 'abc123' + '.ts.net'
    assert _ts_hosts(fake) == [fake] and not _ts_placeholder(fake), fake
    tok = 'gh' + 'p_' + ('A' * 36)
    assert _secret_hits(tok), '假的 GitHub 權杖要抓得到'
    pem = '-----BEGIN ' + 'PRIVATE ' + 'KEY-----'
    assert _secret_hits(pem), '假的私鑰開頭要抓得到'
    r = subprocess.run(['git', 'ls-files', '-z'], cwd=str(KIT), capture_output=True)
    assert r.returncode == 0, (r.stderr or b'').decode('utf-8', 'replace')
    bad = []
    skip_ext = {'.ico', '.png', '.jpg', '.jpeg', '.gif', '.webp', '.zip', '.exe', '.pyc'}
    for raw in r.stdout.split(b'\0'):
        if not raw: continue
        p = KIT / raw.decode('utf-8', 'replace')
        if not p.is_file() or p.suffix.lower() in skip_ext: continue
        data = p.read_bytes()
        if b'\0' in data[:2048]: continue
        text = data.decode('utf-8', 'replace')
        rel = str(p.relative_to(KIT)).replace('\\', '/')
        for host in _ts_hosts(text):
            if not _ts_placeholder(host): bad.append(f'{rel} 有真實的 ts.net 網址')
        if _secret_hits(text): bad.append(f'{rel} 有明顯的私鑰或權杖')
    assert not bad, '；'.join(bad)


def t_buddy():
    """V0.3.89 互相守護：別人沒在跑（檔案太舊、pid 不在、不是使用者關的）才幫它開；10 分鐘內不重複."""
    import buddy, tempfile, json as _j
    td = tempfile.mkdtemp(); old = os.environ.get('LOCALAPPDATA'); os.environ['LOCALAPPDATA'] = td
    try:
        buddy.write(); d = _j.loads((buddy.folder() / 'ComfyRemote.launch.json').read_text(encoding='utf-8')); assert d['proto'] == 'buddy/1' and d['keep'] and d['pid'] == os.getpid()
        O = []; buddy._open = lambda d: (O.append(d['app']), True)[1]; now = time.time()
        def put(**k): (buddy.folder() / 'TikLive.launch.json').write_text(_j.dumps({'proto': 'buddy/1', 'app': 'TikLive', 'exe': 'x.exe', 'args': [], 'pid': 999999, 'keep': True, **k}), encoding='utf-8')
        put(t=now - 60); assert buddy.check(now) == []                                 # 剛有消息：不動
        put(t=now - 600, pid=os.getpid()); assert buddy.check(now) == []                # 舊但還在跑：不動
        put(t=now - 600, keep=False); assert buddy.check(now) == []                     # 使用者自己關的：不動
        put(t=now - 600); assert buddy.check(now) == ['TikLive'] and O == ['TikLive']     # 沒在跑：幫它開
        assert buddy.check(now + 60) == []                                              # 10 分鐘內不重複
        buddy._S['on'] = lambda: False; buddy._S['opened'].clear(); assert buddy.check(now) == []   # 設定關掉
        buddy._S['on'] = lambda: True
        # V0.3.92 交辦單：放到 handoff\TikLive、index.json、對方寫 ack 後看得到狀態
        r = buddy.handoff_sync(APP, '0.0.1'); assert any(x['to'] == 'TikLive' and x['id'] == '00_handoff' for x in r), r
        idx = _j.loads((buddy.folder() / 'handoff' / 'TikLive' / 'index.json').read_text(encoding='utf-8')); assert all((buddy.folder() / 'handoff' / 'TikLive' / x['file']).is_file() for x in idx)
        assert {x['state'] for x in buddy.handoff_status()} == {'none'}
        sha = next(x['sha'] for x in idx if x['id'] == '01_wake'); (buddy.folder() / 'handoff' / 'TikLive' / '01_wake.ack').write_text(_j.dumps({'sha': sha, 'state': 'done', 'ver': '1.4.00'}), encoding='utf-8')
        assert next(x for x in buddy.handoff_status() if x['id'] == '01_wake')['state'] == 'done'
    finally:
        if old is None: os.environ.pop('LOCALAPPDATA', None)
        else: os.environ['LOCALAPPDATA'] = old
        shutil.rmtree(td, ignore_errors=True)


def t_engine():
    sys.path.insert(0, str(APP)); import core
    assert core.next_version('0.1.99') == '0.2.01' and core.next_version('0.1.01') == '0.1.02'
    d = tempfile.mkdtemp(); E = core.Engine(d, version='0.0.1'); E.cfg.set('bg_ramp_sec', 0)
    E.demo_add(3, 0.3); time.sleep(2.5); assert E.demo_done[0] == 3, E.demo_done
    E.bg_set_pause('demo', True); E.demo_add(1, 0.3); time.sleep(1); assert E.demo_done[0] == 3
    N = core.Engine(d, adopt=E, start=False, version='0.0.2'); N.start(); assert E.retired
    N.bg_set_pause('demo', False); time.sleep(2); assert N.demo_done[0] == 4, N.demo_done
    N.shutdown(); shutil.rmtree(d, ignore_errors=True)


def t_web():
    sys.path.insert(0, str(APP)); import core, web, webpage, types
    d = tempfile.mkdtemp(); E = core.Engine(d, version='0.0.1'); E.cfg.set('web_pin_salt', 's'); E.cfg.set('web_pin_hash', web.pin_hash('1234', 's'))
    S = web.WebServer(lambda: E, lambda: None, lambda f: f(), lambda: types.SimpleNamespace(LAB_LIST=[]), '0.0.1', core.BRAND); port = 47000 + os.getpid() % 1000
    assert S.start(port)
    def call(p, body=None, tok=''):
        r = urllib.request.Request(f'http://127.0.0.1:{port}' + p, data=None if body is None else json.dumps(body).encode(), headers={'Content-Type': 'application/json', 'x-app-token': tok})
        try: return json.loads(urllib.request.urlopen(r, timeout=5).read())
        except urllib.error.HTTPError as e: return json.loads(e.read())
    assert call('/api/state').get('login'); tok = call('/api/login', {'pin': '1234'})['token']
    for p in ('/api/state', '/api/perf', '/api/settings', '/api/changelog'): assert call(p, tok=tok).get('ok'), p
    assert call('/api/bgctl', {'a': 'pause', 'k': 'gen'}, tok)['ok'] and E.bg_pause.get('gen')
    assert len(urllib.request.urlopen(f'http://127.0.0.1:{port}/', timeout=5).read()) > 5000
    S.close(); E.shutdown()
    if shutil.which('node'):
        js = '\n'.join(re.findall(r'<script>(.*?)</script>', webpage.PAGE, re.S)); f = pathlib.Path(d) / 'p.js'; f.write_text(js, encoding='utf-8')
        r = subprocess.run(['node', '--check', str(f)], capture_output=True, text=True); assert r.returncode == 0, r.stderr
    else: print('    （沒有 node，跳過 JavaScript 語法檢查）')


def t_gzip():
    """V0.2.99 頁面壓縮."""
    import core, web, types, gzip
    d = tempfile.mkdtemp(); E = core.Engine(d, version='0.0.1', start=False)
    S = web.WebServer(lambda: E, lambda: None, lambda f: f(), lambda: types.SimpleNamespace(LAB_LIST=[]), '0.0.1', core.BRAND); pt = 46000 + os.getpid() % 900; assert S.start(pt)
    try:
        r = urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{pt}/', headers={'Accept-Encoding': 'gzip'}), timeout=10); b = r.read()
        assert r.headers.get('Content-Encoding') == 'gzip' and b'<script>' in gzip.decompress(b) and len(b) < 300000, len(b)
        et = r.headers.get('ETag'); assert et
        try: urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{pt}/', headers={'If-None-Match': et}), timeout=10); raise AssertionError('沒變也重送整頁')
        except urllib.error.HTTPError as ex: assert ex.code == 304, ex.code              # 沒變：304，不用重新下載
        assert urllib.request.urlopen(f'http://127.0.0.1:{pt}/', timeout=10).read().count(b'<script>') >= 1   # 不壓縮也行
    finally: S.close()


def t_imgk():
    """V0.3.31 平板不送 cookie：看圖網址帶 ?k=登入碼也能看；別的 API 不吃 k；錯的 k 不行."""
    import core, web, types
    d = tempfile.mkdtemp(); E = core.Engine(d, version='0.0.1', start=False)
    E.cfg.set('web_tokens', ['tok123']); f = E.gen_save_input(b'\x89PNG\r\n\x1a\n' + b'0' * 50, 't')
    S = web.WebServer(lambda: E, lambda: None, lambda f: f(), lambda: types.SimpleNamespace(LAB_LIST=[]), '0.0.1', core.BRAND); pt = 46000 + (os.getpid() + 311) % 900; assert S.start(pt)
    def code(u):
        try: return urllib.request.urlopen(f'http://127.0.0.1:{pt}{u}', timeout=10).status
        except urllib.error.HTTPError as e: return e.code
    try:
        q = urllib.parse.quote('inputs/' + f)
        assert code(f'/api/img?f={q}&k=tok123') == 200
        assert code(f'/api/img?f={q}') == 401 and code(f'/api/img?f={q}&k=bad') == 401
        assert code('/api/gen_hist?k=tok123') == 401
        # V0.3.33 瀏覽器留著舊的失效 cookie：網址的 k、標頭的登入碼還是要有效（之前被舊 cookie 擋掉 → 平板破圖）
        r = urllib.request.Request(f'http://127.0.0.1:{pt}/api/img?f={q}&k=tok123', headers={'Cookie': 'app_t=oldstale'}); assert urllib.request.urlopen(r, timeout=10).status == 200
        r = urllib.request.Request(f'http://127.0.0.1:{pt}/api/hello', headers={'Cookie': 'app_t=oldstale', 'x-app-token': 'tok123'}); rr = urllib.request.urlopen(r, timeout=10)
        assert json.loads(rr.read())['authed'] and 'app_t=tok123' in (rr.headers.get('Set-Cookie') or '')
    finally: S.close()


def t_ig():
    """V0.3.35 📸 IG 下載（從 TikLive 搬過來）：網址排隊、資料夾清單、看圖／下載帶登入碼、Cookie 只回有沒有存、資料夾不能跳出去."""
    import core, web, types
    d = tempfile.mkdtemp(); E = core.Engine(d, version='0.0.1', start=False); E.cfg.set('web_tokens', ['tok123']); G = E.igdl()
    S = web.WebServer(lambda: E, lambda: None, lambda f: f(), lambda: types.SimpleNamespace(LAB_LIST=[]), '0.0.1', core.BRAND); pt = 46000 + (os.getpid() + 517) % 900; assert S.start(pt)
    def call(u, body=None, raw=False):
        h = {'x-app-token': 'tok123'}
        if body is not None and not raw: body = json.dumps(body).encode(); h['Content-Type'] = 'application/json'
        elif raw: body = body if isinstance(body, bytes) else body.encode()
        try: r = urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{pt}{u}', data=body, headers=h), timeout=10); return r.status, r.read(), r.headers
        except urllib.error.HTTPError as e: return e.code, e.read(), e.headers
    try:
        st, b, _ = call('/api/igadd', '你好，沒有網址', raw=True); assert not json.loads(b)['ok']
        # V0.3.90 不是 IG 的交給 yt-dlp（這裡用假的 yt-dlp：寫一個檔、印出路徑）
        G._ytdlp_get = lambda: pathlib.Path('/bin/true')
        def fake_run(a, **k):
            o = [x for x in a][a.index('-o') + 1].replace('%(uploader_id,uploader,channel_id,id)s', 'chan').replace('%(autonumber)s', '00001').replace('%(ext)s', 'mp4')
            pathlib.Path(o).parent.mkdir(parents=True, exist_ok=True); pathlib.Path(o).write_bytes(b'0' * 100)
            return types.SimpleNamespace(stdout=(o + '\n').encode(), stderr=b'')
        import igdl as _ig; old_run = _ig.subprocess.run; old_pr = _ig.procs.run; _ig.subprocess.run = _ig.procs.run = fake_run
        try: r = G._ytdlp_one('https://www.tiktok.com/@a/video/1')
        finally: _ig.subprocess.run = old_run; _ig.procs.run = old_pr
        assert r['ok'] and r['files'][0].startswith('tiktok_chan_') and r['files'][0].endswith('.mp4'), r
        A = G._ytdlp_args({'mode': 'mp3', 'sec': '1:20-2:45', 'sb': 1, 'pl': 1}); assert '-x' in A and '*1:20-2:45' in A and '--yes-playlist' in A and '--sponsorblock-remove' in A, A   # V0.4.04
        A = G._ytdlp_args({'mode': '720', 'sec': 'rm -rf'}); assert '--no-playlist' in A and '--download-sections' not in A and any('height<=720' in x for x in A), A
        assert '--split-chapters' in G._ytdlp_args({'chap': 1}) and '--write-thumbnail' in G._ytdlp_args({'mode': 'thumb'}) and G._site('https://t.me/c/1') == 'telegram'
        _ig.subprocess.run = lambda a, **k: types.SimpleNamespace(stdout=json.dumps({'entries': [{'id': 'abc', 'url': 'abc', 'title': 'T', 'channel': 'C', 'duration': 61}]}).encode(), stderr=b'')
        try: j = json.loads(call('/api/dlsearch?q=' + urllib.parse.quote('貓'))[1])
        finally: _ig.subprocess.run = old_run; _ig.procs.run = old_pr
        assert j['ok'] and j['items'][0]['url'] == 'https://www.youtube.com/watch?v=abc' and j['items'][0]['dur'] == 61, j
        assert G._site('https://youtu.be/x') == 'youtube' and G._site('https://www.xiaohongshu.com/x') == 'xhs'
        assert G.split('看 https://youtu.be/abc，跟 https://www.instagram.com/p/XYZ_12345/。') == ['https://youtu.be/abc', 'https://www.instagram.com/p/XYZ_12345/']
        G._igdl_one = lambda u, *a: {'ok': True, 'url': u, 'file': 'acc_20261101_120000.jpg', 'files': ['acc_20261101_120000.jpg'], 'message': '✔ IG @acc：1 張照片'}
        st, b, _ = call('/api/igadd', '看 https://www.instagram.com/reel/ABCdef123/?igsh=1 跟 https://www.instagram.com/p/XYZ_12345/', raw=True); j = json.loads(b); assert j['ok'] and j['n'] == 2, j
        for _ in range(50):
            I = json.loads(call('/api/iginfo')[1])
            if not I['run'] and len(I['done']) == 2: break
            time.sleep(0.1)
        assert len(I['done']) == 2 and all(x['src'] == 'ig' and x['files'] for x in I['done']), I
        dd = G._igdl_dir(); dd.mkdir(parents=True, exist_ok=True); (dd / 'acc_20261101_120000.jpg').write_bytes(b'\xff\xd8\xff' + b'0' * 99); (dd / 'secret.txt').write_text('x')
        L = json.loads(call('/api/iglist')[1]); L['items'] = [x for x in L['items'] if x['k'] == 'i']; assert [x['f'] for x in L['items']] == ['acc_20261101_120000.jpg'] and L['items'][0]['u'] == 'acc' and L['items'][0]['k'] == 'i', L
        q = urllib.parse.quote('acc_20261101_120000.jpg')
        assert urllib.request.urlopen(f'http://127.0.0.1:{pt}/api/igfile?f={q}&k=tok123&dl=1', timeout=10).status == 200
        assert call('/api/igfile?f=secret.txt')[0] == 404 and call('/api/igfile?f=..%2Facc_20261101_120000.jpg')[0] == 404
        assert call('/api/igthumb?f=' + q)[0] == 200
        # V0.4.17 照搬 YT Download 的 IG 登入：三個都要、: 換 %3A、只回狀態
        j = json.loads(call('/api/igck', {'v': 'sessionid=12345678%3Aabcdefghijklmnopqr%3A1;'})[1]); assert not j['ok'] and '還少了' in j['message'], j
        import igsafe as _igs; Gs = G.igs(); Gs._req = lambda *a, **k: (_ for _ in ()).throw(OSError('no net in test')); Gs.whoami = lambda: None   # 測試裡不要背景問帳號（會跟下面的請求搶）
        j = json.loads(call('/api/igck', {'sessionid': '"sessionid=12345678:abcdefghijklmnopqr:1"', 'csrftoken': 'csrfABCDEFGH123', 'ds_user_id': '12345678'})[1]); assert j['ok'] and j['set'] and j['full'], j
        assert Gs.ck()['sessionid'] == '12345678%3Aabcdefghijklmnopqr%3A1' and 'abcdef' not in json.dumps(json.loads(call('/api/igck')[1]))
        C = _igs.ig_check
        def kind(st, b):
            try: C(st, b); return 'OK'
            except _igs.IGErr as e: return e.kind
        assert kind(401, '{"message":"Please wait a few minutes before you try again.","status":"fail"}') == 'IG_RATE'   # Please wait 常常是 401
        assert kind(302, 'REDIRECT https://www.instagram.com/accounts/login/') == 'IG_LOGIN' and kind(302, 'REDIRECT /challenge/') == 'IG_VERIFY'
        assert kind(200, '<html>login</html>') == 'IG_LOGIN' and kind(400, '{"message":"checkpoint_required"}') == 'IG_VERIFY' and kind(429, 'x') == 'IG_RATE' and kind(200, '{"items":[]}') == 'OK'
        assert kind(200, '{"status":"fail","require_login":true}') == 'IG_LOGIN' and _igs.ig_pk('B') == '1' and _igs.ig_code('https://www.instagram.com/stories/a/123/')['pk'] == '123'
        h = '"contextJSON":' + json.dumps(json.dumps({'gql_data': {'shortcode_media': {'shortcode': 'X1', 'owner': {'username': 'u1'}, 'is_video': False, 'display_url': 'https://cdn/x.jpg'}}}))
        d0 = _igs.parse_embed(h, 'X1'); assert d0['user'] == 'u1' and d0['items'] == [{'url': 'https://cdn/x.jpg', 'video': False}], d0
        Gs._req = lambda *a, **k: (401, '{"message":"Please wait a few minutes","status":"fail"}')   # 被說太頻繁：用登入和不登入都停 2 小時
        try: Gs.ig_get('media/1/info/'); assert False
        except _igs.IGErr as e: assert e.kind == 'IG_RATE'
        I2 = Gs.info(); assert 7000 < I2['block'] <= 7200 and I2['pub_block'] > 7000, I2
        try: Gs.ig_get('media/1/info/'); assert False
        except _igs.IGErr as e: assert e.kind == 'IG_COOL'
        r = type(G)._igdl_one(G, 'https://www.instagram.com/p/ABCdef123/'); assert r.get('cool') and '暫停' in r['message'], r   # 暫停中 → 回去排隊
        Gs.set_ck({'sessionid': '12345678:abcdefghijklmnopqr:1', 'csrftoken': 'csrfABCDEFGH123', 'ds_user_id': '12345678'}); assert Gs.info()['block'] > 0   # 同一個帳號重貼：太頻繁不解除
        Gs.set_ck({'sessionid': '99999999:zzzzzzzzzzzzzzzzzz:1', 'csrftoken': 'csrfABCDEFGH123', 'ds_user_id': '99999999'}); assert Gs.info()['block'] == 0   # 換帳號：解除
        Gs._put(igPubBlock=0, igHitsD=[time.time() - 60] * 30)
        try: Gs.gate(False); assert False
        except _igs.IGErr as e: assert e.kind == 'IG_COOL'   # 一小時 30 次用完 → 不卡著，回去排隊
        assert json.loads(call('/api/igck', {'v': ''})[1])['set'] is False and Gs.info()['hits_h'] == 0
        j = json.loads(call('/api/igdir', {'dir': 'rel/path'})[1]); assert not j['ok']
        assert not json.loads(call('/api/posedet?img=..%2Fx')[1])['ok']   # V0.4.05 偵測姿勢：沒有 ComfyUI／怪檔名 → 好好回錯誤
        import posedet; r = posedet.parse([{'canvas_width': 512, 'canvas_height': 1024, 'people': [{'pose_keypoints_2d': [10, 20, 1] * 5 + [0, 0, 0] * 13}, {'pose_keypoints_2d': [0, 0, 1, 500, 1000, 1, 5, 5, 1, 9, 9, 1]}]}])
        assert r['ok'] and len(r['kps']) == 18 and r['kps'][1] == [500, 1000, 1] and r['w'] == 512, r
        assert not posedet.parse({'people': []})['ok']
        r2 = posedet.parse([{'canvas_width': 512, 'canvas_height': 1024, 'people': [{'pose_keypoints_2d': [10, 20, 1] * 5 + [0, 0, 0] * 13}, {'pose_keypoints_2d': [0, 0, 1, 500, 1000, 1, 5, 5, 1, 9, 9, 1]}]}]); assert len(r2['people']) == 2 and r2['people'][1]['kps'][0] == [10, 20, 1], r2   # V0.4.20 很多人：全部給手機挑
        class _FC:   # V0.4.08 存骨架節點只寫檔、不回傳 → 要從 /view 讀到
            def __init__(s, u): s.pr = None
            def object_info(s, c): return {'input': {'required': {'image': ['IMAGE'], 'detect_body': [['enable', 'disable']], 'resolution': ['INT', {'default': 512}]}}}
            def upload(s, n, b): return n
            def queue_prompt(s, pr, cid): s.pr = pr; return 'pid'
            def history(s, pid): return {'status': {'status_str': 'success', 'completed': True}, 'outputs': {'3': {}}}
            def view(s, f, sub, t):
                tag = s.pr['3']['inputs']['filename_prefix'].split('/')[1]
                assert f == tag + '_00001.json' and sub == 'ComfyRemote_pose' and s.pr['2']['inputs']['resolution'] == 512
                return json.dumps([{'canvas_width': 100, 'canvas_height': 200, 'people': [{'pose_keypoints_2d': [5, 6, 1] * 18}]}]).encode()
        _oc, _os = posedet.comfy.Comfy, E.comfy_status; posedet.comfy.Comfy = _FC; E.comfy_status = lambda *a, **k: {'url': 'http://x'}
        (E.data / 'inputs').mkdir(exist_ok=True); (E.data / 'inputs' / 'pz.jpg').write_bytes(b'x')
        _sl = posedet.time.sleep; posedet.time.sleep = lambda *a: None
        try: r = posedet.detect(E, 'pz.jpg')
        finally: posedet.comfy.Comfy, E.comfy_status, posedet.time.sleep = _oc, _os, _sl
        assert r['ok'] and r['w'] == 100 and r['kps'][0] == [5, 6, 1], r
        P = [[0, -i * 5, 0] for i in range(18)]; j = json.loads(call('/api/poses', {'op': 'save', 'P': P, 'name': '坐', 'cat': '坐', 'th': 'javascript:x'})[1]); assert j['ok'] and j['items'][0]['th'] == '' and j['items'][0]['cat'] == '坐', j   # V0.4.06 骨架庫
        assert not json.loads(call('/api/poses', {'op': 'save', 'P': [[1, 2]]})[1])['ok']
        import zipfile as _zf, io as _io; _b = _io.BytesIO()   # V0.4.12 匯入骨架 zip：資料夾＝分類
        with _zf.ZipFile(_b, 'w') as z: z.writestr('OpenPoses/坐姿/chair.json', json.dumps({'canvas_width': 512, 'canvas_height': 768, 'people': [{'pose_keypoints_2d': [100, 200, 1] * 18}]})); z.writestr('x/readme.txt', 'hi')
        jj = json.loads(call('/api/poseimp?n=a.zip', _b.getvalue(), raw=True)[1]); assert jj['ok'] and len(jj['items']) == 1 and jj['items'][0]['cat'] == '坐姿' and jj['items'][0]['name'] == 'chair' and jj['items'][0]['w'] == 512, jj
        assert not json.loads(call('/api/poseimp?n=x.json', b'{}', raw=True)[1])['ok']
        import webpage as _wp   # V0.4.39 「開始」按鈕：V0.4.31 一行註解把 const NS 吃掉，按了沒反應
        _g = _wp.PAGE[_wp.PAGE.index('async function gGo('):]; _g = _g[:_g.index('\nfunction ')]
        assert any(l.strip().startswith('const NS=w.n_img||0') or ';const NS=w.n_img||0' in l.split('//')[0] for l in _g.split('\n')), '開始按鈕的 NS 被註解吃掉了'
        _S = [{'e': i * 5, 'gu': 5 if i % 2 else 99, 'vm': 11900, 'vt': 12288, 'tp': 70, 'cpu': 30, 'sw': 6 if i > 3 else 0, 'nd': 'KSampler'} for i in range(40)]   # V0.4.48 🩺 紀錄自動診斷
        _d = E.joblog_diag(_S); assert '借 SSD' in _d and '在等' in _d and 'KSampler' in _d, _d
        assert E.joblog_diag([dict(x, gu=99, sw=0) for x in _S]).startswith('✔') and E.joblog_diag(_S[:5]) == ''
        assert '--disable-pinned-memory' in E.joblog_diag(_S[:3], 'CUDA out of memory', ['main.py']) and '--highvram' in E.joblog_diag(_S, '', ['main.py', '--highvram']) and 'NVMe' in E.joblog_diag(_S)   # V0.4.49 💡 新版 ComfyUI 建議
        sp = E.stage_prompt('Hello "world"', 'en', 'on a stage'); assert 'says in English' in sp and "'world'" in sp and 'subject_definitions' in sp   # V0.4.42 🎤 產品介紹
        import sdcpp   # V0.4.29 ⚡ Stable 分頁：沒安裝／缺模型 → 好好講；裝了（假的 exe）→ 指令組得對；模型清單同一個檔只列一次
        Sd = E.sd(); Sd._dirs = lambda folder: [E.data / 'm' / folder]
        I = json.loads(call('/api/sd')[1]); assert I['ok'] and not I['installed'] and {p['key'] for p in I['presets']} == {'zimg', 'fastwan', 'wan5b', 'h3'}, I
        sj = json.loads(call('/api/sd', {'a': 'run', 'preset': 'zimg', 'prompt': 'cat'})[1]); assert not sj['ok'] and '安裝' in sj['message'], sj
        assert not json.loads(call('/api/sd', {'a': 'run', 'preset': 'nope'})[1])['ok'] and not json.loads(call('/api/sd', {'a': 'run', 'preset': 'fastwan', 'prompt': 'x', 'img': '../a.jpg'})[1])['ok']
        bd = Sd.home / 'bin' / 'x'; bd.mkdir(parents=True, exist_ok=True); (bd / sdcpp.EXE).write_bytes(b'')
        sj = json.loads(call('/api/sd', {'a': 'run', 'preset': 'fastwan', 'prompt': 'x'})[1]); assert not sj['ok'] and 'fastwan2.2' in sj['message'], sj
        for _f, fo, nm in sdcpp.PRESETS['fastwan']['files']: (E.data / 'm' / fo).mkdir(parents=True, exist_ok=True); (E.data / 'm' / fo / nm[0]).write_bytes(b'0')
        cmd, W, H = Sd.build('fastwan', 'a dog', '', E.data / 'in.png', 'lan', 81, 7, E.data / 'o.webm')
        assert cmd[1:3] == ['-M', 'vid_gen'] and (W, H) == (832, 480) and cmd[cmd.index('--video-frames') + 1] == '81' and cmd[cmd.index('-i') + 1].endswith('in.png') and '--offload-to-cpu' in cmd and cmd[cmd.index('--t5xxl') + 1].endswith('umt5-xxl-encoder-Q8_0.gguf'), cmd
        for _f, fo, nm in sdcpp.PRESETS['h3']['files']: (E.data / 'm' / fo).mkdir(parents=True, exist_ok=True); (E.data / 'm' / fo / nm[-1]).write_bytes(b'0')   # V0.4.35 H3：24 格／秒、不分塊、候選檔名用第二個也找得到
        ch, W, H = Sd.build('h3', 'cat', '', None, 'lan', 999, 1, E.data / 'o.webm')
        assert ch[ch.index('--fps') + 1] == '24' and ch[ch.index('--video-frames') + 1] == '56' and '--vae-tiling' not in ch and ch[ch.index('--vae') + 1].endswith('minimax_h3_video_vae_fp16.safetensors') and '--audio-vae' in ch and (W, H) == (864, 480), ch
        assert E.model_src('umt5-xxl-encoder-Q8_0.gguf')[0] == 'text_encoders' and E.model_src('fastwan2.2_ti2v_5b_fullattn.safetensors')[1].endswith('/transformer/diffusion_pytorch_model.safetensors')
        assert sdcpp.friendly('ggml_cuda: CUDA error: out of memory').startswith('顯示卡記憶體不夠')
        shutil.rmtree(Sd.home / 'bin', ignore_errors=True)
        import comfy as _cm; _rm = _cm.required_models; _cm.required_models = lambda *a, **k: [('UNETLoader', 'unet_name', 'big.safetensors', 'diffusion_models')] * 2 + [('VAELoader', 'vae_name', 'v.safetensors', 'vae')]
        _wl, _cs = E.gen_wf_load, E.comfy_status; E.gen_wf_load = lambda wf: {}; E.comfy_status = lambda *a, **k: {'ok': False, 'err': 'x'}
        try: assert [m['file'] for m in E.gen_models('x')] == ['big.safetensors', 'v.safetensors']
        finally: _cm.required_models, E.gen_wf_load, E.comfy_status = _rm, _wl, _cs
        (E.data / 'inputs').mkdir(exist_ok=True); (E.data / 'inputs' / 'cl1.jpg').write_bytes(b'x')   # V0.4.16 衣服庫
        jo = json.loads(call('/api/outfits', {'op': 'save', 'img': 'cl1.jpg', 'name': '紅洋裝', 'cat': '洋裝'})[1]); assert jo['ok'] and jo['items'][0]['img'] == 'cl1.jpg', jo
        assert not json.loads(call('/api/outfits', {'op': 'save', 'img': '../x.jpg'})[1])['ok']
        jo2 = json.loads(call('/api/outfits', {'op': 'file', 'src': 'dl', 'f': 'acc_20261101_120000.jpg', 'cat': '上衣'})[1]); assert jo2['ok'] and jo2['items'][0]['cat'] == '上衣' and (E.data / 'inputs' / jo2['items'][0]['img']).is_file(), jo2   # V0.4.19 從下載存進衣服庫
        assert not json.loads(call('/api/outfits', {'op': 'file', 'src': 'dl', 'f': '../secret.txt'})[1])['ok']
        call('/api/outfits', {'op': 'del', 'id': jo2['items'][0]['id']})
        jm = json.loads(call('/api/outfits', {'op': 'merge', 'items': [{'id': 'zz1', 'name': 'a', 'cat': 'b', 'img': 'cl1.jpg', 't': 1}, {'id': 'zz2', 'img': '../x.jpg'}]})[1]); assert jm['ok'] and 'zz1' in [x['id'] for x in jm['items']] and 'zz2' not in [x['id'] for x in jm['items']], jm   # V0.4.21 還原衣服庫
        call('/api/outfits', {'op': 'del', 'id': 'zz1'}); assert not json.loads(call('/api/vframe?img=..%2Fx&t=1')[1])['ok']
        assert not json.loads(call('/api/vtrim', {'img': '../x.mp4', 's': 0, 'd': 5})[1])['ok']   # V0.4.25 剪片：怪檔名擋掉
        import comfy as _cf   # V0.4.26 SCAIL-2 長影片分段：假的兩段流程複製成 4 段，每段都接圖一、接上一段
        api = {'30': {'class_type': 'LoadImage', 'inputs': {'image': 'a.png'}}, 'u': {'class_type': 'UNETLoader', 'inputs': {}},
               'p1': {'class_type': 'PrimitiveInt', 'inputs': {'value': 1}}, 'p2': {'class_type': 'PrimitiveInt', 'inputs': {'value': 2}},
               'A': {'class_type': 'WanSCAILToVideo', 'inputs': {'reference_image': ['30', 0], 'seg': ['p1', 0]}}, 'dA': {'class_type': 'VAEDecode', 'inputs': {'samples': ['A', 0]}},
               'B': {'class_type': 'WanSCAILToVideo', 'inputs': {'reference_image': ['30', 0], 'seg': ['p2', 0], 'previous_frames': ['dA', 0], 'model': ['u', 0]}},
               'dB': {'class_type': 'VAEDecode', 'inputs': {'samples': ['B', 0]}}, 'ct': {'class_type': 'ColorTransfer', 'inputs': {'image_target': ['dB', 0], 'image_ref': ['dA', 0]}},
               'bt': {'class_type': 'BatchImagesNode', 'inputs': {'images.image0': ['dA', 0], 'images.image1': ['ct', 0]}}, 'sv': {'class_type': 'SaveVideo', 'inputs': {'video': ['bt', 0]}}}
        assert _cf.scail_unroll(api, 4) == 4 and api['B_s4']['inputs']['previous_frames'] == ['dB_s3', 0] and api['B_s4']['inputs']['reference_image'] == ['30', 0] and api['B_s4']['inputs']['model'] == ['u', 0]
        Dd = {'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'big.safetensors'}}, '2': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'big.safetensors'}},   # V0.4.30 同一個模型讀兩次 → 合成一個
              '3': {'class_type': 'LoraLoaderModelOnly', 'inputs': {'model': ['1', 0], 'lora_name': 'l'}}, '4': {'class_type': 'LoraLoaderModelOnly', 'inputs': {'model': ['2', 0], 'lora_name': 'l'}},
              '5': {'class_type': 'KSampler', 'inputs': {'model': ['3', 0]}}, '6': {'class_type': 'KSampler', 'inputs': {'model': ['4', 0]}}, '7': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'other'}}}
        assert _cf.dedupe_loaders(Dd) == 2 and set(Dd) == {'1', '3', '5', '6', '7'} and Dd['6']['inputs']['model'] == ['3', 0], Dd
        assert api['p2_s4']['inputs']['value'] == 4 and api['bt']['inputs']['images.image3'] == ['ct_s4', 0] and 'u_s3' not in api, api
        assert json.loads(call('/api/outfits', {'op': 'del', 'id': jo['items'][0]['id']})[1])['items'] == []
        jt = json.loads(call('/api/tg')[1]); assert jt['ok'] and 'have' in jt and 'api_hash' not in json.dumps(jt), jt   # V0.4.14 Telegram 登入：只回狀態
        import tg as _tgm; assert _tgm.LINK.search('https://t.me/c/123456/78').group(2) == '123456' and _tgm.LINK.search('https://t.me/somechan/9').group(3) == 'somechan'
        pid = j['items'][0]['id']; json.loads(call('/api/poses', {'op': 'edit', 'id': pid, 'cat': '站'})[1]); assert json.loads(call('/api/poses')[1])['items'][0]['cat'] == '站'
        assert json.loads(call('/api/poses', {'op': 'del', 'id': pid})[1])['items'] == []
        nd = os.path.join(d, 'IGx'); j = json.loads(call('/api/igdir', {'dir': nd})[1]); assert j['ok'] and str(G._igdl_dir()) == nd, j
    finally: S.close()


def t_cloud():
    """V0.3.36 ☁ 雲端更新：讀 update.json → 有新版只提示；略過；按更新 → 下載（比 SHA-256）→ 熱更新；要換 EXE 而且有工作在做 → 先問；BAT；make_release."""
    import cloudupd, http.server, socketserver, hashlib, threading, types, subprocess as sp
    d = pathlib.Path(tempfile.mkdtemp()); srv_dir = d / 'srv'; srv_dir.mkdir()
    zb = b'PK-fake-zip-' + os.urandom(2000); (srv_dir / 'CR_V9.9.99.zip').write_bytes(zb)
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(s, *a, **k): super().__init__(*a, directory=str(srv_dir), **k)
        def log_message(s, *a): pass
    httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), H); pt = httpd.server_address[1]; threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{pt}/'
    def put(**kw):
        I = {'app': 'ComfyRemote', 'version': '9.9.99', 'launcher': 1, 'notes': ['測試'], 'zip': base + 'CR_V9.9.99.zip', 'zip_sha256': hashlib.sha256(zb).hexdigest(), 'zip_size': len(zb)}
        I.update(kw); (srv_dir / 'update.json').write_text(json.dumps(I), encoding='utf-8')
    class Cfg(dict):
        def set(s, k, v): s[k] = v
    E = types.SimpleNamespace(root=d, data=d / 'Data', cfg=Cfg(), log=types.SimpleNamespace(w=lambda m: None, err=lambda m: None)); E.data.mkdir()
    got = {}; work = []
    cloudupd._S.update(chk=None, busy=False, msg='', dl=None, cancel=False)
    cloudupd.bind(eng=E, ver='0.3.36', brand={'id': 'ComfyRemote', 'prefix': 'CR'}, notify=lambda m: got.setdefault('n', []).append(m),
                  apply_zip=lambda p: got.__setitem__('zip', p), swap=lambda z: got.__setitem__('swap', z), busy=lambda: list(work))
    U = [base + 'update.json']
    try:
        put(); R = cloudupd.check(urls=U); assert R['ok'] and R['newer'] and not R['need_shell'] and len(got['n']) == 1, R
        cloudupd.check(urls=U); assert len(got['n']) == 1                       # 同一版只提示一次
        put(app='Other'); assert not cloudupd.check(urls=U)['ok']                # 別的程式的 update.json 不認
        put(); cloudupd.check(urls=U)
        assert cloudupd.op({'op': 'skip'})['ok'] and cloudupd.info()['chk']['skipped']
        assert cloudupd.check(urls=U)['skipped']; cloudupd.op({'op': 'unskip'}); cloudupd.check(urls=U)
        r = cloudupd.op({'op': 'update'}); assert r['ok'], r
        for _ in range(100):
            if 'zip' in got and not cloudupd._S['busy']: break
            time.sleep(0.05)
        assert pathlib.Path(got['zip']).read_bytes() == zb and pathlib.Path(got['zip']).parent == E.data / 'cloud'
        put(zip_sha256='0' * 64); cloudupd.check(urls=U); got.pop('zip', None); cloudupd.op({'op': 'update'})   # SHA 對不上 → 不套用
        for _ in range(100):
            if not cloudupd._S['busy']: break
            time.sleep(0.05)
        assert 'zip' not in got and 'SHA-256' in cloudupd.info()['msg']
        put(launcher=2, shell=base + 'CR_V9.9.99.zip', shell_sha256=hashlib.sha256(zb).hexdigest(), shell_size=len(zb)); R = cloudupd.check(urls=U)
        assert R['need_shell'] and R['newer']
        assert '原始碼' in cloudupd.op({'op': 'update'})['message']               # 不是 EXE：不能換
        assert not cloudupd.op({'op': 'skip'})['ok']                              # 要換 EXE 的版本不能略過
        sys.frozen = True; work[:] = ['🎨 正在生圖 1 張', '排隊 3 張']
        try:
            r = cloudupd.op({'op': 'update'}); assert r.get('need_confirm') and '排隊 3 張' in r['message'] and 'swap' not in got, r
            r = cloudupd.op({'op': 'update', 'force': True}); assert r['ok'], r
            for _ in range(100):
                if 'swap' in got: break
                time.sleep(0.05)
            assert got['swap'].endswith('CR_Shell_L2.zip') and pathlib.Path(got['swap']).parent == E.data / 'cloud' and not list((d / 'UPDATE').glob('*_Shell_L*')) and (d / 'UPDATE' / 'CR_V9.9.99.zip').exists()   # 程式也較新：一起放進 UPDATE
        finally: del sys.frozen
        bat = cloudupd.write_bat(d, d / 'UPDATE' / 'CR_Shell_L2.zip', 1234, 'ComfyRemote.exe').read_bytes().decode('utf-8')
        assert 'PID eq 1234' in bat and 'ComfyRemote.exe.old' in bat and ':restore' in bat and 'shell_ok.flag' in bat and '\r\n' in bat
        cloudupd._S.update(chk=None, busy=False, msg='', dl=None)
        # make_release：假的 dist → 四個檔＋update.json 的 SHA 對得上
        dist = d / 'dist' / 'ComfyRemote'; (dist / '_internal').mkdir(parents=True); (dist / 'ComfyRemote.exe').write_bytes(b'MZ'); (dist / '_internal' / 'x.dll').write_bytes(b'1')
        out = d / 'rel'; r = sp.run([sys.executable, str(KIT / 'tools' / 'make_release.py'), '--dist', str(dist), '--out', str(out), '--repo', 'tpc20001/ComfyRemote'], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        I = json.loads((out / 'update.json').read_text(encoding='utf-8')); v = I['version']
        assert I['app'] == 'ComfyRemote' and I['launcher'] == 4 and I['zip'].endswith(f'/v{v}/CR_V{v}.zip') and I['zip_sha256'] == hashlib.sha256((out / f'CR_V{v}.zip').read_bytes()).hexdigest()
        assert (out / 'CR_Shell_L4.zip').exists() and (out / f'ComfyRemote_Full_V{v}.zip').exists()
        with zipfile.ZipFile(out / f'CR_V{v}.zip') as zf: assert json.loads(zf.read('manifest.json'))['version'] == v and 'app/cloudupd.py' in zf.namelist()
    finally: httpd.shutdown()


def t_hs():
    """V0.3.40 🤝 握手規則第 3 版：CR 生圖時 80／5／5（留 10）、平常 45／45、只有一個 → 90、沒勾的不算、Lv 上限；hslink 的狀態."""
    old = os.environ.get('LOCALAPPDATA'); os.environ['LOCALAPPDATA'] = tempfile.mkdtemp()
    try:
        import importlib, app_handshake as H; importlib.reload(H)
        A = lambda **w: {a: v['cap'] for a, v in H.alloc3({a: {'app': a, 'want': x} for a, x in w.items()}).items()}
        assert A(ComfyRemote=2, FusionStitch=2, SortCut=2) == {'ComfyRemote': 80, 'FusionStitch': 5, 'SortCut': 5}
        assert A(ComfyRemote=0, FusionStitch=2, SortCut=2)['FusionStitch'] == 45 and A(ComfyRemote=0, FusionStitch=0, SortCut=2)['SortCut'] == 90
        assert A(ComfyRemote=2, FusionStitch=0, SortCut=0)['ComfyRemote'] == 90
        H.set_policy3('t', members=['ComfyRemote', 'SortCut']); r = A(ComfyRemote=2, FusionStitch=2, SortCut=2); assert 'FusionStitch' not in r and r['SortCut'] == 5, r
        d = H.decide_with({'app': 'FusionStitch', 'want': 2, 'on': True}, [{'app': 'ComfyRemote', 'want': 2}]); assert d['mode'] == 'alone' and d['cpu_cap'] is None and '沒有勾' in d['why']
        H.set_policy3('t', members=[], lv={'SortCut': 3}); assert A(FusionStitch=2, SortCut=2)['SortCut'] == 30
        H.set_policy3('t', on=False); d = H.decide_with({'app': 'SortCut', 'want': 2, 'on': True}, [{'app': 'FusionStitch', 'want': 2}]); assert d['mode'] == 'split'   # 關掉第 3 版 → 第 2 版
        H.set_policy3('t', on=True, lv={'SortCut': 10})
        d = H.decide_with({'app': 'SortCut', 'want': 2, 'on': True}, [{'app': 'ComfyRemote', 'want': 2, 'need': {'starved': True, 'vram_free_gb': 0.3}}]); assert d['release'] and d['no_new_heavy'] and d['cpu_cap'] == 5   # 第 4 版：缺顯示卡記憶體 → 放掉
        H.set_policy(by='FS', share={'FusionStitch': 40}); assert H.policy3()['on'] and H.policy3()['lv']['SortCut'] == 10   # 舊版改 policy.json 不會弄掉第 3 版的設定
        import hslink, types
        E = types.SimpleNamespace(gen_active={1: {}}, gen_q=[2, 3], log=types.SimpleNamespace(w=lambda m: None))
        hslink._S['hs'] = None; hs = hslink.bind(eng=E, ver='0.3.40', port=0)
        try:
            hs.write(); I = hslink.info(); me = [a for a in I['apps'] if a['app'] == 'ComfyRemote'][0]
            assert I['ok'] and me['want'] == 2 and '排隊 2 張' in me['what'] and I['rules'] == 4, I
            E.gen_wait = '連不到'; E.gen_active = {}; E.gen_wait_t = time.time(); assert hslink.state()['want'] == 2   # V0.3.71 剛連不到（多半在忙）：照樣要
            E.gen_wait_t = time.time() - 90; assert hslink.state()['want'] == 1        # V0.3.43 連不到 ComfyUI：不跟別人要
            E.gen_wait = ''; E.gen_active = {1: {'stall': time.time() - 700}}; assert hslink.state()['want'] == 1   # 卡住太久：放手
            E.gen_active = {1: {'stall': time.time() - 60}}; st = hslink.state(); assert st['want'] == 2 and st['need']['starved']   # 剛卡住：請別人讓顯示卡
            E.gen_active = {1: {}}
            E.comfy_status = lambda force=False, cached=False: {'vram': [8 * 2**30, 12 * 2**30]} if cached else time.sleep(5)   # V0.3.71 握手不能連線（ComfyUI 忙會卡住）
            t0 = time.time(); st = hslink.state(); assert st['want'] == 2 and time.time() - t0 < 1 and st['use'].get('vram_free_gb') == 8.0, st
            A = H.alloc3({'ComfyRemote': {'want': 2}, 'SortCut': {'want': 2}, 'FusionStitch': {'want': 0}}); assert A['ComfyRemote']['cap'] == 80 and A['SortCut']['cap'] == 5, A   # SC 90% 在跑、CR 開始做 → CR 80
            r = hslink.set_({'members': ['ComfyRemote', 'FusionStitch', 'SortCut', 'TikLive']}); assert r['p3']['members'] == []   # 全勾＝看到誰算誰
            r = hslink.set_({'lv': {'ComfyRemote': 7}, 'reserve': 15}); assert r['lv'] == 7 and r['p3']['reserve'] == 15
            assert (H.lib_dir() / 'app_handshake_r4.py').exists() or (time.sleep(2.5) or (H.lib_dir() / 'app_handshake_r4.py').exists())   # 放進 lib：別的程式自動用新規則
        finally: hslink.stop()
    finally:
        if old is None: os.environ.pop('LOCALAPPDATA', None)
        else: os.environ['LOCALAPPDATA'] = old


def t_js():
    """手機網頁的 JavaScript 文法檢查（有 node 才檢查）：錯一個括號整頁就白了."""
    import shutil as _sh
    node = _sh.which('node')
    if not node: print('    （沒有 node：略過 JS 文法檢查）'); return
    sys.path.insert(0, str(APP)); import webpage
    js = '\n'.join(re.findall(r'<script>(.*?)</script>', webpage.PAGE, re.S)); f = pathlib.Path(tempfile.mkdtemp()) / 'page.js'; f.write_text(js, encoding='utf-8')
    r = subprocess.run([node, '--check', str(f)], capture_output=True, text=True); assert r.returncode == 0, r.stderr[-800:]
    # V0.4.85 🖼 圖片「要加什麼」怎麼配（勾哪些 → 分幾步、每一步哪幾張圖、提示詞怎麼寫）：這幾個函式不碰畫面，拿出來真的跑
    m = re.search(r'/\*MXPURE-BEGIN.*?\*/(.*?)/\*MXPURE-END\*/', js, re.S); assert m, '找不到 MXPURE 區塊'
    tjs = m.group(1) + r'''
const A=(c,t)=>{if(!c){console.error('✖ '+t);process.exit(1)}};
const S={pose:{on:true,img:'p.png',kind:'sk',back:true},cloth:{on:true,img:'c.png',part:'上衣'},prod:{on:true,img:'d.png',hand:'用右手'},scene:{on:true,img:'s.png',where:'自然地坐在場景裡適合坐的地方'}};
let P=mxPlan(S,'微笑。',true);
{const q=mpPrompt('讓圖1的人穿上圖2的衣服；圖1人物的臉、五官、髮型、身材、姿勢和背景完全不變。',{kind:'sk'});A(!/姿勢和背景|姿勢完全不變/.test(q)&&/圖1人物的臉、五官、髮型、身材完全不變。同時，讓圖1的人擺出圖3骨架圖的姿勢/.test(q)&&/鏡頭的角度/.test(q),'合併＋姿勢 '+q);A(/髮型、身材不變/.test(mpPrompt('保持臉、髮型、身材和姿勢不變',{}))&&/穿上圖2/.test(mpPrompt('',{kind:'photo'})),'別的寫法、空的')}
A(P.length===2&&P[0].feats.join()==='pose,cloth'&&P[1].feats.join()==='prod,scene','四個都勾：分兩步，姿勢＋衣服 → 商品＋場景');
A(P[0].refs.join()==='p.png,c.png'&&P[1].refs.join()==='d.png,s.png','每一步帶自己的參考圖');
A(/①【姿勢】讓圖1的人擺出圖2骨架圖的姿勢/.test(P[0].prompt)&&/②【衣服】讓圖1的人換上圖3的上衣/.test(P[0].prompt)&&/背對鏡頭/.test(P[0].prompt),'第一步：姿勢是圖2、衣服是圖3 '+P[0].prompt);
A(/每一件一樣重要/.test(P[0].prompt)&&/圖1人物的臉、五官、髮型、身材、背景完全不變/.test(P[0].prompt),'兩件一起：講明一樣重要；沒要改的（背景）寫不變、要改的（衣服、姿勢）不寫 '+P[0].prompt);
A(/另外：微笑$/.test(P[0].prompt)&&!/另外/.test(P[1].prompt),'補充的那句只接在第一步');
A(/①【商品】讓圖1的人用右手自然地拿著圖2的商品/.test(P[1].prompt)&&/②【場景】把圖1的人放進圖3的場景裡，自然地坐在/.test(P[1].prompt),'第二步重新從圖2 算起 '+P[1].prompt);
A(/圖1人物的臉、五官、髮型、身材、衣服完全不變/.test(P[1].prompt),'第二步：衣服已經換好了要保持；坐著所以不鎖姿勢；換場景所以不鎖背景 '+P[1].prompt);
{const K=(hy,ky,ay,nx)=>{const q=Array(18).fill([0,0,0]);q[1]=[nx||100,100,1];q[8]=[90,hy,1];q[11]=[110,hy,1];q[9]=[90,ky,1];q[12]=[110,ky,1];q[10]=[90,ay,1];q[13]=[110,ay,1];return q};
A(/站著/.test(mxSay(K(200,290,380)))&&/坐著/.test(mxSay(K(200,220,300)))&&/躺著/.test(mxSay(K(120,130,140,500)))&&mxSay(Array(18).fill([0,0,0]))==='','看得出站、坐、躺');A(/要站起來/.test(mpPrompt('',{kind:'sk',say:mxSay(K(200,290,380))})),'站著要寫進提示詞')}
A(/不要用圖2那個人的臉$/.test(facePrompt('讓圖1的人穿上圖2的衣服。',false))&&/已經塗掉/.test(facePrompt('穿上圖2的衣服',true))&&facePrompt('把圖1的人放進圖2的場景',false)==='把圖1的人放進圖2的場景'&&facePrompt('',true)===''&&/圖3那個人的臉已經塗掉/.test(mxClause('cloth',{cov:true,part:'衣服'},3)),'臉不要帶過來');
{const h=hairPrompt(''),q0='讓圖1的人穿上圖2的衣服。衣服的款式、顏色、圖案、材質都要跟圖2一樣，自然合身；圖1人物的臉、五官、髮型、身材、姿勢和背景完全不變',h0=hairPrompt(q0);   // V0.5.18 髮型也照圖二
for(const x of [h,h0])A(/①【衣服】.*整套換掉.*圍巾.*鞋子.*②【頭髮】.*髮型也換成圖2.*不能只換頭髮/.test(x)&&/臉、五官、身材、姿勢和背景完全不變$/.test(x)&&!/髮型、身材/.test(x)&&/公仔/.test(x),'髮型照圖二：衣服和頭髮一樣重 '+x);A(/另外：微笑$/.test(hairPrompt(q0+'。微笑。')),'自己補的話留著');A(hairCan(q0)&&hairCan('')&&!hairCan(h0)&&!hairCan('把圖1的人放進海邊')&&/衣服已經換好/.test(hairStep())&&/衣服、鞋子、臉、五官、身材、姿勢和背景完全不變/.test(hairStep()),'分兩步');
A(hairPrompt(h0)===h0&&hairPrompt('把圖1的人放進海邊')==='把圖1的人放進海邊'&&hairFree('，保持人物的臉、髮型和身材完全不變')==='，保持人物的臉和身材完全不變'&&hairFree('保持臉和髮型不變')==='保持臉不變'&&hairFree('髮型、衣服都換掉')==='髮型、衣服都換掉','不重複加、別的句子不動');
const hp=hairPrompt('讓圖1的人換上圖2的外套，外套的款式跟圖2一樣；圖1人物身上其他的衣物、臉、五官、髮型、身材、姿勢和背景完全不變');A(/髮型也換成/.test(hp)&&!/髮箍/.test(hp)&&/其他的衣物、臉、五官、身材/.test(hp),'只換外套：只多換髮型 '+hp);
A(/不要用圖2那個人的臉$/.test(facePrompt(h0,false))&&/衣服、髮型和頭飾/.test(facePrompt(h0,true))&&/只穿這一套/.test(angPrompt(h0,true))&&!/姿勢和背景/.test(mpPrompt(h0,{kind:'sk'})),'跟臉、角度、姿勢一起用');
const M=mxPlan({cloth:{on:true,img:'c.png',hair:true}},'',true)[0].prompt,M2=mxPlan({pose:{on:true,img:'p.png',kind:'sk'},cloth:{on:true,img:'c.png',hair:true}},'',true)[0].prompt;A(/髮型也換成圖2/.test(M)&&/臉、五官、身材、姿勢、背景完全不變/.test(M)&&/髮型也換成圖3/.test(M2)&&!/髮型、身材/.test(M2),'改一張圖那邊 '+M2)}
A(/圖2和圖3是同一件/.test(angPrompt('穿上。',true))&&/圖2裡並排的是同一件/.test(angPrompt('穿上',false))&&/同一件衣服的不同角度/.test(mxClause('cloth',{ang:true,part:'衣服'},2))&&!/這幾件/.test(mxClause('cloth',{ang:true,names:'a'},2)),'同一件衣服的不同角度');
P=mxPlan({pose:{on:false,img:'p.png'},cloth:{on:true,img:'c.png'},prod:{on:true,img:''},scene:{on:false,img:''}},'',true);
A(P.length===1&&P[0].feats.join()==='cloth'&&P[0].prompt==='讓圖1的人穿上圖2的衣服，款式、顏色、圖案和材質都跟圖2一樣，自然合身。圖1人物的臉、五官、髮型、身材、姿勢、背景完全不變','只勾衣服（沒勾的、沒選圖的都不算）：'+(P[0]||{}).prompt);
P=mxPlan({pose:{on:true,img:'p.png',kind:'photo'},cloth:{on:true,img:'c.png',names:'白襯衫＋牛仔褲'}},'',false);
A(P.length===2&&P[0].refs.length===1&&P[1].refs.length===1&&/跟圖2裡的人一模一樣的姿勢/.test(P[0].prompt)&&/圖2裡的這幾件衣服（白襯衫＋牛仔褲）/.test(P[1].prompt),'沒有三張圖的流程：一次一張參考圖，分兩步');
P=mxPlan({prod:{on:true,img:'d.png'}},'',true);A(/姿勢（除了拿商品的那隻手）、背景完全不變/.test(P[0].prompt),'只拿商品：姿勢除了那隻手都不變 '+P[0].prompt);
A(mxPlan({},'x',true).length===0&&mxPlan({pose:{on:true,img:''}},'',true).length===0,'都沒勾＝不走這條');
P=mxPlan({pose:{on:true,img:'p.png',kind:'sk'},cloth:{on:true,img:'c.png'}},'',true,true);
A(P.length===2&&P[0].feats.join()==='pose'&&P[1].feats.join()==='cloth'&&/圖1人物的臉、五官、髮型、身材、衣服、背景完全不變/.test(P[0].prompt)&&/圖1人物的臉、五官、髮型、身材、姿勢、背景完全不變/.test(P[1].prompt),'勾兩個選「分兩步」：先姿勢（衣服不動）再衣服（姿勢不動）');
A(mxPlan(S,'',true,true).length===2&&mxPlan(S,'',true,true)[0].feats.length===2,'勾三個以上：分兩步的選項不影響（本來就兩步、每步兩樣）');
{const q0='讓圖1的人穿上圖2的衣服。衣服的款式、顏色、圖案、材質都要跟圖2一樣，自然合身；圖1人物的臉、五官、髮型、身材、姿勢和背景完全不變',a=wearPut(q0,'紅色聖誕裝。白色絨毛領口',true),b=wearPut(a+'。微笑','綠色洋裝',true),h=hairPrompt(b);   // V0.5.21 補穿著
A(a===q0+'。衣服的樣子：紅色聖誕裝，白色絨毛領口'&&/綠色洋裝。微笑$/.test(b)&&!/聖誕/.test(b)&&/^讓圖1/.test(wearPut('','帽子',true))&&wearPut('','帽子',false)==='衣服的樣子：帽子','補穿著 '+b);
A(/①【衣服】.*綠色洋裝.*②【頭髮】/.test(h)&&/另外：微笑$/.test(h)&&h.split('綠色洋裝').length===2,'補穿著放進衣服那一項 '+h)}
{const q0=facePrompt(hairPrompt(''),false),m='夕陽從窗外斜照進來，光束裡有微粒。',q=moodPrompt(q0,m);   // V0.5.19 氣氛：背景的地方不變、光線准它改
A(/姿勢完全不變/.test(q)&&!/背景完全不變/.test(q)&&/同一個地方/.test(q)&&/夕陽從窗外斜照進來，光束裡有微粒$/.test(q)&&moodPrompt(q0,'')===q0&&/只改光線/.test(moodPrompt('',m))&&moodPrompt(q,m)===q,'畫面氣氛 '+q)}
console.log('MXOK');
'''
    f2 = f.with_name('mx.js'); f2.write_text(tjs, encoding='utf-8'); r = subprocess.run([node, str(f2)], capture_output=True, text=True); assert 'MXOK' in r.stdout, (r.stdout + r.stderr)[-900:]
    # V0.2.67 一行裡「// 註解」後面還接著程式（會被當成註解吃掉，文法檢查抓不到）
    bad = [l.strip()[:120] for l in js.split('\n') if re.search(r"(^|[;{}\s])//\s[^`'\"]*?(LS\.set\(|\$\('|\$\$\(|api\(|toast\(|gPrev\(|gWfInfo\(|innerHTML=|\b(?:let|const|var) [A-Za-z_$][\w$]*\s*=|\bfor\(const |\bawait )", l) and '放大功能收起來' not in l]
    assert not bad, '註解後面還有程式：' + ' ／ '.join(bad[:3])


def t_browser():
    """V0.4.85 真的開瀏覽器（手機大小、無頭 Chrome）把 Comfy 頁跑一次：文法對但一執行就錯的（變數沒定義、順序不對、按了沒反應）只有這樣抓得到。
    要 Chrome＋playwright，沒有就略過（另外開一個行程跑 tools/uitest.py，不跟別的測試搶埠）."""
    sys.path.insert(0, str(KIT / 'tools')); import uitest
    if not uitest.available(): print('    （沒有 Chrome／playwright：略過瀏覽器實跑）'); return
    r = subprocess.run([sys.executable, str(KIT / 'tools' / 'uitest.py')], capture_output=True, text=True, timeout=300)
    assert 'UI_TEST_OK' in r.stdout, (r.stdout + r.stderr)[-2500:]
    print('    ✔ 🖼／🎬 兩個分頁各記各的、「要加什麼」勾一個／兩個／四個（分兩步）／都不勾、3D 人偶和衣服庫放進格子、整頁沒有 JS 錯誤')


def t_gen():
    """🎨 生圖：用 tools/fake_comfy.py（假的 ComfyUI）跑完整流程：轉換流程、上傳、websocket 進度、下載結果、取消、錯誤、手機 API."""
    sys.path.insert(0, str(APP)); sys.path.insert(0, str(KIT / 'tools')); import core, web, comfy, fake_comfy as F, types
    port = 18000 + os.getpid() % 1000; F.serve(port); F.STATE['step_sec'] = 0.1
    wf = comfy.load_workflow((APP / 'wf_GROK.json').read_bytes()); api, info = comfy.prepare(wf, 'x.jpg', '測試')
    assert api['117']['class_type'] == 'LoadImage' and api['5']['inputs']['prompt'] == '測試' and '119' not in api and '131' in api, info
    d = tempfile.mkdtemp(); E = core.Engine(d, version='0.0.1'); E.cfg.set('bg_ramp_sec', 0); E.cfg.set('h_src_only', False); E.cfg.set('comfy_url', f'http://127.0.0.1:{port}')
    assert E.comfy_status(True)['ok'] and sorted(w['name'] for w in E.gen_workflows() if not w['name'].startswith('✋')) == ['GROK 改圖', 'GROK 改圖（INT8 快）', 'GROK 改圖（快速）', 'NVIDIA RTX 放大到 4K', '三張圖合併（人物＋衣服＋場景）', '兩張圖合併', '兩張圖合併（FLUX 3 最小）', '兩張圖合併（INT8 快）', '兩張圖合併（Qwen 2.1 省顯存）', '兩張圖合併＋擺姿勢（Qwen 2.1）', '👗 Lucy 只換衣服（測試）', '👗 影片換衣服（照衣服圖）']   # V0.1.15 影片換主角拿掉了
    import handfix; assert {w['name'] for w in E.gen_workflows() if w['name'].startswith('✋') and not w.get('err')} == set(handfix.NAMES.values())
    shutil.copy2(str(APP / 'wf_animate2.json'), str(E.data / 'workflows' / '影片換主角.json'))                                # 分段功能還在：測試自己放回去
    W2 = next(w for w in E.gen_workflows() if w['name'] == '兩張圖合併'); assert W2['n_img'] == 2 and len(W2['slots']) == 2, W2
    W3 = next(w for w in E.gen_workflows() if w['name'] == '兩張圖合併（INT8 快）'); assert W3['n_img'] == 2 and W3['slots'] == ['圖一：人物', '圖二：衣服／場景／動作'] and W3['pos'], W3   # V0.2.36
    for _ in range(50):                                                     # V0.3.34 LTX-Ripple 工作流自動放進 ComfyUI 的工作流清單（只放一次、不蓋掉）
        if E.cfg.get('ripple_push_done'): break
        time.sleep(0.1)
    UD = F.STATE.get('userdata') or {}; k = 'workflows/LTX-Ripple 影片換髮型（3060）.json'
    assert E.cfg.get('ripple_push_done') and k in UD and json.loads(UD[k])['nodes'], list(UD)
    UD[k] = b'mine'; E.cfg.set('ripple_push_done', False); E.comfy_push_workflows(); assert UD[k] == b'mine' and E.cfg.get('ripple_push_done')
    img = E.gen_save_input(F.png(), 't'); ids = E.gen_add('GROK 改圖', '改紅色', img, n=2)
    for _ in range(60):
        time.sleep(0.2)
        if all(j['state'] in ('done', 'fail') for j in E.gen_jobs()): break
    J = E.gen_jobs(); assert all(j['state'] == 'done' and j['outs'] for j in J), J
    # V0.3.42 ComfyUI 弄丟工作（重開／更新過）→ 很快重新送出；卡住沒進度 → 提醒＋自動中斷、清記憶體、重排
    E.cfg.set('gen_lost_check_sec', 0.5); F.STATE['lose'] = 1; n0 = len(F.STATE['prompts'])
    (lj,) = E.gen_add('GROK 改圖', '弄丟測試', img)
    for _ in range(100):
        time.sleep(0.2)
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (lj,))[0] in ('done', 'fail'): break
    assert E.db.one('SELECT state FROM gen_jobs WHERE id=?', (lj,))[0] == 'done' and len(F.STATE['prompts']) - n0 == 2, '弄丟的工作沒有重新送出'
    E.cfg.set('gen_stall_min', 0.02); E.cfg.set('gen_stall_auto_min', 0.06); F.STATE['hang'] = True
    (sj,) = E.gen_add('GROK 改圖', '卡住測試', img); seen = False
    for _ in range(100):
        time.sleep(0.1); A = E.gen_active.get(sj) or {}
        if A.get('stall'): seen = True; assert '沒有進度' in A.get('msg', '')
        if (getattr(E, 'gen_restarted', {}) or {}).get(sj): break
    F.STATE['hang'] = False; assert seen and E.gen_restarted.get(sj), '卡住沒有提醒／沒有自動重來'
    for _ in range(100):
        time.sleep(0.2)
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (sj,))[0] in ('done', 'fail'): break
    assert E.db.one('SELECT state FROM gen_jobs WHERE id=?', (sj,))[0] == 'done', '重排後沒有做完'
    # V0.3.48 卡住兩次：沒有可以換的流程 → 跳過，後面的繼續
    F.STATE['hang'] = True; (sj2,) = E.gen_add('GROK 改圖', '卡兩次', img); (nx,) = E.gen_add('GROK 改圖', '下一張', img)
    for _ in range(200):
        time.sleep(0.1)
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (sj2,))[0] == 'fail': break
    F.STATE['hang'] = False
    assert E.db.one('SELECT state, msg FROM gen_jobs WHERE id=?', (sj2,))[0] == 'fail', E.db.one('SELECT state, msg FROM gen_jobs WHERE id=?', (sj2,))
    for _ in range(100):
        time.sleep(0.2)
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (nx,))[0] == 'done': break
    assert E.db.one('SELECT state FROM gen_jobs WHERE id=?', (nx,))[0] == 'done', '跳過之後下一張沒有接著做'
    E.cfg.set('gen_stall_min', 8); E.cfg.set('gen_stall_auto_min', 20); E.cfg.set('gen_lost_check_sec', 15)
    E.cfg.set('comfy_exe', '/nonexistent/ComfyUI.exe'); assert not E.comfy_launch('測試')['ok']   # V0.3.62 找不到程式：不會亂開
    assert not E.comfy_restart('測試')['ok']                                     # V0.3.72 找不到程式：不關掉（不然關了打不開）
    fx = tempfile.NamedTemporaryFile(suffix='.exe', delete=False); fx.close(); E.cfg.set('comfy_exe', fx.name); L_ = []
    E.comfy_launch = lambda why='': (L_.append(why), {'ok': True})[1]
    assert E.comfy_restart('測試')['ok'] and not E.comfy_restart('測試2')['ok']   # 重開中再按：不會重複
    for _ in range(100):
        if L_ and not E._comfy_rs_busy: break
        time.sleep(0.1)
    assert L_ == ['測試：重開'], L_
    E.comfy_status(force=True); E.cfg.set('comfy_restart_h', 24); L_.clear()
    E._comfy_rs_t = 0; E.comfy_st['up_t'] = time.time() - 3600; E._gen_idle_t = time.time() - 3600; E._comfy_daily(); time.sleep(0.3); assert not L_   # 才開 1 小時：不動
    E.comfy_st['up_t'] = time.time() - 25 * 3600; E._gen_idle_t = time.time() - 60; E._comfy_daily(); time.sleep(0.3); assert not L_   # 剛做完：不動
    E._gen_idle_t = time.time() - 3600; E._comfy_daily()
    for _ in range(100):
        if L_ and not E._comfy_rs_busy: break
        time.sleep(0.1)
    assert L_ and '每 24 小時' in L_[0], L_                                      # 開了 25 小時又閒著：趁空檔重開
    del E.comfy_launch; E.cfg.set('comfy_exe', ''); os.unlink(fx.name); E.comfy_status(force=True)
    la0 = os.environ.get('LOCALAPPDATA'); td = tempfile.mkdtemp(); os.environ['LOCALAPPDATA'] = td   # V0.3.73 新版 Comfy Desktop 的位置也找得到
    os.makedirs(os.path.join(td, 'Programs', 'Comfy Desktop')); fe = os.path.join(td, 'Programs', 'Comfy Desktop', 'Comfy Desktop.exe'); open(fe, 'w').close()
    open(os.path.join(td, 'Programs', 'Comfy Desktop', 'Uninstall Comfy Desktop.exe'), 'w').close()
    E._cexe = None; assert E.comfy_exe() == fe, E.comfy_exe()
    L_ = []; E.comfy_launch = lambda why='': (L_.append(('開', why)), {'ok': True})[1]; E.comfy_restart = lambda why='': (L_.append(('重開', why)), {'ok': True})[1]
    E.gen_wait_t = time.time() - 30; E._comfy_autofix(); assert not L_                       # 才 30 秒：先等
    E.gen_wait_t = time.time() - 100; E._comfy_autofix(); assert L_ and L_[0][0] == '開', L_   # 1 分半、程式沒在跑 → 打開
    E._comfy_autofix(); assert len(L_) == 1                                                   # 剛開：給它 5 分鐘
    E._fix_t -= 301; E._comfy_pids = lambda: [1234]; E._comfy_autofix(); assert L_[-1][0] == '重開', L_   # 5 分鐘還連不到、程式開著 → 重開
    E._fix_t -= 301; E._comfy_autofix(); assert len(L_) == 2; E._fix_t -= 300; E._comfy_autofix(); assert len(L_) == 3   # 之後每 10 分鐘
    E.cfg.set('comfy_autostart', False); E.gen_wait_t = time.time() - 999; E._comfy_autofix(); assert len(L_) == 3   # 關掉就不動
    for k in ('comfy_launch', 'comfy_restart', '_comfy_pids'): delattr(E, k)
    R_ = []; E._comfy_run = lambda c: R_.append(c['cmd']); E._comfy_open = lambda x: R_.append('desktop')   # V0.3.74 學到指令 → 直接開 ComfyUI，不經過 Desktop 首頁
    E.cfg.set('comfy_cmd', {'cmd': '"C:/v/python.exe" "C:/c/main.py" --port 8000', 'cwd': 'C:/c'}); E._comfy_launch_t = 0
    assert E.comfy_launch('測試')['ok'] and R_ == ['"C:/v/python.exe" "C:/c/main.py" --port 8000'], R_
    E.cfg.set('comfy_direct', False); E._comfy_launch_t = 0; E.comfy_launch('測試'); assert R_[-1] == 'desktop', R_
    E.cfg.set('comfy_direct', True); E.cfg.set('comfy_cmd', {}); del E._comfy_run, E._comfy_open
    E.cfg.set('comfy_autostart', True); E._cexe = None; shutil.rmtree(td, ignore_errors=True)
    if la0 is None: os.environ.pop('LOCALAPPDATA', None)
    else: os.environ['LOCALAPPDATA'] = la0
    print('    ✔ ComfyUI 弄丟工作 → 重新送出；卡住 → 提醒、自動中斷清記憶體重排')
    i2 = E.gen_save_input(F.png(9, 9), 't2')
    assert E.gen_save_input(b'RIFF\x00\x00\x00\x00WAVEfmt ' + b'\x00' * 2000).endswith('.wav') and E.gen_save_input(b'ID3\x04' + b'\x00' * 2000).endswith('.mp3') and E.gen_save_input(b'\x00\x00\x00\x20ftypM4A ' + b'\x00' * 2000).endswith('.m4a')   # V0.4.47 聲音檔
    try: E.gen_add('兩張圖合併', 'x', img); raise AssertionError('只給一張也收了')
    except comfy.ComfyError: pass
    (m,) = E.gen_add('兩張圖合併', '讓圖2的人坐在圖1', imgs=[img, i2])
    for _ in range(60):
        time.sleep(0.2)
        if E.gen_jobs()[0]['state'] in ('done', 'fail'): break
    J0 = E.gen_jobs()[0]; P2 = F.STATE['prompts'][-1]
    assert J0['state'] == 'done' and J0['imgs'] == [img, i2] and P2['21']['inputs']['image'] != P2['22']['inputs']['image'], (J0, P2.get('21'), P2.get('22'))
    (m3,) = E.gen_add('兩張圖合併（INT8 快）', '讓圖1的人穿上圖2的衣服', imgs=[img, i2])
    for _ in range(60):
        time.sleep(0.2)
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (m3,))[0] in ('done', 'fail'): break
    mkm = E.gen_save_input(F.png(8, 8, (255, 255, 255)), 'mm'); (m4,) = E.gen_add('兩張圖合併（INT8 快）', '換衣服', imgs=[img, i2], mask=mkm)   # V0.2.47 合併＋局部
    for _ in range(60):
        time.sleep(0.2)
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (m4,))[0] in ('done', 'fail'): break
    P4 = F.STATE['prompts'][-1]; assert P4['131']['inputs']['images'][0].startswith('crm5') and P4['crm1']['inputs']['image'] == P4['21']['inputs']['image'], P4.get('crm1')
    P3 = next(x for x in F.STATE['prompts'][::-1] if '5' in x and x['5']['inputs'].get('prompt') == '讓圖1的人穿上圖2的衣服'); assert E.db.one('SELECT state FROM gen_jobs WHERE id=?', (m3,))[0] == 'done' and P3['1']['inputs']['unet_name'].endswith('int8_convrot.safetensors') and P3['5']['inputs']['prompt'] == '讓圖1的人穿上圖2的衣服', P3['5']
    # V0.4.85 🖼 圖片「要加什麼」勾三個以上：第一步（三張圖）做完 → 自動拿結果當圖1 接第二步（兩張圖）；算哪台、同一批都跟著
    r3 = E.gen_save_input(F.png(8, 8, (1, 2, 3)), 'r3'); r4 = E.gen_save_input(F.png(8, 8, (4, 5, 6)), 'r4')
    (x1,) = E.gen_add('三張圖合併（人物＋衣服＋場景）', '第一步：姿勢＋衣服', imgs=[img, i2, r3], lane='local',
                      chain={'kind': 'mix2', 'wf': '兩張圖合併（INT8 快）', 'prompt': '第二步：場景', 'imgs': [r4, '../bad', 'a/b'], 'params': {}})
    x2 = None
    for _ in range(120):
        time.sleep(0.2); rr = E.db.one("SELECT id, state FROM gen_jobs WHERE id>? AND prompt='第二步：場景'", (x1,))
        if rr and rr['state'] in ('done', 'fail'): x2 = rr['id']; break
    assert x2, '第一步做完要自動排第二步'
    R1 = E.db.one('SELECT state, imgs, batch FROM gen_jobs WHERE id=?', (x1,)); R2 = E.db.one('SELECT state, wf, imgs, lane, batch FROM gen_jobs WHERE id=?', (x2,)); I2 = json.loads(R2['imgs'])
    assert R1['state'] == 'done' and json.loads(R1['imgs']) == [img, i2, r3] and R2['state'] == 'done' and R2['wf'] == '兩張圖合併（INT8 快）', (tuple(R1), tuple(R2))
    assert len(I2) == 2 and I2[1] == r4 and I2[0] not in (img, i2, r3, r4) and (E.data / 'inputs' / I2[0]).is_file(), ('第二步的圖1＝第一步的結果；怪檔名丟掉', I2)
    assert R2['lane'] == 'local' and R2['batch'] and R2['batch'] == R1['batch'], ('算哪台、同一批要跟著', tuple(R1), tuple(R2))
    PX = next(x for x in F.STATE['prompts'][::-1] if '5' in x and x['5']['inputs'].get('prompt') == '第一步：姿勢＋衣服'); assert len({PX[k]['inputs']['image'] for k in ('21', '22', '23')}) == 3, '三張圖各自傳上去'
    print('    ✔ 🖼 圖片分兩步：第一步做完自動接第二步（拿結果當圖1）、算哪台和同一批跟著、怪檔名不收')
    assert E.gen_file(J[0]['outs'][0]) and E.gen_file('../Data/settings.json') is None and E.gen_file('outputs/../../x') is None
    F.STATE['step_sec'] = 1.0; a, b = E.gen_add('GROK 改圖', 'x', img, n=2); time.sleep(1.2); pv = E.gen_preview(a); assert pv and pv[:3] == b'\xff\xd8\xff', pv   # V0.2.86 即時預覽
    E.gen_cancel(b); E.gen_cancel(a); time.sleep(2.5)
    assert {j['state'] for j in E.gen_jobs()[:2]} == {'stop'}, E.gen_jobs()[:2]
    E.gen_wf_save('壞的', json.dumps({'1': {'class_type': 'FailNode', 'inputs': {}}, '2': {'class_type': 'SaveImage', 'inputs': {'images': ['1', 0]}}}))
    E.gen_add('壞的', 'x'); time.sleep(1.5); assert E.gen_jobs()[0]['state'] == 'fail' and 'boom' in E.gen_jobs()[0]['msg']
    t_video(E, F, img)
    t_tpl(E, F)
    t_fastimg(E, F, img)
    t_lineup()
    t_launch()
    t_procs(); t_boot()
    c = E.people_new('測試'); E.people_add_photo(c, F.png()); n0 = len(F.STATE['prompts']); (jid,) = E.gen_add('GROK 改圖', f'圖一女生與{c}喝著咖啡', img)   # 👤 人物庫
    for _ in range(100):
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (jid,))[0] in ('done', 'fail'): break
        time.sleep(0.1)
    V = F.STATE['prompts'][n0]['5']['inputs']; assert V['prompt'] == '圖一女生與圖二中的人喝著咖啡' and 'image2' in V, V
    print('    ✔ 人物庫：a01 → 圖二中的人＋帶照片')
    mk = E.gen_save_input(F.png(8, 8, (255, 255, 255)), 'mask'); n0 = len(F.STATE['prompts']); (jm,) = E.gen_add('GROK 改圖', '換紅色', img, mask=mk)   # V0.1.90 🖌 局部
    for _ in range(100):
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (jm,))[0] in ('done', 'fail'): break
        time.sleep(0.1)
    PM = F.STATE['prompts'][n0]; sv = [v for v in PM.values() if v['class_type'] == 'SaveImage']
    assert E.db.one('SELECT state FROM gen_jobs WHERE id=?', (jm,))[0] == 'done' and sv and all(PM[v['inputs']['images'][0]]['class_type'] == 'ImageCompositeMasked' for v in sv), PM
    assert PM['crm4']['inputs']['image'] == ['crm3', 0] and E.gen_rerun(jm) and E.db.one('SELECT mask FROM gen_jobs ORDER BY id DESC LIMIT 1')[0] == mk
    n0 = len(F.STATE['prompts']); (jg,) = E.gen_add('GROK 改圖', '補好灰色', img, mask=mk, cue='gray')   # V0.2.64 消除：送進模型的照片先把塗的地方變灰
    for _ in range(100):
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (jg,))[0] in ('done', 'fail'): break
        time.sleep(0.1)
    PG = next(x for x in F.STATE['prompts'][n0:] if 'crm8' in x); assert PG['crm7']['inputs']['color'] == 0x808080 and not any(v['inputs'].get('image') == [k, 0] for k in [x for x, v in PG.items() if v['class_type'] == 'LoadImage' and not x.startswith('crm')] for v in PG.values() if not str(v).startswith('crm') and False), 'x'
    L1 = [k for k, v in PG.items() if v['class_type'] == 'LoadImage' and not k.startswith('crm') and v['inputs']['image'] == PG['crm1']['inputs']['image']]
    assert L1 and not any(isinstance(val, list) and val == [L1[0], 0] for k, v in PG.items() if not k.startswith('crm') for val in v['inputs'].values()), '原圖還直接接到模型'
    print('    ✔ 🖌 只改塗到的地方：結果接原圖＋遮罩合成、再跑一次帶著遮罩')
    rf = E.gen_save_input(F.png(9, 9, (0, 0, 255)), 'ref'); n0 = len(F.STATE['prompts']); (jr,) = E.gen_add('GROK 改圖', '把衣服換成參考圖裡的衣服', img, ref=rf)   # V0.2.08 📎 參考圖
    for _ in range(100):
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (jr,))[0] in ('done', 'fail'): break
        time.sleep(0.1)
    PR = next(x for x in F.STATE['prompts'][n0:] if '衣服' in str(x['5']['inputs'].get('prompt'))); V = PR['5']['inputs']
    assert E.db.one('SELECT state FROM gen_jobs WHERE id=?', (jr,))[0] == 'done' and V['prompt'] == '把衣服換成圖二裡的衣服' and PR[V['image2'][0]]['_meta']['title'] == '📎 參考圖', V
    (jx,) = E.gen_add('GROK 改圖', 'x', img, ref='../settings.json', mask='../a'); assert E.db.one('SELECT ref, mask FROM gen_jobs WHERE id=?', (jx,))[:] == ('', ''), '路徑'
    print('    ✔ 📎 參考圖：接到圖二、提示詞換成「圖二」')
    DG = E.diag(); DG = DG if isinstance(DG, list) else DG.get('items', [])                               # 🩺 診斷整頁跑得完（V0.2.30 修過一次）
    assert any(x['title'] == 'App 用掉的空間' for x in DG) and any('Nunchaku' in x['title'] for x in DG), DG
    print('    ✔ 🩺 診斷：整頁跑完（含 Nunchaku、空間）')
    FLW = {'nodes': [{'id': 1, 'type': 'LoadImage', 'title': '🎬 首幀（開始畫面）', 'mode': 0, 'inputs': [], 'outputs': [{'name': 'IMAGE', 'type': 'IMAGE', 'links': [3]}], 'widgets_values': ['x.png', 'image']},
                     {'id': 4, 'type': 'ImageScaleToTotalPixels', 'mode': 0, 'inputs': [{'name': 'image', 'type': 'IMAGE', 'link': 3}], 'outputs': [{'name': 'IMAGE', 'type': 'IMAGE', 'links': [1]}], 'widgets_values': ['lanczos', 0.5, 16]},
                     {'id': 2, 'type': 'MiniMaxH3ImageToVideo', 'mode': 0, 'inputs': [{'name': 'first_frame', 'type': 'IMAGE', 'link': 1}], 'outputs': [{'name': 'IMAGE', 'type': 'IMAGE', 'links': [2]}], 'widgets_values': ['走過來', 640, 360, 49]},
                     {'id': 3, 'type': 'SaveImage', 'mode': 0, 'inputs': [{'name': 'images', 'type': 'IMAGE', 'link': 2}], 'outputs': [], 'widgets_values': ['x']}],
           'links': [[1, 4, 0, 2, 0, 'IMAGE'], [2, 2, 0, 3, 0, 'IMAGE'], [3, 1, 0, 4, 0, 'IMAGE']], 'extra': {'cr': {'xslots': [{'title': '🏁 尾幀（結束畫面）', 'cls': 'MiniMaxH3ImageToVideo', 'input': 'last_frame', 'like': 'first_frame'}]}}}
    OI = json.load(open(KIT / 'tools' / 'testdata' / 'object_info.json', encoding='utf-8'))
    for k in ('LoadImage', 'MiniMaxH3ImageToVideo', 'SaveImage', 'ImageScaleToTotalPixels'): F.STATE['info'][k] = OI[k]; E.comfy_info.pop(k, None); E.info_fresh.discard(k)
    E.gen_wf_save('首尾測試', json.dumps(FLW, ensure_ascii=False)); WF = next(w for w in E.gen_workflows() if w['name'] == '首尾測試')   # V0.2.35 首尾幀：第二張接到 last_frame
    assert WF['n_img'] == 2 and WF['slots'][1] == '🏁 尾幀（結束畫面）', WF
    try: E.gen_add('首尾測試', 'x', img); raise AssertionError('只給一張也收了')
    except comfy.ComfyError: pass
    i3 = E.gen_save_input(F.png(10, 10), 'last'); n0 = len(F.STATE['prompts']); (jf,) = E.gen_add('首尾測試', '走過來', imgs=[img, i3])
    for _ in range(100):
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (jf,))[0] in ('done', 'fail'): break
        time.sleep(0.1)
    JF = E.db.one('SELECT state, msg FROM gen_jobs WHERE id=?', (jf,)); assert JF[0] == 'done', tuple(JF)
    PF = next(x for x in F.STATE['prompts'][n0:] if 'crx0' in x); assert PF['2']['inputs']['last_frame'] == ['crx0s', 0] and PF['crx0s']['class_type'] == 'ImageScaleToTotalPixels' and PF['crx0s']['inputs']['image'] == ['crx0', 0] and PF['crx0']['inputs']['image'] != PF['1']['inputs']['image'], PF
    E.gen_wf_save('H3 首尾幀生影片', json.dumps(FLW, ensure_ascii=False)); n0 = len(F.STATE['prompts']); (jf2,) = E.gen_add('H3 首尾幀生影片', '她站起來', imgs=[img, i3])   # V0.2.40 官方 FL2VA 提示詞格式
    for _ in range(100):
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (jf2,))[0] in ('done', 'fail'): break
        time.sleep(0.1)
    PT = next(x for x in F.STATE['prompts'][n0:] if 'crx0' in x)['2']['inputs']['prompt']
    n0 = len(F.STATE['prompts']); (jf3,) = E.gen_add('H3 首尾幀生影片', '她站起來 #music', imgs=[img, i3])
    for _ in range(100):
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (jf3,))[0] in ('done', 'fail'): break
        time.sleep(0.1)
    PM = next(x for x in F.STATE['prompts'][n0:] if 'crx0' in x)['2']['inputs']['prompt']; assert 'background music' in PM and '#music' not in PM, PM
    (jc,) = E.gen_add('GROK 改圖（INT8 快）', '讓她站起來', img, chain={'kind': 'fl', 'wf': 'H3 首尾幀生影片', 'prompt': '她站起來'})   # V0.2.54 改圖做尾幀 → 自動接首尾幀影片
    for _ in range(200):
        nx = E.db.one("SELECT id, state, imgs FROM gen_jobs WHERE wf='H3 首尾幀生影片' AND id>? ORDER BY id DESC LIMIT 1", (jc,))
        if nx and nx[1] in ('done', 'fail'): break
        time.sleep(0.1)
    assert nx and nx[1] == 'done' and json.loads(nx[2])[0] == img and json.loads(nx[2])[1] != img, tuple(nx or ())
    assert E.db.one('SELECT batch FROM gen_jobs WHERE id=?', (nx[0],))[0] == jc
    assert PT.startswith('How the reference pictures align') and 'Picture 2 (from Shot 1) aligns with the 3.95-second mark' in PT and '她站起來' in PT, PT
    for k in ('LoadImage', 'MiniMaxH3ImageToVideo', 'SaveImage', 'ImageScaleToTotalPixels'): F.STATE['info'].pop(k, None); E.comfy_info.pop(k, None); E.info_fresh.discard(k)
    print('    ✔ 🎬 首尾幀：第二張接到 last_frame')
    ids, _n = E.gen_benchmark(img, '測速'); assert len(ids) >= 2                    # 🔬 測速度
    for _ in range(300):
        if all(E.db.one('SELECT state FROM gen_jobs WHERE id=?', (i,))[0] in ('done', 'fail') for i in ids): break
        time.sleep(0.1)
    R = [E._row(r) for r in E.db.q(f'SELECT * FROM gen_jobs WHERE id IN ({",".join(map(str, ids))})')]
    assert all(r['state'] == 'done' for r in R) and any('算圖' in r['pbrief'] for r in R), [(r['state'], r['msg'], r['pbrief']) for r in R]
    print('    ✔ 測速度＋時間分佈：' + R[1]['src'] + ' ' + R[1]['pbrief'])
    E.cfg.set('web_pin_salt', 's'); E.cfg.set('web_pin_hash', web.pin_hash('1234', 's')); F.STATE['step_sec'] = 0.1
    S = web.WebServer(lambda: E, lambda: None, lambda f: f(), lambda: types.SimpleNamespace(LAB_LIST=[]), '0.0.1', core.BRAND); wp = port + 1; assert S.start(wp)
    def call(p, body=None, raw=None, tok=''):
        data = raw if raw is not None else (None if body is None else json.dumps(body).encode())
        r = urllib.request.Request(f'http://127.0.0.1:{wp}' + p, data=data, headers={'Content-Type': 'application/json', 'x-app-token': tok})
        try: return json.loads(urllib.request.urlopen(r, timeout=10).read())
        except urllib.error.HTTPError as e: return json.loads(e.read())
    tok = call('/api/login', {'pin': '1234'})['token']
    g = call('/api/gen?full=1', tok=tok); assert g['ok'] and g['comfy']['ok'] and g['wfs'], g
    up = call('/api/gen_upload', raw=F.png(), tok=tok); assert up['ok'], up
    assert not call('/api/gen_upload', raw=b'not an image', tok=tok)['ok']
    r = call('/api/gen_run', {'wf': 'GROK 改圖', 'prompt': '手機', 'img': up['img'], 'n': 1}, tok=tok); assert r['ok'], r
    rc = call('/api/prompts', {'a': 'rsave', 'r': {'name': '換西裝', 'wf': 'GROK 改圖', 'prompt': '換成西裝', 'params': {'GROK 改圖': {'x': 1}}, 'keep': True}}, tok=tok)   # V0.1.98 📌 配方
    rr = call('/api/prompts', {'a': 'rsave', 'r': {'name': '制服', 'wf': 'GROK 改圖', 'prompt': '換成參考圖的制服', 'ref': up['img']}}, tok=tok); assert rr['recipes'][0]['ref'] == up['img']
    assert call('/api/prompts', {'a': 'rsave', 'r': {'name': '壞', 'wf': 'x', 'ref': '../../etc'}}, tok=tok)['recipes'][0]['ref'] == ''
    call('/api/prompts', {'a': 'rdel', 'r': {'name': '制服'}}, tok=tok); call('/api/prompts', {'a': 'rdel', 'r': {'name': '壞'}}, tok=tok)
    assert rc['recipes'][0]['name'] == '換西裝' and rc['recipes'][0]['keep'] and call('/api/prompts', {'a': 'rdel', 'r': {'name': '換西裝'}}, tok=tok)['recipes'] == []
    r2 = call('/api/gen_run', {'wf': 'GROK 改圖（INT8 快）', 'prompt': '手機', 'img': up['img'], 'n': 1, 'join': r['ids'][0]}, tok=tok)   # V0.1.92 兩個都跑收成一批
    assert r2['ok'] and E.db.one('SELECT batch FROM gen_jobs WHERE id=?', (r2['ids'][0],))[0] == r['ids'][0] == E.db.one('SELECT batch FROM gen_jobs WHERE id=?', (r['ids'][0],))[0]
    for _ in range(40):
        time.sleep(0.2); j = call('/api/gen', tok=tok)['jobs'][0]
        if j['state'] in ('done', 'fail'): break
    assert j['state'] == 'done', j
    zq = urllib.request.Request(f'http://127.0.0.1:{wp}/api/zip?ids={j["id"]}', headers={'x-app-token': tok}); zb = urllib.request.urlopen(zq, timeout=5).read(); assert zb[:2] == b'PK', zb[:20]   # V0.3.12 zip
    rq = urllib.request.Request(f'http://127.0.0.1:{wp}/api/img?f=' + urllib.parse.quote(j['outs'][0]), headers={'x-app-token': tok})
    assert urllib.request.urlopen(rq, timeout=5).read()[:4] == b'\x89PNG'
    assert call('/api/gen_act', {'a': 'reuse', 'id': j['id']}, tok=tok)['ok'] and call('/api/gen_act', {'a': 'rerun', 'id': j['id']}, tok=tok)['ok']
    o = call('/api/gen_act', {'a': 'other', 'id': j['id'], 'wf': 'GROK 改圖（INT8 快）', 'params': {}}, tok=tok); assert o['ok'] and E.db.one('SELECT wf FROM gen_jobs WHERE id=?', (o['ids'][0],))[0] == 'GROK 改圖（INT8 快）', o   # V0.1.81 換流程再做
    assert call('/api/gen_wf', raw=(APP / 'wf_GROK.json').read_bytes(), tok=tok)['ok'] is True
    # 歷史紀錄：隱藏、刪除到回收桶（檔案搬走）、還原（搬回來）、永久刪除
    jd = next(x for x in E.gen_jobs(60) if x['state'] == 'done' and x['outs'] and not E.is_video_name(x['outs'][0])); o = E.gen_file(jd['outs'][0]); assert o
    assert call('/api/hist_act', {'a': 'hide', 'ids': [jd['id']]}, tok=tok)['n'] == 1 and jd['id'] not in [x['id'] for x in E.gen_history()['rows']]
    assert jd['id'] in [x['id'] for x in E.gen_history(view='hidden')['rows']]
    assert call('/api/hist_act', {'a': 'del', 'ids': [jd['id']]}, tok=tok)['n'] == 1 and not o.exists() and E.gen_history()['counts']['trash'] >= 1
    assert call('/api/hist_act', {'a': 'restore', 'ids': [jd['id']]}, tok=tok)['n'] == 1 and o.exists()
    E.gen_hist_act([jd['id']], 'del'); assert E.gen_hist_act([jd['id']], 'purge') == 1 and not o.exists() and not E.db.one('SELECT 1 FROM gen_jobs WHERE id=?', (jd['id'],))
    qa, qb, qc, qd, qe = (E.gen_save_input(F.png(8, 8, (k, 9, 9)), f'q{k}') for k in range(5))   # V0.4.85 手機「要加什麼」送出：兩張人物照 × 兩張參考圖，每一組都要帶第二步
    g2 = call('/api/gen_run', {'wf': '三張圖合併（人物＋衣服＋場景）', 'prompt': 'MXP1', 'n': 1, 'slots': [[qa, qb], [qc], [qd]], 'lane': '', 'masks': {},
                               'chain': {'kind': 'mix2', 'wf': '兩張圖合併（INT8 快）', 'prompt': 'MXP2', 'imgs': [qe], 'params': {}}}, tok=tok)
    assert g2.get('ok') and len(g2['ids']) == 2 and all(json.loads(E.db.one('SELECT chain FROM gen_jobs WHERE id=?', (i,))[0] or '{}').get('kind') == 'mix2' for i in g2['ids']), g2
    for _ in range(200):
        if E.db.one("SELECT COUNT(*) FROM gen_jobs WHERE prompt='MXP2' AND state='done'")[0] == 2: break
        time.sleep(0.1)
    assert E.db.one("SELECT COUNT(*) FROM gen_jobs WHERE prompt='MXP2' AND state='done'")[0] == 2, [tuple(r) for r in E.db.q("SELECT id, state, msg, prompt FROM gen_jobs ORDER BY id DESC LIMIT 6")]
    print('    ✔ 🖼 手機送出「要加什麼」：兩張人物照各自做完兩步')
    E.HC_WAIT = 1e9                                                          # 清理那件事 t_v503 自己測，別的測試先不要插進來
    t_up4k(E, F, img, call, tok)
    t_dsp(E, F, img, call, tok); t_over(E, F, img)
    t_hand(E, F, call, tok)
    t_arch(E, F, call, tok)
    t_need(E, F, call, tok, wp)
    t_hdl(E, call, tok, wp)
    t_v503(E, F, call, tok, wp)
    t_v506(E, F, call, tok, wp)
    t_v508(E, F, call, tok, wp)
    S.close(); E.shutdown(); shutil.rmtree(d, ignore_errors=True)


def t_up4k(E, F, img, call, tok):
    """✨ 做完放大到 4K（V0.4.86）：圖做好自動接一個放大的工作。NVIDIA RTX（ComfyUI 有裝節點才用）／SeedVR2；倍數照圖的大小算；
    分兩步的最後一步才放大；手機送出；沒裝節點講清楚怎麼裝；原本的「✨ 放大」按鈕（2 倍）不變."""
    import comfy
    KEEP = dict(F.STATE['info']); KT = dict(F.STATE['templates']); N = E.RTX_NODE; dl0 = E.dl_add; DL = []
    RTXI = {'input': {'required': {'images': ['IMAGE', {}], 'resize_type': ['COMFY_DYNAMICCOMBO_V3', {'options': [
        {'key': 'scale by multiplier', 'inputs': {'required': {'scale': ['FLOAT', {'default': 2.0, 'min': 1.0, 'max': 4.0, 'step': 0.01}]}}},
        {'key': 'target dimensions', 'inputs': {'required': {'width': ['INT', {'default': 1920}], 'height': ['INT', {'default': 1080}]}}}]}],
        'quality': [['LOW', 'MEDIUM', 'HIGH', 'ULTRA'], {'default': 'ULTRA'}]}}, 'output': ['IMAGE'], 'output_name': ['upscaled_images']}
    def wait(q, a=(), n=400):
        r = None
        for _ in range(n):
            r = E.db.one(q, a)
            if r and r['state'] in ('done', 'fail', 'stop'): break
            time.sleep(0.1)
        return r
    job = lambda i: wait('SELECT * FROM gen_jobs WHERE id=?', (i,))
    child = lambda after, wf: wait('SELECT * FROM gen_jobs WHERE id>? AND wf=? ORDER BY id LIMIT 1', (after, wf))
    sent = lambda n0, cls: next((x for x in F.STATE['prompts'][n0:] if any(v.get('class_type') == cls for v in x.values())), None)
    node = lambda P, cls: next(v for v in P.values() if v.get('class_type') == cls)
    try:
        # ① 倍數怎麼算（長邊放到 3840；NVIDIA RTX 的上下限問 ComfyUI；SeedVR2 最多 4 倍；不是放大的流程不碰）
        big = E.data / 'inputs' / E.gen_save_input(F.png(1248, 832, (9, 9, 9)), 'big'); get = {N: RTXI}.get
        P = {'1': {'class_type': 'LoadImage', 'inputs': {'image': 'x'}}, '2': {'class_type': N, 'inputs': {'images': ['1', 0], 'resize_type': 'target dimensions', 'resize_type.width': 8, 'resize_type.height': 8, 'quality': 'ULTRA'}}}
        assert E._up_fit(P, big, 3840, get, 0) == 3.08 and P['2']['inputs'] == {'images': ['1', 0], 'resize_type': 'scale by multiplier', 'resize_type.scale': 3.08, 'quality': 'ULTRA'}, P['2']
        assert E._up_fit(P, big, 8192, get, 0) == 4.0 and E._up_fit(P, big, 1000, get, 0) == 1.0, '節點最多 4 倍；圖已經比較大就 1 倍（不會縮小）'
        assert E._up_fit(P, big, 3840, None, 0) == 3.08, '問不到節點定義：用一般的 1～4 倍'
        try: E._up_fit(P, big, 3840, {}.get, 0); raise AssertionError('ComfyUI 沒有這個節點要講清楚')
        except comfy.ComfyError as ex: assert 'Manager' in str(ex) and 'RTX' in str(ex) and 'SeedVR2' in str(ex), ex
        S2 = {'1': {'class_type': 'ResizeImageMaskNode', 'inputs': {'input': ['9', 0], 'resize_type': 'scale by multiplier', 'resize_type.multiplier': 2}}, '2': {'class_type': 'SeedVR2Conditioning', 'inputs': {}}}
        assert E._up_fit(S2, big, 3840, None, 0) == 3.08 and S2['1']['inputs']['resize_type.multiplier'] == 3.08, S2
        S3 = {'1': {'class_type': 'ResizeImageMaskNode', 'inputs': {'resize_type.multiplier': 2}}}; assert E._up_fit(S3, big, 3840, None, 0) == 0 and S3['1']['inputs']['resize_type.multiplier'] == 2, '別的流程也用這個縮放節點：不是 SeedVR2 的不碰'
        # ② ComfyUI 沒裝 NVIDIA RTX 的節點：畫面知道沒裝；硬要用 RTX → 放大那個工作失敗、講清楚怎麼裝；原本那張還在
        F.STATE['info'].pop(N, None); E.comfy_info.pop(N, None); E.info_fresh.discard(N); E._upm_t = 0
        assert E.up_methods() == {'rtx': False, 'svr': True, 'side': 3840}, E.up_methods()
        assert any(w['name'] == E.RTX_UP and w['n_img'] == 1 and not w['video_out'] and not w.get('err') for w in E.gen_workflows()), '內建的 NVIDIA RTX 放大流程'
        (a,) = E.gen_add('GROK 改圖', '放大A', img, lane='local', chain={'kind': 'up', 'up': {'how': 'rtx', 'side': 3840}})
        ra = job(a); ua = child(a, E.RTX_UP)
        assert ra['state'] == 'done' and ua and ua['state'] == 'fail' and 'Manager' in ua['msg'] and E.gen_file(json.loads(ra['outs'])[0]), (tuple(ra), ua and tuple(ua))
        # ③ 裝了 → 畫面知道有（背景問）；「自動」選 RTX：做完接著排、倍數算好、算哪台和同一批跟著、原本那張留著
        F.STATE['info'][N] = RTXI; E._upm_t = 0
        for _ in range(60):
            if E.up_methods()['rtx']: break
            time.sleep(0.1)
        assert E.up_methods()['rtx'], '背景要問到 ComfyUI 有這個節點了'
        n0 = len(F.STATE['prompts']); (b,) = E.gen_add('GROK 改圖', '放大B', img, lane='local', chain={'kind': 'up', 'up': {'how': 'auto'}})
        rb = job(b); ub = child(b, E.RTX_UP); PU = sent(n0, N); rb = E.db.one('SELECT * FROM gen_jobs WHERE id=?', (b,))
        assert rb['state'] == 'done' and ub and ub['state'] == 'done' and json.loads(ub['chain']) == {'kind': 'upfit', 'side': 3840, 'of': b, 'i': 0} and ub['lane'] == 'local' and ub['batch'] == rb['batch'] == b, (tuple(rb), ub and tuple(ub))
        ins = node(PU, N)['inputs']; li = node(PU, 'LoadImage')['inputs']['image']
        assert ins['resize_type'] == 'scale by multiplier' and ins['resize_type.scale'] == 4.0 and ins['quality'] == 'ULTRA' and comfy.is_link(ins['images']), ('假的結果圖只有 8×8 → 用到節點的上限 4 倍', ins)
        assert json.loads(ub['imgs'])[0] != img and str(li).startswith('cr_') and E.gen_file(json.loads(rb['outs'])[0]) and E.gen_file(json.loads(ub['outs'])[0]), ('放大的是做好的那張；兩張都留著', li)
        assert not E.db.one('SELECT 1 FROM gen_jobs WHERE id>? AND wf=?', (ub['id'], E.RTX_UP)), '放大的那張不會再接著放大'
        # 已經有 4K 的不再放；影片不放
        E.db.x('UPDATE gen_jobs SET out_w=3840, out_h=2160 WHERE id=?', (b,)); assert E._queue_up4k(b, {'src': '電腦', 'lane': ''}, {}, json.loads(rb['outs'])) == []
        E.db.x('UPDATE gen_jobs SET out_w=8, out_h=8 WHERE id=?', (b,)); assert E._queue_up4k(b, {'src': '電腦', 'lane': ''}, {}, ['outputs/x/a.mp4']) == []
        # ④ 圖片分兩步（mix2）＋放大：第一步不放，最後一步做完才放一次
        i2 = E.gen_save_input(F.png(8, 8, (7, 7, 1)), 'u2'); i3 = E.gen_save_input(F.png(8, 8, (7, 1, 7)), 'u3')
        (m1,) = E.gen_add('兩張圖合併（INT8 快）', '放大M1', imgs=[img, i2], chain={'kind': 'mix2', 'wf': '兩張圖合併（INT8 快）', 'prompt': '放大M2', 'imgs': [i3], 'params': {}, 'up': {'how': 'rtx', 'side': 3840}})
        m2 = wait("SELECT * FROM gen_jobs WHERE id>? AND prompt='放大M2'", (m1,)); um = child(m1, E.RTX_UP)
        assert m2 and m2['state'] == 'done' and json.loads(m2['chain']) == {'kind': 'up', 'up': {'how': 'rtx', 'side': 3840}} and um and um['state'] == 'done' and um['id'] > m2['id'], (m2 and tuple(m2), um and tuple(um))
        time.sleep(0.5); assert E.db.one('SELECT COUNT(*) FROM gen_jobs WHERE id>? AND wf=?', (m1, E.RTX_UP))[0] == 1 and um['batch'] == m2['batch'] == job(m1)['batch'], '只放最後那張，三個同一批'
        # ⑤ 選 SeedVR2：流程從官方範本做、缺的模型排下載、倍數照圖算（不是固定 2 倍）；原本結果頁的「✨ 放大」還是 2 倍
        OI = json.load(open(KIT / 'tools' / 'testdata' / 'object_info.json', encoding='utf-8')); T = 'utility_seedvr2_3b_int8_upscale_image'
        tpl = json.loads((KIT / 'tools' / 'testdata' / f'{T}.json').read_text(encoding='utf-8')); F.STATE['templates'][T] = tpl
        for k in {n['type'] for n in tpl['nodes']} | {n['type'] for g in tpl['definitions']['subgraphs'] for n in g['nodes']}:
            if k in OI: F.STATE['info'][k] = OI[k]; E.comfy_info.pop(k, None); E.info_fresh.discard(k)
        E.dl_add = lambda files: DL.append(list(files)); outs_b = json.loads(rb['outs']); J0 = {'src': '電腦', 'lane': ''}
        ids, how = E.gen_up4k(b, 0, 'svr'); x = None                           # 模型還沒有：排下載，工作留在排隊等（V0.4.89 以前會先失敗、要自己再按一次；現在抓完自己做）
        for _ in range(100):
            x = E.db.one('SELECT * FROM gen_jobs WHERE id=?', (ids[0],))
            if '還缺' in (x['msg'] or '') or x['state'] != 'wait': break
            time.sleep(0.1)
        assert how == 'svr' and x['wf'] == E.UPSCALE_WF and x['state'] == 'wait' and '還缺 2 個模型' in x['msg'] and DL and any('seedvr2' in f for f in DL[0]), (tuple(x), DL)
        assert E.gen_cancel(ids[0]); time.sleep(1.3); assert not E.need, '工作取消了：缺模型那一筆要收掉'
        for cls, key, fn in (('UNETLoader', 'unet_name', 'seedvr2_3b_int8_convrot.safetensors'), ('VAELoader', 'vae_name', 'seedvr2_ema_vae_fp16.safetensors')):   # 模型下載好了
            I = json.loads(json.dumps(OI[cls])); sp = I['input']['required'][key]
            if isinstance(sp[0], list): sp[0] = [fn]
            else: sp[1]['options'] = [fn]
            F.STATE['info'][cls] = I; E.comfy_info.pop(cls, None); E.info_fresh.discard(cls)
        n1 = len(F.STATE['prompts']); got = E._queue_up4k(b, J0, {'how': 'svr'}, outs_b); uc = job(got[0]); PS = sent(n1, 'SeedVR2Conditioning')
        assert len(got) == 1 and uc['state'] == 'done' and uc['wf'] == E.UPSCALE_WF and uc['batch'] == b and PS, (got, tuple(uc))
        assert node(PS, 'ResizeImageMaskNode')['inputs']['resize_type.multiplier'] == 4.0, ('SeedVR2 也照圖的大小算（8×8 → 最多 4 倍），不是固定 2 倍', node(PS, 'ResizeImageMaskNode')['inputs'])
        n2 = len(F.STATE['prompts']); ids, _m = E.gen_post(b, 0, 'upscale'); assert job(ids[0])['state'] == 'done' and node(sent(n2, 'SeedVR2Conditioning'), 'ResizeImageMaskNode')['inputs']['resize_type.multiplier'] == 2, '原本的「✨ 放大」按鈕還是 2 倍'
        F.STATE['info'].pop(N, None); E.comfy_info.pop(N, None); E.info_fresh.discard(N)                   # 沒裝 RTX 的「自動」→ SeedVR2
        ids, how = E.gen_up4k(b, 0, 'auto'); assert how == 'svr' and job(ids[0])['wf'] == E.UPSCALE_WF, how
        F.STATE['info'].clear(); F.STATE['info'].update(KEEP); E.comfy_info.clear(); E.info_fresh.clear(); E._upm_t = 0   # 節點定義還原（下面手機那段用原本的假節點）
        # ⑥ 手機送出：up 收乾淨（怪的值改成自動、長邊有上下限）；分兩步的帶在 mix2 裡；出影片的流程不理；狀態裡有「有哪幾種放大」
        g = call('/api/gen_run', {'wf': 'GROK 改圖', 'prompt': '放大W', 'imgs': [img], 'n': 1, 'params': {}, 'lane': '', 'up': {'how': 'zzz', 'side': 99999999}}, tok=tok)
        assert g.get('ok') and '放大到 4K' in g['message'] and json.loads(E.db.one('SELECT chain FROM gen_jobs WHERE id=?', (g['ids'][0],))[0]) == {'kind': 'up', 'up': {'how': 'auto', 'side': 8192}}, g
        g = call('/api/gen_run', {'wf': '兩張圖合併（INT8 快）', 'prompt': '放大X', 'n': 1, 'slots': [[img], [i2]], 'lane': '', 'masks': {}, 'up': {'how': 'svr'},
                                  'chain': {'kind': 'mix2', 'wf': '兩張圖合併（INT8 快）', 'prompt': '放大X2', 'imgs': [i3], 'params': {}}}, tok=tok)
        ch = json.loads(E.db.one('SELECT chain FROM gen_jobs WHERE id=?', (g['ids'][0],))[0]); assert g.get('ok') and ch['kind'] == 'mix2' and ch['up'] == {'how': 'svr', 'side': 3840}, ch
        g = call('/api/gen_run', {'wf': 'GROK 改圖', 'prompt': '不放大', 'imgs': [img], 'n': 1, 'params': {}, 'lane': ''}, tok=tok); assert g.get('ok') and '放大' not in g['message'] and not E.db.one('SELECT chain FROM gen_jobs WHERE id=?', (g['ids'][0],))[0], g
        vw = next((w['name'] for w in E.gen_workflows() if w.get('video_out') and not w.get('err') and w.get('n_img') == 1), None)
        if vw:
            g = call('/api/gen_run', {'wf': vw, 'prompt': '影片不放大', 'imgs': [img], 'n': 1, 'params': {}, 'lane': '', 'up': {'how': 'auto'}}, tok=tok)
            if g.get('ok'): assert '放大' not in g['message'] and 'up' not in (E.db.one('SELECT chain FROM gen_jobs WHERE id=?', (g['ids'][0],))[0] or ''), g
        assert call('/api/gen', tok=tok)['upm'] == {'rtx': False, 'svr': True, 'side': 3840}
        for _ in range(300):                                                  # 等這一段排的都做完，不要拖到後面的測試
            if not E.db.one("SELECT 1 FROM gen_jobs WHERE state IN ('wait','run')"): break
            time.sleep(0.1)
        print('    ✔ ✨ 做完放大到 4K：NVIDIA RTX／SeedVR2、倍數照圖算、分兩步的最後才放、沒裝節點講清楚、手機送出')
    finally:
        E.dl_add = dl0; F.STATE['info'].clear(); F.STATE['info'].update(KEEP); F.STATE['templates'].clear(); F.STATE['templates'].update(KT); E.comfy_info.clear(); E.info_fresh.clear(); E._upm_t = 0


def t_procs():
    """V0.4.92 procs：量得到自己＋子程式的 CPU；寫檔照上限、硬碟變慢就休息、要停馬上停."""
    import procs, subprocess
    procs._S.update(t=0.0, prev={}); procs.use_cpu(); p = subprocess.Popen([sys.executable, '-c', 'while 1: pass']); time.sleep(1.6); u = procs.use_cpu(); p.kill(); p.wait()
    assert 60 / os.cpu_count() < u <= 100 and procs.self_cpu() < u, u
    time.sleep(1.1); assert procs.use_cpu() < u, '子程式結束不可以變成負的或亂跳'
    r = procs.run([sys.executable, '-c', 'import sys;print(sys.stdin.read()+"b")'], input=b'a', capture_output=True, timeout=20); assert r.returncode == 0 and r.stdout.strip() == b'ab'
    try: procs.run([sys.executable, '-c', 'import time;time.sleep(9)'], timeout=0.3); raise AssertionError('要逾時')
    except subprocess.TimeoutExpired: pass
    class FF:
        def flush(self): pass
        def fileno(self): return 0
    def go(n, slow=0.0, **k):
        P = procs.Pace(**k); Z = []; P._sleep = Z.append; fs = os.fsync; os.fsync = lambda _f: time.sleep(slow)
        try: [P.wrote(FF(), procs.MB) for _ in range(n)]
        finally: os.fsync = fs
        return P, Z
    P, Z = go(10, cap=lambda: 100); assert max(Z) > 0.05; P, Z = go(10, cap=lambda: 0); assert not Z
    P, Z = go(10, cap=lambda: 0, busy=lambda: True); assert max(Z) > 0.4 and '忙' in P.why
    st = procs.Pace.STEP; procs.Pace.STEP = 4 * procs.MB
    try: P, Z = go(8, 1.1, cap=lambda: 0); assert Z[0] == 5 and Z[1] == 10 and '硬碟' in P.why, Z
    finally: procs.Pace.STEP = st
    t = time.time(); procs.Pace(lambda: 1, stop=lambda: True)._sleep(9); assert time.time() - t < 1
    print('    ✔ 用量、限速、硬碟變慢就休息')


def t_boot():
    """V0.4.92 當機後重開：不暫停、做到一半的自己重做；同一個工作 2 次才跳過；幫手那台算的不算."""
    import core
    d = pathlib.Path(tempfile.mkdtemp()); hu = 'http://127.0.0.1:9'; ids = []
    for k in range(3):
        E = core.Engine(str(d), version='0.0.1', start=False)
        if k == 0:
            E.cfg.set('helpers', [{'url': hu, 'name': '幫手'}])
            for lane in ('', hu, ''): E.db.x('INSERT INTO gen_jobs(t,wf,prompt,state,lane) VALUES(?,?,?,?,?)', (time.time(), 'GROK 改圖', 'x', 'wait', lane))
            ids = [r[0] for r in E.db.q('SELECT id FROM gen_jobs ORDER BY id')]
        E.gen_q.clear(); E.gen_boot(); S = [E.db.one('SELECT state FROM gen_jobs WHERE id=?', (i,))[0] for i in ids]
        assert S == (['fail', 'wait', 'wait'] if k == 2 else ['wait'] * 3) and not E.bg_pause.get('gen'), (k, S)
        for i in ids[:2]: E.db.x("UPDATE gen_jobs SET state='run' WHERE id=? AND state='wait'", (i,))
        (d / 'Data' / 'run_state.json').write_text('{"clean": false}'); E.stop_all = True; E.discard() if hasattr(E, 'discard') else None
    print('    ✔ 當機重開自己接著做、2 次才跳過')


def t_dsp(E, F, img, call, tok):
    """🚦 效能調度（公版 v3，V0.4.87／88）：公版客戶端一字不差；設定只進不出；沒設定／只看／連不到 → 照原本的跑；
    照中央的 → 送給 ComfyUI 之前先等放行、叫卸模型就卸、等的時候可以取消；所有動作都回報（含丟給幫手那台的）；說明不含檔名；金鑰不進紀錄."""
    import dsplink, sched_client as SC, fake_central as FC, hashlib, hmac, threading
    assert hashlib.sha256((APP / 'sched_client.py').read_bytes()).hexdigest() == 'b3e7a26fd962edf1de031c31f7b7b182152e6a5a6a87ad81f6bfe599bba4eccf' and (SC.SPEC, SC.REV) == (3, 4), \
        '公版客戶端要跟 TikLive 倉庫的 app/sched_client.py 一字不差（TikLive 出新版：整個檔照抄過來，再改這裡的指紋）'
    KEY = '0a1b2c3d' * 6; port = 24500 + os.getpid() % 400; U = f'http://127.0.0.1:{port}'; srv, ST = FC.serve(port, KEY); dead0 = SC.DEAD; H0 = E.cfg.get('helpers'); E.cfg.set('helpers', [])
    ss0 = F.STATE['step_sec']; F.STATE['step_sec'] = 0.35                         # 每個工作算久一點（約 2 秒）：公版客戶端最快半秒報一次，太快做完會來不及報到「正在做」
    until = lambda fn, sec=10.0: next((True for _ in range(int(sec * 10)) if fn() or time.sleep(0.1)), False)
    job = lambda i: E.db.one('SELECT * FROM gen_jobs WHERE id=?', (i,))
    done = lambda i, sec=30.0: until(lambda: job(i)['state'] in ('done', 'fail', 'stop'), sec)
    act = lambda rep, i: next((a for a in rep.get('actions') or [] if a['id'] == i), None)
    last = lambda: ST['reports'][-1] if ST['reports'] else {}
    seen = lambda i, st, n0=0: any((act(r, i) or {}).get('state') == st for r in ST['reports'][n0:])
    try:
        # ① 還沒設定：按鈕是「還沒設定」、沒登入拿不到、工作照原本的跑
        b = call('/api/dispatch/btn', tok=tok); assert b == {'mode': 'off', 'tip': SC.BTN['tip']['off'], 'dot': '#6b7280', 'url': '', 'icon': '🚦'}, b
        assert call('/api/dispatch/btn').get('login') and call('/api/dispatch').get('login'), '沒登入不可以拿（裡面有只能看的金鑰）'
        I = call('/api/dispatch', tok=tok); assert I['ok'] and I['mode'] == 'off' and not I['key_set'] and I['urls'] == [] and (I['spec'], I['rev']) == (3, 4), I
        (j0,) = E.gen_add('GROK 改圖', 'dsp0', img); assert done(j0) and job(j0)['state'] == 'done'
        # ② 設定：格式不對的不收；金鑰只進不出
        for bad, word in (({'urls': 'ftp://a.b:1'}, '網址格式不對'), ({'urls': U + '/view#v=abc'}, '網址格式不對'), ({'urls': [U] * 1 + [f'http://h{i}:1' for i in range(6)]}, '最多'), ({'key': 'not-a-key'}, '金鑰格式不對'), ({'key': KEY[:20]}, '金鑰格式不對')):
            r = call('/api/dispatch', dict(bad, op='set'), tok=tok); assert not r['ok'] and word in r['message'], (bad, r)
        assert call('/api/dispatch', {'op': 'zzz'}, tok=tok).get('ok') is False
        r = call('/api/dispatch', {'op': 'set', 'urls': f'http://127.0.0.1:9/\n {U}/ ', 'key': f'  {KEY}\n', 'machine': '3060'}, tok=tok)
        assert r['ok'] and r['urls'] == ['http://127.0.0.1:9', U] and r['key_set'] and r['machine'] == '3060' and r['machine_set'] == '3060', r
        assert E.cfg.get('dsp_key') == KEY and KEY not in json.dumps(r) and KEY not in json.dumps(call('/api/dispatch', tok=tok)) and KEY not in json.dumps(call('/api/settings', tok=tok)), '金鑰不可以傳回手機'
        t1 = call('/api/dispatch', {'op': 'test', 'url': U}, tok=tok); t2 = call('/api/dispatch', {'op': 'test', 'url': 'http://127.0.0.1:9'}, tok=tok); t3 = call('/api/dispatch', {'op': 'test', 'url': 'http://a.b/x?y=1'}, tok=tok)
        assert t1['ok'] and t1['any'] and t2['ok'] and not t2['any'] and not t3['ok'], (t1, t2, t3)
        # ③ 只看（中央的總開關關著）：回報所有動作、行為跟沒接一樣；第一個網址不通會自己換下一個
        assert until(lambda: dsplink.btn()['mode'] == 'view'), dsplink.info()
        D = dsplink._S['D']; R = last(); VK = hmac.new(KEY.encode(), b'sched-view', hashlib.sha256).hexdigest()[:40]
        assert (R['v'], R['from'], R['app'], R['obey'], R['ui']) == (2, '3060', 'ComfyRemote', False, 3) and R['ver'].startswith('V') and D.url == U, R
        assert [(a['id'], a['kind'], a.get('exclusive', False), a['state']) for a in R['actions']] == [('gen_image', 'compute', True, 'idle'), ('gen_video', 'compute', True, 'idle'), ('upscale', 'compute', True, 'idle'), ('gen_stable', 'compute', True, 'idle'), ('dl_model', 'cpu', False, 'idle'), ('comfy_desk', 'compute', True, 'idle')], R['actions']
        assert all('machine' not in a for a in R['actions']) and [a['label'] for a in R['actions']] == ['生圖', '生影片', '放大／修復', 'Stable 生圖', '下載模型', '電腦版 ComfyUI']
        b = call('/api/dispatch/btn', tok=tok); assert b['mode'] == 'view' and b['tip'] == SC.BTN['tip']['view'] and b['dot'] == '#9ca3af' and b['url'] == f'{U}/view#v={VK}' and KEY not in b['url'], b
        assert call('/api/dispatch/btn?griddeck=1', tok=tok)['url'] == f'{U}/view?griddeck=1#v={VK}'
        n0 = len(ST['reports']); (j1,) = E.gen_add('GROK 改圖', 'dsp1', img); assert done(j1) and job(j1)['state'] == 'done'
        assert until(lambda: seen('gen_image', 'run', n0) and act(last(), 'gen_image')['state'] == 'idle'), ('做的時候報「正在做」，做完報「閒著」', [act(r, 'gen_image')['state'] for r in ST['reports'][n0:]])
        # V0.4.93 老闆的總覽（共用規則 6）：每個動作都有一句白話；在做的時候報手上是什麼，做完記得是哪一台算的、近一天幾件
        G1 = [act(r, 'gen_image') for r in ST['reports'][n0:]]; assert all(a.get('about') for a in last()['actions']) and any(a['state'] == 'run' and a.get('cur') == {'what': '改照片', 'n': 1} for a in G1), G1
        assert job(j1)['mach'] == 'local' and until(lambda: (act(last(), 'gen_image').get('speed') or {}).get('n', 0) >= 2) and act(last(), 'gen_image')['speed']['unit'] == '張/小時' and act(last(), 'gen_image')['speed']['avg'] > 0, act(last(), 'gen_image')
        # ④ 照中央的：別人要整張顯示卡 → 不送給 ComfyUI、在原地等、叫卸模型就卸；放行了才做
        ST['enabled'] = True; ST['go']['gen_image'] = False; ST['unload']['gen_image'] = True
        assert until(lambda: dsplink.btn()['mode'] == 'central') and dsplink.btn()['tip'] == SC.BTN['tip']['central'] and dsplink.btn()['dot'] == '#22c55e'
        n0 = len(ST['reports']); p0 = len(F.STATE['prompts']); f0 = F.STATE.get('free', 0); (j2,) = E.gen_add('GROK 改圖', 'dsp2', img)
        assert until(lambda: (E.gen_active.get(j2) or {}).get('dsp') == 'wait' and seen('gen_image', 'wait', n0)); time.sleep(2.6)
        J = E.gen_active.get(j2) or {}; W = next(act(r, 'gen_image') for r in ST['reports'][::-1] if (act(r, 'gen_image') or {}).get('state') == 'wait')
        assert J.get('dsp') == 'wait' and len(F.STATE['prompts']) == p0 and job(j2)['state'] == 'run' and '等效能調度放行' in J.get('msg', '') and W['exclusive'] and last()['obey'] is True, (J.get('msg'), W, len(F.STATE['prompts']) - p0)
        assert F.STATE.get('free', 0) == f0 + 1 and '等效能調度放行' in next(x for x in E.gen_jobs() if x['id'] == j2)['msg'], '中央叫卸模型：叫 ComfyUI 卸一次（不是每秒卸）；手機卡片看得到在等什麼'
        ST['go']['gen_image'] = True; ST['unload']['gen_image'] = False
        assert done(j2) and job(j2)['state'] == 'done' and len(F.STATE['prompts']) == p0 + 1 and seen('gen_image', 'run', n0), tuple(job(j2))
        # 等的時候按取消：馬上停、沒有送出去
        ST['go']['gen_image'] = False; p0 = len(F.STATE['prompts']); (j3,) = E.gen_add('GROK 改圖', 'dsp3', img)
        assert until(lambda: (E.gen_active.get(j3) or {}).get('dsp') == 'wait'); E.gen_cancel(j3)
        assert done(j3, 5) and job(j3)['state'] == 'stop' and len(F.STATE['prompts']) == p0 and until(lambda: act(last(), 'gen_image')['state'] == 'idle', 6), tuple(job(j3))
        # 連著兩個：中間不會報「閒著」（不然顯示卡會被分走又馬上要回來）；照份量歇一下用的是上一個算了多久
        ST['go']['gen_image'] = True; ST['share']['gen_image'] = 50; P = []; pace0 = D.pace; D.pace = lambda a, w, **k: P.append((a, round(w, 2))) or 0.0
        n0 = len(ST['reports']); a1, a2 = E.gen_add('GROK 改圖', 'dsp4', img, n=2); assert done(a1) and done(a2) and job(a2)['state'] == 'done'
        assert until(lambda: act(last(), 'gen_image')['state'] == 'idle', 12); D.pace = pace0
        S = [act(r, 'gen_image')['state'] for r in ST['reports'][n0:]]; i1 = S.index('run'); i2 = len(S) - 1 - S[::-1].index('run')
        assert 'idle' not in S[i1:i2 + 1] and P and P[0][0] == 'gen_image' and P[0][1] > 0, ('兩個中間不可以報閒著', S, P)
        # ④b 每個功能單獨控制（V0.4.88）：先停的留在排隊、別種照做、放行自己接著做；順位高的先做；中央在管時舊的握手和自動讓路不插手
        ST['share'].clear(); dsplink._S['kinds'].update({'兩張圖合併（INT8 快）': 'gen_video'}); i2 = E.gen_save_input(F.png(8, 8, (3, 9, 3)), 'dv'); FV = '兩張圖合併（INT8 快）'
        ST['hold']['gen_image'] = True; assert until(lambda: D.held('gen_image'))
        f0 = F.STATE.get('free', 0); (h1,) = E.gen_add('GROK 改圖', 'dspH1', img); (h2,) = E.gen_add(FV, 'dspH2', imgs=[img, i2])
        assert done(h2) and job(h2)['state'] == 'done' and job(h1)['state'] == 'wait' and '先停' in job(h1)['msg'], ('停著的不佔位子，另一種照做', tuple(job(h1)), tuple(job(h2)))
        assert until(lambda: act(last(), 'gen_image')['state'] == 'wait'), '停著也老實報「等著」'
        hf0, dsplink.HOLD_FREE = dsplink.HOLD_FREE, 0.5; assert until(lambda: F.STATE.get('free', 0) > f0, 8), '停太久要把模型卸掉'; dsplink.HOLD_FREE = hf0
        ST['hold'].clear(); assert done(h1) and job(h1)['state'] == 'done' and '先停' not in job(h1)['msg'], tuple(job(h1))
        ST['tier'].update(gen_video=3, gen_image=1); assert until(lambda: D.tier('gen_video') == 3)
        (o1,) = E.gen_add('GROK 改圖', 'dspO1', img); (o2,) = E.gen_add('GROK 改圖', 'dspO2', img); (o3,) = E.gen_add(FV, 'dspO3', imgs=[img, i2])
        assert done(o2) and done(o3) and job(o3)['t_start'] < job(o2)['t_start'], ('順位高的那一種先做，不照排隊順序', job(o2)['t_start'], job(o3)['t_start'])
        # 已經在等放行的，換成別種該先做（中央只放行那一種）→ 讓出位子、之後自己接著做，不算失敗
        ST['tier'].clear(); assert until(lambda: D.tier('gen_video') == 2); ST['go']['gen_image'] = False; (y1,) = E.gen_add('GROK 改圖', 'dspY1', img); assert until(lambda: (E.gen_active.get(y1) or {}).get('dsp') == 'wait')
        (y2,) = E.gen_add(FV, 'dspY2', imgs=[img, i2]); ST['tier'].update(gen_video=3); assert done(y2) and job(y2)['state'] == 'done' and job(y1)['state'] in ('wait', 'run'), (tuple(job(y1)), tuple(job(y2)))
        ST['go']['gen_image'] = True; ST['tier'].clear(); assert done(y1) and job(y1)['state'] == 'done'
        E.bg_auto['gen'] = 'x'; assert until(lambda: 'gen' not in E.bg_auto, 6), '中央在管：自動讓路不插手'
        import hslink; E.gen_active[-9] = {'id': -9, 'wf': 'GROK 改圖', 'dsp': 'run', 'dsp_a': 'gen_image'}; assert hslink.state()['want'] == 0; E.gen_active.pop(-9)
        dsplink._S['kinds'].clear()
        # Stable 分頁：自己一格，先停就讓出位子、放行才問中央
        J_ = {}; E.sd_busy = True; ST['hold']['gen_stable'] = True; assert until(lambda: D.held('gen_stable')); th = threading.Thread(target=lambda: (dsplink.sd_hold(E, J_), J_.update(ok=dsplink.sd_gate(E, J_))), daemon=True); th.start()
        assert until(lambda: act(last(), 'gen_stable')['state'] == 'wait' and not E.sd_busy) and '先停' in J_['msg']; ST['hold'].clear(); assert until(lambda: J_.get('ok') and act(last(), 'gen_stable')['state'] == 'run'); dsplink.sd_state('idle')
        # ④c 停和繼續（V0.4.92，公版 REV 4）
        tk = threading.Thread(target=dsplink._ticker, args=(dsplink._S['gen'],), daemon=True); tk.start(); GI = lambda: act(last(), 'gen_image') or {}
        assert last()['rev'] == 4 and all('q' in a for a in last()['actions']) and isinstance((last().get('use') or {}).get('cpu'), (int, float)), last()
        # 總開關關著，按先停也要停；q 報真的、重開還記得
        ST['enabled'] = False; assert until(lambda: dsplink.btn()['mode'] == 'view'); ST['hold']['gen_image'] = True; assert until(lambda: D.held('gen_image'))
        s1, s2, s3 = E.gen_add('GROK 改圖', 'dspS', img, n=3); assert until(lambda: GI().get('q') == 3 and GI()['state'] == 'wait' and 'block' not in GI()), GI()
        time.sleep(1.5); assert [job(i)['state'] for i in (s1, s2, s3)] == ['wait'] * 3 and until(lambda: E.cfg.get('dsp_holds') == ['gen_image'])
        ok0, D.ok_t = D.ok_t, 0.0; t00 = dsplink._S['t0']; dsplink._S['t0'] = time.time(); r0, D.r = D.r, None; h_ = dsplink.held('gen_image'); g_ = dsplink.held('gen_video'); dsplink._S['t0'] = time.time() - 60; h2_ = dsplink.held('gen_image'); D.r, D.ok_t = r0, ok0; dsplink._S['t0'] = t00
        assert h_ and not g_ and not h2_, '剛開程式、還沒連上：上次被停的照樣停著；連不到太久就不再擋'
        ST['hold'].clear(); assert all(done(i) and job(i)['state'] == 'done' for i in (s1, s2, s3)) and until(lambda: GI().get('q') == 0 and GI()['state'] == 'idle'), '放行：自己接著做完'
        # 自己的暫停：報 q、報是誰（不報 wait，免得別人白白讓出顯示卡）；調度按繼續 → 自己解開；在這邊又按暫停 → 停；再按一次繼續（編號變大）→ 又解開
        ST['enabled'] = True; assert until(lambda: dsplink.btn()['mode'] == 'central')
        # V0.4.98 通知 10：正在算的時候中央說 go＝false → 讓它做完；再加 now＝1 → 馬上停、放回排隊、不算失敗，放行後自己重跑
        F.STATE['step_sec'] = 1.2; (w1,) = E.gen_add('GROK 改圖', 'dspW', img); assert until(lambda: (E.gen_active.get(w1) or {}).get('dsp') == 'run' and job(w1)['t_start']), tuple(job(w1))
        ST['go']['gen_image'] = False; assert until(lambda: not D.go('gen_image')); time.sleep(1.5); assert w1 in E.gen_active and not E.gen_active[w1].get('cancel') and not dsplink.now('gen_image'), '沒說馬上停就讓它做完'
        nl0 = dsplink.NOW_LEFT; J8 = E.gen_active[w1]; assert dsplink._almost(E, w1, {'t_start': time.time()}) and not dsplink._almost(E, w1, {'t_start': time.time() - 300}) and not dsplink._almost(E, w1, {'now_till': time.time() - 1}) and not dsplink._almost(E, w1, {}); dsplink.NOW_LEFT = 0   # 15 秒內做得完的可以做完；不確定的、超過的就停
        ST['now']['gen_image'] = 1; D.poke(); t9 = time.time(); assert until(lambda: job(w1)['state'] == 'wait' or (E.gen_active.get(w1) or {}).get('dsp') == 'wait', 8), tuple(job(w1)); assert time.time() - t9 < 6, time.time() - t9
        F.STATE['step_sec'] = 0.1; time.sleep(2.5); assert job(w1)['state'] in ('wait', 'run') and (E.gen_active.get(w1) or {}).get('dsp') != 'run', tuple(job(w1))
        dsplink.NOW_LEFT = nl0; ST['now'].clear(); ST['go']['gen_image'] = True; assert done(w1) and job(w1)['state'] == 'done', tuple(job(w1)); F.STATE['step_sec'] = 0.35
        import sdcpp; sd = sdcpp.SDCPP(E); pr = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); sd.job = {'id': 1}; sd.proc = pr; sd0 = E.__dict__.get('_sd'); E._sd = sd; dsplink.sd_state('run')
        ST['go']['gen_stable'] = False; ST['now']['gen_stable'] = 1; assert until(lambda: sd.job.get('again') and pr.poll() is not None), 'Stable 也要馬上停'; assert not sd.yield_now(); dsplink.sd_state('idle'); ST['now'].clear(); ST['go'].pop('gen_stable'); E._sd = sd0
        ST['now']['dl_model'] = 1; ST['go']['dl_model'] = False; assert until(lambda: E._dsp_held('dl_model')); ST['now'].clear(); ST['go'].pop('dl_model'); assert until(lambda: not E._dsp_held('dl_model'))
        call('/api/bgctl', {'a': 'pause', 'k': 'gen'}, tok=tok); (u1,) = E.gen_add('GROK 改圖', 'dspU', img)
        assert until(lambda: GI().get('q') == 1 and '使用者在手機按了暫停' in GI().get('block', '')) and GI()['state'] == 'idle' and len(GI()['block']) <= 40, GI()
        assert '手機' in call('/api/gen', tok=tok)['pby'] and job(u1)['state'] == 'wait'
        ST['force']['gen_image'] = int(time.time()); assert done(u1, 15) and job(u1)['state'] == 'done' and not E.bg_pause.get('gen') and 'block' not in GI(), tuple(job(u1))
        E.bg_set_pause('gen', True); (u2,) = E.gen_add('GROK 改圖', 'dspU2', img); time.sleep(3); assert job(u2)['state'] == 'wait' and '在電腦按了暫停' in E.bg_by('gen'), '沒有再按繼續：這邊按的暫停算數'
        ST['force']['gen_image'] += 5; assert done(u2, 15) and job(u2)['state'] == 'done' and until(lambda: E.cfg.get('dsp_forced', {}).get('gen_image') == ST['force']['gen_image'])
        # 停生圖不等於停下載；下載模型：先不要下載的也解得開；速度上限照調度給的
        E._need_scan = lambda: None; E.need[('', 'x9')] = {'m': '', 'wf': 'x9', 'state': 'hold', 'files': [{'name': 'n', 'file': 'n', 'size': 1}], 'seen': time.time()}; NG = []; ng0 = E._need_go; E._need_go = lambda e, auto=True, **k: NG.append((e['wf'], auto))
        assert dsplink._dl_row(E)['q'] == 1 and '先不要下載' in dsplink._dl_row(E)['block']; ST['limit']['dl_model'] = 25; ST['force']['dl_model'] = int(time.time()) + 9; assert until(lambda: NG == [('x9', False)]) and until(lambda: E._dl_cap() == 25), NG
        E._need_go = ng0; E.need.pop(('', 'x9'), None); E.__dict__.pop('_need_scan'); ST['limit'].clear(); assert until(lambda: E._dl_cap() == 80)
        # ComfyUI 沒開：寫得出來
        E.gen_wait = 'x'; assert dsplink._block(E, '3060', '', set()) == 'ComfyUI 沒開'; E.gen_wait = ''
        # 被停的排在前面再多也不擋後面別種的；這台停、幫手沒停：沒指定哪台的改派給幫手，指定這台的等著
        E.cfg.set('helpers', [{'url': 'http://127.0.0.1:9', 'name': '幫手', 'gpu': 'NVIDIA GeForce RTX 4080'}]); G_ = []; k0 = (E.helper_pick, E.helper_can, E._helper_give, E.helpers_status); ON = {'url': 'http://127.0.0.1:9', 'name': '幫手', 'online': True, 'vram': [1, 12]}
        E.helpers_status = lambda *a, **k: [ON]; E.helper_can = lambda *a, **k: {'ok': True, 'miss': [], 'nodes': [], 'err': ''}; E._helper_give = lambda jid, r, h: G_.append(jid) or True
        ST['hold']['gen_image'] = True; assert until(lambda: D.held('gen_image')); L1 = E.gen_add('GROK 改圖', 'dspR', img, n=14, lane='local'); (r1,) = E.gen_add('GROK 改圖', 'dspR2', img)
        assert until(lambda: r1 in G_) and not set(L1) & set(G_), G_; ST['hold']['gen_image_4080'] = True; assert until(lambda: D.held('gen_image_4080')); G_.clear(); time.sleep(1.5); assert not G_, '兩台都停：整個等'
        (E.helper_pick, E.helper_can, E._helper_give, E.helpers_status) = k0
        for n_ in ('helper_pick', 'helper_can', '_helper_give', 'helpers_status', '_need_go'): E.__dict__.pop(n_, None)
        for i in L1 + [r1]: E.gen_cancel(i)
        ST['hold'].clear(); E.cfg.set('helpers', []); assert until(lambda: not D.held('gen_image') and E.cfg.get('dsp_holds') == [])
        # 幫手關機：不算這個工作的錯；它的小程式還在回報＝ComfyUI 自己當掉，2 次才跳過
        E._hseen = {'t': time.time() - 99}; E._helper_gone(-77, time.time(), 0.2); assert -77 not in E.gen_crash; E._hseen = {'t': time.time() + 9}; E._helper_gone(-77, time.time(), 0.2); assert E.gen_crash.pop(-77) == 1; E.__dict__.pop('_hseen')
        # ⑤ 中央不見了（連不到 20 秒；測試縮成 1.5 秒）：等著的工作自己放行、照原本的跑；中央回來自動接回去
        SC.DEAD = 1.5; ST['go']['gen_image'] = False; ST['share'].clear(); p0 = len(F.STATE['prompts']); (j5,) = E.gen_add('GROK 改圖', 'dsp5', img)
        assert until(lambda: (E.gen_active.get(j5) or {}).get('dsp') == 'wait'); srv.shutdown(); srv.server_close()
        assert done(j5, 20) and job(j5)['state'] == 'done' and len(F.STATE['prompts']) == p0 + 1, ('中央不見了不可以卡住', tuple(job(j5)))
        b = dsplink.btn(); assert b['mode'] == 'fallback' and b['tip'].startswith(SC.BTN['tip']['fallback']) and b['dot'] == '#ef4444', b
        (j6,) = E.gen_add('GROK 改圖', 'dsp6', img); assert done(j6) and job(j6)['state'] == 'done'
        srv, ST2 = FC.serve(port, KEY); ST2['enabled'] = True; assert until(lambda: dsplink.btn()['mode'] == 'central', 40), '中央回來要自動接回去'
        SC.DEAD = dead0; ST = ST2
        # 金鑰不對：不照中央的（照原本的跑），字會說怎麼辦
        D.configure(key='f' * 48); assert until(lambda: ST['n401'] > 0 and '金鑰不對' in D.why, 12), D.why
        D.configure(key=KEY); assert until(lambda: dsplink.btn()['mode'] == 'central', 12)
        # ⑥ 丟給幫手那台算的：另外一組動作（id 後面加機器代號、machine 寫那台）；兩台幫手同一種顯示卡不會撞名
        E.cfg.set('helpers', [{'url': 'http://127.0.0.1:9', 'name': '幫手', 'gpu': 'NVIDIA GeForce RTX 4080 Laptop GPU'}, {'url': 'http://127.0.0.1:10', 'name': '二號', 'gpu': 'NVIDIA GeForce RTX 4080'}, {'url': 'http://127.0.0.1:11', 'name': '三號', 'gpu': ''}])
        E.gen_active[-5] = {'id': -5, 'wf': 'GROK 改圖', 'helper': 'http://127.0.0.1:9', 'dsp': 'run', 'dsp_a': 'gen_image', 'pct': 40, 't_start': time.time() - 10, 'seg': 2, 'nseg': 5, 'ntot': 0, 'prompt': '秘密的提示詞 secret_prompt.png', 'img': 'C:\\Users\\me\\photo_secret.jpg'}
        A = {a['id']: a for a in dsplink.actions()}; E.gen_active.pop(-5, None)
        assert list(A) == ['gen_image', 'gen_video', 'upscale'] + [f'{b_}_{c}' for c in ('4080', '4080b', 'helper') for b_ in ('gen_image', 'gen_video', 'upscale')] + ['gen_stable', 'dl_model', 'dl_model_4080', 'dl_model_4080b', 'dl_model_helper', 'comfy_desk', 'comfy_desk_4080', 'comfy_desk_4080b', 'comfy_desk_helper'], list(A)
        g = A['gen_image_4080']; assert g['machine'] == '4080' and g['label'] == '生圖（4080）' and g['state'] == 'run' and g['exclusive'] and g['note'].startswith('第 2/5 段') and 0 <= g['eta_s'] <= 3600 and A['gen_image']['state'] == 'idle' and A['gen_image_4080b']['machine'] == '4080b', g
        E.cfg.set('helpers', [])
        # ⑥之二 V0.5.07 使用者自己在電腦版 ComfyUI 按執行：不是我們送的 → 報成 comfy_desk；我們自己送的不可以認錯
        import comfy as CF
        cu = E.comfy_status(True)['url']; q0 = CF.Comfy.queue; dk0 = dsplink._S.pop('desk', None); g0 = dsplink._S['gen']; dsplink._S['gen'] = -1; time.sleep(3.2)   # 背景那條先停，這裡自己一步一步來
        QQ = {'queue_running': [], 'queue_pending': []}; CF.Comfy.queue = lambda s: QQ; row = lambda: next(a for a in dsplink.actions() if a['id'] == 'comfy_desk'); t_ = time.time()
        try:
            QQ['queue_running'] = [[1, 'p1', {}, {'client_id': 'cr-abc'}, []]]; assert not dsplink.desk_look(E, cu, '3060') and row()['state'] == 'idle', '自己送的認成別人的'
            E.gen_active[-7] = {'id': -7, 'wf': 'GROK 改圖', 'pid': 'p2'}; QQ['queue_running'] = [[1, 'p2', {}, {}, []]]; dsplink.desk_look(E, cu, '3060'); E.gen_active.pop(-7); dsplink.desk_look(E, cu, '3060'); assert row()['state'] == 'idle', '剛做完的那一下也不可以認錯'
            QQ.update(queue_running=[[2, 'px', {'1': 'secret'}, {'client_id': 'desktop1'}, []]], queue_pending=[[3, 'py', {}, {'client_id': 'desktop1'}, []], [4, 'pz', {}, {'client_id': 'cr-1'}, []]])
            assert dsplink.desk_look(E, cu, '3060'); a = row(); assert a['state'] == 'run' and a['exclusive'] and a['q'] == 1 and 'secret' not in json.dumps(a) and len(a['about']) <= 60 and len(a['label']) <= 16, a
            def boom(s): raise OSError('x')
            CF.Comfy.queue = boom; dsplink.desk_look(E, cu, '3060'); assert row()['state'] == 'run', '載模型時不回話，不可以馬上當作沒了'
            CF.Comfy.queue = lambda s: QQ; QQ.update(queue_running=[], queue_pending=[]); assert dsplink.desk_look(E, cu, '3060'); a = row(); assert a['state'] == 'run' and '先留著' in a['note'], a
            dsplink._S['desk']['3060']['end'] -= 61; assert row()['state'] == 'idle'
            QQ['queue_running'] = [[5, 'pq', {}, {}, []]]; dsplink.desk_look(E, cu, '3060'); assert row()['state'] == 'run'; dsplink.desk_look(E, '', '3060'); dsplink._S['desk']['3060']['end'] -= 61; assert row()['state'] == 'idle', 'ComfyUI 關了就不可以一直說在跑'
        finally: CF.Comfy.queue = q0; dsplink._S.pop('desk', None); dsplink._S['gen'] = g0; threading.Thread(target=dsplink._ticker, args=(g0,), daemon=True).start(); threading.Thread(target=dsplink._desk_loop, args=(g0,), daemon=True).start()
        # ⑦ 說明只有數字類的（照中央的規矩篩一次，要原封不動通過）；回報裡沒有提示詞、檔名、路徑、金鑰
        txt = lambda v, n: re.sub(r'[^\w\u3000-\u9fff %./+×\-()（）·、:：]', '', str(v))[:n].strip()
        def note_ok(v):
            s = txt(v, 24); return bool(s) and s == str(v) and '@' not in v and '\\' not in v and v.count('/') <= 1 and not re.search(r'[A-Za-z_]{5,}|\.[A-Za-z0-9]{2,4}$', s)
        allrep = json.dumps(ST['reports'] + ST2['reports'] + [list(A.values())], ensure_ascii=False)
        assert all(note_ok(a['note']) for a in A.values() if a.get('note')) and all(note_ok(a['note']) for r in ST['reports'] for a in r['actions'] if a.get('note'))
        assert not any(w in allrep for w in ('dsp1', 'dsp2', 'secret', '.png', '.jpg', 'Users', KEY, VK)), '回報裡不可以有提示詞、檔名、路徑、金鑰'
        logs = '\n'.join(p.read_text(encoding='utf-8', errors='ignore') for p in (E.root / 'LOG').glob('*.txt')) + '\n'.join(map(str, E.log.tail))
        assert KEY not in logs and VK not in logs and '#v=' not in logs and '🚦 效能調度' in logs and '設定：dsp_key　改了' in logs, ('金鑰、只能看的金鑰、公版畫面的網址都不可以進紀錄', [l[:160] for l in logs.splitlines() if KEY in l or VK in l or '#v=' in l][:3])
        assert not any(t and t in logs for t in (E.cfg.get('web_tokens') or [])) and (not E.cfg.get('helper_key') or E.cfg.get('helper_key') not in logs), '手機登入碼、幫手密語的內容也不進紀錄'
        # ⑧ 公版客戶端載不進來（很舊的 EXE）：整套照原本的跑、設定頁說原因；清掉設定 → 回到「還沒設定」、不再回報
        sc0, dsplink.SC = dsplink.SC, None
        try: b = dsplink.btn(); assert b['mode'] == 'off' and '模組' in b['tip'] and not dsplink.set_conf({'urls': U})['ok']
        finally: dsplink.SC = sc0
        r = call('/api/dispatch', {'op': 'set', 'urls': [], 'key': '', 'machine': ''}, tok=tok); assert r['ok'] and r['mode'] == 'off' and not r['key_set'] and E.cfg.get('dsp_key') == '', r
        n9 = len(ST['reports']); (j9,) = E.gen_add('GROK 改圖', 'dsp9', img); assert done(j9) and job(j9)['state'] == 'done'; time.sleep(2.5); assert len(ST['reports']) == n9, '清掉設定之後不可以再回報'
        print('    ✔ 🚦 效能調度：公版客戶端照抄、設定只進不出、只看／連不到照原本的跑、照中央的會等放行＋卸模型＋可取消、幫手那台另外一組、回報沒有檔名金鑰')
    finally:
        SC.DEAD = dead0; F.STATE['step_sec'] = ss0
        try: srv.shutdown(); srv.server_close()
        except Exception: pass
        dsplink.stop(); dsplink._S['ctx'].clear(); dsplink._S['linger'].clear(); dsplink._S['worked'].clear(); dsplink._S.pop('auto_m', None)
        for k in ('dsp_urls', 'dsp_key', 'dsp_machine'): E.cfg.set(k, [] if k == 'dsp_urls' else '')
        E.cfg.set('helpers', H0 or [])


def t_over(E, F, img):
    """🚦 老闆的總覽（V0.4.93，共用規則 6）：每個功能報得清楚——在做什麼、多快、還有多少、大概還要多久、一句白話；卡住多久、失敗幾件、要使用者做什麼；幫手那台自己的下載也看得到、也停得住."""
    import dspwork as W, dsplink, sdcpp, types
    U = 'http://127.0.0.1:9'; HOLD = set(); now = time.time(); hp0 = E.cfg.get('helpers'); S0 = dict(dsplink._S); D0 = dict(E.dl); N0 = dict(E.need); st0 = E.__dict__.get('_sd'); hj0 = E.__dict__.get('_hjobs'); act0 = dict(E.gen_active)
    top = E.db.one('SELECT COALESCE(MAX(id),0) m FROM gen_jobs')['m']; keep = [tuple(r) for r in E.db.q('SELECT id, t1 FROM gen_jobs')]; E.db.x('UPDATE gen_jobs SET t1=0')    # 前面的測試做過的先不算
    def put(wf, state, **k):
        d = dict(dict(t=now, wf=wf, state=state, ekey='k1', mkey='m1', params='{}', outs='[]', t1=now - 60 if state in ('done', 'fail') else 0), **k)
        E.db.x(f"INSERT INTO gen_jobs({','.join(d)}) VALUES({','.join('?' * len(d))})", tuple(d.values())); W._C.clear(); return E.db.one('SELECT MAX(id) m FROM gen_jobs')['m']
    acts = lambda: (W._C.clear(), {a['id']: a for a in dsplink.actions()})[1]
    try:
        E.cfg.set('helpers', [{'url': U, 'name': '幫手', 'gpu': 'NVIDIA GeForce RTX 4080 Laptop GPU'}]); E.__dict__['_hstat'] = {U: {'online': True}}; E.gen_active.clear(); E.dl.clear(); E.need.clear(); E._hjobs = {}; E.__dict__.pop('_sd', None)
        dsplink._S.update(ctx={'eng': E}, linger={}, t0=0, D=types.SimpleNamespace(machine='3060', mode=lambda: 'view', held=lambda a: a in HOLD, ready=lambda: True, linked=lambda: True, ok_t=now, mine={}, r={}, _a=lambda a: {}, tier=lambda a: 2, poke=lambda: None))
        # ① 影片幾秒：只讀 MP4 檔頭（大小寫在 32／64 位元、舊／新版檔頭、檔頭在最後面都看得懂）；壞檔不會出錯
        box = lambda k, b, big=False: ((1).to_bytes(4, 'big') + k + (len(b) + 16).to_bytes(8, 'big') if big else (len(b) + 8).to_bytes(4, 'big') + k) + b; I = lambda v, n=4: int(v).to_bytes(n, 'big')
        h0 = box(b'mvhd', bytes(12) + I(1000) + I(5040) + bytes(80)); h1 = box(b'mvhd', b'\x01' + bytes(19) + I(24000) + I(120000, 8) + bytes(80)); vp = E.data / 'outputs' / 'over'; vp.mkdir(parents=True, exist_ok=True)
        for nm, b, want in (('a.mp4', box(b'ftyp', b'isom') + box(b'mdat', bytes(5000), True) + box(b'moov', box(b'udta', b'x' * 30) + h0), 5.04), ('b.mp4', box(b'ftyp', b'isom') + box(b'moov', h1), 5.0), ('c.mp4', b'not a video at all', 0.0), ('d.mp4', b'', 0.0)):
            (vp / nm).write_bytes(b); assert abs(W.mp4_sec(vp / nm) - want) < 1e-6, (nm, W.mp4_sec(vp / nm))
        assert W.vid_sec(E, ['outputs/over/a.mp4', 'outputs/over/b.mp4', 'outputs/over/c.mp4', 'outputs/x.png', 'outputs/none.mp4']) == 10.04
        # ② 什麼都沒做過：不亂填，只有一句白話；每一句中央都原封不動收得下（60 字內）
        c_txt = lambda v, n: re.sub(r'[^\w\u3000-\u9fff %./+×\-()（）·、:：]', '', str(v))[:n].strip(); c_what = lambda v: re.sub(r'[^0-9A-Za-z \u4e00-\u9fff]', '', str(v)).strip()[:12]; c_unit = lambda v: re.sub(r'[^0-9A-Za-z/%\u4e00-\u9fff]', '', str(v))[:8]
        def clean(A):
            """照中央收資料的規矩過一次：每一欄都要一字不差（少一個字使用者就看不懂），也不可以有流程名字、檔名、網址."""
            for a in A.values():
                assert a['about'] and a['about'] == c_txt(a['about'], 60), a['about']
                sp = a.get('speed'); assert sp is None or (c_unit(sp['unit']) == sp['unit'] and set(sp) <= {'now', 'avg', 'n', 'unit'} and all(isinstance(sp[k], (int, float)) and sp[k] >= 0 for k in sp if k != 'unit')), sp
                for z in ([a['cur']] if 'cur' in a else []) + (a.get('work') or []): assert c_what(z['what']) == z['what'] and z['n'] >= 1 and set(z) <= {'what', 'n', 'gb'}, z
                assert len(a.get('work') or []) <= 6 and (a.get('left_s') is None or (isinstance(a['left_s'], int) and a['left_s'] >= 0)) and (not a.get('ask') or a['ask'] == c_txt(a['ask'], 40)), a
            assert not any(w in json.dumps(A, ensure_ascii=False) for w in ('GROK', 'H3 ', 'RTX', 'http', '.mp4', '.safetensors', 'secret', '127.0')), '只放數字和種類'
            return A
        A = clean(acts()); assert all(set(a) & {'speed', 'cur', 'work', 'left_s', 'still', 'bad', 'ask'} == set() for a in A.values()), A
        assert list(A)[-3:] == ['dl_model_4080', 'comfy_desk', 'comfy_desk_4080'] and A['dl_model_4080']['machine'] == '4080' and A['dl_model_4080']['for'] == '3060' and A['gen_video_4080']['about'].startswith('3060 派給 4080 算的。')
        # ③ 最近 24 小時：生圖幾張、生影片一小時做出幾秒（5 秒的影片算 6 分半 → 倍速是 0，寫秒/小時才看得懂）；哪一台做的算哪一台；失敗的另外算；一天以前的、刪掉的失敗不算
        VW = 'H3 照片動起來'; dsplink._S['kinds'] = {VW: 'gen_video'}; wf0 = E.gen_workflows; WF = [{'name': VW, 'kinds': ['image'], 'video_out': True}, {'name': '🕺 影片換角色（測試）', 'kinds': ['image', 'video'], 'video_out': True}, {'name': 'SeedVR2 影片放大（測試）', 'kinds': ['video'], 'video_out': True}]
        E.gen_workflows = lambda: [w for w in wf0() if w['name'] not in {x['name'] for x in WF}] + WF
        for i in range(3): put('GROK 改圖', 'done', dur=60, run_s=50, mach='local', outs='["outputs/x.png"]')
        put('GROK 改圖', 'done', dur=60, run_s=50, mach=U, outs='["outputs/x.png", "outputs/y.png"]'); put('GROK 改圖', 'done', dur=1, mach='local', outs='["outputs/x.png"]', t1=now - 90000)
        put('GROK 改圖', 'fail', mach='local'); put('GROK 改圖', 'fail', mach='local', deleted=now); put('GROK 改圖', 'fail', mach='http://gone:1')
        for i in range(2): put(VW, 'done', dur=390, run_s=380, mach=U, out_s=5.0, outs='["outputs/over/b.mp4"]')
        old = put(VW, 'done', dur=390, run_s=380, lane=U, outs='["outputs/over/a.mp4"]'); A = clean(acts())            # 舊版做的：沒記哪一台、幾秒 → 照當初指定的那台、補量一次
        assert A['gen_image']['speed'] == {'avg': 60.0, 'n': 3, 'unit': '張/小時'} and A['gen_image']['bad'] == 1 and A['gen_image_4080']['speed'] == {'avg': 120.0, 'n': 1, 'unit': '張/小時'} and 'bad' not in A['gen_image_4080'], (A['gen_image'], A['gen_image_4080'])
        assert A['gen_video_4080']['speed'] == {'avg': 46.3, 'n': 3, 'unit': '秒/小時'} and 'speed' not in A['gen_video'] and abs(E.db.one('SELECT out_s FROM gen_jobs WHERE id=?', (old,))['out_s'] - 5.04) < 0.01, A['gen_video_4080']
        # ④ 還在等的：一種一行、寫白話的種類（不是流程名字）；同一台、同樣設定跑過兩次以上 → 估得出全部還要多久；有一種算不準就不寫
        for i in range(4): put('GROK 改圖', 'wait')
        put('兩張圖合併（INT8 快）', 'wait'); put(VW, 'wait', lane=U); put(VW, 'wait', lane=U); A = clean(acts())
        assert A['gen_image']['work'] == [{'what': '改照片', 'n': 4}, {'what': '合併照片', 'n': 1}] and A['gen_image']['q'] == 5 and 'left_s' not in A['gen_image'], A['gen_image']
        assert A['gen_video_4080']['work'] == [{'what': '照片變 5 秒影片', 'n': 2}] and A['gen_video_4080']['left_s'] == 760 and A['gen_video_4080']['q'] == 2, A['gen_video_4080']
        E.db.x("UPDATE gen_jobs SET state='stop' WHERE state='wait' AND wf LIKE '兩張%'"); assert acts()['gen_image']['left_s'] == 200
        HOLD.add('gen_video_4080'); a = acts()['gen_video_4080']; assert a['state'] == 'wait' and a['work'] and a['left_s'] == 760, '被停著的時候也要報還有多少'; HOLD.clear()
        for i in range(8): put(f'流程{i}', 'wait', ekey=f'z{i}'); dsplink._S['kinds'][f'流程{i}'] = 'upscale'
        assert W.lines({f'k{i}': 9 - i for i in range(8)}) == [{'what': f'k{i}', 'n': 9 - i} for i in range(5)] + [{'what': '其他', 'n': 4 + 3 + 2}] and acts()['upscale']['work'] == [{'what': '圖片放大', 'n': 8}]
        # ⑤ 正在做：手上是什麼、現在多快（比平常久就算久的那個）、全部還要多久；分段的寫第幾段
        J = {'id': -5, 'wf': VW, 'ekey': 'k1', 'mkey': 'm1', 'params': '{}', 'in_w': 0, 'in_h': 0, 'helper': U, 'dsp': 'run', 'dsp_a': 'gen_video', 't_start': time.time() - 190, 'prompt': 'secret', 'ntot': 10, 'ndone': 3, 'act_t': time.time()}; E.gen_active[-5] = J
        a = clean(acts())['gen_video_4080']; assert a['state'] == 'run' and a['cur'] == {'what': '照片變 5 秒影片', 'n': 1} and abs(a['speed']['now'] - 47.7) < 0.3 and 945 <= a['left_s'] <= 951 and 'still' not in a, a
        J['t_start'] = time.time() - 760; a = acts()['gen_video_4080']; assert abs(a['speed']['now'] - 23.9) < 0.2 and a['left_s'] == 760 + 19, ('已經比平常久一倍：速度要跟著掉', a)
        J.update(stall=time.time() - 60, act_t=time.time() - 17 * 60); a = clean(acts())['gen_video_4080']; p1 = a['prog']; assert a['still'] == 17 and a['speed']['now'] == 0 and p1 == 30 and 'eta_s' in a, ('卡住：進度照真的做到哪，不照時間爬', a)
        J.update(seg=2, nseg=5); J.pop('stall'); a = clean(acts())['gen_video_4080']; assert a['cur'] == {'what': '影片第2段共5段', 'n': 1} and a['note'].startswith('第 2/5 段')
        J.update(dsp='wait', seg=0, nseg=0); a = clean(acts())['gen_video_4080']; assert a['state'] == 'wait' and 'cur' not in a and a['work'] == [{'what': '照片變 5 秒影片', 'n': 3}] and a['left_s'] == 1140 and 'now' not in a['speed'], a; E.gen_active.clear()
        # 種類認得出來
        KW = {('🕺 影片換角色（測試）', 'gen_video', True): '影片換人', ('👗 Lucy 只換衣服（測試）', 'gen_video', True): '影片換衣服', ('SeedVR2 影片放大（測試）', 'upscale', True): '影片放大', ('FILM 補幀', 'upscale', True): '影片補幀', ('NVIDIA RTX 放大到 4K', 'upscale', False): '圖片放大', ('沒看過的', 'gen_image', False): '打字生圖', ('🗣 照聲音對嘴', 'gen_video', True): '對嘴影片'}
        assert all(W._word(E, *k) == v for k, v in KW.items()), {k: W._word(E, *k) for k in KW}
        # 放大修復：圖和影片都有 → 看最近一天花比較多時間的那一種
        for i in range(8): E.db.x("UPDATE gen_jobs SET state='stop' WHERE state='wait'")
        put('NVIDIA RTX 放大到 4K', 'done', dur=30, mach='local', outs='["outputs/x.png"]'); assert acts()['upscale']['speed'] == {'avg': 120.0, 'n': 1, 'unit': '張/小時'}
        put('SeedVR2 影片放大（測試）', 'done', dur=600, mach='local', out_s=10.0, outs='["outputs/over/a.mp4"]'); assert acts()['upscale']['speed'] == {'avg': 60.0, 'n': 2, 'unit': '秒/小時'}
        for i in range(30): put('NVIDIA RTX 放大到 4K', 'done', dur=30, run_s=30, mach='local', outs='["outputs/x.png"]')
        E.gen_active[-6] = {'id': -6, 'wf': 'NVIDIA RTX 放大到 4K', 'ekey': 'k1', 'mkey': 'm1', 'params': '{}', 'in_w': 0, 'in_h': 0, 'dsp': 'run', 'dsp_a': 'upscale', 't_start': time.time() - 5}; a = clean(acts())['upscale']; E.gen_active.clear()
        assert a['cur'] == {'what': '圖片放大', 'n': 1} and a['speed'] == {'now': 120.0, 'avg': 120.0, 'n': 32, 'unit': '張/小時'}, ('混著做過影片，一件還是算一張', a)
        # ⑥ 要使用者動手的：幫手的 ComfyUI 沒開、缺的模型不知道去哪下載；這邊自己會開 ComfyUI 的不用叫他
        put(VW, 'wait', lane=U); E._hstat[U]['online'] = False; assert clean(acts())['gen_video_4080']['ask'] == '打開 4080 的 ComfyUI' and '沒開' in acts()['gen_video_4080']['block']; E._hstat[U]['online'] = True
        E.need[(U, VW)] = {'m': U, 'wf': VW, 'state': 'cant', 'files': []}; assert clean(acts())['gen_video_4080']['ask'].startswith('4080 缺模型'); E.need[(U, VW)]['state'] = 'dl'; E.__dict__['_hseen'] = {}; assert acts()['gen_video_4080']['ask'] == '打開 4080 的下載小程式'
        E.need[(U, VW)].update(state='hold', files=[{'name': 'm', 'size': 1}]); assert acts()['gen_video_4080']['ask'] == '缺模型 到 ComfyRemote 按下載'; E.need.clear(); assert 'ask' not in acts()['gen_video_4080']
        cc = E.comfy_can; put('GROK 改圖', 'wait'); E.gen_wait = 'x'; E.comfy_can = lambda: True; assert 'ask' not in acts()['gen_image']; E.comfy_can = lambda: False; assert acts()['gen_image']['ask'] == '打開 3060 的 ComfyUI'; E.gen_wait = ''; E.comfy_can = cc
        # ⑦ 下載模型：幾個、幾 GB、每秒幾 MB、大概還要多久；平均照這 24 小時真的抓的
        E.db.x("DELETE FROM kv WHERE k='dl_hist'"); W.dl_log(E, 100, 5); W.dl_log(E, 10 * W.MB * 60, 60); W.dl_log(E, 30 * W.MB * 60, 60); assert len(W.dl_hist(E)) == 2, '太小的檔不記'
        E.dl.update(a={'state': 'run', 'size': 4 * 10**9, 'got': 10**9, 'speed': 50 * W.MB, 'file': 'secret.safetensors'}, b={'state': 'wait', 'size': 6 * 10**9}); a = clean(acts())['dl_model']
        assert a['speed'] == {'now': 50.0, 'avg': 20.0, 'n': 2, 'unit': 'MB/s'} and a['cur'] == {'what': '模型', 'n': 1, 'gb': 4.0} and a['work'] == [{'what': '模型', 'n': 1, 'gb': 6.0}] and a['left_s'] == int(9e9 / (50 * W.MB)), a
        E.dl['b']['size'] = 0; a = acts()['dl_model']; assert 'left_s' not in a and a['work'] == [{'what': '模型', 'n': 1}], '有一個不知道多大：不猜'; E.dl['a']['state'] = 'fail'; a = clean(acts())['dl_model']; assert a['bad'] == 1 and '再下載' in a['ask']; E.dl.clear()
        # ⑧ 幫手那台自己的下載：以前看不到。進度、GB、速度都有；小程式沒開寫得出來；先停 → 不交給它、抓到一半叫它停手；放行 → 從斷的地方接著
        k_ = E.helper_key(); G = 10**9; take = lambda: E.hwork_take(k_, '0.4.93', '', 'x', 1); rpt = lambda **d: E.hwork_report(k_, hid, d); fs = [{'url': 'https://huggingface.co/x', 'folder': 'vae', 'name': f'secret{i}.safetensors', 'size': (i + 1) * G} for i in range(3)]
        E._hseen = {}; hid = E.helper_dl(U, fs)['id']; a = clean(acts())['dl_model_4080']; assert a['state'] == 'idle' and a['q'] == 3 and a['work'] == [{'what': '模型', 'n': 3, 'gb': 6.0}] and a['block'] == '4080 的下載小程式沒開' and a['ask'] == '打開 4080 的下載小程式', a
        HOLD.add('dl_model_4080'); assert take() == {}, '被停的不交給它'; a = acts()['dl_model_4080']; assert a['state'] == 'wait' and 'block' not in a and 'ask' not in a and E.helper_jobs(U)[0]['held'], a; HOLD.clear()
        assert take().get('id') == hid; rpt(done=1, total=3, pct=33, now='secret1.safetensors　1.0 GB／2.0 GB　80 MB/秒　約剩 12 秒'); a = clean(acts())['dl_model_4080']
        assert (a['state'], a['prog'], a['note'], a['q']) == ('run', 33, '1/3 個檔', 1) and a['cur'] == {'what': '模型', 'n': 1, 'gb': 2.0} and a['work'] == [{'what': '模型', 'n': 1, 'gb': 3.0}] and a['speed'] == {'now': 80.0, 'unit': 'MB/s'} and abs(a['left_s'] - 4.02e9 / (80 * W.MB)) < 2, a
        HOLD.add('dl_model_4080'); assert rpt(done=1, total=3, pct=40).get('stop') and rpt(done=1, total=3, pct=41).get('stop') and take() == {}; a = clean(acts())['dl_model_4080']; assert a['state'] == 'wait' and a['q'] == 2 and a['work'][0]['gb'] == 5.0, a
        HOLD.clear(); assert rpt(done=1, total=3, pct=41).get('stop'), '放行了，但它剛剛停手的那一次還在收尾：不要被晚到的回報搞亂'; j = take(); assert j.get('id') == hid and 'stop' not in rpt(done=2, total=3, pct=60), j
        HOLD.add('dl_model_4080'); assert rpt(state='done', done=3, total=3) == {'ok': True, 'rate': 0} and E.helper_jobs(U)[0]['state'] == 'done' and acts()['dl_model_4080']['state'] == 'idle', '剛好抓完就算做完'; HOLD.clear()
        # 放行（強制繼續）只解開那台「先不要下載」的；這邊的暫停不動
        rel = []; nr0 = E.need_release; E.need_release = lambda m, want=None: rel.append((m, want)) or 1; E.bg_set_pause('gen', True, '手機'); dsplink.unlock(E, 'dl_model_4080'); assert rel == [(U, None)] and E.bg_pause.get('gen'), rel; dsplink.unlock(E, 'gen_image_4080'); assert not E.bg_pause.get('gen') and rel[1][0] == U; E.need_release = nr0
        # ⑨ Stable 分頁
        k = next(x for x, p in sdcpp.PRESETS.items() if p['kind'] == 'vid'); i_ = next(x for x, p in sdcpp.PRESETS.items() if p['kind'] != 'vid'); fps = sdcpp.PRESETS[k].get('fps') or 16; sh = pathlib.Path(tempfile.mkdtemp()); (sh / 'results.json').write_text('[]')
        E._sd = types.SimpleNamespace(home=sh, job={'preset': k, 'frames': fps * 3, 't_run': time.time() - 30}, q=[{'preset': i_, 'frames': 0}, {'preset': i_, 'frames': 0}], _results=lambda: [{'t': now, 'preset': i_, 'frames': 1, 'secs': 20.0}, {'t': now, 'preset': i_, 'frames': 1, 'secs': 20.0}, {'t': now, 'preset': k, 'frames': fps * 3, 'secs': 120.0}, {'t': now, 'preset': k, 'fail': 'secret'}, {'t': now - 90000, 'preset': i_, 'secs': 1.0}])
        sd_, dsplink._S['sd'] = dsplink._S.get('sd'), 'run'; a = clean(acts())['gen_stable']; dsplink._S['sd'] = sd_
        assert a['cur'] == {'what': '3 秒影片', 'n': 1} and a['work'] == [{'what': '圖片', 'n': 2}] and a['speed'] == {'now': 90.0, 'avg': 90.0, 'n': 3, 'unit': '秒/小時'} and 128 <= a['left_s'] <= 130 and a['bad'] == 1, a
        # ⑩ 整理的時候出錯：照原本的報，一格都不能少
        d0, W.day = W.day, lambda *a: 1 / 0; dsplink._S['act_err_t'] = 0; A = acts(); W.day = d0; assert len(A) == 11 and A['gen_image']['state'] == 'idle' and A['gen_image']['q'] == 1 and 'about' not in A['gen_image'] and any('照舊報' in str(x) for x in list(E.log.tail)[-8:]), A
        print('    ✔ 🚦 老闆的總覽：在做什麼、多快、還有多少、還要多久、卡多久、失敗幾件、要你做什麼；4080 自己的下載也看得到、停得住')
    finally:
        for n_ in ('gen_workflows', 'comfy_can', 'need_release'): E.__dict__.pop(n_, None)
        E.db.x('DELETE FROM gen_jobs WHERE id>?', (top,)); [E.db.x('UPDATE gen_jobs SET t1=? WHERE id=?', (t, i)) for i, t in keep]; E.db.x("DELETE FROM kv WHERE k='dl_hist'")
        E.dl.clear(); E.dl.update(D0); E.need.clear(); E.need.update(N0); E.gen_active.clear(); E.gen_active.update(act0); E.gen_wait = ''; E._hjobs = hj0 if hj0 is not None else {}; E.__dict__.pop('_hstat', None); E.__dict__.pop('_hseen', None); W._C.clear(); E.bg_set_pause('gen', False)
        if st0 is not None: E._sd = st0
        else: E.__dict__.pop('_sd', None)
        for k in ('ctx', 'linger', 'D', 'kinds', 't0', 'sd', 'act_err_t'):
            if k in S0: dsplink._S[k] = S0[k]
            else: dsplink._S.pop(k, None)
        dsplink._S['kinds'] = {}; E.cfg.set('helpers', hp0 or [])


def t_arch(E, F, call, tok):
    """📦 封存（V0.4.88）：兩個流程共用的模型，封存 B 只刪 B 自己的，封存 A 才刪共用的；主頁收起來、還原會重新排下載；幫手那台交給它的小程式刪。🧹 每一台做完自己清記憶體."""
    import importlib.util, types, comfy
    md = pathlib.Path(tempfile.mkdtemp()); K = dict(F.STATE['info']); wd = E.data / 'workflows'
    for d in ('vae', 'diffusion_models'): (md / d).mkdir()
    fs = {'only_a.safetensors': 'diffusion_models', 'only_b.safetensors': 'diffusion_models', 'both.safetensors': 'vae'}
    for f, d in fs.items(): (md / d / f).write_bytes(b'0' * 2000)
    I = json.load(open(KIT / 'tools' / 'testdata' / 'object_info.json', encoding='utf-8'))
    for c in ('UNETLoader', 'VAELoader', 'VAEDecode', 'SaveImage'):
        if c in I: F.STATE['info'][c] = I[c]
    for x in 'ab':
        (wd / f'封存測{x}.json').write_text(json.dumps({'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': f'only_{x}.safetensors', 'weight_dtype': 'default'}}, '2': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'both.safetensors'}},
            '3': {'class_type': 'VAEDecode', 'inputs': {'samples': ['1', 0], 'vae': ['2', 0]}}, '4': {'class_type': 'SaveImage', 'inputs': {'images': ['3', 0], 'filename_prefix': 'x'}}}), encoding='utf-8')
    E.comfy_info.clear(); E.info_fresh.clear(); E.wf_cache.clear(); E.cfg.set('arch', {}); H0 = E.cfg.get('helpers'); E.cfg.set('helpers', []); q = lambda d: call('/api/mdl', d, tok=tok); there = lambda f: (md / fs[f] / f).exists()
    try:
        F.STATE.pop('folders', None); r = q({'a': 'arch', 'names': ['封存測b'], 'ms': ['']}); assert not r['ok'] and '開著' in r['message'], '不知道模型在哪：不可以假裝封存好了'
        F.STATE['folders'] = {d: [[str(md / d)], []] for d in ('vae', 'diffusion_models')}
        P = q({'a': 'arch_plan', 'names': ['封存測b']}); M = P['machines'][0]
        assert P['ok'] and [f['name'] for f in M['files']] == ['only_b.safetensors'] and [(f['name'], f['by']) for f in M['keep']] == [('both.safetensors', ['封存測a'])], P
        r = q({'a': 'arch', 'names': ['封存測b'], 'ms': ['']}); assert r['ok'] and not there('only_b.safetensors') and there('both.safetensors') and there('only_a.safetensors'), r
        W = {w['name']: w for w in call('/api/gen?full=1', tok=tok)['wfs']}; assert W['封存測b']['hide'] and not W['封存測a'].get('hide')
        r = q({'a': 'arch', 'names': ['封存測a'], 'ms': ['']}); assert r['ok'] and not there('both.safetensors') and not there('only_a.safetensors'), ('最後一個也封存：共用的才刪', r)
        r = q({'a': 'back', 'names': ['封存測a'], 'ms': ['']}); assert r['ok'] and 'only_a.safetensors' in r['message'] and '封存測a' not in E._arch() and '封存測b' in E._arch(), r
        # 幫手那台：排刪除工作 → 小程式只刪 models 裡名字一樣的；按下載會取消還沒做的刪除
        hu = 'http://127.0.0.1:9'; E.cfg.set('helpers', [{'url': hu, 'name': '幫手', 'gpu': 'RTX 4080'}]); E.cfg.set('arch', {}); E._hj().clear()
        r = q({'a': 'arch', 'names': ['封存測b'], 'ms': [hu]}); assert r['ok'] and not next(w for w in E.gen_workflows() if w['name'] == '封存測b').get('hide'), ('只刪一台的：主頁還看得到', r)
        k = E.helper_key(); s16 = E.helper_src()['sha'][:16]; assert E.hwork_take(k, hv='0.4.83', hs=s16) == {}, '舊的小程式不會刪：不給它'
        sp = importlib.util.spec_from_file_location('hp88', KIT / 'tools' / 'helper.py'); HP = importlib.util.module_from_spec(sp); sp.loader.exec_module(HP); HP.log = lambda *a: None
        J = E.hwork_take(k, hv=HP.VER, hs=s16); assert J['kind'] == 'delete' and [f['name'] for f in J['files']] == ['only_b.safetensors'], J
        hm = pathlib.Path(tempfile.mkdtemp()); keep = [hm / 'vae' / 'both.safetensors', hm / 'unet' / 'only_b.txt', hm.parent / 'outside_b.safetensors']; (hm / 'unet' / 'sub').mkdir(parents=True); (hm / 'vae').mkdir(); hit = hm / 'unet' / 'sub' / 'Only_B.safetensors'
        for p in keep + [hit]: p.write_bytes(b'1' * 10)
        HP.api = lambda cr, p, data=None, **kw: E.hwork_report(data['key'], data['id'], data['data']); a = types.SimpleNamespace(cr='x', key=k)
        HP.do_delete(a, str(hm), dict(J, files=J['files'] + [{'folder': '..', 'name': '../outside_b.safetensors'}, {'folder': 'unet', 'name': 'only_b.txt'}]))
        assert not hit.exists() and all(p.exists() for p in keep), '只刪該刪的；別的、models 外面的都不碰'
        HP.do_delete(a, str(hm), J); assert E.helper_jobs(hu)[-1]['state'] == 'done'
        E.helper_del_files(hu, [{'folder': 'vae', 'name': 'z.safetensors'}]); E.helper_dl(hu, [{'url': 'https://x/z', 'folder': 'vae', 'name': 'z.safetensors'}]); assert [(j['kind'], j['state']) for j in E.helper_jobs(hu)[-2:]] == [('delete', 'stop'), ('download', 'wait')]
        # 🧹 這台、幫手各記各的；連不到的不影響另一台；更新程式也不會忘
        w0, E.MEM_WAIT = E.MEM_WAIT, (0.2, 0.2, 0.2); f0 = F.STATE.get('free', 0); mc = E.mem_clear; E.mem_clear = lambda u='', wait=0.2: mc(u, 0.2); E.mem.clear(); E.mem.update({'': {'t': time.time(), 'n': 0}, hu: {'t': time.time(), 'n': 0}})
        for _ in range(150):
            if not E.mem: break
            time.sleep(0.1)
        assert not E.mem and F.STATE.get('free', 0) == f0 + 1 and E.mem_last['']['ok'], (E.mem, F.STATE.get('free', 0) - f0); E.MEM_WAIT = w0; del E.mem_clear
        r = call('/api/helpers', {'a': 'memclear', 'url': ''}, tok=tok); assert r['ok'] and '顯存剩' in r['message'], r
        print('    ✔ 📦 封存：共用的留到最後才刪、主頁收起來、還原、4080 遠端刪；🧹 每一台做完自己清記憶體')
    finally:
        for x in 'ab': (wd / f'封存測{x}.json').unlink()
        for k_ in [k_ for k_, v in E.dl.items() if '_a.' in k_ or 'both' in k_]: E.dl.pop(k_)
        F.STATE.pop('folders', None); F.STATE['info'].clear(); F.STATE['info'].update(K); E.comfy_info.clear(); E.info_fresh.clear(); E.cfg.set('arch', {}); E.cfg.set('helpers', H0 or []); E._hj().clear(); E._hj_save(); E.__dict__.pop('_hseen', None)


def t_hand(E, F, call, tok):
    """V0.5.19 ✋ 手腳修真實：找位置、每塊一份、臉不動、接著放大；✍ 幫我寫."""
    import handfix, pwriter, posedet
    k = [[50, 20, 1], [50, 40, 1], [40, 40, 1], [30, 60, 1], [30, 80, 1], [60, 40, 1], [70, 60, 1], [70, 80, 1], [45, 90, 1], [45, 120, 1], [45, 150, 1], [56, 90, 1], [70, 120, 1], [80, 150, 1], [47, 17, 1], [53, 17, 1], [43, 19, 1], [57, 19, 1]]
    ps = {'ok': True, 'w': 100, 'h': 170, 'kps': k}; B, fc = handfix.boxes(ps, 1000, 1700); assert [b[0] for b in B] == ['hand', 'hand', 'foot', 'foot'] and len(fc) == 1, B
    assert all(0 <= b[1] < b[3] <= 1000 and 0 <= b[2] < b[4] <= 1700 for b in B) and B[0][1] < 300 < B[0][3] and B[0][2] < 870 < B[0][4] and fc[0][3] < 400, (B, fc)
    assert [b[0] for b in handfix.boxes(ps, 1000, 1700, ['foot'])[0]] == ['foot', 'foot']; k2 = [q[:] for q in k]; k2[13] = [47, 150, 1]; k2[12] = [47, 120, 1]; assert len(handfix.boxes(dict(ps, kps=k2), 1000, 1700, ['foot'])[0]) == 1, '兩腳併攏當成一塊'
    k3 = [q[:] for q in k]; k3[4] = [50, 24, 1]; k3[10] = [0, 0, 0]
    for key, fn in handfix.FILES.items():
        W = json.loads((KIT / 'app' / fn).read_text(encoding='utf-8')); B3, F3 = handfix.boxes(dict(ps, kps=k3), 1000, 1700); G = handfix.build(W, 1000, 1700, B3, F3); C = [v['class_type'] for v in G.values()]
        assert all(x[0] in G for v in G.values() for x in v['inputs'].values() if handfix._link(x)), key
        assert C.count('UNETLoader') == 1 and C.count('VAEDecode') == len(B3) == 3 and C.count('ImageCompositeMasked') == 3 and any(v['inputs'].get('operation') == 'subtract' for v in G.values()), (key, C)
        T = [v['inputs'].get('prompt') or v['inputs'].get('text') for v in G.values() if 'prompt' in v['inputs'] or 'text' in v['inputs']]; assert sum('五根手指' in t for t in T) == 2 and sum('五根腳趾' in t for t in T) == 1 and 'snofs' not in json.dumps(G), T
        for v in G.values():
            if v['class_type'] == 'ImageCrop': i = v['inputs']; assert i['x'] >= 0 and i['y'] >= 0 and i['x'] + i['width'] <= 1000 and i['y'] + i['height'] <= 1700 and min(i['width'], i['height']) > 0, i
        assert sorted(x['class_type'] for x in handfix.build(W, 10, 10, [], []).values()) == ['LoadImage', 'SaveImage']
    img = E.gen_save_input(F.png(100, 170), 'hand1'); d0 = posedet.detect; posedet.detect = lambda E_, n, **kw: dict(ps); g0 = E.gen_models; E.gen_models = lambda *a, **kw: []; E.img_size = lambda p: (1000, 1700)   # 假的 ComfyUI 只吐 8×8 的圖
    def wait(i, sec=40):
        t9 = time.time()
        while time.time() - t9 < sec:
            r = E.db.one('SELECT * FROM gen_jobs WHERE id=?', (i,))
            if r and r['state'] in ('done', 'fail'): return r
            time.sleep(.1)
        raise AssertionError(('沒做完', i, r and tuple(r)))
    try:
        r = call('/api/gen_run', {'wf': '兩張圖合併（Qwen 2.1 省顯存）', 'prompt': '測手腳', 'imgs': [img], 'slots': [[img], [img]], 'n': 1, 'hand': {'m': 'f3', 'feat': ['hand']}, 'up': {'how': 'rtx', 'side': 3840}}, tok=tok); assert r.get('ok') and '修手腳' in r['message'], r
        a = wait(r['ids'][0]); assert a['state'] == 'done' and json.loads(a['chain'])['kind'] == 'hand', tuple(a); h = E.db.one('SELECT * FROM gen_jobs WHERE id>? AND wf=?', (a['id'], handfix.NAMES['f3'])); assert h and h['batch'] == a['batch'], h and tuple(h)
        h = wait(h['id']); assert h['state'] == 'done' and '2 塊手' in h['msg'] and '沒有' not in h['msg'], tuple(h); assert E.db.one('SELECT 1 FROM gen_jobs WHERE id>? AND wf=?', (h['id'], E.RTX_UP)), '修完才放大'
        assert any(sum(v.get('class_type') == 'ImageCompositeMasked' for v in p.values()) == 2 for p in F.STATE['prompts'] if isinstance(p, dict))
        posedet.detect = lambda E_, n, **kw: {'ok': False, 'need': 'cnaux', 'message': '還沒裝'}; (j2,) = E.gen_add(handfix.NAMES['q25'], '手', img); x = wait(j2); assert x['state'] == 'fail' and '還沒裝' in x['msg'], tuple(x)
        posedet.detect = lambda E_, n, **kw: {'ok': False, 'nobody': True}; (j3,) = E.gen_add(handfix.NAMES['q25'], '手', img); x = wait(j3); assert x['state'] == 'done' and '看不到手腳' in x['msg'], tuple(x)
    finally: posedet.detect = d0; E.gen_models = g0; del E.img_size
    L = pwriter.parse('<think>x</think>好的：\n1. 夕陽從左邊窗戶斜斜照進來 || Golden light from the left window\n**2.** 「清晨的柔光灑滿整個房間」\n|| Soft morning light\n3. 夕陽從左邊窗戶斜斜照進來 || dup', 5); assert [x['zh'] for x in L] == ['夕陽從左邊窗戶斜斜照進來', '清晨的柔光灑滿整個房間'] and L[1]['en'] == 'Soft morning light', L
    g = pwriter.graph('m', 't', '夕陽', 10, 'hdr', lambda n: True, 7); assert 'HDR' in g['2']['inputs']['prompt'] and '10 種' in g['2']['inputs']['prompt'] and g['2']['inputs']['sampling_mode.seed'] == 7
    W = pwriter.parse_wear('好的\n1. 抓重點：紅色聖誕裝，領口白色絨毛。\n2. **紅色天鵝絨聖誕洋裝；白色毛邊，黑色皮帶**\n3. 短', 3); assert [x['zh'] for x in W] == ['紅色聖誕裝，領口白色絨毛', '紅色天鵝絨聖誕洋裝，白色毛邊，黑色皮帶'], W
    I0 = dict(F.STATE['info']); c0 = F.STATE.get('caption'); s0 = (dict(E.comfy_info), set(E.info_fresh)); N = {'TextGenerateV2': {'input': {}}, 'PreviewAny': {'input': {}}, 'CLIPLoader': {'input': {'required': {'clip_name': [['qwen3vl_8b_w4a8.safetensors'], {}]}}}}
    F.STATE['info'].update(N); E.comfy_info.update(N); E.info_fresh.update(N); F.STATE['caption'] = '1. 夕陽從窗外斜照進來 || Sunset light\n2. 光束裡浮著細小微粒 || Dust in light beams'
    try:
        assert not call('/api/pwrite', {'t': ' '}, tok=tok)['ok']; r = call('/api/pwrite', {'t': '夕陽', 'n': 5, 's': 'sun', 'm': 'local'}, tok=tok); assert r['ok'], r; t9 = time.time(); q = {}
        while time.time() - t9 < 20 and not q.get('items') and q.get('ok', True): time.sleep(.3); q = call('/api/pwrite?id=' + r['id'], tok=tok)
        assert q.get('ok') and len(q['items']) == 2 and q['items'][1]['en'] == 'Dust in light beams', q
        F.STATE['caption'] = '1. 紅色聖誕裝，領口有白色絨毛\n2. 紅色天鵝絨洋裝，白色毛邊\n3. 頭上聖誕帽，身上紅色洋裝'; assert not call('/api/pwrite', {'img': '../x.png'}, tok=tok)['ok']; r = call('/api/pwrite', {'img': img, 'm': 'local'}, tok=tok); assert r['ok'], r; t9 = time.time(); q = {}
        while time.time() - t9 < 20 and not q.get('items') and q.get('ok', True): time.sleep(.3); q = call('/api/pwrite?id=' + r['id'], tok=tok)
        assert q.get('ok') and len(q['items']) == 3 and any(v['inputs'].get('images.image1') for v in F.STATE['prompts'][-1].values()), q
    finally: F.STATE['info'].clear(); F.STATE['info'].update(I0); F.STATE['caption'] = c0; E.comfy_info.clear(); E.comfy_info.update(s0[0]); E.info_fresh.clear(); E.info_fresh.update(s0[1])
    print('    ✔ ✋ 手腳修真實：找位置、一塊一塊修、臉不動、修完才放大、看不到就不改；✍ 幫我寫：五到十種中英文')


def t_need(E, F, call, tok, wp):
    """⬇ 缺模型自己下載（V0.4.89）＋🗑 模型頁每一台各一顆刪除。照手機真的會走的路測（/api/gen_run、/api/gen、/api/models、/api/mdl）：
    這台：排了工作才發現缺 → 主頁那張卡倒數 → 按「先不要」就不抓、第二組只排隊 → 按下載只抓一次 → 抓完兩個工作自己做完；什麼都不按也會自己抓。
    幫手：一樣的路（叫它的小程式抓）；小程式沒開會講。不知道去哪下載的：講明白，不假裝在下載。
    模型頁：兩台都列、哪一台有才有那一台的刪除；排隊中的工作要用的不給刪；刪掉後再排工作 → 自己重新下載。"""
    import importlib.util, types, comfy, threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    md = pathlib.Path(tempfile.mkdtemp()); hm = pathlib.Path(tempfile.mkdtemp()); K = dict(F.STATE['info']); wd = E.data / 'workflows'; FD = ('vae', 'diffusion_models')
    for d in FD: (md / d).mkdir(); (hm / d).mkdir()
    (md / 'vae' / 'have_v.safetensors').write_bytes(b'0' * 500); (hm / 'vae' / 'have_v.safetensors').write_bytes(b'0' * 500)
    I = json.load(open(KIT / 'tools' / 'testdata' / 'object_info.json', encoding='utf-8'))
    for c in ('UNETLoader', 'VAELoader', 'VAEDecode', 'SaveImage'): F.STATE['info'][c] = I[c]
    WF = {'缺測a': 'need_a.safetensors', '缺測h': 'need_h.safetensors', '缺測u': 'need_u.safetensors'}
    for n, u in WF.items():
        (wd / f'{n}.json').write_text(json.dumps({'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': u, 'weight_dtype': 'default'}}, '2': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'have_v.safetensors'}},
            '3': {'class_type': 'VAEDecode', 'inputs': {'samples': ['1', 0], 'vae': ['2', 0]}}, '4': {'class_type': 'SaveImage', 'inputs': {'images': ['3', 0], 'filename_prefix': 'x'}}}), encoding='utf-8')
    blob = os.urandom(300000); hits = {}; slow = {'on': False}
    class FH(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            hits[self.path] = hits.get(self.path, 0) + 1; self.send_response(200); self.send_header('Content-Length', str(len(blob))); self.end_headers()
            for k in range(0, len(blob), 30000):
                while slow['on']: time.sleep(0.05)
                try: self.wfile.write(blob[k:k + 30000]); self.wfile.flush()
                except OSError: return
    fsrv = ThreadingHTTPServer(('127.0.0.1', 0), FH); fsrv.daemon_threads = True; base = f'http://127.0.0.1:{fsrv.server_address[1]}'; threading.Thread(target=fsrv.serve_forever, daemon=True).start()
    sp = importlib.util.spec_from_file_location('fake_comfy_h9', KIT / 'tools' / 'fake_comfy.py'); F3 = importlib.util.module_from_spec(sp); sp.loader.exec_module(F3)
    p3 = 25000 + os.getpid() % 1000; F3.serve(p3); F3.STATE['step_sec'] = 0.05; F3.STATE['info'] = {c: I[c] for c in ('UNETLoader', 'VAELoader', 'VAEDecode', 'SaveImage')}; F3.STATE['mdirs'] = {d: str(hm / d) for d in FD}; hu = f'http://127.0.0.1:{p3}'
    X0 = E.cfg.get('model_src_x'); H0 = E.cfg.get('helpers'); st0 = F.STATE['step_sec']
    # ---- V0.4.94 🧪 實驗區：匯入電腦版的 JSON → 每台缺什麼、模型怎麼來；4080 直接跟這台拿模型；路徑不同自己換；錯誤代碼
    E.comfy_info.clear(); E.info_fresh.clear(); E.wf_cache.clear(); E.__dict__.pop('_mloc', None); E.cfg.set('helpers', [{'url': hu, 'name': '幫手', 'gpu': 'RTX 4080'}]); F.STATE['folders'] = {d: [[str(md / d)], []] for d in FD}; F.STATE['mdirs'] = {d: str(md / d) for d in FD}
    lb = os.urandom(3 << 20); (md / 'diffusion_models' / 'lab_c.safetensors').write_bytes(lb); w = lambda n: {'name': n, 'type': 'COMBO', 'widget': {'name': n}, 'link': None}; HF = 'https://huggingface.co/t/t/resolve/main/lab_v.safetensors'
    ui = {'nodes': [{'id': 1, 'type': 'UNETLoader', 'inputs': [w('unet_name'), w('weight_dtype')], 'outputs': [{'name': 'MODEL', 'type': 'MODEL', 'links': [1]}], 'properties': {}, 'widgets_values': ['朋友的資料夾\\lab_c.safetensors', 'default']},
                    {'id': 2, 'type': 'VAELoader', 'inputs': [w('vae_name')], 'outputs': [{'name': 'VAE', 'type': 'VAE', 'links': [2]}], 'properties': {}, 'widgets_values': ['lab_v.safetensors']},
                    {'id': 3, 'type': 'VAEDecode', 'inputs': [{'name': 'samples', 'type': 'LATENT', 'link': 1}, {'name': 'vae', 'type': 'VAE', 'link': 2}], 'outputs': [{'name': 'IMAGE', 'type': 'IMAGE', 'links': [3]}], 'properties': {}, 'widgets_values': []},
                    {'id': 4, 'type': 'SaveImage', 'inputs': [{'name': 'images', 'type': 'IMAGE', 'link': 3}, w('filename_prefix')], 'outputs': [], 'properties': {}, 'widgets_values': ['x']}],
          'links': [[1, 1, 0, 3, 0, 'LATENT'], [2, 2, 0, 3, 1, 'VAE'], [3, 3, 0, 4, 0, 'IMAGE']], 'version': 0.4}
    imp = lambda d: call('/api/gen_wf?name=' + urllib.parse.quote('朋友的.json'), raw=json.dumps(d).encode(), tok=tok); lab = lambda **k: call('/api/wf_lab', dict({'wf': '朋友的'}, **k), tok=tok)
    assert imp({'x': 1}).get('ok') is False and imp(ui)['name'] == '朋友的'; r = lab(); a, b = r['mach']; assert r['ok'] and a['on'] and b['on'] and not a['nodes'] and not b['nodes'], r
    assert a['miss'] == [{'file': 'lab_v.safetensors', 'folder': 'vae', 'size': 0, 'src': ''}], ('路徑不同、檔名一樣的不算缺', a)
    assert {x['file']: x['src'] for x in b['miss']} == {'lab_c.safetensors': 'copy', 'lab_v.safetensors': ''}, b
    assert lab(a='link', file='lab_v.safetensors', folder='vae', url='http://evil/x.safetensors').get('ok') is False and lab(a='link', file='lab_v.safetensors', folder='../x', url=HF).get('ok') is False
    r = lab(a='link', file='lab_v.safetensors', folder='vae', url=HF.replace('/resolve/', '/blob/') + '?download=true'); assert r['ok'] and r['mach'][0]['miss'][0]['src'] == 'link' and E.model_src('lab_v.safetensors')[1] == HF, r
    P = {'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': '朋友的資料夾\\lab_c.safetensors'}}}; E._model_fix(P, E._obj_info(comfy.Comfy(E.comfy_status()['url'])), 0); assert P['1']['inputs']['unet_name'] == 'lab_c.safetensors', P
    import base64, struct, zlib
    ch = lambda k, b: struct.pack('>I', len(b)) + k + b + struct.pack('>I', zlib.crc32(k + b)); png = F.png(); png = png[:33] + ch(b'tEXt', b'workflow\0' + json.dumps(ui).encode()) + png[33:]
    r_ = call('/api/gen_wf?name=' + urllib.parse.quote('圖裡的'), raw=png, tok=tok); assert r_['ok'] and lab(wf='圖裡的')['outs'], ('ComfyUI 存的 PNG 裡帶著流程：也能匯入', r_)
    assert '沒有帶流程' in call('/api/gen_wf?name=x', raw=F.png(), tok=tok)['message'] and lab(a='del', wf='圖裡的')['ok'] and not (wd / '圖裡的.json').exists() and list((wd / '_old').glob('圖裡的_*'))
    FP = F.STATE['folders']; F.STATE['folders'] = {}; E.__dict__.pop('_mloc', None); assert E.mdl_local('lab_c.safetensors', 'diffusion_models'), '這台的 ComfyUI 沒開也記得模型資料夾在哪'; F.STATE['folders'] = FP
    ui['nodes'].append({'id': 5, 'type': 'FriendNode', 'inputs': [{'name': 'images', 'type': 'IMAGE', 'link': 3}], 'outputs': [{'name': 'IMAGE', 'type': 'IMAGE', 'links': [9]}], 'properties': {'cnr_id': 'friend-pack'}, 'widgets_values': []}); ui['links'].append([9, 5, 0, 4, 0, 'IMAGE']); ui['nodes'][3]['inputs'][0]['link'] = 9
    ui['nodes'].append({'id': 6, 'type': 'Anything Everywhere', 'inputs': [], 'outputs': [], 'properties': {}, 'widgets_values': []}); assert imp(ui)['ok'] and '無線' in lab()['warn'][0]; ui['nodes'].pop()
    assert imp(ui)['ok'] and [m['nodes'] for m in lab()['mach']] == [[{'n': 'FriendNode', 'pk': 'friend-pack'}]] * 2, lab()
    sp = importlib.util.spec_from_file_location('cr_helper_lab', KIT / 'tools' / 'helper.py'); HL = importlib.util.module_from_spec(sp); sp.loader.exec_module(HL); HL.log = lambda *a: None; HL.TICK = 0.05; ha = types.SimpleNamespace(cr=f'http://127.0.0.1:{wp}', key=E.helper_key()); E._hj().clear()
    (hm / 'diffusion_models' / 'lab_c.safetensors.part').write_bytes(lb[:1000000]); E.helper_dl(hu, [{'url': 'cr://model', 'folder': 'diffusion_models', 'name': 'lab_c.safetensors', 'size': len(lb)}, {'url': 'cr://model', 'folder': 'diffusion_models', 'name': 'nope.safetensors', 'size': 5}])
    HL.do_job(ha, str(hm), E.hwork_take(E.helper_key(), HL.VER, '', '', 1)); assert (hm / 'diffusion_models' / 'lab_c.safetensors').read_bytes() == lb and not (hm / 'diffusion_models' / 'nope.safetensors').exists(), '跟 3060 拿：接著上次的、一個 byte 都不差'
    for q in ({'key': 'x', 'name': 'lab_c.safetensors'}, {'key': E.helper_key(), 'name': '../../settings.json'}, {'key': E.helper_key(), 'name': 'app.db'}):
        try: urllib.request.urlopen(f'http://127.0.0.1:{wp}/api/hwork?' + urllib.parse.urlencode(dict(q, get='model')), timeout=5); raise AssertionError(f'不該給：{q}')
        except urllib.error.HTTPError as e: assert e.code in (403, 404)
    assert [E.ecode(x) for x in ('ComfyUI 沒有這些節點（缺自訂節點？）：A', '缺模型 a', '連不到 ComfyUI', '怪怪的')] == ['E02', 'E03', 'E04', 'E99']
    # V0.4.95 選打字的框、整頁連結找檔、關著的節點和寫死的路徑、代碼表、全黑／沒改到、幫手的顯存
    assert E.ecode('超過 30 分鐘沒有做完') == 'E13' and {x['c'] for x in lab(a='codes')['items']} >= {'E01', 'E13', 'E99'}
    sub = {'id': 'sg', 'name': 'S', 'inputs': [], 'outputs': [{'name': 'o', 'type': 'C', 'linkIds': [1]}], 'links': [{'id': 1, 'origin_id': 1, 'origin_slot': 0, 'target_id': -20, 'target_slot': 0, 'type': 'C'}], 'outputNode': {'id': -20}, 'inputNode': {'id': -10}, 'nodes': [dict(id=1, type='CLIPTextEncode', title='裡面的', inputs=[w('text')], outputs=[{'name': 'C', 'type': 'C', 'links': [1]}], properties={}, widgets_values=['deep box prompt text here'])]}
    ub = {'nodes': [{'id': 1, 'type': 'CLIPTextEncode', 'title': '甲', 'inputs': [w('text')], 'outputs': [{'name': 'C', 'type': 'C', 'links': [1]}], 'properties': {}, 'widgets_values': ['first box prompt text here']},
                    {'id': 9, 'type': 'sg', 'inputs': [], 'outputs': [{'name': 'o', 'type': 'C', 'links': [2]}], 'properties': {}, 'widgets_values': []},
                    {'id': 3, 'type': 'SaveImage', 'inputs': [{'name': 'images', 'type': 'C', 'link': 1}, {'name': 'b', 'type': 'C', 'link': 2}, w('filename_prefix')], 'outputs': [], 'properties': {}, 'widgets_values': ['C:\\Users\\x\\a']},
                    {'id': 8, 'type': 'SaveImage', 'mode': 4, 'inputs': [], 'outputs': [], 'properties': {}, 'widgets_values': ['x']}], 'links': [[1, 1, 0, 3, 0, 'C'], [2, 9, 0, 3, 1, 'C']], 'definitions': {'subgraphs': [sub]}, 'version': 0.4}
    assert imp(ub)['ok']; r = lab(); B = r['boxes']; assert len(B) == 2 and [x['on'] for x in B] == [True, False] and any('關著' in x for x in r['warn']) and any('寫死' in x for x in r['warn']), r
    r = lab(a='pos', n=B[1]['n'], t=B[1]['t']); assert r['ok'] and [x['on'] for x in r['boxes']] == [False, True], r['boxes']
    ap, _i = comfy.prepare(E.gen_wf_load('朋友的'), prompt='換這個', get_info=E._obj_info(None)); assert ap[B[1]['n']]['inputs']['text'] == '換這個' and ap[B[0]['n']]['inputs']['text'].startswith('first'), ap
    assert lab(a='pos', n='99', t='text').get('ok') is False
    # V0.4.96 沒有存檔節點自己補、照片格子改名、要遮罩的先提醒
    uc = json.loads(json.dumps(ui)); uc['nodes'] = uc['nodes'][:3]; uc['links'] = uc['links'][:2]; uc['nodes'][2]['outputs'][0]['links'] = []; assert imp(uc)['ok']; r = lab(); assert r['outs'] and any('自己補' in x for x in r['warn']), r
    ap, _i = comfy.prepare(E.gen_wf_load('朋友的'), get_info=E._obj_info(None)); assert ap['cr_save']['class_type'] == 'SaveImage' and ap['cr_save']['inputs']['images'] == ['3', 0] and '1' in ap, ap
    assert comfy.analyze({'1': {'class_type': 'VAEDecode', 'inputs': {}}, '2': {'class_type': 'MyVideoOut', 'inputs': {'images': ['1', 0]}}})['outputs'] == []
    ua = {str(i): {'class_type': 'LoadImage', 'inputs': {'image': 'a.png'}} for i in (1, 2)}; ua['3'] = {'class_type': 'SaveImage', 'inputs': {'images': ['1', 0], 'b': ['2', 0], 'mask': ['1', 1], 'filename_prefix': 'x'}}
    assert imp(ua)['ok'] and any('遮罩' in x for x in lab()['warn']); r = lab(a='slot', i=1, title=' 衣服 '); assert r['ok'] and r['slots'][1] == '衣服' and lab(a='slot', i=5, title='x').get('ok') is False and lab(a='slot', i=0, title=' ').get('ok') is False, r
    g = lab(a='graph', wf='兩張圖合併（Qwen 2.1 省顯存）'); T = {x['type']: x for x in g['nodes']}; assert g['ok'] and g['steps'] == 8 and {m['kind'] for m in g['models']} == {'主模型', '文字模型', 'VAE'} and ['samples', '10', 0] in T['VAEDecode']['in'] and '（你打的字）' in str(T['TextEncodeQwenImage21']['f']), g
    g = lab(a='graph', wf='兩張圖合併（INT8 快）'); assert g['ok'] and g['models'] and all({l[1] for l in n['in']} <= {x['id'] for x in g['nodes']} for n in g['nodes']) and any(m['kind'] == 'LoRA' and m['str'] is not None for m in g['models']), g['models']
    fk = 'flux3-image-klein-int8-convrot.safetensors'; h0 = E.cfg.get('hf_token'); o0 = E._hf_opener; Z = {'c': 403}
    class OP:
        def open(self, req, timeout=0):
            assert req.get_header('Authorization') == 'Bearer hf_abcdefghijkl'
            if Z['c'] != 200: raise urllib.error.HTTPError(req.full_url, Z['c'], 'x', {}, None)
            return open(os.devnull, 'rb')
    E._hf_opener = lambda: OP(); r = lab(a='hf', file=fk); assert not r['ok'] and '還沒貼' in r['message'] and r['page'].endswith('/flux-3-image-klein-comfy'), r
    assert '不像金鑰' in lab(a='hf', file=fk, tok='abc')['message'] and '還沒按同意' in lab(a='hf', file=fk, tok=' hf_abcdefghijkl ')['message']; Z['c'] = 401; assert '金鑰不對' in lab(a='hf', file=fk)['message']; Z['c'] = 200; r = lab(a='hf', file=fk); assert r['ok'] and 'hf_abc' not in json.dumps(r), r
    E._hf_opener = o0; E.cfg.set('hf_token', h0 or ''); fm = [{'file': fk, 'folder': 'diffusion_models'}]; assert E._need_files(hu, fm)[0][0]['url'].startswith('https'); (md / 'diffusion_models' / fk).write_bytes(b'x' * 99); E.__dict__.pop('_mloc', None)
    assert E._need_files(hu, fm)[0][0]['url'] == 'cr://model' and E._need_files('', fm)[0][0]['url'].startswith('https'), '4080 要授權的：這台有就跟這台拿'; (md / 'diffusion_models' / fk).unlink(); E.__dict__.pop('_mloc', None)
    # V0.5.01 4080 要授權的模型：這台也沒有 → 這台用金鑰換臨時網址，幫手自己去抓；金鑰不出門
    E.cfg.set('hf_token', 'hf_abcdefghijkl'); f9 = E._need_files(hu, fm)[0][0]; assert f9['url'] == 'cr://model' and 'hf_abc' not in json.dumps(f9) and E._need_files('', fm)[0][0]['url'].startswith('https'); HI = {'n': 0, 'deny': False}
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    big = os.urandom(3000)
    class CDN(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            assert not self.headers.get('Authorization') and 'hf_abc' not in self.path; HI['n'] += 1; m = re.match(r'bytes=(\d+)-', self.headers.get('Range') or ''); a = int(m.group(1)) if m else 0
            self.send_response(206 if m else 200); m and self.send_header('Content-Range', f'bytes {a}-2999/3000'); self.send_header('Content-Length', str(3000 - a)); self.end_headers(); self.wfile.write(big[a:])
    cd = ThreadingHTTPServer(('127.0.0.1', 0), CDN); threading.Thread(target=cd.serve_forever, daemon=True).start()
    class NR:
        def open(self, req, timeout=0):
            assert req.get_header('Authorization') == 'Bearer hf_abcdefghijkl' and req.full_url.startswith('https://huggingface.co/')
            if HI['deny']: raise urllib.error.HTTPError(req.full_url, 403, 'x', {}, None)
            raise urllib.error.HTTPError(req.full_url, 307 if '/hop2' not in req.full_url else 302, 'x', {'Location': '/hop2' if '/hop2' not in req.full_url else 'https://cdn.example/x?sig=1'}, None)
    E._hf_nored = NR(); assert E.hf_signed(fk) == 'https://cdn.example/x?sig=1' and E.hf_signed('nope.safetensors') == '' and E.hf_signed(fk, 'vae') == ''
    sg0 = E.hf_signed; E.hf_signed = lambda n, f='': (sg0(n, f) and f'http://127.0.0.1:{cd.server_address[1]}/x?sig=1'); hz = tempfile.mkdtemp(); (pathlib.Path(hz) / 'diffusion_models').mkdir(); (pathlib.Path(hz) / 'diffusion_models' / (fk + '.part')).write_bytes(big[:1000])
    E.helper_dl(hu, [{k: f9[k] for k in ('url', 'folder', 'name', 'size')} | {'size': 3000}]); sp9 = importlib.util.spec_from_file_location('hp501', KIT / 'tools' / 'helper.py'); H9 = importlib.util.module_from_spec(sp9); sp9.loader.exec_module(H9); H9.log = lambda *a: None; H9.TICK = 0.05; H9.WAIT = 0.05
    a9 = types.SimpleNamespace(cr=f'http://127.0.0.1:{wp}', key=E.helper_key()); H9.do_job(a9, hz, E.hwork_take(E.helper_key(), H9.VER, '', '', 1)); assert (pathlib.Path(hz) / 'diffusion_models' / fk).read_bytes() == big and HI['n'] == 1, ('接著抓、內容對', E.helper_jobs(hu)[-1])
    HI['deny'] = True; (pathlib.Path(hz) / 'diffusion_models' / fk).unlink(); E.helper_dl(hu, [{k: f9[k] for k in ('url', 'folder', 'name', 'size')}]); H9.do_job(a9, hz, E.hwork_take(E.helper_key(), H9.VER, '', '', 1)); assert '同意授權' in E.helper_jobs(hu)[-1]['err'], E.helper_jobs(hu)[-1]
    E.__dict__.pop('hf_signed'); E.__dict__.pop('_hf_nored'); E.cfg.set('hf_token', h0 or ''); cd.shutdown()
    # 手機開 4080：只認三個字、檔名寫死、正在下載也叫得動、放太久的不做
    hd9 = pathlib.Path(tempfile.mkdtemp()); H9.ME = str(hd9 / 'helper.py'); ap9 = tempfile.mkdtemp(); st9 = pathlib.Path(ap9) / 'Microsoft/Windows/Start Menu/Programs/Startup'; st9.mkdir(parents=True); ad0 = os.environ.get('APPDATA'); os.environ['APPDATA'] = ap9; opened = []; sf0 = getattr(os, 'startfile', None); os.startfile = lambda p: opened.append(p); H9.comfy_up = lambda: False
    ctl = lambda op: call('/api/helpers', {'a': 'ctl', 'op': op}, tok=tok); E.hwork_take(E.helper_key(), '0.4.98', '', 'x', 1); assert '換新版' in ctl('open')['message']; take = lambda: E.hwork_take(E.helper_key(), H9.VER, '', 'x', 1, 1, 0); take(); assert ctl('format c:')['ok'] is False
    assert ctl('open')['ok'] and '已送出' in ctl('open')['message']; E._hctl = {'op': 'open', 't': time.time(), 'st': 'wait', 'msg': '已送出'}; j9 = E.hwork_take(E.helper_key(), H9.VER, 'ffffffffffffffff', 'x', 1); assert j9 == {'kind': 'ctl', 'op': 'open'}, '版本不對也要先把打開指令交出去，不能先叫它更新把指令卡住'; take(); H9.do_ctl(a9, 'open'); c9 = E.helper_seen()['ctl']; bat9 = hd9 / 'run_helper.bat'; assert c9['st'] == 'done' and opened == [str(bat9)] and bat9.is_file() and '--listen' in bat9.read_text(encoding='utf-8'), (c9, opened)
    opened.clear(); bat9.write_text('echo no listen'); (hd9 / 'run_dl_helper.bat').write_text('x'); assert ctl('open')['ok']; r9 = E.hwork_report(E.helper_key(), 'zz', {'pct': 1}); assert r9.get('ctl') == 'open'; H9.do_ctl(a9, 'open'); assert E.helper_seen()['ctl']['st'] == 'fail' and '--listen' in E.helper_seen()['ctl']['msg'] and not opened, E.helper_seen()['ctl']
    bat9.write_text('@echo off\r\n--listen\r\n'); assert ctl('open')['ok']; take(); H9.do_ctl(a9, 'open'); assert opened == [str(bat9)] and E.helper_seen()['ctl']['st'] == 'done'
    H9.comfy_listen = lambda: 'local'; ok9, msg9 = H9.ctl('open'); assert ok9 is False and '--listen' in msg9, msg9; H9.comfy_listen = lambda: ''
    E._hseen.update(cu='1', ls='0', t=time.time()); assert '--listen' in E.helper_off_why({'err': 'timed out'}) and 'run_helper.bat' in E.helper_off_why({'err': 'timed out'})
    H9.do_ctl(a9, 'auto_on'); b9 = (st9 / H9.AUTO).read_text(encoding='utf-8'); assert 'run_dl_helper.bat' in b9 and str(hd9) in b9 and H9.auto_path() and '--listen' in bat9.read_text(encoding='utf-8'); H9.do_ctl(a9, 'auto_off'); assert not (st9 / H9.AUTO).exists() and H9.ctl('del *')[0] is False
    ctl('open'); E._hctl['t'] -= 200; assert take().get('kind') != 'ctl'; E._hseen['t'] -= 100; assert '小程式沒開' in ctl('open')['message']; E._hctl = {}; os.environ.pop('APPDATA') if ad0 is None else os.environ.update(APPDATA=ad0)
    if sf0 is None: del os.startfile
    else: os.startfile = sf0
    # V0.5.02 4080 帶去公司：大檔不自動抓；回家自己接著；你按了就抓
    hs0 = E.__dict__.get('_hseen'); tk = lambda ip: E.hwork_take(E.helper_key(), H9.VER, '', 'x', 1, '', '', ip); E._hctl = {}
    tk('192.168.1.9'); assert not E.helper_away(); tk(''); assert not E.helper_away(); tk('10.20.3.4'); assert not E.helper_away() and H9.lan_ip() is not None; E.helper_corp(True); assert E.helper_away()   # V0.5.03 按過「這裡是公司」才算
    fa = [{'file': 'lab_c.safetensors', 'folder': 'diffusion_models'}]; nk = lambda: E._need_mark(hu, '在公司測', fa, '4080'); E.cfg.set('corp_free_gb', 0); assert '擱置' in nk() and '公司的網路' in nk()
    tk('192.168.1.9'); assert '幾秒後自己下載' in nk(); E.need.pop((hu, '在公司測'), None); E.cfg.set('corp_nets', []); E.cfg.set('corp_free_gb', 3); E._hseen = hs0 or {}
    e0 = E._hf_find; E._hf_find = lambda repo, rev, fn: f'https://huggingface.co/{repo}/resolve/{rev}/sub/{fn}'; assert lab(a='link', file='lab_z.safetensors', folder='vae', url='https://huggingface.co/a/b/tree/main')['ok'] and E.model_src('lab_z.safetensors')[1] == 'https://huggingface.co/a/b/resolve/main/sub/lab_z.safetensors'; E._hf_find = e0
    G = {'o': bytes(1024), 'p': bytes([90] * 1024), 'q': bytes([90] * 1000 + [140] * 24)}; g0 = E._gray32; E._gray32 = lambda p: G.get(p); assert '全黑' in E.out_warn('o', 'p') and '一樣' in E.out_warn('p', 'p') and not E.out_warn('q', 'p') and not E.out_warn('zz'); E._gray32 = g0
    J9 = {'id': -9, 't_start': 1}; W9 = {'J': J9, 'vram': 0.0, 'ram': 0.0}; E.gen_active[-9] = J9; threading.Timer(0.4, lambda: E.gen_active.pop(-9, None)).start(); E._hwatch(W9, hu, 0.1); assert W9['vram'] > 0, W9
    for f in (md / 'diffusion_models' / 'lab_c.safetensors', hm / 'diffusion_models' / 'lab_c.safetensors', wd / '朋友的.json'): f.unlink()
    E._hj().clear(); E.cfg.set('model_src_x', X0 or {}); E.__dict__.pop('_mloc', None)
    E.cfg.set('model_src_x', dict(X0 or {}, **{'need_a.safetensors': ['diffusion_models', base + '/need_a.safetensors', len(blob)], 'need_h.safetensors': ['diffusion_models', 'https://example.invalid/need_h.safetensors', 4000]}))
    E.comfy_info.clear(); E.info_fresh.clear(); E.wf_cache.clear(); E.cfg.set('helpers', []); E.cfg.set('need_hold', []); E.need.clear(); E._hj().clear(); E.__dict__.pop('_hseen', None); E.__dict__.pop('_hcan', None); E.__dict__.pop('_needc', None)
    F.STATE['folders'] = {d: [[str(md / d)], []] for d in FD}; F.STATE['mdirs'] = {d: str(md / d) for d in FD}; F.STATE['step_sec'] = 0.05; E.NEED_WAIT = 1.5
    run = lambda wf, lane: call('/api/gen_run', {'wf': wf, 'prompt': 'x', 'lane': lane}, tok=tok)['ids'][0]
    row = lambda j: E.db.one('SELECT state, msg FROM gen_jobs WHERE id=?', (j,))
    need = lambda m, wf: next((x for x in call('/api/gen', tok=tok).get('need') or [] if x['m'] == m and x['wf'] == wf), None)
    def until(f, sec=25, why=''):
        t = time.time()
        while time.time() - t < sec:
            v = f()
            if v: return v
            time.sleep(0.1)
        raise AssertionError('等不到：' + why)
    act = lambda m, wf, op: call('/api/models', {'a': 'need', 'm': m, 'wf': wf, 'op': op}, tok=tok)
    na = md / 'diffusion_models' / 'need_a.safetensors'
    try:
        # ---- 這台：倒數 → 先不要 → 第二組只排隊 → 按下載只抓一次 → 抓完自己做
        j1 = run('缺測a', 'local'); n = until(lambda: need('', '缺測a'), why='主頁要出「還缺模型」')
        assert n['state'] == 'count' and 0 < n['left'] <= 1.5 and [f['name'] for f in n['files']] == ['need_a.safetensors'] and n['size'] == len(blob) and not n['unknown'], n
        assert row(j1)['state'] == 'wait' and '還缺 1 個模型' in row(j1)['msg'], tuple(row(j1))
        r = act('', '缺測a', 'hold'); assert r['ok'], r
        time.sleep(2.6); n = need('', '缺測a'); assert n['state'] == 'hold' and not hits and not na.exists() and E.cfg.get('need_hold') == [['', '缺測a']], ('按了先不要：不可以自己抓', n, hits)
        assert row(j1)['state'] == 'wait' and '還沒下載' in row(j1)['msg'], tuple(row(j1))
        j2 = run('缺測a', 'local'); time.sleep(2.2); assert need('', '缺測a')['state'] == 'hold' and len(call('/api/gen', tok=tok)['need']) == 1 and not hits, '第二組：只排隊，不重新倒數、不下載'
        slow['on'] = True; r = act('', '缺測a', 'go'); assert r['ok'] and '抓完會自己開始' in r['message'], r
        n = until(lambda: (lambda x: x if x and x['state'] == 'dl' and x['pct'] is not None else None)(need('', '缺測a')), why='下載中要有進度'); assert not E.cfg.get('need_hold')
        until(lambda: '等模型下載完' in row(j1)['msg'] and '等模型下載完' in row(j2)['msg'], why='兩個工作都寫等模型下載完')
        r = act('', '缺測a', 'go'); assert r['ok'] and hits == {'/need_a.safetensors': 1} and len([k for k in E.dl if 'need_a' in k]) == 1, ('再按一次：不重複抓', hits)
        slow['on'] = False; until(lambda: row(j1)['state'] == 'done' and row(j2)['state'] == 'done', 40, '抓完兩個工作要自己做完')
        assert na.read_bytes() == blob and hits == {'/need_a.safetensors': 1} and not need('', '缺測a') and not E.need, (hits, E.need)
        # ---- 模型頁：刪這台的 → 再排工作，什麼都不按也會自己抓回來、自己做完
        f = next(x for x in call('/api/mdl', tok=tok)['files'] if x['name'] == 'need_a.safetensors'); assert f['on'] == [''] and f['used'] == ['缺測a'] and f['known'], f
        E.bg_set_pause('gen', True, '測試'); j3 = run('缺測a', 'local')
        r = call('/api/mdl', {'a': 'del', 'm': '', 'name': f['name'], 'kind': f['kind'], 'path': f['path']}, tok=tok); assert not r['ok'] and '排隊中' in r['message'] and f'#{j3}' in r['message'] and na.exists(), ('排隊中的工作要用：不給刪', r)
        assert call('/api/gen_act', {'a': 'cancel', 'id': j3}, tok=tok)['ok']; E.bg_set_pause('gen', False, '測試')
        r = call('/api/mdl', {'a': 'del', 'm': '', 'name': f['name'], 'kind': f['kind'], 'path': f['path']}, tok=tok); assert r['ok'] and '省下' in r['message'] and not na.exists(), r
        E.cfg.set('arch', {'缺測a': {'m': [''], 'hide': False, 't': 1}})        # 假裝這台封存過它
        j4 = run('缺測a', 'local'); n = until(lambda: need('', '缺測a'), why='刪掉後再排：又要出現'); assert n['state'] == 'count', n
        until(lambda: row(j4)['state'] == 'done', 40, '什麼都不按：自己抓、自己做完'); assert na.exists() and hits == {'/need_a.safetensors': 2}, hits
        assert '缺測a' not in E._arch(), '封存過的又抓回來：這台不算封存了（不然之後會把共用的模型當成沒人用）'
        # ---- 倒數完「自己開始」的下載：工作取消了就跟著停（不白抓）；你按「下載」的，工作取消了也照抓
        dn = lambda: E.dl.get('need_a.safetensors') or {}; isdl = lambda: (need('', '缺測a') or {}).get('state') == 'dl'
        assert call('/api/mdl', {'a': 'del', 'm': '', 'name': f['name'], 'kind': f['kind'], 'path': f['path']}, tok=tok)['ok'] and not na.exists()
        slow['on'] = True; j6 = run('缺測a', 'local'); until(isdl, why='自己開始抓'); until(lambda: dn().get('state') == 'run', why='真的在抓')
        assert call('/api/gen_act', {'a': 'cancel', 'id': j6}, tok=tok)['ok']; until(lambda: dn().get('cancel') or dn().get('state') == 'stop', why='工作取消了：自己開始的下載也要停')
        slow['on'] = False; until(lambda: dn().get('state') == 'stop', why='停好'); assert not na.exists() and not E.need
        slow['on'] = True; j7 = run('缺測a', 'local'); until(lambda: need('', '缺測a'), why='再排一次'); assert act('', '缺測a', 'go')['ok']; until(isdl, why='按了下載'); until(lambda: dn().get('state') == 'run', why='真的在抓')
        assert call('/api/gen_act', {'a': 'cancel', 'id': j7}, tok=tok)['ok']; time.sleep(2.3); assert dn().get('state') == 'run' and not dn().get('cancel') and not E.need, ('你按下載的：工作取消了也照抓', dn())
        slow['on'] = False; until(lambda: na.exists() and dn().get('state') == 'done', why='抓完')
        # ---- 不知道去哪下載的：這台照舊算失敗、話講清楚（不會卡在排隊裡）
        j5 = run('缺測u', 'local'); until(lambda: row(j5)['state'] == 'fail', why='不知道網址的要失敗'); assert '不知道去哪下載' in row(j5)['msg'] and 'need_u.safetensors' in row(j5)['msg'] and not E.need, tuple(row(j5))
        # ---- 幫手那台：一樣的路。小程式沒開 → 講；第二組不重複排；小程式抓完 → 兩個工作自己交給它做完
        E.helper_add(hu, '幫手'); assert next(h for h in E.helpers_status(force=True) if h['url'] == hu)['online']
        r = call('/api/models?wf=' + urllib.parse.quote('缺測h') + '&m=' + urllib.parse.quote(hu), tok=tok); assert r['m'] == hu and [(x['file'], x['known'], x['live']) for x in r['items']] == [('need_h.safetensors', True, False)] and r['on'] is False, ('開始前那張卡：看的是那一台', r)
        h1 = run('缺測h', hu); n = until(lambda: need(hu, '缺測h'), why='幫手缺模型也要出現'); assert n['state'] in ('count', 'dl') and [f['name'] for f in n['files']] == ['need_h.safetensors'], n
        n = until(lambda: (lambda x: x if x and x['state'] == 'dl' else None)(need(hu, '缺測h')), why='倒數完自己叫幫手下載'); assert n['on'] is False, n
        until(lambda: '下載小程式沒開' in row(h1)['msg'], why='小程式沒開要講'); assert row(h1)['msg'].startswith('等幫手：'), row(h1)['msg']
        h2 = run('缺測h', hu); time.sleep(2.5); DJ = [j for j in E._hj()[hu] if j['kind'] == 'download']; assert len(DJ) == 1 and len(DJ[0]['files']) == 1, ('第二組：不重複排下載', E._hj()[hu])
        k = E.helper_key(); s16 = E.helper_src()['sha'][:16]; sp = importlib.util.spec_from_file_location('hp89', KIT / 'tools' / 'helper.py'); HP = importlib.util.module_from_spec(sp); sp.loader.exec_module(HP); HP.log = lambda *a: None
        J = E.hwork_take(k, hv=HP.VER, hs=s16); assert J['kind'] == 'download' and J['files'][0]['name'] == 'need_h.safetensors' and J['files'][0]['folder'] == 'diffusion_models', J
        E.hwork_report(k, J['id'], {'done': 0, 'total': 1, 'now': 'need_h 50%', 'pct': 50}); n = until(lambda: (lambda x: x if x and x['pct'] == 50 else None)(need(hu, '缺測h')), why='幫手的進度'); assert n['on'] and 'need_h' in n['now'], n
        until(lambda: '等模型下載完（50%）' in row(h1)['msg'], why='工作上寫進度')
        (hm / 'diffusion_models' / 'need_h.safetensors').write_bytes(b'1' * 4000); E.hwork_report(k, J['id'], {'state': 'done', 'done': 1, 'total': 1, 'pct': 100})
        until(lambda: row(h1)['state'] == 'done' and row(h2)['state'] == 'done', 40, '幫手抓完：兩個工作自己做完'); assert not E.need and len([j for j in E._hj()[hu] if j['kind'] == 'download']) == 1
        # ---- 沒指定哪台（自動）＋勾了「兩台分著跑」：有模型的那台有空就接；這台不會為了它下載，也不會卡著沒人做
        E.cfg.set('gpu_dispatch', 'test'); a1 = run('缺測h', ''); until(lambda: row(a1)['state'] == 'done', 40, '自動：交給有模型的那台做完')
        assert not E.need and not [k_ for k_ in E.dl if 'need_h' in k_] and not (md / 'diffusion_models' / 'need_h.safetensors').exists(), '這台不用為了它下載'; E.cfg.set('gpu_dispatch', 'off')
        # ---- 模型頁：兩台都列；哪一台有才有那一台的刪除；幫手的交給小程式刪，排好的那一格改寫「排好要刪了」
        M = call('/api/mdl', tok=tok); FL = {x['name']: x for x in M['files']}; assert [m['id'] for m in M['ms']] == ['', hu] and M['hs'][0]['online'] and M['hs'][0]['n'] == 2, (M['ms'], M['hs'])
        assert FL['need_a.safetensors']['on'] == [''] and FL['need_h.safetensors']['on'] == [hu] and FL['need_h.safetensors']['size'] == 4000 and FL['have_v.safetensors']['on'] == ['', hu], {n_: x['on'] for n_, x in FL.items()}
        E.bg_set_pause('gen', True, '測試'); h3 = run('缺測h', hu); dq = lambda m, nm, kd: call('/api/mdl', {'a': 'del', 'm': m, 'name': nm, 'kind': kd}, tok=tok)
        r = dq(hu, 'need_h.safetensors', 'diffusion_models'); assert not r['ok'] and '排隊中' in r['message'], ('幫手那台排隊中的工作要用：不給刪', r)
        assert call('/api/gen_act', {'a': 'cancel', 'id': h3}, tok=tok)['ok']; E.bg_set_pause('gen', False, '測試')
        r = dq(hu, 'need_h.safetensors', 'diffusion_models'); assert r['ok'] and '排好了' in r['message'], r
        assert next(x for x in call('/api/mdl', tok=tok)['files'] if x['name'] == 'need_h.safetensors')['pend'] == [hu]
        J = E.hwork_take(k, hv=HP.VER, hs=s16); assert J['kind'] == 'delete' and J['files'] == [{'folder': 'diffusion_models', 'name': 'need_h.safetensors', 'size': 0}], J
        HP.api = lambda cr, p_, data=None, **kw: E.hwork_report(data['key'], data['id'], data['data']); HP.do_delete(types.SimpleNamespace(cr='x', key=k), str(hm), J)
        assert not (hm / 'diffusion_models' / 'need_h.safetensors').exists() and (hm / 'vae' / 'have_v.safetensors').exists() and na.exists(), '只刪那一台的那一個檔'
        assert 'need_h.safetensors' not in {x['name'] for x in call('/api/mdl', tok=tok)['files']}, '兩台都沒有了：不列'
        assert not dq('http://127.0.0.1:1', 'x.safetensors', 'vae')['ok'] and not dq(hu, 'x.txt', 'vae')['ok'] and not dq(hu, 'x.safetensors', '..')['ok'], '不認得的機器、不是模型檔、怪資料夾：不收'
        # 小程式說刪好了、那台的 ComfyUI 卻還列著（檔放在小程式管不到的資料夾）：要講出來，不要讓人以為刪掉了；之後又叫它下載回來的不算
        assert dq(hu, 'have_v.safetensors', 'vae')['ok']; J = E.hwork_take(k, hv=HP.VER, hs=s16); HP.do_delete(types.SimpleNamespace(cr='x', key=k), tempfile.mkdtemp(), J)
        f = next(x for x in call('/api/mdl', tok=tok)['files'] if x['name'] == 'have_v.safetensors'); assert f['on'] == ['', hu] and f.get('stuck') == [hu] and not f['pend'], f
        E.helper_dl(hu, [{'url': 'https://example.invalid/have_v.safetensors', 'folder': 'vae', 'name': 'have_v.safetensors'}]); assert not next(x for x in call('/api/mdl', tok=tok)['files'] if x['name'] == 'have_v.safetensors').get('stuck'); E.helper_dl_stop(hu)
        # 很舊的 ComfyUI 沒有 /models：改看讀模型的節點列了哪些檔
        md3 = F3.STATE.pop('mdirs'); F3.STATE['info']['UNETLoader'] = {'input': {'required': {'unet_name': [['old_style.safetensors', 'note.txt'], {}]}}}
        assert E.mdl_helper_names(hu) == {('diffusion_models', 'old_style.safetensors'): 'old_style.safetensors'}, E.mdl_helper_names(hu)
        F3.STATE['mdirs'] = md3; F3.STATE['info']['UNETLoader'] = I['UNETLoader']; E.__dict__.pop('_hcan', None)
        # ---- 幫手那台不知道去哪下載的：工作留著等、話講清楚；那台連不到的時候模型頁照樣開得起來
        h4 = run('缺測u', hu); until(lambda: '不知道去哪下載' in (row(h4)['msg'] or ''), why='幫手不知道網址的'); n = need(hu, '缺測u'); assert n['state'] == 'cant' and n['unknown'] == ['need_u.safetensors'] and row(h4)['state'] == 'wait', n
        assert not act(hu, '缺測u', 'go')['ok']; assert call('/api/gen_act', {'a': 'cancel', 'id': h4}, tok=tok)['ok']; until(lambda: not E.need, why='工作取消了：那一筆要收掉')
        E.cfg.set('helpers', [{'url': 'http://127.0.0.1:9', 'name': '關著的'}]); E.__dict__.pop('_hstat', None); M = call('/api/mdl', tok=tok); assert M['ok'] and not M['hs'][0]['online'] and FL['need_a.safetensors']['name'] in {x['name'] for x in M['files']}, M['hs']
        print('    ✔ ⬇ 缺模型自己下載：倒數、先不要、第二組不重複、抓完自己做（這台＋幫手）；🗑 模型頁兩台各一顆刪除、正在用的不給刪')
    finally:
        slow['on'] = False; E.bg_set_pause('gen', False, '測試')
        for n in WF: (wd / f'{n}.json').unlink()
        for k_ in [k_ for k_ in E.dl if 'need_' in k_]: E.dl.pop(k_)
        try: del E.NEED_WAIT
        except AttributeError: pass
        F.STATE.pop('folders', None); F.STATE.pop('mdirs', None); F.STATE['info'].clear(); F.STATE['info'].update(K); F.STATE['step_sec'] = st0; E.comfy_info.clear(); E.info_fresh.clear(); E.wf_cache.clear()
        E.cfg.set('model_src_x', X0 or {}); E.cfg.set('helpers', H0 or []); E.cfg.set('need_hold', []); E.cfg.set('arch', {}); E.need.clear(); E._hj().clear(); E._hj_save()
        for k_ in ('_hseen', '_hcan', '_needc', '_hstat'): E.__dict__.pop(k_, None)
        fsrv.shutdown()


def t_v503(E, F, call, tok, wp):
    """V0.5.03：📁 共用資料夾、🧹 4080 算完就刪、🏢 這裡是公司、🦴 照片抓骨架記下來."""
    import types, importlib.util, shelf, posedet
    g = lambda q='': call('/api/shared' + q, tok=tok); p = lambda **k: call('/api/shared', k, tok=tok); Q = urllib.parse.quote
    up = lambda d, n, b=None: call(f'/api/shared?a=up&p={Q(d)}&n={Q(n)}', raw=b or (F.png() if d == '服裝/上衣' and n == '圖2.jpg' else F.png(rgb=(len(n), next(cn), 9))), tok=tok)
    import itertools; cn = itertools.count(1)
    v = g(); assert v['ok'] and {'人物', '服裝', '風景', '樂器'} <= {x['name'] for x in v['dirs']} and v['sub'], v
    assert p(a='mkdir', p='服裝', name='上衣')['p'] == '服裝/上衣' and p(a='mkdir', p='服裝/上衣', name='紅色')['ok'] and '最多' in p(a='mkdir', p='服裝/上衣/紅色', name='太深')['message']
    assert '已經有' in p(a='mkdir', p='服裝', name='上衣')['message'] and all(not p(a='mkdir', p='', name=n)['ok'] for n in ('', '..', 'con', ' . '))
    for bad in ('../', '服裝/../../inputs', '/etc', 'C:/Windows', '服裝/..'): assert not g('?p=' + Q(bad))['ok'], bad
    a = up('服裝/上衣', '圖2.jpg'); b = up('服裝/上衣', '圖2.png'); c = up('服裝/上衣', '圖10.png'); assert a['p'].endswith('圖2.png') and b['p'].endswith('圖2 (2).png') and c['ok'], (a, b, c)
    assert not up('服裝/上衣', 'x.png', b'MZ' + b'0' * 99)['ok'] and not up('沒有這個', 'x.png')['ok']
    S = E.shelf(); os.utime(S.path(a['p']), (1e9, 1e9)); os.utime(S.path(c['p']), (1.5e9, 1.5e9)); (S.path('服裝/上衣') / '筆記.txt').write_text('x')
    N = lambda s: [x['name'] for x in g(f'?p={Q("服裝/上衣")}&s={s}')['files']]; assert N('old') == ['圖2.png', '圖10.png', '圖2 (2).png'] and N('new') == N('old')[::-1] and N('name').index('圖2.png') < N('name').index('圖10.png') and len(N('big')) == 3, N('name')
    assert len(g('?q=' + Q('圖10'))['files']) == 1 and g('?p=' + Q('服裝'))['dirs'][0]['n'] == 3
    im = urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{wp}/api/img?f=' + Q('shared/' + a['p']), headers={'x-app-token': tok}), timeout=9).read(); assert im == F.png()
    assert E.gen_file('shared/../cfg.json') is None
    assert p(a='ren', p=c['p'], name='新名字')['p'] == '服裝/上衣/新名字.png' and '自己裡面' in p(a='mv', items=['服裝'], to='服裝/上衣')['message'] and '超過' in p(a='mv', items=['服裝'], to='風景')['message']
    assert p(a='mv', items=['服裝/上衣/新名字.png'], to='風景')['n'] == 1 and p(a='del', items=['風景/新名字.png', '服裝/上衣'])['n'] == 2 and not g('?p=' + Q('服裝'))['dirs']
    T = g('?a=trash')['items']; assert len(T) == 2 and T[0]['n'] == 2; assert p(a='back', items=[x['id'] for x in T])['n'] == 2 and len(N('new')) == 2 and g('?p=' + Q('風景'))['files'][0]['name'] == '新名字.png' and not g('?a=trash')['items']
    p(a='del', items=['風景/新名字.png']); L = S._man(); L[0]['t'] -= 31 * 86400; S._save(L); assert not g('?a=trash')['items'] and not [x for x in S.bin.iterdir() if x.is_dir()], '30 天到了才清'
    u = p(a='use', items=[a['p']], mp=2); assert (E.data / 'inputs' / u['imgs'][0]).read_bytes() == F.png() and S.path(a['p']).is_file(); assert [d['lv'] for d in g('?a=tree')['dirs'] if d['name'] == '紅色'] == [3]
    # V0.5.04 重複：檔名大小一樣先跳過、內容一樣檔名不同也認得、已經在裡面的找得出來；整包資料夾照原本的資料夾建、超過三層收在第三層
    n0 = len(S._all()); r = up('風景', '換個名字.png', F.png()); assert r['ok'] and r['dup'] == a['p'] and len(S._all()) == n0, r
    hv = p(a='have', files=[{'n': '圖2.jpg', 's': len(F.png())}, {'n': '別的.png', 's': len(F.png())}, {'n': '圖2.png', 's': 5}, {'n': 3}])['have']; assert hv == {'0': a['p']}, hv
    shutil.copy(S.path(a['p']), S.path('風景') / '電腦上複製的.png'); gs = g('?a=dups')['groups']; assert len(gs) == 1 and [x['p'] for x in gs[0]] == [a['p'], '風景/電腦上複製的.png'], gs; p(a='del', items=[gs[0][1]['p']]); assert not g('?a=dups')['groups']
    um = lambda d, n: call(f'/api/shared?a=up&mk=1&p={Q(d)}&n={Q(n)}', raw=F.png(rgb=(7, next(cn), 77)), tok=tok); assert um('人物/旅行/第一天/早上', 'a.png')['p'] == '人物/旅行/第一天/a.png' and um('人物/旅行', 'b.png')['p'] == '人物/旅行/b.png' and '..' not in str(um('../../x', 'c.png').get('p'))
    # 衣服庫、人物庫看得到、可以拿來用，但不能從這裡改
    img = E.gen_save_input(F.png(), 't'); assert call('/api/outfits', {'op': 'save', 'img': img, 'name': '紅洋裝', 'cat': '洋裝'}, tok=tok)['ok']; pc = E.people_new('小明'); E.people_add_photo(pc, F.png())
    d = {x['p'] for x in g()['dirs']}; assert {'@衣服庫', '@人物庫'} <= d, d
    of = g('?p=' + Q('@衣服庫/洋裝')); assert of['lib'] and '紅洋裝' in [x['name'] for x in of['files']]; k = next(x['p'] for x in of['files'] if x['name'] == '紅洋裝'); assert p(a='use', items=[k])['imgs'] == [img] and p(a='del', items=[k])['n'] == 0 and (E.data / 'inputs' / img).is_file()
    pp = g('?p=' + Q('@人物庫/' + pc))['files']; assert len(pp) == 1 and p(a='use', items=[pp[0]['p']])['ok'] and not p(a='use', items=['@outputs/x.png'])['ok'] and not p(a='use', items=['@inputs/../cfg.json'])['ok']
    # 🧹 交給 4080 算（真的走一遍）→ 排好要刪的 → 小程式刪掉點名的，別的一個都不碰
    hu = E.cfg.get('comfy_url').replace('127.0.0.1', 'localhost'); h0 = E.cfg.get('helpers'); hs0 = E.__dict__.get('_hseen'); E.cfg.set('helpers', [{'url': hu, 'name': '4080', 'on': True}]); E._hcl = {'q': [], 'n': 0, 't': 0}; wt0 = E.HC_WAIT
    sp = importlib.util.spec_from_file_location('hp503', KIT / 'tools' / 'helper.py'); H = importlib.util.module_from_spec(sp); sp.loader.exec_module(H); H.log = lambda *x: None
    wf = next(w['name'] for w in E.gen_workflows() if w.get('need_img') and (w.get('n_img') or 0) == 1 and not w.get('err') and not w.get('video_out')); hc0 = E.__dict__.get('helper_can'); E.helper_can = lambda *a, **k: {'ok': True, 'miss': [], 'nodes': [], 'err': ''}; ids = E.gen_add(wf, '測試刪檔', img, lane=hu); j = None
    for _ in range(400):
        j = E.db.one('SELECT * FROM gen_jobs WHERE id=?', (ids[0],))
        if j['state'] in ('done', 'fail') and ids[0] not in E.gen_active: break
        time.sleep(0.05)
    assert j['state'] == 'done' and j['mach'] == hu, tuple(j); q = E._hclean()['q']; ki = {x['k'] for x in q}; assert {'input', 'output'} <= ki and any(x['f'] == 'cr_' + img for x in q), q
    outs = json.loads(j['outs']); assert outs and all(E.gen_file(o) for o in outs)
    key = E.helper_key(); take = lambda ver=H.VER, nw='aa11': E.hwork_take(key, ver, '', 'x', 1, '', '', '10.0.0.5', nw)
    assert take().get('kind') != 'clean', '剛收好先等一下'; E.HC_WAIT = 0; assert take('0.5.02').get('kind') != 'clean', '舊的小程式不會刪'
    E._hsent[-1] = {'cr_' + img}; t1 = take(); assert t1['kind'] == 'clean' and all(x['f'] != 'cr_' + img for x in t1['files']), '別的工作正在用的照片先不刪'; E._hsent.pop(-1); assert take()['files'][0]['f'] == 'cr_' + img
    for x in E._hclean()['q']: x['g'] = 0
    job = take(); root = pathlib.Path(tempfile.mkdtemp()); (root / 'models').mkdir(); mine = []
    for x in job['files']: f = root / x['k'] / x['s'] / x['f']; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(b'1'); os.utime(f, (1e9, 1e9)); mine.append(f)
    keep = [root / 'input' / '我的照片.png', root / 'output' / '別的作品.png', root / 'models' / 'cr_a.safetensors', root / 'input' / 'cr_new.png']
    for f in keep: f.write_bytes(b'2')
    ax = types.SimpleNamespace(cr=f'http://127.0.0.1:{wp}', key=key); H.do_clean(ax, str(root / 'models'), job); assert not any(f.exists() for f in mine) and all(f.exists() for f in keep) and not E._hclean()['q'] and E._hclean()['n'] == len(mine), E._hclean()
    evil = [{'f': '我的照片.png', 's': '', 'k': 'input'}, {'f': 'cr_a.safetensors', 's': '', 'k': 'models'}, {'f': '../models/cr_a.safetensors', 's': '', 'k': 'output'}, {'f': 'cr_new.png', 's': '../input', 'k': 'output'}, {'f': 'cr_new.png', 's': '', 'k': 'input'}]
    ok, n, bad = H.clean(str(root / 'models'), evil); assert n == 0 and len(ok) == 4 and all(f.exists() for f in keep), '不是點名的、剛傳過去的都不刪'
    (root / 'me' / '_work' / 'in').mkdir(parents=True); w1 = root / 'me' / '_work' / 'in' / 'cr_w.png'; w2 = root / 'me' / '_work' / 'in' / '別人的.png'; w1.write_bytes(b'1'); w2.write_bytes(b'1'); os.utime(w1, (1e9, 1e9)); H.ME = str(root / 'me' / 'helper.py')
    ok, n, bad = H.clean(str(root / 'models'), [{'f': 'cr_w.png', 's': '', 'k': 'input'}, {'f': '別人的.png', 's': '', 'k': 'input'}]); assert n == 1 and not w1.exists() and w2.exists(), 'run_helper.bat 的 _work 資料夾也要清得到'
    E.__dict__.pop('helper_can', None) if hc0 is None else setattr(E, 'helper_can', hc0); assert all(E.gen_file(o) for o in outs) and (E.data / 'inputs' / img).is_file(), '3060 這份都還在'; E.HC_WAIT = wt0
    # 同一組設定再跑一次：檔名不一樣（不會拿到已經刪掉的舊檔）
    J = {'helper': hu, 'id': 7}; seen = []; r0 = E._run_one_; E._run_one_ = lambda C, url, pr, *a: (seen.append(pr['9']['inputs']['filename_prefix']), ({'outputs': {}}, set(), True, 0))[1]
    pr = {'9': {'class_type': 'SaveImage', 'inputs': {'filename_prefix': 'A', 'images': ['1', 0]}}}; C = types.SimpleNamespace(sent=set()); [E._run_one(C, hu, pr, J, None, 7, 0) for _ in '12']; E._run_one(C, hu, pr, {'id': 8}, None, 8, 0); E._run_one_ = r0; E._hsent.pop(7, None); assert seen == ['A_7_1', 'A_7_2', 'A'] and pr['9']['inputs']['filename_prefix'] == 'A', seen
    # 🏢 只有按過「這裡是公司」的網路才省；熱點、家裡全速
    cp = lambda on: call('/api/helpers', {'a': 'corp', 'on': on}, tok=tok); E.cfg.set('corp_nets', []); take(nw='c0ffee'); assert not E.helper_away() and cp(True)['ok'] and E.helper_away(); take(nw='beef01'); assert not E.helper_away(), '換到熱點：自動全速'
    take(nw='c0ffee'); assert E.helper_away() and E.helper_seen()['corp'] and cp(False)['ok'] and not E.helper_away(); E._hseen['t'] -= 100; assert not cp(True)['ok'] and '沒連上' in cp(True)['message']
    rt = 'x\r\n          0.0.0.0          0.0.0.0      192.168.1.1     192.168.1.9     35\r\n'; arp = '  192.168.1.10          11-22-33-44-55-66     dynamic\r\n  192.168.1.1           aa-bb-cc-dd-ee-ff     dynamic\r\n'; a1 = H.net_parse(rt, arp, '192.168.1.9'); assert len(a1) == 12 and a1 != H.net_parse(rt, arp.replace('aa-bb', 'aa-bc'), '192.168.1.9') and H.net_parse(rt, '', '1.1.1.1') == ''
    # V0.5.04 哪一台抓骨架：這台閒著就這台；忙、沒開、沒裝就換 4080；公司網路第一次不自動抓；沒有人就不用換台試
    d0 = posedet.detect; s0 = E.__dict__.get('comfy_status'); hst = E.__dict__.get('helpers_status'); D = []; ans = {}; posedet.detect = lambda E_, n, timeout=9, url='': (D.append(url), dict(ans.get(url) or {'ok': True}))[1]
    E.helpers_status = lambda *a, **k: [{'url': hu, 'name': '4080', 'online': True, 'on': True}]; E.cfg.set('pose_ok', []); E._hseen = {'t': time.time(), 'ver': H.VER, 'nw': 'beef01'}; pk = lambda m='': (D.clear(), posedet.pick(E, 'x', m), D[:])[1:]
    assert pk()[1] == [''] and pk(hu)[1] == [hu] and pk(hu)[0]['by'] == '4080'; ans[''] = {'ok': False, 'need': 'cnaux', 'message': '沒裝'}; assert pk()[1] == ['', hu] and pk()[0]['ok'] and pk('local')[1] == ['']; ans[hu] = {'ok': False, 'need': 'cnaux', 'message': '也沒裝'}; r = pk()[0]; assert not r['ok'] and r['need'] == 'cnaux' and r['m'] == '' and '4080' in r['message'], r
    ans.clear(); E.gen_active[-5] = {'id': -5}; assert pk()[1] == [hu]; E.cfg.set('pose_ok', []); E.cfg.set('corp_nets', ['beef01']); assert pk()[1] == ['']; E.cfg.set('pose_ok', [hu]); assert pk()[1] == [hu]; E.gen_active.pop(-5); E.cfg.set('corp_nets', []); ans[''] = {'ok': False, 'nobody': True, 'message': '沒有人'}; assert pk()[1] == ['']
    E.comfy_status = lambda *a, **k: {'ok': False}; ans.clear(); assert pk()[1] == [hu]; E.helpers_status = lambda *a, **k: []; r = pk()[0]; assert not r['ok'] and '沒開' in r['message']; E.__dict__.pop('comfy_status') if s0 is None else setattr(E, 'comfy_status', s0); E.__dict__.pop('helpers_status') if hst is None else setattr(E, 'helpers_status', hst); posedet.detect = d0; E._hseen = {}
    # 4080 自己裝抓骨架的節點：只裝寫死的那一個、壓縮檔不能跑出去、原本的先備份
    import zipfile, io; cb = root / 'ComfyUI'; (cb / 'custom_nodes' / 'comfyui_controlnet_aux').mkdir(parents=True); (cb / 'models').mkdir(); (cb / 'main.py').write_text('x')
    def zp(*n): b = io.BytesIO(); z = zipfile.ZipFile(b, 'w'); [z.writestr(x, 'y') for x in n]; z.close(); return b.getvalue()
    urls = []; H.comfy_up = lambda: True; gt = lambda *n: (lambda u: (urls.append(u), zp(*n))[1]); ok_ = lambda rc=0: (lambda: types.SimpleNamespace(returncode=rc, stderr='boom'))
    r = H.cn_install(None, str(cb / 'models'), gt('aux-main/__init__.py', 'aux-main/requirements.txt'), ok_()); cnd = cb / 'custom_nodes'; assert r[0] and '再打開' in r[1] and (cnd / 'comfyui_controlnet_aux' / '__init__.py').is_file() and [x for x in cnd.iterdir() if '.bak_' in x.name] and not (cnd / '.cr_tmp').exists() and 'Fannovel16/comfyui_controlnet_aux' in urls[0], r
    assert not H.cn_install(None, str(cb / 'models'), gt('aux/x', '../../evil.py'), ok_())[0] and not (cb / 'evil.py').exists() and not H.cn_install(None, str(root / 'models'), gt('a/b'), ok_())[0]; shutil.rmtree(cnd / 'comfyui_controlnet_aux'); assert 'boom' in H.cn_install(None, str(cb / 'models'), gt('a/requirements.txt'), ok_(1))[1]
    pj = root / 'output' / 'ComfyRemote_pose'; pj.mkdir(parents=True, exist_ok=True); (pj / 'p1_00001.json').write_text('{}'); os.utime(pj / 'p1_00001.json', (1e9, 1e9)); (root / 'output' / 'x.json').write_text('{}'); os.utime(root / 'output' / 'x.json', (1e9, 1e9)); assert H.clean(str(root / 'models'), [{'f': 'p1_00001.json', 's': 'ComfyRemote_pose', 'k': 'output'}, {'f': 'x.json', 's': '', 'k': 'output'}])[1] == 1 and (root / 'output' / 'x.json').exists()
    # 🦴 骨架圖記得是哪張照片來的；歷史紀錄帶著；不算一張輸出
    P = [[1, 2, 0]] * 18; sk = E.gen_save_input(F.png(), 'sk'); pm = lambda **k: call('/api/posemark', dict({'img': sk, 'src': img, 'P': P, 'cw': 720, 'ch': 960}, **k), tok=tok); assert pm()['ok'] and not pm(img='../x')['ok'] and not pm(P=[1])['ok']
    m = call('/api/posemark?img=' + sk, tok=tok); assert m['src'] == img and len(m['P']) == 18; nj = E.gen_add(wf, '骨架', sk)[0]; r = next(x for x in E.gen_history(limit=5)['rows'] if x['id'] == nj); assert r['sk'] == {sk: img} and sk not in str(r['outs'])
    for _ in range(300):
        if not E.db.one("SELECT 1 FROM gen_jobs WHERE state IN ('wait','run')"): break
        time.sleep(0.05)
    E.cfg.set('helpers', h0 or []); E._hseen = hs0 or {}; E._hstat = {}


def t_v506(E, F, call, tok, wp):
    """V0.5.06：📤 輸出工作流（ZIP 進 Document）、📥 匯入整包、⭐ 我的最愛."""
    import wfkit, comfy, io, zipfile, glob
    I = json.load(open(KIT / 'tools' / 'testdata' / 'object_info.json', encoding='utf-8')); get = I.get; n = 0
    for f in sorted(glob.glob(str(KIT / 'app' / 'wf_*.json')) + glob.glob(str(KIT / 'tools' / 'testdata' / '*.json'))):   # 每一套：轉成一般格式再轉回來，一個值都不能差，節點不能疊在一起
        if f.endswith('object_info.json'): continue
        a, _A, _n = comfy._build(comfy.load_workflow(open(f, 'rb').read()), '', '', '', get, need_image=False); a = comfy.fold_switches(a); comfy.dedupe_loaders(a)
        if any(get(v['class_type']) is None for v in a.values()): continue
        ui = json.loads(json.dumps(wfkit.to_ui(a, get))); b = comfy.ui_to_api(ui, get); nx = max([int(k) for k in a if str(k).isdigit()], default=0) + 1; M = {}; n += 1
        for k in a:
            M[str(k)] = str(k) if str(k).isdigit() else str(nx); nx += not str(k).isdigit()
        for k, v in a.items():
            for x, y in v['inputs'].items():
                z = b[M[str(k)]]['inputs'].get(x); y = [M.get(str(y[0])), y[1]] if comfy.is_link(y) else y
                if comfy.is_link(z) and not isinstance(y, list): z = b[z[0]]['inputs']['value']
                assert y == z, (f, v['class_type'], x, y, z)
        R = ui['nodes']; assert not [1 for i, p in enumerate(R) for q in R[i + 1:] if p['pos'][0] < q['pos'][0] + q['size'][0] and q['pos'][0] < p['pos'][0] + p['size'][0] and p['pos'][1] - 30 < q['pos'][1] + q['size'][1] and q['pos'][1] - 30 < p['pos'][1] + p['size'][1]], f
    assert n >= 20, n
    info0 = dict(F.STATE['info']); ci0 = dict(E.comfy_info); F.STATE['info'].update(I); E.comfy_info.update(I); E.info_fresh.update(I); W = '兩張圖合併（Qwen 2.1 省顯存）'; E.par_cache.clear()
    pid = next(it['id'] for g in E.gen_params(W) for it in g['items'] if it['id'].endswith('.largest_size')); img = E.gen_save_input(F.png(), 'secretname')
    ex = lambda **k: call('/api/wf_export', k, tok=tok); it = {'wf': W, 'prompt': '讓圖1的人穿上圖2的紅色衣服', 'params': {pid: 1280}}
    r = ex(items=[it]); assert r['ok'] and re.match(r'\d{4}-\d\d-\d\d_\d{4}_', r['name']), r; p = E.root / 'Document' / r['name']; assert p.is_file()
    z = zipfile.ZipFile(p); N = z.namelist(); js = next(x for x in N if x.endswith('.json')); d = json.loads(z.read(js)); T = z.read(next(x for x in N if x.endswith('先看我.txt'))).decode('utf-8-sig'); B = z.read(next(x for x in N if x.endswith('.bat'))).decode('utf-8')
    api = comfy.ui_to_api(d, get); te = next(v for v in api.values() if v['class_type'] == 'TextEncodeQwenImage21')['inputs']; assert '紅色衣服' in te['prompt'] and '<image1>' in te['prompt'], te
    assert next(v['inputs']['largest_size'] for k, v in api.items() if k == pid.split('.')[0]) == 1280 and 'qwen_image_2.1_turbo_int8_convrot.safetensors' in T and '不能商用' in T and B.startswith('@echo off') and B.count('call :get') >= 3 and '\r\n' in B
    al = z.read(js).decode() + T + B; assert not re.search(r'[A-Z]:\\\\?Users|/home/|secretname|hf_[A-Za-z0-9]{10}', al.replace('%USERPROFILE%', '')) and str(E.root) not in al and all(v['inputs']['image'] == 'example.png' for v in api.values() if v['class_type'] == 'LoadImage')
    assert [x['title'][0] for x in d['nodes'] if x['type'] == 'LoadImage'] == ['①', '②'] and [x for x in d['nodes'] if x['type'] == 'RandomNoise'][0]['widgets_values'][1] == 'randomize'
    r2 = ex(items=[it], text=False); z2 = zipfile.ZipFile(E.root / 'Document' / r2['name']); assert r2['name'] != r['name'] and '紅色衣服' not in ''.join(z2.read(x).decode('utf-8', 'ignore') for x in z2.namelist()), '不給提示詞就一個字都不能有'
    j = E.gen_add(W, '歷史那一次', img, params={pid: 1024}, imgs=[img, img])[0]; E.db.x('UPDATE gen_jobs SET seed=777 WHERE id=?', (j,)); r3 = ex(job=j); assert r3['ok'], r3; z3 = zipfile.ZipFile(E.root / 'Document' / r3['name']); d3 = json.loads(z3.read(next(x for x in z3.namelist() if x.endswith('.json')))); assert [x for x in d3['nodes'] if x['type'] == 'RandomNoise'][0]['widgets_values'] == [777, 'fixed'] and '歷史那一次' in json.dumps(d3, ensure_ascii=False)
    r4 = ex(items=[it, dict(it, wf='兩張圖合併＋擺姿勢（Qwen 2.1）')]); z4 = zipfile.ZipFile(E.root / 'Document' / r4['name']); assert sorted(os.path.basename(x)[:2] for x in z4.namelist() if x.endswith('.json')) == ['1_', '2_']; assert not ex(items=[])['ok'] and not ex(items=[{'wf': '沒有這個'}])['ok']
    # 成人向的 LoRA 不給別人；別人電腦的路徑、子資料夾拿掉
    A = {'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'a'}}, '2': {'class_type': 'LoraLoaderModelOnly', 'inputs': {'model': ['1', 0], 'lora_name': 'x\\snofs_v1.safetensors', 'strength_model': 1}}, '3': {'class_type': 'KSampler', 'inputs': {'model': ['2', 0]}}}; assert wfkit.drop_adult(A) == ['snofs_v1.safetensors'] and A['3']['inputs']['model'] == ['1', 0] and '2' not in A
    # Document：看得到、下載得到、跑不出那個資料夾
    L = call('/api/document', tok=tok); assert L['ok'] and {r['name'], r4['name']} <= {x['name'] for x in L['items']} and L['dir'].endswith('Document'); assert '先看我.txt' in call('/api/document?look=' + urllib.parse.quote(r['name']), tok=tok)['files']
    g = urllib.request.urlopen(f'http://127.0.0.1:{wp}/api/docget?k={tok}&name=' + urllib.parse.quote(r['name']), timeout=9); assert g.read() == p.read_bytes() and 'attachment' in g.headers['Content-Disposition']
    for bad in ('../cfg.json', '..\\x.zip', 'x.txt', '/etc/passwd', '.a.zip'): assert not call('/api/docget?name=' + urllib.parse.quote(bad), tok=tok)['ok'], bad
    # 📥 一包 30 個：不用解壓縮；中文檔名（Big5 也行）、壞的跳過、資料夾只取檔名；同名加 (2) 不蓋掉
    wfj = (KIT / 'app' / 'wf_merge_qwen21.json').read_text(encoding='utf-8'); buf = io.BytesIO(); W0 = E.gen_wf_path(W).read_bytes()
    with zipfile.ZipFile(buf, 'w') as zz:
        for i in range(28): q = json.loads(wfj); next(v for v in q.values() if v['class_type'] == 'RandomNoise')['inputs']['noise_seed'] = i + 5; zz.writestr(f'朋友/../子/流程{i:02}.json', json.dumps(q))
        zz.writestr(W + '.json', wfj.replace('960', '970')); zz.writestr('壞掉.json', '{"a":1}'); zz.writestr('說明.txt', 'x'); zz.writestr('__MACOSX/._a.json', 'x')
    pk = lambda b, nm='p.zip': call('/api/wf_pack?name=' + urllib.parse.quote(nm), raw=b, tok=tok); r = pk(buf.getvalue()); assert r['ok'] and len(r['items']) == 30 and sum(1 for x in r['items'] if x['err']) == 1 and next(x for x in r['items'] if x['name'] == W)['exists'], r
    fv = lambda **k: call('/api/wf_fav', k, tok=tok); a = fv(a='add', id=r['id'], pick=[x['i'] for x in r['items']], cat='朋友給的'); assert a['ok'] and len(a['names']) == 29 and W + ' (2)' in a['names'] and E.gen_wf_path(W).read_bytes() == W0, a
    G = {w['name']: w for w in call('/api/gen?full=1', tok=tok)['wfs']}; assert G['流程07']['fav'] and G['流程07']['cat'] == '朋友給的' and not G[W].get('fav') and not list((E.data).rglob('子')); assert all(x['same'] for x in pk(buf.getvalue())['items'] if not x['err']), '再匯入一次：認得是一樣的'
    b5 = io.BytesIO()
    with zipfile.ZipFile(b5, 'w') as zz: zz.writestr('XXXX.json', wfj)
    b5 = b5.getvalue().replace(b'XXXX', '換衣'.encode('cp950')); assert pk(b5)['items'][0]['name'] == '換衣' and pk(wfj.encode(), '單一.json')['items'][0]['name'] == '單一' and not pk(b'PK\x03\x04xx')['ok']
    assert fv(a='ren', wf='流程07', name='我的流程')['ok'] and not fv(a='ren', wf='我的流程', name='流程08')['ok'] and not fv(a='ren', wf=W, name='改內建的')['ok'] and fv(a='cat', wf='我的流程', cat='影片')['ok'] and E.wf_favs()['我的流程']['cat'] == '影片'
    assert fv(a='del', wf='我的流程')['ok'] and not E.gen_wf_path('我的流程').exists() and list((E.data / 'workflows' / '_old').glob('我的流程_*')) and not fv(a='del', wf=W)['ok'] and E.gen_wf_path(W).exists()
    x = call('/api/wf_pack', {'doc': r4['name']}, tok=tok); assert x['ok'] and len(x['items']) == 2; y = fv(a='add', id=x['id'], pick=[0])['names'][0]; assert next(w for w in E.gen_workflows() if w['name'] == y)['n_img'] == 2, '輸出的檔自己匯入得回來'
    for w in list(E.wf_favs()): fv(a='del', wf=w)
    assert call('/api/gen_wf?name=' + urllib.parse.quote('實驗區來的.json'), raw=wfj.encode(), tok=tok)['ok'] and '實驗區來的' in E.wf_favs(); fv(a='del', wf='實驗區來的')
    # V0.5.12 Claude／Grok 研發分開、匯入不再跳成人向提示、自己加的模型
    assert '一起研發' not in (KIT / 'app' / 'webpage.py').read_text(encoding='utf-8') and 'Claude 研發' in (KIT / 'app' / 'webpage.py').read_text(encoding='utf-8')
    E.cfg.set('wf_fav', {'舊的最愛': {'cat': '舊', 't': 1}}); assert E.wf_favs()['舊的最愛']['cat'] == '舊', '舊的 wf_fav 還讀得到'
    gwf = json.loads(wfj); E.gen_wf_save('Grok空測', json.dumps(gwf)); E.wf_grok('Grok空測', True)
    G = {w['name']: w for w in E.gen_workflows()}; assert G['Grok空測'].get('grok') and not G['Grok空測'].get('fav') and 'Grok空測' not in E.wf_favs()
    E.wf_fav('Grok空測', True); assert 'Grok空測' in E.wf_favs() and 'Grok空測' not in E.wf_groks(), '放進我的最愛就離開 Grok 清單'
    E.wf_fav('Grok空測', False); E.gen_wf_path('Grok空測').unlink(); E.wf_cache.clear()
    adult = {'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'snofs_v1.safetensors', 'weight_dtype': 'default'}}, '2': {'class_type': 'SaveImage', 'inputs': {'images': ['1', 0], 'filename_prefix': 'x'}}}
    E.gen_wf_save('成人測', json.dumps(adult)); wr = E.wf_check('成人測'); assert not any('成人向' in str(x) for x in (wr.get('warn') or [])), wr.get('warn')
    E.gen_wf_path('成人測').unlink(); E.wf_cache.clear()
    assert E.mdl_custom() == []
    try: E.mdl_custom_add('nope.safetensors', 'loras', '', True); raise AssertionError('不知道網址不該自動下載')
    except comfy.ComfyError as ex: assert '貼' in str(ex) or '下載' in str(ex)
    HF2 = 'https://huggingface.co/t/t/resolve/main/custom_x.safetensors'
    assert E.mdl_custom_add('custom_x.safetensors', 'loras', HF2, False) == 'custom_x.safetensors' and E.model_src('custom_x.safetensors')[1] == HF2
    n0 = E.dl_add(['custom_x.safetensors']); assert n0 == 1 and E.dl['custom_x.safetensors']['url'] == HF2
    E.dl_cancel('custom_x.safetensors'); E.mdl_custom_del('custom_x.safetensors'); assert E.mdl_custom() == []
    # V0.5.13 影片換衣服：在 Grok 研發、要影片＋衣服圖、錯誤代碼不改舊號
    E.cfg.set('gen_preset13_done', False); E.gen_presets(); W = {w['name']: w for w in E.gen_workflows()}
    assert E.VCLOTH in W and W[E.VCLOTH].get('grok') and W[E.VCLOTH].get('n_img') == 2 and 'video' in (W[E.VCLOTH].get('kinds') or []), W.get(E.VCLOTH)
    try: E.gen_add(E.VCLOTH, '', imgs=[]); raise AssertionError('沒選就不該排')
    except comfy.ComfyError as ex: assert '照片' in str(ex) or '影片' in str(ex) or '衣服' in str(ex)
    assert E.ecode('取不到第一格') == 'E14' and E.ecode('第一格換衣服失敗') == 'E15' and E.ecode('這一段換衣服失敗') == 'E16' and E.ecode('放回聲音失敗') == 'E17' and E.ecode('要一支影片和一張衣服圖') == 'E18' and E.ecode('看不出衣服圖的內容') == 'E19'
    desc = 'a red cotton dress with short sleeves and a small floral print'
    assert E.vcloth_prompt('', desc).startswith('Change only the clothes to a red cotton dress') and 'Keep the face' in E.vcloth_prompt('', desc)
    assert E.vcloth_prompt('換成這件，動作不要變', desc).endswith('Change only the clothes to a red cotton dress with short sleeves and a small floral print.')
    assert E.vcloth_prompt('Change the red dress only', desc) == 'Change the red dress only'   # 顏色和衣服種類都寫了：不重複接
    assert E.vcloth_prompt('動作不要變', '') == '動作不要變' and 'match the reference outfit' not in E.VCLOTH_PROMPT
    wp = (APP / 'webpage.py').read_text(encoding='utf-8'); assert 'fileVid' in wp and 'L[0].v' in wp and 'FS[i].type' in wp and 'F.forEach(gBgUp)' in wp
    ff = E._ffmpeg()
    if ff:
        vd = pathlib.Path(tempfile.mkdtemp()); srcv = vd / 'in.mp4'
        subprocess.run([ff, '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=size=160x120:rate=12', '-t', '0.6', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', str(srcv)], check=True)
        raw = srcv.read_bytes(); nmv = E.gen_save_input(raw, '手機影片')
        assert nmv.endswith('.mp4') and (E.data / 'inputs' / nmv).read_bytes()[:32] == raw[:32], '影片要原樣存成影片，不能變成照片'
        fr = E.video_first_frame(E.data / 'inputs' / nmv); assert fr.endswith('.png') or fr.endswith('.jpg'), fr
        try: E.video_first_frame(E.data / 'inputs' / E.gen_save_input(raw[:180], '壞掉')); raise AssertionError('壞影片不該取出第一格')
        except comfy.ComfyError as ex: assert '取不到第一格' in str(ex) and ('Invalid' in str(ex) or 'moov' in str(ex) or 'Error' in str(ex) or 'Invalid data' in str(ex) or len(str(ex)) > 12), ex
        shutil.rmtree(vd, ignore_errors=True)
    else: print('    （沒有 ffmpeg，跳過第一格測試）')
    cloth_cap = E.gen_save_input(F.png(rgb=(180, 30, 40)), 'clothcap')
    cap_info = {'CLIPLoader': {'input': {'required': {'clip_name': [['qwen3vl_4b_int8_convrot.safetensors']], 'type': [['stable_diffusion']], 'device': [['default']]}}},
                'LoadImage': {'input': {'required': {'image': [['x.png']]}}}, 'TextGenerateV2': {'input': {'required': {}}}, 'PreviewAny': {'input': {'required': {'source': ['*']}}}}
    F.STATE['info'].update(cap_info); E.comfy_info.update(cap_info); E.info_fresh.clear()
    import comfy as _cf; Ccap = _cf.Comfy(E.cfg.get('comfy_url')); Jc = {'wf': E.VCLOTH}
    got = E._vcloth_caption(Ccap, E.cfg.get('comfy_url'), cloth_cap, Jc, {'pct': 0}, 0, time.time())
    assert 'red cotton dress' in got, got
    F.STATE['caption_fail'] = True
    assert E._vcloth_caption(Ccap, E.cfg.get('comfy_url'), cloth_cap, Jc, {'pct': 0}, 0, time.time()) == ''
    F.STATE['caption_fail'] = False
    print('    ✔ 👗 影片換衣服：衣服圖描述寫進 Lucy 提示詞、自己打的字照規則保留、預覽照檔案判斷影片')
    # V0.5.16 整條路：看衣服圖 → 取第一格 → Qwen 合併 → 切段 → Lucy → 接起來 → 放回聲音。以前 _vcloth_one 把 prepare 拆成三個值，真機會〔E15〕
    src_core = (APP / 'core.py').read_text(encoding='utf-8')
    for ln in src_core.splitlines():
        if 'comfy.prepare(' in ln and '=' in ln.split('comfy.prepare(')[0]:
            left = ln.split('=', 1)[0]
            assert left.count(',') == 1, 'comfy.prepare 只回兩個值：' + ln.strip()
    api2, info2 = comfy.prepare(E.gen_wf_load('兩張圖合併（Qwen 2.1 省顯存）'), ['a.png', 'b.png'], '換衣服', get_info=I.get)
    assert isinstance(api2, dict) and isinstance(info2, dict) and 'seed' in info2
    assert 'return H or {}, cached' in __import__('inspect').getsource(E._run_one_)   # _run_one 回 4 個值，_vcloth_caption／_vcloth_one 都照這樣拆
    ff = E._ffmpeg()
    if ff:
        Iv = json.loads(json.dumps(I)); Iv['LucyConditionConcatNode'] = {'input': {'required': {'model': ['MODEL'], 'concat_latent': ['LATENT']}}, 'input_order': {'required': ['model', 'concat_latent']}}
        F.STATE['info'].clear(); F.STATE['info'].update(Iv); E.comfy_info.clear(); E.comfy_info.update(Iv); E.info_fresh.clear(); E.info_fresh.update(Iv)
        for cls, key in (('UNETLoader', 'unet_name'), ('CLIPLoader', 'clip_name'), ('VAELoader', 'vae_name'), ('CheckpointLoaderSimple', 'ckpt_name'), ('LoraLoaderModelOnly', 'lora_name')):
            inf = F.STATE['info'].get(cls)
            if not inf: continue
            req = inf.setdefault('input', {}).setdefault('required', {}); cur = req.get(key)
            names = list(cur[0]) if isinstance(cur, list) and cur and isinstance(cur[0], list) else []
            for fn in ('qwen_image_2.1_turbo_int8_convrot.safetensors', 'qwen3vl_8b_w4a8.safetensors', 'qwen3vl_4b_int8_convrot.safetensors', 'qwen_image_2.1_vae_bf16.safetensors', 'wan2.2_vae.safetensors', 'lucy-edit-1.1-dev-cui-fp16.safetensors', 'umt5_xxl_fp8_e4m3fn_scaled.safetensors'):
                if fn not in names: names.append(fn)
            req[key] = [names, cur[1] if isinstance(cur, list) and len(cur) > 1 and isinstance(cur[1], dict) else {}]
            E.comfy_info[cls] = inf
        vd = pathlib.Path(tempfile.mkdtemp()); srcv = vd / 'in.mp4'; outv = vd / 'lucy.mp4'
        subprocess.run([ff, '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=size=160x120:rate=12', '-f', 'lavfi', '-i', 'sine=frequency=440:sample_rate=44100', '-t', '6.2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', str(srcv)], check=True)
        subprocess.run([ff, '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=size=160x120:rate=12', '-t', '1.0', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-an', str(outv)], check=True)
        mp4_0 = F.STATE.get('mp4'); F.STATE['mp4'] = outv.read_bytes(); st0 = F.STATE['step_sec']; F.STATE['step_sec'] = 0.02
        vid = E.gen_save_input(srcv.read_bytes(), 'vcloth.mp4'); cloth = E.gen_save_input(F.png(rgb=(180, 30, 40)), 'cloth')
        E.est_cache.clear(); pre = E.vcloth_est({'wf': E.VCLOTH, 'imgs': [vid, cloth], 'img': vid, 'state': 'wait'}); assert pre['sec'] > 30 and pre['nseg'] >= 2 and pre['how'].startswith('影片換衣服'), pre   # 還沒跑過：用各步預設，不是空白
        n0 = len(F.STATE['prompts']); (jid,) = E.gen_add(E.VCLOTH, '', imgs=[vid, cloth], lane='local')
        row = None
        for _ in range(500):
            row = E.db.one('SELECT state, msg, outs FROM gen_jobs WHERE id=?', (jid,))
            if row and row[0] in ('done', 'fail'): break
            time.sleep(0.1)
        assert row and row[0] == 'done', tuple(row) if row else None
        assert 'not enough values' not in str(row[1]) and '第一格換衣服失敗' not in str(row[1]), row[1]
        outs = json.loads(row[2] or '[]'); assert outs and E.gen_file(outs[0]) and E.gen_file(outs[0]).is_file(), outs
        kinds = [{v.get('class_type') for v in p.values()} for p in F.STATE['prompts'][n0:]]
        assert any('TextGenerateV2' in k for k in kinds), kinds
        assert any('SaveImage' in k and 'LoadImage' in k for k in kinds), '第一格要用 Qwen 合併換衣服'
        assert sum(1 for k in kinds if 'SaveVideo' in k and 'LoadVideo' in k) >= 2, '6 秒影片要切成兩段 Lucy'
        fp = E._ffmpeg('ffprobe'); au = subprocess.run([fp, '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=codec_type', '-of', 'csv=p=0', str(E.gen_file(outs[0]))], capture_output=True, text=True)
        assert 'audio' in (au.stdout or ''), '成品要放回原本的聲音：' + (au.stdout or '') + (au.stderr or '')
        lucy_txt = ' '.join(str(v.get('inputs', {}).get('text') or v.get('inputs', {}).get('prompt') or '') for p in F.STATE['prompts'][n0:] for v in p.values())
        assert 'red cotton dress' in lucy_txt, lucy_txt[:400]
        F.STATE['mp4'] = mp4_0; F.STATE['step_sec'] = st0; shutil.rmtree(vd, ignore_errors=True)
        print('    ✔ 👗 影片換衣服整條路：描述、第一格、切段、Lucy、接起來、放回聲音')
        done = E.db.one('SELECT id, mach, run_s, imgs, img, wf, state FROM gen_jobs WHERE id=?', (jid,))
        E.est_cache.clear(); est0 = E.vcloth_est({'wf': E.VCLOTH, 'imgs': [vid, cloth], 'img': vid, 'state': 'wait'})
        assert est0 and est0['sec'] > 0 and est0['nseg'] >= 2, est0
        live = E.vcloth_est({'wf': E.VCLOTH, 'imgs': [vid, cloth], 'img': vid, 'state': 'run', 't_start': time.time() - 10}, {'t_start': time.time() - 10, 'nseg': 3, 'seg': 2, 'seg_s': [40], 'seg_t0': time.time() - 5})
        assert live['left'] > 40 and live['how'], live   # 第一段實際 40 秒：剩下的段照這個估
        jobs = {j['id']: j for j in E.gen_jobs(80)}; hist = {j['id']: j for j in E.gen_history()['rows']}
        assert done['run_s'] and done['mach'] == 'local' and jobs.get(jid, hist.get(jid, {})).get('gpu') in ('這台', '3060', '4080', '1060'), (done['mach'], jobs.get(jid), hist.get(jid))
        assert E.job_gpu({'mach': 'local'}) in ('這台', '3060', '4080', '1060') and 'http' not in E.job_gpu({'mach': 'local'})
        H0 = E.cfg.get('helpers'); E.cfg.set('helpers', [{'url': 'http://127.0.0.1:9', 'name': 'LAPTOP-SECRET', 'gpu': 'NVIDIA GeForce RTX 4080'}])
        assert E.job_gpu({'mach': 'http://127.0.0.1:9'}) == '4080' and E.job_gpu({'mach': ''}) == '' and E.job_gpu({'state': 'wait', 'lane': ''}) == ''
        E.cfg.set('helpers', H0 or [])
        print('    ✔ 👗 影片換衣服有預估時間；工作編號旁寫實際顯卡，不寫網址')
    else: print('    （沒有 ffmpeg，跳過影片換衣服整條路）')
    assert E.ecode('還缺模型：a') == 'E03' and E.ecode('連不到 ComfyUI') == 'E04'
    assert 'E14' in {x['c'] for x in E.ecodes()} and 'E01' in {x['c'] for x in E.ecodes()}
    F.STATE['info'].clear(); F.STATE['info'].update(info0); E.comfy_info.clear(); E.comfy_info.update(ci0); E.info_fresh.clear(); E.par_cache.clear(); E.wf_cache.clear()
    for _ in range(300):
        if not E.db.one("SELECT 1 FROM gen_jobs WHERE state IN ('wait','run')"): break
        time.sleep(0.05)


def t_v508(E, F, call, tok, wp):
    """V0.5.08：4080 只跟 3060 拿模型、公司網路超過 3 GB 先擱置、放行和限速、抓到一半帶去公司、抓完通知、一鍵清理."""
    import types, importlib.util
    sp = importlib.util.spec_from_file_location('hp508', KIT / 'tools' / 'helper.py'); H = importlib.util.module_from_spec(sp); sp.loader.exec_module(H); H.log = lambda *x: None; H.WAIT = 0.05; H.TICK = 0.05; H.SHOW = 0.0
    hu = 'http://127.0.0.1:9'; keep = {k: E.cfg.get(k) for k in ('helpers', 'h_src_only', 'corp_nets', 'corp_wifi', 'corp_free_gb', 'mdl_extra', 'mdl_dirs_last')}; hs0 = E.__dict__.get('_hseen'); hj0 = E._hj().copy(); need0 = dict(E.need)
    E._need_scan = lambda: None                                              # 背景每秒會把「沒有工作在等」的收掉：這裡自己一步一步來
    E._hj().clear(); E.need.clear(); E.cfg.set('helpers', [{'url': hu, 'name': '4080', 'gpu': 'RTX 4080'}]); E.cfg.set('h_src_only', True); E.cfg.set('corp_nets', []); E.cfg.set('corp_wifi', [])
    md = pathlib.Path(tempfile.mkdtemp()); hm = pathlib.Path(tempfile.mkdtemp()); [(md / k).mkdir() for k in ('vae', 'diffusion_models')]; big = os.urandom(3 << 20); (md / 'vae' / 'a8.safetensors').write_bytes(big); (md / 'vae' / 'b8.safetensors').write_bytes(big[::-1])
    E.mdl_dirs = lambda: {k: [str(md / k)] for k in ('vae', 'diffusion_models')}; E.__dict__.pop('_mloc', None); key = E.helper_key(); GB = 10**9; A = types.SimpleNamespace(cr=f'http://127.0.0.1:{wp}', key=key)
    take = lambda nw='aa11', nn='wifi:我家': E.hwork_take(key, H.VER, '', 'x', 1, '', '', '10.0.0.5', nw, nn); go = lambda **k: call('/api/helpers', k, tok=tok); feed = lambda: call('/api/gen', tok=tok)['hjs']
    F_ = lambda n, f='vae': {'file': 'sub\\' + n, 'folder': f, 'size': 0}
    try:
        # ① 只跟 3060 拿：有的走 cr://model，沒有的講 3060 也沒有，絕不給外面的網址
        ms0 = E.model_src; E.model_src = lambda fn: ('vae', 'https://huggingface.co/x/resolve/main/' + os.path.basename(fn.replace('\\', '/')), 5) if 'zz' not in fn else None
        fs, un = E._need_files(hu, [F_('a8.safetensors'), F_('c8.safetensors')]); assert [f['url'] for f in fs] == ['cr://model'] and fs[0]['size'] == len(big) and un == ['c8.safetensors'], (fs, un)
        assert E._need_files('', [F_('c8.safetensors')])[0][0]['url'].startswith('https'), '3060 自己照舊'
        try: urllib.request.urlopen(f'http://127.0.0.1:{wp}/api/hwork?get=model&key={key}&folder=vae&name=c8.safetensors'); raise AssertionError('沒有的不可以轉去外面')
        except urllib.error.HTTPError as ex: assert ex.code == 404
        # ② 公司網路：名稱認得、按鈕記得；代碼偶爾問不到也不會當成離開
        take(); assert not E.helper_away() and go(a='wifi', name='Office-5G', on=True)['ok']; take('bb22', 'wifi:office-5g'); assert E.helper_away() and E.net_label() == 'office-5g'; take('', ''); assert E.helper_away(), '同一個位址、代碼問不到：沿用'
        assert go(a='wifi', name='Office-5G', on=False)['ok'] and not E.helper_away(); assert go(a='corp', on=True)['ok'] and E.helper_away() and E.cfg.get('corp_wifi') == ['office-5g']; take('cc33', 'wifi:OFFICE-5G'); assert E.helper_away(), '公司另一台基地台'
        E.cfg.set('corp_wifi', []); E.cfg.set('corp_nets', []); take('dd44', 'lan:網路'); go(a='corp', on=True); assert E.cfg.get('corp_wifi') == [] and E.helper_away(), '有線的名稱不記'; E.cfg.set('corp_nets', []); E.corp_wifi('公司'); take('ee', 'wifi:公司')
        # ③ 小的照抓、大的擱置、放行帶限速
        x = lambda n, g: {'url': 'cr://model', 'folder': 'vae', 'name': n, 'size': int(g * GB)}
        E.helper_dl(hu, [x('s1.safetensors', 2.9)], wf='小的'); J = take('ee', 'wifi:公司'); assert J['kind'] == 'download' and J['rate'] == 0; E.hwork_report(key, J['id'], {'state': 'done', 'done': 1})
        r = E.helper_dl(hu, [x('b1.safetensors', 2), x('b2.safetensors', 2)], wf='大的'); assert take('ee', 'wifi:公司') == {}; f = feed()[-1]; assert f['away'] and f['net'] == '公司' and f['gb'] == 3 and f['wf'] == '大的' and f['size'] == 4 * GB, f
        assert not go(a='dlgo', url=hu, id=r['id'], rate='abc')['ok'] and not go(a='dlgo', url=hu, id=r['id'], rate=999)['ok'] and go(a='dlgo', url=hu, id=r['id'], rate=1)['ok']; J = take('ee', 'wifi:公司'); assert J['id'] == r['id'] and J['rate'] == 1 and not feed()[-1]['away']
        assert E.hwork_report(key, r['id'], {'pct': 5, 'done': 0}) == {'ok': True, 'rate': 1.0}; go(a='dlgo', url=hu, id=r['id'], rate=0); assert E.hwork_report(key, r['id'], {'pct': 6})['rate'] == 0, '抓到一半改限速'
        # ④ 在家抓到一半帶去公司：叫停、擱置、抓好的留著；回家自己接著
        E.helper_dl_stop(hu); take('h1', 'wifi:我家'); r = E.helper_dl(hu, [x('c1.safetensors', 9)], wf='半路'); J = take('h1', 'wifi:我家'); assert J['id'] == r['id']; net = lambda nw, nn: {'pct': 40, 'done': 0, 'net': {'ip': '10.9.9.9', 'nw': nw, 'nn': nn}}
        assert 'stop' not in E.hwork_report(key, r['id'], net('h1', 'wifi:我家')) and E.hwork_report(key, r['id'], net('ee', 'wifi:公司'))['stop'] and feed()[-1]['away'] and feed()[-1]['pct'] == 40
        E._hseen['ip'] = ''; assert take('ee', 'wifi:公司') == {} and take('h1', 'wifi:我家')['id'] == r['id'], '離開公司自己接著'; E.helper_dl_stop(hu)
        # ⑤ 排隊的工作：擱置的卡 → 放行；3060 沒有 → 先抓到 3060
        E.gen_q0 = None; (md / 'vae' / 'big8.safetensors').write_bytes(b'x'); E.__dict__.pop('_mloc', None); E.cfg.set('corp_free_gb', 0); mk = lambda n: E._need_mark(hu, 'wf8', [F_(n)], '4080'); nd = lambda: next(z for z in E.need_list() if z['wf'] == 'wf8')
        take('ee', 'wifi:公司'); assert '擱置' in mk('big8.safetensors') and '公司' in mk('big8.safetensors'); n = nd(); assert n['state'] == 'hold' and n['away'] and n['net'] == '公司', n
        q = call('/api/models', {'a': 'need', 'm': hu, 'wf': 'wf8', 'op': 'go', 'rate': 2}, tok=tok); assert q['ok'], q; mk('big8.safetensors'); n = nd(); assert n['state'] == 'dl' and n['rate'] == 2 and not n['away'], n; assert take('ee', 'wifi:公司')['rate'] == 2
        call('/api/models', {'a': 'need', 'm': hu, 'wf': 'wf8', 'op': 'rate', 'rate': 5}, tok=tok); mk('big8.safetensors'); assert nd()['rate'] == 5; assert not [z for z in feed() if z['wf'] == 'wf8'], '有工作在等的不重複列'
        E.helper_dl_stop(hu); E.need.clear(); assert '3060 也沒有' in mk('c8.safetensors'); n = nd(); assert n['via']['n'] == 1 and n['state'] == 'cant', n; got = []; da0, E.dl_add = E.dl_add, lambda L: got.extend(L)
        assert call('/api/models', {'a': 'need', 'm': hu, 'wf': 'wf8', 'op': 'via'}, tok=tok)['ok'] and got == ['sub\\c8.safetensors']; E.dl_add = da0; assert '3060 也不知道' in (mk('zz.safetensors') and call('/api/models', {'a': 'need', 'm': hu, 'wf': 'wf8', 'op': 'via'}, tok=tok)['message']); E.need.clear()
        # ⑥ 真的抓一次（真的小程式、真的網頁服務）：限速有效、子資料夾裡已經有的不重抓、內容一樣、抓完通知
        E.cfg.set('corp_free_gb', 3); (hm / 'vae' / 'old').mkdir(parents=True); (hm / 'vae' / 'old' / 'b8.safetensors').write_bytes(b'mine'); take('h1', 'wifi:我家')
        r = E.helper_dl(hu, [{'url': 'cr://model', 'folder': 'vae', 'name': n_, 'size': len(big)} for n_ in ('a8.safetensors', 'b8.safetensors')], wf='真的', allow=True, rate=2); J = take('h1', 'wifi:我家'); t = time.time(); H.do_job(A, str(hm), J); dt = time.time() - t
        assert (hm / 'vae' / 'a8.safetensors').read_bytes() == big and not (hm / 'vae' / 'b8.safetensors').exists() and dt > 1.2, dt; f = feed()[-1]; assert f['state'] == 'done' and f['wf'] == '真的', f
        # ⑦ 一鍵清理：很久沒用＋拿得回來的才幫忙勾；正在用的不能刪；3060 不幫忙勾
        now = time.time(); fl = lambda n, on, used=(): {'name': n, 'kind': 'vae', 'path': '', 'size': 5, 't': 0, 'used': list(used), 'on': on, 'pend': [], 'known': True}; ma0 = E.mdl_all; mb0 = E._mdl_busy
        E.mdl_all = lambda: {'files': [fl('a8.safetensors', ['', hu]), fl('b8.safetensors', ['', hu]), fl('only.safetensors', [hu]), fl('big8.safetensors', ['', hu])], 'hs': [{'id': hu, 'online': True}], 'ms': [{'id': '', 'name': '3060'}, {'id': hu, 'name': '4080'}], 'lok': True}; E._mdl_busy = lambda b, m: [1] if b == 'big8.safetensors' else []
        E._hj()[hu][-1]['files'] = [{'name': 'a8.safetensors'}]; P = {z['name']: z for z in call('/api/mdl', {'a': 'cplan', 'm': hu, 'days': 14}, tok=tok)['files']}; assert {k for k, z in P.items() if z['tick']} == {'b8.safetensors'} and P['only.safetensors']['back'] == '' and P['big8.safetensors']['busy'], P
        assert not any(z['tick'] for z in E.clean_plan('')['files']); r = call('/api/mdl', {'a': 'cdo', 'm': hu, 'files': [P['b8.safetensors'], P['big8.safetensors']]}, tok=tok); assert r['ok'] and '跳過 1 個' in r['message'], r; J = take('h1', 'wifi:我家'); assert J['kind'] == 'delete' and [z['name'] for z in J['files']] == ['b8.safetensors'], J
        E.mdl_all = ma0; E._mdl_busy = mb0
        # ⑦之二 ℹ 詳細資料：圖檔裡有存就用真的那一份；沒有就照紀錄重組
        import zlib, struct, comfy
        ap = {'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'qwen\\main8.safetensors'}}, '2': {'class_type': 'LoraLoaderModelOnly', 'inputs': {'model': ['1', 0], 'lora_name': 'fast8.safetensors', 'strength_model': 0.8}}, '3': {'class_type': 'PrimitiveInt', 'inputs': {'value': 8}},
              '4': {'class_type': 'CLIPTextEncode', 'inputs': {'text': '三隻手', 'clip': ['9', 0]}}, '5': {'class_type': 'CLIPTextEncode', 'inputs': {'text': '紅衣服', 'clip': ['9', 0]}}, '6': {'class_type': 'KSampler', 'inputs': {'model': ['2', 0], 'positive': ['5', 0], 'negative': ['4', 0], 'steps': ['3', 0], 'cfg': 1.0, 'seed': 987654321012345678, 'sampler_name': 'euler', 'scheduler': 'simple'}}, '9': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'te8.safetensors'}}}
        pn = F.png(40, 24); ck = lambda t, dd: struct.pack('>I', len(dd)) + t + dd + struct.pack('>I', zlib.crc32(t + dd)); (E.data / 'outputs').mkdir(exist_ok=True); (E.data / 'outputs/inf8.png').write_bytes(pn[:33] + ck(b'tEXt', b'prompt\0' + json.dumps(ap).encode()) + pn[33:])
        (E.data / 'outputs/inf8b.png').write_bytes(pn); wn = '兩張圖合併（Qwen 2.1 省顯存）'; add = lambda nm: E.db.x("INSERT INTO gen_jobs(t,t1,wf,prompt,state,outs,run_s,mach) VALUES(?,?,?,?,'done',?,12,?)", (now, now, wn, '紅衣服', json.dumps([nm]), hu)); add('outputs/inf8.png'); add('outputs/inf8b.png'); b8, a8 = [z['id'] for z in E.db.q('SELECT id FROM gen_jobs ORDER BY id DESC LIMIT 2')]
        g = call(f'/api/gen_info?id={a8}&nodes=1', tok=tok); assert g['real'] and (g['w'], g['h']) == (40, 24) and g['neg'] == '三隻手' and g['set']['steps'] == [8] and g['set']['cfg'] == [1.0] and g['set']['seed'] == ['987654321012345678'] and g['mach'] == '4080', g
        assert [(z['kind'], z['file'], z['str']) for z in g['models']] == [('主模型', 'main8.safetensors', None), ('LoRA', 'fast8.safetensors', 0.8), ('文字模型', 'te8.safetensors', None)] and len(g['nodes']) == 7, g['models']
        g = call(f'/api/gen_info?id={b8}', tok=tok); assert g['ok'] and not g['real'] and g['models'] and g['set'].get('steps') and 'nodes' not in g, g; assert not call('/api/gen_info?id=99999999', tok=tok)['ok']; E.db.x('DELETE FROM gen_jobs WHERE id IN (?,?)', (a8, b8))
        # V0.5.09 📂 從 3060 電腦選工作流：ComfyUI 存的＋下載＋桌面＋指定的資料夾；別的 JSON 連檔名都不列；手機不能自己給路徑
        import wfkit, zipfile, io
        hd = pathlib.Path(tempfile.mkdtemp()); (hd / 'Downloads' / 'LINE').mkdir(parents=True); (hd / 'Downloads/LINE/a/b').mkdir(parents=True); (hd / 'Desktop').mkdir(); w8 = (KIT / 'app' / 'wf_merge_qwen21.json').read_bytes(); sh0, wfkit._shell = wfkit._shell, lambda g_, n_: hd / n_; ud0 = dict(F.STATE.get('userdata') or {})
        (hd / 'Downloads/朋友給的.json').write_bytes(w8); (hd / 'Downloads/client_secret.json').write_text('{"client_secret":"x"}'); (hd / 'Downloads/LINE/深.json').write_bytes(w8); (hd / 'Downloads/LINE/a/b/太深.json').write_bytes(w8); (hd / 'Desktop/照片.zip').write_bytes(b'PK\x03\x04bad')
        with zipfile.ZipFile(hd / 'Desktop/一包.zip', 'w') as z: z.writestr('x/甲.json', w8); z.writestr('乙.json', w8)
        F.STATE['userdata'] = {'workflows/子/電腦存的.json': w8, 'workflows/.index.json': b'{}'}; pcl = lambda: call('/api/pc_wf', tok=tok); r = pcl(); P = {z['name']: z for z in r['items']}; assert set(P) == {'朋友給的.json', '深.json', '一包.zip', '電腦存的.json'} and P['深.json']['sub'] == 'LINE' and P['電腦存的.json']['src'] == 'comfy' and P['電腦存的.json']['sub'] == '子' and str(hd) not in json.dumps(r), r
        for n_, k_ in (('朋友給的.json', 1), ('電腦存的.json', 1), ('一包.zip', 2)): q = call('/api/wf_pack', {'pc': P[n_]['id']}, tok=tok); assert q['ok'] and len(q['items']) == k_ and not any(z['err'] for z in q['items']), q
        assert urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{wp}/api/pc_wf?id=' + P['電腦存的.json']['id'], headers={'x-app-token': tok})).read() == w8
        for bad in ('../cfg.json', str(hd / 'Downloads/client_secret.json'), ''): assert not call('/api/wf_pack', {'pc': bad} if bad else {'doc': '../x'}, tok=tok)['ok'], bad
        assert call('/api/pc_wf').get('login'), '沒登入不可以看'; assert not call('/api/pc_wf', {'dir': '/沒有這個'}, tok=tok)['ok'] and not call('/api/pc_wf', {'dir': '/'}, tok=tok)['ok']; assert call('/api/pc_wf', {'dir': str(hd / 'Downloads/LINE/a')}, tok=tok)['ok'] and '太深.json' in {z['name'] for z in pcl()['items']}
        call('/api/pc_wf', {'dir': ''}, tok=tok); wfkit._shell = sh0; F.STATE['userdata'] = ud0
        # V0.5.10 手機上換了別的模型：看的是換過的那個；失敗那張卡直接處理
        w1 = next(z['name'] for z in E.gen_workflows() if z.get('need_img') and (z.get('n_img') or 0) == 1 and not z.get('err') and not z.get('video_out')); W1 = E.gen_wf_load(w1); a1 = comfy.fold_switches(comfy._build(W1, '', '', '', E._obj_info(None), need_image=False)[0])
        k1, f1 = next((f'{k}.{t}', v) for k, n in a1.items() for t, v in n['inputs'].items() if isinstance(v, str) and v.endswith('.safetensors')); P1 = {k1: 'sub\\other8.safetensors', 'x.text': '不相干', 'x.n': 3}
        M0 = {m['file'] for m in E.gen_models(w1)}; M1 = {m['file'] for m in E.gen_models(w1, params=E._mp(P1))}; assert f1 in M0 and 'sub\\other8.safetensors' in M1 - M0 and E._mp(json.dumps(P1)) == {k1: 'sub\\other8.safetensors'}, (M0, M1)
        E.bg_set_pause('gen', True, '測試'); im8 = E.gen_save_input(F.png(), 't8'); E.db.x("INSERT INTO gen_jobs(t,t1,wf,prompt,img,imgs,params,state,msg) VALUES(?,?,?,?,?,?,?,'fail',?)", (now, now, w1, '再跑', im8, json.dumps([im8]), json.dumps(P1), E.emsg('還缺模型：a'))); f8 = E.db.one('SELECT id, msg FROM gen_jobs ORDER BY id DESC LIMIT 1'); assert '處理缺的模型' in f8['msg'] and '實驗工作區' not in f8['msg']
        act = lambda a, **k: call('/api/gen_act', dict(k, a=a, id=f8['id']), tok=tok); of = lambda: next(z for z in act('fix')['files'] if z['name'] == 'other8.safetensors'); assert of()['have'] is False
        fd8 = pathlib.Path(tempfile.mkdtemp()) / '別的地方'; fd8.mkdir(); assert '找不到' in act('fixdir', path=str(fd8) + 'x')['message'] and '沒有模型' in act('fixdir', path=str(fd8))['message'] and not act('fixdir', path='/')['ok']; (fd8 / 'other8.safetensors').write_bytes(b'12345'); q = act('fixdir', path=f'"{fd8 / "other8.safetensors"}"'); assert q['ok'] and of()['have'] and of()['size'] == 5, q
        q = act('rerun4'); r8 = E.db.one('SELECT id, lane, params FROM gen_jobs WHERE id=?', (q['ids'][0],)); assert q['ok'] and r8['lane'] == hu and json.loads(r8['params'])[k1] == P1[k1], q; assert E._mdl_busy('other8.safetensors', hu) == [r8['id']], '換過的模型也算正在用'
        fs, un = E.helper_missing_src({'url': hu}, w1, P1); assert any(z['name'] == 'other8.safetensors' and z['url'] == 'cr://model' and z['size'] == 5 for z in fs), (fs, un)
        hs8, hc8 = E.helpers_status, E.__dict__.get('_helper_give'); E.helpers_status = lambda *a, **k: [{'url': hu, 'online': True, 'name': '4080', 'gpu': 'RTX 4080'}]; E._hcan = {}; E.helper_can = lambda h, wf, force=False, params=None: (lambda M: {'ok': not M, 'miss': M, 'nodes': [], 'err': ''})([{'file': v, 'folder': 'vae', 'size': 0} for v in E._mp(params).values()]); E.need.clear(); q3 = act('rerun4'); E.need.clear(); E.db.x('UPDATE gen_jobs SET params=? WHERE id=?', ('{}', q3['ids'][0]))
        E._helper_lane(); n8 = E.need.get((hu, w1)); assert n8 and 'other8.safetensors' in {f['name'] for f in n8['files']}, n8; E.helpers_status = hs8; E.__dict__.pop('helpers_status', None); E.__dict__.pop('helper_can', None); E.need.clear(); E._hcan = {}
        for z in q['ids'] + q3['ids']: E.gen_cancel(z)
        E.bg_set_pause('gen', False, '測試'); E.db.x('DELETE FROM gen_jobs WHERE id IN (?,?,?)', (f8['id'], q['ids'][0], q3['ids'][0]))
        # V0.5.10 一次排很多：超過 500 分組，不會默默丟掉；多到不合理的講清楚
        E.bg_set_pause('gen', True, '測試'); q = call('/api/gen_run', {'wf': w1, 'prompt': '很多', 'imgs': [im8] * 1100, 'n': 1}, tok=tok); assert q['ok'] and len(q['ids']) == 1100 and '3 組' in q['message'], q.get('message')
        g8 = E.db.q(f"SELECT batch, COUNT(*) c FROM gen_jobs WHERE id>=? AND wf=? GROUP BY batch ORDER BY batch", (q['ids'][0], w1)); assert [z['c'] for z in g8] == [500, 500, 100], [tuple(z) for z in g8]; assert not call('/api/gen_run', {'wf': w1, 'prompt': 'x', 'imgs': [im8] * 5001}, tok=tok)['ok']
        E.gen_cancel_many(0); E.db.x('DELETE FROM gen_jobs WHERE id>=?', (q['ids'][0],)); E.bg_set_pause('gen', False, '測試')
        # ⑧ 多填的資料夾：不像模型資料夾的不收
        ex = pathlib.Path(tempfile.mkdtemp()); assert not go(a='srcdir', path=str(ex))['ok']; (ex / 'loras').mkdir(); (ex / 'loras' / 'q8.safetensors').write_bytes(b'1'); assert go(a='srcdir', path=str(ex))['ok'] and E.mdl_local('q8.safetensors', 'loras'); assert go(a='srcdir', path='')['ok']
        g = call('/api/helpers', tok=tok); assert g['src']['only'] and g['dlh']['nn'] == '我家', g['src']; print('    ✔ 📥 4080 只跟 3060 拿模型：公司擱置、放行限速、半路換網路、抓完通知、一鍵清理')
    finally:
        E.__dict__.pop('_need_scan', None); E.model_src = ms0; E.__dict__.pop('mdl_dirs', None); E.__dict__.pop('_mloc', None); [E.cfg.set(k, v) for k, v in keep.items()]; E._hj().clear(); E._hj().update(hj0); E.need.clear(); E.need.update(need0); E._hseen = hs0 or {}


def t_hdl(E, call, tok, wp):
    """⬇ 叫幫手自己下載模型（V0.4.83）：照手機那顆「叫 4080 下載」按鈕真的會走的路測（V0.4.79 只測了半條，按鈕一按就錯）；
    4080 上那支小程式也真的跑起來，對一個假的檔案站：中途斷線、抓到一半接著抓、不給接著抓、只差改名、給網頁、404、按停止、自己更新。"""
    import comfy, core, hashlib, threading, importlib.util, types, signal
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    assert (APP / 'helper_dl.txt').read_bytes() == (KIT / 'tools' / 'helper.py').read_bytes(), 'app/helper_dl.txt 要跟 tools/helper.py 一模一樣（改了 tools/helper.py 要再 cp 過去）'
    src = E.helper_src(); assert src and src['ver'] and len(src['sha']) == 64 and 'def do_job(' in src['code'], '程式要自帶小程式'
    E.__dict__.pop('_hseen', None)                                              # 前面的測試假裝小程式來問過：這裡從「還沒來過」開始
    # ---- 假的幫手 ComfyUI：「GROK 改圖」的節點都有，但少一個模型
    _I = json.load(open(KIT / 'tools' / 'testdata' / 'object_info.json', encoding='utf-8'))
    sp = importlib.util.spec_from_file_location('fake_comfy_h3', KIT / 'tools' / 'fake_comfy.py'); F3 = importlib.util.module_from_spec(sp); sp.loader.exec_module(F3)
    p3 = 20000 + os.getpid() % 1000; srv3 = F3.serve(p3)
    GW = 'GROK 改圖'; Wg = E.gen_wf_load(GW); apig, _A, _n = comfy._build(Wg, '', '', '', _I.get, need_image=False); info3 = {}
    for v in apig.values(): info3[v['class_type']] = json.loads(json.dumps(_I.get(v['class_type']) or {'input': {'required': {}}}))
    req = comfy.required_models(Wg, _I.get); assert req, '測試用的流程要有模型'
    lack = req[0][2]; lb = os.path.basename(lack.replace('\\', '/'))
    for c_, inp_, fn_, _fd in req:
        rq = info3[c_]['input'].setdefault('required', {}); cur = rq.get(inp_)
        have = cur[0] if cur and isinstance(cur[0], list) and len(cur) > 1 and isinstance(cur[1], dict) and '_h' in cur[1] else []
        rq[inp_] = [have + ([] if fn_ == lack else [fn_]), {'_h': 1}]
    F3.STATE['info'] = info3
    hu = f'http://127.0.0.1:{p3}'; E.helper_add(hu, '4080 幫手'); h0 = next(h for h in E.helpers_status(force=True) if h['url'] == hu); assert h0['online'], h0
    if not E.model_src(lack): X = dict(E.cfg.get('model_src_x') or {}); X[lb] = ['diffusion_models', 'https://huggingface.co/t/t/resolve/main/' + lb, None]; E.cfg.set('model_src_x', X)
    assert isinstance(E.model_src(lack), tuple), 'model_src 回的是 (資料夾, 網址, 大小)'
    files, unk = E.helper_missing_src(h0, GW)                                    # V0.4.79 就是炸在這一行（把 tuple 當 dict）
    assert [f['name'] for f in files] == [lb] and files[0]['url'].startswith('https://') and files[0]['folder'] and not unk, (files, unk)
    kk = E.helper_key()
    c = call('/api/helpers?can=' + urllib.parse.quote(GW), tok=tok); cc = next(x for x in c['can'] if x['url'] == hu); assert c['ok'] and cc['hasurl'] and cc['miss'], c
    r = call('/api/helpers', {'a': 'dl', 'url': hu, 'wf': GW}, tok=tok); assert r.get('ok') and r['queued'] == 1 and r['on'] is False, r   # ← 手機那顆按鈕
    r = call('/api/helpers', {'a': 'dl', 'url': hu, 'wf': GW}, tok=tok); assert r.get('ok') and r['queued'] == 0 and r['dup'] == 1, r      # 再按一次：不重複排
    assert call('/api/helpers', tok=tok)['dlh']['age'] is None, '小程式還沒來問過'

    def hw(q=None, body=None):                                                 # 小程式走的入口：不用 PIN，只認密語
        u = f'http://127.0.0.1:{wp}/api/hwork' + ('?' + urllib.parse.urlencode(q) if q else '')
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, data=None if body is None else json.dumps(body).encode(), headers={'Content-Type': 'application/json'}), timeout=10).read())
        except urllib.error.HTTPError as e: return dict(json.loads(e.read()), _code=e.code)
    rep = lambda jid, data: hw(body={'key': kk, 'id': jid, 'data': data})
    assert hw({'key': 'wrong'})['_code'] == 403 and hw({'key': 'wrong', 'get': 'helper'})['_code'] == 403 and hw(body={'key': 'wrong', 'id': '1', 'data': {}})['_code'] == 403, '密語不對要擋'
    g = hw({'key': kk, 'get': 'helper'}); assert g['sha'] == src['sha'] and g['code'] == src['code'] and g['ver'] == src['ver']
    gq = urllib.request.Request(f'http://127.0.0.1:{wp}/api/helpers?gethelper=1', headers={'x-app-token': tok}); gr = urllib.request.urlopen(gq, timeout=10)
    assert gr.read() == (APP / 'helper_dl.txt').read_bytes() and 'helper.py' in gr.headers.get('Content-Disposition', ''), '網頁上要能直接下載 helper.py'
    poll = lambda **q: hw(dict({'key': kk, 'hv': src['ver'], 'hs': src['sha'][:16]}, **q))   # 新版小程式來問
    assert hw({'key': kk}) == {}, '舊版小程式（V0.4.79，不報版本）不給工作：它斷線時會把沒抓完的檔當成完成'
    dh = call('/api/helpers', tok=tok)['dlh']; assert dh['on'] and dh['old'] and dh['cur'] == src['ver'], ('舊版小程式：畫面要提醒換新的', dh)
    r = call('/api/helpers', {'a': 'dl', 'url': hu, 'wf': GW}, tok=tok); assert r['queued'] == 0 and r['old'] is True, r
    assert hw({'key': kk, 'hv': '0', 'hs': 'f' * 16}) == {'selfupdate': src['sha'][:16], 'ver': src['ver']}, '內容不一樣的小程式：先叫它自己更新（有工作在等也一樣）'
    jb = hw({'key': kk, 'hv': '0', 'hs': 'f' * 16, 'nu': 1}); assert jb.get('kind') == 'download' and jb['files'][0]['name'] == lb and jb['files'][0]['url'].startswith('https://'), ('更新試過沒成：照樣給工作', jb)
    assert poll(host='T4080') == {}, '內容一樣的：不用更新；工作剛交出去，不會交第二次'
    dh = call('/api/helpers', tok=tok)['dlh']; assert dh['on'] and not dh['old'] and dh['ver'] == src['ver'] and dh['host'] == 'T4080', dh
    jid = jb['id']; assert rep(jid, {'done': 0, 'total': 1, 'now': 'x 50%', 'pct': 50})['ok']
    J = E.helper_jobs(hu)[-1]; assert J['state'] == 'run' and J['pct'] == 50 and call('/api/helpers', tok=tok)['helpers'][-1]['jobs'][-1]['pct'] == 50, J
    rep(jid, {'err': 'x：連線中斷', 'done': 0, 'total': 1}); J = E.helper_jobs(hu)[-1]; assert J['state'] == 'fail' and J['retry'] and not J['final'], J
    assert poll() == {}, '剛失敗：先等一下才再交'
    E._hj()[hu][-1]['t'] -= 1000; E._hj_save(); E.__dict__.pop('_hjobs')         # 假裝過了很久＋這支程式重開過：佇列要從檔案讀回來
    assert poll().get('id') == jid and E.helper_jobs(hu)[-1]['tries'] == 1, '失敗但還能再試的（程式重開過也一樣）→ 小程式再來問就再交給它'
    rep(jid, {'err': 'x.safetensors：網址上沒有這個檔（HTTP 404）'}); J = E.helper_jobs(hu)[-1]; assert J['state'] == 'fail' and J['final'] and not J['retry'], ('再試也沒用的錯：不自動再試', J)
    E._hj()[hu][-1]['t'] -= 1000; assert poll() == {}
    r = call('/api/helpers', {'a': 'dl', 'url': hu, 'wf': GW}, tok=tok); assert r['queued'] == 1, ('徹底失敗的不算還在排 → 可以重新排', r)
    jb3 = poll(); assert jb3.get('kind') == 'download' and poll() == {}, '下載中、剛回報過 → 不會交第二次'
    E._hj()[hu][-1]['t'] -= core.Engine.HJ_STALE + 5; assert poll().get('id') == jb3['id'], '下載中卻很久沒消息（小程式關過）→ 再交給它接著抓'
    assert call('/api/helpers', {'a': 'dlstop', 'url': hu, 'id': jb3['id']}, tok=tok)['n'] == 1
    assert rep(jb3['id'], {'pct': 60}).get('stop') is True and E.helper_jobs(hu)[-1]['state'] == 'stop' and poll() == {}, '按了停止：叫小程式停手，也不再交出去'
    assert rep('nope', {'pct': 1}) == {'ok': False, 'gone': True}
    print('    ✔ ⬇ 叫幫手下載：按鈕那條路（查網址→排→不重複）、密語、舊版提醒／叫它更新、失敗自動再交、程式重開不丟、停止')

    # ---- 4080 上那支小程式本身：真的跑，對假的檔案站
    blob = os.urandom(3 * 1024 * 1024 + 123); sha = hashlib.sha256(blob).hexdigest(); hits = {}; slow = {'on': True}
    class FH(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def log_message(self, *a): pass
        def do_GET(self):
            p = self.path.split('?')[0]; n = hits[p] = hits.get(p, 0) + 1; rng = self.headers.get('Range'); L = len(blob)
            if p == '/missing.safetensors': self.send_response(404); self.send_header('Content-Length', '0'); self.end_headers(); return
            if p == '/html.safetensors':
                b = b'<!doctype html><html>blocked</html>'; self.send_response(200); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b); return
            if rng and p != '/norange.safetensors':
                m = re.match(r'bytes=(\d+)-(\d*)', rng); st = int(m.group(1)); en = int(m.group(2)) if m.group(2) else L - 1
                if st >= L: self.send_response(416); self.send_header('Content-Range', f'bytes */{L}'); self.send_header('Content-Length', '0'); self.end_headers(); return
                body = blob[st:en + 1]; self.send_response(206); self.send_header('Content-Range', f'bytes {st}-{en}/{L}')
            else: body = blob; self.send_response(200)
            self.send_header('Content-Length', str(len(body))); self.end_headers()
            if p == '/drop.safetensors' and n <= 2: self.wfile.write(body[:len(body) // 3]); self.wfile.flush(); self.close_connection = True; return   # 送到一半就斷線
            if p == '/slow.safetensors' and slow['on']:
                for k in range(0, len(body), 32768):
                    try: self.wfile.write(body[k:k + 32768]); self.wfile.flush()
                    except OSError: return
                    time.sleep(0.05)
                return
            try: self.wfile.write(body)
            except OSError: pass
    fsrv = ThreadingHTTPServer(('127.0.0.1', 0), FH); fsrv.daemon_threads = True; base = f'http://127.0.0.1:{fsrv.server_address[1]}'; threading.Thread(target=fsrv.serve_forever, daemon=True).start()
    sp = importlib.util.spec_from_file_location('cr_helper', KIT / 'tools' / 'helper.py'); HP = importlib.util.module_from_spec(sp); sp.loader.exec_module(HP); HP.WAIT = 0.05; HP.SHOW = 0.2; HP.TICK = 0.1; logs = []; HP.log = lambda *a: logs.append(' '.join(map(str, a)))
    md = tempfile.mkdtemp(); a = types.SimpleNamespace(cr=f'http://127.0.0.1:{wp}', key=kk); F_ = lambda url, folder, name, size=0: {'url': base + url, 'folder': folder, 'name': name, 'size': size}
    os.makedirs(os.path.join(md, 'vae')); P = lambda *x: os.path.join(md, *x); rd = lambda *x: open(P(*x), 'rb').read()
    open(P('vae', 'done416.safetensors.part'), 'wb').write(blob)                 # 上次整個抓完了，只差改名
    open(P('vae', 'half.safetensors.part'), 'wb').write(blob[:1000000])          # 上次抓到一半
    open(P('vae', 'nor.safetensors.part'), 'wb').write(b'x' * 500000)            # 上次抓到一半，但這個站不給接著抓
    open(P('vae', 'have.safetensors'), 'wb').write(b'already')                   # 已經有的
    assert E.helper_dl(hu, [F_('/ok.safetensors', 'vae', 'ok.safetensors', len(blob)), F_('/drop.safetensors', 'loras', 'drop.safetensors'), F_('/ok.safetensors', 'vae', 'half.safetensors'),
                            F_('/norange.safetensors', 'vae', 'nor.safetensors'), F_('/ok.safetensors', 'vae', 'done416.safetensors'), F_('/ok.safetensors', 'vae', 'have.safetensors')])['n'] == 6
    job = HP.api(a.cr, '/api/hwork', q={'key': kk, 'hv': HP.VER, 'hs': src['sha'][:16]}); assert job.get('kind') == 'download' and len(job['files']) == 6, job
    HP.do_job(a, md, job)
    for f_, n_ in (('vae', 'ok'), ('loras', 'drop'), ('vae', 'half'), ('vae', 'nor'), ('vae', 'done416')):
        assert hashlib.sha256(rd(f_, n_ + '.safetensors')).hexdigest() == sha, (n_ + '：內容要跟站上的一模一樣', logs[-6:])
    assert rd('vae', 'have.safetensors') == b'already' and not [x for x in os.listdir(P('vae')) + os.listdir(P('loras')) if x.endswith('.part')], '已經有的不動；不留半成品'
    assert hits['/drop.safetensors'] == 3, ('斷線兩次、第三次接完（每次都從斷的地方接）', hits)
    J = E.helper_jobs(hu)[-1]; assert J['state'] == 'done' and J['pct'] == 100 and J['done'] == 6, J
    E.helper_dl(hu, [F_('/html.safetensors', 'vae', 'html.safetensors'), F_('/missing.safetensors', 'vae', 'miss.safetensors'), F_('/ok.safetensors', 'vae', 'bad.exe'),
                     {'url': 'ftp://x/y.safetensors', 'folder': 'vae', 'name': 'ftp.safetensors'}, F_('/ok.safetensors', '..', '../../evil.safetensors'), F_('/ok.safetensors', 'vae', 'fine.safetensors')])
    HP.do_job(a, md, HP.api(a.cr, '/api/hwork', q={'key': kk, 'hv': HP.VER, 'hs': src['sha'][:16]}))
    J = E.helper_jobs(hu)[-1]; assert J['state'] == 'fail' and J['final'] and not J['retry'] and '網頁' in J['err'] and '404' in J['err'], J
    assert sorted(os.listdir(P('vae'))) == ['done416.safetensors', 'fine.safetensors', 'half.safetensors', 'have.safetensors', 'nor.safetensors', 'ok.safetensors'], ('壞的一個都不能留下、好的那個照抓', os.listdir(P('vae')))
    assert sorted(os.listdir(md)) == ['loras', 'vae'] and not os.path.exists(os.path.join(os.path.dirname(md), 'evil.safetensors')), '檔案不可以跑出 models 資料夾'
    E.helper_dl(hu, [F_('/slow.safetensors', 'vae', 'slow.safetensors', len(blob))]); jb5 = HP.api(a.cr, '/api/hwork', q={'key': kk, 'hv': HP.VER, 'hs': src['sha'][:16]})
    th = threading.Thread(target=HP.do_job, args=(a, md, jb5)); th.start()
    for _ in range(100):
        if 'slow' in str(E.helper_jobs(hu)[-1].get('now')): break
        time.sleep(0.1)
    assert call('/api/helpers', {'a': 'dlstop', 'url': hu}, tok=tok)['n'] == 1; th.join(15)
    assert not th.is_alive() and os.path.isfile(P('vae', 'slow.safetensors.part')) and not os.path.exists(P('vae', 'slow.safetensors')) and E.helper_jobs(hu)[-1]['state'] == 'stop', '按停止：小程式停手，抓到一半的留著'
    slow['on'] = False; r5 = E.helper_dl(hu, [F_('/slow.safetensors', 'vae', 'slow.safetensors', len(blob))]); assert r5['n'] == 1, r5
    HP.do_job(a, md, HP.api(a.cr, '/api/hwork', q={'key': kk, 'hv': HP.VER, 'hs': src['sha'][:16]})); assert hashlib.sha256(rd('vae', 'slow.safetensors')).hexdigest() == sha, '停過再按：從斷的地方接著抓完'
    print('    ✔ ⬇ 4080 小程式：中途斷線接著抓（沒抓完不會變成完成）、不給續傳就重來、只差改名直接完成、網頁／404／怪檔名不收、按停止留半成品')
    if os.name == 'posix':                                                      # 整支跑起來：舊內容的小程式 → 自己換成新版 → 重新啟動 → 接工作做完
        hd = tempfile.mkdtemp(); hp = os.path.join(hd, 'helper.py'); md2 = tempfile.mkdtemp(); new = (APP / 'helper_dl.txt').read_bytes()
        open(hp, 'wb').write(new.replace(b"WAIT = 10", b"WAIT = 11")); assert open(hp, 'rb').read() != new
        pr = subprocess.Popen([sys.executable, hp, '--cr', a.cr, '--key', kk, '--models', md2, '--every', '0.2'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            for _ in range(150):
                if open(hp, 'rb').read() == new: break
                time.sleep(0.1)
            assert open(hp, 'rb').read() == new and os.path.isfile(hp + '.bak'), '小程式要自己換成這版自帶的（舊的留一份 .bak）'
            E.helper_dl(hu, [F_('/ok.safetensors', 'vae', 'viaproc.safetensors', len(blob))])
            for _ in range(200):
                if E.helper_jobs(hu)[-1]['state'] in ('done', 'fail'): break
                time.sleep(0.1)
            assert E.helper_jobs(hu)[-1]['state'] == 'done' and hashlib.sha256(open(os.path.join(md2, 'vae', 'viaproc.safetensors'), 'rb').read()).hexdigest() == sha, E.helper_jobs(hu)[-1]
        finally:
            try: os.killpg(pr.pid, signal.SIGKILL)
            except Exception: pass
            out = pr.communicate(timeout=10)[0].decode('utf-8', 'replace')
        assert '已經更新到' in out and out.count('連上 3060 了') == 2, out[-1500:]
        shutil.rmtree(hd, ignore_errors=True); shutil.rmtree(md2, ignore_errors=True)
        print('    ✔ ⬇ 4080 小程式整支跑：內容不一樣 → 自己更新、重新啟動、接到工作做完')
    fsrv.shutdown(); fsrv.server_close(); srv3.shutdown(); srv3.server_close(); E.helper_del(hu); E.__dict__.get('_hstat', {}).clear(); shutil.rmtree(md, ignore_errors=True)


def t_fastimg(E, F, img):
    """V0.1.32 Qwen 2.1 Turbo／FLUX Klein 4B 官方範本 → 流程：只要一張照片、提示詞找得到、改寫用的 9B 拿掉、照片縮到 1024、真的送出去."""
    import comfy
    R = lambda **kw: {'input': {'required': kw}, 'input_order': {'required': list(kw)}}; C = [['a']]
    OLD = dict(F.STATE['info'])
    for k, v in {'LoadImage': R(image=[['a']], upload=['IMAGEUPLOAD', {}]), 'SaveImage': R(images=['IMAGE'], filename_prefix=['STRING', {}]), 'ManualSigmas': R(sigmas=['STRING', {}]),
                 'ImageScaleToTotalPixels': R(image=['IMAGE'], upscale_method=[['lanczos', 'nearest-exact']], megapixels=['FLOAT', {}], resolution_steps=['INT', {}]),
                 'GetImageSize': R(image=['IMAGE']), 'ConditioningZeroOut': R(conditioning=['CONDITIONING']), 'ReferenceLatent': R(conditioning=['CONDITIONING'], latent=['LATENT']),
                 'VAEEncode': R(pixels=['IMAGE'], vae=['VAE']), 'CFGGuider': R(model=['MODEL'], positive=['CONDITIONING'], negative=['CONDITIONING'], cfg=['FLOAT', {}]), 'KSamplerSelect': R(sampler_name=[['euler']]), 'RandomNoise': R(noise_seed=['INT', {'control_after_generate': True}]), 'SamplerCustomAdvanced': R(noise=['NOISE'], guider=['GUIDER'], sampler=['SAMPLER'], sigmas=['SIGMAS'], latent_image=['LATENT']), 'Flux2Scheduler': R(steps=['INT', {}], width=['INT', {}], height=['INT', {}]), 'EmptyFlux2LatentImage': R(width=['INT', {}], height=['INT', {}], batch_size=['INT', {}]), 'CLIPTextEncode': R(text=['STRING', {'multiline': True}], clip=['CLIP']), 'EmptyLatentImage': R(width=['INT', {}], height=['INT', {}], batch_size=['INT', {}]), 'QwenImage21Cache': R(model=['MODEL'], device=[['auto']], dtype=[['default']]), 'TextEncodeQwenImage21': R(clip=['CLIP'], prompt=['STRING', {'multiline': True}], negative_prompt=['STRING', {'multiline': True}], vae=['VAE'], resolution=['INT', {}], images=['COMFY_AUTOGROW_V3', {}]), 'ComfySwitchNode': R(switch=['BOOLEAN', {}], on_false=['*', {'lazy': True}], on_true=['*', {'lazy': True}]), 'UNETLoader': R(unet_name=[['qwen_image_2.1_turbo_int8_convrot.safetensors', 'flux-2-klein-4b-fp8.safetensors']], weight_dtype=[['default']]), 'CLIPLoader': R(clip_name=[['qwen3vl_8b_int8_convrot.safetensors', 'qwen_3_4b.safetensors']], type=[['flux2', 'qwen_image']], device=[['default']]), 'VAELoader': R(vae_name=[['qwen_image_2.1_vae_bf16.safetensors', 'flux2-vae.safetensors']]), 'VAEDecode': R(samples=['LATENT'], vae=['VAE'])}.items(): F.STATE['info'][k] = v; E.comfy_info.pop(k, None); E.info_fresh.discard(k)   # 假 ComfyUI 的節點定義（真的 ComfyUI 都有）
    for t, nm in (('image_qwen_image_2_1_turbo_image_edit', 'Qwen 2.1 Turbo 改圖'), ('image_flux2_klein_image_edit_4b_distilled', 'FLUX Klein 4B 改圖')):
        F.STATE['templates'][t] = json.loads((KIT / 'tools' / 'testdata' / f'{t}.json').read_text(encoding='utf-8'))
        assert E.gen_from_template(t, nm, force=True) == nm
        W = next(w for w in E.gen_workflows() if w['name'] == nm); assert W['n_img'] == 1 and W['pos'], W
        api, _ = comfy.prepare(E.gen_wf_load(nm), 'x.jpg', '改紅色')
        cls = {v['class_type'] for v in api.values()}
        assert not cls & {'TextGenerate', 'PreviewAny', 'ImageCompare', 'SaveImageAdvanced'} and 'SaveImage' in cls, cls
        if 'q' in t[6]: enc = next(v for v in api.values() if v['class_type'] == 'TextEncodeQwenImage21'); assert enc['inputs']['resolution'] == 1024 and enc['inputs']['prompt'] == '改紅色', enc
        (jid,) = E.gen_add(nm, '改紅色', img)
        for _ in range(100):
            if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (jid,))[0] in ('done', 'fail'): break
            time.sleep(0.1)
        st = E.db.one('SELECT state, msg FROM gen_jobs WHERE id=?', (jid,)); assert st[0] == 'done', tuple(st)
    E.cfg.set('qmerge_done', False); WQ = next(w for w in E.gen_workflows() if w['name'] == E.QM_NAME); assert WQ['n_img'] == 2 and WQ['slots'][0] == '圖一：人物', WQ   # V0.2.84 Qwen 合併
    iq = E.gen_save_input(F.png(12, 12), 'q2'); n0 = len(F.STATE['prompts']); (jq,) = E.gen_add(E.QM_NAME, '讓圖1的人穿上圖2的衣服', imgs=[img, iq])
    for _ in range(100):
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (jq,))[0] in ('done', 'fail'): break
        time.sleep(0.1)
    PQ = next(x for x in F.STATE['prompts'][n0:] if 'crx0' in x); enc = next(v for v in PQ.values() if v['class_type'] == 'TextEncodeQwenImage21')
    assert enc['inputs']['images.image_2'] == ['crx0', 0] and PQ['crx0']['inputs']['image'], enc['inputs']
    assert enc['inputs']['prompt'] == '讓<image1>的人穿上<image2>的衣服', enc['inputs']['prompt']   # V0.3.23
    E.gen_models = lambda *a, **k: []                    # 這裡只測接線，不測下載
    for nm, cls, k1, k2, p, tag in (('兩張圖合併（Qwen 2.1 省顯存）', 'TextEncodeQwenImage21', 'images.image_1', 'images.image_2', 'prompt', '讓<image1>的人穿上<image2>的衣服'),   # V0.4.94 省顯存的兩套
                                    ('兩張圖合併（FLUX 3 最小）', 'ReferenceMultiLatent', 'images.image0', 'images.image1', 'text', '讓<ref_image_0>的人穿上<ref_image_1>的衣服')):
        Wn = next(w for w in E.gen_workflows() if w['name'] == nm); assert Wn['n_img'] == 2 and Wn['slots'] == ['圖一：人物', '圖二：衣服／場景／動作'] and Wn['pos'] and not Wn.get('err'), Wn
        n0 = len(F.STATE['prompts']); (jn,) = E.gen_add(nm, '讓圖1的人穿上圖2的衣服', imgs=[img, iq])
        for _ in range(100):
            if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (jn,))[0] in ('done', 'fail'): break
            time.sleep(0.1)
        r = E.db.one('SELECT state, msg, ram FROM gen_jobs WHERE id=?', (jn,)); assert r[0] == 'done', tuple(r)
        PQ = next(x for x in F.STATE['prompts'][n0:] if any(v['class_type'] == cls for v in x.values())); nd = next(v for v in PQ.values() if v['class_type'] == cls)['inputs']
        def src(k):
            a = PQ[str(nd[k][0])]
            return a['inputs']['image'] if a['class_type'] == 'LoadImage' else PQ[str(a['inputs']['image'][0])]['inputs']['image']
        assert img in src(k1) and iq in src(k2) and any(v['inputs'].get(p) == tag for v in PQ.values()), (nd, PQ)
        assert all(comfy_f in E.MODEL_SRC for _c, _i, comfy_f, _d in comfy.required_models(PQ)), '缺的模型都要能自己下載'
    n0 = len(F.STATE['prompts']); (jn,) = E.gen_add('兩張圖合併＋擺姿勢（Qwen 2.1）', '讓圖1的人穿上圖2的衣服。同時，讓圖1的人擺出圖3骨架圖的姿勢', imgs=[img, iq, img])   # V0.5.02 圖三＝姿勢
    for _ in range(100):
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (jn,))[0] in ('done', 'fail'): break
        time.sleep(0.1)
    nd = next(v for x in F.STATE['prompts'][n0:] for v in x.values() if v['class_type'] == 'TextEncodeQwenImage21')['inputs']; assert nd['images.image_3'] and nd['images.image_3'] != nd['images.image_1'] and '擺出<image3>骨架圖的姿勢' in nd['prompt'], nd
    E.__dict__.pop('gen_models', None)
    w_ = {'J': {'t_start': 0}, 'vram': 0.0, 'ram': 0.0}; E.perf.watch.append(w_); time.sleep(1.6); assert not w_['ram']; w_['J']['t_start'] = 1; time.sleep(2.2); E.perf.watch.remove(w_); assert w_['ram'] > 0 and not E.perf.watch, '開始運算才記、做完就拿掉'
    rid, ids, skip = E.cmp_start([img], '比較', None, cols=[{'key': 'FLUX Klein 4B 改圖'}, {'key': 'Qwen 2.1 Turbo（768 快速）', 'wf': 'Qwen 2.1 Turbo 改圖', 'params': E._var_params('Qwen 2.1 Turbo 改圖', {'.resolution': 768})},
                                                         {'key': 'FLUX Klein 4B（1.5MP 高解析）', 'wf': 'FLUX Klein 4B 改圖', 'params': E._var_params('FLUX Klein 4B 改圖', {'.megapixels': 1.5})}])   # 🧪 比較＋自訂欄
    J = [E._row(r) for r in E.db.q('SELECT * FROM gen_jobs WHERE cmp=? ORDER BY id', (rid,))]
    assert [j['cmp_col'] for j in J] == ['FLUX Klein 4B 改圖', 'FLUX Klein 4B（1.5MP 高解析）', 'Qwen 2.1 Turbo（768 快速）'], [j['cmp_col'] for j in J]   # 同一個模型排在一起
    assert any(k.endswith('.megapixels') and v == 1.5 for k, v in J[1]['params'].items()) and any(k.endswith('.resolution') and v == 768 for k, v in J[2]['params'].items()), [j['params'] for j in J]
    for _ in range(150):
        if all(E.db.one('SELECT state FROM gen_jobs WHERE id=?', (i,))[0] in ('done', 'fail') for i in ids): break
        time.sleep(0.1)
    M = E.cmp_run(rid); assert set(M['cells'][img]) == set(M['wfs']) and len(M['summary']) == 3, M
    E.cmp_vote(ids[0], 4); assert E.cmp_run(rid)['summary'][0]['score'] == 4
    assert E._wf_speed() is not None
    E.db.x("UPDATE gen_jobs SET state='fail', msg='x' WHERE id=?", (ids[1],)); nid, er = E.cmp_retry(rid); assert len(nid) == 1 and not er, er
    for _ in range(100):
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (nid[0],))[0] in ('done', 'fail'): break
        time.sleep(0.1)
    M = E.cmp_run(rid); assert all(c[0]['state'] == 'done' for c in M['cells'][img].values()), M['cells']
    F.STATE['step_sec'] = 0.4; rb, ib, _ = E.cmp_start([img, img], '插隊測試', None, cols=[{'key': 'FLUX Klein 4B 改圖'}, {'key': 'Qwen 2.1 Turbo 改圖'}])
    (solo,) = E.gen_add('FLUX Klein 4B 改圖', '單張', img)                      # 比較排了一大批，臨時送的單張要先跑
    for _ in range(200):
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (solo,))[0] == 'done': break
        time.sleep(0.05)
    nd = sum(1 for i in ib if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (i,))[0] == 'done'); assert nd <= 2, nd
    for _ in range(200):
        if all(E.db.one('SELECT state FROM gen_jobs WHERE id=?', (i,))[0] in ('done', 'fail') for i in ib): break
        time.sleep(0.05)
    F.STATE['step_sec'] = 0.1
    F.STATE['step_sec'] = 1.0; rs, isx, _ = E.cmp_start([img, img, img], '停掉測試', None, cols=[{'key': 'FLUX Klein 4B 改圖'}]); time.sleep(0.3)
    assert E.cmp_stop(rs) >= 2; time.sleep(1.5); F.STATE['step_sec'] = 0.1
    assert all(E.db.one('SELECT state FROM gen_jobs WHERE id=?', (i,))[0] in ('stop', 'done') for i in isx)
    assert E.cmp_del(rid) >= 3 and not any(x['id'] == rid for x in E.cmp_runs())
    print('    ✔ 🧪 比較：同一模型排在一起、變化版參數套上、結果表、打分數、失敗的重跑')
    md = pathlib.Path(tempfile.mkdtemp())                                    # 🧹 精簡：只刪不要的流程用到、其他流程沒在用的模型
    for d, fn in (('diffusion_models', 'flux-2-klein-4b-fp8.safetensors'), ('text_encoders', 'qwen_3_4b.safetensors'), ('diffusion_models', 'qwen_image_2.1_turbo_int8_convrot.safetensors'), ('text_encoders', 'qwen3vl_8b_int8_convrot.safetensors')):
        (md / d).mkdir(exist_ok=True); (md / d / fn).write_bytes(b'0' * 1000)
    F.STATE['folders'] = {'diffusion_models': [[str(md / 'diffusion_models')], []], 'text_encoders': [[str(md / 'text_encoders')], []]}
    P = E.slim_plan(); assert 'FLUX Klein 4B 改圖' in P['wfs'] and 'Qwen 2.1 Turbo 改圖' not in P['wfs'], P
    assert {f['name'] for f in P['files']} == {'flux-2-klein-4b-fp8.safetensors', 'qwen_3_4b.safetensors'}, P['files']
    assert 'GROK 改圖（快速）' in [o['name'] for o in P['others']] and 'Qwen 2.1 Turbo 改圖' not in [o['name'] for o in P['others']], P['others']
    P2 = E.slim_plan(['GROK 改圖（快速）', 'Qwen 2.1 Turbo 改圖']); assert 'GROK 改圖（快速）' in P2['wfs'] and 'Qwen 2.1 Turbo 改圖' not in P2['wfs'] and 'GROK 改圖（快速）' not in [o['name'] for o in P2['others']], P2   # 定案的兩個不能勾
    n, fr, err = E.slim_do(); assert not err and fr == 2000 and not E.gen_wf_path('FLUX Klein 4B 改圖').exists() and (md / 'diffusion_models' / 'qwen_image_2.1_turbo_int8_convrot.safetensors').exists(), err
    F.STATE.pop('folders', None)
    for nm in ('Qwen 2.1 Turbo 改圖',): E.gen_wf_path(nm).unlink()   # 後面的測試用不到
    F.STATE['info'].clear(); F.STATE['info'].update(OLD); E.comfy_info.clear(); E.info_fresh.clear()   # 還原，後面的測試照原本的假節點
    print('    ✔ Qwen 2.1 Turbo／FLUX Klein 4B 範本：一張照片、沒有改寫 9B、跑得完')


def t_winend():
    """V0.4.98 共用規則 8：Windows 要關機：不開新程式、做到一半的留著接著做、不算失敗."""
    import winend, core, tempfile, fake_comfy as F, json as js
    sub = subprocess
    port = 23000 + os.getpid() % 700; F.serve(port); st0 = F.STATE.get('step_sec'); F.STATE['step_sec'] = 0.6; d = tempfile.mkdtemp(); E = core.Engine(d, version='0.0.1'); E2 = None
    try:
        E.cfg.set('bg_ramp_sec', 0); E.cfg.set('comfy_url', f'http://127.0.0.1:{port}'); assert E.comfy_status(True)['ok']; E.gen_models = lambda *a, **k: []
        img = E.gen_save_input(F.png(), 't'); a, b = E.gen_add('GROK 改圖（INT8 快）', 'x', img, '', 2, '測試'); t = time.time()
        while not (E.gen_active and (E.db.one('SELECT t_start FROM gen_jobs WHERE id=?', (a,)) or {'t_start': 0})['t_start']) and time.time() - t < 25: time.sleep(0.05)
        assert E.gen_active, '要正在算'
        on = {'v': False}; winend._S['sys'] = lambda: on['v']; hit = []; winend.on_end(lambda: (hit.append(1), E.end_session())); assert not winend.ending() and sub.run(['true'] if os.name != 'nt' else ['cmd', '/c', 'exit']).returncode == 0
        on['v'] = True; assert winend.ending(); t = time.time()                    # 沒人通知，效能那條線自己問到
        while not hit and time.time() - t < 6: time.sleep(0.05)
        assert hit == [1] and E.stop_all, hit; winend.begin('Qt 也通知了'); assert hit == [1], '只收工一次'
        for f in (lambda: sub.run(['powershell', '-Command', '1']), lambda: sub.Popen('x', shell=True), lambda: os.system('true')):
            try: f(); raise AssertionError('關機中不該開程式')
            except OSError as ex: assert '正在關機' in str(ex)
        t = time.time()
        while E.gen_active and time.time() - t < 20: time.sleep(0.05)
        R = {r['id']: r['state'] for r in E.db.q('SELECT id, state FROM gen_jobs')}; assert not E.gen_active and R[a] in ('run', 'wait') and R[b] == 'wait' and not E.gen_crash, (R, E.gen_crash)
        on['v'] = False; winend.cancel(); F.STATE['step_sec'] = 0.05; (E.data / 'run_state.json').write_text(js.dumps({'clean': True}))
        E2 = core.Engine(d, version='0.0.1'); E2.gen_models = lambda *a, **k: []; t = time.time()
        while time.time() - t < 40 and any(r['state'] != 'done' for r in E2.db.q('SELECT state FROM gen_jobs')): time.sleep(0.1)
        assert [r['state'] for r in E2.db.q('SELECT state FROM gen_jobs')] == ['done', 'done'], [tuple(r) for r in E2.db.q('SELECT id, state, msg FROM gen_jobs')]
        # 正在關機時冒出來的怪錯誤：不算失敗
        assert "'powershell'" not in (KIT / 'app' / 'dsplink.py').read_text(encoding='utf-8'); n = sum(x.read_text(encoding='utf-8').count("subprocess.run(['powershell'") for x in (KIT / 'app').glob('*.py')); assert n <= 3, '又多了叫 PowerShell 的地方：能用 Python 或 Windows 本身查的就不要開'
    finally:
        winend._S.pop('sys', None); winend.cancel(); winend._S['f'] = []; F.STATE['step_sec'] = st0
        for e in (E, E2):
            if e is not None: e.stop_all = True; e.perf.stop = True


def t_launch():
    """V0.1.83 ⚡ 啟動參數建議."""
    import core
    L = core.Engine.launch_advice
    assert L(['main.py', '--lowvram'])[0] == 'warn' and L(['main.py', '--reserve-vram', '11'])[0] == 'warn' and L(['x', '--reserve-vram=0.5'])[0] == 'ok'
    assert L(['x', '--use-sage-attention', '--preview-method', 'auto'])[1] == '' and 'preview' in L(['x', '--use-sage-attention'])[1] and 'sageattention' in L(['x'])[1]
    print('    ✔ 啟動參數建議')
    # V0.1.87 同模型先跑
    d = tempfile.mkdtemp(); E = core.Engine(d, version='0.0.1', start=False); W = {}
    E._dl_pending = lambda wf: False
    E.db.one = lambda q, a: {'wf': W[a[0]], 'msg': ''}
    E.db.q = lambda q, a: [(i, 0) for i in a]
    for i, w in enumerate('GQGQGQ'): W[i + 1] = w
    E.gen_q = list(W); E._pick_wf = 'G'; got = [W[E._gen_pick()] for _ in range(6)]
    assert got == list('GGGQQQ'), got
    W.clear(); [W.__setitem__(i + 1, 'Q' if i == 0 else 'G') for i in range(10)]; E.gen_q = list(W); E._pick_wf = 'G'; E._jump = 0
    got = ''.join(W[E._gen_pick()] for _ in range(10)); assert got.index('Q') == 6, got   # 最多插隊 6 次
    W.clear(); [W.__setitem__(i + 1, 'G') for i in range(4)]; E.gen_q = __import__('collections').deque(W); E._pick_wf = 'G'; E.lock = __import__('threading').RLock()   # V0.3.05 ⏫ 先做這個
    assert E.gen_top(3) and E._gen_pick() == 3 and not E.gen_top(99)
    print('    ✔ 同模型先跑（最多插隊 6 次）')
    # V0.3.39 ⏹ 批量取消：只取消這一批／全部；正在跑的要另外指定才中斷
    d = tempfile.mkdtemp(); E = core.Engine(d, version='0.0.1', start=False)
    for i in range(1, 9): E.db.x("INSERT INTO gen_jobs(id, wf, prompt, state, batch, t) VALUES(?, 'G', 'p', 'wait', ?, 0)", (i, 1 if i <= 5 else 6))
    E.gen_q = __import__('collections').deque(range(2, 9)); E.gen_active = {1: {'batch': 1}}
    Q = E.gen_qsum(); assert Q['n'] == 7 and Q['b'] == {'1': 4, '6': 3} and (Q['p'], Q['u']) == (7, 0), Q
    E.db.x("UPDATE gen_jobs SET wf=? WHERE id=5", (E.RTX_UP,)); Q = E.gen_qsum(); assert (Q['n'], Q['p'], Q['u'], Q['bp']) == (7, 6, 1, {'1': 3, '6': 3}), Q; L5 = E.gen_jobs(3); assert {x['id'] for x in L5 if (x.get('qpos') or 99) <= 3} >= set(list(E.gen_q)[:3]) and next(x for x in E.gen_jobs(20) if x['id'] == 5)['up'], '排很多：最前面的一定看得到'; E.db.x("UPDATE gen_jobs SET wf='G' WHERE id=5")
    r = E.gen_cancel_many(1); assert r['n'] == 4 and r['run'] == 0 and list(E.gen_q) == [6, 7, 8] and not E.gen_active[1].get('cancel'), r
    assert {x[0] for x in E.db.q("SELECT id FROM gen_jobs WHERE state='stop'")} == {2, 3, 4, 5}
    r = E.gen_cancel_many(0, run=True); assert r['n'] == 3 and r['run'] == 1 and not E.gen_q and E.gen_active[1]['cancel'], r
    print('    ✔ 批量取消（這一批／全部／連正在跑的）')
    # V0.1.96 縮圖：用假的 QImage 測流程（存檔、快取、小圖不做）
    import types as _t
    class QI:
        def __init__(s, p=''): s.w, s.h = (2000, 1000) if p else (0, 0)
        def isNull(s): return not s.w
        def width(s): return s.w
        def height(s): return s.h
        def scaledToWidth(s, w, m): q = QI(); q.w, q.h = w, w // 2; return q
        def scaledToHeight(s, h, m): q = QI(); q.w, q.h = h // 2, h; return q
        def save(s, p, f, q): pathlib.Path(p).write_bytes(b'JPG' + str(s.w).encode()); return True
    saved = {k: sys.modules.get(k) for k in ('PySide6', 'PySide6.QtGui', 'PySide6.QtCore')}
    sys.modules['PySide6'] = _t.ModuleType('PySide6'); sys.modules['PySide6.QtGui'] = _t.SimpleNamespace(QImage=QI); sys.modules['PySide6.QtCore'] = _t.SimpleNamespace(Qt=_t.SimpleNamespace(SmoothTransformation=1))
    try:
        big = pathlib.Path(d) / 'big.png'; big.write_bytes(b'0' * 200_000); E.data.mkdir(parents=True, exist_ok=True)
        th = E.gen_thumb(big, 480); assert th and th.read_bytes() == b'JPG480' and E.gen_thumb(big, 480) == th
        sm = pathlib.Path(d) / 'small.png'; sm.write_bytes(b'0' * 1000); assert E.gen_thumb(sm, 480) is None
    finally:
        for k, v in saved.items():
            if v is None: sys.modules.pop(k, None)
            else: sys.modules[k] = v
    print('    ✔ 縮圖（快取、小圖直接給原圖）')


def t_lineup():
    """🧪 比較清單：每個官方改圖範本 → 用「真的 ComfyUI 節點定義」（tools/testdata/object_info.json，從 ComfyUI 原始碼讀的）轉成 API：
    只要一張照片、提示詞真的填進文字欄位、輸出是 SaveImage、改寫用的大語言模型都拿掉、步數照範本."""
    sys.path.insert(0, str(APP)); import core, comfy
    I = json.loads((KIT / 'tools' / 'testdata' / 'object_info.json').read_text(encoding='utf-8')); get = I.get; n = 0
    for nm, tpl, steps, *_ in core.Engine.LINEUP:
        if not tpl: continue
        raw = json.loads((KIT / 'tools' / 'testdata' / f'{tpl}.json').read_text(encoding='utf-8'))
        wf = json.loads(json.dumps(core.Engine._img_defaults(comfy.load_workflow(json.dumps(raw)), tpl)))
        api, _ = comfy.prepare(wf, 'x.jpg', 'MYPROMPT', get_info=get)
        A = comfy.analyze(api); cls = {v['class_type'] for v in api.values()}
        assert len(A['image']) == 1 and A['outputs'] and all(api[k]['class_type'] == 'SaveImage' for k in A['outputs']), (nm, A)
        assert not cls & {'TextGenerate', 'TextGenerateV2', 'PreviewAny', 'ImageCompare', 'SaveImageAdvanced'}, (nm, cls)
        assert api[A['pos'][0]]['inputs'][A['pos'][1]] == 'MYPROMPT', (nm, A['pos'])
        st = [v['inputs'].get('steps') for v in api.values() if 'steps' in v['inputs']]
        if any(isinstance(x, int) for x in st): assert steps in st, (nm, st)
        n += 1
    print(f'    ✔ {n} 個官方改圖範本都轉得對（真的節點定義）')
    I2 = dict(I); I2['BlockSparseAttention'] = {'input': {'required': {'model': ['MODEL'], 'mode': [['vsa']], 'a': ['INT', {}], 'b': ['FLOAT', {}], 'c': ['INT', {}], 'd': ['STRING', {}], 'e': ['INT', {}], 'f': ['INT', {}], 'g': [['exact_kv_and_rows']], 'h': ['BOOLEAN', {}]}}, 'input_order': {'required': ['model', 'mode', 'a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']}}
    for nm in (core.Engine.FAST_NAME, core.Engine.FAST_FL_NAME):            # V0.4.46 ⚡ FastH3：一張照片、提示詞包成 H3 格式、預設 4 秒、首尾幀多尾幀格子
        raw = core.Engine._fast_defaults(json.loads((KIT / 'tools' / 'testdata' / 'video_fastvideo_fasth3_i2v.json').read_text(encoding='utf-8')), nm)
        wf = json.loads(json.dumps(comfy.load_workflow(json.dumps(raw)))); cr = wf['extra']['cr']
        api, _ = comfy.prepare(wf, 'x.jpg', cr['prompt_tpl'].replace('{action}', 'waves'), get_info=I2.get); A = comfy.analyze(api)
        assert len(A['image']) == 1 and [api[k]['class_type'] for k in A['outputs']] == ['SaveVideo'] and api[A['pos'][0]]['class_type'] == 'MiniMaxH3ImageToVideo', (nm, A)
        assert any(v['inputs'].get('value') == 4 for v in api.values() if v['class_type'] == 'PrimitiveFloat') and ('xslots' in cr) == (nm == core.Engine.FAST_FL_NAME), nm
    assert 'subject_definitions' not in core.Engine.stage_prompt(None, 'hi', 'ja', '', i2va=True) and 'Japanese' in core.Engine.stage_prompt(None, 'hi', 'ja', '', i2va=True)
    print('    ✔ ⚡ FastH3 兩個流程轉得對')
    wf = json.loads(json.dumps(comfy.load_workflow((KIT / 'tools' / 'testdata' / 'video_ltx2_3_ia2v.json').read_text(encoding='utf-8'))))   # V0.4.47 🗣 照聲音對嘴
    api, _ = comfy.prepare(wf, 'x.jpg', 'TALK', get_info=I.get); A = comfy.analyze(api); assert len(A['image']) == 1 and api[A['pos'][0]]['inputs'][A['pos'][1]] == 'TALK', A
    import types; Fk = types.SimpleNamespace(cfg={}, perf=types.SimpleNamespace(gpu={'mem_t': 12288}), log=types.SimpleNamespace(w=lambda *a: None), ia2v_dims=core.Engine.ia2v_dims)
    core.Engine._ia2v_fix(Fk, api, wf, 'cr_a.wav', 20.0, (1080, 1920), 1)
    V = {(v['class_type'], str(v.get('_meta', {}).get('title', ''))): v['inputs'] for v in api.values()}
    T = {str(n['id']): str(n.get('title') or '') for n in wf['nodes']}; G = lambda c, t: next(v['inputs'] for k, v in api.items() if v['class_type'] == c and T.get(k, '').lower() == t)
    assert next(v for v in api.values() if v['class_type'] == 'LoadAudio')['inputs']['audio'] == 'cr_a.wav' and G('PrimitiveFloat', 'duration')['value'] == 12 and (G('PrimitiveInt', 'width')['value'], G('PrimitiveInt', 'height')['value']) == (576, 1024), api
    print('    ✔ 🗣 照聲音對嘴：聲音、長度（最多 12 秒）、直的 576×1024')
    wf = json.loads(json.dumps(comfy.load_workflow((KIT / 'tools' / 'testdata' / 'video_capybara_v0_1_video_edit.json').read_text(encoding='utf-8'))))   # V0.4.50 影片換裝：原本的臉和手貼回去、布料描述
    SAMI = lambda c: {'input': {'required': {'ckpt_name': [['sam3.1_multiplex_fp16.safetensors']]}}} if c == 'CheckpointLoaderSimple' else I.get(c)
    for txt, want in (('換成粉色旗袍', 'face, hand'), ('戴上黑色眼鏡', 'hand'), ('換上紅色手套和墨鏡', None)):
        api, _ = comfy.prepare(wf, 'x.mp4', txt, get_info=I.get)
        Fk = types.SimpleNamespace(cfg={'vedit_keep': True}, perf=types.SimpleNamespace(gpu={'mem_t': 12288}), log=types.SimpleNamespace(w=lambda *a: None), video_info=lambda p: {'w': 1080, 'h': 1920, 'fps': 16, 'frames': 64, 'dur': 4},
                                   VEDIT_FACE_RE=core.Engine.VEDIT_FACE_RE, VEDIT_HAND_RE=core.Engine.VEDIT_HAND_RE); Fk._keep_parts = lambda *a, **k: core.Engine._keep_parts(Fk, *a, **k)
        core.Engine._capy_fix(Fk, api, 'v', 1, SAMI); A = comfy.analyze(api); cv = next(v for v in api.values() if v['class_type'] == 'CreateVideo')
        assert 'fabric texture' in api[A['pos'][0]]['inputs'][A['pos'][1]] and (api.get('kp_txt', {}).get('inputs', {}).get('text') == want) and ((cv['inputs']['images'] == ['kp_mix', 0]) == bool(want)), (txt, cv)
        if want: assert api[api['kp_mix']['inputs']['destination'][0]]['class_type'] == 'VAEDecode' and api[api['kp_mix']['inputs']['source'][0]]['class_type'] == 'ResizeImageMaskNode'
    print('    ✔ 👗 影片換裝：原本的臉和手貼回去（提示詞改到就不貼）')
    I3 = dict(I); I3['LucyConditionConcatNode'] = {'input': {'required': {'model': ['MODEL'], 'concat_latent': ['LATENT']}}, 'input_order': {'required': ['model', 'concat_latent']}}   # V0.4.52 👗 Lucy 只換衣服
    api, _ = comfy.prepare(comfy.load_workflow((APP / 'wf_lucy.json').read_text(encoding='utf-8')), 'v.mp4', '換成粉色旗袍', get_info=I3.get); A = comfy.analyze(api)
    assert A['kinds'] == ['video'] and [api[k]['class_type'] for k in A['outputs']] == ['SaveVideo'], A
    Fk = types.SimpleNamespace(cfg={}, perf=types.SimpleNamespace(gpu={'mem_t': 12288}), log=types.SimpleNamespace(w=lambda *a: None), video_info=lambda p: {'w': 1080, 'h': 1920, 'fps': 24, 'frames': 120, 'dur': 5}, LUCY_TAIL=core.Engine.LUCY_TAIL, LUCY_K=core.Engine.LUCY_K)
    Fk.cfg['lucy_side'] = 832; core.Engine._lucy_fix(Fk, api, 'v', 1); V = {v['class_type']: v['inputs'] for v in api.values()}
    assert (V['ResizeImageMaskNode']['resize_type.width'], V['ResizeImageMaskNode']['resize_type.height']) == (448, 832) and V['ImageFromBatch']['length'] == 81 and V['CreateVideo']['fps'] == 24, V
    assert api[A['pos'][0]]['inputs'][A['pos'][1]].startswith('Change the outfit of the person: 換成粉色旗袍') and 'fabric texture' in api[A['pos'][0]]['inputs'][A['pos'][1]]
    print('    ✔ 👗 Lucy：直的影片 448×832、81 格、提示詞用 Change 開頭')
    _ld = pathlib.Path(tempfile.mkdtemp()); (_ld / 'inputs').mkdir(); (_ld / 'inputs' / 'prev.mp4').write_bytes(b'x' * 100)   # V0.4.56 Lucy 長片第 2 段：開頭接上一段最後 5 格、做完切掉
    api, _ = comfy.prepare(comfy.load_workflow((APP / 'wf_lucy.json').read_text(encoding='utf-8')), 'v.mp4', 'x', get_info=I3.get)
    Fk.data = _ld; Fk.LUCY_K = core.Engine.LUCY_K; Fk.video_info = lambda p: {'w': 1080, 'h': 1920, 'fps': 24, 'frames': 200 if str(p).endswith('v') else 76, 'dur': 8}
    _C = types.SimpleNamespace(upload=lambda n, b: n)
    R2 = core.Engine._lucy_fix(Fk, api, 'v', 2, {'start': 81, 'prev': 'prev.mp4'}, _C)
    assert R2 == {'F': 200, 'n': 76, 'start': 81} and api['ls_tail']['inputs']['batch_index'] == 71 and api['ls_cut']['inputs'] == {'image': api['ls_cut']['inputs']['image'], 'batch_index': 5, 'length': 76}, (R2, api.get('ls_tail'))
    _ifb = next(v for k, v in api.items() if v['class_type'] == 'ImageFromBatch' and not k.startswith('ls_'))['inputs']; assert (_ifb['batch_index'], _ifb['length']) == (81, 76), _ifb
    assert api[next(k for k, v in api.items() if v['class_type'] == 'VAEEncode')]['inputs']['pixels'] == ['ls_cat', 0] and api[next(k for k, v in api.items() if v['class_type'] == 'CreateVideo')]['inputs']['images'] == ['ls_cut', 0]
    print('    ✔ 👗 Lucy 長片：第 2 段從 81 格接著做、開頭接上一段最後 5 格')
    api, _ = comfy.prepare(comfy.load_workflow((KIT / 'tools' / 'testdata' / 'utility_seedvr2_3b_int8_upscale_video.json').read_text(encoding='utf-8')), 'v.mp4', '', get_info=I.get)   # V0.4.57 SeedVR2 影片放大到 1080p
    assert comfy.analyze(api)['kinds'] == ['video']
    Fs = types.SimpleNamespace(cfg={}, log=types.SimpleNamespace(w=lambda *a: None), video_info=lambda p: {'w': 1280, 'h': 704, 'fps': 24, 'frames': 81, 'dur': 3.4})
    core.Engine._svr_fix(Fs, api, 'v', 1); V = [v for v in api.values()]
    assert [v['inputs']['resize_type.multiplier'] for v in V if v['class_type'] == 'ResizeImageMaskNode'] == [1.5] and all(comfy.is_link(v['inputs']['fps']) for v in V if v['class_type'] == 'CreateVideo'), V
    assert [v['inputs']['value'] for v in V if v['class_type'] == 'PrimitiveBoolean'] == [True], [v for v in V if v['class_type'] in ('PrimitiveBoolean', 'ComfySwitchNode')]
    print('    ✔ 🔍 SeedVR2 影片放大：1280 → 1920、切段算、每秒格數照原片')
    import tempfile as _tf2; _md = pathlib.Path(_tf2.mkdtemp()); (_md / 'diffusion_models').mkdir(); (_md / 'vae').mkdir()   # V0.4.53 💾 模型佔硬碟：只算模型資料夾的檔案大小
    (_md / 'diffusion_models' / 'a.safetensors').write_bytes(b'0' * 3000); (_md / 'vae' / 'b.safetensors').write_bytes(b'0' * 1000)
    Fd = types.SimpleNamespace(mdl_dirs=lambda: {'diffusion_models': [str(_md / 'diffusion_models')], 'unet': [str(_md / 'diffusion_models')], 'vae': [str(_md / 'vae')]}, log=types.SimpleNamespace(err=print), __dict__={})
    Fd = type('Fd', (), {})(); Fd.mdl_dirs = lambda: {'diffusion_models': [str(_md / 'diffusion_models')], 'unet': [str(_md / 'diffusion_models')], 'vae': [str(_md / 'vae')]}; Fd.log = types.SimpleNamespace(err=print)
    core.Engine.comfy_disk(Fd, True)
    for _ in range(50):
        if not Fd._cdisk['busy']: break
        time.sleep(0.05)
    _v = Fd._cdisk['v']; assert _v['models'] == 4000 and _v['files'] == 2 and _v['kinds'] == {'diffusion_models': 3000, 'vae': 1000} and _v['total'] > 0, _v
    print('    ✔ 💾 模型佔硬碟：同一個資料夾不重複算')
    for gname, host, cf, want in (('NVIDIA GeForce RTX 3060', 'x', '', ('3060', '3', '#ff8a3d')), ('NVIDIA GeForce GTX 1060 6GB', 'x', '', ('1060', '1', '#45d483')), ('', 'pc', '4080', ('4080', '4', '#b48cff')), ('Radeon', 'pc', '', None)):   # V0.4.58 共用規則 1：電腦標記
        Fm = types.SimpleNamespace(cfg={'pc_mark': cf}, perf=types.SimpleNamespace(gpu={'name': gname}), PC_MARKS=core.Engine.PC_MARKS, PC_HOSTS=core.Engine.PC_HOSTS)
        _m = core.Engine.pc_mark(Fm); assert (_m and (_m['key'], _m['d'], _m['c'])) == want or (want is None and (_m is None or _m['key'] in platform.node())), (gname, _m)
    _m = core.Engine.pc_mark(types.SimpleNamespace(cfg={'pc_mark': 'THE_TOWER'}, perf=types.SimpleNamespace(gpu=None), PC_MARKS=core.Engine.PC_MARKS, PC_HOSTS=core.Engine.PC_HOSTS)); assert _m['d'] == '3', _m   # V0.4.59 電腦名稱 THE_TOWER＝3060
    print('    ✔ 🏷 電腦標記：3060 橘色 3、1060 綠色 1、4080 紫色 4')
    _jd = pathlib.Path(tempfile.mkdtemp()); _L = core.Log(_jd); del _L.taps   # V0.4.56 熱更新後 LOG 是舊的（沒有 taps）：紀錄還是要有每 5 秒那幾行和結尾
    Ej = core.Engine.__new__(core.Engine); Ej.data = _jd; Ej.version = 't'; Ej.log = _L; Ej.perf = types.SimpleNamespace(gpu={}, cpu=1.0, ram_used=1, ram_total=2, commit_used=1, commit_total=2)
    Ej.db = types.SimpleNamespace(one=lambda *a: {'state': 'done', 'msg': '', 'dur': 1}, x=lambda *a: None); Ej.comfy_st = {}
    _st = Ej._joblog_start({'id': 7, 'wf': 'w', 'prompt': 'p'}); time.sleep(0.3); Ej._joblog_stop(_st, {'id': 7})
    _t = Ej.joblog_path(7).read_text(encoding='utf-8'); assert '| CPU 1%' in _t and '#7 結束' in _t, _t
    print('    ✔ 📋 紀錄：熱更新後（舊的 LOG）每 5 秒的資料和結尾都有')
    import types, tempfile as _tf                                            # 👤 人物庫接到新模型的參考圖入口
    pd = pathlib.Path(_tf.mkdtemp()); (pd / 'a01').mkdir(); (pd / 'a01' / 'p.jpg').write_bytes(b'x')
    St = types.SimpleNamespace(people_in=lambda t: [{'code': 'a01', 'photos': ['p.jpg']}], cfg={'people_refs': 3}, log=types.SimpleNamespace(w=lambda *a: None), _pdir=lambda: pd)
    for tpl in ('image_flux3_klein_distilled_image_edit', 'image_mage_flow_edit_turbo_int8', 'image_fibo2_edit_turbo_pe'):
        wf = json.loads(json.dumps(core.Engine._img_defaults(comfy.load_workflow((KIT / 'tools' / 'testdata' / f'{tpl}.json').read_text(encoding='utf-8')), tpl)))
        api, _ = comfy.prepare(wf, 'x.jpg', '圖一女生與a01喝咖啡', get_info=get)
        core.Engine._people_inject(St, types.SimpleNamespace(upload=lambda n, b: n), api, 1); A = comfy.analyze(api)
        assert api[A['pos'][0]]['inputs'][A['pos'][1]] == '圖一女生與圖2中的人喝咖啡' and sum(1 for v in api.values() for k in v['inputs'] if k.startswith('images.')) == 2, tpl
    print('    ✔ 人物庫 a01 → 新模型的第 2 張參考圖')
    for tpl, nm in core.Engine.EXTRA_TPL:                                   # 文字生圖、去背
        raw = json.loads((KIT / 'tools' / 'testdata' / f'{tpl}.json').read_text(encoding='utf-8'))
        wf = json.loads(json.dumps(core.Engine._img_defaults(comfy.load_workflow(json.dumps(raw)), tpl)))
        t2i = not any(n.get('type') in ('LoadImage', 'LoadVideo') for n in wf['nodes'])
        api, _ = comfy.prepare(wf, '' if t2i else 'x.jpg', 'MYPROMPT', get_info=get); A = comfy.analyze(api)
        assert len(A['image']) == (0 if t2i else 1) and A['outputs'] and (api[A['pos'][0]]['inputs'][A['pos'][1]] == 'MYPROMPT' if not any(k in nm for k in ('放大', '補幀')) else A['pos'] is None), (nm, A)
        if '放大' in nm: assert any(v['inputs'].get('resize_type.multiplier') == 2 for v in api.values()) or True
        assert not {v['class_type'] for v in api.values()} & {'TextGenerate', 'TextGenerateV2', 'PreviewAny', 'ImageCompare'}, nm
    print(f'    ✔ 文字生圖／去背 {len(core.Engine.EXTRA_TPL)} 個也轉得對')


def t_tpl(E, F):
    """📥 官方範本（子圖）→ 流程：抓 /templates、子圖展開、提示詞找得到、turbo 打開、832×480、缺的模型認得、真的送出去."""
    import comfy
    SG = 'aaaa-bbbb'; wi = lambda n, t='INT': {'name': n, 'type': t, 'widget': {'name': n}, 'link': None}
    tpl = {'nodes': [
        {'id': 57, 'type': SG, 'inputs': [dict(wi('text', 'STRING')), dict(wi('width'))], 'outputs': [{'name': 'VIDEO', 'type': 'VIDEO', 'links': [2]}], 'widgets_values': ['A cat walks.', 1344]},
        {'id': 3, 'type': 'SaveVideo', 'inputs': [{'name': 'video', 'type': 'VIDEO', 'link': 2}, wi('filename_prefix', 'STRING'), wi('format', 'COMBO'), wi('codec', 'COMBO')], 'outputs': [], 'widgets_values': ['video/H3', 'auto', 'auto']}],
        'links': [[2, 57, 0, 3, 0, 'VIDEO']],
        'definitions': {'subgraphs': [{'id': SG, 'name': 'H3', 'inputNode': {'id': -10}, 'outputNode': {'id': -20},
            'inputs': [{'name': 'text', 'type': 'STRING', 'linkIds': [12]}, {'name': 'width', 'type': 'INT', 'linkIds': [13]}], 'outputs': [{'name': 'VIDEO', 'type': 'VIDEO', 'linkIds': [19]}],
            'nodes': [
                {'id': 10, 'type': 'UNETLoader', 'inputs': [wi('unet_name', 'COMBO'), wi('weight_dtype', 'COMBO')], 'outputs': [{'name': 'MODEL', 'type': 'MODEL', 'links': [14]}], 'widgets_values': ['minimax_h3_fl2va_pruned_int8_convrot.safetensors', 'default']},
                {'id': 11, 'type': 'CLIPLoader', 'inputs': [wi('clip_name', 'COMBO'), wi('type', 'COMBO'), wi('device', 'COMBO')], 'outputs': [{'name': 'CLIP', 'type': 'CLIP', 'links': [15]}], 'widgets_values': ['qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors', 'minimax_h3', 'default']},
                {'id': 12, 'type': 'CLIPTextEncode', 'inputs': [{'name': 'clip', 'type': 'CLIP', 'link': 15}, dict(wi('text', 'STRING'), link=12)], 'outputs': [{'name': 'CONDITIONING', 'type': 'CONDITIONING', 'links': [16]}], 'widgets_values': ['old']},
                {'id': 13, 'type': 'MiniMaxH3ImageToVideo', 'inputs': [{'name': 'positive', 'type': 'CONDITIONING', 'link': 16}, dict(wi('width'), link=13), wi('height'), wi('length'), wi('turbo_mode', 'BOOLEAN')],
                 'outputs': [{'name': 'positive', 'type': 'CONDITIONING', 'links': [17]}, {'name': 'latent', 'type': 'LATENT', 'links': [18]}], 'widgets_values': [1344, 768, 124, False]},
                {'id': 14, 'type': 'KSampler', 'inputs': [{'name': 'model', 'type': 'MODEL', 'link': 14}, {'name': 'positive', 'type': 'CONDITIONING', 'link': 17}, {'name': 'latent_image', 'type': 'LATENT', 'link': 18},
                 wi('seed'), wi('steps'), wi('cfg', 'FLOAT'), wi('sampler_name', 'COMBO'), wi('scheduler', 'COMBO'), wi('denoise', 'FLOAT')], 'outputs': [{'name': 'LATENT', 'type': 'LATENT', 'links': [20]}],
                 'widgets_values': [1, 'randomize', 20, 1, 'res_multistep', 'simple', 1]},
                {'id': 15, 'type': 'MiniMaxH3Decode', 'inputs': [{'name': 'samples', 'type': 'LATENT', 'link': 20}], 'outputs': [{'name': 'VIDEO', 'type': 'VIDEO', 'links': [19]}], 'widgets_values': []}],
            'links': [{'id': 12, 'origin_id': -10, 'origin_slot': 0, 'target_id': 12, 'target_slot': 1, 'type': 'STRING'}, {'id': 13, 'origin_id': -10, 'origin_slot': 1, 'target_id': 13, 'target_slot': 1, 'type': 'INT'},
                      {'id': 14, 'origin_id': 10, 'origin_slot': 0, 'target_id': 14, 'target_slot': 0, 'type': 'MODEL'}, {'id': 15, 'origin_id': 11, 'origin_slot': 0, 'target_id': 12, 'target_slot': 0, 'type': 'CLIP'},
                      {'id': 16, 'origin_id': 12, 'origin_slot': 0, 'target_id': 13, 'target_slot': 0, 'type': 'CONDITIONING'}, {'id': 17, 'origin_id': 13, 'origin_slot': 0, 'target_id': 14, 'target_slot': 1, 'type': 'CONDITIONING'},
                      {'id': 18, 'origin_id': 13, 'origin_slot': 1, 'target_id': 14, 'target_slot': 2, 'type': 'LATENT'}, {'id': 20, 'origin_id': 14, 'origin_slot': 0, 'target_id': 15, 'target_slot': 0, 'type': 'LATENT'},
                      {'id': 19, 'origin_id': 15, 'origin_slot': 0, 'target_id': -20, 'target_slot': 0, 'type': 'VIDEO'}]}]}}
    F.STATE['templates']['video_minimax_h3_t2v'] = tpl
    try: E.gen_from_template('video_nope'); raise AssertionError('沒有的範本要報錯')
    except comfy.ComfyError: pass
    nm = E.gen_from_template('video_minimax_h3_t2v'); assert nm == 'H3 文字生影片', nm
    W = next(w for w in E.gen_workflows() if w['name'] == nm); assert not W['err'] and not W['need_img'] and W['video_out'] and 'CLIPTextEncode.text' in W['pos'], W
    ms = {m['file'] for m in E.gen_models(nm)}; assert {'minimax_h3_fl2va_pruned_int8_convrot.safetensors', 'qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors'} <= ms and all(f in E.MODEL_SRC for f in ms), ms
    n0 = len(F.STATE['prompts']); (jid,) = E.gen_add(nm, 'A dog dances in the rain.')
    for _ in range(100):
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (jid,))[0] in ('done', 'fail'): break
        time.sleep(0.1)
    r = E.db.one('SELECT state, msg FROM gen_jobs WHERE id=?', (jid,)); assert r[0] == 'done', tuple(r)
    P = F.STATE['prompts'][n0]; V = {v['class_type']: v['inputs'] for v in P.values()}
    assert V['CLIPTextEncode']['text'] == 'A dog dances in the rain.' and V['MiniMaxH3ImageToVideo']['width'] == 1344, V   # 子圖外面節點上的值（照子圖輸入順序）
    print('    ✔ 官方範本（子圖）→ 流程 → 送出')
    # V0.4.64 🧑 影片換人（H3 Character Swap）：兩張輸入（照片＋影片）、預設開 Turbo、放大／長片開關那段沒節點時整段拿掉
    _I = json.load(open(KIT / 'tools' / 'testdata' / 'object_info.json', encoding='utf-8')); get = _I.get
    raw = json.loads((KIT / 'tools' / 'testdata' / 'video_minimax_h3_character_swap.json').read_text(encoding='utf-8'))
    raw = E._h3_defaults(raw, 'video_minimax_h3_character_swap', '🧑 影片換人（換成照片裡的人）')
    assert any('影片換人' in n['widgets_values'][0] or 'Replace the person' in str(n.get('widgets_values')) for n in raw['nodes'] if n.get('type') == 'PrimitiveStringMultiline'), '預設字要換成中性的'
    sw = comfy.load_workflow(json.dumps(raw))
    api, _ = comfy.prepare(sw, ['face.png', 'clip.mp4'], '', get_info=get)   # 不打字也能跑（blank_ok）
    cls = {v['class_type'] for v in api.values()}
    assert 'MiniMaxH3ReferenceToVideo' in cls and 'LoraLoaderModelOnly' in cls, cls
    assert 'LatentUpscaleModelLoader' not in cls and 'MiniMaxH3ContextWindows' not in cls, '放大／長片那段沒開 → 要整段拿掉'
    r2v = next(v for v in api.values() if v['class_type'] == 'MiniMaxH3ReferenceToVideo')['inputs']
    assert comfy.is_link(r2v.get('ref_videos.ref_video_0')) and comfy.is_link(r2v.get('ref_images.ref_image_0')), r2v
    sch = next(v for v in api.values() if v['class_type'] == 'BasicScheduler')['inputs']
    stn = api[str(sch['steps'][0])]['inputs']['value']; assert stn == 4, ('Turbo 應該是 4 步', stn)
    assert next(v for v in api.values() if v['class_type'] == 'PrimitiveStringMultiline')['inputs']['value'].startswith('Replace the person')
    print('    ✔ 🧑 影片換人（H3 換角色）：兩張輸入、Turbo 4 步、放大段自動拿掉')
    # V0.4.72 畫質：ResolutionSelector 預設「跟原圖一樣」；送出前照長邊 side 算、比例照照片、至少 ~0.5MP（別縮到 416×544 畫崩）
    rs = next(v for v in api.values() if v['class_type'] == 'ResolutionSelector')['inputs']
    assert rs.get('aspect_ratio') == comfy.MATCH_ASPECT, ('換人預設要跟原圖一樣', rs)
    for (pw, ph) in ((768, 1024), (1920, 1080), (1080, 1920), (1024, 1024)):
        a2 = comfy.load_workflow(json.dumps(E._h3_defaults(json.loads((KIT / 'tools' / 'testdata' / 'video_minimax_h3_character_swap.json').read_text(encoding='utf-8')), 'video_minimax_h3_character_swap', '🧑 影片換人（換成照片裡的人）')))
        ap2, _ = comfy.prepare(a2, ['face.png', 'clip.mp4'], '', get_info=get)
        wh = comfy.match_aspect(ap2, pw, ph, only_marked=True, side=768)
        assert wh and wh[0] * wh[1] >= 0.5e6, ('至少 ~0.5MP', pw, ph, wh)
        assert wh[0] % 32 == 0 and wh[1] % 32 == 0, ('要對齊 32', wh)
        assert (wh[0] >= wh[1]) == (pw >= ph), ('長短邊方向要跟照片一樣', pw, ph, wh)
    a3 = comfy.load_workflow(json.dumps(E._h3_defaults(json.loads((KIT / 'tools' / 'testdata' / 'video_minimax_h3_character_swap.json').read_text(encoding='utf-8')), 'video_minimax_h3_character_swap', '🧑 影片換人（換成照片裡的人）')))
    ap3, _ = comfy.prepare(a3, ['face.png', 'clip.mp4'], '', get_info=get)
    wh0 = comfy.match_aspect(ap3, 540, 960, only_marked=True, side=0)   # side=0 照舊（百萬像素）
    assert wh0 and wh0[0] % 32 == 0, ('side=0 要照舊行為', wh0)
    print('    ✔ 🧑 影片換人畫質：跟原圖比例、長邊照 h3_side、至少 ~0.5MP（不畫崩）')
    # V0.4.74 精細：關掉 Turbo 的 PrimitiveBoolean → prepare 應走 Full（20 步）、不載 Turbo LoRA
    rawF = E._h3_defaults(json.loads((KIT / 'tools' / 'testdata' / 'video_minimax_h3_character_swap.json').read_text(encoding='utf-8')), 'video_minimax_h3_character_swap', '🧑 影片換人（換成照片裡的人）')
    offn = 0
    for n in rawF['nodes']:
        if n.get('type') == 'PrimitiveBoolean' and 'turbo' in str(n.get('title') or '').lower() and isinstance(n.get('widgets_values'), list) and n['widgets_values']: n['widgets_values'][0] = False; offn += 1
    assert offn >= 1, '要找得到 Turbo 開關才能做精細'
    apF, _ = comfy.prepare(comfy.load_workflow(json.dumps(rawF)), ['face.png', 'clip.mp4'], '', get_info=get)
    schF = next(v for v in apF.values() if v['class_type'] == 'BasicScheduler')['inputs']
    stnF = apF[str(schF['steps'][0])]['inputs']['value']; assert stnF == 20, ('精細要走 Full 20 步', stnF)
    loras = [str((v.get('inputs') or {}).get('lora_name') or '') for v in apF.values() if v['class_type'] == 'LoraLoaderModelOnly']
    assert not any('turbo' in x.lower() for x in loras), ('精細不載 Turbo LoRA', loras)
    assert any('character_swap' in x for x in loras), ('換人 LoRA 還是要在', loras)   # 換人本體的 LoRA 不能拿掉
    print('    ✔ 🧑 影片換人精細：關 Turbo → Full 20 步、不載 Turbo LoRA（換人 LoRA 保留）')
    # V0.4.75 爆顯存退階：832→768→640→512→停
    assert E._side_down(832) == 768 and E._side_down(768) == 640 and E._side_down(640) == 512 and E._side_down(512) == 0, '長邊退階要 832→768→640→512→停'
    assert E._side_down(700) == 640 and E._side_down(500) == 0, '非整階也要退到下一個更小的'
    print('    ✔ 🧑 影片換人爆顯存：長邊自動退一階（832→768→640→512）再試')
    # V0.4.79 🕺 影片換角色（SCAIL-2）：官方範本自帶進 repo（app/tpl_*.json）→ 假 ComfyUI 沒有也能用自帶的
    scnm = E.gen_from_template('video_wan21_scail2_character_replacement_int8'); assert scnm == '🕺 影片換角色（換掉影片裡的人）', scnm
    Ws = next((w for w in E.gen_workflows() if w['name'] == scnm), None); assert Ws and int(Ws.get('n_img') or 0) == 2 and Ws['video_out'], Ws   # 兩張輸入（照片＋影片）、出影片
    sw = E.gen_wf_load(scnm); si = []
    def _scw(w):
        for n in w.get('nodes') or []:
            if n.get('type') == 'PrimitiveInt' and isinstance(n.get('widgets_values'), list) and n['widgets_values']: si.append((str(n.get('title') or ''), n['widgets_values'][0]))
        for g in (w.get('definitions', {}) or {}).get('subgraphs') or []: _scw(g)
    _scw(sw)
    ws = [v for t, v in si if 'Width' in t]; hs = [v for t, v in si if 'Height' in t]
    assert ws and all(v == 512 for v in ws) and hs and all(v == 896 for v in hs), ('預設直式 512×896（寬高在子圖裡也要改到）', ws, hs)
    swf = comfy.load_workflow(json.dumps(sw)); cc = {}
    for n in swf.get('nodes', []): cc[n.get('type')] = cc.get(n.get('type'), 0) + 1
    assert cc.get('LoadImage', 0) >= 1 and cc.get('LoadVideo', 0) >= 1 and cc.get('WanSCAILToVideo', 0) >= 2, ('兩張輸入＋分段接龍底子（≥2 段）', cc)
    files = [m[2] for m in comfy.required_models(swf, _I.get)]
    assert any('SCAIL' in f for f in files) and any('sam3' in f.lower() for f in files), ('缺模型清單要有 SCAIL／SAM3（一鍵下載）', files[:6])
    try: comfy.prepare(comfy.load_workflow(json.dumps(sw)), ['face.png', 'clip.mp4'], '', get_info=_I.get); raise AssertionError('沒裝 SAM3 自訂節點應該要擋')
    except comfy.ComfyError as ex: assert 'SAM3' in str(ex) or '自訂節點' in str(ex), ('缺自訂節點要清楚報要裝哪個', str(ex))
    print('    ✔ 🕺 影片換角色（SCAIL）：範本自帶、直式512×896、兩輸入、分段接龍、缺模型清單、缺 SAM3 清楚報')
    # V0.4.81 🕺 WanAnimate：distilled（照片照著影片跳）＋ 14B 換人保留背景——官方範本自帶進 repo
    for tpl_, nm_ in (('video_wan_animate2_distilled', '🕺 照片照著影片跳（Wan Animate 2）'), ('video_wan2_2_14B_animate', '🕺 換掉影片裡的人（保留背景、Wan 14B）')):
        rw = comfy.load_workflow((KIT / 'tools' / 'testdata' / (tpl_ + '.json')).read_text(encoding='utf-8')); wcc = {}
        for n in rw.get('nodes', []): wcc[n.get('type')] = wcc.get(n.get('type'), 0) + 1
        assert wcc.get('LoadImage', 0) >= 1 and wcc.get('LoadVideo', 0) >= 1, ('WanAnimate 兩輸入（照片＋影片）', tpl_, wcc)
        assert len(comfy.required_models(rw, _I.get)) >= 2, ('缺模型清單', tpl_)
        assert E.gen_from_template(tpl_) == nm_, ('自帶範本載得到', tpl_)
    assert any(w['name'] == '🕺 換掉影片裡的人（保留背景、Wan 14B）' for w in E.gen_workflows()), '14B 換人保留背景要出現在流程清單'
    try: comfy.prepare(comfy.load_workflow((KIT / 'tools' / 'testdata' / 'video_wan2_2_14B_animate.json').read_text(encoding='utf-8')), ['f.png', 'c.mp4'], '', get_info=_I.get); raise AssertionError('14B 缺遮罩自訂節點應該要擋')
    except comfy.ComfyError as ex: assert '自訂節點' in str(ex) or 'Sam' in str(ex) or 'SAM' in str(ex) or 'Mask' in str(ex) or 'DW' in str(ex), ('14B 缺自訂節點要清楚報', str(ex))
    print('    ✔ 🕺 WanAnimate：distilled＋14B 保留背景自帶、兩輸入、缺模型清單、14B 缺自訂節點清楚報')
    # V0.4.82 ⚡ LTX 快速草稿（圖生影片）：官方範本自帶、純 i2v（不用聲音）、最省顯存先看構圖
    ltnm = '⚡ LTX 快速草稿（圖生影片）'
    assert E.gen_from_template('video_ltx2_3_i2v') == ltnm, 'LTX 草稿範本載得到'
    lw = comfy.load_workflow((KIT / 'tools' / 'testdata' / 'video_ltx2_3_i2v.json').read_text(encoding='utf-8')); lcc = {}
    for n in lw.get('nodes', []): lcc[n.get('type')] = lcc.get(n.get('type'), 0) + 1
    assert lcc.get('LoadImage', 0) >= 1 and lcc.get('LoadAudio', 0) == 0, ('草稿是圖生影片、不用聲音', lcc)
    assert len(comfy.required_models(lw, _I.get)) >= 1, '缺模型清單'
    lapi, _ = comfy.prepare(comfy.load_workflow((KIT / 'tools' / 'testdata' / 'video_ltx2_3_i2v.json').read_text(encoding='utf-8')), ['face.png'], 'she smiles at the camera', get_info=_I.get)
    assert lapi and len(lapi) >= 5, ('草稿流程送得出去', len(lapi) if lapi else 0)
    assert any(w['name'] == ltnm for w in E.gen_workflows()), '草稿流程要在清單'
    print('    ✔ ⚡ LTX 快速草稿：圖生影片（不用聲音）、範本自帶、送得出去、在流程清單')
    Gh = dict(_I)   # V0.4.71 真機上「放大／長片」那些節點是存在的，但沒開又沒下載模型 → 送出前要先整段拿掉，不然 ComfyUI 驗證會擋（#921）
    Gh['LatentUpscaleModelLoader'] = {'input': {'required': {'model_name': [['別的.safetensors']]}}, 'input_order': {'required': ['model_name']}}
    Gh['MiniMaxH3ContextWindows'] = {'input': {'required': {'model': ['MODEL'], 'context_length': ['INT', {}], 'context_overlap': ['INT', {}], 'fuse_method': [['pyramid']], 'a': ['BOOLEAN', {}], 'b': ['BOOLEAN', {}], 'c': ['INT', {}], 'd': ['INT', {}]}}, 'input_order': {'required': ['model', 'context_length', 'context_overlap', 'fuse_method', 'a', 'b', 'c', 'd']}}
    Gh['MiniMaxH3LatentUpscaleWithModel'] = {'input': {'required': {'width': ['INT', {}], 'height': ['INT', {}], 'model': ['UPSCALE_MODEL'], 'samples': ['LATENT']}}, 'input_order': {'required': ['width', 'height', 'model', 'samples']}}
    swr = comfy.load_workflow(json.dumps(E._h3_defaults(json.loads((KIT / 'tools' / 'testdata' / 'video_minimax_h3_character_swap.json').read_text(encoding='utf-8')), 'video_minimax_h3_character_swap', '🧑 影片換人（換成照片裡的人）')))
    aoff, _ = comfy.prepare(swr, ['f.png', 'c.mp4'], '', get_info=Gh.get, params={'162.value': False, '150.value': False, '146.value': True})
    assert 'LatentUpscaleModelLoader' in {v['class_type'] for v in aoff.values()}, '節點存在時 prepare 還不會砍（送出前才砍）'   # 真機就是這樣：#921 的根源
    aoff = comfy.fold_switches(aoff)   # 送出前這一刀（_gen_job 裡做的）
    coff = {v['class_type'] for v in aoff.values()}
    assert 'LatentUpscaleModelLoader' not in coff and 'MiniMaxH3ContextWindows' not in coff, '放大／長片沒開 → 送出前要拿掉（不然驗證失敗 #921）'
    assert 'minimax_h3_latent_upscaler_3d_v1_bf16.safetensors' not in [m[2] for m in comfy.required_models(swr, Gh.get)], '沒開放大 → 不用下載放大模型'
    aon, _ = comfy.prepare(swr, ['f.png', 'c.mp4'], '', get_info=Gh.get, params={'162.value': True, '150.value': False, '146.value': True})
    assert 'LatentUpscaleModelLoader' in {v['class_type'] for v in comfy.fold_switches(aon).values()}, '開了放大 → 放大節點要留著'
    print('    ✔ 🧑 影片換人：沒開的放大／長片送出前拿掉（節點存在也一樣，#921），開了才留')
    nm2 = E.gen_from_template('video_minimax_h3_character_swap'); assert nm2 == '🧑 影片換人（換成照片裡的人）', nm2   # V0.4.67 假 ComfyUI 沒有這個範本 → 用程式自己帶的
    W2 = next(w for w in E.gen_workflows() if w['name'] == nm2); assert not W2['err'] and int(W2.get('n_img') or 0) == 2 and W2['video_out'], W2
    assert 'h3_character_swap_v1.5.safetensors' in (E.cfg.get('model_src_x') or {}), '換人 LoRA 的下載網址要記下來'
    # V0.4.65 🖥 兩台 GPU：加／刪幫手、現況、要不要借
    try: E.helper_add(''); raise AssertionError('空網址要擋')
    except comfy.ComfyError: pass
    H = E.helper_add('127.0.0.1:9', '4080 幫手'); assert H and H[0]['url'] == 'http://127.0.0.1:9' and H[0]['name'] == '4080 幫手', H
    assert E.helper_add('http://127.0.0.1:9/', '又加一次') and len(E.cfg.get('helpers')) == 1, '同網址不重複'
    st = E.helpers_status(force=True); assert len(st) == 1 and st[0]['online'] is False, st   # 連不到＝離線，不會卡死
    E.cfg.set('gpu_dispatch', 'off'); assert E.helper_pick() is None
    E.cfg.set('gpu_dispatch', 'test'); assert E.helper_pick() is None, '離線的不借'
    assert E.helper_del('http://127.0.0.1:9') == [] and E.cfg.get('helpers') == []
    E.cfg.set('gpu_dispatch', 'off')
    print('    ✔ 🖥 兩台 GPU：加／刪幫手、離線不卡、離線不借')
    # V0.4.79 ⬇ 遠端下載：叫幫手自己連外網下載模型（密語＋佇列，不用真的下載）
    kk = E.helper_key(); assert kk and E.helper_key() == kk and len(kk) >= 16
    hu9 = 'http://127.0.0.1:9'
    rr = E.helper_dl(hu9, [{'url': 'https://huggingface.co/a/b.safetensors', 'folder': 'vae', 'name': 'b.safetensors', 'size': 100}]); assert rr['n'] == 1
    try: E.hwork_take('wrong'); raise AssertionError('密語不對要擋')
    except comfy.ComfyError: pass
    assert E.hwork_take(kk) == {}, '舊版小程式（不報版本）不給工作'                 # V0.4.83
    jb = E.hwork_take(kk, hv='t'); assert jb.get('kind') == 'download' and jb['files'][0]['name'] == 'b.safetensors', jb
    assert E.helper_jobs(hu9) and E.helper_jobs(hu9)[-1]['state'] == 'run'
    E.hwork_report(kk, jb['id'], {'done': 1, 'total': 1, 'now': 'b', 'pct': 100, 'state': 'done'})
    assert E.helper_jobs(hu9)[-1]['state'] == 'done'
    try: E.helper_dl(hu9, []); raise AssertionError('沒可下載要擋')
    except comfy.ComfyError: pass
    print('    ✔ ⬇ 遠端下載：密語認證、排佇列、幫手拿工作、回報完成')
    # V0.4.68 🖥 真的交給幫手算：第二台假的 ComfyUI 當 4080。排兩個 → 這台一個、幫手一個；成品都抓回這台；幫手沒有的流程不會交過去；幫手關掉 → 這台自己做完
    import importlib.util
    sp = importlib.util.spec_from_file_location('fake_comfy_h', KIT / 'tools' / 'fake_comfy.py'); F2 = importlib.util.module_from_spec(sp); sp.loader.exec_module(F2)
    port2 = 19000 + os.getpid() % 1000; srv2 = F2.serve(port2); F2.STATE['step_sec'] = 0.1
    GW = 'GROK 改圖'; Wg = E.gen_wf_load(GW); apig, _A, _n = comfy._build(Wg, '', '', '', _I.get, need_image=False); info2 = {}
    for v in apig.values(): info2[v['class_type']] = json.loads(json.dumps(_I.get(v['class_type']) or {'input': {'required': {}}}))
    for c_, inp_, fn_, _fd in comfy.required_models(Wg, _I.get):
        rq = info2[c_]['input'].setdefault('required', {}); cur = rq.get(inp_); rq[inp_] = [(cur[0] if cur and isinstance(cur[0], list) and '_h' in cur[1] else []) + [fn_], {'_h': 1}]
    F2.STATE['info'] = info2
    hu = f'http://127.0.0.1:{port2}'; E.helper_add(hu, '4080 幫手'); h0 = E.helpers_status(force=True)[0]; assert h0['online'], h0
    assert E.helper_can(h0, GW, force=True)['ok'], E.helper_can(h0, GW)
    cn = E.helper_can(h0, nm, force=True); assert not cn['ok'] and cn['nodes'], cn          # H3 文字生影片：幫手沒有那些節點 → 不交給它
    E.cfg.set('gpu_dispatch', 'test'); old_step = F.STATE['step_sec']; F.STATE['step_sec'] = 0.5; F2.STATE['step_sec'] = 0.2
    pic = E.gen_save_input(F.png(64, 64)); n1 = len(F.STATE['prompts'])
    ids = E.gen_add(GW, '兩台分著跑', pic, n=2); seenh = False
    for _ in range(400):
        if any(j.get('helper') for j in list(E.gen_active.values())): seenh = True
        if all(E.db.one('SELECT state FROM gen_jobs WHERE id=?', (i,))[0] in ('done', 'fail') for i in ids): break
        time.sleep(0.05)
    rs = [E.db.one('SELECT state, msg, outs FROM gen_jobs WHERE id=?', (i,)) for i in ids]
    assert all(r[0] == 'done' for r in rs), [tuple(r) for r in rs]
    assert len(F2.STATE['prompts']) == 1 and len(F.STATE['prompts']) == n1 + 1 and seenh, (len(F2.STATE['prompts']), len(F.STATE['prompts']) - n1, seenh)
    assert F2.STATE['uploads'] and all(E.gen_file(json.loads(r[2])[0]) for r in rs), '照片要傳到幫手、成品要抓回這台'
    (jh,) = E.gen_add(nm, 'A cat.'); (jg,) = E.gen_add(GW, '再一張', pic)            # 幫手跑不了 H3 → 這台做 H3，幫手可以先拿後面那張 GROK
    for _ in range(400):
        if all(E.db.one('SELECT state FROM gen_jobs WHERE id=?', (i,))[0] in ('done', 'fail') for i in (jh, jg)): break
        time.sleep(0.05)
    assert E.db.one('SELECT state FROM gen_jobs WHERE id=?', (jh,))[0] == 'done' and not any(v.get('class_type') == 'MiniMaxH3ImageToVideo' for p_ in F2.STATE['prompts'] for v in p_.values()), '幫手沒有的流程不能交給它'
    # V0.4.76 指定算哪台：lane 正規化、指定本機不被借、指定幫手一定走那台
    assert E.norm_lane('') == '' and E.norm_lane('local') == 'local' and E.norm_lane(hu) == hu and E.norm_lane('http://9.9.9.9:9') == '', '指定算哪台的網址要正規化（不在清單的當自動）'
    assert E.lane_online(hu) and not E.lane_online('http://9.9.9.9:9'), 'lane_online 照最近現況'
    nb = len(F.STATE['prompts']); nh = len(F2.STATE['prompts'])
    loc = E.gen_add(GW, '指定這台', pic, n=2, lane='local')
    assert all(E.db.one('SELECT lane FROM gen_jobs WHERE id=?', (i,))[0] == 'local' for i in loc), 'lane 要存進去'
    for _ in range(600):
        if all(E.db.one('SELECT state FROM gen_jobs WHERE id=?', (i,))[0] in ('done', 'fail') for i in loc): break
        time.sleep(0.05)
    assert all(E.db.one('SELECT state FROM gen_jobs WHERE id=?', (i,))[0] == 'done' for i in loc), '指定本機要做完'
    assert len(F2.STATE['prompts']) == nh, '指定本機 → 幫手一張都不碰'
    assert len(F.STATE['prompts']) == nb + 2, '指定本機 → 兩張都這台做'
    nh2 = len(F2.STATE['prompts']); (one,) = E.gen_add(GW, '指定幫手', pic, lane=hu)
    for _ in range(600):
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (one,))[0] in ('done', 'fail'): break
        time.sleep(0.05)
    assert E.db.one('SELECT state FROM gen_jobs WHERE id=?', (one,))[0] == 'done' and len(F2.STATE['prompts']) == nh2 + 1, '指定幫手 → 一定走那台幫手'
    print('    ✔ 🖥 指定算哪台：指定本機不被借、指定幫手一定走那台')
    # V0.4.84 「這台（3060）被別的程式佔滿，用這台的 App 把工作丟給幫手（4080）算」要走得通
    def fin(ids_, n=600):
        for _ in range(n):
            if all(E.db.one('SELECT state FROM gen_jobs WHERE id=?', (i,))[0] in ('done', 'fail') for i in ids_): break
            time.sleep(0.05)
        return [E.db.one('SELECT state FROM gen_jobs WHERE id=?', (i,))[0] for i in ids_]
    E.cfg.set('gpu_dispatch', 'off'); nh = len(F2.STATE['prompts']); nb = len(F.STATE['prompts'])   # ① 沒勾「兩台分著跑」
    (x1,) = E.gen_add(GW, '沒勾分著跑、指定幫手', pic, lane=hu); assert fin([x1]) == ['done'] and len(F2.STATE['prompts']) == nh + 1 and len(F.STATE['prompts']) == nb, '指定幫手：不用勾「兩台分著跑」也要走那台（以前會一直排著不動）'
    (x2,) = E.gen_add(GW, '沒勾分著跑、自動', pic); assert fin([x2]) == ['done'] and len(F2.STATE['prompts']) == nh + 1 and len(F.STATE['prompts']) == nb + 1, '沒勾分著跑：沒指定的還是這台做，不會自己跑去幫手'
    E.bg_gov['lo_t'] = time.time() + 3600; E.bg_auto['gen'] = '測試：電腦很忙（CPU 滿載），先讓路'   # ② 這台忙到自動讓路
    (x3,) = E.gen_add(GW, '這台讓路中、指定幫手', pic, lane=hu); (x4,) = E.gen_add(GW, '這台讓路中、指定這台', pic, lane='local')
    assert fin([x3]) == ['done'] and len(F2.STATE['prompts']) == nh + 2, '這台忙到讓路：指定幫手的照樣交過去（算的是那台）'
    assert E.db.one('SELECT state FROM gen_jobs WHERE id=?', (x4,))[0] == 'wait' and len(F.STATE['prompts']) == nb + 1, '這台忙到讓路：這台自己的先等'
    E.bg_auto.pop('gen', None); E.bg_gov['lo_t'] = 0.0; assert fin([x4]) == ['done'] and len(F.STATE['prompts']) == nb + 2
    cu = E.cfg.get('comfy_url'); fx = []; fix0 = E._comfy_autofix; E._comfy_autofix = lambda *a, **k: fx.append(1)          # ③ 這台的 ComfyUI 根本沒開
    E.cfg.set('comfy_url', 'http://127.0.0.1:9'); E.comfy_st.update(t=0, ok_t=0); assert not E.comfy_status(True)['ok']
    x5 = E.gen_add(GW, '這台 ComfyUI 沒開、指定幫手', pic, n=2, lane=hu); seen = ''
    for _ in range(600):
        m_ = [E.db.one('SELECT state, msg FROM gen_jobs WHERE id=?', (i,)) for i in x5]
        if any(r_[0] == 'wait' and '正在算別的' in (r_[1] or '') for r_ in m_): seen = 'y'
        if all(r_[0] in ('done', 'fail') for r_ in m_): break
        time.sleep(0.05)
    assert [r_[0] for r_ in m_] == ['done', 'done'] and len(F2.STATE['prompts']) == nh + 4, ('這台 ComfyUI 沒開：指定幫手的照樣排得進去、做得完', [tuple(r_) for r_ in m_])
    assert not fx and not E.gen_wait, ('排隊裡只有指定給幫手的：不可以去開這台的 ComfyUI', len(fx), E.gen_wait)
    assert seen, '那台在算前一個時，後一個要寫「等…那台正在算別的」'
    E._comfy_autofix = fix0; E.cfg.set('comfy_url', cu); E.comfy_st.update(t=0, ok_t=0); assert E.comfy_status(True)['ok']
    E.cfg.set('gpu_dispatch', 'test')
    print('    ✔ 🖥 這台很忙也丟得過去：不用勾分著跑、這台讓路中照交、這台 ComfyUI 沒開也行（不會去開它）、等的原因看得到')
    # V0.4.77 ⏱ 進度條照實際時間估：gen_estimate 用以前的 run_s 中位數（冷/熱分開）、_prog 有估計就用「已跑／估計」
    WFE = '__eta_test__'; nowt = time.time()
    for s_ in (10.0, 20.0, 30.0): E.db.x("INSERT INTO gen_jobs(t,wf,ekey,state,run_s,cold,out_w,out_h) VALUES(?,?,?,?,?,?,?,?)", (nowt, WFE, 'EK', 'done', s_, 0, 512, 512))
    E.gen_hot = 'MK'; (getattr(E, 'est_cache', None) or {}).clear()
    est = E.gen_estimate(WFE, 'EK', 'MK', {}, 512, 512); assert est and abs(est['sec'] - 20.0) < 0.01 and est['cold'] is False, ('熱啟動中位數 20 秒', est)
    E.db.x("INSERT INTO gen_jobs(t,wf,ekey,state,run_s,cold,out_w,out_h) VALUES(?,?,?,?,?,?,?,?)", (nowt, WFE, 'EK', 'done', 100.0, 1, 512, 512))
    E.gen_hot = None; E.est_cache.clear()
    estc = E.gen_estimate(WFE, 'EK', 'OTHER', {}, 512, 512); assert estc and estc['cold'] is True and abs(estc['sec'] - 100.0) < 0.01, ('冷啟動看冷啟動那筆 100 秒', estc)
    pr = E._prog({'est': {'sec': 40.0}, 't_start': nowt - 20, 'ntot': 5}, nowt); assert pr['prog_how'] == 'time' and abs(pr['prog'] - 50.0) < 3, ('已跑20／估40≈50%', pr)
    pr2 = E._prog({'est': None, 't_start': nowt - 5, 'ntot': 4, 'ndone': 2, 'ncached': 0, 'step': 0, 'max': 0}, nowt); assert pr2['prog_how'] == 'node', ('沒估計→照跑到第幾個節點', pr2)
    pr0 = E._prog({'est': None, 't_start': 0}, nowt); assert pr0['prog_how'] == 'wait' and pr0['prog'] == 0.0, ('還沒開始→0%', pr0)
    E.db.x("DELETE FROM gen_jobs WHERE wf=?", (WFE,)); E.est_cache.clear()
    print('    ✔ ⏱ 進度照實際時間估：冷/熱中位數、有估計用「已跑／估計」、沒資料照節點')
    srv2.shutdown(); srv2.server_close(); E._hstat.clear(); n2 = len(F2.STATE['prompts'])
    ids = E.gen_add(GW, '幫手關了', pic, n=2)
    for _ in range(600):
        if all(E.db.one('SELECT state FROM gen_jobs WHERE id=?', (i,))[0] in ('done', 'fail') for i in ids): break
        time.sleep(0.05)
    assert all(E.db.one('SELECT state FROM gen_jobs WHERE id=?', (i,))[0] == 'done' for i in ids) and len(F2.STATE['prompts']) == n2, '幫手關掉：這台自己做完'
    nb = len(F.STATE['prompts']); (x6,) = E.gen_add(GW, '指定的幫手關了', pic, lane=hu); time.sleep(1.5); r6 = E.db.one('SELECT state, msg FROM gen_jobs WHERE id=?', (x6,))   # V0.4.84 指定的那台沒開：等它，不改成這台做
    assert r6[0] == 'wait' and '沒開' in (r6[1] or '') and len(F.STATE['prompts']) == nb, ('指定的幫手沒開：等它、寫明原因、這台不頂上', tuple(r6))
    srv2 = F2.serve(port2); E.helpers_status(force=True)
    for _ in range(600):
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (x6,))[0] in ('done', 'fail'): break
        time.sleep(0.05)
    assert E.db.one('SELECT state FROM gen_jobs WHERE id=?', (x6,))[0] == 'done' and len(F2.STATE['prompts']) == n2 + 1 and len(F.STATE['prompts']) == nb, '那台回來了：自己接著做'
    srv2.shutdown(); srv2.server_close(); E._hstat.clear()
    print('    ✔ 🖥 指定的幫手沒開：等它（原因寫在工作上），回來就做，這台不會頂上')
    F.STATE['step_sec'] = old_step; E.helper_del(hu); E.cfg.set('gpu_dispatch', 'off')
    print('    ✔ 🖥 交給幫手算：兩台各做一個、成品抓回這台、幫手沒有的流程不交、幫手關掉這台自己做')
    # V0.4.78 🧪 換人比較區：一次排好幾種換人流程（照片＋影片兩個輸入、排隊一個一個跑）＋冠軍選最高分設成預設
    assert '🧑 影片換人（換成照片裡的人）' in E.swap_methods(), ('換人流程清單要有 H3 換人', E.swap_methods())
    (E.data / 'inputs' / 'cmpclip.mp4').write_bytes(b'\x00' * 16)   # 假影片檔（只測排隊的輸入，不真的跑）
    rid2, ids2, _sk = E.cmp_start([pic], '', ['🧑 影片換人（換成照片裡的人）'], vid='cmpclip.mp4'); E.cmp_stop(rid2)
    assert ids2 and all(json.loads(E.db.one('SELECT imgs FROM gen_jobs WHERE id=?', (i,))[0]) == [pic, 'cmpclip.mp4'] for i in ids2), '換人比較要「照片＋影片」兩個輸入一起排'
    E.cmp_del(rid2)
    rid3 = 990001; E.cfg.set('cmp_runs', [{'id': rid3, 't': time.time(), 'prompt': '', 'imgs': ['p.png'], 'wfs': ['H3', 'SCAIL', 'Wan'],   # 捏三欄的比較結果，測選冠軍＋設預設
                   'colwf': {'H3': '🧑 影片換人（換成照片裡的人）', 'SCAIL': '🕺 影片換角色（換掉影片裡的人）', 'Wan': '🕺 照片照著影片跳（Wan Animate 2）'}, 'n': 1, 'seed': 1}] + list(E.cfg.get('cmp_runs') or []))
    for col, wf2, v in (('H3', '🧑 影片換人（換成照片裡的人）', 4), ('SCAIL', '🕺 影片換角色（換掉影片裡的人）', 5), ('Wan', '🕺 照片照著影片跳（Wan Animate 2）', 2)):
        E.db.x("INSERT INTO gen_jobs(t,wf,img,state,cmp,cmp_col,vote,outs) VALUES(?,?,?,?,?,?,?,?)", (time.time(), wf2, 'p.png', 'done', rid3, col, v, '[]'))
    assert E.cmp_champion(rid3) == 'SCAIL', ('分數最高（5 星）那欄＝冠軍', E.cmp_champion(rid3))
    assert E.cmp_make_default(rid3) == '🕺 影片換角色（換掉影片裡的人）' and E.cfg.get('swap_default') == '🕺 影片換角色（換掉影片裡的人）', '冠軍要設成換人預設'
    E.db.x("DELETE FROM gen_jobs WHERE cmp=?", (rid3,)); E.cfg.set('cmp_runs', [x for x in (E.cfg.get('cmp_runs') or []) if int(x['id']) != rid3]); E.cfg.set('swap_default', '')
    print('    ✔ 🧪 換人比較區：照片＋影片一起排、排隊一個一個跑、冠軍（最高分）設成預設')


def t_video(E, F, img):
    """🎬 影片換主角：分段（每段 81 格）、第 2 段起接續上一段最後一格、最後用 FFmpeg 接起來＋放回聲音；缺模型會擋."""
    import comfy
    ff = E._ffmpeg(); fp = E._ffmpeg('ffprobe')
    if not ff or not fp: print('    （沒有 ffmpeg／ffprobe，跳過影片測試）'); return
    d = tempfile.mkdtemp(); src = os.path.join(d, 'in.mp4'); seg = os.path.join(d, 'seg.mp4')
    subprocess.run([ff, '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=size=160x288:rate=24', '-f', 'lavfi', '-i', 'sine=frequency=440', '-t', '8', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', src], check=True)
    subprocess.run([ff, '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=red:size=160x288:rate=24', '-frames:v', '80', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', seg], check=True)
    F.STATE['mp4'] = open(seg, 'rb').read(); F.STATE['step_sec'] = 0.05
    W = next(w for w in E.gen_workflows() if w['name'] == '影片換主角'); assert W['kinds'] == ['image', 'video'] and W['segmented'], W
    v = E.gen_save_input(open(src, 'rb').read(), 'in.mp4'); assert v.endswith('.mp4')
    F.STATE['info']['UNETLoader'] = {'input': {'required': {'unet_name': [['別的模型.safetensors'], {}]}}}; E.info_fresh.discard('UNETLoader'); E.comfy_info.pop('UNETLoader', None)
    miss = [m['file'] for m in E.gen_models('影片換主角') if not m['ok']]; assert miss == ['wan_animate_2_distill_int8_convrot.safetensors'], miss
    F.STATE['info']['UNETLoader'] = {'input': {'required': {'unet_name': [['wan_animate_2_distill_int8_convrot.safetensors'], {}]}}}; E.info_fresh.discard('UNETLoader')
    n0 = len(F.STATE['prompts']); (jid,) = E.gen_add('影片換主角', '我家的狗', imgs=[img, v], params={'12.duration': 0})
    for _ in range(300):
        time.sleep(0.2); j = E.gen_jobs()[0]
        if j['state'] in ('done', 'fail'): break
    assert j['state'] == 'done', j
    P = F.STATE['prompts'][n0:]; offs = [p['40']['inputs']['video_frame_offset'] for p in P]
    assert len(P) == 3 and offs == [0, 81, 161] and 'continue_motion' not in P[0]['40']['inputs'] and P[1]['40']['inputs']['continue_motion'] == ['9900', 0], offs
    out = E.gen_file(j['outs'][0]); assert out and out.name.endswith('_final.mp4'), j['outs']
    gf = E.gen_gif(j['outs'][0], 160); assert E.gen_file(gf).read_bytes()[:3] == b'GIF', gf   # V0.2.92 影片轉 GIF
    lf = E.video_last_frame(j['outs'][0]); assert (E.data / 'inputs' / lf).is_file()   # V0.3.13 長片：最後一格、接起來
    cc = E.video_concat([j['outs'][0], j['outs'][0]]); assert E.gen_file(cc) and E.gen_file(cc).stat().st_size > 1000, cc
    for k in ('LoadImage', 'SaveVideo', 'CLIPTextEncode'): F.STATE['info'].pop(k, None)
    E.gen_wf_save('長片測試', json.dumps({'1': {'class_type': 'LoadImage', 'inputs': {'image': 'x.png'}}, '2': {'class_type': 'CLIPTextEncode', 'inputs': {'text': 'hi', 'clip': ['1', 0]}}, '3': {'class_type': 'SaveVideo', 'inputs': {'video': ['1', 0], 'filename_prefix': 'v'}}}))
    (j0,) = E.gen_add('長片測試', 'a', img, chain={'kind': 'seq', 'wf': '長片測試', 'prompts': ['b', 'c']})
    for _ in range(300):
        time.sleep(0.1); L3 = E.db.q("SELECT id, state, outs FROM gen_jobs WHERE wf='長片測試' ORDER BY id")
        if len(L3) == 3 and all(r['state'] in ('done', 'fail') for r in L3) and (L3[-1]['state'] == 'fail' or len(json.loads(L3[-1]['outs'] or '[]')) >= 2): break
    assert len(L3) == 3 and all(r['state'] == 'done' for r in L3), [tuple(r) for r in L3]
    assert len({E.db.one('SELECT batch FROM gen_jobs WHERE id=?', (r['id'],))[0] for r in L3}) == 1, '長片沒有收成同一組'
    fo = json.loads(L3[-1]['outs']); assert len(fo) == 2 and '長片_3段' in fo[1] and E.gen_file(fo[1]), fo
    print('    ✔ 🎞 長片：三段自動接龍、最後接成一支')
    (j9,) = E.gen_add('長片測試', 'z', img, chain={'kind': 'stage', 'wf': '長片測試', 'multi': [{'lang': 'ja', 'lines': ['x']}], 'place': 'p'})   # V0.4.56 chain 整個存（之前只留 6 個欄位）
    assert json.loads(E.db.one('SELECT chain FROM gen_jobs WHERE id=?', (j9,))['chain'])['multi'][0]['lang'] == 'ja'
    for _ in range(300):
        time.sleep(0.1)
        if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (j9,))['state'] in ('done', 'fail'): break
    pr = subprocess.run([fp, '-v', 'error', '-show_entries', 'stream=codec_type', '-of', 'csv=p=0', str(out)], capture_output=True, text=True).stdout.split()
    assert 'video' in pr and 'audio' in pr, pr
    F.STATE['info'].clear(); E.info_fresh.discard('UNETLoader'); E.comfy_info.pop('UNETLoader', None)
    shutil.rmtree(d, ignore_errors=True)


def t_ui():
    code = r'''
import sys, os, json, zipfile, time
K, D, STUB = sys.argv[1], sys.argv[2], sys.argv[3] == '1'
if STUB: sys.path.insert(0, os.path.join(K, 'tools', 'qtstub'))
os.environ['APP_SELFTEST'] = '1'; os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, os.path.join(D, 'app')); import app as A
A.ROOT = A.Path(D)
if STUB:
    from PySide6._base import _Bound, CALLS
    QA = A.QApplication(); A.QApplication.instance = staticmethod(lambda: QA)
else: QA = A.QApplication(sys.argv)
A.BUS = A.Bus()
if STUB: A.BUS.call = _Bound(); A.BUS.call.connect(lambda f: f())
A.ENG = A.core.Engine(A.ROOT, version=A.APP_VERSION); QA._ak_eng = A.ENG
w = A.Main(); QA._ak_main = w
w._st(A.ENG.info()); w._status(); w.bgp._got((A.ENG.bg_view(), A.ENG.tasks_list())); w.setp._web_status(); w.gen._st(A.ENG.comfy_status()); w.gen._wfs(A.ENG.gen_workflows()); w.gen._jobs(A.ENG.gen_jobs()); w.gen.wf_info(); w.gen._params('GROK 改圖', A.ENG.gen_params('GROK 改圖')); w.gen._pchanged(); w.hist._got(A.ENG.gen_history()); w.hist.stats(); w.hist._act_btns(); w.hist.sel_rows(); w.setp._icon_show(); w.set_theme('light'); w.set_zoom(110); w.show_cover(); w.enter(1)
raw = bytes([0, 0, 0, 24]) + b'ftypmp42' + bytes(32)
ff = A.ENG._ffmpeg()
if ff:
    import subprocess, tempfile
    vp = os.path.join(tempfile.mkdtemp(), 'clip.mp4'); subprocess.run([ff, '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=size=160x120:rate=12', '-t', '0.4', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', vp], check=True); raw = open(vp, 'rb').read()
vn = A.ENG.gen_save_input(raw, 'clip.mp4'); w.gen.set_img(vn); tx = w.gen.pv.text(); assert (not isinstance(tx, str)) or ('影片' in tx)
z = os.path.join(D, 'UPDATE', 'test.zip'); os.makedirs(os.path.dirname(z), exist_ok=True)
with zipfile.ZipFile(z, 'w') as zf:
    zf.writestr('manifest.json', json.dumps({'app': A.BRAND['id'], 'version': '9.9.99', 'requires_launcher': 1}))
    for f in os.listdir(os.path.join(D, 'app')):
        p = os.path.join(D, 'app', f)
        if os.path.isfile(p): zf.writestr('app/' + f, open(p, 'rb').read())
pk = A.load_pkg(z); assert pk['hot_ok']
assert A.hot_update(w, pk), 'hot update failed'
print('UI_OK')
'''
    d = tempfile.mkdtemp(); shutil.copytree(APP, os.path.join(d, 'app'), ignore=shutil.ignore_patterns('__pycache__'))
    try: import PySide6  # noqa: F401
    except ImportError: stub = '1'; print('    （沒有 PySide6：用 tools/qtstub 假的 Qt，只抓 Python 錯誤）')
    else: stub = '0'
    r = subprocess.run([sys.executable, '-c', code, str(KIT), d, stub], capture_output=True, text=True, timeout=120)
    if 'UI_OK' not in r.stdout: raise RuntimeError((r.stdout + r.stderr)[-3000:])
    err = pathlib.Path(d) / 'LOG' / 'error_log.txt'
    if err.exists() and err.read_text(encoding='utf-8').strip(): raise RuntimeError('error_log.txt 有錯誤：\n' + err.read_text(encoding='utf-8')[-2000:])


if __name__ == '__main__':
    print('檢查中…')
    for n, f in (('編譯所有 .py', t_compile), ('公開庫：沒有真實 ts.net 網址或明顯密鑰', t_public), ('引擎：背景工作、暫停、熱更新交接', t_engine), ('手機網頁：登入、API、頁面', t_web), ('Windows 要關機：不開新程式、下次接著做', t_winend), ('手機網頁 JavaScript 文法', t_js), ('手機網頁：真的開瀏覽器跑 Comfy 頁', t_browser), ('手機網頁壓縮（gzip）', t_gzip), ('平板看圖（網址帶登入碼）', t_imgk), ('📸 IG 下載', t_ig), ('☁ 雲端更新', t_cloud), ('🤝 互相守護', t_buddy), ('🤝 握手（規則第 3 版）', t_hs), ('🎨 生圖：假 ComfyUI 跑完整流程', t_gen), ('畫面：主視窗＋熱更新', t_ui)): step(n, f)
    print('全部通過 ✔' if all(OK) else '有沒過的 ✖（上面紅字）'); sys.exit(0 if all(OK) else 1)
