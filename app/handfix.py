"""V0.5.19 ✋ 手腳修真實：圖做好後，用骨架找到手和腳，一塊一塊切下來放大重畫，再貼回原圖。臉和其他地方不動。

找位置用 posedet（DWPose，原本就有）；切、縮放、貼回都是 ComfyUI 內建節點；重畫用哪個模型＝哪一張流程（wf_hand_*.json，都是「一張圖＋一句話」的改圖流程）。
這裡只有純計算：boxes 算位置、build 把流程複製成每一塊一份。不准 import Qt。"""
import copy

NAMES = {'q25': '✋ 手腳修真實（Qwen 2511）', 'q21': '✋ 手腳修真實（Qwen 2.1）', 'f3': '✋ 手腳修真實（FLUX 3）'}
FILES = {'q25': 'wf_hand_q25.json', 'q21': 'wf_hand_q21.json', 'f3': 'wf_hand_f3.json'}
SIDE, MAXN = 1024, 8
KEEP = '只改{0}本身，位置、動作、方向、大小、膚色和光線都跟原本一樣；衣服、物品、背景和畫面範圍完全不變。'
ASK = {'hand': '這是一張照片的局部。把手重新畫成真人照片裡自然的手：每隻手五根手指，粗細、長短、關節和指甲比例正確，手指分得清楚，有真實的皮膚紋理和細紋。有戴手套就照原本的手套。' + KEEP.format('手'),
       'foot': '這是一張照片的局部。如果是光腳或涼鞋，把露出來的腳重新畫成真人照片裡自然的腳：每隻腳五根腳趾，大小排列、趾甲、腳背和腳踝比例正確，有真實的皮膚紋理。如果穿著鞋子或襪子，鞋襪照原樣，不要脫掉；光腳的不要加上鞋子或襪子。' + KEEP.format('腳')}


def _pt(k, i):
    return (float(k[i][0]), float(k[i][1])) if i < len(k) and k[i][2] > 0 else None


def _area(b): return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def _hit(a, b): return _area((max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])))


def boxes(pose, W, H, feat=('hand', 'foot')):
    """骨架 → ([(hand／foot, 左, 上, 右, 下)], [臉的框])，單位是這張圖的像素。看不到、出了畫面、太小的不算."""
    kx, ky = W / float(pose.get('w') or W), H / float(pose.get('h') or H); raw, faces = [], []
    sc = lambda L: [[q[0] * kx, q[1] * ky, q[2]] for q in (L or [])]
    def sq(c, r): return [c[0] - r, c[1] - r, c[0] + r, c[1] + r]
    for p in (pose.get('people') or [pose])[:3]:
        k = sc(p.get('kps')); body = [q for q in k if q[2] > 0]
        if not body: continue
        tall = max(max(q[0] for q in body) - min(q[0] for q in body), max(q[1] for q in body) - min(q[1] for q in body), 1)
        if 'hand' in feat:
            for key, e, w in (('rh', 3, 4), ('lh', 6, 7)):
                v = [q for q in sc(p.get(key)) if q[2] > 0]; wr, el = _pt(k, w), _pt(k, e)
                if len(v) >= 7:
                    x0, y0, x1, y1 = min(q[0] for q in v), min(q[1] for q in v), max(q[0] for q in v), max(q[1] for q in v)
                    raw.append(['hand'] + sq(((x0 + x1) / 2, (y0 + y1) / 2), max(x1 - x0, y1 - y0, tall * .05) * .68))
                elif wr:
                    d = (wr[0] - el[0], wr[1] - el[1]) if el else (0, 0); L = (d[0] ** 2 + d[1] ** 2) ** .5
                    raw.append(['hand'] + sq((wr[0] + d[0] * .35, wr[1] + d[1] * .35), max(L * .5, tall * .06)))
        if 'foot' in feat:
            for kn, an in ((9, 10), (12, 13)):
                a, n = _pt(k, an), _pt(k, kn)
                if not a: continue
                d = (a[0] - n[0], a[1] - n[1]) if n else (0, 0); L = (d[0] ** 2 + d[1] ** 2) ** .5
                raw.append(['foot'] + sq((a[0] + d[0] * .15, a[1] + d[1] * .15), max(L * .48, tall * .085)))
        f = [q for q in sc(p.get('face')) if q[2] > 0]
        if len(f) > 20:
            x0, y0, x1, y1 = min(q[0] for q in f), min(q[1] for q in f), max(q[0] for q in f), max(q[1] for q in f); m = (x1 - x0) * .08
            faces.append([x0 - m, y0 - m, x1 + m, y1 + m])
        elif _pt(k, 0):
            n0 = _pt(k, 0); S = [q for q in (_pt(k, 14), _pt(k, 15), _pt(k, 16), _pt(k, 17)) if q]; r = max([abs(q[0] - n0[0]) for q in S] + [tall * .045]) * 1.15
            faces.append([n0[0] - r, n0[1] - r * 1.1, n0[0] + r, n0[1] + r * 1.3])
    out = []
    for b in raw:
        cx, cy = (b[1] + b[3]) / 2, (b[2] + b[4]) / 2
        if not (0 <= cx < W and 0 <= cy < H): continue
        c = [max(0, b[1]), max(0, b[2]), min(W, b[3]), min(H, b[4])]
        if min(c[2] - c[0], c[3] - c[1]) < 20: continue
        out.append([b[0]] + c)
    i = 0
    while i < len(out):                                                     # 兩隻手握著、兩腳併攏：當成一塊，不然會各畫各的
        j = i + 1
        while j < len(out):
            a, b = out[i], out[j]
            if a[0] == b[0] and _hit(a[1:], b[1:]) > .12 * min(_area(a[1:]), _area(b[1:])):
                out[i] = [a[0], min(a[1], b[1]), min(a[2], b[2]), max(a[3], b[3]), max(a[4], b[4])]; out.pop(j); j = i + 1
            else: j += 1
        i += 1
    return [tuple(b) for b in out[:MAXN]], faces


