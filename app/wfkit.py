"""V0.5.06 📤 輸出工作流、📥 一次匯入整包 ZIP. 沒有 Qt.

輸出：把「真的會送去跑的那一份」（畫質、步數、LoRA、提示詞都套好）排成 ComfyUI 一般格式（看得到、可以再改），
連同「先看我.txt」「下載模型.bat」壓成一個 ZIP，檔名帶日期，放在程式資料夾的 Document；不會自動刪。
裡面不放照片、電腦路徑、帳號、金鑰。
"""
import hashlib
import io
import json
import os
import random
import re
import time
import urllib.parse
import zipfile
from pathlib import Path

import comfy

TITLE = {'LoadImage': '照片', 'LoadVideo': '影片', 'VHS_LoadVideo': '影片', 'LoadAudio': '聲音', 'UNETLoader': '主模型', 'UnetLoaderGGUF': '主模型', 'CheckpointLoaderSimple': '主模型', 'CLIPLoader': '文字模型',
         'DualCLIPLoader': '文字模型', 'TripleCLIPLoader': '文字模型', 'VAELoader': 'VAE', 'LoraLoaderModelOnly': 'LoRA', 'LoraLoader': 'LoRA', 'KSampler': '開始算', 'KSamplerAdvanced': '開始算',
         'SamplerCustomAdvanced': '開始算', 'SamplerCustom': '開始算', 'VAEDecode': '轉回圖片', 'VAEDecodeTiled': '轉回圖片', 'VAEEncode': '照片轉進模型', 'SaveImage': '成品', 'SaveVideo': '成品', 'VHS_VideoCombine': '成品',
         'RandomNoise': '種子', 'KSamplerSelect': '取樣器', 'BasicScheduler': '步數', 'ManualSigmas': '步數（不要改）', 'CFGGuider': 'CFG', 'ImageScaleToMaxDimension': '縮到長邊幾像素', 'ImageScaleToTotalPixels': '縮到幾百萬像素',
         'CLIPTextEncode': '提示詞', 'ModelSamplingAuraFlow': '模型調整', 'QwenImage21Cache': '快取'}
ADULT = re.compile(r'nsfw|snofs|porn|hentai|nude', re.I)
CTRL = ('seed', 'noise_seed')
PRIM = ((bool, 'PrimitiveBoolean', 'BOOLEAN'), (int, 'PrimitiveInt', 'INT'), (float, 'PrimitiveFloat', 'FLOAT'), (str, 'PrimitiveString', 'STRING'))
MAX_FILES, MAX_ONE, MAX_ALL = 300, 20e6, 200e6


# ================================================================ API 格式 → 一般格式
def _specs(info, prefix=''):
    """{欄位: (型別, 選項)}（照 ComfyUI 的順序）."""
    out = {}; I = info.get('input') or {}; O = info.get('input_order') or {}
    for sec in ('required', 'optional'):
        D = I.get(sec) or {}
        for k in ((O.get(sec) or list(D)) if not prefix else list(D)):
            s = D.get(k)
            if isinstance(s, (list, tuple)) and s: out[prefix + k] = (s[0], s[1] if len(s) > 1 and isinstance(s[1], dict) else {}, sec)
    return out


def _default(typ, o):
    if 'default' in o: return o['default']
    if isinstance(typ, list): return typ[0] if typ else ''
    if typ == 'COMBO': return (o.get('options') or [''])[0]
    return {'INT': 0, 'FLOAT': 0.0, 'BOOLEAN': False}.get(typ, '')


