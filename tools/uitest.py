"""真的開瀏覽器（手機大小、無頭 Chrome）把「🎨 Comfy」頁跑一次：tools/check.py 只檢查 JavaScript 文法，頁面一執行就錯（變數沒定義、順序不對）它抓不到。
要有 Chrome 和 playwright（pip）；沒有就略過。python tools/uitest.py [截圖要存的資料夾]
V0.4.87：🚦 效能調度的公版按鈕（大小顏色照公版、四種狀態）、設定頁貼網址和金鑰、金鑰不留在手機。
V0.4.86：✨ 做完放大到 4K 的勾（沒裝／有裝 NVIDIA RTX 節點、送出帶著、真的接一個放大的工作、影片那邊沒有）。
V0.4.85：圖片／影片兩個分頁各記各的（流程、照片、用哪台算）、「要加什麼」勾選（一個／兩個／四個分兩步／都不勾）、3D 人偶和衣服庫放進格子、整頁沒有任何 JS 錯誤。"""
import sys, os, json, time, tempfile, shutil, types, urllib.request, urllib.error, pathlib
KIT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(KIT / 'app')); sys.path.insert(0, str(KIT / 'tools'))


def available():
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except Exception: return False
    return bool(shutil.which('google-chrome') or shutil.which('google-chrome-stable') or shutil.which('chromium') or shutil.which('chromium-browser'))


