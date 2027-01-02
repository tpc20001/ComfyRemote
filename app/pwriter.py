"""V0.5.19 ✍ 幫我寫：一句簡短的中文 → 5～10 種更完整的寫法（中文＋英文），使用者挑一個.

用 ComfyUI 內建的 Generate Text 節點＋原本就有的 Qwen3-VL 文字模型（跟 Qwen 2.1、FLUX 3 共用），不用另外裝東西、不上網。不准 import Qt。"""
import random, re, threading, time, uuid

import comfy

STYLES = {'': '', 'hdr': '偏 HDR 的真實攝影感：亮部和暗部都有細節、明暗層次豐富、色彩自然不過飽和。', 'sun': '陽光感：光從哪裡進來、光束、落在地上和人身上的光影、空氣裡的微粒。',
          'film': '電影感：鏡頭、景深、色調、光比和氛圍。', 'day': '自然日常感：像手機或相機隨手拍的真實照片，不誇張。'}


def ask(text, n, style=''):
    return (f'你是專業攝影師，也是圖片生成的提示詞寫手。使用者要改一張現有的照片，下面是他簡短的說明。請寫出 {n} 種不同的完整寫法，每一種的光線方向、質感或空間感要明顯不一樣，讓他挑。\n'
            f'使用者的說明：「{text}」\n'
            + (f'風格：{STYLES[style]}\n' if STYLES.get(style) else '')
            + '規則：保留他原本的意思；寫看得到的具體畫面（光源、方向、顏色、明暗、空氣、材質），不要寫抽象的形容。'
            '不要描述人的長相、髮型、身材、衣服和姿勢，也不要增加人物或換地點，除非他有說。每一種中文 35～70 字，用台灣的繁體中文；後面接意思一樣的英文。\n'
            f'只輸出 {n} 行，不要標題和說明，每行格式：\n編號. 中文 || English')


def parse(t, n):
    """一行一種：「1. 中文 || English」。模型偶爾換行或漏編號，也盡量讀得出來."""
    t = re.sub(r'<think>.*?</think>', '', str(t or ''), flags=re.S); t = re.sub(r'\n\s*(\|\|)', r' \1', t); t = re.sub(r'(\|\|)\s*\n\s*', r'\1 ', t); out = []
    for l in t.split('\n'):
        l = re.sub(r'^[\s*#\-]*(?:\d{1,2}\s*[.、)）:：]\s*)?', '', l).strip().strip('*').strip()
        if '||' not in l: continue
        zh, en = [x.strip().strip('「」"“”* ').strip() for x in l.split('||', 1)]; zh = re.sub(r'^中文\s*[:：]\s*', '', zh); en = re.sub(r'^English\s*[:：]\s*', '', en, flags=re.I)
        if len(re.findall(r'[\u4e00-\u9fff]', zh)) < 6 or zh in [o['zh'] for o in out]: continue
        out.append({'zh': zh[:300], 'en': en[:700]})
    return out[:n]


WEAR = ('仔細看這張圖，只描述圖中角色身上的穿戴，給換衣服用。寫出 {n} 種不同的寫法：第 1 種抓重點、第 2 種把顏色、材質、圖案和細節寫完整、第 3 種從頭到腳一件一件寫。\n'
        '要寫：這是什麼服裝（例如聖誕裝、水手服、盔甲）、頭上戴的、脖子、上身、手、下身、腳，每一件的顏色、材質、邊緣和裝飾。看不清楚或看不到的就不要寫，不要用猜的。'
        '不要寫臉、髮型、身材、姿勢、背景，也不要寫「圖中」「這個人」。每種 40～110 字，用台灣的繁體中文，用逗號隔開，不要換行。\n'
        '只輸出 {n} 行，不要標題和說明，每行格式：\n編號. 描述')


def parse_wear(t, n):
    t = re.sub(r'<think>.*?</think>', '', str(t or ''), flags=re.S); out = []
    for l in t.split('\n'):
        m = re.match(r'^[\s*#\-]*\d{1,2}\s*[.、)）:：]\s*(.+)$', l)
        if not m: continue
        zh = re.sub(r'\*\*', '', m.group(1)).strip(); zh = re.sub(r'^(?:描述|抓重點|重點|完整|詳細|從頭到腳)\s*[:：]\s*', '', zh); zh = re.sub(r'\s*[。；\n]+\s*', '，', zh).strip('，、「」"“” ')
        if len(re.findall(r'[\u4e00-\u9fff]', zh)) >= 8 and zh not in [o['zh'] for o in out]: out.append({'zh': zh[:400]})
    return out[:n]