def to_ui(api, get, titles=None, ctrl='randomize', notes=()):
    titles = titles or {}; N = []; links = []; ids = {}; used = {int(k) for k in api if str(k).isdigit()}; nx = max(used, default=0) + 1; P = {}
    for k in api:
        if str(k).isdigit(): ids[k] = int(k)
        else: ids[k] = nx; nx += 1
    outs = {k: list(zip((get(v['class_type']) or {}).get('output') or [], (get(v['class_type']) or {}).get('output_name') or (get(v['class_type']) or {}).get('output') or [])) for k, v in api.items()}
    want = []                                                                  # (目標節點, 入口名, 來源 id, 槽)
    for k, v in api.items():
        t = v['class_type']; info = get(t); ins = v.get('inputs') or {}
        if info is None: raise comfy.ComfyError(f'不認得節點「{t}」：先打開 ComfyUI 再輸出一次')
        S = _specs(info); wl = comfy._info_widgets(info); ents = []; vals = []; done = set()
        for nm, (typ, o, sec) in S.items():                                     # 只能接線的入口
            if nm in [w[0] for w in wl] or typ == 'COMFY_AUTOGROW_V3': continue
            ents.append(dict({'name': nm, 'type': typ if isinstance(typ, str) else 'COMBO', 'link': None}, **({'shape': 7} if sec == 'optional' else {}))); done.add(nm)
            if comfy.is_link(ins.get(nm)): want.append((k, nm, ins[nm]))
            elif nm in ins and ins[nm] is not None: want.append((k, nm, ins[nm]))    # 沒有欄位可以填的值：外面接一顆小節點給它
        q = list(wl); wents = []; dyn = {}
        while q:
            nm, typ, ex = q.pop(0); root, _, sub = nm.rpartition('.')
            if nm in S: ty, o = S[nm][:2]
            else:                                                              # 動態下拉底下的欄位
                ty, o = typ, {}
                for op in dyn.get(root, []):
                    s = _specs({'input': op.get('inputs') or {}}).get(sub)
                    if s and op.get('key') == ins.get(root): ty, o = s[:2]
            x = ins.get(nm); val = _default(ty, o) if typ != 'DYN' else ((ex or [{}])[0].get('key') if ex else '')
            if comfy.is_link(x): want.append((k, nm, x))
            elif x is not None: val = x
            wents.append({'name': nm, 'type': 'COMFY_DYNAMICCOMBO_V3' if typ == 'DYN' else typ, 'widget': {'name': nm}, 'link': None}); vals.append(val); done.add(nm)
            if typ == 'INT' and (nm in CTRL or o.get('control_after_generate')): vals.append(ctrl)
            if typ == 'DYN':
                dyn[nm] = ex or []; op = next((y for y in ex or [] if y.get('key') == val), None)
                if op:
                    q = comfy._info_widgets({'input': op.get('inputs') or {}}, prefix=nm + '.') + q
                    for y, (ty2, o2, _s) in _specs({'input': op.get('inputs') or {}}, prefix=nm + '.').items():
                        if y not in [w[0] for w in q]: ents.append({'name': y, 'type': ty2 if isinstance(ty2, str) else 'COMBO', 'link': None}); done.add(y); (y in ins) and want.append((k, y, ins[y]))
        for nm, x in ins.items():                                              # 一直加的入口（images.image_1…）
            if nm in done or x is None: continue
            ents.append({'name': nm, 'type': '*', 'link': None}); want.append((k, nm, x))
        if comfy._media_kind(t) == 'image' and vals: vals.append('image')
        title = titles.get(k) or ''; title = title if title and title != t else TITLE.get(t, title or t)
        n = {'id': ids[k], 'type': t, 'title': title, 'pos': [0, 0], 'size': [0, 0], 'flags': {}, 'order': 0, 'mode': 0, 'inputs': ents + wents,
             'outputs': [{'name': str(b or a), 'type': a if isinstance(a, str) else 'COMBO', 'links': []} for a, b in outs[k]], 'properties': {'Node name for S&R': t}, 'widgets_values': vals}
        P[ids[k]] = n; N.append(n)
    for k, nm, x in want:
        n = P[ids[k]]; i = next(j for j, e in enumerate(n['inputs']) if e['name'] == nm)
        if comfy.is_link(x):
            if str(x[0]) not in ids and x[0] not in ids: continue
            s = P[ids[str(x[0])] if str(x[0]) in ids else ids[x[0]]]; sl = x[1]
        else:                                                                  # 固定的值：做一顆小節點接上去
            _t, cls, ot = next(p for p in PRIM if isinstance(x, p[0])); s = {'id': nx, 'type': cls, 'title': nm.rpartition('.')[2], 'pos': [0, 0], 'size': [0, 0], 'flags': {}, 'order': 0, 'mode': 0,
                'inputs': [{'name': 'value', 'type': ot, 'widget': {'name': 'value'}, 'link': None}], 'outputs': [{'name': ot, 'type': ot, 'links': []}], 'properties': {'Node name for S&R': cls}, 'widgets_values': [x] + (['fixed'] if ot == 'INT' else [])}
            P[nx] = s; N.append(s); nx += 1; sl = 0
        while len(s['outputs']) <= sl: s['outputs'].append({'name': f'out{len(s["outputs"])}', 'type': '*', 'links': []})
        L = len(links) + 1; ty = s['outputs'][sl]['type']; n['inputs'][i]['link'] = L; s['outputs'][sl]['links'].append(L); links.append([L, s['id'], sl, n['id'], i, ty])
        if n['inputs'][i]['type'] == '*': n['inputs'][i]['type'] = ty
    _layout(N, links)
    y = 0
    for i, (tt, txt, h) in enumerate(notes):
        N.append({'id': nx, 'type': 'MarkdownNote', 'title': tt, 'pos': [-560, y], 'size': [480, h], 'flags': {}, 'order': len(N), 'mode': 0, 'inputs': [], 'outputs': [], 'properties': {}, 'widgets_values': [txt], 'color': '#432', 'bgcolor': '#653'}); nx += 1; y += h + 70
    return {'revision': 0, 'last_node_id': nx, 'last_link_id': len(links), 'nodes': N, 'links': links, 'groups': [], 'config': {}, 'extra': {}, 'version': 0.4}


