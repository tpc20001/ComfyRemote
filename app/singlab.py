# -*- coding: utf-8 -*-
"""🎤 AI 唱歌實驗室（ComfyRemote V0.4.61）— 獨立的分析程式。

用法（由 ComfyRemote 叫起來，用 ComfyUI 那份 Python 跑，只借它的 torch，不裝任何東西進去）：
  python singlab.py check    --models DIR
  python singlab.py download --models DIR
  python singlab.py run      --models DIR --video V --out OUTDIR --ff FFMPEG [--whisper 1]

所有模型、結果都只放在 ComfyRemote 的 Data\\singlab 裡（跟其他功能完全分開）。
進度寫 OUTDIR\\progress.json；結果寫 OUTDIR\\results.json（每做完一種方法就更新一次）。

方法（每 5 秒一窗、每窗看 10.24 秒）：
  M1 AST（混音）     TikLive V1.4.90 的規則：伴奏大＋沒在講話
  M2 CLAP（混音）    零樣本：「有人在唱歌」「有人在講話」「只有背景音樂」…
  ── 人聲分離（HDemucs）：把伴奏拿掉，只留人聲 ──
  M3 人聲＋伴奏能量  伴奏在、人聲一直有（唱歌是連續的）
  M4 音高穩定（人聲） 唱歌有拉長、穩定的音；講話音高一直滑
  M5 AST（人聲）     人聲單獨聽：唱歌 vs 講話
  M6 CLAP（人聲）    人聲單獨聽：零樣本唱歌 vs 講話
  F  綜合投票        上面方法 ≥ 一半同意
  聲紋               WavLM 聲紋：這段人聲像不像主播講話的聲音（分辨主播唱 vs 背景原唱）
  歌詞／歌名         Whisper 聽分離後的人聲 → lrclib 查歌名
"""
import argparse, json, math, os, subprocess, sys, time, traceback, urllib.parse, urllib.request
from pathlib import Path

SR = 16000; HOP = 5.0; WIN = 10.24
NOWIN = 0x08000000 if os.name == 'nt' else 0
MODELS = {   # 名稱 → (Hugging Face repo, 大約大小 GB, 用途)
    'ast': ('MIT/ast-finetuned-audioset-10-10-0.4593', 0.35, 'AST 聲音分類（唱歌／講話／音樂）'),
    'clap': ('laion/clap-htsat-unfused', 0.62, 'CLAP 零樣本（用一句話描述聲音）'),
    'sv': ('microsoft/wavlm-base-plus-sv', 0.38, 'WavLM 聲紋（是不是同一個人）'),
    'whisper': ('openai/whisper-large-v3-turbo', 1.62, 'Whisper 聽歌詞'),
}
HDEMUCS_URL = 'https://download.pytorch.org/torchaudio/models/hdemucs_high_trained.pt'
METHODS = [('M1', 'AST（混音）', '伴奏大、沒在講話（TikLive V1.4.90 的規則）'), ('M2', 'CLAP（混音）', '零樣本：最像「有人在唱歌」'),
           ('M3', '人聲＋伴奏能量', '分離後：伴奏在、人聲幾乎不斷'), ('M4', '音高穩定（人聲）', '分離後：有拉長、穩定的音'),
           ('M5', 'AST（人聲）', '分離後的人聲：唱歌 > 講話'), ('M6', 'CLAP（人聲）', '分離後的人聲：零樣本唱歌 > 講話'), ('F', '綜合投票', '上面方法一半以上同意')]


# ------------------------------------------------------------------ 共用
class Prog:
    def __init__(self, out): self.p = Path(out) / 'progress.json'; self.t0 = time.time(); self.log = []
    def __call__(self, stage, pct=None, msg=''):
        if msg: self.log = (self.log + [f'{time.strftime("%H:%M:%S")} {msg}'])[-60:]
        tmp = self.p.with_suffix('.tmp')
        tmp.write_text(json.dumps({'stage': stage, 'pct': pct, 'msg': msg, 't': time.time(), 'el': round(time.time() - self.t0), 'log': self.log}, ensure_ascii=False), encoding='utf-8')
        os.replace(tmp, self.p)
        print(json.dumps({'stage': stage, 'pct': pct, 'msg': msg}, ensure_ascii=False), flush=True)


