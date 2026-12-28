"""V0.5.03 📁 共用資料夾：照片存在這台電腦的 Data\\shared，每支手機、平板、電腦打開 ComfyRemote 看到的都是同一份. 沒有 Qt（縮圖用 core.gen_thumb）.

- 真的資料夾，最多三層；電腦上用檔案總管丟檔案進去也看得到。
- 刪掉的先搬到 Data\\shared_trash（回收桶），還得回來；30 天後才真的清掉。
- 衣服庫、人物庫也列在最上層（只能看、只能用，不能在這裡改）。
- 名字、路徑一律在這裡檢查，跑不出 Data\\shared。
"""
import hashlib
import json
import os
import re
import shutil
import time
import uuid
from pathlib import Path

DEPTH = 3
EXT = ('.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp')
FIRST = ('人物', '服裝', '風景', '樂器')
KEEP_DAYS = 30
_RES = {'con', 'prn', 'aux', 'nul'} | {f'{a}{i}' for a in ('com', 'lpt') for i in range(1, 10)}


class ShelfError(Exception): pass


class Dup(ShelfError):
    """一模一樣的照片已經在裡面了（where＝在哪）."""
    def __init__(self, where): super().__init__('這張已經有了：' + where); self.where = where


def clean(name, n=40):
    """資料夾／檔名：拿掉 Windows 不准的字、前後空白和句點。不能用的丟例外."""
    s = re.sub(r'[\x00-\x1f\\/:*?"<>|]', '', str(name or '')).strip(' .')
    if len(s) > n: a, b = os.path.splitext(s); s = a[:max(1, n - len(b))].rstrip(' .') + b if len(b) <= 6 else s[:n].rstrip(' .')
    if not s or s.split('.')[0].lower() in _RES: raise ShelfError('這個名字不能用，換一個')
    return s