def _layout(N, links):
    """由左到右排：越前面用到的越左邊；沒有入口的（讀模型、照片）放在第一個用它的節點左邊一欄。不重疊."""
    by = {n['id']: n for n in N}; src = {n['id']: set() for n in N}; dst = {n['id']: set() for n in N}
    for _l, a, _s, b, _i, _t in links: src[b].add(a); dst[a].add(b)
    D = {}
    def depth(i, seen=()):
        if i in D: return D[i]
        if i in seen: return 0
        D[i] = 1 + max((depth(j, seen + (i,)) for j in src[i]), default=-1); return D[i]
    for i in by: depth(i)
    for i in by:
        if not src[i] and dst[i]: D[i] = max(0, min(D[j] for j in dst[i]) - 1)
    for n in N:
        w = sum(1 for e in n['inputs'] if 'widget' in e); txt = max((len(str(v)) for v in n['widgets_values'] if isinstance(v, str)), default=0); c = n['type']
        big = 320 if comfy._media_kind(c) or c in ('SaveImage', 'SaveVideo', 'PreviewImage', 'VHS_VideoCombine') else 220 if txt > 80 else 0
        n['size'] = [420 if txt > 40 else 320, 40 + 22 * max(len(n['inputs']) - w, len(n['outputs'])) + 26 * w + big]
        if comfy._media_kind(c): n['color'], n['bgcolor'] = '#232', '#353'
    x = 0; prev = {}
    for d in sorted(set(D.values())):
        C = [n for n in N if D[n['id']] == d]; C.sort(key=lambda n: (0 if comfy._media_kind(n['type']) else 1, sum(prev.get(j, 0) for j in src[n['id']]) / max(1, len(src[n['id']])), n['id'])); y = 0
        for n in C: n['pos'] = [x, y]; prev[n['id']] = y; y += n['size'][1] + 70
        x += max(n['size'][0] for n in C) + 80
    for o, n in enumerate(sorted(N, key=lambda n: (D[n['id']], n['pos'][1]))): n['order'] = o


# ================================================================ 輸出
def drop_adult(api):
    """成人向的 LoRA 不放進給別人的檔：把那顆拿掉，前後接起來。回拿掉的檔名."""
    bad = []
    for k in [k for k, v in api.items() if 'lora' in str(v.get('class_type')).lower() and any(isinstance(x, str) and ADULT.search(x) for x in v['inputs'].values())]:
        v = api[k]; m, c = v['inputs'].get('model'), v['inputs'].get('clip'); bad += [os.path.basename(x.replace('\\', '/')) for x in v['inputs'].values() if isinstance(x, str) and ADULT.search(x)]
        if not comfy.is_link(m): continue
        for n in api.values():
            for f, x in list(n['inputs'].items()):
                if comfy.is_link(x) and str(x[0]) == str(k): n['inputs'][f] = list(m if x[1] == 0 or not comfy.is_link(c) else c)
        api.pop(k)
    return bad