def _link(v): return isinstance(v, list) and len(v) == 2 and isinstance(v[0], str) and isinstance(v[1], int) and not isinstance(v[1], bool)


def build(prompt, W, H, B, faces):
    """把「一張圖＋一句話」的流程，變成每一塊各做一次、依序貼回原圖。模型那些只載一次；沒有要修的就原圖存出去."""
    P = copy.deepcopy(prompt); load = next(k for k, v in P.items() if v.get('class_type') == 'LoadImage'); save = next(k for k, v in P.items() if v.get('class_type') == 'SaveImage')
    end = P[save]['inputs']['images']; per = set()
    while True:                                                             # 跟圖片、提示詞有關的節點要每塊一份
        n0 = len(per)
        for k, v in P.items():
            if k in (load, save) or k in per: continue
            ins = v.get('inputs') or {}
            if 'prompt' in ins or 'text' in ins or any(_link(x) and (x[0] == load or x[0] in per) for x in ins.values()): per.add(k)
        if len(per) == n0: break
    out = {k: v for k, v in P.items() if k not in per}; cur = [load, 0]
    for i, (kind, x0, y0, x1, y1) in enumerate(B):
        t = f'hf{i}_'; bw, bh = x1 - x0, y1 - y0
        ax, ay = int(max(0, x0 - bw * .3)), int(max(0, y0 - bh * .3)); cw, ch = int(min(W, x1 + bw * .3)) - ax, int(min(H, y1 + bh * .3)) - ay   # 切大一點，模型才看得出手腳接在哪
        k = min(SIDE / max(cw, ch), 8); tw, th = max(64, round(cw * k / 16) * 16), max(64, round(ch * k / 16) * 16)
        add = lambda n, c, **ins: (out.__setitem__(t + n, {'class_type': c, 'inputs': ins}), [t + n, 0])[1]
        crop = add('crop', 'ImageCrop', image=cur, width=cw, height=ch, x=ax, y=ay)
        big = add('big', 'ImageScale', image=crop, upscale_method='lanczos', width=tw, height=th, crop='disabled')
        for n in per:
            v = copy.deepcopy(P[n]); ins = v['inputs']
            for a, x in list(ins.items()):
                if _link(x): ins[a] = big if x[0] == load else [t + x[0], x[1]] if x[0] in per else x
                elif a in ('prompt', 'text') and isinstance(x, str): ins[a] = ASK[kind]
            out[t + n] = v
        back = add('back', 'ImageScale', image=[t + end[0], end[1]], upscale_method='lanczos', width=cw, height=ch, crop='disabled')
        ix, iy, iw, ih = int(x0) - ax, int(y0) - ay, int(x1) - int(x0), int(y1) - int(y0); iw, ih = min(iw, cw - ix), min(ih, ch - iy); f = max(2, int(min(iw, ih) * .18))
        edge = add('feather', 'FeatherMask', mask=add('solid', 'SolidMask', value=1.0, width=iw, height=ih), left=f if x0 > 1 else 0, top=f if y0 > 1 else 0, right=f if x1 < W - 1 else 0, bottom=f if y1 < H - 1 else 0)
        mask = add('mask', 'MaskComposite', destination=add('zero', 'SolidMask', value=0.0, width=cw, height=ch), source=edge, x=ix, y=iy, operation='add')
        for j, fb in enumerate(faces):                                      # 手摸著臉：臉那一塊永遠用原圖
            fx, fy = int(max(0, fb[0] - ax)), int(max(0, fb[1] - ay)); fw, fh = int(min(cw, fb[2] - ax)) - fx, int(min(ch, fb[3] - ay)) - fy
            if fw < 4 or fh < 4: continue
            g = max(1, int(min(fw, fh) * .1)); s = add(f'face{j}', 'FeatherMask', mask=add(f'fs{j}', 'SolidMask', value=1.0, width=fw, height=fh), left=g, top=g, right=g, bottom=g)
            mask = add(f'cut{j}', 'MaskComposite', destination=mask, source=s, x=fx, y=fy, operation='subtract')
        cur = add('put', 'ImageCompositeMasked', destination=cur, source=back, x=ax, y=ay, resize_source=False, mask=mask)
    out[save]['inputs']['images'] = cur
    used, todo = set(), [save]
    while todo:
        n = todo.pop()
        if n in used: continue
        used.add(n); todo += [x[0] for x in out[n]['inputs'].values() if _link(x)]
    return {k: v for k, v in out.items() if k in used}