class Shelf:
    def __init__(self, E):
        self.E = E; self.root = Path(E.data) / 'shared'; self.bin = Path(E.data) / 'shared_trash'
        if not self.root.exists():
            for d in FIRST: (self.root / d).mkdir(parents=True, exist_ok=True)
        self.bin.mkdir(parents=True, exist_ok=True)

    # ---- 路徑
    def path(self, rel, need=None):
        """'服裝/上衣' → 真的路徑。need：'d' 要是資料夾、'f' 要是照片."""
        parts = [p for p in str(rel or '').replace('\\', '/').split('/') if p]
        if any(p != p.strip(' .') or p in ('.', '..') or re.search(r'[\x00-\x1f:*?"<>|]', p) for p in parts): raise ShelfError('位置不對')
        p = self.root.joinpath(*parts); rp, rr = p.resolve(), self.root.resolve()
        if rp != rr and rr not in rp.parents: raise ShelfError('位置不對')
        if need == 'd' and not p.is_dir(): raise ShelfError('找不到這個資料夾（可能別台改名或刪掉了）')
        if need == 'f' and not (p.is_file() and p.suffix.lower() in EXT): raise ShelfError('找不到這張照片')
        return p

    def rel(self, p): return p.relative_to(self.root).as_posix() if p != self.root else ''

    @staticmethod
    def free(d, name):
        """同名就加 (2)、(3)…，不會蓋掉別人的."""
        a, b = os.path.splitext(name); q = d / name; i = 2
        while q.exists(): q = d / f'{a} ({i}){b}'; i += 1
        return q

    def _pics(self, d):
        try: return [x for x in d.iterdir() if x.is_file() and x.suffix.lower() in EXT and not x.name.startswith('.')]
        except OSError: return []

    # ---- 看
    def view(self, rel='', sort='new', q=''):
        rel = str(rel or '')
        if rel.startswith('@'): return self._lib(rel, sort, q)
        d = self.path(rel, 'd'); lv = len([x for x in rel.split('/') if x]); D = []; q = str(q or '').strip().lower()
        for x in sorted((x for x in d.iterdir() if x.is_dir() and not x.name.startswith('.')), key=lambda x: x.name.lower()):
            P = self._pics(x); c = max(P, key=lambda y: y.stat().st_mtime, default=None)
            n = sum(1 for y in x.rglob('*') if y.is_file() and y.suffix.lower() in EXT)
            if c is None and n: c = next((y for y in x.rglob('*') if y.is_file() and y.suffix.lower() in EXT), None)
            if not q or q in x.name.lower(): D.append({'p': self.rel(x), 'name': x.name, 'n': n, 'cover': 'shared/' + self.rel(c) if c else ''})
        L = [y for y in d.rglob('*') if y.is_file() and y.suffix.lower() in EXT] if q else self._pics(d); F = []   # 有打字找：連裡面的資料夾一起找
        for x in L:
            if q and q not in x.name.lower(): continue
            try: s = x.stat()
            except OSError: continue
            F.append({'p': self.rel(x), 'f': 'shared/' + self.rel(x), 'name': x.name, 'size': s.st_size, 't': s.st_mtime})
        if not rel and not q: D += self._libs()
        return {'path': rel, 'dirs': D, 'files': self._sort(F, sort)[:3000], 'total': len(F), 'sub': lv < DEPTH, 'trash': len(self._man())}

    @staticmethod
    def _sort(F, sort):
        k = {'new': lambda x: -x['t'], 'old': lambda x: x['t'], 'name': lambda x: [int(y) if y.isdigit() else y for y in re.split(r'(\d+)', x['name'].lower())], 'big': lambda x: -x['size'], 'small': lambda x: x['size']}.get(sort)
        if sort == 'name': return sorted(F, key=lambda x: [(0, y, '') if isinstance(y, int) else (1, 0, y) for y in k(x)])
        return sorted(F, key=k or (lambda x: -x['t']))

    def _outfits(self):
        try: return [x for x in json.loads((Path(self.E.data) / 'outfits.json').read_text(encoding='utf-8')) if (Path(self.E.data) / 'inputs' / str(x.get('img') or '')).is_file()]
        except Exception: return []

    def _people(self):
        try: return [x for x in self.E.people_list() if x.get('photos')]
        except Exception: return []

    def _libs(self):
        O = self._outfits(); P = self._people(); D = []
        if O: D.append({'p': '@衣服庫', 'name': '👗 衣服庫', 'n': len(O), 'cover': 'inputs/' + O[0]['img'], 'lib': True})
        if P: D.append({'p': '@人物庫', 'name': '👤 人物庫', 'n': sum(len(x['photos']) for x in P), 'cover': f"people/{P[0]['code']}/{P[0]['photos'][0]}", 'lib': True})
        return D

    def _lib(self, rel, sort, q):
        top, _, sub = rel.partition('/'); D = []; F = []; q = str(q or '').strip().lower(); R = Path(self.E.data)
        def add(f, name, t=0):
            try: s = (R / f).stat()
            except OSError: return
            if not q or q in str(name).lower(): F.append({'p': '@' + f, 'f': f, 'name': str(name), 'size': s.st_size, 't': t or s.st_mtime})
        if top == '@衣服庫':
            O = self._outfits(); C = {}
            for x in O: C.setdefault(str(x.get('cat') or '其他'), []).append(x)
            if not sub and not q: D = [{'p': f'{top}/{c}', 'name': c, 'n': len(v), 'cover': 'inputs/' + v[0]['img'], 'lib': True} for c, v in C.items()]
            for x in (C.get(sub, []) if sub else O if q else []): add('inputs/' + x['img'], x.get('name') or '衣服', x.get('t') or 0)
        elif top == '@人物庫':
            P = self._people()
            if not sub and not q: D = [{'p': f"{top}/{x['code']}", 'name': f"{x['code']} {x.get('name') or ''}".strip(), 'n': len(x['photos']), 'cover': f"people/{x['code']}/{x['photos'][0]}", 'lib': True} for x in P]
            for x in P:
                if (sub and x['code'] == sub) or (q and not sub):
                    for f in x['photos']: add(f"people/{x['code']}/{f}", f"{x.get('name') or x['code']} {f}")
        else: raise ShelfError('找不到這個資料夾')
        return {'path': rel, 'dirs': D, 'files': self._sort(F, sort), 'total': len(F), 'sub': False, 'lib': True, 'trash': len(self._man())}

    def tree(self):
        """全部資料夾（搬移、存成品時選）：[{p, name, lv}]."""
        out = [{'p': '', 'name': '最上層', 'lv': 0}]
        def go(d, lv):
            for x in sorted((x for x in d.iterdir() if x.is_dir() and not x.name.startswith('.')), key=lambda x: x.name.lower()):
                out.append({'p': self.rel(x), 'name': x.name, 'lv': lv})
                if lv < DEPTH: go(x, lv + 1)
        go(self.root, 1); return out

    # ---- 重複的照片（V0.5.04）：先比大小，一樣大才比內容；檔名不同、內容一樣也算重複
    def _all(self): return [x for x in self.root.rglob('*') if x.is_file() and x.suffix.lower() in EXT and not x.name.startswith('.')]

    def _sizes(self, fresh=False):
        c = self.__dict__.get('_sz')
        if fresh or c is None or time.time() - c[0] > 20:
            D = {}
            for x in self._all():
                try: D.setdefault(x.stat().st_size, []).append(x)
                except OSError: pass
            c = self._sz = (time.time(), D)
        return c[1]

    def have(self, items):
        """上傳前先問：[{n 檔名, s 大小}] 哪幾張已經有了（檔名、大小都一樣）→ {第幾張: 在哪}。省得再傳一次."""
        S = self._sizes(True); out = {}
        for i, x in enumerate(items[:5000]):
            try: n = os.path.splitext(clean(str(x.get('n') or ''), 60))[0].lower(); L = S.get(int(x.get('s') or 0)) or []
            except (ShelfError, ValueError, TypeError): continue
            h = next((p for p in L if p.is_file() and p.stem.lower() == n), None)
            if h: out[str(i)] = self.rel(h)
        return out

    def dups(self):
        """裡面已經重複的：[[{p, f, name, size, t}, …], …]，每組第一張是最早放的."""
        out = []
        for s, L in self._sizes(True).items():
            if len(L) < 2 or not s: continue
            H = {}
            for x in L:
                try:
                    h = hashlib.sha1()
                    with open(x, 'rb') as f:
                        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
                    H.setdefault(h.hexdigest(), []).append(x)
                except OSError: pass
            for G in H.values():
                if len(G) > 1: out.append([{'p': self.rel(x), 'f': 'shared/' + self.rel(x), 'name': x.name, 'size': s, 't': x.stat().st_mtime} for x in sorted(G, key=lambda y: (y.stat().st_mtime, len(str(y))))])
        return out

    def ensure(self, rel):
        """整包資料夾上傳：沒有的資料夾建起來；超過三層的收在第三層."""
        P = [clean(x, 30) for x in str(rel or '').replace('\\', '/').split('/') if x.strip(' .')][:DEPTH]; d = self.path('/'.join(P)); d.mkdir(parents=True, exist_ok=True); return self.rel(d)

    # ---- 改
    def mkdir(self, rel, name):
        d = self.path(rel, 'd'); nm = clean(name, 30)
        if len([x for x in str(rel or '').split('/') if x]) >= DEPTH: raise ShelfError(f'最多 {DEPTH} 層')
        if (d / nm).exists(): raise ShelfError(f'已經有「{nm}」了')
        (d / nm).mkdir(); return self.rel(d / nm)

    def rename(self, rel, name):
        p = self.path(rel)
        if p == self.root or not p.exists(): raise ShelfError('找不到，可能別台改過了')
        nm = clean(name, 30 if p.is_dir() else 60)
        if p.is_file() and os.path.splitext(nm)[1].lower() != p.suffix.lower(): nm += p.suffix
        q = p.with_name(nm)
        if q.exists() and q.name.lower() != p.name.lower(): raise ShelfError(f'已經有「{nm}」了')
        p.rename(q); return self.rel(q)

    def _deep(self, p): return 1 + max((self._deep(x) for x in p.iterdir() if x.is_dir()), default=0)

    def move(self, items, to):
        d = self.path(to, 'd'); n = 0; lv = len([x for x in str(to or '').split('/') if x])
        for r in items:
            p = self.path(r)
            if p == self.root or not p.exists() or p.parent == d: continue
            if p.is_dir():
                if d == p or p in d.parents: raise ShelfError('不能搬到自己裡面')
                if lv + self._deep(p) > DEPTH: raise ShelfError(f'搬過去會超過 {DEPTH} 層')
            shutil.move(str(p), str(self.free(d, p.name))); n += 1
        return n

    def add(self, rel, name, data):
        """收一張照片（原檔，不壓縮）。看檔頭是不是真的圖片."""
        d = self.path(rel, 'd'); b = bytes(data[:16])
        ext = '.jpg' if b[:3] == b'\xff\xd8\xff' else '.png' if b[:8] == b'\x89PNG\r\n\x1a\n' else '.webp' if b[:4] == b'RIFF' and b[8:12] == b'WEBP' else '.gif' if b[:4] == b'GIF8' else '.bmp' if b[:2] == b'BM' else ''
        if not ext: raise ShelfError('這不是照片（JPG、PNG、WEBP、GIF、BMP 才可以）')
        for x in self._sizes().get(len(data)) or []:
            try:
                if x.is_file() and x.read_bytes() == bytes(data): raise Dup(self.rel(x))
            except OSError: pass
        if len(data) > 80e6: raise ShelfError('這張超過 80 MB，太大了')
        if shutil.disk_usage(str(self.root)).free < 2e9 + len(data): raise ShelfError('3060 的硬碟快滿了（剩不到 2 GB），先清一點再傳')
        a = os.path.splitext(str(name or ''))[0]
        try: a = clean(a, 55)
        except ShelfError: a = time.strftime('照片_%Y%m%d_%H%M%S')
        q = self.free(d, a + ext); t = q.with_name('.' + uuid.uuid4().hex[:8] + '.tmp'); t.write_bytes(bytes(data)); os.replace(t, q); self._sizes().setdefault(len(data), []).append(q); return self.rel(q)

    # ---- 回收桶
    def _man(self):
        try: return json.loads((self.bin / 'list.json').read_text(encoding='utf-8'))
        except Exception: return []

    def _save(self, L):
        t = self.bin / 'list.tmp'; t.write_text(json.dumps(L, ensure_ascii=False), encoding='utf-8'); os.replace(t, self.bin / 'list.json')

    def delete(self, items):
        L = self._man(); n = 0
        for r in items:
            p = self.path(r)
            if p == self.root or not p.exists(): continue
            i = uuid.uuid4().hex[:12]; k = sum(1 for y in p.rglob('*') if y.is_file() and y.suffix.lower() in EXT) if p.is_dir() else 1; (self.bin / i).mkdir()
            shutil.move(str(p), str(self.bin / i / p.name)); L.insert(0, {'id': i, 'from': self.rel(p), 'name': p.name, 'dir': (self.bin / i / p.name).is_dir(), 'n': k, 't': time.time()}); n += 1
            self._save(L)
        return n

    def trash(self):
        self.sweep(); return [dict(x, f='' if x.get('dir') else f"shared_trash/{x['id']}/{x['name']}") for x in self._man()]

    def restore(self, ids):
        L = self._man(); n = 0
        for x in [x for x in L if x['id'] in ids]:
            p = self.bin / x['id'] / x['name']
            if p.exists():
                par = str(x['from']).rpartition('/')[0]; d = self.root
                for s in [s for s in par.split('/') if s][:DEPTH]: d = d / s
                d = self.path(self.rel(d)); d.mkdir(parents=True, exist_ok=True); shutil.move(str(p), str(self.free(d, x['name']))); n += 1
            shutil.rmtree(self.bin / x['id'], ignore_errors=True); L.remove(x); self._save(L)
        return n

    def purge(self, ids):
        L = self._man(); D = [x for x in L if x['id'] in ids]
        for x in D: shutil.rmtree(self.bin / x['id'], ignore_errors=True); L.remove(x)
        self._save(L); return len(D)

    def sweep(self):
        old = [x['id'] for x in self._man() if time.time() - float(x.get('t') or 0) > KEEP_DAYS * 86400]
        if old: self.purge(old)

    # ---- 拿去用
    def src(self, r):
        """'服裝/a.jpg' 或 '@inputs/…'、'@people/…'（衣服庫、人物庫）→ 真的檔."""
        if str(r).startswith('@'):
            f = str(r)[1:]; p = self.E.gen_file(f) if f.split('/')[0] in ('inputs', 'people') else None
            if p is None: raise ShelfError('找不到這張照片')
            return p
        return self.path(r, 'f')

    def use(self, items, mp=0):
        """拿去生圖：複製一份到 inputs（太大的縮小、照手機拍的方向轉正）→ 回 inputs 裡的檔名。共用資料夾的原檔不動."""
        out = []
        for r in items[:500]:
            p = self.src(r)
            if str(r).startswith('@inputs/'): out.append(p.name); continue        # 衣服庫本來就在 inputs
            out.append(self.E.gen_save_input(self._fit(p, mp), p.stem[:30]))
        return out

    @staticmethod
    def _fit(p, mp):
        raw = p.read_bytes()
        try:
            from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
            from PySide6.QtGui import QImageReader, QImageIOHandler
            R = QImageReader(str(p)); R.setAutoTransform(True); s = R.size(); tf = R.transformation() != QImageIOHandler.TransformationNone; big = float(mp or 0) > 0 and s.width() * s.height() > float(mp) * 1e6 * 1.02
            if not (tf or big or p.suffix.lower() in ('.gif', '.bmp')): return raw
            im = R.read()
            if im.isNull(): return raw
            if big: k = (float(mp) * 1e6 / (im.width() * im.height())) ** .5; im = im.scaled(max(8, round(im.width() * k)), max(8, round(im.height() * k)), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            B = QByteArray(); b = QBuffer(B); b.open(QIODevice.WriteOnly); fmt = 'PNG' if im.hasAlphaChannel() else 'JPG'
            return bytes(B) if im.save(b, fmt, -1 if fmt == 'PNG' else 94) else raw
        except Exception: return raw