def one(E, get, d):
    """一個設定 → (一般格式, 用到的模型, 要裝的擴充, 備註)."""
    name = str(d.get('wf') or ''); wf = E.gen_wf_load(name); P = d.get('params') if isinstance(d.get('params'), dict) else {}; P, sd = E.gen_cast(name, {k: v for k, v in P.items() if str(k) not in ('_audio', '_seg')})
    cr = ((wf.get('extra') or {}).get('cr') or {}); raw = str(d.get('prompt') or ''); keep = d.get('text') is not False; txt = E.gen_ptxt(name, raw, P, cr) if keep else ''
    blank = None if txt.strip() else (E.blank_prompt(name) or '')
    api0, A, _n = comfy._build(wf, '', '', '', get, need_image=False); T = {k: str((v.get('_meta') or {}).get('title') or '') for k, v in api0.items()}
    ni = len(A['image']); xs = [x for x in (cr.get('xslots') or []) if isinstance(x, dict)]; seed = d.get('seed') if d.get('seed') is not None else sd
    img = ['example.png' if x == 'image' else 'example.mp4' for x in A['kinds']] + ['example.png'] * len(xs)
    api, info = comfy.prepare(wf, img, txt, str(d.get('neg') or '') if keep else '', seed if isinstance(seed, int) and seed >= 0 else random.randint(1, 2 ** 50), get, params=P, blank=blank)
    E.gen_xslots(api, xs, img); E.gen_tags(api); note = []
    for v in api.values():
        for f, x in list(v['inputs'].items()):
            if x == comfy.MATCH_ASPECT: v['inputs'][f] = '16:9 (Widescreen)'; note.append('畫面比例在 App 裡會自動照照片，這裡先放 16:9，要自己選')
            elif isinstance(x, str) and x.lower().endswith(comfy.MODEL_EXT): v['inputs'][f] = os.path.basename(x.replace('\\', '/'))   # 子資料夾是這台電腦自己分的
            elif isinstance(x, str) and re.match(r'([A-Za-z]:[\\/]|\\\\|/(home|Users)/)', x): v['inputs'][f] = ''; note.append('有一格原本寫著這台電腦的資料夾，拿掉了')
            elif f == 'filename_prefix': v['inputs'][f] = 'ComfyUI/' + re.sub(r'[^\w\-]', '_', name)[:30]
    api = comfy.fold_switches(api); comfy.dedupe_loaders(api); bad = drop_adult(api)
    if bad: note.append('拿掉了成人向的 LoRA：' + '、'.join(bad) + '，做出來會跟你的有一點不一樣')
    if any(x == 'video' for x in A['kinds']): note.append('影片的長度和大小，App 會照影片自動算；這裡是固定值，換影片要自己調')
    slots = [str((s or '')) for s in (next((w.get('slots') for w in E.gen_workflows() if w['name'] == name), None) or [])]
    for j, k in enumerate(comfy.analyze(api)['image']):
        s = slots[j] if j < len(slots) else ''; T[k] = f'{"①②③④⑤⑥⑦⑧⑨"[j] if j < 9 else j + 1} ' + (s if s and s != 'LoadImage' else T.get(k) if T.get(k) not in ('', None, api[k]['class_type']) else '放照片')
    p = comfy.analyze(api)['pos']
    if p: T[p[0]] = '提示詞' + ('' if keep else '（自己打）')
    M = []
    for cls, inp, fn, folder in comfy.required_models(api, get):
        if fn not in [m['file'] for m in M]: s = E.model_src(fn); M.append({'file': fn, 'folder': (s[0] if s else folder) or folder, 'url': str(s[1] or '') if s else '', 'size': (s[2] or 0) if s else 0})
    X = sorted({str((get(v['class_type']) or {}).get('python_module') or '').split('.')[1] for v in api.values() if str((get(v['class_type']) or {}).get('python_module') or '').startswith('custom_nodes.')})
    ml = '\n\n'.join(f'- {m["file"]}\n  放 `models/{m["folder"]}`' + (f'　[下載]({m["url"]})' if m['url'] else '') for m in M)
    return to_ui(api, get, T, 'fixed' if d.get('fix') else 'randomize', [('先看這裡', f'## {name}\n\n1. 綠色的格子放照片\n2. 其他都設定好了，直接按「執行」\n' + ''.join(f'\n- {x}' for x in dict.fromkeys(note)), 260), ('要的模型', '## 要這些模型\n\n' + ml + '\n\n放好以後在 ComfyUI 按 R', 160 + 70 * len(M))]), M, X, list(dict.fromkeys(note))


