"""V0.4.29 ⚡ Stable 分頁：stable-diffusion.cpp（github.com/leejet/stable-diffusion.cpp）。
用 C/C++（ggml）直接叫 CUDA 跑圖、跑影片，不經過 Python／PyTorch；跟 ComfyUI 完全分開，出錯也不會影響 Comfy 生圖。
- 安裝：使用者按「安裝」才從 GitHub 官方 Releases 抓 Windows CUDA 12 版（sd-…-bin-win-cuda12-x64.zip ＋ cudart-sd-bin-win-cu12-x64.zip），
  解壓到 Data\\sdcpp\\bin。不改系統、不用系統管理員權限；刪掉 Data\\sdcpp 就等於解除安裝。
- 模型：跟 ComfyUI 共用模型資料夾（ComfyUI 已經有的檔直接用，不下載第二份）；缺的用原本的「⬇ 下載模型」排隊。
- 顯示卡只有一張：跑之前等 Comfy 生圖做完、叫 ComfyUI 把模型清出顯示卡（/free）；跑的時候 Comfy 生圖先停著等。
- 一次只跑一個；結果放 Data\\outputs\\stable\\，記錄在 Data\\sdcpp\\results.json（用了幾秒、每步幾秒，方便跟 Comfy 比）。"""
import os, re, json, time, shutil, zipfile, threading, subprocess, urllib.request
from pathlib import Path
import procs

IS_WIN = os.name == 'nt'
REPO = 'leejet/stable-diffusion.cpp'
EXE = 'sd-cli.exe' if IS_WIN else 'sd-cli'
NEG_WAN = ('色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，整体发灰，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，'
           '画得不好的手部，画得不好的脸部，畸形的，毁容的，形态畸形的肢体，手指融合，静止不动的画面，杂乱的背景，三条腿，背景人很多，倒着走')

