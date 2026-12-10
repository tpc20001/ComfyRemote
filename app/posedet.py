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


def detect(E, img_name, timeout=180):
    st = E.comfy_status(cached=True) or {}
    url = st.get('url') or E.comfy_status().get('url')
    if not url: return {'ok': False, 'message': 'ComfyUI 沒開，先打開 ComfyUI'}
    p = E.data / 'inputs' / str(img_name or '')
    if not img_name or '/' in img_name or '\\' in img_name or not p.is_file(): return {'ok': False, 'message': '找不到這張照片（先在生圖放一張照片）'}
    C = comfy.Comfy(url)
    det, info = None, None
    for d in DETS:
        try: info = C.object_info(d)
        except Exception: info = None
        if info: det = d; break
    if not det: return {'ok': False, 'need': 'cnaux', 'message': '還沒裝 DWPose：到「設定 → 🧩 裝節點」按「ControlNet 前處理（DWPose 抓骨架）」的安裝'}
    try: sinfo = C.object_info(SAVE)
    except Exception: sinfo = None
    if not sinfo: return {'ok': False, 'need': 'cnaux', 'message': 'ControlNet 前處理的版本太舊（少了存骨架的節點），到「設定 → 🧩 裝節點」重裝一次'}
    up = C.upload(f'crpose_{uuid.uuid4().hex[:8]}{p.suffix}', p.read_bytes())
    name = up.get('name') if isinstance(up, dict) else up
    dinp = _inputs(info, {'image': ['1', 0], 'detect_body': 'enable', 'detect_hand': 'disable', 'detect_face': 'disable'})
    pr = {'1': {'class_type': 'LoadImage', 'inputs': {'image': name}},
          '2': {'class_type': det, 'inputs': dinp},
          '3': {'class_type': SAVE, 'inputs': _inputs(sinfo, {'pose_kps': ['2', 1], 'filename_prefix': 'ComfyRemote_pose'})}}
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
        o = (h.get('outputs') or {}).get('3') or {}
        js = o.get('openpose_json') or o.get('text') or []
        if not js:
            if s.get('completed'): return {'ok': False, 'message': '抓骨架跑完了，但沒拿到結果（節點版本不同？）'}
            continue
        return parse(js[0] if isinstance(js, list) else js)
    return {'ok': False, 'message': '抓骨架太久（ComfyUI 在忙別的？）'}


def parse(j):
    """SavePoseKpsAsJsonFile 的 JSON → {w, h, kps:[[x,y,c]×18]}（挑最大的那個人）."""
    if isinstance(j, str): j = json.loads(j)
    if isinstance(j, list): j = j[0] if j else {}
    W = float(j.get('canvas_width') or j.get('width') or 0); H = float(j.get('canvas_height') or j.get('height') or 0)
    best, area = None, -1
    for pp in j.get('people') or []:
        k = pp.get('pose_keypoints_2d') or []
        pts = [k[i:i + 3] for i in range(0, min(len(k), 54), 3)]
        vis = [q for q in pts if len(q) == 3 and q[2] > 0]
        if len(vis) < 4: continue
        xs = [q[0] for q in vis]; ys = [q[1] for q in vis]; a = (max(xs) - min(xs)) * (max(ys) - min(ys))
        if a > area: best, area = pts, a
    if not best: return {'ok': False, 'message': '照片裡找不到人（要看得到大半個身體）'}
    while len(best) < 18: best.append([0, 0, 0])
    if best and max(q[0] for q in best) <= 1.5 and W: best = [[q[0] * W, q[1] * H, q[2]] for q in best]   # 有的版本是 0～1
    return {'ok': True, 'w': W, 'h': H, 'kps': [[round(float(q[0]), 1), round(float(q[1]), 1), float(q[2])] for q in best[:18]]}