def save(out, R):
    p = Path(out) / 'results.json'; tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(R, ensure_ascii=False), encoding='utf-8'); os.replace(tmp, p)


def probe_dur(ff, video):
    fp = str(Path(ff).with_name('ffprobe' + Path(ff).suffix)) if ff else 'ffprobe'
    try:
        o = subprocess.run([fp, '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', video], capture_output=True, timeout=120, creationflags=NOWIN)
        return float(json.loads(o.stdout)['format']['duration'])
    except Exception: return 0.0


def read_audio(ff, video, sr, ch, np):
    """整支影片的聲音 → float32 陣列（ch＝1：(n,)；2：(2, n)）。"""
    p = subprocess.Popen([ff, '-hide_banner', '-loglevel', 'error', '-i', video, '-vn', '-ac', str(ch), '-ar', str(sr), '-f', 'f32le', 'pipe:1'],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, creationflags=NOWIN)
    b = p.stdout.read(); p.wait()
    a = np.frombuffer(b[:len(b) // (4 * ch) * 4 * ch], np.float32)
    return a.reshape(-1, ch).T.copy() if ch > 1 else a.copy()


def grid(n_samples):
    n = max(1, int(math.ceil(max(0.0, n_samples / SR - WIN) / HOP)) + 1)
    return [round(i * HOP, 1) for i in range(n)]


def win(x, t):
    a = int(t * SR); w = x[a:a + int(WIN * SR)]
    return w


def segs_from(on, T, gap=30.0, minlen=60.0, maxlen=390.0, sm=5, score=None):
    """每窗 0/1 → 一首一首 [(開始, 結束, 平均分)]：前後 sm 窗多數決、中間斷 ≤ gap 秒不斷、≥ minlen 秒才算、太長從中間分數最低處切開."""
    n = len(on)
    if not n: return []
    h = sm // 2; S = [1 if sum(on[max(0, i - h):i + h + 1]) * 2 > len(on[max(0, i - h):i + h + 1]) else 0 for i in range(n)]
    out = []; cur = None
    for i, v in enumerate(S):
        if not v: continue
        t = T[i]
        if cur and t - cur[1] <= gap: cur[1] = t + WIN; cur[2].append(i)
        else:
            if cur: out.append(cur)
            cur = [t, t + WIN, [i]]
    if cur: out.append(cur)
    sc = score or [1.0] * n; R = []
    def split(a, b, I):
        if b - a <= maxlen or len(I) < 6: R.append((a, b, I)); return
        mid = [i for i in I if a + 60 <= T[i] <= b - 60]
        if not mid: R.append((a, b, I)); return
        c = min(mid, key=lambda i: sc[i]); split(a, T[c], [i for i in I if T[i] < T[c]]); split(T[c] + HOP, b, [i for i in I if T[i] > T[c]])
    for a, b, I in out: split(a, b, I)
    return [(round(a, 1), round(b, 1), round(sum(sc[i] for i in I) / max(1, len(I)), 3)) for a, b, I in R if b - a >= minlen]


def pct(v, q):
    s = sorted(v); return s[min(len(s) - 1, max(0, int(len(s) * q)))] if s else 0.0


# ------------------------------------------------------------------ 模型
def hf_dir(models, key): return Path(models) / 'hf' / MODELS[key][0].replace('/', '__')


def have(models, key):
    if key == 'hdemucs': return (Path(models) / 'hdemucs_high_trained.pt').is_file()
    d = hf_dir(models, key)
    if not d.is_dir() or not (d / 'config.json').is_file(): return False
    return any(d.glob('*.safetensors')) or any(d.glob('*.bin'))


def cmd_check(a):
    info = {'python': sys.version.split()[0], 'libs': {}, 'cuda': False, 'gpu': '', 'models': {}}
    for m in ('numpy', 'torch', 'torchaudio', 'transformers', 'huggingface_hub'):
        try: mod = __import__(m); info['libs'][m] = getattr(mod, '__version__', 'ok')
        except Exception as ex: info['libs'][m] = f'沒有（{type(ex).__name__}）'
    try:
        import torch; info['cuda'] = bool(torch.cuda.is_available()); info['gpu'] = torch.cuda.get_device_name(0) if info['cuda'] else ''
    except Exception: pass
    try:
        from torchaudio.models import hdemucs_high  # noqa
        info['libs']['hdemucs'] = 'ok'
    except Exception as ex: info['libs']['hdemucs'] = f'沒有（{type(ex).__name__}）'
    for k, (repo, gb, what) in MODELS.items(): info['models'][k] = {'repo': repo, 'gb': gb, 'what': what, 'ok': have(a.models, k)}
    info['models']['hdemucs'] = {'repo': 'torchaudio HDemucs（MUSDB-HQ＋額外資料）', 'gb': 0.33, 'what': '人聲分離（把伴奏拿掉）', 'ok': have(a.models, 'hdemucs')}
    print(json.dumps(info, ensure_ascii=False))


def cmd_download(a):
    """全部模型一次下載到 models 資料夾（跟 ComfyUI 的模型分開；重新下載一樣的也沒關係）."""
    from huggingface_hub import snapshot_download
    M = Path(a.models); M.mkdir(parents=True, exist_ok=True); P = Prog(M); keys = list(MODELS) + ['hdemucs']
    for i, k in enumerate(keys):
        if have(M, k): P('download', round(100 * (i + 1) / len(keys)), f'✔ {k} 已經有了'); continue
        P('download', round(100 * i / len(keys)), f'⬇ 下載 {k}…')
        try:
            if k == 'hdemucs':
                tmp = M / 'hdemucs_high_trained.pt.part'
                with urllib.request.urlopen(HDEMUCS_URL, timeout=60) as r, open(tmp, 'wb') as f:
                    while True:
                        b = r.read(1 << 20)
                        if not b: break
                        f.write(b)
                os.replace(tmp, M / 'hdemucs_high_trained.pt')
            else:
                from huggingface_hub import HfApi
                fs = HfApi().list_repo_files(MODELS[k][0]); w = ['*.safetensors'] if any(f.endswith('.safetensors') and '/' not in f for f in fs) else ['pytorch_model.bin']   # 有 safetensors 就只拿它，不重複下載
                snapshot_download(MODELS[k][0], local_dir=str(hf_dir(M, k)), allow_patterns=w + ['*.json', '*.txt', '*.model', 'tokenizer*', 'vocab*', 'merges*', 'preprocessor*', 'normalizer*', 'added_tokens*', 'special_tokens*', 'generation_config*'])
            P('download', round(100 * (i + 1) / len(keys)), f'✔ {k} 下載好了')
        except Exception as ex: P('download', round(100 * (i + 1) / len(keys)), f'✖ {k} 下載失敗：{type(ex).__name__}: {ex}')
    P('done', 100, '下載結束')


# ------------------------------------------------------------------ 各方法
def ast_scores(torch, np, models, x, T, dev, prog, tag):
    from transformers import ASTFeatureExtractor, ASTForAudioClassification
    d = str(hf_dir(models, 'ast')); fe = ASTFeatureExtractor.from_pretrained(d); m = ASTForAudioClassification.from_pretrained(d).to(dev).eval()
    if dev == 'cuda': m = m.half()
    lab = m.config.id2label
    G = {'sing': [int(i) for i, v in lab.items() if any(w in v.lower() for w in ('singing', 'choir', 'rapping', 'a capella', 'vocal music')) and 'bowl' not in v.lower()],
         'speech': [int(i) for i, v in lab.items() if v in ('Speech', 'Conversation', 'Narration, monologue', 'Male speech, man speaking', 'Female speech, woman speaking', 'Child speech, kid speaking')],
         'music': [int(i) for i, v in lab.items() if v == 'Music']}
    out = []; B = 16
    for i in range(0, len(T), B):
        ws = [win(x, t) for t in T[i:i + B]]; ws = [w if len(w) > SR else np.zeros(SR, np.float32) for w in ws]
        f = fe(ws, sampling_rate=SR, return_tensors='pt')['input_values'].to(dev)
        with torch.no_grad(): lg = m(f.half() if dev == 'cuda' else f).logits.float()
        p = torch.sigmoid(lg).cpu().numpy()
        for r in p: out.append((float(r[G['sing']].max()), float(r[G['speech']].max()), float(r[G['music']].max())))
        if i % (B * 8) == 0: prog(tag, round(100 * i / len(T)), '')
    del m; torch.cuda.empty_cache() if dev == 'cuda' else None
    return out


CLAP_TXT = ['a person singing a song along with music', 'a person talking', 'a person talking with background music', 'instrumental music without any voice', 'a recording of a singer singing']
CLAP_TXT_V = ['a person singing', 'a person talking', 'silence or noise']


def _feat(o):
    """新版 transformers 的 get_*_features 可能回傳物件 → 拿裡面的向量."""
    if hasattr(o, 'norm'): return o
    for k in ('text_embeds', 'audio_embeds', 'pooler_output'):
        if getattr(o, k, None) is not None: return getattr(o, k)
    return o[0]


def clap_scores(torch, np, models, x, T, dev, prog, tag, texts):
    from transformers import ClapModel, ClapProcessor
    d = str(hf_dir(models, 'clap')); pr = ClapProcessor.from_pretrained(d); m = ClapModel.from_pretrained(d).to(dev).eval()
    with torch.no_grad():
        ti = pr(text=texts, return_tensors='pt', padding=True); te = _feat(m.get_text_features(**{k: v.to(dev) for k, v in ti.items()})); te = te / te.norm(dim=-1, keepdim=True)
    out = []; B = 16; SR48 = 48000
    for i in range(0, len(T), B):
        ws = []
        for t in T[i:i + B]:
            w = win(x, t)
            if len(w) < SR: w = np.zeros(SR, np.float32)
            ws.append(np.interp(np.linspace(0, len(w) - 1, int(len(w) * SR48 / SR)), np.arange(len(w)), w).astype(np.float32))   # CLAP 要 48kHz
        try: ai = pr(audio=ws, sampling_rate=SR48, return_tensors='pt')        # 新版 transformers 叫 audio、舊版叫 audios
        except TypeError: ai = pr(audios=ws, sampling_rate=SR48, return_tensors='pt')
        ai = {k: v for k, v in ai.items() if k in ('input_features', 'is_longer')}
        with torch.no_grad():
            ae = _feat(m.get_audio_features(**{k: v.to(dev) for k, v in ai.items()})); ae = ae / ae.norm(dim=-1, keepdim=True)
            p = torch.softmax((ae @ te.T) * 100.0, dim=-1).cpu().numpy()
        out += [list(map(float, r)) for r in p]
        if i % (B * 8) == 0: prog(tag, round(100 * i / len(T)), '')
    del m; torch.cuda.empty_cache() if dev == 'cuda' else None
    return out


def separate(torch, np, models, ff, video, dev, prog):
    """HDemucs 人聲分離：44.1kHz 立體聲一段 30 秒（前後多 2 秒重疊、丟掉邊緣）→ 人聲、伴奏，各轉成 16kHz 單聲道."""
    import torchaudio
    from torchaudio.models import hdemucs_high
    srcs = ['drums', 'bass', 'other', 'vocals']; m = hdemucs_high(sources=srcs)
    m.load_state_dict(torch.load(str(Path(models) / 'hdemucs_high_trained.pt'), map_location='cpu')); m = m.to(dev).eval()
    SR44 = 44100; mix = read_audio(ff, video, SR44, 2, np); n = mix.shape[1]
    CH = 30 * SR44; OV = 2 * SR44; voc = np.zeros(n, np.float32); acc = np.zeros(n, np.float32)
    for s in range(0, n, CH):
        a = max(0, s - OV); b = min(n, s + CH + OV); seg = torch.from_numpy(mix[:, a:b]).to(dev)
        ref = seg.mean(0); mu, sd = ref.mean(), ref.std() + 1e-8
        with torch.no_grad(): y = m(((seg - mu) / sd)[None])[0] * sd + mu   # (4, 2, t)
        y = y.mean(1).float().cpu().numpy(); k0 = s - a; k1 = k0 + min(CH, n - s)
        voc[s:s + (k1 - k0)] = y[3, k0:k1]; acc[s:s + (k1 - k0)] = (y[0] + y[1] + y[2])[k0:k1]
        prog('sep', round(100 * s / n), '')
    del m; torch.cuda.empty_cache() if dev == 'cuda' else None
    rs = lambda z: torchaudio.functional.resample(torch.from_numpy(z), SR44, SR).numpy()
    return rs(voc), rs(acc)


def rms_db(z, np, frame=1600):
    n = len(z) // frame
    if n <= 0: return np.zeros(0)
    f = z[:n * frame].reshape(n, frame); return 10 * np.log10((f * f).mean(1) + 1e-10)


def energy_feats(np, voc, acc, T):
    """每窗：伴奏 dB、人聲 dB、人聲「有聲」的比例（100ms 一格，比人聲底噪高 12 dB 的格數）."""
    vd = rms_db(voc, np); ad = rms_db(acc, np); floor = np.percentile(vd, 10) if len(vd) else -80
    out = []
    for t in T:
        i0 = int(t * 10); i1 = i0 + int(WIN * 10); v = vd[i0:i1]; a = ad[i0:i1]
        if not len(v): out.append((-80.0, -80.0, 0.0)); continue
        out.append((float(np.median(a)), float(np.median(v)), float((v > floor + 12).mean())))
    return out


def pitch_feats(torch, np, voc, T, dev):
    """人聲音高（簡化 YIN，40ms 一格）→ 每窗：有音高的比例、「穩定的長音」佔有聲格的比例."""
    fr = 640; hop = 320; n = (len(voc) - fr) // hop
    if n <= 0: return [(0.0, 0.0)] * len(T)
    X = torch.from_numpy(voc).to(dev).unfold(0, fr, hop)[:n].float()
    lo, hi = SR // 1000, SR // 70                                              # 70～1000 Hz
    F0 = np.zeros(n, np.float32); B = 1024
    for s in range(0, n, B):
        x = X[s:s + B]; x = x - x.mean(1, keepdim=True); e = (x * x).sum(1)
        W = fr // 2; d = torch.stack([((x[:, :W] - x[:, tau:tau + W]) ** 2).sum(1) for tau in range(lo, min(hi, fr - W))], 1)
        cm = d / (torch.cumsum(d, 1) / torch.arange(1, d.shape[1] + 1, device=d.device) + 1e-9)
        mn, ix = cm.min(1); f0 = SR / (ix.float() + lo)
        ok = (mn < 0.25) & (e > 1e-4); F0[s:s + B] = torch.where(ok, f0, torch.zeros_like(f0)).cpu().numpy()
    st = np.zeros(n, np.float32)                                               # 穩定：跟前一格差 < 0.5 半音、連續 ≥ 6 格（240ms）
    run = 0
    for i in range(1, n):
        if F0[i] > 0 and F0[i - 1] > 0 and abs(12 * math.log2(F0[i] / F0[i - 1])) < 0.5: run += 1
        else:
            if run >= 6: st[i - run - 1:i] = 1
            run = 0
    out = []
    for t in T:
        i0 = int(t * SR / hop); i1 = i0 + int(WIN * SR / hop); f = F0[i0:i1]; s_ = st[i0:i1]
        vo = float((f > 0).mean()) if len(f) else 0.0; out.append((vo, float(s_.sum() / max(1, (f > 0).sum()))))
    return out


def sv_embed(torch, np, models, voc, T, idx, dev):
    from transformers import AutoFeatureExtractor, WavLMForXVector
    d = str(hf_dir(models, 'sv')); fe = AutoFeatureExtractor.from_pretrained(d); m = WavLMForXVector.from_pretrained(d).to(dev).eval()
    E = {}
    for i in idx:
        w = win(voc, T[i])
        if len(w) < SR: continue
        f = fe([w], sampling_rate=SR, return_tensors='pt')
        with torch.no_grad(): e = m(**{k: v.to(dev) for k, v in f.items()}).embeddings[0]
        E[i] = torch.nn.functional.normalize(e, dim=-1).cpu().numpy()
    del m; torch.cuda.empty_cache() if dev == 'cuda' else None
    return E


def whisper_lyrics(torch, np, models, voc, segs, dev, prog):
    from transformers import pipeline
    d = str(hf_dir(models, 'whisper'))
    asr = pipeline('automatic-speech-recognition', model=d, torch_dtype=torch.float16 if dev == 'cuda' else torch.float32, device=0 if dev == 'cuda' else -1)
    out = []
    for k, s in enumerate(segs):
        a, b = s['a'], s['b']; w = voc[int(a * SR):int(b * SR)]
        try: r = asr({'raw': w, 'sampling_rate': SR}, chunk_length_s=30, batch_size=4, return_timestamps=False, generate_kwargs={'task': 'transcribe'}); txt = (r.get('text') or '').strip()
        except Exception as ex: txt = f'（聽不出來：{type(ex).__name__}）'
        out.append(txt); prog('lyrics', round(100 * (k + 1) / max(1, len(segs))), f'🎵 第 {k + 1}/{len(segs)} 首：{txt[:30]}')
    del asr; torch.cuda.empty_cache() if dev == 'cuda' else None
    return out


def lrclib(text):
    """歌詞 → lrclib 查歌名：拿最長的 3 句各查一次，同一首出現最多次的勝出；回傳 (歌名, 歌手, 對到的句數)."""
    import re
    lines = [x.strip() for x in re.split(r'[，。,.!?！？\n ]+', text or '') if len(x.strip()) >= 5]
    lines = sorted(set(lines), key=len, reverse=True)[:3]; votes = {}
    for q in lines:
        try:
            with urllib.request.urlopen('https://lrclib.net/api/search?q=' + urllib.parse.quote(q[:60]), timeout=15) as r: R = json.loads(r.read().decode('utf-8'))
        except Exception: R = []
        for it in (R or [])[:5]:
            k = (it.get('trackName') or '', it.get('artistName') or '')
            if k[0]: votes[k] = votes.get(k, 0) + 1
        time.sleep(1.1)
    if not votes: return ('', '', 0)
    (nm, art), v = max(votes.items(), key=lambda kv: kv[1]); return (nm, art, v)


# ------------------------------------------------------------------ 主流程
def cmd_run(a):
    import numpy as np
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); P = Prog(out)
    R = {'v': 1, 'video': Path(a.video).name, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'methods': {}, 'err': {}, 'sec': {}, 'final': [], 'grid': []}
    def step(key, name):
        t0 = time.time(); P(key, 0, f'▶ {name}'); return t0
    def done(key, t0, name):
        R['sec'][key] = round(time.time() - t0, 1); save(out, R); P(key, 100, f'✔ {name}（{R["sec"][key]:.0f} 秒）')
    def fail(key, name, ex):
        R['err'][key] = f'{type(ex).__name__}: {ex}'; save(out, R); P(key, None, f'✖ {name} 失敗：{R["err"][key][:200]}')
        (out / f'err_{key}.txt').write_text(traceback.format_exc(), encoding='utf-8')
    try:
        import torch
        dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    except Exception as ex:
        R['err']['torch'] = f'{type(ex).__name__}: {ex}'; save(out, R); P('done', 100, '✖ 沒有 torch，跑不了'); return
    R['dev'] = dev; t0 = step('audio', '抽聲音（16kHz 單聲道）')
    x = read_audio(a.ff, a.video, SR, 1, np); R['dur'] = round(len(x) / SR, 1); T = grid(len(x)); R['grid'] = [T[0], HOP, len(T)]
    done('audio', t0, f'抽聲音：{R["dur"] / 60:.1f} 分鐘、{len(T)} 窗')
    ON = {}; SC = {}
    def put(key, on, sc, extra=None):
        on = [1 if v else 0 for v in on]; ON[key] = on; SC[key] = sc
        R['methods'][key] = {'on': ''.join(map(str, on)), 'segs': segs_from(on, T, score=sc), 'sc': [round(float(s), 3) for s in sc]}
        if extra: R['methods'][key].update(extra)
    # M1 AST 混音
    try:
        t0 = step('M1', 'M1 AST（混音）'); A = ast_scores(torch, np, a.models, x, T, dev, P, 'M1')
        put('M1', [(mu >= 0.6 and sp <= 0.3) or (sg >= 0.2 and sp <= 0.35 and mu >= 0.45) for sg, sp, mu in A], [mu - sp for sg, sp, mu in A], {'raw': [[round(v, 3) for v in r] for r in A]})
        done('M1', t0, 'M1 AST（混音）')
    except Exception as ex: fail('M1', 'M1 AST（混音）', ex); A = None
    # M2 CLAP 混音
    try:
        t0 = step('M2', 'M2 CLAP（混音）'); C = clap_scores(torch, np, a.models, x, T, dev, P, 'M2', CLAP_TXT)
        put('M2', [max(range(len(r)), key=lambda j: r[j]) in (0, 4) for r in C], [r[0] + r[4] for r in C]); done('M2', t0, 'M2 CLAP（混音）')
    except Exception as ex: fail('M2', 'M2 CLAP（混音）', ex)
    # 人聲分離
    voc = acc = None
    try:
        t0 = step('sep', '人聲分離（HDemucs）'); voc, acc = separate(torch, np, a.models, a.ff, a.video, dev, P)
        n = min(len(voc), len(x)); voc, acc = voc[:n], acc[:n]
        try:   # 存一份人聲（16kHz）給使用者聽
            import wave
            with wave.open(str(out / 'vocals_16k.wav'), 'wb') as w_: w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(SR); w_.writeframes((np.clip(voc, -1, 1) * 32767).astype(np.int16).tobytes())
        except Exception: pass
        done('sep', t0, '人聲分離')
    except Exception as ex: fail('sep', '人聲分離（HDemucs）', ex)
    if voc is not None:
        try:
            t0 = step('M3', 'M3 人聲＋伴奏能量'); E = energy_feats(np, voc, acc, T); ad = [e[0] for e in E]; thr = pct(ad, 0.35)
            put('M3', [e[0] >= thr and e[2] >= 0.55 for e in E], [e[2] for e in E], {'raw': [[round(v, 2) for v in e] for e in E]}); done('M3', t0, 'M3 人聲＋伴奏能量')
        except Exception as ex: fail('M3', 'M3 人聲＋伴奏能量', ex); E = None
        try:
            t0 = step('M4', 'M4 音高穩定（人聲）'); PF = pitch_feats(torch, np, voc, T, dev)
            put('M4', [vo >= 0.35 and st >= 0.35 for vo, st in PF], [st for vo, st in PF], {'raw': [[round(v, 3) for v in r] for r in PF]}); done('M4', t0, 'M4 音高穩定（人聲）')
        except Exception as ex: fail('M4', 'M4 音高穩定（人聲）', ex)
        try:
            t0 = step('M5', 'M5 AST（人聲）'); AV = ast_scores(torch, np, a.models, voc, T, dev, P, 'M5')
            put('M5', [sg >= 0.25 and sg >= sp * 0.8 for sg, sp, mu in AV], [sg - sp for sg, sp, mu in AV], {'raw': [[round(v, 3) for v in r] for r in AV]}); done('M5', t0, 'M5 AST（人聲）')
        except Exception as ex: fail('M5', 'M5 AST（人聲）', ex); AV = None
        try:
            t0 = step('M6', 'M6 CLAP（人聲）'); CV = clap_scores(torch, np, a.models, voc, T, dev, P, 'M6', CLAP_TXT_V)
            put('M6', [r[0] > r[1] and r[0] >= 0.5 for r in CV], [r[0] - r[1] for r in CV]); done('M6', t0, 'M6 CLAP（人聲）')
        except Exception as ex: fail('M6', 'M6 CLAP（人聲）', ex)
    # F 綜合投票
    K = [k for k in ('M1', 'M2', 'M3', 'M4', 'M5', 'M6') if k in ON]
    if K:
        need = max(2, (len(K) + 1) // 2); V = [sum(ON[k][i] for k in K) for i in range(len(T))]
        put('F', [v >= need for v in V], [v / len(K) for v in V], {'need': need, 'of': len(K)})
    # 聲紋：主播講話的聲音 vs 每首的人聲
    fin = [{'a': s[0], 'b': s[1], 'score': s[2]} for s in (R['methods'].get('F') or {}).get('segs', [])]
    if voc is not None and fin:
        try:
            t0 = step('sv', '聲紋（主播本人？）')
            talk = [i for i in range(len(T)) if (AV and AV[i][1] >= 0.5 and AV[i][0] < 0.1) or (not AV and A and A[i][1] >= 0.5)]
            talk = talk[::max(1, len(talk) // 40)][:40]
            sing = {j: [i for i in range(len(T)) if f['a'] <= T[i] <= f['b'] - WIN][::2][:12] for j, f in enumerate(fin)}
            Em = sv_embed(torch, np, a.models, voc, T, sorted(set(talk) | {i for L in sing.values() for i in L}), dev)
            prof = np.mean([Em[i] for i in talk if i in Em], 0) if any(i in Em for i in talk) else None
            if prof is not None:
                prof = prof / (np.linalg.norm(prof) + 1e-9)
                for j, f in enumerate(fin):
                    s_ = [float(Em[i] @ prof) for i in sing[j] if i in Em]; f['sim'] = round(float(np.median(s_)), 3) if s_ else None
                if E:
                    for f in fin:
                        I = [i for i in range(len(T)) if f['a'] <= T[i] <= f['b'] - WIN]; f['vr'] = round(float(np.median([E[i][1] - E[i][0] for i in I])), 1) if I else None   # 人聲比伴奏大幾 dB（主播麥克風通常比較大聲）
            R['talk_n'] = len(talk); done('sv', t0, '聲紋')
        except Exception as ex: fail('sv', '聲紋', ex)
    # Whisper 歌詞 → 歌名
    if voc is not None and fin and str(a.whisper) != '0':
        try:
            t0 = step('lyrics', 'Whisper 聽歌詞'); L = whisper_lyrics(torch, np, a.models, voc, fin, dev, P)
            for f, txt in zip(fin, L): f['lyrics'] = txt[:400]
            done('lyrics', t0, 'Whisper 聽歌詞')
            t0 = step('song', '查歌名（lrclib）')
            for k, f in enumerate(fin):
                nm, art, v = lrclib(f.get('lyrics') or ''); f['song'] = nm; f['art'] = art; f['hits'] = v
                P('song', round(100 * (k + 1) / len(fin)), f'🔎 第 {k + 1} 首：{nm or "查不到"}')
            done('song', t0, '查歌名')
        except Exception as ex: fail('lyrics', 'Whisper／查歌名', ex)
    R['final'] = fin; R['finished'] = time.strftime('%Y-%m-%d %H:%M:%S'); save(out, R); P('done', 100, f'全部做完：綜合判斷 {len(fin)} 首')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['check', 'download', 'run']); ap.add_argument('--models', required=True)
    ap.add_argument('--video', default=''); ap.add_argument('--out', default=''); ap.add_argument('--ff', default='ffmpeg'); ap.add_argument('--whisper', default='1')
    a = ap.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        try: sys.stdout.reconfigure(encoding='utf-8')
        except Exception: pass
    {'check': cmd_check, 'download': cmd_download, 'run': cmd_run}[a.cmd](a)


if __name__ == '__main__': main()