# 每個「預設」：要哪些模型（每格可以有好幾個候選檔名，ComfyUI 有哪個用哪個；都沒有就下載第一個）＋固定參數
PRESETS = {
    'zimg': {
        'name': '🖼 Z-Image Turbo 文字生圖', 'kind': 'img', 'photo': False,
        'desc': '8 步出一張圖。ComfyUI 也有同一個模型（Comfy 生圖的「Z-Image Turbo 文字生圖」），可以兩邊各跑一次比秒數。',
        'files': [('--diffusion-model', 'diffusion_models', ['z_image_turbo_int8_convrot.safetensors', 'z_image_turbo_bf16.safetensors']),
                  ('--vae', 'vae', ['ae.safetensors']),
                  ('--llm', 'text_encoders', ['qwen_3_4b.safetensors'])],
        'args': ['--cfg-scale', '1.0', '--steps', '8'],
        'sizes': {'sq': (1024, 1024), 'por': (832, 1216), 'lan': (1216, 832)}, 'size': 'por'},
    'fastwan': {
        'name': '⚡ FastWan 5B 影片（3 步，最快）', 'kind': 'vid', 'photo': True,
        'desc': '專門蒸餾成 3 步的 Wan 2.2 5B，可以只打字，也可以給一張照片當第一格。sd.cpp 官方文件用 8GB 顯示卡示範。',
        'files': [('--diffusion-model', 'diffusion_models', ['fastwan2.2_ti2v_5b_fullattn.safetensors']),
                  ('--vae', 'vae', ['wan2.2_vae.safetensors']),
                  ('--t5xxl', 'text_encoders', ['umt5-xxl-encoder-Q8_0.gguf'])],
        'args': ['--sampling-method', 'lcm', '--steps', '3', '--cfg-scale', '1', '--sigmas', '1,0.757,0.522,0'],
        'sizes': {'por': (480, 832), 'lan': (832, 480)}, 'size': 'por'},
    'wan5b': {
        'name': '🎬 Wan 2.2 5B 影片（標準 20 步）', 'kind': 'vid', 'photo': True, 'neg': NEG_WAN,
        'desc': '跟 ComfyUI 官方「Wan 2.2 5B」範本同一個模型檔（ComfyUI 已經有就不用再下載），用來比 C++ 跟 ComfyUI 誰快。',
        'files': [('--diffusion-model', 'diffusion_models', ['wan2.2_ti2v_5B_fp16.safetensors']),
                  ('--vae', 'vae', ['wan2.2_vae.safetensors']),
                  ('--t5xxl', 'text_encoders', ['umt5-xxl-encoder-Q8_0.gguf'])],
        'args': ['--sampling-method', 'euler', '--steps', '20', '--cfg-scale', '6.0'],
        'sizes': {'por': (480, 832), 'lan': (832, 480)}, 'size': 'por'},
    'h3': {
        'name': '🎵 MiniMax H3 影片＋聲音（實驗）', 'kind': 'vid', 'photo': True, 'fps': 24, 'frames': (56, 96, 120), 'tiling': False,
        'desc': '影片和聲音一起生（可以只打字，也可以給照片當第一格）。主模型跟 Comfy 的 H3 共用（19.5GB）；文字模型用小的 P-H3 4B（5.1GB）。⚠ 很大，32GB 記憶體可能卡在邊緣，第一次先選最短的試。',
        'files': [('--diffusion-model', 'diffusion_models', ['minimax_h3_fl2va_pruned_int8_convrot.safetensors']),
                  ('--vae', 'vae', ['minimax_h3_video_vae_int8_convrot.safetensors', 'minimax_h3_video_vae_fp16.safetensors']),
                  ('--audio-vae', 'vae', ['minimax_h3_audio_vae_fp32.safetensors']),
                  ('--llm', 'text_encoders', ['p-h3-image_text_encoder_int8_convrot.safetensors'])],
        'args': ['--cfg-scale', '1.0', '--rng', 'cpu'],
        'sizes': {'por': (480, 864), 'lan': (864, 480)}, 'size': 'por'},
}
FRAMES = (33, 49, 81)                                                          # Wan 要 4n+1 格；16 格／秒 → 2、3、5 秒

# 這些檔下載的地方（加進主程式的 MODEL_SRC，用原本的下載排隊）
MODEL_SRC = {
    'z_image_turbo_int8_convrot.safetensors': ('diffusion_models', 'https://huggingface.co/Comfy-Org/z_image_turbo/resolve/main/split_files/diffusion_models/z_image_turbo_int8_convrot.safetensors', 5.78e9),
    'z_image_turbo_bf16.safetensors': ('diffusion_models', 'https://huggingface.co/Comfy-Org/z_image_turbo/resolve/main/split_files/diffusion_models/z_image_turbo_bf16.safetensors', 11.46e9),
    'ae.safetensors': ('vae', 'https://huggingface.co/Comfy-Org/z_image_turbo/resolve/main/split_files/vae/ae.safetensors', 0.32e9),
    'fastwan2.2_ti2v_5b_fullattn.safetensors': ('diffusion_models', 'https://huggingface.co/FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers/resolve/main/transformer/diffusion_pytorch_model.safetensors', 10.0e9),
    'wan2.2_ti2v_5B_fp16.safetensors': ('diffusion_models', 'https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors', 9.31e9),
    'wan2.2_vae.safetensors': ('vae', 'https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/vae/wan2.2_vae.safetensors', 1.31e9),
    'p-h3-image_text_encoder_int8_convrot.safetensors': ('text_encoders', 'https://huggingface.co/PrunaAI/P-H3-Image-Comfy/resolve/main/text_encoders/p-h3-image_text_encoder_int8_convrot.safetensors', 5.12e9),
    'umt5-xxl-encoder-Q8_0.gguf': ('text_encoders', 'https://huggingface.co/city96/umt5-xxl-encoder-gguf/resolve/main/umt5-xxl-encoder-Q8_0.gguf', 6.04e9),
}