def graph(fn, typ, text, n, style, get, seed=None, img=''):
    g = {'1': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': fn, 'type': typ, 'device': 'default'}},
         '2': {'class_type': 'TextGenerateV2', 'inputs': {'clip': ['1', 0], 'prompt': ask(text, n, style), 'max_length': 260 * n + 200, 'sampling_mode': 'on', 'sampling_mode.temperature': 0.8, 'sampling_mode.top_k': 40, 'sampling_mode.top_p': 0.92,
                                                          'sampling_mode.min_p': 0.0, 'sampling_mode.repetition_penalty': 1.05, 'sampling_mode.presence_penalty': 0.0, 'sampling_mode.seed': random.randint(1, 2 ** 31) if seed is None else seed, 'thinking': False, 'use_default_template': True}}}
    if img: g['4'] = {'class_type': 'LoadImage', 'inputs': {'image': img}}; g['2']['inputs'].update({'images.image1': ['4', 0], 'prompt': WEAR.format(n=n), 'max_length': 320 * n + 100, 'sampling_mode.temperature': 0.4})   # V0.5.21 看衣服圖寫穿著
    if get('PreviewAny'): g['3'] = {'class_type': 'PreviewAny', 'inputs': {'source': ['2', 0]}}
    return g


def machines(E, m=''):
    """哪一台寫：指定的先；沒指定就這台閒著用這台，在忙就換 4080."""
    H = [(h['url'], str(h.get('name') or '4080')) for h in E.helpers_status() if h.get('online') and h.get('on', True) is not False]; st = E.comfy_status(); loc = [(st['url'], '3060')] if st.get('ok') else []
    if m == 'local': return loc
    if m: return [x for x in H if x[0] == m] or loc
    return H + loc if any(not J.get('helper') for J in list(E.gen_active.values())) else loc + H


def write(E, text, n=5, style='', m='', timeout=300, img=''):
    why = []
    for url, nm in machines(E, m):
        try:
            C = comfy.Comfy(url); get = E._obj_info(C)
            if not get('TextGenerateV2'): why.append(f'{nm} 的 ComfyUI 太舊，沒有「Generate Text」節點，先更新 ComfyUI'); continue
            fn, typ = E._vcloth_cap_model(get); opts = comfy._spec(get('CLIPLoader'), 'clip_name'); opts = opts[0] if isinstance(opts[0], list) else (opts[1] or {}).get('options')
            if isinstance(opts, list):
                real = fn if fn in opts else E._model_alt(fn, opts)
                if not real: why.append(f'{nm} 沒有寫字用的模型（{fn}）；先用一次「兩張圖合併（Qwen 2.1 省顯存）」，它會一起下載'); continue
                fn = real if isinstance(real, str) else fn
            pid = C.queue_prompt(graph(fn, typ, text, n, style, get, img=C.upload('cr_' + img, (E.data / 'inputs' / img).read_bytes()) if img else ''), 'cr-pw-' + uuid.uuid4().hex[:6]); t0 = time.time()
            while time.time() - t0 < timeout:
                time.sleep(.5); H = C.history(pid)
                if not H: continue
                s = H.get('status') or {}
                if s.get('status_str') == 'error':
                    why.append(f'{nm}：' + next((str((x[1] or {}).get('exception_message') or '')[:160] for x in s.get('messages') or [] if isinstance(x, list) and len(x) > 1 and x[0] == 'execution_error'), 'ComfyUI 回報錯誤')); break
                txt = E._hist_text(H)
                if not txt and not s.get('completed') and s.get('status_str') != 'success': continue
                L = (parse_wear if img else parse)(txt, n)
                if L: return {'ok': True, 'items': L, 'by': nm}
                why.append(f'{nm} 寫出來的格式讀不懂，再按一次'); break
            else:
                C.cancel(pid); why.append(f'{nm} 等太久（ComfyUI 在忙別的）')
        except Exception as ex: why.append(f'{nm}：{ex}')
    return {'ok': False, 'message': '；'.join(why) or 'ComfyUI 沒開，先打開 ComfyUI'}


def start(E, text, n, style, m, img=''):
    """背景跑，手機拿編號來問進度（第一次要載模型，可能要一兩分鐘）."""
    J = E.__dict__.setdefault('_pw_jobs', {}); now = time.time()
    for k in [k for k, v in list(J.items()) if now - v['t'] > 1800]: J.pop(k, None)
    if any(not v.get('res') for v in J.values()): return {'ok': False, 'message': '上一次還在寫，等它一下'}
    k = uuid.uuid4().hex[:10]; J[k] = {'t': now}
    def go():
        try: r = write(E, text, n, style, m, **({'img': img} if img else {}))
        except Exception as ex: E.log.err('幫我寫提示詞'); r = {'ok': False, 'message': str(ex)}
        J[k]['res'] = r
    threading.Thread(target=go, name='PWrite', daemon=True).start(); return {'ok': True, 'id': k}


def poll(E, k):
    v = E.__dict__.get('_pw_jobs', {}).get(k)
    if not v: return {'ok': False, 'message': '找不到這次的結果，再按一次'}
    return v.get('res') or {'ok': True, 'busy': True, 'sec': int(time.time() - v['t'])}
