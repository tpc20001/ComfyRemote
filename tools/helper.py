#!/usr/bin/env python3
# ComfyRemote 幫手小程式（放在 4080 上跑）。V0.4.79
# 作用：一直去問 3060 的 ComfyRemote 有沒有「下載模型」的工作，有就自己連外網（Hugging Face）
#       把模型抓到這台 ComfyUI 的 models 資料夾，邊下載邊回報進度。照片／影片不經過這裡。
#
# 怎麼用（在 4080 的 ComfyUI 資料夾，跟 run_nvidia_gpu.bat 同一層，存成 run_dl_helper.bat）：
#   .\python_embeded\python.exe -s helper.py --cr http://<3060的Tailscale位址>:8561 --key <通關密語>
#   （--cr 和 --key 在手機「🖥 兩台GPU」頁面最下面會給你，一鍵複製整行）
# 只用 Python 內建的東西，不用另外裝套件。
import argparse, json, os, sys, time, urllib.request, urllib.parse, ssl

def log(*a): print('[幫手]', *a, flush=True)

def find_models(given):
    if given: return given
    here = os.path.dirname(os.path.abspath(__file__))
    for c in (os.path.join(here, 'ComfyUI', 'models'), os.path.join(here, 'models')):
        if os.path.isdir(c): return c
    return os.path.join(here, 'ComfyUI', 'models')   # 還是回這個，下載時會自己建資料夾

def api(cr, path, data=None, key=None, timeout=30):
    url = cr.rstrip('/') + path
    if data is None and key is not None:
        url += ('&' if '?' in url else '?') + urllib.parse.urlencode({'key': key})
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, headers={'Content-Type': 'application/json'} if body else {})
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        return json.loads(r.read().decode('utf-8') or '{}')

def download(url, dest, on_prog):
    """邊下載邊回報；中斷過會從斷點續傳（.part）。"""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + '.part'
    have = os.path.getsize(part) if os.path.exists(part) else 0
    req = urllib.request.Request(url)
    if have: req.add_header('Range', f'bytes={have}-')
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=60, context=ctx) as r:
        total = int(r.headers.get('Content-Length') or 0) + have
        if r.status == 200: have = 0  # 伺服器不支援續傳，從頭來
        mode = 'ab' if have else 'wb'
        last = 0
        with open(part, mode) as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk: break
                f.write(chunk); have += len(chunk)
                if time.time() - last > 2:
                    on_prog(have, total); last = time.time()
    os.replace(part, dest)

def do_job(cr, key, models, job):
    files = job.get('files') or []; jid = job['id']; n = len(files)
    log(f'拿到下載工作，共 {n} 個檔')
    for i, f in enumerate(files):
        name, folder = f['name'], f['folder']
        dest = os.path.join(models, folder, name)
        if os.path.exists(dest):
            log(f'[{i+1}/{n}] 已經有了，跳過：{name}')
            api(cr, '/api/hwork', {'key': key, 'id': jid, 'data': {'done': i + 1, 'total': n, 'now': name, 'pct': 100}})
            continue
        log(f'[{i+1}/{n}] 下載 {name} → models/{folder}')
        def prog(have, total, i=i, name=name):
            pct = int(have * 100 / total) if total else 0
            api(cr, '/api/hwork', {'key': key, 'id': jid, 'data': {'done': i, 'total': n, 'now': f'{name}（{pct}%）', 'pct': pct}})
        try:
            download(f['url'], dest, prog)
        except Exception as ex:
            msg = f'{name}：{ex}'; log('下載失敗：', msg)
            api(cr, '/api/hwork', {'key': key, 'id': jid, 'data': {'err': msg[:200], 'done': i, 'total': n}})
            return
        api(cr, '/api/hwork', {'key': key, 'id': jid, 'data': {'done': i + 1, 'total': n, 'now': name, 'pct': 100}})
    api(cr, '/api/hwork', {'key': key, 'id': jid, 'data': {'state': 'done', 'done': n, 'total': n, 'now': '全部好了', 'pct': 100}})
    log('這個下載工作做完了')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cr', required=True, help='3060 的 ComfyRemote 網址，例如 http://100.x.x.x:8561')
    ap.add_argument('--key', required=True, help='通關密語（手機「🖥 兩台GPU」頁面給）')
    ap.add_argument('--models', default='', help='這台 ComfyUI 的 models 資料夾（不填會自己找）')
    ap.add_argument('--every', type=float, default=5.0, help='幾秒問一次')
    a = ap.parse_args()
    models = find_models(a.models)
    log('連回', a.cr, '；模型放到', models)
    while True:
        try:
            job = api(a.cr, '/api/hwork', key=a.key)
            if job and job.get('kind') == 'download':
                do_job(a.cr, a.key, models, job)
            else:
                time.sleep(a.every)
        except KeyboardInterrupt:
            log('結束'); return
        except Exception as ex:
            log('連不到 3060 或出錯，等一下再試：', str(ex)[:120]); time.sleep(a.every * 2)

if __name__ == '__main__':
    main()