OKURL = re.compile(r'https://[\w./\-?=+~]+')
def bat(M):
    """點兩下就下載模型（照之前給朋友那包的做法：自己找資料夾、斷了接著抓）."""
    L = [m for m in M if OKURL.fullmatch(m['url'] or '') and re.fullmatch(r'[\w.\-]+', m['file']) and re.fullmatch(r'[\w\-]+', m['folder'] or '')]
    if not L: return None, []
    gb = sum(m['size'] or 0 for m in L) / 1e9; head = '''@echo off
chcp 65001 >nul
setlocal
title 下載模型
set "D="
if exist "%~dp0models\\checkpoints\\" set "D=%~dp0models"
if not defined D if exist "%LOCALAPPDATA%\\Comfy-Desktop\\ComfyUI-Shared\\" set "D=%LOCALAPPDATA%\\Comfy-Desktop\\ComfyUI-Shared\\models"
if not defined D if exist "%USERPROFILE%\\ComfyUI-Shared\\" set "D=%USERPROFILE%\\ComfyUI-Shared\\models"
if not defined D if exist "%USERPROFILE%\\Documents\\ComfyUI\\models\\" set "D=%USERPROFILE%\\Documents\\ComfyUI\\models"
if not defined D set "D=%~dp0models"
echo.
echo 要下載 @N 個模型@G。中途關掉沒關係，再點一次會接著抓。
echo.
echo 會放到這裡：
echo "%D%"
echo.
echo 位置對就按 Enter。不對的話，把你的 models 資料夾拖進這個視窗，再按 Enter。
set "N="
set /p "N=> "
if not defined N goto go
set "N=%N:"=%"
if not defined N goto go
if exist "%N%\\" goto useit
echo 找不到這個資料夾，請關掉重來。
pause
exit /b 1
:useit
set "D=%N%"
:go
where curl >nul 2>nul
if errorlevel 1 goto nocurl
set BAD=0
'''.replace('@N', str(len(L))).replace('@G', f'，共約 {gb:.0f} GB' if gb >= 1 else '')
    tail = '''echo.
if not "%BAD%"=="0" goto notall
echo 全部好了。回到 ComfyUI 按 R 重新整理，就可以用了。
pause
exit /b 0
:notall
echo 還有 %BAD% 個沒抓好。再點一次這個檔會接著抓；一直不行的，照「先看我.txt」的連結自己下載。
pause
exit /b 1
:nocurl
echo 這台 Windows 沒有 curl，請照「先看我.txt」的連結自己下載。
pause
exit /b 1
:get
echo.
echo [%~1/@N] %~3
if exist "%D%\\%~2\\%~3" goto have
if not exist "%D%\\%~2\\" mkdir "%D%\\%~2"
set T=0
:again
set /a T+=1
curl -L --fail -C - --retry 3 --retry-delay 5 -o "%D%\\%~2\\%~3.part" "%~4"
if not errorlevel 1 goto done
if %T% GEQ 5 goto fail
echo 斷線了，10 秒後接著抓（第 %T% 次）
ping -n 11 127.0.0.1 >nul
goto again
:done
move /y "%D%\\%~2\\%~3.part" "%D%\\%~2\\%~3" >nul
if errorlevel 1 goto fail
echo 好了
exit /b 0
:have
echo 已經有了，跳過
exit /b 0
:fail
echo 沒抓好
set /a BAD+=1
exit /b 0
'''.replace('@N', str(len(L)))
    return (head + ''.join(f'call :get {i + 1} "{m["folder"]}" "{m["file"]}" "{m["url"]}"\n' for i, m in enumerate(L)) + tail).replace('\n', '\r\n').encode('utf-8'), L


def docs(E): d = Path(E.root) / 'Document'; d.mkdir(parents=True, exist_ok=True); return d


def getter(E, st):
    """節點的說明：先問這台，這台沒有的（只裝在 4080 的擴充）再問開著的幫手."""
    me = E._obj_info(comfy.Comfy(st['url']) if st.get('ok') else None); H = []
    try: H = [E._obj_info_h(comfy.Comfy(h['url'])) for h in E.helpers_status() if h.get('online')]
    except Exception: pass
    def get(c):
        v = me(c)
        for h in H:
            if v is not None: break
            try: v = h(c)
            except Exception: pass
        return v
    return get


