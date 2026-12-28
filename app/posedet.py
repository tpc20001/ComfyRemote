"""V0.4.05 🔍 偵測原圖姿勢：照片丟給 ComfyUI 的 DWPose（comfyui_controlnet_aux）抓 18 個關節，回給手機的 3D 人偶.

只跑一個很小的工作：LoadImage → DWPreprocessor（沒有就用 OpenposePreprocessor）→ SavePoseKpsAsJsonFile。
參考使用者給的「QWEN_2511 手動姿勢控制」流程（OpenposePreprocessor → DocKr OpenPose Editor）。"""
import json, time, uuid

import comfy

DETS = ('DWPreprocessor', 'OpenposePreprocessor')
SAVE = 'SavePoseKpsAsJsonFile'


def _inputs(info, over):
    """照 object_info 填每個欄位的預設值（下拉選單取第一個），再蓋上 over."""
    out = {}
    for grp in ('required', 'optional'):
        for k, spec in ((info.get('input') or {}).get(grp) or {}).items():
            if not isinstance(spec, (list, tuple)) or not spec: continue
            t, opt = spec[0], (spec[1] if len(spec) > 1 and isinstance(spec[1], dict) else {})
            if isinstance(t, list):
                if t: out[k] = opt.get('default', t[0])
            elif 'default' in opt: out[k] = opt['default']
    out.update(over)
    return out


def pick(E, img_name, m=''):
    """V0.5.04 哪一台抓骨架：m＝「用哪台算」選的（'local'、幫手網址、''自動）。自動：這台閒著就這台；這台在忙、沒開、沒裝，就換 4080。都不行才講原因."""
    H = [(h['url'], str(h.get('name') or '4080')) for h in E.helpers_status() if h.get('online') and h.get('on', True) is not False]; loc = ('', '3060')
    busy = any(not J.get('helper') for J in list(E.gen_active.values())); up = bool((E.comfy_status(cached=True) or {}).get('ok') or (E.comfy_status() or {}).get('ok'))
    L = [loc] if m == 'local' else [x for x in H if x[0] == m] + [loc] + [x for x in H if x[0] != m] if m else ([loc] + H if up and not busy else H + [loc])
    why = []; need = None
    for url, nm in L:
        if not url and not up: why.append('3060 的 ComfyUI 沒開'); continue
        ok = url in (E.cfg.get('pose_ok') or [])
        if url and not ok and E.helper_away(): why.append(f'{nm} 在公司的網路，第一次抓骨架要下載幾百 MB，先不自動抓'); continue
        r = detect(E, img_name, url=url)
        if r.get('ok'):
            if url and not ok: E.cfg.set('pose_ok', (E.cfg.get('pose_ok') or []) + [url])
            return dict(r, by=nm)
        if r.get('nobody'): return dict(r, by=nm)                             # 照片裡沒有人：換一台也一樣
        if r.get('need') and need is None: need = {'need': r['need'], 'm': url, 'mn': nm}
        elif r.get('need') and not url: need = {'need': r['need'], 'm': url, 'mn': nm}
        why.append(f'{nm}：{r.get("message") or "沒成功"}')
    return dict({'ok': False, 'message': '；'.join(why) or '沒有可以用的電腦'}, **(need or {}))


def detect(E, img_name, timeout=180, url=''):
    hp = url; st = {} if hp else E.comfy_status(cached=True) or {}
    url = url or st.get('url') or E.comfy_status().get('url')
    if not url: return {'ok': False, 'message': 'ComfyUI 沒開，先打開 ComfyUI'}
    p = E.data / 'inputs' / str(img_name or '')
    if not img_name or '/' in img_name or '\\' in img_name or not p.is_file(): return {'ok': False, 'message': '找不到這張照片（先在生圖放一張照片）'}
    C = comfy.Comfy(url)
    det, info = None, None
    for d in DETS:
        try: info = C.object_info(d)
        except Exception: info = None
        if info: det = d; break
    if not det: return {'ok': False, 'need': 'cnaux', 'message': '還沒裝抓骨架的節點（ControlNet 前處理）'}
    try: sinfo = C.object_info(SAVE)
    except Exception: sinfo = None
    if not sinfo: return {'ok': False, 'need': 'cnaux', 'message': 'ControlNet 前處理的版本太舊（少了存骨架的節點），到「設定 → 🧩 裝節點」重裝一次'}
    tag = 'p' + uuid.uuid4().hex[:12]   # V0.4.08 每次一個獨一無二的檔名：存骨架的節點只寫檔、不回傳，要自己去讀檔
    up = C.upload(f'cr_pose_{uuid.uuid4().hex[:8]}{p.suffix}', p.read_bytes())
    name = up.get('name') if isinstance(up, dict) else up
    dinp = _inputs(info, {'image': ['1', 0], 'detect_body': 'enable', 'detect_hand': 'enable', 'detect_face': 'enable'})
    pr = {'1': {'class_type': 'LoadImage', 'inputs': {'image': name}},
          '2': {'class_type': det, 'inputs': dinp},
          '3': {'class_type': SAVE, 'inputs': _inputs(sinfo, {'pose_kps': ['2', 1], 'filename_prefix': f'ComfyRemote_pose/{tag}'})}}
    if hp: E.hclean_push(hp, [(x, '', 'input') for x in C.sent] + [(f'{tag}_{n:05}.json', 'ComfyRemote_pose', 'output') for n in (0, 1)])   # 4080：抓完就刪
    pid = C.queue_prompt(pr, 'cr-pose-' + uuid.uuid4().hex[:6])
    t0 = time.time()
    while time.time() - t0 < timeout:
        time.sleep(1.0)
        try: h = C.history(pid)
        except Exception: h = None
        if not h: continue
        s = h.get('status') or {}
        if s.get('status_str') == 'error':
            msg = ''
            for m in s.get('messages') or []:
                if isinstance(m, list) and len(m) > 1 and m[0] == 'execution_error': msg = str((m[1] or {}).get('exception_message') or '')[:300]
            return {'ok': False, 'message': '抓骨架失敗：' + (msg or 'ComfyUI 回報錯誤')}
        js = _from_outputs(h.get('outputs') or {})
        if js is not None: return parse(js)
        if not s.get('completed') and s.get('status_str') != 'success': continue
        js = _from_file(E, C, tag, bool(hp))
        if js is not None: return parse(js)
        return {'ok': False, 'message': '抓骨架跑完了，但讀不到存下來的骨架檔（ComfyUI 的 output 資料夾找不到 ComfyRemote_pose）'}
    return {'ok': False, 'message': '抓骨架太久（ComfyUI 在忙別的？）'}


