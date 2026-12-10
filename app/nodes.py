"""🧩 手機一鍵裝 ComfyUI 節點（V0.3.98）：下載 → 解壓到 custom_nodes → 裝需要的套件 → 重開 ComfyUI → 確認節點出現。

- 下載用 GitHub 的 zip（不用電腦有 git）
- 套件用 ComfyUI 自己的 python（從學到的啟動指令拿）：python -m pip install -r requirements.txt
- 原本已經有同名資料夾：先改名備份成 <名字>.bak_<時間>，裝壞了可以退回
- 全部在背景跑，手機看進度
"""
import io, json, os, re, shutil, subprocess, threading, time, zipfile
from pathlib import Path

CATALOG = [
    {'id': 'promptchain', 'name': '🦴 PromptChain 3D Poser（3D 人偶擺姿勢）', 'repo': 'mobcat40/ComfyUI-PromptChain', 'classes': ['PromptChain_PoseStudio'],
     'note': '在 ComfyUI 畫面上擺 3D 人偶、手指一根根調，輸出骨架／深度控制圖。作者說還是測試版'},
    {'id': 'cnaux', 'name': '🦴 ControlNet 前處理（DWPose 抓骨架）', 'repo': 'Fannovel16/comfyui_controlnet_aux', 'classes': ['DWPreprocessor'],
     'note': '從照片抓出人物骨架（調姿勢的「偵測原圖姿勢」要用）、深度圖、線稿…'},
    {'id': 'dockr', 'name': '🦴 OpenPose Editor（DocKr，DWPose 可手調）', 'repo': 'DocWorkBox/ComfyUI-OpenPose-Editor-DocKr', 'classes': ['Nui.OpenPoseEditor'],
     'note': '在 ComfyUI 畫面上拖骨架關節（可以疊原圖、抓 DWPose 後再手調），你之前用的「QWEN 2511 手動姿勢控制」流程就是這個。要配「ControlNet 前處理」一起裝'},
]
_S = {'job': None, 'log': [], 'busy': False}


def _w(E, m):
    _S['log'].append({'t': time.time(), 'm': m}); del _S['log'][:-60]
    try: E.log.w('節點：' + m)
    except Exception: pass


def comfy_paths(E):
    """(custom_nodes 資料夾, ComfyUI 的 python)：從 ComfyUI 回報的啟動參數＋學到的啟動指令推出來."""
    st = E.comfy_status(cached=True) or {}
    argv = (((st.get('stats') or {}).get('system') or {}).get('argv')) or []
    cmd = (E.cfg.get('comfy_cmd') or {}) if isinstance(E.cfg.get('comfy_cmd'), dict) else {}
    cl = str(cmd.get('cmd') or '')
    base = ''
    for i, a in enumerate(argv):
        if a == '--base-directory' and i + 1 < len(argv): base = argv[i + 1]
        elif a.startswith('--base-directory='): base = a.split('=', 1)[1]
    if not base:
        m = re.search(r'--base-directory[ =]"?([^"]+?)"?(?:\s+--|\s*$)', cl)
        if m: base = m.group(1)
    main_dir = ''
    m = re.search(r'"([^"]*main\.py)"', cl) or re.search(r'(\S*main\.py)', cl)
    if m: main_dir = os.path.dirname(m.group(1))
    if not main_dir and argv and str(argv[0]).endswith('main.py'): main_dir = os.path.dirname(argv[0])
    cn = Path(base) / 'custom_nodes' if base else (Path(main_dir) / 'custom_nodes' if main_dir else None)
    py = ''
    m = re.match(r'\s*"([^"]+?python(?:w)?\.exe)"', cl, re.I) or re.match(r'\s*(\S+?python(?:w)?(?:\.exe)?)\s', cl, re.I)
    if m: py = m.group(1)
    return cn, py


def installed(E, ids=None):
    """哪些節點已經能用（問 ComfyUI 有沒有這個節點類別）."""
    out = {}
    url = (E.comfy_status(cached=True) or {}).get('url')
    for it in CATALOG:
        if ids and it['id'] not in ids: continue
        ok = None
        if url:
            try:
                import comfy
                ok = all(comfy.Comfy(url).object_info(c) for c in it['classes'])
            except Exception: ok = None
        out[it['id']] = ok
    return out


def _download(repo):
    import cloudupd
    for br in ('main', 'master'):
        try:
            with cloudupd._open(f'https://codeload.github.com/{repo}/zip/refs/heads/{br}', timeout=120) as r: return r.read(), br
        except Exception as ex: last = ex
    raise RuntimeError(f'下載不到 {repo}：{last}')