def export(E, d):
    """d＝{items:[{wf, prompt, neg, params, seed, fix, name}], text: 提示詞要不要放} → Document 裡的檔名."""
    items = [x for x in (d.get('items') or []) if isinstance(x, dict) and x.get('wf')][:8]
    if not items: raise comfy.ComfyError('沒有可以輸出的工作流')
    st = E.comfy_status(); get = getter(E, st); F = []; MM = {}; XX = set(); NN = []
    for i, x in enumerate(items):
        ui, M, X, note = one(E, get, dict(x, text=d.get('text') is not False)); nm = re.sub(r'[\\/:*?"<>|]', '_', str(x.get('name') or x['wf']))[:60]
        F.append(((f'{i + 1}_' if len(items) > 1 else '') + nm + '.json', json.dumps(ui, ensure_ascii=False, indent=1).encode('utf-8'))); MM.update({m['file']: m for m in M}); XX |= set(X); NN += note
    E._info_save(); M = list(MM.values()); b, got = bat(M); lic = []
    if any(re.search(r'qwen_image_2\.1|qwen_image_21', m['file'], re.I) for m in M): lic.append('Qwen 2.1：研究用，不能商用。')
    if any(re.search(r'flux.?3', m['file'], re.I) for m in M): lic.append('FLUX 3：要先登入 Hugging Face、在模型頁按同意才能下載。授權請看它的模型頁。')
    t = ['先看我', '=' * 30, f'日期：{time.strftime("%Y-%m-%d %H:%M")}', '', '1. 先解壓縮，不要在 ZIP 裡面直接點。', '2. ' + ('點兩下「下載模型.bat」，會自己抓模型。Windows 跳藍色警告：按「其他資訊」→「仍要執行」。' if b else '照下面的清單下載模型。'),
         '3. 打開 ComfyUI（要最新版），把 .json 拖進畫面。', '4. 綠色的格子放照片，按執行。其他都設定好了。']
    if len(items) > 1: t += ['', '有好幾個 .json：照檔名前面的號碼一個一個做，上一個的成品放進下一個。']
    t += ['', '要的模型', '-' * 30] + [f'{m["file"]}' + (f'（約 {m["size"] / 1e9:.1f} GB）' if m['size'] else '') + f'\n  放到 models\\{m["folder"]}\n  ' + (m['url'] or '（下載網址不清楚，請用檔名搜尋）') for m in M]
    if XX: t += ['', '要先裝的擴充（ComfyUI 的管理器搜尋名字）', '-' * 30] + sorted(XX)
    if NN: t += ['', '注意', '-' * 30] + list(dict.fromkeys(NN))
    if lic: t += ['', '授權', '-' * 30] + lic
    base = re.sub(r'[\\/:*?"<>|\s]+', '_', str(d.get('name') or items[0].get('name') or items[0]['wf'])).strip('_.')[:50]; dd = docs(E); p = dd / f'{time.strftime("%Y-%m-%d_%H%M")}_{base}.zip'; i = 2
    while p.exists(): p = dd / f'{time.strftime("%Y-%m-%d_%H%M")}_{base}_{i}.zip'; i += 1
    B = io.BytesIO()
    with zipfile.ZipFile(B, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, x in F: z.writestr(f'{base}/{n}', x)
        z.writestr(f'{base}/先看我.txt', '\ufeff' + '\r\n'.join(x.replace('\n', '\r\n') for x in t) + '\r\n')
        if b: z.writestr(f'{base}/下載模型.bat', b)
    tmp = p.with_suffix('.tmp'); tmp.write_bytes(B.getvalue()); os.replace(tmp, p); E.log.w(f'📤 輸出工作流：{p.name}（{len(F)} 個）')
    return p.name, list(dict.fromkeys(NN))


def doc_path(E, name):
    if not re.fullmatch(r'[^\\/:*?"<>|\x00-\x1f]+\.zip', str(name or ''), re.I) or str(name).startswith('.'): raise comfy.ComfyError('檔名不對')
    p = docs(E) / name
    if not p.is_file(): raise comfy.ComfyError('Document 裡沒有這個檔（可能在電腦上搬走了）')
    return p


def doc_list(E):
    L = []
    for p in docs(E).iterdir():
        if p.is_file() and p.suffix.lower() == '.zip': s = p.stat(); L.append({'name': p.name, 'size': s.st_size, 't': s.st_mtime})
    return sorted(L, key=lambda x: -x['t'])


def doc_look(E, name):
    try:
        with zipfile.ZipFile(doc_path(E, name)) as z:
            I = [i for i in z.infolist() if not i.is_dir()][:300]; t = next((i for i in I if _nm(i).endswith('先看我.txt') and i.file_size < 1e6), None)
            return {'files': [os.path.basename(_nm(i)) for i in I], 'text': z.read(t).decode('utf-8-sig', 'replace') if t else ''}
    except zipfile.BadZipFile: raise comfy.ComfyError('這個 ZIP 壞了')


# ================================================================ V0.5.09 📂 3060 電腦上的工作流（按了才看）
# 只看：ComfyUI 自己存的工作流、「下載」、「桌面」、你另外指定的一個資料夾。只列 ComfyUI 的工作流：別的 JSON（例如金鑰檔）連檔名都不列。
# 手機只拿得到這裡列過的（用代號），不能自己指定路徑。
def _shell(guid, name):
    """Windows 的「下載」「桌面」可能搬過家（別的硬碟、OneDrive）：問 Windows，問不到用預設的."""
    if os.name == 'nt':
        try:
            import ctypes
            import uuid
            g = (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(guid).bytes_le); r = ctypes.c_void_p(); f = ctypes.windll.shell32.SHGetKnownFolderPath
            f.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p]; f.restype = ctypes.c_long
            if f(ctypes.byref(g), 0, None, ctypes.byref(r)) == 0 and r.value:
                p = Path(ctypes.wstring_at(r.value)); k = ctypes.windll.ole32.CoTaskMemFree; k.argtypes = [ctypes.c_void_p]; k.restype = None; k(r)
                if p.is_dir(): return p
        except Exception: pass
    return Path.home() / name