def run(out=''):
    import core, web, fake_comfy as F
    from playwright.sync_api import sync_playwright
    if out: os.makedirs(out, exist_ok=True)
    shot = lambda pg, n, full=True: pg.screenshot(path=os.path.join(out, n), full_page=full) if out else None
    port = 23000 + os.getpid() % 500; srv = F.serve(port); F.STATE['step_sec'] = 0.05
    d = tempfile.mkdtemp(); E = core.Engine(d, version='0.0.1'); E.cfg.set('bg_ramp_sec', 0); E.cfg.set('comfy_url', f'http://127.0.0.1:{port}'); assert E.comfy_status(True)['ok']
    E.cfg.set('web_pin_salt', 's'); E.cfg.set('web_pin_hash', web.pin_hash('1234', 's'))
    S = web.WebServer(lambda: E, lambda: None, lambda f: f(), lambda: types.SimpleNamespace(LAB_LIST=[]), '0.0.1', core.BRAND); wp = port + 1; assert S.start(wp)

    def call(p, body=None, tok=''):
        r = urllib.request.Request(f'http://127.0.0.1:{wp}' + p, data=None if body is None else json.dumps(body).encode(), headers={'Content-Type': 'application/json', 'x-app-token': tok})
        try: return json.loads(urllib.request.urlopen(r, timeout=10).read())
        except urllib.error.HTTPError as e: return json.loads(e.read())
    tok = call('/api/login', {'pin': '1234'})['token']
    E._helper_poll = lambda url: {'online': True, 'gpu': 'NVIDIA GeForce RTX 4080 Laptop GPU', 'ver': '0.49.0', 'vram': [11e9, 12.88e9], 'ram': [20e9, 34e9], 'busy': False, 'run': 0, 'pend': 0, 'err': ''}
    HU = 'http://127.0.0.1:9'; E.helper_add(HU, '幫手'); assert E.cfg.get('helpers')[0].get('gpu', '').endswith('4080 Laptop GPU'), E.cfg.get('helpers')
    mk = lambda rgb, nm: E.gen_save_input(F.png(96, 128, rgb), nm)
    person, pose, cloth, scene, prod = mk((200, 120, 120), '人'), mk((20, 20, 20), '骨架'), mk((60, 120, 220), '衣服'), mk((60, 160, 90), '場景'), mk((230, 200, 60), '商品')
    assert call('/api/outfits', {'op': 'save', 'img': cloth, 'name': '藍襯衫', 'cat': '上衣'}, tok).get('ok')
    errs = []; last = lambda n: E.db.one('SELECT id, wf, prompt, imgs, chain, lane, params FROM gen_jobs WHERE id>? ORDER BY id LIMIT 1', (n,)); top = lambda: E.db.one('SELECT COALESCE(MAX(id),0) FROM gen_jobs')[0]
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(channel='chrome', headless=True, args=['--no-sandbox', '--disable-background-networking', '--disable-sync', '--no-first-run', '--disable-component-update'])
            cx = br.new_context(viewport={'width': 412, 'height': 915}, device_scale_factor=2, is_mobile=True, has_touch=True)
            cx.add_init_script("try{if(!localStorage.getItem('app_tok')){localStorage.setItem('app_tok',%s);localStorage.setItem('app_tab','\"gen\"');localStorage.setItem('app_gimgs',%s);localStorage.setItem('app_glane',%s)}}catch(e){}"
                               % (json.dumps(json.dumps(tok)), json.dumps(json.dumps([person])), json.dumps(json.dumps(HU))))   # glane＝舊版只記一個「用哪台算」：升上來要搬到影片那邊
            pg = cx.new_page(); ev = pg.evaluate
            pg.on('console', lambda m: errs.append('console.error: ' + m.text) if m.type == 'error' and 'ERR_' not in m.text else None)
            pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
            pg.on('dialog', lambda dg: dg.accept())
            pg.goto(f'http://127.0.0.1:{wp}/'); pg.wait_for_selector('#gkind .gkb', timeout=15000); pg.wait_for_timeout(1200)
            info = lambda: ev("""()=>({kind:GKIND,wf:$('#gw').value,imgs:GIMGS,modes:[...document.querySelectorAll('#gmode .gmo b')].map(x=>x.textContent),mx:getComputedStyle($('#gmxc')).display,
                chips:['gposeb','goutb','gdanb','gvedb'].map(i=>getComputedStyle($('#'+i)).display!=='none'),opts:[...document.querySelectorAll('#gw optgroup')].filter(g=>!g.hidden).map(g=>g.label),
                lane:[...document.querySelectorAll('#glane option')].map(o=>o.textContent),lanev:($('#glane')||{}).value})""")
            a = info()
            assert a['kind'] == 'img' and a['modes'] == ['改一張圖', '兩張圖合併'] and a['mx'] != 'none' and a['chips'] == [False, False, False, False] and a['imgs'] == [person], ('圖片分頁', a)
            assert not any('影片' in o for o in a['opts']) and '🖥 4080（幫手）' in a['lane'] and a['lanev'] == '', ('圖片只列圖片的流程；選單直接寫 4080；圖片從「自動」開始', a)
            shot(pg, '1_img.png')
            pg.click('#gkind [data-gk="vid"]'); pg.wait_for_timeout(900); b = info()
            assert b['kind'] == 'vid' and b['modes'] == ['照片變影片', '首尾幀影片'] and b['mx'] == 'none' and b['chips'] == [False, False, True, True] and b['opts'] == ['🎬 影片'], ('影片分頁', b)
            assert b['lanev'] == HU, ('以前選的「用哪台算」搬到影片這邊', b)
            shot(pg, '2_vid.png')
            pg.click('#gkind [data-gk="img"]'); pg.wait_for_timeout(900); c = info()
            assert c['kind'] == 'img' and c['wf'] == a['wf'] and c['lanev'] == '' and c['imgs'] == [person], ('切回圖片：流程、照片、用哪台算都是圖片自己的', c)
            ev("(n)=>{$('#gw').value=n;gWfInfo()}", b['wf']); pg.wait_for_timeout(600); assert info()['kind'] == 'vid', '別的地方把流程切到影片的：分頁要自己跟過去'
            pg.click('#gkind [data-gk="img"]'); pg.wait_for_timeout(700)
            # 勾了還沒選圖 → 提醒、不送出
            pg.click('[data-mxt="pose"]'); pg.wait_for_timeout(200); assert '還沒選圖：擺姿勢' in pg.inner_text('#gmx'); n0 = top(); pg.click('#ggo'); pg.wait_for_timeout(700); assert top() == n0, '勾了沒選圖不可以送出'
            shot(pg, '3_need.png')
            # 3D 人偶 → 放進「擺姿勢」那格（不再佔用參考圖）
            pg.click('[data-mxps]'); pg.wait_for_selector('#psGo', timeout=5000); pg.wait_for_timeout(400); shot(pg, '4_pose_editor.png', False); pg.click('#psGo'); pg.wait_for_timeout(1500)
            m = ev("()=>({img:MX.pose.img,kind:MX.pose.kind,on:MX.pose.on,ov:!!document.querySelector('#psOv'),gref:GREF})"); assert m['img'] and m['kind'] == 'sk' and m['on'] and not m['ov'] and not m['gref'], ('3D 人偶', m)
            # 衣服庫 → 放進「換衣服」那格
            pg.click('[data-mxt="cloth"]'); pg.wait_for_timeout(200); pg.click('[data-mxof]'); pg.wait_for_selector('#ofG .ofI', timeout=5000); pg.click('#ofG .ofI img'); pg.wait_for_timeout(600)
            m = ev("()=>({img:MX.cloth.img,on:MX.cloth.on,part:MX.cloth.part,gref:GREF})"); assert m['img'] == cloth and m['on'] and m['part'] == '衣服' and not m['gref'], ('衣服庫', m)
            t = pg.inner_text('#gmx'); assert '會一次做完：擺姿勢＋換衣服' in t and '圖2' in t and '圖3' in t, t
            pg.fill('#gp', '微笑看鏡頭'); shot(pg, '5_two.png'); n0 = top(); pg.click('#ggo'); pg.wait_for_timeout(1500); r = last(n0); assert r, '按開始要排工作'
            I = json.loads(r['imgs']); assert r['wf'].startswith('三張圖合併') and I[0] == person and I[2] == cloth and len(I) == 3 and '①【姿勢】' in r['prompt'] and '②【衣服】' in r['prompt'] and r['prompt'].endswith('另外：微笑看鏡頭') and not r['chain'] and not r['lane'], tuple(r)
            PR = json.loads(r['params']); assert PR.get('113.strength_model') == 0 and PR.get('4.strength_model') == 1, ('勾選這條路不掛 snofs 那個 LoRA（強度 0），加速 LoRA 照常', {k: v for k, v in PR.items() if 'strength' in k})
            # 四個都勾 → 分兩步，第二步自己接著做完
            ev("([s,p])=>{mxSet('scene',{img:s,where:''});mxSet('prod',{img:p,hand:'用右手'})}", [scene, prod]); pg.wait_for_timeout(300)
            t = pg.inner_text('#gmx'); assert '會分兩步做' in t and '擺姿勢＋換衣服' in t and '拿商品＋換場景' in t, t
            shot(pg, '6_four.png'); n1 = top(); pg.click('#ggo'); pg.wait_for_timeout(1500); r = last(n1); ch = json.loads(r['chain'] or '{}')
            assert r['wf'].startswith('三張圖合併') and ch.get('kind') == 'mix2' and ch['imgs'] == [prod, scene] and ch['wf'].startswith('三張圖合併') and '①【商品】' in ch['prompt'], tuple(r)
            assert json.loads(r['params']).get('113.strength_model') == 0 and (ch.get('params') or {}).get('113.strength_model') == 0, '兩步都不掛那個 LoRA'
            q = None
            for _ in range(200):
                q = E.db.one('SELECT state, imgs, params FROM gen_jobs WHERE id>? AND prompt=?', (r['id'], ch['prompt']))
                if q and q['state'] in ('done', 'fail'): break
                time.sleep(0.1)
            assert q and q['state'] == 'done' and json.loads(q['imgs'])[1:] == [prod, scene] and json.loads(q['params']).get('113.strength_model') == 0, ('第二步要自己接著做完', q and tuple(q))
            # 只勾衣服（只換上衣）→ 兩張圖
            ev("()=>{['pose','prod','scene'].forEach(k=>{MX[k].on=false});mxSave();gMx()}"); pg.wait_for_timeout(200); pg.fill('#gp', ''); pg.click('[data-mxp="上衣"]'); pg.wait_for_timeout(150)
            n2 = top(); pg.click('#ggo'); pg.wait_for_timeout(1500); r = last(n2); assert r and r['wf'].startswith('兩張圖合併') and json.loads(r['imgs']) == [person, cloth] and '換上圖2的上衣' in r['prompt'], r and tuple(r)
            # 都不勾 → 跟以前一模一樣（一張圖＋一句話）
            ev("()=>{MX.cloth.on=false;mxSave();gMx()}"); pg.wait_for_timeout(200); pg.fill('#gp', '把背景換成海邊'); n3 = top(); pg.click('#ggo'); pg.wait_for_timeout(1500); r = last(n3)
            assert r and r['wf'] == a['wf'] and json.loads(r['imgs']) == [person] and r['prompt'].startswith('把背景換成海邊') and not r['chain'], r and tuple(r)
            # V0.4.86 ✨ 做完放大到 4K：圖片那邊才有；沒裝 NVIDIA RTX 的節點 → 寫「沒裝」、用 SeedVR2；ComfyUI 裝好了畫面自己變；勾了送出會帶著，做完真的接一個放大的工作
            up = lambda: ev("()=>({t:$('#gup').innerText,on:!!($('#gupc')||{}).checked,chips:[...document.querySelectorAll('#gup [data-gup]')].map(b=>[b.dataset.gup,b.classList.contains('on'),b.innerText]),val:gUpVal(),m:GUPM})")
            u = up(); assert '做完放大到 4K' in u['t'] and not u['on'] and u['chips'] == [] and u['val'] is None and u['m']['rtx'] is False, ('一開始沒勾', u)
            pg.click('#gupc'); pg.wait_for_timeout(300); u = up()
            assert u['on'] and [c[:2] for c in u['chips']] == [['rtx', False], ['svr', True]] and '沒裝' in u['chips'][0][2] and '沒裝 NVIDIA RTX' in u['t'] and u['val'] == {'how': 'auto', 'side': 3840}, ('沒裝節點：用 SeedVR2', u)
            pg.click('#gup [data-gup="rtx"]'); pg.wait_for_timeout(200); assert up()['val'] == {'how': 'auto', 'side': 3840}, '沒裝的那個按了不會選到'
            shot(pg, '6b_up_svr.png')
            F.STATE['info'][E.RTX_NODE] = {'input': {'required': {'images': ['IMAGE', {}], 'resize_type': ['COMFY_DYNAMICCOMBO_V3', {'options': [{'key': 'scale by multiplier', 'inputs': {'required': {'scale': ['FLOAT', {'default': 2.0, 'min': 1.0, 'max': 4.0}]}}}]}], 'quality': [['LOW', 'ULTRA'], {}]}}}
            E._upm_t = 0
            for _ in range(40):
                ev("()=>gJobs()"); pg.wait_for_timeout(250)
                if up()['m']['rtx']: break
            u = up(); assert u['m']['rtx'] and [c[:2] for c in u['chips']] == [['rtx', True], ['svr', False]] and '幾秒' in u['chips'][0][2] and '不會改內容' in u['t'], ('ComfyUI 裝好節點：畫面自己換成 NVIDIA RTX', u)
            shot(pg, '6c_up_rtx.png')
            pg.fill('#gp', '放大測試'); nu = top(); pg.click('#ggo'); pg.wait_for_timeout(1500); r = last(nu)
            assert r and r['wf'] == a['wf'] and json.loads(r['chain'] or '{}') == {'kind': 'up', 'up': {'how': 'auto', 'side': 3840}}, ('勾了：工作帶著「做完放大」', r and tuple(r))
            q = None
            for _ in range(200):
                q = E.db.one('SELECT state, chain, batch FROM gen_jobs WHERE id>? AND wf=?', (r['id'], E.RTX_UP))
                if q and q['state'] in ('done', 'fail'): break
                time.sleep(0.1)
            assert q and q['state'] == 'done' and json.loads(q['chain']) == {'kind': 'upfit', 'side': 3840} and q['batch'] == r['id'], ('圖做好要自己接著放大（NVIDIA RTX），跟原本那張同一批', q and tuple(q))
            pg.click('#gup [data-gup="svr"]'); pg.wait_for_timeout(200); assert up()['val']['how'] == 'svr'; pg.click('#gup [data-gup="rtx"]'); pg.wait_for_timeout(200); assert up()['val']['how'] == 'rtx'
            ev("()=>{MX.cloth.on=true;mxSave();gMx()}"); pg.wait_for_timeout(200); nu = top(); pg.click('#ggo'); pg.wait_for_timeout(1500); r = last(nu)   # 「要加什麼」那條路也帶著
            assert r and r['wf'].startswith('兩張圖合併') and json.loads(r['chain'] or '{}') == {'kind': 'up', 'up': {'how': 'rtx', 'side': 3840}}, r and tuple(r)
            ev("()=>{MXF.forEach(([k])=>{if(MX[k].img)MX[k].on=true});mxSave();gMx()}"); pg.wait_for_timeout(200); nu = top(); pg.click('#ggo'); pg.wait_for_timeout(1500); r = last(nu); ch = json.loads(r['chain'] or '{}')
            assert ch.get('kind') == 'mix2' and ch.get('up') == {'how': 'rtx', 'side': 3840}, ('分兩步的：放大帶在裡面，最後一步做完才放', ch)
            ev("()=>{MXF.forEach(([k])=>{MX[k].on=false});mxSave();gMx()}"); pg.wait_for_timeout(200)
            pg.click('#gkind [data-gk="vid"]'); pg.wait_for_timeout(700); assert ev("()=>$('#gup').innerHTML===''&&gUpVal()===null"), '影片那邊沒有這個勾'
            pg.click('#gkind [data-gk="img"]'); pg.wait_for_timeout(700); assert up()['on'], '切回圖片：勾的還在'
            pg.click('#gupc'); pg.wait_for_timeout(200); assert up()['val'] is None
            for _ in range(300):                                                # 等排的都做完再往下
                if not E.db.one("SELECT 1 FROM gen_jobs WHERE state IN ('wait','run')"): break
                time.sleep(0.1)
            # 舊的「兩張圖合併」還在、照舊；全部重來把勾的也清掉
            pg.click('#gmode [data-gm="merge"]'); pg.wait_for_timeout(700); x = info(); assert x['kind'] == 'img' and x['mx'] == 'none' and '兩張圖合併' in x['wf'] and x['chips'][:2] == [True, True], ('舊的兩張圖合併', x)
            pg.click('#gmode [data-gm="edit"]'); pg.wait_for_timeout(700); ev("()=>{MX.pose.on=true;mxSave();gMx()}"); pg.click('#greset'); pg.wait_for_timeout(500)
            assert ev("()=>MXF.every(([k])=>!MX[k].on&&!MX[k].img)"), '全部重來：勾的也清掉'
            shot(pg, '7_end.png')
            # V0.4.87 🚦 效能調度（公版 v3）：右上角的公版按鈕（大小、顏色照公版）、還沒設定時按下去到設定頁、貼網址和金鑰、測試、只看／調度中／連不到／清掉
            import dsplink, sched_client as SC, fake_central as FC, hashlib, hmac
            KEY = '9f8e7d6c' * 6; VK = hmac.new(KEY.encode(), b'sched-view', hashlib.sha256).hexdigest()[:40]; cp = port + 7; CU = f'http://127.0.0.1:{cp}'; csrv, CST = FC.serve(cp, KEY)
            dsp = lambda: ev("""()=>{const b=$('#dsp'),c=getComputedStyle(b),d=getComputedStyle(b.querySelector('i'));return {m:b.dataset.m,tip:b.title,href:b.getAttribute('href')||'',w:c.width,h:c.height,r:c.borderRadius,dw:d.width,dh:d.height,dot:d.backgroundColor,
                before:$('#hslv')?'還有Lv':'dsp',txt:b.textContent.trim(),ls:JSON.stringify(Object.entries(localStorage))}}""")
            col = {'off': 'rgb(107, 114, 128)', 'view': 'rgb(156, 163, 175)', 'central': 'rgb(34, 197, 94)', 'fallback': 'rgb(239, 68, 68)'}
            tick = lambda: (ev("()=>dspTick()"), pg.wait_for_timeout(350))
            x = dsp(); assert (x['m'], x['tip'], x['href'], x['w'], x['h'], x['r'], x['dw'], x['dh'], x['dot'], x['before'], x['txt']) == ('off', SC.BTN['tip']['off'], '', '28px', '28px', '8px', '8px', '8px', col['off'], 'dsp', '🚦'), ('公版按鈕：28×28、圓角 8、小圓點 8、放在 Lv 的位置', x)
            pg.click('#dsp'); pg.wait_for_selector('#dsU', timeout=5000); pg.wait_for_timeout(300); assert SC.BTN['tip']['off'] in pg.inner_text('#sbody') and ev("()=>S.scat") == 'dsp', '還沒設定：按下去到設定頁的「效能調度」'
            shot(pg, '8_dsp_off.png')
            pg.fill('#dsU', 'ftp://bad'); pg.click('#dsS'); pg.wait_for_timeout(500); assert '網址格式不對' in pg.inner_text('#dsR')
            pg.fill('#dsU', f'http://127.0.0.1:9\n{CU}'); pg.fill('#dsK', 'abc'); pg.click('#dsS'); pg.wait_for_timeout(500); assert '金鑰格式不對' in pg.inner_text('#dsR')
            pg.click('#dsX'); pg.wait_for_timeout(1500); t = pg.inner_text('#dsR'); assert f'✔ 通了：{CU}' in t and '✖ 不通：http://127.0.0.1:9' in t, t
            pg.fill('#dsK', KEY); pg.select_option('#dsM', '3060'); pg.click('#dsS'); pg.wait_for_timeout(900)
            assert E.cfg.get('dsp_key') == KEY and E.cfg.get('dsp_urls') == ['http://127.0.0.1:9', CU] and ev("()=>$('#dsK').value") == '' and '已經設定' in ev("()=>$('#dsK').placeholder"), '存好：金鑰那格清空、只寫「已經設定」'
            for _ in range(60):
                tick()
                if dsp()['m'] == 'view': break
            x = dsp(); assert (x['m'], x['tip'], x['dot'], x['href']) == ('view', SC.BTN['tip']['view'], col['view'], f'{CU}/view#v={VK}') and ev("()=>$('#dsp').target") == '_blank', ('只看', x)
            assert KEY not in x['ls'] and VK not in x['ls'] and KEY not in pg.content(), '金鑰和帶金鑰的網址不可以存在手機裡、也不會出現在頁面上'
            ev("()=>drawSetCat()"); pg.wait_for_timeout(700); t = pg.inner_text('#sbody'); assert SC.BTN['tip']['view'] in t and '這台是 3060' in t and '生圖：閒著' in t and '生圖（4080）：閒著' in t and '下載模型：閒著' in t and 'gen_image' not in t, t
            shot(pg, '9_dsp_view.png')
            CST['enabled'] = True
            for _ in range(60):
                tick()
                if dsp()['m'] == 'central': break
            x = dsp(); assert (x['m'], x['tip'], x['dot']) == ('central', SC.BTN['tip']['central'], col['central']), ('調度中', x)
            dead0 = SC.DEAD; SC.DEAD = 1.0; csrv.shutdown(); csrv.server_close()
            for _ in range(60):
                tick()
                if dsp()['m'] == 'fallback': break
            x = dsp(); SC.DEAD = dead0; assert x['m'] == 'fallback' and x['tip'].startswith(SC.BTN['tip']['fallback']) and x['dot'] == col['fallback'], ('連不到中央', x)
            ev("()=>drawSetCat()"); pg.wait_for_timeout(600); shot(pg, '10_dsp_fallback.png'); pg.click('#dsC'); pg.wait_for_timeout(900); tick()
            x = dsp(); assert x['m'] == 'off' and x['href'] == '' and E.cfg.get('dsp_key') == '' and E.cfg.get('dsp_urls') == [], ('全部清掉', x)
            # V0.4.88 📦 模型 → 封存（勾流程 → 看會刪什麼 → 確定 → 主頁看不到 → 還原）；舊的 Lv、上限都沒有了；🧹 清記憶體
            md = __import__('pathlib').Path(tempfile.mkdtemp()); (md / 'vae').mkdir(); F.STATE['folders'] = {'vae': [[str(md / 'vae')], []]}; WN = 'NVIDIA RTX 放大到 4K'
            assert not ev("()=>!!$('#hslv')") and not ev("()=>CATK.some(c=>c[0]==='hs')"), '舊的 Lv 要拿掉'
            ev("()=>{S.scat='bg';drawSetCat()}"); pg.wait_for_timeout(900); t = pg.inner_text('#sbody'); assert '自動讓路' not in t and '後台' in t, t
            ev("()=>{S.scat='mdl';drawSetCat()}"); pg.wait_for_selector('#arGo', timeout=8000); pg.click(f'[data-aw="{WN}"]'); pg.click('#arGo'); pg.wait_for_selector('#arOk', timeout=8000); shot(pg, '11_arch.png')
            pg.click('#arOk'); pg.wait_for_selector(f'[data-ab="{WN}"]', timeout=20000); assert E._arch()[WN]['hide']
            ev("()=>{CUR='gen';tabs();show()}"); pg.wait_for_timeout(1200); assert not ev("n=>GWFS.some(w=>w.name===n)", WN), '封存的主頁看不到'
            ev("()=>dspSet()"); pg.wait_for_timeout(500); ev("()=>{S.scat='mdl';drawSetCat()}"); pg.wait_for_selector(f'[data-ab="{WN}"]', timeout=8000); pg.click(f'[data-ab="{WN}"]'); pg.click('#abOk'); pg.wait_for_timeout(1500); assert WN not in E._arch(), E._arch()
            ev("()=>{CUR='gpu';tabs();show()}"); pg.wait_for_selector('[data-mclr=""]', timeout=8000); pg.click('[data-mclr=""]')
            for _ in range(80):
                if E.mem_last.get(''): break
                pg.wait_for_timeout(250)
            assert E.mem_last.get(''), '🧹 要真的清'; pg.wait_for_timeout(1500); shot(pg, '12_gpu.png')
            dsplink.stop(); br.close()
        assert not errs, ('頁面有 JS 錯誤', errs[:5])
    finally:
        try: S.close(); E.shutdown(); srv.shutdown(); srv.server_close()
        except Exception: pass
        shutil.rmtree(d, ignore_errors=True)
    return True


if __name__ == '__main__':
    if not available(): print('沒有 Chrome／playwright：略過'); sys.exit(0)
    run(sys.argv[1] if len(sys.argv) > 1 else ''); print('UI_TEST_OK')