def install(E, nid, repo=None, done_cb=None):
    """背景安裝；nid 是 CATALOG 的 id，或 'custom'＋repo（owner/name）."""
    if _S['busy']: return {'ok': False, 'message': '正在裝別的節點，等它好'}
    it = next((x for x in CATALOG if x['id'] == nid), None)
    if it is None:
        m = re.search(r'github\.com/([\w.-]+/[\w.-]+?)(?:\.git)?/?$', str(repo or '').strip()) or re.fullmatch(r'([\w.-]+/[\w.-]+)', str(repo or '').strip())
        if not m: return {'ok': False, 'message': '要 GitHub 網址（https://github.com/作者/專案）'}
        it = {'id': 'custom', 'name': m.group(1), 'repo': m.group(1), 'classes': []}
    cn, py = comfy_paths(E)
    if not cn: return {'ok': False, 'message': '還不知道 ComfyUI 裝在哪：ComfyUI 要開著、連得上（ComfyRemote 會自己學），再按一次'}
    _S['busy'] = True; _S['log'] = []; _S['job'] = {'id': it['id'], 'name': it['name'], 'step': '開始', 't0': time.time(), 'ok': None}

    def go():
        J = _S['job']
        try:
            J['step'] = '下載'; _w(E, f'下載 {it["repo"]}…')
            data, br = _download(it['repo'])
            z = zipfile.ZipFile(io.BytesIO(data)); top = z.namelist()[0].split('/')[0]
            name = it['repo'].split('/')[1]; dst = Path(cn) / name; cn.mkdir(parents=True, exist_ok=True)
            J['step'] = '解壓'
            if dst.exists():
                bak = dst.with_name(f'{name}.bak_{time.strftime("%Y%m%d_%H%M%S")}'); dst.rename(bak); _w(E, f'原本的先備份成 {bak.name}')
            tmp = Path(cn) / f'.{name}.tmp'
            if tmp.exists(): shutil.rmtree(tmp, ignore_errors=True)
            z.extractall(tmp); (tmp / top).rename(dst); shutil.rmtree(tmp, ignore_errors=True)
            _w(E, f'放好了：{dst}')
            req = dst / 'requirements.txt'
            if req.is_file():
                J['step'] = '裝套件'
                if not py or not os.path.isfile(py): _w(E, '⚠ 不知道 ComfyUI 的 python 在哪（還沒學到啟動指令），套件先跳過；可能要在 ComfyUI 裡補裝')
                else:
                    _w(E, '安裝需要的套件（可能要幾分鐘）…')
                    r = subprocess.run([py, '-m', 'pip', 'install', '-r', str(req), '--disable-pip-version-check'], capture_output=True, text=True, timeout=1800, cwd=str(dst), creationflags=0x08000000 if os.name == 'nt' else 0)
                    if r.returncode != 0: _w(E, '⚠ 套件裝的時候有錯誤：' + (r.stderr.strip().splitlines() or [''])[-1][:200])
                    else: _w(E, '套件裝好了')
            inst = dst / 'install.py'
            if inst.is_file() and py and os.path.isfile(py):
                J['step'] = '跑安裝程式'
                try: subprocess.run([py, str(inst)], capture_output=True, text=True, timeout=1200, cwd=str(dst), creationflags=0x08000000 if os.name == 'nt' else 0)
                except Exception as ex: _w(E, f'⚠ install.py：{ex}')
            J['step'] = '重開 ComfyUI'; _w(E, '重開 ComfyUI 讓它讀新節點…')
            r = E.comfy_restart('裝節點：' + it['name'])
            if not r.get('ok'): _w(E, '⚠ ' + r.get('message', '重開不了，請自己重開 ComfyUI'))
            J['step'] = '等 ComfyUI 起來'; t_end = time.time() + 600
            time.sleep(20)
            while time.time() < t_end:
                st = E.comfy_status(force=True)
                if st and st.get('ok'): break
                time.sleep(5)
            J['step'] = '確認'
            if it['classes']:
                ok = installed(E, [it['id']]).get(it['id'])
                J['ok'] = bool(ok); _w(E, '✔ 裝好了，可以用了' if ok else '✖ ComfyUI 重開後找不到這個節點：可能套件沒裝好，看 ComfyUI 的訊息')
            else: J['ok'] = True; _w(E, '✔ 裝好、ComfyUI 重開了')
        except Exception as ex:
            J['ok'] = False; _w(E, f'✖ 失敗：{ex}')
        finally:
            J['step'] = '完成' if J.get('ok') else '失敗'; J['t1'] = time.time(); _S['busy'] = False
            if done_cb:
                try: done_cb(J)
                except Exception: pass
    threading.Thread(target=go, name='NodeInstall', daemon=True).start()
    return {'ok': True, 'message': f'開始裝「{it["name"]}」：下載 → 安裝 → 重開 ComfyUI → 確認，全部自動（幾分鐘）'}


def info(E):
    return {'ok': True, 'catalog': CATALOG, 'job': _S['job'], 'log': _S['log'][-30:], 'busy': _S['busy']}