def pc_dirs(E):
    L = [('dl', '下載', _shell('{374DE290-123F-4565-9164-39C4925E467B}', 'Downloads'), 1), ('desk', '桌面', _shell('{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}', 'Desktop'), 1)]; x = str(E.cfg.get('wf_pc_dir') or '')
    return L + ([('my', '我的資料夾', Path(x), 4)] if x else [])


def _is_wf(p, size):
    """是不是 ComfyUI 的工作流（ZIP 只看裡面有沒有 .json）."""
    try:
        if p.suffix.lower() == '.zip':
            if size > MAX_ALL: return False
            with zipfile.ZipFile(p) as z: return any(n.lower().endswith('.json') and '__MACOSX' not in n for n in z.namelist()[:2000])
        if size > MAX_ONE: return False
        b = p.read_bytes(); return (b'"class_type"' in b and b'"inputs"' in b) or (b'"nodes"' in b and b'"links"' in b)
    except Exception: return False


def pc_list(E):
    """[{id, name, src, sub, size, t}]，新的在前；note＝哪裡看不到、為什麼."""
    out = []; note = []; M = {}; C0 = E.__dict__.setdefault('_pcsn', {}); seen = set()
    def put(src, key, name, sub, size, t):
        i = hashlib.sha256(f'{src}|{key}'.encode('utf-8', 'replace')).hexdigest()[:16]; M[i] = (src, key, name); out.append({'id': i, 'name': name, 'src': src, 'sub': sub, 'size': int(size or 0), 't': float(t or 0)})
    st = E.comfy_status() or {}
    if st.get('ok'):
        try:
            for x in comfy.Comfy(st['url']).get_json('/userdata?dir=workflows&recurse=true&full_info=true', timeout=10) or []:
                r = str(x.get('path') if isinstance(x, dict) else x).replace('\\', '/')
                if not r.lower().endswith('.json') or r.rsplit('/', 1)[-1].startswith('.'): continue
                t = float((x.get('modified') if isinstance(x, dict) else 0) or 0); put('comfy', r, r.rsplit('/', 1)[-1], r.rpartition('/')[0], x.get('size') if isinstance(x, dict) else 0, t / 1000 if t > 1e11 else t)
        except Exception: note.append('問不到 ComfyUI 存的工作流')
    else: note.append('3060 的 ComfyUI 沒開，看不到它存的工作流')
    for src, nm, root, deep in pc_dirs(E):
        if not root.is_dir():
            if src == 'my': note.append('找不到你指定的資料夾')
            continue
        F = []; end = time.time() + 6
        for d, S, L in os.walk(root):
            k = len(Path(d).relative_to(root).parts); S[:] = [] if k >= deep else sorted(s for s in S if not s.startswith(('.', '$')))[:300]
            for f in L:
                if f.lower().endswith(('.json', '.zip')) and not f.startswith('.'):
                    p = Path(d) / f
                    try: s = p.stat(); F.append((s.st_mtime, s.st_size, p))
                    except OSError: pass
            if time.time() > end or len(F) > 5000: break
        F.sort(key=lambda x: -x[0])
        for t, size, p in F[:400]:
            k = (str(p), size, t)
            if str(p) in seen: continue
            if k not in C0:
                if time.time() > end + 6: note.append(f'「{nm}」檔案太多，只看了比較新的'); break
                C0[k] = _is_wf(p, size)
            if C0[k]: seen.add(str(p)); sub = str(p.parent.relative_to(root)).replace('\\', '/'); put(src, str(p), p.name, '' if sub == '.' else sub, size, t)
    if len(C0) > 6000: C0.clear()
    E._pcw = M; out.sort(key=lambda x: -x['t']); return {'items': out[:800], 'note': note, 'dir': str(E.cfg.get('wf_pc_dir') or '')}