_PROG = re.compile(r'(\d+)/(\d+) - +([\d.]+)(s/it|it/s)')
_ASSET_BIN = re.compile(r'-bin-win-cuda12-x64\.zip$', re.I)
_ASSET_RT = re.compile(r'^cudart-sd-bin-win-cu12-x64\.zip$', re.I)


def _nowin():
    return {'creationflags': 0x08000000} if IS_WIN else {}


def friendly(txt):
    """sd-cli 的錯誤 → 看得懂的話."""
    t = str(txt or '')
    if re.search(r'out of memory|cudaMalloc failed|failed to allocate', t, re.I): return '顯示卡記憶體不夠：改小尺寸或少一點格數再試（ComfyUI 有沒有關掉別的東西？）'
    if re.search(r'no CUDA devices|CUDA driver version is insufficient|cudart64', t, re.I): return 'CUDA 沒找到或顯示卡驅動太舊：更新 NVIDIA 驅動（要支援 CUDA 12），或按「重新安裝」'
    if re.search(r'failed to (open|load|read).*(model|file)|No such file', t, re.I): return '讀不到模型檔：按「⬇ 下載缺的模型」，或檔案還在下載'
    if re.search(r'unknown (option|argument)|invalid argument', t, re.I): return 'sd.cpp 版本跟 ComfyRemote 對不上：按「更新 sd.cpp」，還是不行把畫面截圖給我'
    return t.strip().splitlines()[-1][:300] if t.strip() else '失敗（沒有訊息）'


