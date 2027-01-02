"""真的開瀏覽器（手機大小、無頭 Chrome）把「🎨 Comfy」頁跑一次：tools/check.py 只檢查 JavaScript 文法，頁面一執行就錯（變數沒定義、順序不對）它抓不到。
要有 Chrome 和 playwright（pip）；沒有就略過。python tools/uitest.py [截圖要存的資料夾]
V0.4.89：⬇ 排了工作才發現缺模型——主頁當場出下載鈕、倒數、先不要、下載進度、抓完自己做完；「用哪台算」選 4080 時看的是 4080；🗑 模型頁兩台各一顆刪除。
V0.4.87：🚦 效能調度的公版按鈕（大小顏色照公版、四種狀態）、設定頁貼網址和金鑰、金鑰不留在手機。
V0.4.86：✨ 做完放大到 4K 的勾（沒裝／有裝 NVIDIA RTX 節點、送出帶著、真的接一個放大的工作、影片那邊沒有）。
V0.4.85：圖片／影片兩個分頁各記各的（流程、照片、用哪台算）、「要加什麼」勾選（一個／兩個／四個分兩步／都不勾）、3D 人偶和衣服庫放進格子、整頁沒有任何 JS 錯誤。"""
import re, sys, os, io, json, time, tempfile, shutil, types, zipfile, urllib.request, urllib.error, pathlib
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
    d = tempfile.mkdtemp(); E = core.Engine(d, version='0.0.1'); E.cfg.set('h_src_only', False); E.cfg.set('bg_ramp_sec', 0); E.cfg.set('comfy_url', f'http://127.0.0.1:{port}'); assert E.comfy_status(True)['ok']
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
            cx = br.new_context(viewport={'width': 412, 'height': 915}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent='Mozilla/5.0 (Linux; Android 15; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36')
            cx.add_init_script("try{if(!localStorage.getItem('app_tok')){['mrg','part','wfb','tools','mood'].forEach(k=>localStorage.setItem('app_fold:'+k,'true'));localStorage.setItem('app_tok',%s);localStorage.setItem('app_tab','\"gen\"');localStorage.setItem('app_gimgs',%s);localStorage.setItem('app_glane',%s)}}catch(e){}"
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
            pg.fill('#gp', '微笑看鏡頭'); shot(pg, '5_two.png'); n0 = top(); pg.click('#ggo'); r = next((z for _ in range(60) if (z := last(n0)) or pg.wait_for_timeout(200)), None); assert r, '按開始要排工作'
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
            assert q and q['state'] == 'done' and json.loads(q['chain']) == {'kind': 'upfit', 'side': 3840, 'of': r['id'], 'i': 0} and q['batch'] == r['id'], ('圖做好要自己接著放大（NVIDIA RTX），跟原本那張同一批', q and tuple(q))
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
            pg.click('#gmode [data-gm="merge"]'); pg.wait_for_timeout(700); x = info(); assert x['kind'] == 'img' and x['mx'] != 'none' and '兩張圖合併' in x['wf'] and x['chips'][:2] == [False, True], ('舊的兩張圖合併', x)
            # V0.4.94 🧪 三套比速度和顯存：按一下就三套都會跑；🧪 實驗區：丟 JSON 進來 → 看得到結果 → 按「用這台跑」回到生圖頁選好
            assert '3 套比速度和顯存' in pg.inner_text('#gvar'), pg.inner_text('#gvar'); pg.click('[data-gall]'); pg.wait_for_timeout(300); assert ev("()=>LS.get('gall_m')") and '張數選 2' in pg.inner_text('#gvar'); shot(pg, '7a_merge.png'); pg.click('[data-gall]'); ev("()=>{window._ag=0;hfOpen('flux3-image-klein-int8-convrot.safetensors',()=>window._ag=1)}"); pg.wait_for_selector('#hfG', timeout=30000); pg.fill('#hfV', 'abc'); pg.click('#hfG'); pg.wait_for_function("()=>/不像金鑰/.test(document.querySelector('#hfM').innerText)", timeout=5000); shot(pg, '7h_hf.png'); pg.click('#hfN')
            # V0.5.02 預設換成 Qwen 2.1（只幫你換一次）、兩張圖合併也能勾擺姿勢、返回鍵關得掉、上傳失敗會講
            ev("()=>{LS.set('mdef21',false);LS.set('gwf','兩張圖合併（INT8 快）');LS.set('gmode_wf:merge','兩張圖合併（INT8 快）');gDef21()}"); assert ev("()=>[LS.get('gwf'),LS.get('gmode_wf:merge')]") == ['兩張圖合併（Qwen 2.1 省顯存）'] * 2
            ev("()=>{LS.set('gwf','兩張圖合併（INT8 快）');gDef21()}"); assert ev("()=>LS.get('gwf')") == '兩張圖合併（INT8 快）', '之後自己選的不再動'
            ev("()=>{$('#gw').value='兩張圖合併（Qwen 2.1 省顯存）';gWfInfo()}"); pg.wait_for_selector('[data-mpt]', timeout=5000); assert '擺姿勢（Qwen 2.1）' not in pg.inner_text('#gvar') and '姿勢不變' in pg.inner_text('#gmx')
            ev("c=>{GSI[1]=[c];LS.set('gslots',GSI)}", cloth); pg.click('[data-mpt]'); n0 = top(); pg.click('#ggo'); pg.wait_for_timeout(500); assert top() == n0 and '還沒選姿勢' in pg.inner_text('#gmx')
            pg.click('[data-mpp]'); pg.wait_for_selector('#psGo'); ev("()=>history.back()"); pg.wait_for_timeout(400); assert not pg.locator('#psOv').count() and ev("()=>CUR") == 'gen', '返回鍵：只關視窗，不換頁'
            pg.click('[data-mpp]'); pg.wait_for_selector('#psGo'); r = ev("()=>{const c=$('#psC'),b=c.getBoundingClientRect(),k=Math.min(b.width/c.width,b.height/c.height),ox=(b.width-c.width*k)/2,oy=(b.height-c.height*k)/2,q=psProj(PS.P[4],c.width,c.height,PS),f=(t,x,y)=>c.dispatchEvent(new PointerEvent(t,{pointerId:1,pointerType:'touch',clientX:b.left+ox+x*k,clientY:b.top+oy+y*k,bubbles:true}));c.setPointerCapture=()=>{};const S0=PS.P.map(v=>v.slice());f('pointerdown',q[0]+50,q[1]+30);const I=PS.sel;if(I<0)return [9,0];const p0=S0[I];f('pointermove',q[0]+50,q[1]+30);const p1=PS.P[I].slice();f('pointermove',q[0]+90,q[1]-40);const p2=PS.P[I].slice();f('pointerup',q[0]+90,q[1]-40);const D=(a,b)=>Math.hypot(...a.map((v,i)=>v-b[i]));return [D(p0,p1),D(p0,p2)]}"); assert r[0] < 1 and r[1] > 5, ('從旁邊拖：不會跳到手指底下、跟著手指移動', r)
            ev("()=>{window._api=api;api=async()=>({ok:false,message:'測試'})}"); pg.click('#psGo'); pg.wait_for_timeout(600); assert pg.locator('#psOv').is_visible(), '上傳失敗：視窗回來，姿勢還在'
            ev("()=>{api=window._api}"); pg.click('#psGo'); pg.wait_for_function("()=>!document.querySelector('#psOv')&&MX.mpose.img", timeout=8000); assert not ev("()=>MX.pose.img===MX.mpose.img"); pg.wait_for_timeout(300); shot(pg, '7p_pose.png')
            # V0.5.03 拖膝蓋腳不動；選照片二選一＋共用資料夾；照片的動作先抓骨架
            import posedet; kn = ev("()=>{const o={};for(const on of [true,false]){LS.set('pskn',on);psOpen();psReset('🧍 站好');psPaint();const c=$('#psC'),b=c.getBoundingClientRect(),k=Math.min(b.width/c.width,b.height/c.height),ox=(b.width-c.width*k)/2,oy=(b.height-c.height*k)/2,q=psProj(PS.P[9],c.width,c.height,PS),a=PS.P[10].slice(),n=PS.P[9].slice(),f=(t,x,y)=>c.dispatchEvent(new PointerEvent(t,{pointerId:1,pointerType:'touch',clientX:b.left+ox+x*k,clientY:b.top+oy+y*k,bubbles:true}));c.setPointerCapture=()=>{};PS.gnd=false;f('pointerdown',q[0],q[1]);f('pointermove',q[0]-60,q[1]-20);f('pointerup',q[0]-60,q[1]-20);const D=(u,v)=>Math.hypot(...u.map((x,i)=>x-v[i]));o[on]=[D(PS.P[9],n),D(PS.P[10],a),D(PS.P[9],PS.P[10])];psClose()}LS.set('pskn',true);return o}")
            assert kn['true'][0] > 5 and kn['true'][1] < kn['true'][0] * .5 and abs(kn['true'][2] - kn['false'][2]) < .5 and abs(kn['false'][1] - kn['false'][0]) < .5, ('拖膝蓋：腳留著、小腿長度不變；不勾＝跟以前一樣', kn)
            # V0.5.04 手機裡的檔案＝不限類型（打開完整檔案畫面）、相簿＝只限照片；不是照片的略過
            ev("()=>{window._cl=[];window._oc=HTMLInputElement.prototype.click;HTMLInputElement.prototype.click=function(){this.type==='file'?_cl.push([this.id,this.getAttribute('accept')]):_oc.call(this)}}")
            assert ev('()=>ANDR'); pg.click('[data-mpf]'); pg.wait_for_selector('#pkOv [data-ps="f"]'); shot(pg, '7q_android.png', False); pg.click('#pkOv [data-ps="f"]')
            assert ev("()=>_cl.pop()") == ['mxf', None]; ev("()=>fileGo($('#mxf'),false)"); assert ev("()=>_cl.pop()") == ['mxf', 'image/*']; ev("()=>{HTMLInputElement.prototype.click=_oc;const i=document.createElement('input');i.type='file';i.multiple=true;i.id='tF';i.dataset.any='1';window._tn=null;i.onchange=()=>window._tn=[...i.files].map(f=>f.name);document.body.appendChild(i)}")
            pg.set_input_files('#tF', files=[{'name': 'a.pdf', 'mimeType': 'application/pdf', 'buffer': b'1'}, {'name': 'b.png', 'mimeType': 'image/png', 'buffer': F.png()}]); pg.wait_for_timeout(200); assert ev("()=>_tn") == ['b.png']; ev("()=>{_tn=null}"); pg.set_input_files('#tF', files=[{'name': 'a.pdf', 'mimeType': 'application/pdf', 'buffer': b'1'}]); pg.wait_for_timeout(200); assert ev("()=>_tn") is None; ev("()=>$('#tF').remove()")
            S5 = E.shelf(); S5.add('風景', '海邊', F.png(rgb=(1, 2, 3))); S5.add('人物', '甲', F.png()); S5.mkdir('服裝', '上衣'); S5.add('服裝/上衣', '紅', F.png(rgb=(9, 2, 3)))
            kp = [[256, 80, 1], [256, 130, 1], [220, 130, 1], [200, 200, 1], [190, 260, 1], [292, 130, 1], [320, 80, 1], [280, 40, 1], [235, 270, 1], [230, 370, 1], [230, 470, 1], [277, 270, 1], [280, 370, 1], [282, 470, 1], [246, 70, 1], [266, 70, 1], [236, 76, 1], [276, 76, 1]]; d0 = posedet.detect; posedet.detect = lambda E_, n, **k: {'ok': True, 'w': 512, 'h': 512, 'kps': kp}
            pg.click('#gpicks .drop.sx[data-i="1"]'); pg.wait_for_selector('#pkOv [data-ps="s"]'); shot(pg, '7r_pick.png', False); pg.click('#pkOv [data-ps="s"]'); pg.wait_for_selector('#shOv [data-shp="服裝"]'); pg.click('#shOv [data-shp="服裝"]'); pg.wait_for_selector('#shOv [data-shp="服裝/上衣"].shf'); pg.click('#shOv .shf'); pg.wait_for_selector('#shOv .shi'); pg.click('#shOv .shi'); pg.click('#shOv [data-shb="use"]'); pg.wait_for_function("()=>!document.querySelector('#shOv')&&!(GSF[1]||[]).length&&GSI[1].length===1", timeout=6000)
            pg.click('[data-mpf]'); pg.click('#pkOv [data-ps="s"]'); pg.wait_for_selector('#shOv #shBk'); ev("()=>history.back()"); pg.wait_for_selector('#shOv [data-shp="人物"].shf', timeout=5000) if pg.locator('#shOv [data-shp="人物"].shf').count() else (ev("()=>shGo('')"), pg.wait_for_selector('#shOv [data-shp="人物"].shf')); pg.click('#shOv [data-shp="人物"].shf'); pg.wait_for_selector('#shOv .shi'); pg.click('#shOv .shi'); pg.wait_for_function("()=>MX.mpose.kind==='sk'&&MX.mpose.ph", timeout=8000); pg.wait_for_timeout(400); shot(pg, '7s_skel.png')
            assert '存進骨架庫' in pg.inner_text('#gmx') and '要站起來' in ev("()=>$('#gmx pre').textContent"), pg.inner_text('#gmx'); pg.click('[data-pz="photo"]'); assert ev("()=>MX.mpose.kind") == 'photo'; pg.click('[data-pz="sk"]'); assert ev("()=>MX.mpose.kind==='sk'&&!!MX.mpose.ph")
            posedet.detect = lambda E_, n, **k: {'ok': False, 'need': 'cnaux', 'message': '還沒裝 DWPose'}; ev("()=>mxGot('mpose',MX.mpose.ph)"); pg.wait_for_selector('[data-pz="node"]', timeout=5000); assert '還沒裝' in pg.inner_text('#gmx') and ev("()=>MX.mpose.kind") == 'photo'; posedet.detect = lambda E_, n, **k: {'ok': True, 'w': 512, 'h': 512, 'kps': kp}; pg.click('[data-pz="again"]'); pg.wait_for_function("()=>MX.mpose.kind==='sk'", timeout=8000); posedet.detect = d0
            # V0.5.05 圖二裁切、蓋掉臉：臉塗平、帽子的地方一個像素都沒動；換回原本的
            import struct, zlib
            def pic():   # 100×150：上面藍（帽子）、中間臉（黑白相間）、下面綠（衣服）
                raw = b''.join(b'\x00' + b''.join(bytes((0, 0, 250) if y < 30 else (240, 200, 180) if (x // 5 + y // 5) % 2 else (20, 10, 10)) if y < 70 else bytes((0, 200, 0)) for x in range(100)) for y in range(150)); ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
                return b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', 100, 150, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b'')
            pm = E.gen_save_input(pic(), 'pm'); jaw = [[30 + 40 * i / 16, 45 + 20 * (1 - ((i - 8) / 8) ** 2), 1] for i in range(17)]; fc = jaw + [[32 + 4 * i, 38, 1] for i in range(10)] + [[50, 50, 1]] * 43; posedet.detect = lambda E_, n, **k: {'ok': True, 'w': 100, 'h': 150, 'kps': [[50, 50, 1]] * 18, 'face': fc}
            ev("a=>{GSF[1]=[];GSI[1]=[a];gPrevSlot(1)}", pm); pg.click('[data-crs="2"]'); pg.wait_for_selector('#fcC'); pg.wait_for_function("()=>/找到 1 張臉/.test($('#fcM').textContent)", timeout=8000); shot(pg, '7u_face.png', False); pg.click('[data-fc="ok"]'); pg.wait_for_function("a=>!$('#fcOv')&&GSI[1][0]!==a", arg=pm, timeout=8000); cv = ev("()=>GSI[1][0]")
            px = ev("n=>new Promise(r=>{const i=new Image();i.onload=()=>{const c=document.createElement('canvas');c.width=i.naturalWidth;c.height=i.naturalHeight;const g=c.getContext('2d');g.drawImage(i,0,0);const p=(x,y)=>[...g.getImageData(x,y,1,1).data].slice(0,3);r([p(50,10),p(45,48),p(50,52),p(55,58),p(50,120)])};i.src=IMGU('inputs/'+n)})", cv); near = lambda a, b, t=14: all(abs(i - j) < t for i, j in zip(a, b)); assert near(px[0], (0, 0, 250)) and near(px[4], (0, 200, 0)) and near(px[1], px[2]) and near(px[2], px[3]) and '蓋掉了 ✔' in pg.inner_text('#gpicks'), px
            pg.click('[data-crs="1"]'); pg.wait_for_selector('#crr .tl'); r0 = ev("()=>({...CR.r})"); b0 = ev("()=>{const b=$('#crr .tl').getBoundingClientRect();return [b.left+15,b.top+15]}"); pg.mouse.move(*b0); pg.mouse.down(); pg.mouse.move(b0[0] + 30, b0[1] + 40); pg.mouse.up(); r1 = ev("()=>({...CR.r})"); assert abs(r1['x'] - r0['x'] - 30) < 2 and abs(r1['y'] + r1['h'] - r0['y'] - r0['h']) < 1; shot(pg, '7v_crop.png', False)
            for ar in (0, 1):   # V0.5.06 四個角都能拉：對角不動；選了比例，比例不能跑掉
                if ar: pg.click('[data-ar="1"]')
                else: ev("()=>{CR.r={x:60,y:60,w:160,h:200};crDraw()}")
                for c, dx, dy in (('tl', 15, 20), ('tr', -15, 20), ('bl', 15, -20), ('br', -15, -20)):
                    q0 = ev("()=>({...CR.r})"); m = ev("c=>{const b=$(`#crr [data-c=${c}]`).getBoundingClientRect();return [b.left+b.width/2,b.top+b.height/2]}", c); pg.mouse.move(*m); pg.mouse.down(); pg.mouse.move(m[0] + dx, m[1] + dy); pg.mouse.up(); q1 = ev("()=>({...CR.r})")
                    fx = lambda q: q['x'] + (q['w'] if c[1] == 'l' else 0); fy = lambda q: q['y'] + (q['h'] if c[0] == 't' else 0); assert abs(fx(q0) - fx(q1)) < .6 and abs(fy(q0) - fy(q1)) < .6 and q1['w'] < q0['w'] - 10 and (abs(q1['w'] - q1['h']) < .6 if ar else abs(q0['h'] - q1['h'] - 20) < 1), (c, ar, q0, q1)
            pg.click('#crok'); pg.wait_for_function("a=>GSI[1][0]!==a", arg=cv, timeout=8000); assert ev('()=>isCov(GSI[1][0])'); pg.click('[data-crs="0"]'); assert ev("()=>GSI[1][0]") == pm, '換回原本的'; ev("()=>{window._cr=crOne(GSI[1][0],'t')}"); pg.wait_for_selector('#crx'); pg.click('#crx'); assert ev("()=>window._cr") is None
            posedet.detect = d0; ev("a=>{GSI[1]=a;gPrevSlot(1)}", [cloth])
            # V0.5.18 💇 髮型也照圖二：勾了才換、記得住、換到別種（換場景）不會加
            mp0 = ev("()=>MX.mpose.on"); ev("()=>{MX.mpose.on=false;mxSave();LS.set('gmrg_m',0);LS.set('ghair2',true);$('#gp').value=GMRG[0][2];gMrg(gWf());gMx()}"); n0 = top(); pg.click('#ggo'); r = next((z for _ in range(60) if (z := last(n0)) or pg.wait_for_timeout(200)), None); assert r and '髮型、身材' in r['prompt'] and '髮型也換成' not in r['prompt'], r and tuple(r)
            pg.click('#ghair'); pg.wait_for_timeout(300); assert ev("()=>$('#ghair').checked&&LS.get('ghair')") and '留頭髮和衣服' in pg.inner_text('#gpicks'); shot(pg, '7t0_hair.png'); n0 = top(); pg.click('#ggo'); r = next((z for _ in range(60) if (z := last(n0)) or pg.wait_for_timeout(200)), None); c = json.loads(r['chain']); assert '髮型、身材' in r['prompt'] and c['two'] == 1 and '衣服已經換好' in c['prompt'] and '臉一律照圖1' in c['prompt'], tuple(r)   # V0.5.20 預設分兩步
            z2 = next((z for _ in range(100) if (z := E.db.one("SELECT * FROM gen_jobs WHERE id>? AND prompt LIKE '%衣服已經換好%'", (r['id'],))) or pg.wait_for_timeout(200)), None); assert z2 and json.loads(z2['imgs'])[1] == json.loads(r['imgs'])[1] and z2['batch'], z2 and tuple(z2)
            pg.click('[data-h2s="0"]'); n0 = top(); pg.click('#ggo'); r = next((z for _ in range(60) if (z := last(n0)) or pg.wait_for_timeout(200)), None); assert r and '髮型也換成圖2的髮型' in r['prompt'] and '髮型、身材' not in r['prompt'] and '臉一律照圖1' in r['prompt'], r and tuple(r)
            ev("()=>{LS.set('gmrg_m',1);gMrg(gWf())}"); assert not ev("()=>hairOn()||!!$('#ghair')"); ev("()=>{LS.set('gmrg_m',0);gMrg(gWf())}"); pg.click('#ghair'); assert not ev("()=>hairOn()"); ev("on=>{MX.mpose.on=on;mxSave();gMx()}", mp0)
            # V0.5.19 收合：預設收著、點了展開、記得住；✋ 手腳；🌅 光線和氣氛（寫好幾種 → 挑一個 → 送出帶著）
            ev("()=>{['mrg','part','wfb','tools','mood'].forEach(k=>localStorage.removeItem('app_fold:'+k));show()}"); pg.wait_for_selector('[data-fold="mrg"]', timeout=9000); pg.wait_for_timeout(900); ev("c=>{GSI[1]=[c];LS.set('gslots',GSI);gPrevSlot(1);MX.mpose.on=false;mxSave();gMx()}", cloth)
            assert ev("()=>[...document.querySelectorAll('details.gfold')].map(d=>d.open)") == [False] * 5 and not pg.locator('[data-mg="1"]').is_visible(), ev("()=>[...document.querySelectorAll('details.gfold')].map(d=>[d.dataset.fold,d.open])"); shot(pg, '7t1_folded.png')
            pg.click('[data-fold="mood"]>summary'); pg.wait_for_timeout(200); assert ev("()=>LS.get('fold:mood')") is True and pg.locator('#pwT').is_visible(); pg.fill('#pwT', '夕陽灑進房間'); pg.click('[data-pws="hdr"]'); assert pg.input_value('#pwT') == '夕陽灑進房間'; pg.click('[data-pw="n"]'); assert '10 種' in pg.inner_text('#gmood')
            import pwriter; w0 = pwriter.write; seen = []; pwriter.write = lambda E_, *a, **k: (seen.append(a), time.sleep(1.5), {'ok': True, 'items': [{'zh': f'夕陽從窗外斜照進來第{i}種', 'en': f'Sunset light number {i}'} for i in range(1, 11)], 'by': '3060'})[2]
            pg.click('[data-pw="go"]'); pg.wait_for_timeout(300); assert '寫作中' in pg.inner_text('#gmood'); pg.wait_for_selector('[data-pwu="9"]', timeout=9000); pwriter.write = w0; assert seen[0][:3] == ('夕陽灑進房間', 10, 'hdr'), seen
            pwriter.write = lambda E_, *a, **k: (seen.append(k), time.sleep(1), {'ok': True, 'items': [{'zh': x} for x in ('紅色聖誕裝，領口白色絨毛', '紅色天鵝絨洋裝，白色毛邊，黑色寬皮帶，金色扣環', '頭上聖誕帽，身上紅色洋裝，腳上黑色長靴')]})[2]   # V0.5.21 補穿著
            g0 = pg.input_value('#gp'); pg.click('#gpwear'); pg.wait_for_selector('#wrM'); pg.wait_for_selector('[data-wr="1"]', timeout=9000); assert seen[-1].get('img') == cloth, seen; shot(pg, '7t4_wear.png', False); pg.click('[data-wr="1"]'); assert pg.input_value('#gp').endswith('衣服的樣子：紅色天鵝絨洋裝，白色毛邊，黑色寬皮帶，金色扣環') and not pg.locator('#pkOv').count()
            pg.click('#gpwear'); pg.wait_for_selector('[data-wr="0"]', timeout=900); pg.click('[data-wr="0"]'); v = pg.input_value('#gp'); assert '皮帶' not in v and v.count('衣服的樣子') == 1, v; pwriter.write = w0; pg.fill('#gp', g0)
            pg.click('[data-pwu="2"]'); pg.wait_for_timeout(200); shot(pg, '7t2_mood.png'); pg.click('#ghandc'); pg.click('[data-hf="foot"]'); pg.click('[data-hm="f3"]'); shot(pg, '7t3_hand.png'); n0 = top(); pg.click('#ggo'); r = next((z for _ in range(60) if (z := last(n0)) or pg.wait_for_timeout(200)), None); ch = json.loads(r['chain'])
            assert '夕陽從窗外斜照進來第3種' in r['prompt'] and '背景完全不變' not in r['prompt'] and '格局和擺設不變' in r['prompt'] and ch['kind'] == 'hand' and ch['hand'] == {'m': 'f3', 'feat': ['hand']}, tuple(r)
            assert not pg.locator('[data-pwu="0"]').count(); pg.click('[data-pw="more"]'); pg.click('[data-pwl="1"]'); pg.click('[data-pwu="0"]'); assert ev("()=>moodVal()") == 'Sunset light number 1'; pg.click('[data-pw="clr"]'); assert ev("()=>moodVal()") == ''; pg.click('[data-hf="foot"]'); pg.click('#ghandc'); assert ev("()=>handVal()") is None
            pg.click('[data-fold="tools"]>summary'); assert pg.locator('#gtabs').is_visible(); ev("()=>{['mrg','part','wfb','tools','mood'].forEach(k=>LS.set('fold:'+k,true));show()}"); pg.wait_for_selector('#gmrg [data-mg]', timeout=9000); pg.wait_for_timeout(900); ev("([c,on])=>{GSI[1]=[c];LS.set('gslots',GSI);gPrevSlot(1);MX.mpose.on=on;mxSave();gMx()}", [cloth, mp0])
            # V0.5.04 同一件衣服兩個角度：圖二單獨一張、另一個角度放圖三；有擺姿勢就拼成一張；切回「各做一次」就是兩個工作
            c2 = E.gen_save_input(F.png(rgb=(3, 90, 9)), 'c2'); g1 = ev("()=>GSI[1]"); E.gen_models = lambda *a, **k: []; ev("a=>{GSF[1]=[];GSI[1]=a;LS.set('gang',false);gPrevSlot(1)}", [cloth, c2]); pg.click('[data-ang="1"]'); pg.wait_for_timeout(200); shot(pg, '7t_angles.png'); on0 = ev("()=>MX.mpose.on"); ev("()=>{MX.mpose.on=false;mxSave();gMx()}")
            n0 = top(); pg.click('#ggo'); r = next((z for _ in range(60) if (z := last(n0)) or pg.wait_for_timeout(200)), None); assert r and r['wf'] == '兩張圖合併＋擺姿勢（Qwen 2.1）' and json.loads(r['imgs'])[1:] == [cloth, c2] and '圖2和圖3是同一件' in r['prompt'] and '骨架' not in r['prompt'], r and tuple(r)
            ev("()=>{MX.mpose.on=true;mxSave();gMx()}"); n0 = top(); pg.click('#ggo'); r = next((z for _ in range(60) if (z := last(n0)) or pg.wait_for_timeout(200)), None); im = json.loads(r['imgs']); assert len(im) == 3 and im[1] not in (cloth, c2) and '並排的是同一件' in r['prompt'] and '圖3骨架圖' in r['prompt'], tuple(r)
            ev("on=>{MX.mpose.on=on;mxSave();gMx()}", on0); ev("a=>{GSI[1]=a;LS.set('gang',false);gPrevSlot(1)}", g1)
            n0 = top(); pg.click('#ggo'); r = next((z for _ in range(60) if (z := last(n0)) or pg.wait_for_timeout(200)), None); hr = next(x for x in E.gen_history(limit=3)['rows'] if x['id'] == r['id']); assert len(hr['sk']) == 1; assert r and r['wf'] == '兩張圖合併＋擺姿勢（Qwen 2.1）' and len(json.loads(r['imgs'])) == 3 and '擺出圖3骨架圖的姿勢' in r['prompt'] and '姿勢和背景' not in r['prompt'], r and tuple(r)
            # V0.5.06 📤 輸出 → Document → 下載；⭐ 我的最愛：匯入 ZIP、選了就能用、切回來原本的還在
            I1 = dict(F.STATE['info']); TI = json.load(open(KIT / 'tools' / 'testdata' / 'object_info.json', encoding='utf-8')); F.STATE['info'].update({k: v for k, v in TI.items() if k not in I1}); c1 = dict(E.comfy_info); E.comfy_info.update(TI); E.info_fresh.update(TI)
            pg.click('#gxp'); pg.wait_for_selector('#xpG'); shot(pg, '7w_export.png', False); pg.click('#xpG'); pg.wait_for_selector('.docr.on', timeout=15000); shot(pg, '7x_docs.png', False)
            with pg.expect_download() as dl: pg.click('.docr.on a')
            zb = open(dl.value.path(), 'rb').read(); zz = zipfile.ZipFile(io.BytesIO(zb)); xj = zz.read(next(x for x in zz.namelist() if x.endswith('.json'))).decode(); assert dl.value.suggested_filename.endswith('.zip') and '骨架圖' in xj, dl.value.suggested_filename
            pg.click('.docr.on [data-dl]'); pg.wait_for_selector('#dlB'); assert '要的模型' in pg.inner_text('#pkOv'); pg.click('#dlB'); pg.wait_for_selector('.docr'); pg.click('#pkOv [data-kx]')
            cw = ev("()=>$('#gw').value"); pg.click('[data-fv="1"]'); pg.wait_for_selector('#favI'); shot(pg, '7y_favempty.png', False); b0 = io.BytesIO(); base = json.loads((KIT / 'app' / 'wf_merge_qwen21.json').read_text(encoding='utf-8'))
            with zipfile.ZipFile(b0, 'w') as q9:
                for i in range(30): base['8']['inputs']['noise_seed'] = 100 + i; q9.writestr(f'包/朋友的流程 {i + 1:02}.json', json.dumps(base))
                q9.writestr('壞的.json', '[]')
            pg.set_input_files('#favF', files=[{'name': '三十個.zip', 'mimeType': 'application/zip', 'buffer': b0.getvalue()}]); pg.wait_for_selector('#fvG', timeout=9000); assert '找到 30 個' in pg.inner_text('#pkOv') and ev("()=>document.querySelectorAll('[data-fi]:checked').length") == 30; pg.fill('#fvCat', '朋友給的'); shot(pg, '7z_import.png', False); pg.click('#fvG'); pg.wait_for_function("()=>document.querySelectorAll('.fvrow').length===30", timeout=15000)
            assert ev("()=>$('#gw').value").startswith('朋友的流程') and ev("()=>getComputedStyle($('#gmode')).display") == 'none'; pg.fill('#favQ', '07'); assert ev("()=>document.querySelectorAll('.fvrow').length") == 1; pg.click('.fvrow'); assert ev("()=>$('#gw').value") == '朋友的流程 07' and ev("()=>gWf().n_img") == 2; pg.fill('#favQ', ''); pg.wait_for_timeout(300); shot(pg, '7z2_fav.png', False)
            pg.click('.fvrow [data-fm]'); pg.wait_for_selector('[data-m="chk"]'); pg.click('[data-m="chk"]'); pg.wait_for_function("()=>/3060/.test(($('#pkOv')||{}).textContent||'')", timeout=15000); pg.click('#pkOv [data-kx]')
            pg.click('[data-fv="0"]'); assert ev("()=>$('#gw').value") == cw, '切回來：原本選的還在'; assert ev("()=>!document.querySelectorAll('.fvrow').length&&getComputedStyle($('#gmode')).display!=='none'"); [E.wf_fav(x, False) or E.gen_wf_path(x).unlink() for x in list(E.wf_favs())]; ev("()=>favReload()"); pg.wait_for_function("()=>!GWFS.some(w=>w.fav)", timeout=8000)
            assert 'Claude 研發' in pg.inner_text('#gfavb') and 'Grok 研發' in pg.inner_text('#gfavb') and '一起研發' not in pg.inner_text('#gfavb')
            pg.fill('#gp', 'Grok分頁不要清掉'); pg.click('[data-fv="g"]'); pg.wait_for_timeout(400); assert ev("()=>grokOn()") and pg.locator('#gfavp').is_visible(); shot(pg, '7g_grok.png', False)
            pg.wait_for_timeout(2500); assert ev("()=>$('#gp').value") == 'Grok分頁不要清掉', '輪詢不可清掉正在打的字'
            pg.click('[data-fv="0"]'); pg.wait_for_timeout(300); assert ev("()=>$('#gw').value") == cw
            pg.click('[data-fv="g"]'); pg.wait_for_timeout(400); assert '影片換衣服' in pg.inner_text('#gfavp'); pg.click('[data-fv="0"]')
            # V0.5.15 影片換衣服：第一格影片要看得到預覽，第二格衣服圖仍是照片（照檔案，不照流程）
            vid = E.gen_save_input(b'\x00\x00\x00\x18ftypmp42' + b'\x00' * 64, 'clip.mp4')
            keep = ev("()=>({gw:$('#gw').value,imgs:GIMGS.slice(),files:GFILES.slice(),si:GSI.slice(),sf:GSF.slice()})")
            ev("""([n,v,c])=>{if(!GWFS.some(w=>w.name===n))GWFS.push({name:n,n_img:2,kinds:['video','image'],slots:['原影片','衣服圖'],need_img:true});if(![...$('#gw').options].some(o=>o.value===n)){const o=document.createElement('option');o.value=n;o.textContent=n;$('#gw').appendChild(o)}$('#gw').value=n;gWfInfo();GIMGS=[v];GFILES=[];LS.set('gimgs',GIMGS);GSI=[];GSI[1]=[c];GSF=[];LS.set('gslots',GSI);gPrev();gPrevSlot(1)}""", [E.VCLOTH, vid, cloth])
            pg.wait_for_timeout(200); assert ev("()=>!!$('#gpick video')&&!$('#gpick img')"), '第一格影片預覽是空白的'
            assert ev("()=>!!$('#gpicks .drop.sx[data-i=\"1\"] img')&&!$('#gpicks .drop.sx[data-i=\"1\"] video')"), '第二格衣服圖被當成影片'
            ev("""k=>{GIMGS=k.imgs;GFILES=k.files;GSI=k.si;GSF=k.sf;LS.set('gimgs',GIMGS);LS.set('gslots',GSI);$('#gw').value=k.gw;gWfInfo();gPrev()}""", keep)
            F.STATE['info'].clear(); F.STATE['info'].update(I1); E.comfy_info.clear(); E.comfy_info.update(c1); E.info_fresh.clear(); E.par_cache.clear()
            pg.click('[data-mpt]'); n0 = top(); pg.click('#ggo'); pg.wait_for_timeout(1200); r = last(n0); assert r and r['wf'] == '兩張圖合併（Qwen 2.1 省顯存）' and len(json.loads(r['imgs'])) == 2 and '圖3' not in r['prompt'], r and tuple(r); E.__dict__.pop('gen_models', None)
            for nm, fn in (('兩張圖合併（Qwen 2.1 省顯存）', 'q21'), ('兩張圖合併（INT8 快）', 'grok')):
                ev("n=>{$('#gw').value=n;gWfInfo()}", nm); pg.click('#gwg'); pg.wait_for_selector('#wgS path', timeout=6000); assert '主模型' in pg.inner_text('#wgM'), pg.inner_text('#wgM'); shot(pg, f'7g_{fn}.png'); v0 = pg.get_attribute('#wgS', 'viewBox')
                pg.click('#wgOv [data-z="1.5"]'); pg.click('#wgOv [data-z="1.5"]'); assert float(pg.get_attribute('#wgS', 'viewBox').split()[2]) < float(v0.split()[2]) / 2; shot(pg, f'7g_{fn}_zoom.png'); pg.click('#wgOv [data-z="0"]'); assert float(pg.get_attribute('#wgS', 'viewBox').split()[2]) > 900; pg.click('#wgX'); assert not pg.locator('#wgOv').count()
            ev("()=>{S.scat='lab';LS.set('scat','lab');CUR='set';LS.set('tab','set');tabs();show()}"); pg.wait_for_selector('#wlF', state='attached', timeout=6000)
            I0 = dict(F.STATE['info']); F.STATE['info'].update({k: v for k, v in json.load(open(KIT / 'tools' / 'testdata' / 'object_info.json', encoding='utf-8')).items() if k in {x['class_type'] for x in json.load(open(KIT / 'app' / 'wf_merge_flux3.json', encoding='utf-8')).values()}}); E.comfy_info.clear(); E.info_fresh.clear()
            pg.set_input_files('#wlF', files=[{'name': '朋友 換衣服.json', 'mimeType': 'application/json', 'buffer': (KIT / 'app' / 'wf_merge_flux3.json').read_bytes()}]); pg.wait_for_selector('#wlA', timeout=8000); t = pg.inner_text('#wlR'); assert '朋友 換衣服' in t and '2 張照片' in t and '有提示詞' in t, t; shot(pg, '7b_lab.png')
            adult = json.dumps({'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'snofs_v1.safetensors'}}, '2': {'class_type': 'SaveImage', 'inputs': {'images': ['1', 0], 'filename_prefix': 'x'}}}).encode()
            pg.set_input_files('#wlF', files=[{'name': '朋友成人.json', 'mimeType': 'application/json', 'buffer': adult}]); pg.wait_for_selector('#wlA', timeout=8000); assert '成人向' not in pg.inner_text('#wlR'), pg.inner_text('#wlR')
            pg.set_input_files('#wlF', files=[{'name': 'bad.json', 'mimeType': 'application/json', 'buffer': b'{}'}]); pg.wait_for_timeout(900); assert '〔L1〕' in pg.inner_text('#wlR'); ev("()=>{LS.set('wl_last','朋友 換衣服');wlInit()}"); pg.wait_for_selector('[data-wlgo]', timeout=8000)
            ev("()=>{const r={ok:true,name:'t',kinds:[],n_img:0,pos:'x',outs:['a'],warn:[],mach:[{m:'',on:true,gpu:'',nodes:[{n:'A',pk:'o/r'},{n:'B',pk:'comfy-core'}],miss:[]}],boxes:[{n:'1',t:'text',title:'甲',s:'a',on:true},{n:'2',t:'text',title:'乙',s:'',on:false}]};wlShow(r)}"); t = pg.inner_text('#wlR'); assert '哪一個是提示詞' in t and '更新 ComfyUI 就有' in t and pg.locator('#wlR a[href="https://github.com/o/r"]').count() == 1, t
            pg.click('#wlC summary'); pg.wait_for_function("()=>/E13/.test(document.querySelector('#wlC').innerText)", timeout=5000); shot(pg, '7c_lab_codes.png'); ev("()=>wlInit()"); pg.wait_for_selector('[data-wlgo]', timeout=8000)
            F.STATE['info'].clear(); F.STATE['info'].update(I0); E.comfy_info.clear(); E.info_fresh.clear()
            pg.click('[data-wlgo]'); pg.wait_for_timeout(1200); x = info(); assert x['wf'] == '朋友 換衣服' and x['kind'] == 'img', x
            assert ev("()=>favOn()"), '實驗區匯入的放在我的最愛'; pg.click('[data-fv="0"]')
            pg.click('#gmode [data-gm="merge"]'); pg.wait_for_timeout(700)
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
            ev("()=>{S.scat='mdl';drawSetCat()}"); pg.wait_for_selector('#arGo', timeout=8000); 
            # V0.4.90 封存清單分圖片／影片兩半：兩邊不混、合起來一個不少；換邊勾選還在；改了勾選，算好的計畫作廢
            aw = lambda: ev("()=>[...document.querySelectorAll('[data-aw]')].map(x=>x.dataset.aw)"); ck = lambda: ev("()=>[...document.querySelectorAll('[data-aw]:checked')].map(x=>x.dataset.aw)")
            pg.click('[data-mk="vid"]'); vl = aw(); shot(pg, '10b_arch_vid.png'); pg.click('[data-mk="img"]'); il = aw(); al = [w['name'] for w in call('/api/mdl', tok=tok)['wfs'] if not w['hide']]
            assert vl and il and not set(vl) & set(il) and sorted(vl + il) == sorted(al) and WN in il and all('影片' not in n for n in il), (il, vl)
            pg.click('[data-mk="vid"]'); pg.click(f'[data-aw="{vl[0]}"]'); pg.click('[data-mk="img"]'); pg.click(f'[data-aw="{WN}"]'); assert '圖片 1 個、影片 1 個' in pg.inner_text('#arN') and '2 個' in pg.inner_text('#arGo')
            pg.click('#arGo'); pg.wait_for_selector('#arOk', timeout=8000); assert vl[0] in pg.inner_text('#arP') and WN in pg.inner_text('#arP'); shot(pg, '10c_arch_img.png')
            pg.click('[data-mk="vid"]'); assert ck() == [vl[0]] and not ev("()=>!!$('#arOk')"), '換邊：勾的還在、舊的計畫收掉'
            pg.click(f'[data-aw="{vl[0]}"]'); pg.click('[data-mk="img"]'); assert ck() == [WN] and '影片 0 個' in pg.inner_text('#arN')
            pg.click('#arGo'); pg.wait_for_selector('#arOk', timeout=8000); shot(pg, '11_arch.png')
            pg.click('#arOk'); pg.wait_for_selector(f'[data-ab="{WN}"]', timeout=20000); assert E._arch()[WN]['hide']
            ev("()=>{CUR='gen';tabs();show()}"); pg.wait_for_timeout(1200); assert not ev("n=>GWFS.some(w=>w.name===n)", WN), '封存的主頁看不到'
            ev("()=>dspSet()"); pg.wait_for_timeout(500); ev("()=>{S.scat='mdl';drawSetCat()}"); pg.wait_for_selector(f'[data-ab="{WN}"]', timeout=8000); pg.click(f'[data-ab="{WN}"]'); pg.click('#abOk'); pg.wait_for_timeout(1500); assert WN not in E._arch(), E._arch()
            ev("()=>{CUR='gpu';tabs();show()}"); pg.wait_for_selector('[data-mclr=""]', timeout=8000); pg.click('[data-mclr=""]')
            for _ in range(80):
                if E.mem_last.get(''): break
                pg.wait_for_timeout(250)
            assert E.mem_last.get(''), '🧹 要真的清'; pg.wait_for_timeout(1500); shot(pg, '12_gpu.png')
            # V0.4.89 ⬇ 排了工作才發現缺模型：主頁「製作中」當場出卡片（倒數 → 先不要 → 下載 → 進度 → 抓完自己做完）；「用哪台算」選 4080 時開始前那張卡看的是 4080；🗑 模型頁兩台各一顆刪除
            import importlib.util, threading
            from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
            m2 = pathlib.Path(tempfile.mkdtemp()); h2 = pathlib.Path(tempfile.mkdtemp()); FD = ('vae', 'diffusion_models'); wd = E.data / 'workflows'
            for x in FD: (m2 / x).mkdir(); (h2 / x).mkdir()
            for r_ in (m2, h2): (r_ / 'vae' / 'have_v.safetensors').write_bytes(b'0' * 500)
            (h2 / 'diffusion_models' / 'only_4080.safetensors').write_bytes(b'0' * 700)
            I = json.load(open(KIT / 'tools' / 'testdata' / 'object_info.json', encoding='utf-8')); NC = ('UNETLoader', 'VAELoader', 'VAEDecode', 'SaveImage')
            for c_ in NC: F.STATE['info'][c_] = I[c_]
            for n_, u_ in (('缺測a', 'need_a.safetensors'), ('缺測h', 'need_h.safetensors')):
                (wd / f'{n_}.json').write_text(json.dumps({'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': u_, 'weight_dtype': 'default'}}, '2': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'have_v.safetensors'}},
                    '3': {'class_type': 'VAEDecode', 'inputs': {'samples': ['1', 0], 'vae': ['2', 0]}}, '4': {'class_type': 'SaveImage', 'inputs': {'images': ['3', 0], 'filename_prefix': 'x'}}}), encoding='utf-8')
            blob = os.urandom(200000); hits = []; slow = {'on': False}
            class FH(BaseHTTPRequestHandler):
                def log_message(self, *a_): pass
                def do_GET(self):
                    hits.append(self.path); self.send_response(200); self.send_header('Content-Length', str(len(blob))); self.end_headers()
                    for k_ in range(0, len(blob), 20000):
                        while slow['on']: time.sleep(0.05)
                        try: self.wfile.write(blob[k_:k_ + 20000]); self.wfile.flush()
                        except OSError: return
            fsrv = ThreadingHTTPServer(('127.0.0.1', 0), FH); fsrv.daemon_threads = True; threading.Thread(target=fsrv.serve_forever, daemon=True).start()
            sp_ = importlib.util.spec_from_file_location('fake_comfy_ui9', KIT / 'tools' / 'fake_comfy.py'); F3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(F3)
            p3 = port + 9; s3 = F3.serve(p3); F3.STATE['info'] = {c_: I[c_] for c_ in NC}; F3.STATE['mdirs'] = {x: str(h2 / x) for x in FD}; H3 = f'http://127.0.0.1:{p3}'
            E.cfg.set('model_src_x', {'need_a.safetensors': ['diffusion_models', f'http://127.0.0.1:{fsrv.server_address[1]}/need_a.safetensors', len(blob)], 'need_h.safetensors': ['diffusion_models', 'https://example.invalid/need_h.safetensors', 4000]})
            E.cfg.set('helpers', [{'url': H3, 'name': '幫手', 'gpu': 'NVIDIA GeForce RTX 4080 Laptop GPU'}]); E.__dict__.pop('_hstat', None); E.__dict__.pop('_hcan', None); E.cfg.set('arch', {})
            F.STATE['folders'] = {x: [[str(m2 / x)], []] for x in FD}; F.STATE['mdirs'] = {x: str(m2 / x) for x in FD}; E.comfy_info.clear(); E.info_fresh.clear(); E.wf_cache.clear(); E.NEED_WAIT = 6
            ev("()=>{LS.set('gkind','img');LS.set('glane:img','local');LS.set('gwf','缺測a');LS.set('gprompt','x');LS.set('tab','gen')}"); pg.reload(); pg.wait_for_selector('#gkind .gkb', timeout=15000); pg.wait_for_timeout(1500)
            pg.select_option('#gw', '缺測a'); pg.wait_for_selector('#glane', timeout=8000); pg.select_option('#glane', 'local'); pg.wait_for_selector('#gmdl', timeout=8000); t = pg.inner_text('#gmod')
            assert '還缺 1 個模型' in t and 'need_a.safetensors' in t and '不按也可以' in t, ('開始前那張卡（這台）', t)
            n0 = top(); pg.fill('#gp', 'x'); pg.click('#ggo'); pg.wait_for_selector('#gneed .gnd[data-ns="count"]', timeout=10000); pg.wait_for_timeout(700); t = pg.inner_text('#gneed'); J = last(n0)
            assert J['wf'] == '缺測a' and J['lane'] == 'local' and '還缺 1 個模型' in t and '秒後自己下載' in t and 'need_a.safetensors' in t and '現在下載' in t and '先不要' in t and '缺測a' in t, ('按了開始：當場出下載鈕和倒數', t)
            assert '還缺 1 個模型' in pg.inner_text('#gj'); shot(pg, '13_need_count.png')
            pg.click('#gneed [data-op="hold"]'); pg.wait_for_selector('#gneed .gnd[data-ns="hold"]', timeout=8000); pg.wait_for_timeout(6500); t = pg.inner_text('#gneed')
            assert '還沒下載' in t and not hits and ev("()=>!!$('#gneed [data-op=\"go\"]')"), ('按了先不要：不會自己抓', t, hits)
            slow['on'] = True; pg.click('#gneed [data-op="go"]'); pg.wait_for_selector('#gneed .gnd[data-ns="dl"]', timeout=10000); pg.wait_for_timeout(2300); t = pg.inner_text('#gneed')
            assert '正在下載模型' in t and '%' in t and '停止下載' in t and '抓完會自己開始做' in t, ('下載中：有進度', t); shot(pg, '14_need_dl.png')
            slow['on'] = False; pg.wait_for_function("()=>!document.querySelector('#gneed .gnd')", timeout=30000)
            for _ in range(150):
                if E.db.one('SELECT state FROM gen_jobs WHERE id=?', (J['id'],))[0] == 'done': break
                pg.wait_for_timeout(200)
            assert E.db.one('SELECT state FROM gen_jobs WHERE id=?', (J['id'],))[0] == 'done' and hits == ['/need_a.safetensors'] and (m2 / 'diffusion_models' / 'need_a.safetensors').exists(), ('抓完自己做完；只抓一次', hits)
            # V0.4.91 生圖被暫停：旁邊直接有「繼續」，按了排隊的就接著做完
            E.bg_set_pause('gen', True, '測試'); n1 = top(); pg.fill('#gp', 'y'); pg.click('#ggo'); pg.wait_for_selector('#gresume', timeout=12000); J2 = last(n1); shot(pg, '14b_paused.png'); pg.wait_for_timeout(1500)
            st = lambda: E.db.one('SELECT state FROM gen_jobs WHERE id=?', (J2['id'],))[0]; assert st() == 'wait', st()
            pg.click('#gresume'); pg.wait_for_function("()=>!document.querySelector('#gresume')", timeout=10000); assert not E.bg_hold('gen')
            for _ in range(200):
                if st() == 'done': break
                pg.wait_for_timeout(200)
            assert st() == 'done', st()
            # 「用哪台算」選 4080：開始前那張卡看的是 4080 缺什麼、按鈕是叫 4080 下載
            pg.select_option('#gw', '缺測h'); pg.wait_for_timeout(600); pg.select_option('#glane', H3); pg.wait_for_selector('#gmdlh', timeout=10000); t = pg.inner_text('#gmod')
            assert '4080 還缺 1 個模型' in t and 'need_h.safetensors' in t and '叫 4080 現在下載' in t and '下載小程式還沒開' in t, ('開始前那張卡（4080）', t); shot(pg, '15_need_4080.png')
            pg.click('#gmdlh'); pg.wait_for_timeout(1500); DJ = E._hj().get(H3) or []; assert len(DJ) == 1 and DJ[0]['kind'] == 'download' and DJ[0]['files'][0]['name'] == 'need_h.safetensors' and '那台正在抓' in pg.inner_text('#gmod'), DJ
            E.helper_dl_stop(H3); pg.select_option('#glane', 'local'); pg.wait_for_timeout(400)
            # 🗑 模型頁：兩台都列；哪一台有，才有那一台的刪除鈕
            dlg = []; pg.on('dialog', lambda dg: dlg.append(dg.message)); E.cfg.set('dsp_machine', '3060')   # 真的那台設定裡寫的就是 3060
            ev("()=>dspSet()"); pg.wait_for_timeout(500); ev("()=>{S.scat='mdl';drawSetCat()}"); pg.wait_for_selector('[data-mdm]', timeout=10000)
            rows = lambda: {r_[0]: r_[1] for r_ in ev("()=>[...document.querySelectorAll('.mdlr')].map(r=>[r.querySelector('b').textContent,r.querySelector('.row:last-child').textContent.replace(/\\s+/g,' ').trim()])")}
            R = rows(); shot(pg, '16_mdl.png')
            assert R['need_a.safetensors'] == '🗑 刪 3060 的' and R['only_4080.safetensors'] == '🗑 刪 4080 的' and R['have_v.safetensors'] == '🗑 刪 3060 的🗑 刪 4080 的', ('哪一台有才有那一台的刪除鈕', R)
            assert '3060、4080 都列在這裡' in pg.inner_text('#sbody')
            pg.click('.mdlr:has-text("only_4080.safetensors") [data-mdm]'); pg.wait_for_function("()=>[...document.querySelectorAll('.mdlr')].some(r=>r.textContent.includes('only_4080')&&r.textContent.includes('排好要刪了'))", timeout=10000)
            assert E._hj()[H3][-1]['kind'] == 'delete' and E._hj()[H3][-1]['files'][0]['name'] == 'only_4080.safetensors' and '確定刪掉 4080 的「only_4080.safetensors」' in dlg[-1], (E._hj()[H3][-1], dlg[-1:])
            pg.click('.mdlr:has-text("need_a.safetensors") [data-mdm=""]'); pg.wait_for_function("()=>![...document.querySelectorAll('.mdlr')].some(r=>r.textContent.includes('need_a.safetensors'))", timeout=10000)
            assert not (m2 / 'diffusion_models' / 'need_a.safetensors').exists() and (m2 / 'vae' / 'have_v.safetensors').exists() and '缺測a' in dlg[-1] and '會自己重新下載' in dlg[-1] and '確定刪掉 3060 的' in dlg[-1], dlg[-1:]
            shot(pg, '17_mdl_after.png'); del E.NEED_WAIT; fsrv.shutdown(); s3.shutdown(); s3.server_close()
            # V0.5.01 🧱 瀑布流：直的橫的照原本的長寬、4K 不另外佔一格、張數照照片算；點下去看 4K 那張
            E.bg_set_pause('gen', True, '測試') if hasattr(E, 'bg_set_pause') else None; (E.data / 'outputs').mkdir(exist_ok=True); z = [(300, 450), (480, 270), (300, 400), (300, 300), (270, 480), (300, 450), (420, 300)]; b0 = 0
            def add(wf, w, h, col, chain='', state='done'):
                nm = f'outputs/wf_{time.time_ns()}.png'; (E.data / nm).write_bytes(F.png(w, h, col)); E.db.x('INSERT INTO gen_jobs(t,t1,wf,prompt,state,outs,out_w,out_h,batch,chain,run_s) VALUES(?,?,?,?,?,?,?,?,?,?,9)', (time.time(), time.time(), wf, '瀑布流', state, json.dumps([nm] if state == 'done' else []), w, h, b0, chain)); return E.db.one('SELECT MAX(id) FROM gen_jobs')[0], nm
            ids = [add('兩張圖合併（Qwen 2.1 省顯存）', w, h, (40 * i % 255, 90, 200 - 20 * i)) for i, (w, h) in enumerate(z)]; b0 = ids[0][0]; E.db.x(f'UPDATE gen_jobs SET batch=? WHERE id>=?', (b0, b0)); k4 = add(E.RTX_UP, 600, 900, (9, 200, 9), json.dumps({'kind': 'upfit', 'of': ids[0][0], 'i': 0})); add('兩張圖合併（Qwen 2.1 省顯存）', 9, 9, (1, 1, 1), state='wait')
            pm0 = E.__dict__.get('_pcm'); E._pcm = {'key': '3060', 'd': '3', 'c': '#ff8a3d'}; hu9 = E.cfg.get('helpers')[0]['url']; [E.db.x('UPDATE gen_jobs SET mach=? WHERE id=?', (m, ids[i][0])) for i, m in enumerate([hu9, hu9, 'local', 'local'])]   # V0.5.20 右下角標哪張顯卡
            ev("()=>{CUR='hist';tabs();show()}"); pg.wait_for_selector(f'details.hgrp[data-b="{b0}"] summary', timeout=10000); t = pg.inner_text(f'details.hgrp[data-b="{b0}"] summary'); assert '批量 8 張' in t and '✔ 7' in t and '⏳ 1' in t and '4K ✔ 1' in t, t
            pg.click(f'details.hgrp[data-b="{b0}"] summary .gT'); pg.wait_for_selector('.wfI', timeout=8000); pg.wait_for_timeout(900)
            r = ev("()=>[...document.querySelectorAll('.wfI')].map(e=>{const b=e.getBoundingClientRect();return [+e.dataset.k,+(b.height/b.width).toFixed(2)]}).sort((a,b)=>a[0]-b[0]).map(x=>x[1])"); assert len(r) == 7 and all(abs(x - h / w) < .03 for x, (w, h) in zip(r, z)), ('照原本長寬，不裁切', r)
            r = ev("()=>[...document.querySelectorAll('.wfI')].sort((a,b)=>a.dataset.k-b.dataset.k).map(e=>{const g=e.querySelector('.g'),k=e.querySelector('.k'),b=g&&g.getBoundingClientRect(),c=k&&k.getBoundingClientRect(),w=e.getBoundingClientRect();return g?[g.textContent,getComputedStyle(g).backgroundColor,w.right-b.right<8&&w.bottom-b.bottom<8,!c||c.right<=b.left]:null})"); O3, P4 = ['3', 'rgb(255, 138, 61)', True, True], ['4', 'rgb(180, 140, 255)', True, True]; assert r == [P4, P4, O3, O3, None, None, None], ('右下角 3 橘 4 紫，不知道的不標', r); t = pg.inner_text(f'details.hgrp[data-b="{b0}"] .gcntg'); assert re.sub(r'\s', '', t) == '（32張、42張）', t; E.__dict__.pop('_pcm', None); pm0 and setattr(E, '_pcm', pm0)
            shot(pg, '18_waterfall.png', False); pg.click('.wfI[data-k="0"]'); pg.wait_for_timeout(500); assert ev("()=>OVCUR&&OVCUR.dataset.big") == k4[1], '點下去看 4K 那張'; ev("()=>history.back()"); pg.wait_for_timeout(400)
            ev("()=>{const m=document.querySelector('.mg [data-wf=\"+\"]');m.click()}"); pg.wait_for_timeout(300); assert ev("()=>document.querySelectorAll('.wfB>div').length") == 3; ev("()=>document.querySelector('.mg [data-wf=\"mg\"]').click()"); pg.wait_for_selector('.mgGrid'); ev("()=>document.querySelector('.mg [data-m=\"wf\"]').click()"); pg.wait_for_selector('.wfB')
            # 🖥 手機開 4080
            # V0.5.03 📁 共用資料夾分頁、歷史裡的骨架
            ev("()=>{CUR='sh';LS.set('tab','sh');SH.p='';tabs();show()}"); pg.wait_for_selector('#v .shf', timeout=8000); shot(pg, '18_shared.png', False); pg.click('#v [data-shp="人物"].shf'); pg.wait_for_selector('#v .shi'); pg.set_input_files('#shF', files=[{'name': f'多張{i}.png', 'mimeType': 'image/png', 'buffer': F.png(rgb=(50, i, 3))} for i in (1, 2)]); pg.wait_for_function("()=>document.querySelectorAll('#v .shi').length===3", timeout=9000)
            # V0.5.04 重複的跳過、整包資料夾照原本的資料夾放、找重複
            pg.set_input_files('#shF', files=[{'name': '多張1.png', 'mimeType': 'image/png', 'buffer': F.png(rgb=(50, 1, 3))}, {'name': '改名.png', 'mimeType': 'image/png', 'buffer': F.png(rgb=(50, 2, 3))}]); pg.wait_for_function("()=>/跳過 2 張/.test($('#toast').textContent)", timeout=9000); assert ev("()=>document.querySelectorAll('#v .shi').length") == 3
            fd = pathlib.Path(tempfile.mkdtemp()) / '旅行'; (fd / '海邊').mkdir(parents=True); (fd / 'a.png').write_bytes(F.png(rgb=(60, 1, 1))); (fd / '海邊' / 'b.png').write_bytes(F.png(rgb=(60, 2, 1))); (fd / '說明.txt').write_text('x')
            ev("()=>{const i=$('#shF');i.webkitdirectory=true;i.dataset.any='1'}"); pg.set_input_files('#shF', str(fd)); pg.wait_for_function("()=>/傳好 2 張/.test($('#toast').textContent)", timeout=9000); assert (E.data / 'shared/人物/旅行/a.png').is_file() and (E.data / 'shared/人物/旅行/海邊/b.png').is_file()
            shutil.copy(E.data / 'shared/人物/旅行/a.png', E.data / 'shared/風景/重複.png'); pg.click('#shDp'); pg.wait_for_selector('[data-dd="1"]', timeout=8000); shot(pg, '18e_dups.png', False); pg.click('[data-dd="1"]'); pg.wait_for_timeout(700); assert not (E.data / 'shared/風景/重複.png').exists() and (E.data / 'shared/人物/旅行/a.png').is_file()
            pg.wait_for_selector('#v .shi'); pg.click('#v .shi'); pg.wait_for_selector('#svOv'); shot(pg, '18b_view.png', False); pg.click('#svOv [data-sv="x"]'); pg.click('#shSel'); pg.click('#v .shi'); pg.wait_for_timeout(2600); assert ev("()=>SH.sel&&SH.sel.size") == 1, '定時重新整理不能清掉選取'; pg.click('[data-shb="mv"]'); pg.wait_for_selector('#pkOv [data-to="風景"]'); pg.click('#pkOv [data-to="風景"]'); pg.wait_for_function("()=>document.querySelectorAll('#v .shi').length===2", timeout=8000); shot(pg, '18c_folder.png', False)
            pg.click('#shSel'); pg.click('#v .shi'); pg.click('[data-shb="del"]'); pg.wait_for_function("()=>document.querySelectorAll('#v .shi').length===1", timeout=8000); pg.click('#shTr'); pg.wait_for_selector('[data-shr]'); pg.click('[data-shr]'); pg.wait_for_function("()=>document.querySelectorAll('[data-shr]').length===1", timeout=8000); pg.click('#shBk'); pg.wait_for_function("()=>document.querySelectorAll('#v .shi').length===2", timeout=8000)
            # V0.5.04 共用資料夾：瀑布流（照原本比例、不留大洞、順序不變）、長按往下拉一路選、拉回來會少選、到底自己捲
            for i in range(40): S5.add(S5.ensure('風景/很多'), f'{i:03}', F.png(w=60, h=30 + (i * 37) % 90, rgb=(i * 6, 90, 200 - i * 4)))
            ev("()=>{LS.set('shsort','name');shGo('風景/很多')}"); pg.wait_for_function("()=>document.querySelectorAll('#v .shi').length===40", timeout=8000); pg.wait_for_timeout(900)
            w = ev("()=>{const E=[...document.querySelectorAll('#v .shi')].map(e=>e.getBoundingClientRect()),C=new Set(E.map(r=>Math.round(r.left)));let gap=0,ov=0;for(const x of C){const L=E.filter(r=>Math.round(r.left)===x);for(let i=1;i<L.length;i++){const g=L[i].top-L[i-1].bottom;gap=Math.max(gap,g);if(g<0)ov++}}return {n:C.size,gap,ov,hs:new Set(E.map(r=>Math.round(r.height))).size,mono:E.every((r,i)=>!i||r.top>=E[i-1].top-1)}}"); assert w['n'] >= 3 and w['hs'] > 5 and not w['ov'] and w['gap'] < 16 and w['mono'], w
            shot(pg, '18f_masonry.png', False); cd = pg.context.new_cdp_session(pg); bx = ev("()=>[1,5].map(i=>{const r=document.querySelectorAll('#v .shi')[i].getBoundingClientRect();return [r.left+r.width/2,r.top+20]})")
            tc = lambda t, p=None: cd.send('Input.dispatchTouchEvent', {'type': t, 'touchPoints': [{'x': p[0], 'y': p[1]}] if p else []}); sl = lambda: ev("()=>[...SH.sel||[]].length")
            tc('touchStart', bx[0]); pg.wait_for_timeout(500); assert sl() == 1, '長按：選到第一張'; tc('touchMove', [bx[1][0], bx[1][1] - 30]); tc('touchMove', bx[1]); pg.wait_for_timeout(100); assert sl() == 5, sl(); shot(pg, '18g_drag.png', False); tc('touchMove', bx[0]); pg.wait_for_timeout(100); assert sl() == 1, '拉回來'
            y0 = ev("()=>scrollY"); tc('touchMove', [bx[0][0], 900]); pg.wait_for_timeout(1500); assert ev("()=>scrollY") > y0 + 50 and sl() > 12, (sl(), ev("()=>scrollY")); tc('touchEnd'); pg.wait_for_timeout(600); n = sl(); assert not pg.locator('#svOv').count() and f'{n} 張' in pg.inner_text('.shb'), '放開：選的還在、不會打開大圖'
            ev("()=>scrollTo(0,0)"); pg.wait_for_timeout(200); y = ev("()=>{const r=document.querySelectorAll('#v .shi')[1].getBoundingClientRect();return [r.left+r.width/2,r.top+20]}"); tc('touchStart', y); pg.wait_for_timeout(60); tc('touchEnd'); pg.wait_for_timeout(300); assert sl() == n - 1, '點一下：取消那一張'; ev("()=>{LS.set('shsort','new');SH.sel=null}")
            ev("()=>{CUR='hist';LS.set('tab','hist');tabs();show()}"); pg.wait_for_selector('#hl .job', timeout=9000); pg.wait_for_timeout(500); assert ev("()=>!!document.querySelector('#hl [data-pz=hist]')"), '歷史看得到骨架'
            assert ev("()=>[...document.querySelectorAll('#hl .job > .row > b')].some(b=>/#[0-9]+（(這台|幫手|[0-9]{3,4})）/.test(b.textContent))"), '歷史工作編號後面要寫實際顯卡'
            on = ev("()=>{const j=HJ.find(x=>(x.outs||[]).some(o=>/png$/.test(o)));return j.outs.find(o=>/png$/.test(o))}"); ev("o=>{LS.set('shkeep','風景');shKeep([o])}", on); pg.wait_for_selector('#shkB', timeout=6000); assert '存到「風景」' in pg.inner_text('#shkB'); k0 = len(E.shelf()._pics(E.shelf().path('風景'))); assert k0 >= 3
            ev("()=>{const e=document.querySelector('#hl [data-pz=hist]'),g=e.closest('details');for(let x=g;x;x=x.parentElement&&x.parentElement.closest('details'))x.open=true;e.scrollIntoView({block:'center'})}"); pg.wait_for_timeout(500); shot(pg, '18d_hist.png', False)
            E._hseen = {'t': time.time() + 90, 'ver': '0.5.01', 'host': 'x', 'au': '0', 'cu': '0', 'nw': 'abc123'}; E.cfg.set('helpers', [{'url': 'http://127.0.0.1:9', 'name': '4080'}]); E.__dict__.pop('_hstat', None); pl0 = E._helper_poll; E._helper_poll = lambda u: {'online': False, 'err': '沒開'}; ev("()=>{CUR='gpu';tabs();show()}"); pg.wait_for_selector('[data-hctl="open"]', timeout=60000); shot(pg, '19_open4080.png', False)
            pg.click('[data-hctl="open"]'); pg.wait_for_timeout(800); assert '已送出' in pg.inner_text('#toast') or '收到' in pg.inner_text('#toast') or '打開' in pg.inner_text('#toast'); assert E.hwork_take(E.helper_key(), '0.5.01', '', 'x', 1) == {'kind': 'ctl', 'op': 'open'}
            E._helper_poll = pl0; E.__dict__.pop('_hstat', None)
            # V0.5.09 🖥 從 3060 電腦選工作流：我的最愛可以勾好幾個；實驗區點一個就用
            import wfkit; hd = pathlib.Path(tempfile.mkdtemp()); (hd / 'Downloads').mkdir(); (hd / 'Desktop').mkdir(); wfkit._shell = lambda g, n: hd / n; w9 = (KIT / 'app' / 'wf_merge_flux3.json').read_bytes()
            for n in ('甲電腦.json', '乙電腦.json'): (hd / 'Downloads' / n).write_bytes(w9)
            F.STATE['userdata'] = {'workflows/丙存的.json': w9}; ev("()=>{CUR='gen';LS.set('tab','gen');tabs();show()}"); pg.wait_for_selector('[data-fv="1"]', timeout=9000); pg.wait_for_timeout(800); pg.click('[data-fv="1"]'); pg.wait_for_selector('#favP', timeout=8000); pg.click('#favP'); pg.wait_for_selector('[data-pc]', timeout=8000); assert pg.locator('[data-pc]').count() == 3; shot(pg, '19i_pc.png', False)
            pg.fill('#pcQ', '電腦'); assert pg.locator('[data-pc]').count() == 2; pg.locator('[data-pc]').nth(0).check(); pg.locator('[data-pc]').nth(1).check(); assert '2 個' in pg.inner_text('#pcG'); pg.click('#pcG'); pg.wait_for_selector('#fvG', timeout=9000); assert '找到 2 個' in pg.inner_text('#pkOv'); pg.click('#pkOv [data-kx]')
            ev("()=>{S.scat='lab';LS.set('scat','lab');CUR='set';LS.set('tab','set');tabs();show()}"); pg.wait_for_selector('#wlPc', timeout=8000); shot(pg, '19j_lab.png', False); pg.click('#wlPc'); pg.wait_for_selector('[data-pi]', timeout=8000); pg.locator('[data-pi]', has_text='丙存的').click(); pg.wait_for_function("()=>/丙存的/.test($('#wlR').textContent)", timeout=9000)
            ev("()=>{S.scat='mdl';LS.set('scat','mdl');CUR='set';LS.set('tab','set');tabs();show()}"); pg.wait_for_selector('#mcG', timeout=9000); assert '自己加的模型' in pg.inner_text('#sbody') and '還沒有自己加的模型' in pg.inner_text('#sbody'); shot(pg, '19m_custom.png', False)
            ev("()=>{CUR='hist';LS.set('tab','hist');tabs();show()}"); pg.wait_for_selector('#hl .job', state='attached', timeout=9000); pg.wait_for_timeout(500)
            # V0.5.10 🔧 歷史失敗那張卡：直接看哪台缺、貼位置、叫 4080 去拿
            w0 = '兩張圖合併（Qwen 2.1 省顯存）'; E.db.x("INSERT INTO gen_jobs(t,t1,wf,prompt,img,imgs,params,state,msg) VALUES(?,?,?,?,?,?,'{}','fail',?)", (time.time(), time.time(), w0, '缺模型測', person, json.dumps([person, cloth]), E.emsg('幫手那台還缺模型：a.safetensors')))
            ev("()=>hLoad(true)"); pg.wait_for_selector('#hl [data-g="fixm"]', state='attached', timeout=9000); ev("()=>{const b=document.querySelector('#hl [data-g=fixm]');for(let x=b.closest('details');x;x=x.parentElement&&x.parentElement.closest('details'))x.open=true;b.scrollIntoView({block:'center'});b.click()}"); pg.wait_for_selector('#fx4', timeout=9000); assert '沒有' in pg.inner_text('#fxB') and 'qwen_image_2.1_turbo' in pg.inner_text('#fxB'); shot(pg, '19k_fix.png', False)
            md9 = pathlib.Path(tempfile.mkdtemp()) / 'mm'; md9.mkdir(); (md9 / 'qwen_image_2.1_turbo_int8_convrot.safetensors').write_bytes(b'1' * 9); n9 = pg.inner_text('#fxB').count('3060：✖'); pg.fill('#fxD', str(md9)); pg.click('#fxDG'); pg.wait_for_function("n=>($('#fxB').textContent.match(/3060：✖/g)||[]).length===n", arg=n9 - 1, timeout=9000); n0 = top(); pg.click('#fx4'); r = next((z for _ in range(40) if (z := last(n0)) or pg.wait_for_timeout(200)), None); assert r['lane'] == E.cfg.get('helpers')[0]['url'], tuple(r); E.gen_cancel(r['id'])
            # V0.5.08 ℹ 詳細資料：平常只有照片，按了才出來；再按看每個節點
            ev("()=>{const j=HJ.concat(GJ).find(x=>x.state==='done'&&/合併/.test(x.wf)&&(x.outs||[]).some(o=>/png$/.test(o))),i=document.createElement('img');i.dataset.big=j.outs.find(o=>/png$/.test(o));i.dataset.id=j.id;i.dataset.i=0;ovOpen(i)}"); pg.wait_for_selector('#ovinf', state='visible', timeout=6000); assert not pg.locator('#ginB').count(); shot(pg, '19f_photo.png', False)
            pg.click('#ovinf'); pg.wait_for_selector('#ginB', timeout=9000); t = pg.inner_text('#ginB'); assert '尺寸' in t and '主模型' in t and '步數' in t and '提示詞' in t, t; shot(pg, '19g_info.png', False); pg.click('#ginN'); pg.wait_for_selector('#wgOv svg', timeout=9000); shot(pg, '19h_nodes.png', False); pg.click('#wgX'); pg.click('#pkOv [data-kx]'); ev("()=>{$('#ov').style.display='none'}")
            # V0.5.08 4080 跟 3060 拿模型：公司擱置 → 放行選速度 → 抓完通知；設定；一鍵清理
            hu = 'http://127.0.0.1:9'; E._hj().clear(); E.need.clear(); E.cfg.set('h_src_only', True); E.cfg.set('corp_wifi', ['Office-5G']); wn = ev("()=>GWFS.find(w=>w.fav).name")
            E._hseen = {'t': time.time() + 900, 'ver': '0.5.08', 'host': 'x', 'ip': '10.1.1.1', 'nw': 'abc', 'nn': 'wifi:Office-5G'}; nw = lambda: E.hwork_take(E.helper_key(), '0.5.08', '', 'x', 1, '', '', '10.1.1.1', 'abc', 'wifi:Office-5G')
            r = E.helper_dl(hu, [{'url': 'cr://model', 'folder': 'vae', 'name': 'big.safetensors', 'size': 14 * 10**9}], wf=wn); ev("()=>{CUR='gen';tabs();show()}"); pg.wait_for_selector('#ghj [data-hjs="away"]', timeout=9000); t = pg.inner_text('#ghj'); assert 'Office-5G' in t and '3 GB' in t and '擱置' in t, t
            ev("()=>$('#ghj').scrollIntoView({block:'center'})"); shot(pg, '19_away.png', False); pg.click('#ghj [data-hg]'); pg.wait_for_selector('[data-rt="1"]'); shot(pg, '19b_rate.png', False); pg.click('[data-rt="1"]'); pg.wait_for_function("()=>/每秒 1 MB/.test($('#ghj').textContent)", timeout=8000); J = nw(); assert J['rate'] == 1, J
            E.hwork_report(E.helper_key(), J['id'], {'pct': 30, 'now': 'big　4 GB'}); pg.wait_for_function("()=>/30%/.test($('#ghj').textContent)", timeout=9000); E.hwork_report(E.helper_key(), J['id'], {'state': 'done', 'done': 1}); pg.wait_for_selector('#ghj [data-hu]', timeout=9000); shot(pg, '19c_done.png', False); pg.click('#ghj [data-hu]'); pg.wait_for_timeout(500); assert ev("()=>$('#gw').value") == wn and not pg.locator('#ghj .gfin').count(), (wn, ev("()=>[$('#gw').value,$('#ghj').textContent,LS.get('gfav'),GKIND,GWFS.length]"))
            ev("()=>{CUR='gpu';tabs();show()}"); pg.wait_for_selector('#sGb', timeout=9000); assert 'Office-5G' in pg.inner_text('#gpuCards') and pg.is_checked('#sOnly'); shot(pg, '19d_gpu.png'); pg.fill('#sWf', '公司二樓'); pg.click('#sWfG'); pg.wait_for_selector('[data-wfx="公司二樓"]', timeout=8000); pg.click('[data-wfx="公司二樓"]'); pg.wait_for_timeout(900); assert E.cfg.get('corp_wifi') == ['Office-5G']
            E.mdl_all = lambda: {'files': [{'name': f'm{i}.safetensors', 'kind': 'vae', 'path': '', 'size': (i + 1) * 10**9, 't': 0, 'used': [], 'on': ['', hu], 'pend': [], 'known': False} for i in range(4)], 'hs': [{'id': hu, 'online': True}], 'ms': [{'id': '', 'name': '3060'}, {'id': hu, 'name': '4080'}], 'lok': True}; ml0 = E.mdl_local; E.mdl_local = lambda n, f='': 'x' if n != 'm3.safetensors' else None
            pg.click(f'#gpuCards button[data-u="{hu}"][onclick]'); pg.wait_for_selector('#clG', timeout=8000); assert ev("()=>document.querySelectorAll('[data-cf]:checked').length") == 3; shot(pg, '19e_clean.png', False); pg.click('#clG'); pg.wait_for_timeout(900); assert len(E._hj()[hu][-1]['files']) == 3 and E._hj()[hu][-1]['kind'] == 'delete'; E.__dict__.pop('mdl_all'); E.__dict__.pop('mdl_local')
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