def pc_get(E, i):
    """列過的那一個 → (檔名, 內容)."""
    x = (E.__dict__.get('_pcw') or {}).get(str(i or ''))
    if x is None: raise comfy.ComfyError('清單過期了，重新打開再選一次')
    src, key, name = x
    if src == 'comfy':
        st = E.comfy_status() or {}
        if not st.get('ok'): raise comfy.ComfyError('3060 的 ComfyUI 沒開')
        return name, comfy.Comfy(st['url'])._req('/userdata/' + urllib.parse.quote('workflows/' + key, safe=''), timeout=20)
    p = Path(key)
    if not p.is_file(): raise comfy.ComfyError('這個檔不見了（搬走或刪掉了）')
    if p.stat().st_size > MAX_ALL: raise comfy.ComfyError('這個檔太大了')
    return name, p.read_bytes()


def pc_dir_set(E, p):
    p = str(p or '').strip().strip('"')
    if p and not os.path.isdir(p): raise comfy.ComfyError('3060 上找不到這個資料夾')
    if p and len(Path(p).parts) < 2: raise comfy.ComfyError('不要選整顆硬碟，選放工作流的那個資料夾')
    E.cfg.set('wf_pc_dir', p); return '記住了' if p else '拿掉了'


# ================================================================ 匯入
def _nm(i):
    """ZIP 裡的檔名：舊的壓縮程式存 Big5，沒有標記時 Python 會當成 cp437 → 轉回來."""
    if i.flag_bits & 0x800: return i.filename
    try: raw = i.filename.encode('cp437')
    except UnicodeEncodeError: return i.filename
    for c in ('utf-8', 'cp950', 'gbk'):
        try: return raw.decode(c)
        except UnicodeDecodeError: pass
    return i.filename


def read_pack(name, data):
    """ZIP（或單一 JSON／PNG）→ [{name, data, err}]。只讀在記憶體裡，不解壓到硬碟."""
    base = os.path.splitext(os.path.basename(str(name or 'workflow').replace('\\', '/')))[0]
    if bytes(data[:4]) != b'PK\x03\x04': F = [(base, bytes(data))]
    else:
        F = []; tot = 0
        try:
            with zipfile.ZipFile(io.BytesIO(bytes(data))) as z:
                for i in z.infolist():
                    n = _nm(i).replace('\\', '/'); b = n.rsplit('/', 1)[-1]
                    if i.is_dir() or b.startswith('.') or '__MACOSX' in n or not b.lower().endswith(('.json', '.png')): continue
                    if len(F) >= MAX_FILES: raise comfy.ComfyError(f'這包太多檔了（一次最多 {MAX_FILES} 個）')
                    if i.flag_bits & 1: raise comfy.ComfyError('這個 ZIP 有密碼，先解開再傳')
                    if i.file_size > MAX_ONE: continue
                    tot += i.file_size
                    if tot > MAX_ALL: raise comfy.ComfyError('解開來太大了，分幾包傳')
                    with z.open(i) as f: x = f.read(int(MAX_ONE) + 1)
                    if len(x) <= MAX_ONE: F.append((os.path.splitext(b)[0], x))
        except zipfile.BadZipFile: raise comfy.ComfyError('這個 ZIP 壞了，或不是 ZIP')
        if not F: raise comfy.ComfyError('這包裡面沒有 .json（也沒有帶流程的 PNG）')
    out = []
    for n, x in F:
        r = {'name': re.sub(r'[\\/:*?"<>|]', '_', n).strip(' .')[:80] or '工作流', 'data': None, 'err': '', 'nodes': 0}
        try:
            if x[:8] == b'\x89PNG\r\n\x1a\n':
                x = comfy.png_workflow(x)
                if not x: raise comfy.ComfyError('這張圖裡沒有帶流程')
            wf = comfy.load_workflow(x); r['data'] = json.dumps(wf, ensure_ascii=False); r['nodes'] = len(wf.get('nodes') or []) if comfy.is_ui_format(wf) else len(wf)
        except Exception as ex: r['err'] = str(ex)[:120] or '看不懂'
        out.append(r)
    return out