class SDCPP:
    def __init__(self, engine):
        self.E = engine; self.lock = threading.Lock()
        self.inst = {'state': 'idle', 'msg': '', 'got': 0, 'size': 0}             # 安裝進度
        self.job = None; self.proc = None; self.q = []

    # ---- 路徑
    @property
    def home(self): d = self.E.data / 'sdcpp'; d.mkdir(parents=True, exist_ok=True); return d

    def exe(self):
        b = self.home / 'bin'
        if not b.is_dir(): return None
        for p in b.rglob(EXE): return p
        return None

    def _meta(self):
        try: return json.loads((self.home / 'meta.json').read_text(encoding='utf-8'))
        except Exception: return {}

    def _results(self):
        try: return json.loads((self.home / 'results.json').read_text(encoding='utf-8'))
        except Exception: return []

    def _save_results(self, R):
        tmp = self.home / 'results.tmp'; tmp.write_text(json.dumps(R[:200], ensure_ascii=False), encoding='utf-8'); os.replace(str(tmp), str(self.home / 'results.json'))

    # ---- 模型：在 ComfyUI 的模型資料夾找（所有登記的資料夾都看）
    def _dirs(self, folder):
        out = []
        try:
            st = self.E.comfy_status(cached=True)
            if st.get('ok'):
                import comfy
                fp = comfy.Comfy(st['url']).get_json('/internal/folder_paths', timeout=10).get(folder)
                L = fp[0] if isinstance(fp, list) and fp and isinstance(fp[0], list) else (fp if isinstance(fp, list) else [])
                out += [Path(x) for x in L if isinstance(x, str)]
        except Exception: pass
        try:
            S = json.loads((Path(os.environ.get('APPDATA', '')) / 'Comfy Desktop' / 'settings.json').read_text(encoding='utf-8'))
            out += [Path(x) / folder for x in (S.get('modelsDirs') or []) if isinstance(x, str)]
        except Exception: pass
        try:
            d = self.E._models_dir(folder)
            if d: out.append(Path(d))
        except Exception: pass
        seen = set(); res = []
        for d in out:
            k = str(d).lower()
            if k not in seen: seen.add(k); res.append(d)
        return res

    def find(self, folder, names):
        dirs = self._dirs(folder)
        for nm in names:
            for d in dirs:
                p = d / nm
                if p.is_file(): return p
        return None

    def models(self, key):
        P = PRESETS[key]; out = []
        for flag, folder, names in P['files']:
            p = self.find(folder, names); D = self.E.dl.get(names[0]) or {}
            out.append({'flag': flag, 'folder': folder, 'file': p.name if p else names[0], 'ok': bool(p), 'path': str(p) if p else '',
                        'size': (MODEL_SRC.get(names[0]) or self.E.model_src(names[0]) or (0, 0, 0))[2], 'dl': {k: v for k, v in D.items() if k in ('state', 'msg', 'got', 'size')}})
        return out

    # ---- 狀態
    def info(self):
        e = self.exe(); M = self._meta(); j = self.job
        return {'ok': True, 'installed': bool(e), 'tag': M.get('tag', ''), 'when': M.get('t', 0), 'install': dict(self.inst), 'win': IS_WIN,
                'presets': [{'key': k, 'name': p['name'], 'desc': p['desc'], 'kind': p['kind'], 'photo': p['photo'], 'sizes': list(p['sizes']), 'size': p['size'], 'fps': p.get('fps', 16), 'frames': list(p.get('frames') or FRAMES),
                             'models': self.models(k)} for k, p in PRESETS.items()],
                'frames': FRAMES, 'job': {k: v for k, v in (j or {}).items() if k not in ('log',)} if j else None,
                'log': (j or {}).get('log', [])[-12:] if j else [], 'q': len(self.q), 'results': self._results()[:60]}

    # ---- 安裝／更新（使用者按了才做）
    def install(self):
        with self.lock:
            if self.inst['state'] == 'run': return {'ok': False, 'message': '已經在安裝了'}
            if not IS_WIN: return {'ok': False, 'message': '只做了 Windows 版'}
            self.inst = {'state': 'run', 'msg': '問 GitHub 最新版…', 'got': 0, 'size': 0}
        threading.Thread(target=self._install, name='SdcppInstall', daemon=True).start()
        return {'ok': True, 'message': '開始安裝（約 0.5～1 GB，下載完會自動解壓）'}

    def _get(self, url, dst=None, timeout=60):
        req = urllib.request.Request(url, headers={'User-Agent': 'ComfyRemote', 'Accept': 'application/vnd.github+json' if 'api.github.com' in url else '*/*'})
        r = urllib.request.urlopen(req, timeout=timeout)
        if dst is None:
            with r: return r.read()
        total = int(r.headers.get('Content-Length') or 0); got = 0; t1 = time.time()
        with r, open(dst, 'wb') as f:
            while True:
                if self.inst.get('cancel'): raise InterruptedError
                b = r.read(1 << 20)
                if not b: break
                f.write(b); got += len(b)
                if time.time() - t1 > 0.8: t1 = time.time(); self.inst.update(got=self.inst.get('base', 0) + got)
        if total and got < total: raise RuntimeError('下載不完整（網路斷了？再按一次）')
        return got

    def _install(self):
        t = self.E.task('dl', '⚡ 安裝 stable-diffusion.cpp'); tmp = self.home / '_dl'
        try:
            rel = json.loads(self._get(f'https://api.github.com/repos/{REPO}/releases/latest'))
            A = rel.get('assets') or []
            a_bin = next((a for a in A if _ASSET_BIN.search(a.get('name', ''))), None); a_rt = next((a for a in A if _ASSET_RT.search(a.get('name', ''))), None)
            if not a_bin: raise RuntimeError(f'最新版 {rel.get("tag_name")} 裡找不到 Windows CUDA 版（官方可能還在打包，過一下再按）')
            if tmp.exists(): shutil.rmtree(tmp, ignore_errors=True)
            tmp.mkdir(parents=True, exist_ok=True)
            todo = [a for a in (a_bin, a_rt) if a]; self.inst['size'] = sum(int(a.get('size') or 0) for a in todo); self.inst['base'] = 0
            for a in todo:
                self.inst['msg'] = f'下載 {a["name"]}'; self.E.log.w(f'⚡ sd.cpp：下載 {a["name"]}（{rel.get("tag_name")}）')
                n = self._get(a['browser_download_url'], tmp / a['name'], timeout=120); self.inst['base'] += n; self.inst['got'] = self.inst['base']
            self.inst['msg'] = '解壓中…'; new = self.home / 'bin_new'
            if new.exists(): shutil.rmtree(new, ignore_errors=True)
            new.mkdir()
            with zipfile.ZipFile(tmp / a_bin['name']) as z: z.extractall(new)
            exe = next(iter(new.rglob(EXE)), None)
            if not exe: raise RuntimeError('壓縮檔裡沒有 sd-cli.exe（官方改了打包方式？截圖給我）')
            if a_rt:
                with zipfile.ZipFile(tmp / a_rt['name']) as z:
                    for zi in z.infolist():
                        if zi.is_dir(): continue
                        (exe.parent / Path(zi.filename).name).write_bytes(z.read(zi))   # CUDA 的 dll 放在 sd-cli.exe 旁邊
            self.inst['msg'] = '試跑一下…'
            r = subprocess.run([str(exe), '--help'], cwd=str(exe.parent), capture_output=True, timeout=60, **_nowin())
            out = (r.stdout + r.stderr).decode('utf-8', 'ignore')
            if 'usage' not in out.lower() and '--diffusion-model' not in out: raise RuntimeError('裝好了但打不開：' + friendly(out))
            old = self.home / 'bin'
            if old.exists(): shutil.rmtree(old, ignore_errors=True)
            os.replace(str(new), str(old))
            (self.home / 'meta.json').write_text(json.dumps({'tag': rel.get('tag_name', ''), 't': time.time(), 'asset': a_bin['name']}, ensure_ascii=False), encoding='utf-8')
            self.inst.update(state='done', msg=f'✔ 裝好了（{rel.get("tag_name")}）'); self.E.done(t, 'done', rel.get('tag_name', '')); self.E.log.w(f'⚡ sd.cpp 裝好了：{rel.get("tag_name")}')
        except InterruptedError: self.inst.update(state='idle', msg='已取消'); self.E.done(t, 'stop', '已取消')
        except Exception as ex:
            self.inst.update(state='fail', msg=f'安裝失敗：{ex}'); self.E.done(t, 'fail', str(ex)[:200]); self.E.log.w(f'⚡ sd.cpp 安裝失敗：{ex}')
        finally: shutil.rmtree(tmp, ignore_errors=True); self.inst.pop('cancel', None)

    def uninstall(self):
        if self.job: return {'ok': False, 'message': '正在跑，先停掉'}
        for n in ('bin', 'bin_new', 'meta.json'):
            p = self.home / n
            if p.is_dir(): shutil.rmtree(p, ignore_errors=True)
            elif p.is_file(): p.unlink()
        return {'ok': True, 'message': '已移除 sd.cpp 程式（模型是跟 ComfyUI 共用的，沒有刪）'}

    # ---- 指令
    def build(self, key, prompt, neg='', img_path=None, size='', frames=49, seed=-1, out=None):
        """組 sd-cli 指令（不跑）。模型找不到 → 拋 RuntimeError."""
        P = PRESETS[key]; e = self.exe()
        if not e: raise RuntimeError('還沒安裝 sd.cpp：按上面的「⬇ 安裝」')
        cmd = [str(e)]
        if P['kind'] == 'vid': cmd += ['-M', 'vid_gen']
        for m in self.models(key):
            if not m['ok']: raise RuntimeError(f'還缺模型 {m["file"]}：按「⬇ 下載缺的模型」')
            cmd += [m['flag'], m['path']]
        W, H = P['sizes'].get(size) or P['sizes'][P['size']]
        cmd += ['-p', prompt or 'a photo']
        n = neg if neg else P.get('neg', '')
        if n: cmd += ['-n', n]
        cmd += P['args'] + ['-W', str(W), '-H', str(H), '-s', str(int(seed)), '--offload-to-cpu', '--diffusion-fa']
        if P['kind'] == 'vid':
            FR = P.get('frames') or FRAMES; f = int(frames) if int(frames or 0) in FR else FR[0]
            cmd += ['--video-frames', str(f), '--fps', str(P.get('fps', 16))] + (['--vae-tiling', '--vae-tile-size', '256x256'] if P.get('tiling', True) else [])
            if img_path: cmd += ['-i', str(img_path)]
        cmd += ['-o', str(out or 'out.png'), '-v']
        return cmd, W, H

    # ---- 排隊、跑
    def add(self, d):
        key = d.get('preset')
        if key not in PRESETS: return {'ok': False, 'message': '不認得的預設'}
        P = PRESETS[key]; img = str(d.get('img') or '')
        if img and (not re.fullmatch(r'[^/\\]+', img) or not (self.E.data / 'inputs' / img).is_file()): return {'ok': False, 'message': '照片不見了，重新選一次'}
        if img and not P['photo']: img = ''
        J = {'id': int(time.time() * 1000), 'preset': key, 'name': P['name'], 'prompt': str(d.get('prompt') or '')[:4000], 'neg': str(d.get('neg') or '')[:2000],
             'img': img, 'size': str(d.get('size') or P['size']), 'frames': (lambda f, FR: f if f in FR else FR[0])(int(d.get('frames') or 0), tuple(P.get('frames') or FRAMES)), 'seed': int(d.get('seed') if str(d.get('seed', '')).lstrip('-').isdigit() else -1)}
        if J['seed'] < 0: J['seed'] = int.from_bytes(os.urandom(4), 'little') & 0x7fffffff
        try: self.build(key, J['prompt'], J['neg'], None, J['size'], J['frames'], J['seed'])   # 先檢查一次：沒裝、缺模型就直接講
        except RuntimeError as ex: return {'ok': False, 'message': str(ex)}
        with self.lock:
            self.q.append(J)
            if not getattr(self, '_boss', None) or not self._boss.is_alive():
                self._boss = threading.Thread(target=self._loop, name='SdcppJob', daemon=True); self._boss.start()
        return {'ok': True, 'message': f'排好了（前面還有 {len(self.q) - 1 + (1 if self.job else 0)} 個）'}

    def stop(self):
        with self.lock: self.q.clear()
        p = self.proc
        if p and p.poll() is None:
            try: p.terminate()
            except Exception: pass
            if self.job: self.job['stop'] = True
            return {'ok': True, 'message': '停了'}
        if self.job: self.job['stop'] = True; return {'ok': True, 'message': '停了'}   # 還在等（等 Comfy、等效能調度）的也停得掉
        return {'ok': True, 'message': '沒有在跑'}

    def delete(self, jid):
        R = self._results(); keep = []
        for r in R:
            if str(r.get('id')) == str(jid):
                try: (self.E.data / r['file']).unlink()
                except Exception: pass
            else: keep.append(r)
        self._save_results(keep); return {'ok': True}

    def _loop(self):
        while True:
            with self.lock:
                if not self.q: self.job = None; self.E.sd_busy = False; return
                J = self.q.pop(0); self.job = J
            self.E.sd_busy = True
            try: self._run(J)
            except Exception as ex: self.E.log.err('⚡ sd.cpp 工作'); J.update(state='fail', msg=str(ex))
            finally:
                self.proc = None
                try: import dsplink; dsplink.sd_state('idle')
                except Exception: pass

    def _wait_comfy(self, J):
        """Comfy 生圖還在做 → 等；做完叫 ComfyUI 把模型清出顯示卡."""
        while self.E.gen_active:
            if J.get('stop'): raise InterruptedError
            J['msg'] = f'等 Comfy 生圖做完（還有 {len(self.E.gen_active)} 個在跑）'; time.sleep(3)
        try:
            st = self.E.comfy_status()
            if st.get('ok'):
                import comfy
                C = comfy.Comfy(st['url'])
                for _ in range(600):
                    q = C.queue()
                    if not (q.get('queue_running') or q.get('queue_pending')): break
                    if J.get('stop'): raise InterruptedError
                    J['msg'] = 'ComfyUI 還在跑別的，等它'; time.sleep(3)
                J['msg'] = '叫 ComfyUI 把模型清出顯示卡…'; C.free(); self.E._last_wf = None; time.sleep(2)
        except InterruptedError: raise
        except Exception as ex: self.E.log.w(f'⚡ sd.cpp：清 ComfyUI 記憶體失敗（不影響）：{ex}')

    def _prep_img(self, J, W, H):
        """照片裁成剛好的尺寸（sd.cpp 不會自己裁）."""
        src = self.E.data / 'inputs' / J['img']; ff = self.E._ffmpeg(); dst = self.home / 'in.png'
        if not ff: return src
        r = procs.run([ff, '-v', 'error', '-y', '-i', str(src), '-vf', f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}', '-frames:v', '1', str(dst)],
                           capture_output=True, timeout=120, **_nowin())
        return dst if dst.is_file() and r.returncode == 0 else src

    def _run(self, J):
        P = PRESETS[J['preset']]; od = self.E.data / 'outputs' / 'stable'; od.mkdir(parents=True, exist_ok=True)
        stem = time.strftime('%Y%m%d_%H%M%S') + f'_{J["preset"]}'; vid = P['kind'] == 'vid'
        raw = od / (stem + ('.webm' if vid else '.png'))
        J.update(state='run', msg='準備中…', pct=None, t0=time.time(), log=[], step=0, steps=0, speed='')
        t = self.E.task('gen', f'⚡ Stable：{P["name"]}')
        try:
            import dsplink
            while True:                                                         # V0.4.88 🚦 開始前問效能調度；按了先停就把位子讓給 Comfy
                dsplink.sd_hold(self.E, J); self.E.sd_busy = True
                self._wait_comfy(J)
                if dsplink.sd_gate(self.E, J): break
            W, H = (P['sizes'].get(J['size']) or P['sizes'][P['size']])
            img = self._prep_img(J, W, H) if J['img'] else None
            cmd, W, H = self.build(J['preset'], J['prompt'], J['neg'], img, J['size'], J['frames'], J['seed'], raw)
            self.E.log.w(f'⚡ sd.cpp 開始：{P["name"]} {W}×{H}' + (f' {J["frames"]} 格' if vid else '') + f' seed {J["seed"]}')
            J['msg'] = '載入模型…'; t_start = time.time(); J['t_run'] = t_start; t_first = 0
            self.proc = p = subprocess.Popen(cmd, cwd=str(Path(cmd[0]).parent), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **_nowin()); procs.adopt(p)
            buf = b''; L = J['log']
            while True:
                c = p.stdout.read1(4096) if hasattr(p.stdout, 'read1') else p.stdout.read(256)
                if not c: break
                buf += c
                parts = re.split(rb'[\r\n]', buf); buf = parts.pop()
                for ln in parts:
                    s = ln.decode('utf-8', 'ignore').strip()
                    if not s: continue
                    m = _PROG.search(s)
                    if m:
                        a, b = int(m.group(1)), int(m.group(2))
                        if a >= 1 and not t_first: t_first = time.time()
                        J.update(step=a, steps=b, speed=f'{m.group(3)} {m.group(4)}', pct=round(a * 100 / b) if b else None, msg=f'第 {a}/{b} 步　{m.group(3)} {m.group(4)}')
                        t['pct'] = J['pct']
                        continue
                    L.append(s[:300]); del L[:-80]
                    if re.search(r'decod', s, re.I) and J.get('step') and J['step'] >= J.get('steps', 0): J['msg'] = '解碼成影像…' if not vid else '解碼成影片…'
                    elif re.search(r'load|loading', s, re.I) and not J.get('step'): J['msg'] = '載入模型…'
            rc = p.wait()
            if J.get('stop'): raise InterruptedError
            if J.pop('again', None):                                            # V0.4.98 效能調度叫它馬上停：放回最前面，放行後重跑
                with self.lock: self.q.insert(0, J)
                J.update(state='wait', msg='🚦 效能調度請它馬上停，放行後自己重跑', pct=None); self.E.done(t, 'stop', '效能調度叫停，放回排隊'); return
            if rc != 0 or not raw.is_file(): raise RuntimeError(friendly('\n'.join(L[-15:])))
            secs = time.time() - t_start; fin = raw
            if vid:
                ff = self.E._ffmpeg()
                if ff:
                    mp4 = raw.with_suffix('.mp4')
                    r = procs.run([ff, '-v', 'error', '-y', '-i', str(raw), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(mp4)],
                                       capture_output=True, timeout=600, **_nowin())
                    if r.returncode == 0 and mp4.is_file(): raw.unlink(); fin = mp4
            R = self._results()
            R.insert(0, {'id': J['id'], 't': time.time(), 'preset': J['preset'], 'name': P['name'], 'prompt': J['prompt'], 'img': J['img'], 'w': W, 'h': H,
                         'frames': J['frames'] if vid else 1, 'seed': J['seed'], 'file': 'outputs/stable/' + fin.name, 'secs': round(secs, 1),
                         'load': round((t_first or time.time()) - t_start, 1), 'speed': J.get('speed', ''), 'steps': J.get('steps', 0), 'tag': self._meta().get('tag', '')})
            self._save_results(R)
            J.update(state='done', msg=f'好了，用了 {secs:.0f} 秒'); self.E.done(t, 'done', f'{secs:.0f} 秒'); self.E.log.w(f'⚡ sd.cpp 好了：{fin.name}（{secs:.0f} 秒）')
        except InterruptedError: J.update(state='stop', msg='已停'); self.E.done(t, 'stop', '已停')
        except Exception as ex:
            J.update(state='fail', msg=str(ex)); self.E.done(t, 'fail', str(ex)[:200]); self.E.log.w(f'⚡ sd.cpp 失敗：{ex}')
            R = self._results(); R.insert(0, {'id': J['id'], 't': time.time(), 'preset': J['preset'], 'name': P['name'], 'prompt': J['prompt'], 'fail': str(ex)[:300], 'log': J.get('log', [])[-10:]})
            self._save_results(R)
        finally:
            try: (self.home / 'in.png').unlink()
            except Exception: pass

    def yield_now(self):
        """V0.4.98 中央說要馬上停（now＝1）：正在算的停掉、放回排隊最前面。回有沒有停到."""
        J, p = self.job, self.proc
        if not J or not p or p.poll() is not None or J.get('stop') or J.get('again'): return False
        J['again'] = True
        try: p.terminate()
        except Exception: pass
        return True

    def act(self, d):
        a = d.get('a')
        if a == 'install': return self.install()
        if a == 'cancel_install': self.inst['cancel'] = True; return {'ok': True, 'message': '取消中'}
        if a == 'uninstall': return self.uninstall()
        if a == 'run': return self.add(d)
        if a == 'stop': return self.stop()
        if a == 'del': return self.delete(d.get('id'))
        if a == 'dl':
            key = d.get('preset')
            if key not in PRESETS: return {'ok': False, 'message': '不認得的預設'}
            files = [m['file'] for m in self.models(key) if not m['ok']]
            n = self.E.dl_add(files); return {'ok': True, 'message': f'開始下載 {n} 個模型（放進 ComfyUI 的模型資料夾，兩邊共用）' if n else '沒有要下載的（可能已經在下載）'}
        return {'ok': False, 'message': '不認得的動作'}