def parse(j, pick=None):
    """SavePoseKpsAsJsonFile 的 JSON → {w, h, kps:[[x,y,c]×18]}（挑最大的那個人）."""
    if isinstance(j, str): j = json.loads(j)
    if isinstance(j, list): j = j[0] if j else {}
    W = float(j.get('canvas_width') or j.get('width') or 0); H = float(j.get('canvas_height') or j.get('height') or 0)
    best, area, bp = None, -1, None
    cand = []
    for pp in j.get('people') or []:
        k = pp.get('pose_keypoints_2d') or []
        pts = [k[i:i + 3] for i in range(0, min(len(k), 54), 3)]
        vis = [q for q in pts if len(q) == 3 and q[2] > 0]
        if len(vis) < 4: continue
        xs = [q[0] for q in vis]; ys = [q[1] for q in vis]; a = (max(xs) - min(xs)) * (max(ys) - min(ys))
        cand.append((a, pts, pp))
        if a > area: best, area, bp = pts, a, pp
    if pick is not None and cand:   # V0.4.20 一張照片很多人：選第幾個（照大小排，1＝最大）
        cand.sort(key=lambda c: -c[0]); _a, best, bp = cand[max(0, min(len(cand) - 1, int(pick)))]
    if not best: return {'ok': False, 'nobody': True, 'message': '照片裡找不到人（要看得到大半個身體）'}
    while len(best) < 18: best.append([0, 0, 0])
    norm = bool(best and max(q[0] for q in best) <= 1.5 and W)
    if norm: best = [[q[0] * W, q[1] * H, q[2]] for q in best]   # 有的版本是 0～1
    out = {'ok': True, 'w': W, 'h': H, 'kps': [[round(float(q[0]), 1), round(float(q[1]), 1), float(q[2])] for q in best[:18]]}
    many = len(cand) > 1 and pick is None
    for k, n, key in (('rh', 21, 'hand_right_keypoints_2d'), ('lh', 21, 'hand_left_keypoints_2d'), ('face', 70, 'face_keypoints_2d')):   # V0.4.13 手指、臉
        v = (bp or {}).get(key) or []
        pts = [v[i:i + 3] for i in range(0, min(len(v), n * 3), 3)]
        if len(pts) == n and sum(1 for q in pts if len(q) == 3 and q[2] > 0) >= n // 3:
            out[k] = [[round(float(q[0]) * (W if norm else 1), 1), round(float(q[1]) * (H if norm else 1), 1), float(q[2])] for q in pts]
    if many: out['people'] = [parse(j, pick=i) for i in range(min(6, len(cand)))]   # V0.4.20 很多人：全部給手機挑（照大小排）
    return out


def _from_outputs(outs):
    """有的版本把骨架放在回傳裡：每個欄位都找一遍."""
    for o in outs.values():
        if not isinstance(o, dict): continue
        for k, v in o.items():
            if k in ('images', 'gifs', 'animated'): continue
            for x in (v if isinstance(v, list) else [v]):
                if isinstance(x, str):
                    if 'pose_keypoints_2d' in x:
                        try: return json.loads(x)
                        except ValueError: pass
                elif isinstance(x, (dict, list)) and 'pose_keypoints_2d' in json.dumps(x)[:200000]: return x
    return None


def _from_file(E, C, tag, remote=False):
    """SavePoseKpsAsJsonFile 只把 JSON 寫進 ComfyUI 的 output/ComfyRemote_pose/：先用 /view 拿，拿不到就直接讀資料夾（同一台電腦）."""
    for n in (1, 0, 2):
        try:
            b = C.view(f'{tag}_{n:05}.json', 'ComfyRemote_pose', 'output')
            if b: return json.loads(b.decode('utf-8', 'ignore'))
        except Exception: pass
    if remote: return None                                                  # 別台電腦的資料夾讀不到，只能用 /view
    try:
        import nodes as _nodes
        from pathlib import Path
        cn, _py = _nodes.comfy_paths(E)
        st = E.comfy_status(cached=True) or {}
        argv = (((st.get('stats') or {}).get('system') or {}).get('argv')) or []
        outs = [argv[i + 1] for i, a in enumerate(argv) if a == '--output-directory' and i + 1 < len(argv)]
        if cn: outs.append(str(Path(cn).parent / 'output'))
        for od in outs:
            for f in sorted((Path(od) / 'ComfyRemote_pose').glob(f'{tag}_*.json')):
                return json.loads(f.read_text(encoding='utf-8', errors='ignore'))
    except Exception: pass
    return None
