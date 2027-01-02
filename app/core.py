"""核心引擎（不准 import Qt）：設定、LOG、資料庫、效能、背景工作（後台總控制）、熱更新交接。

規則（給接手的 AI）：
- 畫面（app.py）只做畫面；讀硬碟、跑外部程式、算東西都在這裡的背景執行緒，畫面用 bg() 拿結果。
- 熱更新：新的 Engine(adopt=舊引擎) 接手同一份排隊／進行中的工作；舊引擎 retire() 後不再接新工作，手上的做完就停。
  新加「要跨熱更新保留」的東西 → 用 _keep(adopt, '名字', 建立函式)。
- 新的背景工作類型：加到 BG_KINDS、寫一個 _xxx_boss 執行緒（每次開新工作前先看 self.bg_hold('xxx')），
  bg_running／bg_progress 補上那一項，後台頁和手機就自動有暫停／繼續／立刻停／先後順序／自動讓路。
"""
import urllib.parse, urllib.error
import os, sys, re, json, time, platform, shutil, sqlite3, threading, subprocess, traceback, zipfile, binascii, uuid, random, hashlib, statistics, tempfile
from pathlib import Path
from collections import OrderedDict, deque

HERE = Path(__file__).resolve().parent
DAY_S = 86400
_HJ_LOCK = threading.Lock()                                               # V0.4.83 幫手下載佇列（好幾條連線同時來問／回報）
if str(HERE) not in sys.path: sys.path.insert(0, str(HERE))
import comfy  # noqa: E402
import handfix
import dspwork  # noqa: E402
import nvml  # noqa: E402
import winend  # noqa: E402
winend.install()   # V0.4.98 共用規則 8：正在關機就不開新的程式
import procs  # noqa: E402


def load_brand():
    """app/brand.json：程式名稱、更新包前綴、手機網頁埠…（換成新程式只要改這個檔，或用 tools/rename.py）."""
    B = {'id': 'AppKit', 'name': 'AppKit', 'title': 'AppKit 新程式', 'prefix': 'AK', 'web_port': 8561, 'accent': '#e51e63', 'phone_id': 'appkit-phone'}
    try: B.update(json.loads((HERE / 'brand.json').read_text(encoding='utf-8-sig')))
    except Exception: pass
    return B


BRAND = load_brand()
APP_NAME = BRAND['name']
IS_WIN = os.name == 'nt'
NO_WINDOW = 0x08000000 if IS_WIN else 0
PRIO = {'idle': 0x00000040, 'below': 0x00004000, 'normal': 0x00000020} if IS_WIN else {'idle': 0, 'below': 0, 'normal': 0}

DEFAULTS = {
    'ui_theme': 'dark', 'ui_zoom': 100,          # 深色／淺色、介面大小（下方狀態列）
    'side_w': 210, 'nav_shut': [],               # 側邊欄寬度、收起來的分組
    'last_page': 0, 'cover_on_start': True, 'cover_on_restore': False, 'cover_idle_min': 0,
    'close_to_tray': True,                       # 按 X：縮到右下角（托盤「結束」才真的關）
    'perf_float': False, 'perf_pos': None,       # 📊 效能浮窗
    'freeze_log_s': 2.0,                         # 畫面卡超過幾秒記到 ui_freeze_log.txt
    'auto_restart': True,                        # 閃退自動重開（看門狗）
    'web_on': False, 'web_port': BRAND.get('web_port', 8561), 'web_lan': False, 'web_tokens': [], 'web_pin_hash': '', 'web_pin_salt': '',
    'cpu_guard': True, 'cpu_max': 90, 'bg_ramp_sec': 20, 'bg_pause': {}, 'bg_last': {}, 'bg_prio': [],
    'db_backup': True, 'db_backup_keep': 7,
    'lab': {},                                   # 🧪 實驗工作區的開關 {名稱: True/False}
    'demo_n': 2,                                 # 示範背景工作：同時幾個
    # 🎨 ComfyUI 生圖
    'comfy_cmd': {},                             # V0.3.74 學到的 ComfyUI 啟動指令（自動記）
    'comfy_direct': True,                        # V0.3.74 有學到就直接啟動，不經過 Comfy Desktop 首頁
    'dl_to_gen': True,                           # V0.3.90 ⬇ 下載好的照片自動加進生圖的照片（累加）
    'comfy_min': True,                           # V0.3.93 ComfyRemote 打開的 Comfy Desktop 縮到工作列
    'buddy_on': True,                            # V0.3.89 互相守護：同一台電腦的程式（例如 TikLive）沒在跑就幫它打開
    'comfy_restart_h': 24,                       # V0.3.72 每幾小時趁空檔重開 ComfyUI（0＝不要）
    'comfy_restart_stall': True,                 # V0.3.72 卡住第二次：先重開 ComfyUI 再試
    'comfy_url': '',                             # 空的＝自動找（Desktop 8000、免安裝版 8188）
    'gen_wf': 'GROK 改圖',                        # 預設用哪個流程（Data\workflows\<名稱>.json）
    'gen_timeout_min': 60,                       # 一張超過幾分鐘算失敗
    'comfy_exe': '',                             # V0.3.62 Comfy Desktop 的程式（空的＝找預設位置）
    'comfy_autostart': True,                     # V0.3.73 連不到 1 分鐘自動打開（沒在跑）或重開（卡住）ComfyUI
    'gen_stall_min': 8,                          # V0.3.42 跑到一半幾分鐘沒有任何進度 → 提醒（多半是記憶體不夠，ComfyUI 卡住）
    'gen_stall_auto_min': 20,                    # 卡住幾分鐘自動「中斷＋清記憶體＋重排」一次（0＝不要自動）
    'gen_mp': 2.0,                               # 手機上傳前縮成幾百萬像素（0＝原圖）
    'gen_last': {},                              # 電腦版上次填的（提示詞、流程…）
    'gen_preset_done': False,
    'keep_awake': True,
    'gen_free_switch': True,
    'gen_free_idle': True,                       # 排隊的全部做完 1 分鐘：叫 ComfyUI 清掉記憶體
    'gen_auto_retry': True,                      # 記憶體不夠失敗：清乾淨自動再試一次
    'hf_token': '',                              # Hugging Face 金鑰：要同意授權的模型（FLUX 3 Klein 等）才需要
    'model_src_x': {},                           # 官方範本裡寫的模型下載網址（自動記）
    'wf_fav': {},                                # ⭐ 我的最愛（舊鍵，熱更新後還要讀得到）
    'wf_grok': {},                               # V0.5.12 Grok 研發：跟 Claude 研發、我的最愛分開
    'mdl_custom': [],                            # V0.5.12 自己加的模型（空的開始，沒有內建預設）
    'people_refs': 3,                            # 人物庫：H3 參考生影片每個人帶幾張照片                     # 換流程時先叫 ComfyUI 清掉上一個流程的模型（記憶體不夠的電腦很重要）                          # 生圖／下載模型進行中：不讓電腦睡眠（螢幕可以關）
    'helpers': [],                               # V0.4.65 🖥 幫手：別台電腦上的 ComfyUI（例如 4080）
    'gpu_dispatch': 'off',                       # off＝只用本機；test＝比較測試時兩台分著跑
    'helper_key': '',                            # V0.4.79 幫手小程式連進來用的通關密語（第一次自動產生）
    'dsp_urls': [], 'dsp_key': '', 'dsp_machine': '',   # V0.4.87 🚦 效能調度（公版 v3）：中央網址（可以好幾個）、金鑰（只存在這台，不傳回手機、不進備份）、這台是哪一台（空白＝自動認）
}


def now_s(): return time.strftime('%Y-%m-%d %H:%M:%S')




def fmt_t(s):
    s = int(max(0, s or 0)); return f'{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}' if s >= 3600 else f'{s // 60}:{s % 60:02d}'


def fmt_b(b):
    b = float(b or 0)
    return f'{b / 1e12:.2f} TB' if b >= 1e12 else f'{b / 1e9:.2f} GB' if b >= 1e9 else f'{b / 1e6:.0f} MB' if b >= 1e6 else f'{b / 1e3:.0f} KB'


def vkey(v):
    """版本比大小：'0.1.99' < '0.2.01'."""
    return tuple(int(x) for x in re.findall(r'\d+', str(v or ''))) or (0,)


def next_version(v):
    """版本規則：0.1.01 → 0.1.02 … 0.1.99 → 0.2.01（最後一段兩位數、不用 00）."""
    a = list(vkey(v)) + [0, 0, 0]; ma, mi, pa = a[0], a[1], a[2]
    pa += 1
    if pa > 99: mi += 1; pa = 1
    return f'{ma}.{mi}.{pa:02d}'


def run(cmd, timeout=60, prio='normal'):
    """跑外部程式（不開黑視窗）：回傳 (returncode, stdout, stderr)."""
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout, creationflags=NO_WINDOW | PRIO.get(prio, 0), stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout.decode('utf-8', 'replace'), p.stderr.decode('utf-8', 'replace')
    except subprocess.TimeoutExpired: return -9, '', '逾時'
    except Exception as ex: return -1, '', f'{type(ex).__name__}: {ex}'


# ---------------------------------------------------------------- LOG
class Log:
    """app_log.txt＝什麼都記（操作、設定變更、工作開始／結束、錯誤一行摘要）；error_log.txt＝錯誤＋完整位置；
    ui_freeze_log.txt＝畫面卡住（含卡在哪一行）；crash_dump.txt＝整個掛掉時每條執行緒在做什麼；update_log.txt＝更新／熱更新；qt_log.txt＝Qt 警告。
    每個檔超過 20 MB 換新的，舊的留最近 10 個。出問題時請使用者把整個 LOG 資料夾傳給 AI."""
    KEEP = 10

    def __init__(self, d):
        self.d = Path(d); self.d.mkdir(parents=True, exist_ok=True); self.lock = threading.Lock(); self.tail = deque(maxlen=600); self.taps = []

    def _rotate(self, p):
        try:
            if p.exists() and p.stat().st_size > 20e6:
                os.replace(str(p), str(p.with_name(f'{p.stem}_{time.strftime("%Y%m%d_%H%M%S")}{p.suffix}')))
                for o in sorted(self.d.glob(f'{p.stem}_2*{p.suffix}'))[:-self.KEEP]:
                    try: o.unlink()
                    except Exception: pass
        except Exception: pass

    def w(self, msg, f='app_log.txt'):
        th = threading.current_thread().name
        line = f'[{now_s()}] [{th}] {msg}' if f == 'app_log.txt' and th != 'MainThread' else f'[{now_s()}] {msg}'
        if f == 'app_log.txt':
            self.tail.append(line)
            for tp in list(getattr(self, 'taps', []) or []):                    # V0.4.33 工作紀錄：跑的時候順便抄一份
                try: tp(line)
                except Exception: pass
        with self.lock:
            try:
                p = self.d / f; self._rotate(p)
                with open(p, 'a', encoding='utf-8') as fh: fh.write(line + '\n')
            except Exception: pass

    def err(self, msg):
        tb = traceback.format_exc()
        if tb.strip() == 'NoneType: None': tb = ''.join(traceback.format_stack()[:-1])
        self.w(f'{msg}\n{tb}', 'error_log.txt'); self.w('✖ ' + msg + '　（詳細在 error_log.txt）')

    def export(self, out_zip, days=7):
        cut = time.time() - days * 86400; n = 0
        with zipfile.ZipFile(out_zip, 'w', zipfile.ZIP_DEFLATED) as z:
            for p in sorted(self.d.glob('*')):
                if p.is_file() and p.stat().st_mtime >= cut and p.suffix.lower() in ('.txt', '.jsonl', '.json', '.log'): z.write(p, p.name); n += 1
        self.w(f'匯出 LOG：{n} 個檔（最近 {days} 天）→ {out_zip}'); return n


# ---------------------------------------------------------------- 設定
class Settings:
    """Data/settings.json。get 沒有的就用 DEFAULTS；set 馬上存檔（先寫 .tmp 再換掉，不會寫到一半壞掉），每次改都記 LOG."""
    QUIET = {'perf_pos', 'side_w'}
    SECRET = {'dsp_key', 'helper_key', 'hf_token', 'web_tokens', 'web_pin_hash', 'web_pin_salt'}   # V0.4.87 金鑰、登入碼、密語：改了只記「改了」，內容不進紀錄檔（LOG 資料夾有時候會整包傳給別人看）

    def __init__(self, path):
        self.path = Path(path); self.lock = threading.Lock(); self.d = dict(DEFAULTS); self.log = None
        try:
            j = json.loads(self.path.read_text(encoding='utf-8'))
            if isinstance(j, dict): self.d.update(j)
        except Exception: pass

    def get(self, k, default=None):
        v = self.d.get(k, DEFAULTS.get(k))
        return default if v is None and default is not None else v

    def set(self, k, v):
        old = self.d.get(k, DEFAULTS.get(k))
        if old == v: return
        if self.log and k in self.SECRET: self.log.w(f'設定：{k}　改了（{"清掉" if not v else "有設定"}；內容不記進紀錄）')
        elif self.log and k not in self.QUIET:
            sv = lambda x: (json.dumps(x, ensure_ascii=False) if not isinstance(x, str) else repr(x))[:300]
            self.log.w(f'設定：{k}　{sv(old)} → {sv(v)}')
        with self.lock:
            self.d[k] = v; self.path.parent.mkdir(parents=True, exist_ok=True); tmp = self.path.with_suffix('.tmp')
            tmp.write_text(json.dumps(self.d, ensure_ascii=False, indent=1), encoding='utf-8'); os.replace(str(tmp), str(self.path))


# ---------------------------------------------------------------- 資料庫
SCHEMA = """
CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT, t REAL);
CREATE TABLE IF NOT EXISTS items(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, state INTEGER DEFAULT 0, note TEXT DEFAULT '', t REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS oplog(id INTEGER PRIMARY KEY AUTOINCREMENT, t REAL, kind TEXT, detail TEXT DEFAULT '', ok INTEGER DEFAULT 1);
CREATE INDEX IF NOT EXISTS ix_oplog_t ON oplog(t);
CREATE TABLE IF NOT EXISTS gen_jobs(id INTEGER PRIMARY KEY AUTOINCREMENT, t REAL, src TEXT DEFAULT '', wf TEXT DEFAULT '', prompt TEXT DEFAULT '', neg TEXT DEFAULT '',
  img TEXT DEFAULT '', seed INTEGER DEFAULT -1, state TEXT DEFAULT 'wait', msg TEXT DEFAULT '', outs TEXT DEFAULT '[]', dur REAL DEFAULT 0, t1 REAL DEFAULT 0, hidden INTEGER DEFAULT 0);
"""
MIGRATE = [('items', 'tag', "TEXT DEFAULT ''"),
           # V0.1.02 生圖：參數、計時、冷／熱（要不要載入模型）、照片和結果的大小（拿來預估時間）
           ('gen_jobs', 'params', "TEXT DEFAULT '{}'"), ('gen_jobs', 'ekey', "TEXT DEFAULT ''"), ('gen_jobs', 'mkey', "TEXT DEFAULT ''"),
           ('gen_jobs', 'run_s', 'REAL DEFAULT 0'), ('gen_jobs', 't_start', 'REAL DEFAULT 0'), ('gen_jobs', 'cold', 'INTEGER DEFAULT -1'),
           ('gen_jobs', 'imgs', "TEXT DEFAULT '[]'"),
           ('gen_jobs', 'hist_hidden', 'INTEGER DEFAULT 0'), ('gen_jobs', 'deleted', 'REAL DEFAULT 0'), ('gen_jobs', 'trash', "TEXT DEFAULT '{}'"),   # V0.1.11 歷史：隱藏、刪除（回收桶）                          # V0.1.07 一個流程好幾張照片（圖一、圖二…）
           ('gen_jobs', 'in_w', 'INTEGER DEFAULT 0'), ('gen_jobs', 'in_h', 'INTEGER DEFAULT 0'), ('gen_jobs', 'out_w', 'INTEGER DEFAULT 0'), ('gen_jobs', 'out_h', 'INTEGER DEFAULT 0'),
           ('gen_jobs', 'batch', 'INTEGER DEFAULT 0'), ('gen_jobs', 'prof', "TEXT DEFAULT ''"), ('gen_jobs', 'diag', "TEXT DEFAULT ''"),   # V0.4.48 🩺 紀錄自動診斷
           ('gen_jobs', 'vote', 'INTEGER DEFAULT 0'), ('gen_jobs', 'cmp', 'INTEGER DEFAULT 0'), ('gen_jobs', 'cmp_col', "TEXT DEFAULT ''"), ('gen_jobs', 'mask', "TEXT DEFAULT ''"), ('gen_jobs', 'ref', "TEXT DEFAULT ''"), ('gen_jobs', 'chain', "TEXT DEFAULT ''"), ('gen_jobs', 'cue', "TEXT DEFAULT ''"), ('gen_jobs', 'lane', "TEXT DEFAULT ''"),
           ('gen_jobs', 'mach', "TEXT DEFAULT ''"), ('gen_jobs', 'out_s', 'REAL DEFAULT 0'),
           ('gen_jobs', 'vram', 'REAL DEFAULT 0'), ('gen_jobs', 'ram', 'REAL DEFAULT 0')]   # V0.4.94 算的時候這台顯示卡／記憶體最多用到幾 bytes（整台一起算；幫手那台量不到＝0）
# V0.4.93 真的在哪台算的（local＝這台、幫手網址）、做出來的影片共幾秒（0＝沒量、-1＝量不到）：給效能調度算速度用   # V0.4.76 指定算哪台：''＝自動、'local'＝這台、幫手網址＝那台幫手   # V0.2.64 局部的提示方式（gray＝消除、red＝放東西）   # V0.2.54 做完接著排下一個（改圖 → 首尾幀影片）   # V0.2.08 📎 參考圖   # V0.1.90 🖌 只改塗到的地方（遮罩圖檔名，在 inputs）   # V0.1.34 🧪 比較：你給的分數（0 沒評、1～5 星）、屬於第幾次比較   # V0.1.27 每一步花幾秒（找慢在哪）                                   # V0.1.14 同一次送出的一批（批量照片、影片挑的好幾格）：歷史紀錄收成一組，可以合併成一張


def migrate_db(db):
    """建表＋補欄位（熱更新時舊的資料庫連線也要跑，所以獨立出來）."""
    with db.lock:
        db.con.executescript(SCHEMA); db.con.commit()
        for tb, col, decl in MIGRATE:
            have = {r[1] for r in db.con.execute(f'PRAGMA table_info({tb})').fetchall()}
            if col not in have: db.con.execute(f'ALTER TABLE {tb} ADD COLUMN {col} {decl}'); db.con.commit()          # 新欄位放這裡：舊資料庫打開時自動補（不動原本的資料）


class Store:
    """SQLite（WAL）。所有讀寫用同一把鎖；q／one 讀、x／xm 寫（失敗自動 rollback）."""
    def __init__(self, path):
        self.path = Path(path); self.path.parent.mkdir(parents=True, exist_ok=True); self.lock = threading.RLock()
        self.con = sqlite3.connect(str(self.path), check_same_thread=False, timeout=30)
        self.con.execute('PRAGMA journal_mode=WAL'); self.con.execute('PRAGMA synchronous=NORMAL'); self.con.execute('PRAGMA busy_timeout=30000')
        with self.lock:
            self.con.executescript(SCHEMA); self.con.commit()
            for tb, col, decl in MIGRATE:
                have = {r[1] for r in self.con.execute(f'PRAGMA table_info({tb})').fetchall()}
                if col not in have: self.con.execute(f'ALTER TABLE {tb} ADD COLUMN {col} {decl}'); self.con.commit()
        self.con.row_factory = sqlite3.Row

    def q(self, sql, a=()):
        with self.lock: return self.con.execute(sql, a).fetchall()

    def one(self, sql, a=()):
        with self.lock: return self.con.execute(sql, a).fetchone()

    def x(self, sql, a=()):
        with self.lock:
            try:
                c = self.con.execute(sql, a); self.con.commit(); return c.rowcount
            except Exception:
                try: self.con.rollback()
                except Exception: pass
                raise

    def xm(self, sql, seq):
        with self.lock:
            try: self.con.executemany(sql, seq); self.con.commit()
            except Exception:
                try: self.con.rollback()
                except Exception: pass
                raise

    def backup_to(self, dst):
        with self.lock:
            b = sqlite3.connect(str(dst))
            try: self.con.backup(b)
            finally: b.close()

    def close(self):
        with self.lock:
            try: self.con.close()
            except Exception: pass


# ---------------------------------------------------------------- 效能（不用 psutil：Windows API／Linux /proc；顯示卡用 nvidia-smi）
class Perf:
    def __init__(self, log):
        self.log = log; self.cpu = 0.0; self.ram = 0.0; self.ram_used = 0; self.ram_total = 0; self.gpu = None; self.commit_used = 0; self.commit_total = 0
        self.H = {k: deque(maxlen=180) for k in ('cpu', 'ram', 'gpu', 'enc', 'dec', 'vram')}; self._ct = None; self.stop = False; self.watch = []
        self.smi = shutil.which('nvidia-smi') or (r'C:\Windows\System32\nvidia-smi.exe' if IS_WIN and Path(r'C:\Windows\System32\nvidia-smi.exe').exists() else '')
        threading.Thread(target=self._loop, name='Perf', daemon=True).start()

    def _cpu_times(self):
        if IS_WIN:
            import ctypes
            from ctypes import wintypes
            i, k, u = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
            ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
            f = lambda x: (x.dwHighDateTime << 32) | x.dwLowDateTime
            return f(i), f(k) + f(u)
        with open('/proc/stat') as fh: v = [int(x) for x in fh.readline().split()[1:]]
        return v[3] + v[4], sum(v)

    def _ram(self):
        if IS_WIN:
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong), ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                            ('a', ctypes.c_ulonglong), ('b', ctypes.c_ulonglong), ('c', ctypes.c_ulonglong), ('d', ctypes.c_ulonglong), ('e', ctypes.c_ulonglong)]
            m = MS(); m.dwLength = ctypes.sizeof(MS); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            self.commit_used, self.commit_total = m.a - m.b, m.a                    # 認可（實體記憶體＋分頁檔／SSD）：超過實體記憶體＝在借 SSD
            return m.ullTotalPhys - m.ullAvailPhys, m.ullTotalPhys
        d = {}
        with open('/proc/meminfo') as fh:
            for ln in fh:
                k, v = ln.split(':', 1); d[k] = int(v.split()[0]) * 1024
        self.commit_used = d['MemTotal'] - d.get('MemAvailable', 0) + d.get('SwapTotal', 0) - d.get('SwapFree', 0); self.commit_total = d['MemTotal'] + d.get('SwapTotal', 0)
        return d['MemTotal'] - d.get('MemAvailable', 0), d['MemTotal']

    def _loop(self):
        k = 0
        while not self.stop:
            try:
                idle, tot = self._cpu_times()
                if self._ct:
                    di, dt = idle - self._ct[0], tot - self._ct[1]
                    self.cpu = max(0.0, min(100.0, 100.0 * (1 - di / dt))) if dt > 0 else 0.0
                self._ct = (idle, tot)
                self.ram_used, self.ram_total = self._ram(); self.ram = 100.0 * self.ram_used / self.ram_total if self.ram_total else 0
            except Exception: pass
            for w in list(self.watch):                                          # V0.4.94 正在算的工作：記最多用到多少（開始運算才記，排隊、上傳不算）
                if w['J'].get('t_start'): w['ram'] = max(w['ram'], self.ram_used); w['vram'] = max(w['vram'], float((self.gpu or {}).get('mem') or 0) * 1048576)
            winend.poll()                                                       # V0.4.98 Windows 正在關機（Qt 沒通知到也接得住）
            g0 = nvml.read() if k % 2 == 0 else None                            # V0.4.98 直接問驅動；不行才開 nvidia-smi
            if g0: self.gpu = g0
            elif self.smi and k % 30 == 0 and not winend.ending():               # V0.5.02 驅動問不到才開 nvidia-smi，30 秒最多一次
                rc, out, _e = run([self.smi, '--query-gpu=name,utilization.gpu,utilization.encoder,utilization.decoder,memory.used,memory.total,temperature.gpu,driver_version',
                                   '--format=csv,noheader,nounits'], timeout=8)
                try:
                    p = max(([x.strip() for x in l.split(',')] for l in out.strip().splitlines()), key=lambda q: float(q[5])) if rc == 0 and out.strip() else None   # 兩張卡：看顯存大的那張
                    self.gpu = {'name': p[0], 'util': float(p[1]), 'enc': float(p[2]), 'dec': float(p[3]), 'mem': float(p[4]), 'mem_t': float(p[5]), 'temp': float(p[6]), 'drv': p[7]} if p else None
                except Exception: self.gpu = None
            g = self.gpu or {}
            self.H['cpu'].append(self.cpu); self.H['ram'].append(self.ram); self.H['gpu'].append(g.get('util')); self.H['enc'].append(g.get('enc')); self.H['dec'].append(g.get('dec'))
            self.H['vram'].append(100.0 * g['mem'] / g['mem_t'] if g.get('mem_t') else None)
            k += 1; time.sleep(1.0)

    def view(self):
        g = dict(self.gpu or {})
        return {'cpu': round(self.cpu, 1), 'ram': round(self.ram, 1), 'ram_used': self.ram_used, 'ram_total': self.ram_total, 'gpu': g,
                'hist': {k: [None if x is None else round(float(x), 1) for x in list(v)] for k, v in self.H.items()}}


# ---------------------------------------------------------------- 引擎
def _keep(adopt, k, make):
    """熱更新接手：舊的有就共用同一個（空的也共用，所以不能用 or）."""
    v = getattr(adopt, k, None) if adopt is not None else None
    return v if v is not None else make()


class Engine:
    """root＝程式資料夾（EXE 旁邊）：Data\\（設定、資料庫）、LOG\\、UPDATE\\、app\\。
    adopt＝熱更新時的舊引擎；start=False：先建好、還不開始跑（熱更新時新視窗也建好才 start，失敗就 discard，舊的照常）."""
    PREV_GC_TICK, PREV_GC_WAIT = 15, 120
    # 後台總控制的項目：(代號, 圖示, 名稱)。新功能的背景工作加在這裡（順序＝預設先後）
    BG_KINDS = [('gen', '🎨', 'ComfyUI 生圖'), ('dl', '⬇', '下載模型')]
    GOV_EXEMPT = {'gen', 'dl'}       # 不參加「CPU 太忙自動讓路」：生圖是 ComfyUI 在顯示卡上跑、這個程式只是在等；不然 CPU 一直高時後面排隊的會卡住不開始                         # 示範背景工作（demo_*）留著當範例，不顯示在後台

    def __init__(self, root, adopt=None, start=True, version=''):
        self.root = Path(root); self.data = self.root / 'Data'; self.data.mkdir(parents=True, exist_ok=True); self.version = version
        self.log = _keep(adopt, 'log', lambda: Log(self.root / 'LOG')); self.cfg = Settings(self.data / 'settings.json'); self.cfg.log = self.log
        self.db = Store(self.data / 'app.sqlite3') if adopt is None else adopt.db
        try: migrate_db(self.db)
        except Exception: self.log.err('資料庫補欄位')
        self.stop_all = False; self.retired = False; self.started = False; self.prev = adopt
        self.perf = Perf(self.log)
        self.lock = _keep(adopt, 'lock', threading.RLock); self.tasks = _keep(adopt, 'tasks', OrderedDict); self._tid = (getattr(adopt, '_tid', 0) + 1000) if adopt else 0
        self.procs = _keep(adopt, 'procs', set)
        # 後台總控制：暫停（存在設定裡，重開還在）、電腦太忙時自動讓路、慢慢加速、最近在做哪一個
        self.bg_pause = {k: True for k, v in dict(self.cfg.get('bg_pause') or {}).items() if v}
        self.bg_auto = _keep(adopt, 'bg_auto', dict); self.bg_slow = _keep(adopt, 'bg_slow', dict); self.bg_ramp = _keep(adopt, 'bg_ramp', dict)
        self.bg_last = dict(self.cfg.get('bg_last') or {})
        self.bg_gov = _keep(adopt, 'bg_gov', lambda: {'hi_t': 0.0, 'lo_t': 0.0, 'log': deque(maxlen=200)})
        for k_ in self.GOV_EXEMPT: self.bg_auto.pop(k_, None); self.bg_slow.pop(k_, None)   # 舊版讓路卡住的，接手時放開
        # 示範背景工作（新程式把它換成真的工作）：排隊、進行中
        self.demo_q = _keep(adopt, 'demo_q', deque); self.demo_active = _keep(adopt, 'demo_active', dict); self.demo_done = _keep(adopt, 'demo_done', lambda: [0])
        # 🎨 ComfyUI 生圖：排隊（工作編號）、進行中 {編號: 狀態}
        self.gen_q = _keep(adopt, 'gen_q', deque); self.gen_active = _keep(adopt, 'gen_active', dict); self.gen_done = _keep(adopt, 'gen_done', lambda: [0])
        self.comfy_st = _keep(adopt, 'comfy_st', lambda: {'t': 0, 'url': '', 'stats': None, 'err': ''}); self.comfy_info = _keep(adopt, 'comfy_info', dict)
        self.dl = _keep(adopt, 'dl', OrderedDict)
        self.need = _keep(adopt, 'need', dict)                            # V0.4.89 ⬇ 缺模型自己下載 {(哪一台, 流程): 狀態}
        self.mem = _keep(adopt, 'mem', dict); self.mem_last = _keep(adopt, 'mem_last', dict); self._mem_boot = adopt is None   # V0.4.88 🧹 {哪一台（''＝這台、幫手網址）: {'t':最後用到, 'n':清過幾次}}；上次清的結果
        self.gen_crash = _keep(adopt, 'gen_crash', dict)                  # 跑某個工作時 ComfyUI 不見了幾次（同一個工作 2 次就跳過，後面的繼續）                          # ⬇ 下載模型 {檔名: 狀態}
        self.wf_cache = {}; self.par_cache = {}; self.est_cache = {}; self.info_fresh = set()
        self.gen_hot = getattr(adopt, 'gen_hot', None); self.gen_wait = ''
        if not self.comfy_info:
            try: self.comfy_info.update(json.loads((self.data / 'object_info.json').read_text(encoding='utf-8')))
            except Exception: pass
        for d in ('workflows', 'inputs', 'outputs'): (self.data / d).mkdir(exist_ok=True)
        self.info_c = {'t': 0, 'v': {}}
        if start: self.start()

    # ================================================================ 生命週期
    def alive(self): return not self.stop_all and not self.retired

    def start(self):
        if self.started: return
        self.started = True; old = self.prev
        if old is not None:
            try: old.cfg = self.cfg
            except Exception: pass
            try: old.retire()
            except Exception:
                try: old.retired = True
                except Exception: pass
        else:
            self.log_startup()
            try: self.gen_boot()
            except Exception: self.log.err('生圖：讀回沒做完的工作')
        for k_ in [k for k, _i, _n in self.BG_KINDS]:
            if old is None: self.bg_ramp[k_] = time.time()                     # 剛開程式：慢慢加速
        for nm, fn in (('Awake', self._awake_loop), ('DlBoss', self._dl_boss), ('GenBoss', self._gen_boss), ('DemoBoss', self._demo_boss), ('Governor', self._gov_loop), ('DbBackup', self._backup_loop)):
            threading.Thread(target=fn, name=nm, daemon=True).start()
        if old is not None: threading.Thread(target=self._prev_gc, name='PrevGC', daemon=True).start()

    def retire(self):
        """熱更新：不再接新工作（正在做的照做完）."""
        self.retired = True
        try: self.perf.stop = True
        except Exception: pass
        self.log.w(f'舊引擎 V{self.version or "?"} 退休：手上的做完就停')

    def discard(self):
        """熱更新失敗：這個沒開始跑的新引擎丟掉（舊的照常）."""
        self.stop_all = True
        try: self.perf.stop = True
        except Exception: pass

    def _prev_gc(self):
        """熱更新後：舊引擎手上的都做完了就放掉（不然每熱更新一次多留一份在記憶體）."""
        t0 = time.time()
        while self.alive():
            time.sleep(self.PREV_GC_TICK)
            e = self.prev
            if e is None: return
            if self.demo_active or self.gen_active or any(d['state'] == 'run' for d in self.dl.values()) or time.time() - t0 < self.PREV_GC_WAIT: continue
            try: e.prev = None
            except Exception: pass
            self.prev = None; self.log.w(f'熱更新：舊引擎 V{getattr(e, "version", "?")} 已釋放'); return

    def end_session(self):
        """V0.4.98 Windows 要關機／登出：手上的停在原地（開機後自己接著做，不算失敗、不算當掉），子程式給 3 秒收尾，收不了就結束."""
        self.stop_all = True
        try: self.log.w(f'🔌 Windows 要關機了：停掉做到一半的 {len(self.gen_active)} 個（開機後自己接著做），不再開新的程式')
        except Exception: pass
        def go():
            time.sleep(3)
            for p in list(self.procs):
                try: p.kill()
                except Exception: pass
        threading.Thread(target=go, name='EndKill', daemon=True).start()

    def shutdown(self):
        self.stop_all = True
        try: self.perf.stop = True
        except Exception: pass
        busy = len(self.demo_active) + len(self.gen_active)
        for p in list(self.procs):
            try: p.kill()
            except Exception: pass
        e = self.prev
        while e is not None:
            try: e.stop_all = True
            except Exception: pass
            e = getattr(e, 'prev', None)
        self.log.w(f'關閉 {APP_NAME} V{self.version}（停掉做到一半的 {busy} 個工作，下次打開接著做）'); self.log.w('=' * 100); self.db.close()

    def log_startup(self):
        L = self.log.w; L('=' * 100)
        L(f'啟動 {APP_NAME} V{self.version}　{platform.platform()}　Python {platform.python_version()}　{"EXE" if getattr(sys, "frozen", False) else "原始碼"}　程式資料夾 {self.root}')
        try: L('設定：' + '　'.join(f'{k}={self.cfg.get(k)}' for k in ('ui_theme', 'ui_zoom', 'web_on', 'web_port', 'cpu_guard', 'cpu_max')))
        except Exception: pass

    # ================================================================ 工作清單（後台頁下方的「最近的工作」）
    def task(self, kind, title):
        with self.lock:
            self._tid += 1; t = {'id': self._tid, 'kind': kind, 'title': title, 'state': 'run', 'pct': None, 'msg': '', 't0': time.time(), 't1': 0}
            self.tasks[self._tid] = t
            while len(self.tasks) > 300: self.tasks.popitem(last=False)
            return t

    def done(self, t, state='done', msg=''):
        t['state'] = state; t['t1'] = time.time()
        if msg: t['msg'] = msg

    def tasks_list(self):
        with self.lock: return list(self.tasks.values())

    def oplog(self, kind, detail='', ok=True):
        try: self.db.x('INSERT INTO oplog(t,kind,detail,ok) VALUES(?,?,?,?)', (time.time(), kind, detail, 1 if ok else 0))
        except Exception: self.log.err('操作紀錄')

    # ================================================================ 後台總控制（每一項：暫停／繼續／立刻停／先後順序／自動讓路／慢慢加速）
    def bg_prio(self):
        K = [k for k, _i, _n in self.BG_KINDS]; L = [k for k in (self.cfg.get('bg_prio') or []) if k in K]
        return L + [k for k in K if k not in L]

    def bg_hold(self, kind):
        """這一項現在不要開新的工作：你按了暫停，或電腦太忙自動讓路."""
        return bool(self.bg_pause.get(kind)) or kind in self.bg_auto

    def bg_cap(self, kind, n):
        """慢慢加速：剛開始／剛繼續時同時只做 1 個，每過 bg_ramp_sec 秒多 1 個，直到上限 n."""
        if self.bg_slow.get(kind): n = max(1, min(n, int(self.bg_slow[kind])))
        t0 = self.bg_ramp.get(kind)
        if not t0: return n
        sec = max(0, int(self.cfg.get('bg_ramp_sec') if self.cfg.get('bg_ramp_sec') is not None else 20))
        if sec <= 0: return n
        k = 1 + int((time.time() - t0) / sec)
        if k >= n: self.bg_ramp.pop(kind, None); return n
        return max(1, k)

    def bg_running(self, kind):
        if kind == 'demo': return len(self.demo_active)
        if kind == 'gen': return len(self.gen_active)
        if kind == 'dl': return sum(1 for d in self.dl.values() if d['state'] == 'run')
        return 0

    def bg_progress(self):
        """每一項的總進度（完成的, 全部）."""
        d = self.demo_done[0]; g = self.gen_done[0]
        D = list(self.dl.values())
        return {'demo': (d, d + len(self.demo_q) + len(self.demo_active)), 'gen': (g, g + len(self.gen_q) + len(self.gen_active)),
                'dl': (sum(1 for x in D if x['state'] == 'done'), sum(1 for x in D if x['state'] in ('done', 'run', 'wait')))}

    def bg_mark(self, kind, name): self.bg_last[kind] = str(name or '')[:200]

    def bg_who(self, kind):
        """V0.4.92 這一項的暫停是誰、什麼時候按的：{'t','by'}；沒暫停、或舊版留下來沒記的回 None."""
        return (self.cfg.get('bg_why') or {}).get(kind) if self.bg_pause.get(kind) else None

    def bg_by(self, kind):
        """一行字：誰、什麼時候暫停的（給畫面和效能調度看，40 字內）."""
        if self.bg_pause.get(kind):
            w = self.bg_who(kind)
            return f'{w["by"]} {time.strftime("%m/%d %H:%M", time.localtime(w["t"]))}' if w else '以前的版本暫停的（沒記是誰）'
        return '電腦太忙 自動讓路' if kind in self.bg_auto else ''

    BG_BY = {'手機': '使用者在手機按了暫停', '你按的': '使用者在電腦按了暫停', '立刻停': '使用者按了立刻停', '全部暫停': '使用者按了全部暫停'}

    def bg_set_pause(self, kind, on, why='你按的'):
        on = bool(on); was = bool(self.bg_pause.get(kind)); Y = dict(self.cfg.get('bg_why') or {})
        if on: self.bg_pause[kind] = True
        if on and not was: Y[kind] = {'t': time.time(), 'by': self.BG_BY.get(why, str(why))[:24]}
        elif not on: Y.pop(kind, None)
        if Y != (self.cfg.get('bg_why') or {}): self.cfg.set('bg_why', Y)
        if on: pass
        else: self.bg_pause.pop(kind, None); self.bg_auto.pop(kind, None); self.bg_ramp[kind] = time.time()
        try: self.cfg.set('bg_pause', dict(self.bg_pause)); self.cfg.set('bg_last', dict(self.bg_last))
        except Exception: pass
        if was != on:
            nm = dict((k, n) for k, _i, n in self.BG_KINDS).get(kind, kind)
            self.log.w(f'⏯ 後台：{nm} {"暫停" if on else "繼續（慢慢加速）"}（{why}）')
        return True

    def bg_stop_now(self, kind):
        """立刻停：暫停，正在做的也停掉、放回排隊."""
        self.bg_set_pause(kind, True, '立刻停'); n = 0
        if kind == 'demo':
            for J in list(self.demo_active.values()): J['cancel'] = True; n += 1
        if kind == 'gen':
            for J in list(self.gen_active.values()): J['requeue'] = True; J['cancel'] = True; n += 1
        if kind == 'dl':
            for D in self.dl.values():
                if D['state'] == 'run': D['cancel'] = True; n += 1
        self.log.w(f'⏹ 後台：{kind} 立刻停，{n} 個放回排隊'); return n

    def bg_all(self, on):
        for k, _i, _n in self.BG_KINDS: self.bg_set_pause(k, on, '全部' + ('暫停' if on else '繼續'))
        if not on:
            now = time.time()
            for i, k in enumerate(self.bg_prio()): self.bg_ramp[k] = now + i * 10

    def bg_move(self, kind, d):
        L = self.bg_prio()
        if kind not in L: return L
        i = L.index(kind); j = max(0, min(len(L) - 1, i + int(d))); L[i], L[j] = L[j], L[i]
        self.cfg.set('bg_prio', L); return L

    def bg_view(self):
        """給後台頁／手機：每一項的狀態、先後順序、進度、停在哪."""
        P = self.bg_progress(); L = []; nm = dict((k, (i, n)) for k, i, n in self.BG_KINDS)
        for idx, k in enumerate(self.bg_prio()):
            d, tot = P.get(k, (0, 0)); run_ = self.bg_running(k)
            st = 'pause' if self.bg_pause.get(k) else ('hold' if k in self.bg_auto else ('run' if run_ else 'idle'))
            L.append({'k': k, 'icon': nm[k][0], 'name': nm[k][1], 'state': st, 'running': run_, 'prio': idx + 1, 'held': self.bg_auto.get(k, ''), 'by': self.bg_by(k),
                      'last': self.bg_last.get(k, ''), 'done': d, 'total': tot, 'pct': round(d * 100 / tot, 1) if tot else None,
                      'ramp': (self.bg_cap(k, 99) if self.bg_ramp.get(k) else None), 'slow': self.bg_slow.get(k)})
        G = self.bg_gov
        return {'kinds': L, 'cpu': round(float(self.perf.cpu or 0), 1), 'guard': (self.cfg.get('cpu_guard') is not False), 'cpu_max': int(self.cfg.get('cpu_max') or 90),
                'ramp_sec': int(self.cfg.get('bg_ramp_sec') if self.cfg.get('bg_ramp_sec') is not None else 20),
                'log': [f'{time.strftime("%H:%M:%S", time.localtime(t))} {m}' for t, m in list(G['log'])[-30:]][::-1]}

    def _gov_loop(self):
        """電腦太忙（CPU 一直很高）：從最不重要的開始自動讓路；閒下來照順序一項一項放回來."""
        nmf = lambda k: dict((a, c) for a, _b, c in self.BG_KINDS).get(k, k)
        while self.alive():
            try:
                time.sleep(2.0)
                if self.cfg.get('cpu_guard') is False or self._dsp_central():   # V0.4.88 🚦 中央在管：自己的讓路不插手（只當保底）
                    for k in list(self.bg_auto): self.bg_auto.pop(k, None); self.bg_ramp[k] = time.time()
                    self.bg_slow.clear(); continue
                cpu = float(self.perf.cpu or 0); hi = float(self.cfg.get('cpu_max') or 90); lo = max(10.0, hi - 25); now = time.time(); G = self.bg_gov
                if cpu >= hi:
                    G['lo_t'] = 0.0; G['hi_t'] = G['hi_t'] or now
                    if now - G['hi_t'] >= 12:
                        PR = self.bg_prio()
                        loc = lambda k_: sum(1 for j in self.gen_active.values() if not j.get('helper')) if k_ == 'gen' else self.bg_running(k_)   # V0.4.84 交給幫手那台算的不佔這台，讓路時不算它
                        for k in reversed(PR):
                            if k in self.GOV_EXEMPT or self.bg_hold(k) or not loc(k): continue
                            if not any(loc(x) and not self.bg_hold(x) and x not in self.GOV_EXEMPT for x in PR[:PR.index(k)]):
                                rn = loc(k)
                                if rn > 1:
                                    self.bg_slow[k] = rn - 1; G['hi_t'] = now; msg = f'⚖ CPU {cpu:.0f}% 持續 12 秒：{nmf(k)} 降速成同時最多 {rn - 1} 個'
                                    G['log'].append((now, msg)); self.log.w('⏯ 後台：' + msg); break
                                continue
                            self.bg_auto[k] = f'電腦很忙（CPU {cpu:.0f}%），先讓給前面的'; G['hi_t'] = now
                            msg = f'⚖ CPU {cpu:.0f}% 持續 12 秒：{nmf(k)} 先不開新的'; G['log'].append((now, msg)); self.log.w('⏯ 後台：' + msg); break
                        else: G['hi_t'] = now
                elif cpu <= lo:
                    G['hi_t'] = 0.0; G['lo_t'] = G['lo_t'] or now
                    if self.bg_slow and now - G['lo_t'] >= 30 and not self.bg_auto:
                        k = next(iter(self.bg_slow)); self.bg_slow.pop(k, None); self.bg_ramp[k] = now; G['lo_t'] = now
                        msg = f'⚖ CPU 降到 {cpu:.0f}%：{nmf(k)} 不降速了'; G['log'].append((now, msg)); self.log.w('⏯ 後台：' + msg)
                    if self.bg_auto and now - G['lo_t'] >= 30:
                        for k in self.bg_prio():
                            if k in self.bg_auto:
                                self.bg_auto.pop(k, None); self.bg_ramp[k] = now; G['lo_t'] = now
                                msg = f'⚖ CPU 降到 {cpu:.0f}%：{nmf(k)} 繼續'; G['log'].append((now, msg)); self.log.w('⏯ 後台：' + msg); break
                else: G['hi_t'] = 0.0; G['lo_t'] = 0.0
            except Exception: self.log.err('後台總控制'); time.sleep(5)

    # ================================================================ 示範背景工作（新程式照這個樣子寫自己的工作，然後刪掉這段）
    def demo_add(self, n=5, sec=8):
        """排 n 個假的工作（每個 sec 秒），用來看後台頁、手機、熱更新、自動讓路是不是都正常."""
        with self.lock:
            for i in range(int(n)): self.demo_q.append({'name': f'示範工作 #{self.demo_done[0] + len(self.demo_q) + len(self.demo_active) + 1}', 'sec': float(sec)})
        self.log.w(f'示範：排了 {n} 個工作（每個 {sec} 秒）'); return len(self.demo_q)

    def _demo_boss(self):
        while self.alive():
            try:
                n = self.bg_cap('demo', max(1, min(8, int(self.cfg.get('demo_n') or 2))))
                if self.demo_q and len(self.demo_active) < n and not self.bg_hold('demo'):
                    with self.lock: J = self.demo_q.popleft() if self.demo_q else None
                    if J:
                        J['id'] = id(J); self.demo_active[J['id']] = J; self.bg_mark('demo', J['name'])
                        threading.Thread(target=self._demo_job, args=(J,), name='DemoJob', daemon=True).start(); continue
                time.sleep(0.5)
            except Exception: self.log.err('示範工作排程'); time.sleep(5)

    def _demo_job(self, J):
        t = self.task('demo', J['name']); t0 = time.time()
        try:
            while time.time() - t0 < J['sec']:
                if J.get('cancel') or self.stop_all: raise InterruptedError
                t['pct'] = J['pct'] = round((time.time() - t0) / J['sec'] * 100); time.sleep(0.2)
            self.demo_done[0] += 1; self.done(t, 'done', f'{time.time() - t0:.1f} 秒')
        except InterruptedError:
            with self.lock: self.demo_q.appendleft({k: v for k, v in J.items() if k in ('name', 'sec')})
            self.done(t, 'stop', '停止（放回排隊）')
        except Exception as ex: self.log.err('示範工作'); self.done(t, 'fail', str(ex))
        finally: self.demo_active.pop(J['id'], None)

    # ================================================================ 🎨 ComfyUI 生圖（手機／電腦排工作 → 本機 ComfyUI 跑 → 結果存到 Data\outputs）
    GEN_IMG_EXT = {b'\xff\xd8\xff': '.jpg', b'\x89PNG': '.png', b'RIFF': '.webp'}
    VIDEO_EXT = ('.mp4', '.mov', '.webm', '.mkv', '.m4v')
    AUDIO_EXT = ('.mp3', '.wav', '.m4a', '.ogg', '.flac', '.aac')   # V0.4.47 聲音檔（照聲音對嘴）
    # ⬇ 內建流程用到的模型：檔名 → (資料夾, 下載網址, 大約大小)。都是 Comfy-Org 官方重新打包的版本
    MODEL_SRC = {
        'wan_animate_2_distill_int8_convrot.safetensors': ('diffusion_models', 'https://huggingface.co/Comfy-Org/Wan-Animate-2/resolve/main/diffusion_models/wan_animate_2_distill_int8_convrot.safetensors', 15.5e9),
        'lucy-edit-1.1-dev-cui-fp16.safetensors': ('diffusion_models', 'https://huggingface.co/decart-ai/Lucy-Edit-Dev-ComfyUI/resolve/main/lucy-edit-1.1-dev-cui-fp16.safetensors', 10.0e9),   # V0.4.52 👗 Lucy 只換衣服
        'wan2.2_vae.safetensors': ('vae', 'https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/vae/wan2.2_vae.safetensors', 1.4e9),
        'umt5_xxl_fp8_e4m3fn_scaled.safetensors': ('text_encoders', 'https://huggingface.co/Comfy-Org/Wan-Animate-2/resolve/main/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors', 6.27e9),
        'clip_vision_h.safetensors': ('clip_vision', 'https://huggingface.co/Comfy-Org/Wan-Animate-2/resolve/main/clip_vision/clip_vision_h.safetensors', 1.18e9),
        'Wan2_1_VAE_bf16.safetensors': ('vae', 'https://huggingface.co/Comfy-Org/Wan-Animate-2/resolve/main/vae/Wan2_1_VAE_bf16.safetensors', 0.242e9),
        # V0.1.15 MiniMax H3（官方範本用的檔；Comfy-Org 重新打包）＋ turbo 8 步 LoRA（lightx2v）
        'Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors': ('loras', 'https://huggingface.co/lightx2v/Qwen-Image-Edit-2511-Lightning/resolve/main/Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors', 0.85e9),
        # V0.1.32 Qwen-Image-2.1 Turbo（7B，INT8）／FLUX.2 Klein 4B（4 步）：都塞得進 12GB
        'qwen_image_2.1_turbo_int8_convrot.safetensors': ('diffusion_models', 'https://huggingface.co/Comfy-Org/Qwen-Image-2.1/resolve/main/diffusion_models/qwen_image_2.1_turbo_int8_convrot.safetensors', 7.3e9),
        'qwen3vl_8b_int8_convrot.safetensors': ('text_encoders', 'https://huggingface.co/Comfy-Org/Qwen-Image-2.1/resolve/main/text_encoders/qwen3vl_8b_int8_convrot.safetensors', 9.0e9),
        'qwen_image_2.1_vae_bf16.safetensors': ('vae', 'https://huggingface.co/Comfy-Org/Qwen-Image-2.1/resolve/main/vae/qwen_image_2.1_vae_bf16.safetensors', 0.5e9),
        'qwen3vl_8b_w4a8.safetensors': ('text_encoders', 'https://huggingface.co/Comfy-Org/Qwen-Image-2.1/resolve/main/text_encoders/qwen3vl_8b_w4a8.safetensors', 5.88e9),
        'flux-2-klein-4b-fp8.safetensors': ('diffusion_models', 'https://huggingface.co/black-forest-labs/FLUX.2-klein-4b-fp8/resolve/main/flux-2-klein-4b-fp8.safetensors', 4.0e9),
        'qwen_3_4b.safetensors': ('text_encoders', 'https://huggingface.co/Comfy-Org/z_image_turbo/resolve/main/split_files/text_encoders/qwen_3_4b.safetensors', 8.0e9),
        'flux3-image-klein-int8-convrot.safetensors': ('diffusion_models', 'https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy/resolve/main/diffusion_models/flux3-image-klein-int8-convrot.safetensors', 5.83e9),   # V0.4.94 要先在 Hugging Face 同意授權
        'qwen3vl_4b_int8_convrot.safetensors': ('text_encoders', 'https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy/resolve/main/text_encoders/qwen3vl_4b_int8_convrot.safetensors', 4.9e9),
        'flux2-vae.safetensors': ('vae', 'https://huggingface.co/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors', 0.34e9),
        'qwen_image_edit_2511_int8_convrot.safetensors': ('diffusion_models', 'https://huggingface.co/Comfy-Org/Qwen-Image-Edit_ComfyUI/resolve/main/split_files/diffusion_models/qwen_image_edit_2511_int8_convrot.safetensors', 20.4e9),
        'minimax_h3_fl2va_pruned_int8_convrot.safetensors': ('diffusion_models', 'https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors', 19.5e9),
        'minimax_h3_fl2va_int8_convrot.safetensors': ('diffusion_models', 'https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/diffusion_models/minimax_h3_fl2va_int8_convrot.safetensors', 31.7e9),
        'qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors': ('text_encoders', 'https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors', 14.6e9),
        'qwen3vl_32b_minimax_h3_int8_convrot.safetensors': ('text_encoders', 'https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors', 25.3e9),
        'minimax_h3_video_vae_int8_convrot.safetensors': ('vae', 'https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/vae/minimax_h3_video_vae_int8_convrot.safetensors', 2.5e9),
        'minimax_h3_video_vae_fp16.safetensors': ('vae', 'https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/vae/minimax_h3_video_vae_fp16.safetensors', 4.9e9),
        'minimax_h3_audio_vae_fp32.safetensors': ('vae', 'https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/vae/minimax_h3_audio_vae_fp32.safetensors', 0.6e9),
        'minimax_h3_ref2va_pruned_int8_convrot.safetensors': ('diffusion_models', 'https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors', 19.5e9),
        'minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors': ('loras', 'https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/loras/minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors', 1.0e9),
        # ComfyUI 0.35 以上的「Fun ControlNet」（照原影片動作重做，例如加一頂帽子）會用到
        'minimax_h3_fun_controlnet_union_pruned_int8_convrot.safetensors': ('model_patches', 'https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/model_patches/minimax_h3_fun_controlnet_union_pruned_int8_convrot.safetensors', 3.0e9),
        'sdpose_wholebody_fp16.safetensors': ('checkpoints', 'https://huggingface.co/Comfy-Org/SDPose/resolve/main/checkpoints/sdpose_wholebody_fp16.safetensors', 2.0e9),
        'rt_detr_v4-x-hgnet_fp16.safetensors': ('diffusion_models', 'https://huggingface.co/Comfy-Org/SDPose/resolve/main/diffusion_models/rt_detr_v4-x-hgnet_fp16.safetensors', 0.2e9),
        'fastvideo_fasth3_8step_v2_pruned_int8_convrot.safetensors': ('diffusion_models', 'https://huggingface.co/FastVideo/FastVideo-FastH3-Comfy/resolve/main/diffusion_models/fastvideo_fasth3_8step_v2_pruned_int8_convrot.safetensors', 20.61e9),   # V0.4.46 FastH3：H3 蒸餾成 8 步＋稀疏注意力（官方範本）
        'minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors': ('loras', 'https://huggingface.co/lightx2v/Minimax-h3-Turbo/resolve/main/minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors', 1.0e9),
    }

    @classmethod
    def is_video_name(cls, n): return str(n or '').lower().endswith(cls.VIDEO_EXT)

    def gen_boot(self):
        """剛開程式：預設流程放進 Data\\workflows；上次沒做完的工作接著排隊."""
        self.gen_presets()
        threading.Thread(target=self._late_clean, name='LateClean', daemon=True).start()   # V0.4.92 清理改成開程式 10 分鐘後才慢慢做（共用規則 3：不要一開就大量讀寫）
        try: crashed = json.loads((self.data / 'run_state.json').read_text(encoding='utf-8')).get('clean') is False   # 上次是當機／閃退（不是正常關掉）
        except Exception: crashed = False
        run = self.db.q("SELECT id FROM gen_jobs WHERE state='run'")
        CN = {k: int(v) for k, v in dict(self.cfg.get('gen_crash_n') or {}).items()}; ids = []
        if crashed and run:                                                    # V0.4.92 當機／斷電：排隊的不暫停，自己接著做；做到一半的放回去重來。同一個工作 2 次都這樣 → 多半是它把電腦弄當的，跳過它（保護）
            HU = self._helper_urls()
            for r in run:
                i = int(r['id']); lane = str((self.db.one('SELECT lane FROM gen_jobs WHERE id=?', (i,)) or {'lane': ''})['lane'] or '')
                if lane in HU: continue                                        # 在幫手那台算的：跟這台當機沒關係
                CN[str(i)] = CN.get(str(i), 0) + 1
                if CN[str(i)] >= 2: ids.append(i)
            self.log.w(f'⚠ 生圖：上次意外關閉時正在跑 {len(run)} 個 → 放回排隊自己重做' + (f'；#{"、#".join(map(str, ids))} 已經 2 次，跳過' if ids else ''))
        if ids:
            self.db.xm("UPDATE gen_jobs SET state='fail', msg=? WHERE id=?", [('電腦／程式 2 次意外關閉時都正在跑這個（可能就是它把電腦弄當的），先跳過，後面的照做；要的話按「↻ 再跑一次」，或先把寬高、每段幾格調小', i) for i in ids])
        rows = self.db.q("SELECT id FROM gen_jobs WHERE state IN ('wait','run') ORDER BY id")
        live = {str(int(r['id'])) for r in rows}; CN = {k: v for k, v in CN.items() if k in live}
        if CN != (self.cfg.get('gen_crash_n') or {}): self.cfg.set('gen_crash_n', CN)
        if rows:
            self.db.x("UPDATE gen_jobs SET state='wait', msg='' WHERE state IN ('wait','run')")
            with self.lock:
                for r in rows: self.gen_q.append(int(r['id']))
            self.log.w(f'生圖：上次沒做完的 {len(rows)} 個接著排隊')

    LATE_WAIT = 600

    def _late_clean(self):
        """自己會跑的清理（回收桶過期的、很久沒看的縮圖）：開程式 10 分鐘後才開始，一個一個慢慢刪，電腦忙就等."""
        t0 = time.time()
        while time.time() - t0 < self.LATE_WAIT:
            if self.stop_all: return
            time.sleep(1)
        idle = lambda: self._wait_quiet(3600)
        try: self.gen_trash_purge_old(idle)
        except Exception: self.log.err('回收桶清理')
        try:                                                                 # V0.2.15 縮圖快取：60 天沒用到的清掉（要看會再做）
            td = self.data / 'thumbs'; old = time.time() - 60 * 86400
            for k, f in enumerate(td.glob('*.jpg') if td.is_dir() else []):
                if self.stop_all: return
                if k % 50 == 0: idle(); time.sleep(0.2)
                if f.stat().st_atime < old and f.stat().st_mtime < old: f.unlink(); time.sleep(0.02)
        except Exception: pass

    def _wait_quiet(self, sec=60, cpu=60):
        """等到這台不忙（CPU 低於 cpu %）再往下做，最多等 sec 秒."""
        t0 = time.time()
        while float(self.perf.cpu or 0) >= cpu and time.time() - t0 < sec and not self.stop_all: time.sleep(1)

    def gen_presets(self):
        """內建的流程放進 Data\\workflows（每個只放一次，你改過、刪掉都不會再蓋回來；熱更新進來的新流程也會放）."""
        wd = self.data / 'workflows'
        if not self.cfg.get('gen_animate_removed'):                          # V0.1.15 影片換主角（Wan Animate 2）先拿掉：搬到 _old（要用可以搬回來）
            try:
                p = wd / '影片換主角.json'
                if p.exists():
                    bk = wd / '_old'; bk.mkdir(parents=True, exist_ok=True); shutil.move(str(p), str(bk / f'影片換主角_{time.strftime("%Y%m%d_%H%M%S")}.json'))
                    self.log.w('生圖：「影片換主角」流程先拿掉（搬到 Data\\workflows\\_old）')
                self.cfg.set('gen_animate_removed', True); self.cfg.set('gen_preset3_done', True)
            except Exception: self.log.err('拿掉影片換主角')
        for key, fn, nm in (('gen_preset_done', 'wf_GROK.json', 'GROK 改圖'), ('gen_preset2_done', 'wf_merge2.json', '兩張圖合併'),
                            ('gen_preset4_done', 'wf_GROK_fast.json', 'GROK 改圖（快速）'),
                            ('gen_preset5b_done', 'wf_GROK_int8.json', 'GROK 改圖（INT8 快）'),
                            ('gen_preset6_done', 'wf_merge_int8.json', '兩張圖合併（INT8 快）'),
                            ('gen_preset7_done', 'wf_merge3_int8.json', '三張圖合併（人物＋衣服＋場景）'),
                            ('gen_preset8_done', 'wf_lucy.json', '👗 Lucy 只換衣服（測試）'),
                            ('gen_preset10_done', 'wf_merge_qwen21.json', '兩張圖合併（Qwen 2.1 省顯存）'),   # V0.4.94 省顯存的兩套，跟 GROK 合併同樣的功能，拿來比速度和顯存（都是縮到長邊約 960、只用內建節點）
                            ('gen_preset11_done', 'wf_merge_flux3.json', '兩張圖合併（FLUX 3 最小）'),
                            ('gen_preset12_done', 'wf_merge_qwen21_pose.json', '兩張圖合併＋擺姿勢（Qwen 2.1）'),   # V0.5.02 圖一人物、圖二衣服、圖三骨架
                            ('gen_preset9_done', 'wf_rtx_up.json', 'NVIDIA RTX 放大到 4K'),
                            ('gen_preset14_done', handfix.FILES['q25'], handfix.NAMES['q25']), ('gen_preset15_done', handfix.FILES['q21'], handfix.NAMES['q21']), ('gen_preset16_done', handfix.FILES['f3'], handfix.NAMES['f3']),   # V0.5.19 ✋ 手腳修真實
                            ('gen_preset13_done', 'wf_vcloth.json', '👗 影片換衣服（照衣服圖）')):   # V0.5.13 Grok 研發：影片＋衣服圖   # V0.4.86 ✨ 做完放大到 4K：NVIDIA RTX Video Super Resolution（要先在 ComfyUI 的 Manager 裝「RTX」那一包節點）   # V0.4.52 Lucy Edit 1.1：不用遮罩，只換衣服（要先裝 Lucy-Edit-ComfyUI 擴充）   # V0.2.69 一次換衣服又換場景   # V0.2.36 圖一人物＋圖二衣服／場景／動作，跟 GROK INT8 同一個模型   # 5b：加速 LoRA 換 2511 專用、取樣 euler／simple（舊的覆蓋，備份到 _old）   # 主模型換官方 INT8 ConvRot：RTX 30 沒有 fp8 運算，int8 直接算比較快   # 快速版：拿掉每張都清記憶體的節點（模型、LoRA、步數都一樣）   # 第一次才放，之後不覆蓋
            pre = HERE / fn
            if not self.cfg.get(key) and pre.exists():
                dst = wd / f'{nm}.json'
                if dst.exists() and key.endswith('b_done'):                 # 改版的預設流程：舊的備份後換掉
                    bk = wd / '_old'; bk.mkdir(exist_ok=True); shutil.copy2(str(dst), str(bk / f'{dst.stem}_{time.strftime("%Y%m%d_%H%M%S")}.json')); dst.unlink()
                if not dst.exists(): shutil.copy2(str(pre), str(dst)); self.log.w(f'生圖：放好預設流程 {nm}')
                self.cfg.set(key, True)
                if key == 'gen_preset13_done':
                    try: self.wf_grok(nm, True)
                    except Exception: self.log.err('Grok 研發：放影片換衣服')

    # ---- 從 ComfyUI 內建的官方範本做流程（例如 MiniMax H3）：ComfyUI 本身就有範本檔（/templates/名字.json），抓下來、子圖展開、改成適合這台的預設
    TEMPLATES = [('video_minimax_h3_i2v', 'H3 照片動起來'), ('video_minimax_h3_multiframe_reference', 'H3 照片動起來（臉穩定）'), ('video_minimax_h3_multiframe_reference', 'H3 照片動起來（臉穩定＋聲音）'), ('video_minimax_h3_t2v', 'H3 文字生影片'), ('video_minimax_h3_i2v', 'H3 圖生影片'), ('video_minimax_h3_r2v', 'H3 參考生影片'),
                 ('video_minimax_h3_fun_controlnet_union', 'H3 照影片動作重做'),
                 ('video_minimax_h3_character_swap', '🧑 影片換人（換成照片裡的人）'),   # V0.4.64 MiniMax H3 換角色 LoRA：影片裡的人換成照片的人，動作、背景、鏡頭不變（朋友推薦的 H3，皮膚很真）
                 ('video_wan21_scail2_character_replacement_int8', '🕺 影片換角色（換掉影片裡的人）'),   # V0.4.23 換 INT8 版（RTX 30 沒有 fp8 運算，int8 比較快）   # V0.4.18 SCAIL-2：跳舞影片＋一張照片 → 影片裡的人換成照片的人，背景、動作不變（官方範本，核心節點就能跑）
                 ('video_wan_animate2_distilled', '🕺 照片照著影片跳（Wan Animate 2）'),
                 ('video_wan2_2_14B_animate', '🕺 換掉影片裡的人（保留背景、Wan 14B）'),   # V0.4.81 官方 WanAnimate 14B：框出影片裡的人換成照片的人、背景保留（含 SAM3/DWPose 遮罩，要裝自訂節點）
                 ('video_capybara_v0_1_video_edit', '👗 影片換裝（打字改衣服、顏色、配件）'),   # V0.4.28 獨立功能：影片＋一句話 → 人、動作、背景不變，只改說的那樣（Capybara，核心節點）   # V0.4.23 換蒸餾 INT8 版（步數少、快）            # V0.4.18 照片裡的人（或狗）照影片的動作跳，背景照提示詞
                 ('video_minimax_h3_i2v', 'H3 首尾幀生影片'),
                 ('video_ltx2_3_ia2v', '🗣 照聲音對嘴（LTX-2.3）'),
                 ('video_ltx2_3_i2v', '⚡ LTX 快速草稿（圖生影片）'),   # V0.4.82 LTX2.3 圖生影片官方範本：最省顯存、先看構圖對不對（草稿畫質），再用別的流程重做
                 ('utility_seedvr2_3b_int8_upscale_video', 'SeedVR2 影片放大（1080p）'),   # V0.4.57 Lucy 做完自動放大（照著做好的影片補細節）   # V0.4.47 照片＋一段聲音 → 對嘴講話的影片（發音照聲音檔，最準；官方範本，核心節點）
                 ('video_fastvideo_fasth3_i2v', '⚡ FastH3 照片動起來（8 步快）'), ('video_fastvideo_fasth3_i2v', '⚡ FastH3 首尾幀（8 步快）'),   # V0.4.46 官方 FastH3（蒸餾 8 步＋VSA 稀疏注意力，不用 LoRA）                  # V0.2.35 兩張圖（開始、結束畫面）＋一句話 → 中間的動作
                 ('image_qwen_image_2_1_turbo_image_edit', 'Qwen 2.1 Turbo 改圖')]   # V0.1.78 實測後只留這個（23.6 秒、效果可以）＋你的 GROK INT8（40 秒、效果最好）
    # V0.1.33 🧪 比較用的改圖模型（官方範本自動做成流程；模型等你按下載才會抓）
    _OLD_LINEUP = [
        # (流程名字, 範本, 步數, 授權, 一句話)
        ('GROK 改圖（INT8 快）', '', 4, 'Apache 2.0（Qwen-Image-Edit 本身可商用；LoRA 看各自授權）', '你原本的：Qwen-Image-Edit 2511 20B＋Lightning＋snofs；12GB 放不下要邊搬邊算'),
        ('FLUX Klein 4B 改圖', 'image_flux2_klein_image_edit_4b_distilled', 4, 'Apache 2.0（可商用）', '4B 最快，3060 一張約 15 秒'),
        ('Qwen 2.1 Turbo 改圖', 'image_qwen_image_2_1_turbo_image_edit', 8, '研究用', 'Qwen 最新 7B，INT8 約 7GB'),
        ('Qwen 2.1 Turbo 改圖（省記憶體）', 'image_qwen_image_2_1_turbo_image_edit', 8, '研究用', '同上，但文字編碼器換官方 W4A8 版（8.7→5.9GB），12GB 顯卡搬進搬出少很多，「讀圖／提示詞」應該更快'),
        ('FLUX 3 Klein 改圖', 'image_flux3_klein_distilled_image_edit', 16, 'FLUX 社群授權（年收 500 萬美元以下可商用）', '2026/10 BFL 新款 5.6B，官方說改圖品質開源第一'),
        ('Mage-Flow Turbo 改圖', 'image_mage_flow_edit_turbo_int8', 4, 'MIT（可商用）', '微軟 4B，4 步，GEdit 開源前段班'),
        ('Fibo 2 Turbo 改圖', 'image_fibo2_edit_turbo_pe', 4, 'CC BY-NC（不能商用）', 'Bria 8B，Artificial Analysis 改圖榜開源第一'),
        ('FLUX Klein 9B 改圖', 'image_flux2_klein_9b_kv_image_edit', 4, 'FLUX 非商用', '9B＋KV 快取，比 4B 細一點'),
        ('Qwen 2.1 改圖（25 步）', 'image_qwen_image_2_1_image_edit', 25, '研究用', '2.1 原版，慢但最細，拿來當畫質參考'),
        ('FireRed 1.1 改圖', 'image_firered_image_edit1_1', 8, '看 FireRed 授權', '小紅書 Qwen 系 20B＋Lightning 8 步，人像好'),
        ('Boogu 改圖', 'image_boogu_image_0_1_edit_int8', 25, 'Apache 2.0（可商用）', '10B，25 步，慢（一張幾分鐘）'),
        ('JoyAI 改圖', 'image_joyai_image_edit', 40, 'Apache 2.0（可商用）', '京東 16B，40 步，很慢（一張可能 5～10 分鐘）'),
        ('MOSS 改圖', 'image_moss_image_edit', 30, '看 MOSS 授權', '復旦 MOSS，30 步'),
        ('P-H3 改圖', 'image_p_h3_image_edit', 8, '看 PrunaAI／MiniMax 授權', '用你影片已經下載的 H3 大模型（19.5GB）改圖，只要再下載文字編碼器＋VAE＋LoRA；8 步，但 12GB 放不下會邊搬邊算'),
    ]
    # 同一個模型、不同設定（比較頁一欄一種）：(欄名, 流程, {參數名結尾: 值}, 說明)
    _OLD_VARIANTS = [
        ('FLUX Klein 4B（1.5MP 高解析）', 'FLUX Klein 4B 改圖', {'.megapixels': 1.5}, '照片縮到 150 萬像素再改：細節多，慢一點'),
        ('Qwen 2.1 Turbo（768 快速）', 'Qwen 2.1 Turbo 改圖', {'.resolution': 768}, '照片縮到約 768×768：快很多，細節少一點'),
        ('FLUX 3 Klein（8 步快速）', 'FLUX 3 Klein 改圖', {'.steps': 8}, '步數砍一半：快一倍，看品質掉多少'),
        ('Qwen 2.1（12 步）', 'Qwen 2.1 改圖（25 步）', {'.steps': 12}, '原版 25 步砍一半：速度和畫質的中間值'),
        ('Mage-Flow Turbo（1.5MP）', 'Mage-Flow Turbo 改圖', {'.megapixels': 1.5}, '照片大一點再改'),
    ]
    # V0.1.40 其他好用的：文字生圖（不用照片）、去背
    _OLD_EXTRA = [('image_qwen_image_2_1_turbo_t2i', 'Qwen 2.1 Turbo 文字生圖'), ('image_z_image_turbo_int8', 'Z-Image Turbo 文字生圖'),
                 ('image_flux3_klein_distilled_t2i', 'FLUX 3 Klein 文字生圖'), ('image_qwen_image_2_1_background_removal', 'Qwen 2.1 去背'),
                 ('utility_seedvr2_3b_int8_upscale_image', 'SeedVR2 放大 2 倍'), ('utility_video_frame_interpolation', 'FILM 補幀（影片更順）')]
    UPSCALE_WF = 'SeedVR2 放大 2 倍'
    RTX_UP = 'NVIDIA RTX 放大到 4K'           # V0.4.86 內建流程（app/wf_rtx_up.json）：LoadImage → RTXVideoSuperResolution → SaveImage；倍數送出前照圖的大小算
    RTX_NODE = 'RTXVideoSuperResolution'
    RTX_HELP = '這台 ComfyUI 沒有 NVIDIA RTX 的放大節點：在 ComfyUI 的 Manager 搜尋「RTX」，裝「ComfyUI Nvidia VFX Nodes」（以前叫 Nvidia RTX Nodes），重開 ComfyUI；或把放大方式改成 SeedVR2'
    UP_SIDE = 3840                             # 「4K」＝長邊 3840
    POST = {'upscale': ('SeedVR2 放大 2 倍', 'utility_seedvr2_3b_int8_upscale_image', '✨ 排好放大了（SeedVR2 2 倍）'),
            'interp': ('FILM 補幀（影片更順）', 'utility_video_frame_interpolation', '🎞 排好補幀了（每兩格中間補一格，變順 2 倍）')}
    TPL_CR = {'Qwen 2.1 去背': {'blank_ok': True, 'placeholder': '不用打字，直接按開始就會把背景去掉（輸出透明 PNG）。也可以寫要留下什麼，例如：只留下人'},
              'Qwen 2.1 Turbo 文字生圖': {'placeholder': '描述你要的畫面（中文可以），例如：清晨的台北街頭，一個穿紅色雨衣的女孩撐傘走過，電影感'},
              'Z-Image Turbo 文字生圖': {'placeholder': '描述你要的畫面，例如：一隻橘貓趴在窗邊曬太陽，柔和自然光，寫實照片'},
              'FLUX 3 Klein 文字生圖': {'placeholder': '描述你要的畫面，例如：極簡風海報，標題「夏日特賣」，粉色背景'},
              'FILM 補幀（影片更順）': {'blank_ok': True, 'placeholder': '不用打字：放一支影片，每兩格中間補一格（FILM），播起來更順。影片結果下面也有「🎞 補幀」按鈕'},
              'P-H3 改圖': {'prompt_tpl': 'Request: {action}', 'placeholder': '一句話寫要改什麼（英文效果最好），例如：change the dress to pink silk'},
              '🕺 影片換角色（換掉影片裡的人）': {'blank_ok': True, 'placeholder': '不用打字也可以：照片放「要換上去的人」、影片放「原本跳舞的影片」，按開始 → 影片裡的人換成照片的人，動作、背景、鏡頭都不變。可以寫一句描述新角色（英文效果好），例如：a man in a black leather jacket'},
              '👗 影片換裝（打字改衣服、顏色、配件）': {'placeholder': '寫要改什麼（英文效果最好），其他都不變，例如：\nChange her white top to a pink top with the same style, keep everything else the same\nAdd black round glasses to the woman\nChange the sneakers to red high heels'},
              '🕺 照片照著影片跳（Wan Animate 2）': {'placeholder': '照片放要跳舞的人（或你家的狗），影片放跳舞的影片；這裡寫背景，例如：on a bright stage with colorful lights'},
              '🕺 換掉影片裡的人（保留背景、Wan 14B）': {'blank_ok': True, 'placeholder': '照片放「要換上去的人」、影片放「原本的影片」→ 框出影片裡的人換成照片的人，背景、鏡頭都留著。要先在 ComfyUI 裝遮罩相關的自訂節點（SAM／DWPose 那些），缺哪個會清楚告訴你'},
              'SeedVR2 影片放大（1080p）': {'blank_ok': True, 'placeholder': '不用打字：放一支影片，放大到長邊約 1920（1080p），照著原本的畫面補細節'},
              '🗣 照聲音對嘴（LTX-2.3）': {'placeholder': '照片放要講話的人；聲音檔在 Stable 分頁「🗣 照稿對嘴」放。這裡可以寫動作／場景（英文效果好），例如：a man holding a product, talking to the camera in a meeting room'},
              '⚡ LTX 快速草稿（圖生影片）': {'placeholder': '放一張照片＋寫動作（英文效果好），例如：she slowly turns and smiles at the camera。⚡ 這是「草稿」：最省顯存、最快，先看構圖／動作對不對，確定了再用別的流程重做出高畫質'},
              'SeedVR2 放大 2 倍': {'blank_ok': True, 'placeholder': '不用打字：照片放大 2 倍、補細節（SeedVR2 3B，1 步）。結果頁每張圖也有「✨ 放大」按鈕'}}
    TPL_SET = {'SeedVR2 放大 2 倍': {('ResizeImageMaskNode', 'resize_type.multiplier'): 2}}   # 範本做好後改的預設值
    VARIANTS = {}
    # V0.1.78 你實測後只要這兩個；其他試過的模型（流程＋模型檔）可以在「🧩 模型檔 → 🧹 精簡」一次刪掉
    LINEUP = [('GROK 改圖（INT8 快）', '', 4, 'Apache 2.0（Qwen-Image-Edit 本身可商用；LoRA 看各自授權）', '效果最好：Qwen-Image-Edit 2511＋Lightning＋snofs，實測一張約 40 秒'),
              ('Qwen 2.1 Turbo 改圖', 'image_qwen_image_2_1_turbo_image_edit', 8, '研究用', '速度最快、效果可以：Qwen 2.1 7B INT8，實測一張約 24 秒')]
    CMP_VARIANTS = []
    EXTRA_TPL = []
    RETIRED_WFS = sorted(({n for n, *_x in _OLD_LINEUP} | {n for _t, n in _OLD_EXTRA} | {'Qwen 2.1 Turbo 改圖（省記憶體）'}) - {'GROK 改圖（INT8 快）', 'Qwen 2.1 Turbo 改圖'})
    for _n, _t, *_x in LINEUP:
        if _t and (_t, _n) not in TEMPLATES: TEMPLATES.append((_t, _n))
    del _n, _t, _x
    TPL_VER = 4                                                              # 範本轉換方式改了 → 自動重抓一次（V0.1.17：子圖欄位對錯位置）

    def gen_from_template(self, tpl, name=None, force=False):
        """抓 ComfyUI 的官方範本存成流程。回傳流程名字；ComfyUI 沒開／沒有這個範本丟錯."""
        tpl = re.sub(r'[^0-9A-Za-z_.-]', '', str(tpl or '')).replace('.json', '')
        if not tpl: raise comfy.ComfyError('範本名稱不對')
        name = name or next((n for t, n in self.TEMPLATES if t == tpl and n not in (self.SIMPLE_NAME, self.FACE_NAME, self.VOICE_NAME, self.FL_NAME, self.FAST_NAME, self.FAST_FL_NAME)), None) or tpl
        p = self.gen_wf_path(name)
        if p.exists() and not force: return name
        st = self.comfy_status(True)
        if not st['ok']: raise comfy.ComfyError('ComfyUI 沒開，抓不到範本（先開 ComfyUI）')
        C = comfy.Comfy(st['url']); data = None; err = ''
        for path in (f'/templates/{tpl}.json', f'/api/templates/{tpl}.json'):
            try:
                data = C._req(path, timeout=20)
                if data.lstrip()[:1] in (b'{', b'['): break
                data = None; err = '回來的不是範本檔'
            except Exception as ex: err = str(ex)
        if not data:                                                        # V0.4.67 你的 ComfyUI 比較舊、還沒有這個範本：用程式自己帶的那一份（例如 12/22 才出的 H3 換人）
            bp = HERE / f'tpl_{tpl}.json'
            if bp.is_file(): data = bp.read_bytes(); self.log.w(f'生圖：ComfyUI 裡沒有範本 {tpl}，用程式自己帶的那份')
        if not data: raise comfy.ComfyError(f'你的 ComfyUI 裡找不到範本「{tpl}」（{err[:120]}）：ComfyUI 可能要更新')
        raw = json.loads(data.decode('utf-8-sig'))
        if tpl.startswith('video_minimax_h3'): raw = self._h3_defaults(raw, tpl, name)
        if tpl.startswith('video_fastvideo_fasth3'): raw = self._fast_defaults(raw, name)
        wf = comfy.load_workflow(json.dumps(raw))
        if tpl.startswith(('image_', 'utility_')): wf = self._img_defaults(wf, tpl)
        if tpl.startswith('video_wan21_scail2'):   # V0.4.23 跳舞影片多半是直的：預設 512×896（範本是橫的 896×512）
            scn = list(wf.get('nodes') or [])                                 # V0.4.79 新版範本把寬高放進子圖 → 連子圖裡的 PrimitiveInt 一起改
            for g in (wf.get('definitions', {}) or {}).get('subgraphs') or []: scn += list(g.get('nodes') or [])
            for n in scn:
                t = str(n.get('title') or ''); wv = n.get('widgets_values')
                if n.get('type') == 'PrimitiveInt' and isinstance(wv, list) and wv:
                    if 'Width' in t: wv[0] = 512
                    elif 'Height' in t: wv[0] = 896
        if name in self.TPL_CR: wf.setdefault('extra', {}).setdefault('cr', {}).update(self.TPL_CR[name])
        for (c, k), v in (self.TPL_SET.get(name) or {}).items():
            for n in wf.get('nodes') or []:
                if n.get('type') == c: n.setdefault('_wset', {})[k] = v
        for old, new in (self.VARIANTS.get(name) or {}).items():           # 同一個範本的變化版：換某個模型檔
            for n in wf.get('nodes') or []:
                wv = n.get('widgets_values')
                if isinstance(wv, list) and wv and wv[0] == old: wv[0] = new
                for k, v in list((n.get('_wset') or {}).items()):
                    if v == old: n['_wset'][k] = new
        self._tpl_models(raw)
        self.gen_wf_save(name, json.dumps(wf, ensure_ascii=False)); self.log.w(f'生圖：從 ComfyUI 官方範本 {tpl} 做好流程「{name}」')
        return name

    @staticmethod
    def _ui_drop(wf, ids):
        """（展開後的）流程拿掉一些節點，連到它們的線一起清掉."""
        ids = set(ids)
        wf['nodes'] = [n for n in wf.get('nodes') or [] if n['id'] not in ids]
        wf['links'] = [l for l in wf.get('links') or [] if l[1] not in ids and l[3] not in ids]
        keep = {l[0] for l in wf['links']}
        for n in wf['nodes']:
            for i in n.get('inputs') or []:
                if i.get('link') is not None and i['link'] not in keep: i['link'] = None
            for o in n.get('outputs') or []:
                if o.get('links'): o['links'] = [x for x in o['links'] if x in keep]
        return wf

    PE_NODES = {'TextGenerate', 'TextGenerateV2', 'PreviewAny'}                 # 「提示詞自動改寫」用的（多跑一個大語言模型，慢）
    SHOW_NODES = {'ImageCompare', 'PreviewAny', 'PreviewImage', 'MarkdownNote', 'Note'}  # 只是給人看的

    @classmethod
    def _tpl_clean(cls, wf, prefix='CR'):
        """官方「改圖」範本（已展開子圖）→ 適合 App 跑：
        ① 範本裡關掉的節點拿掉；② 提示詞如果經過「自動改寫」（TextGenerate → 開關 → PreviewAny）就剪掉，直接吃你打的字；
        ③ SaveImageAdvanced 換成一般 SaveImage；④ 只留跟「存圖」有關的節點（比較滑桿、改寫用的語言模型、沒接的讀圖都拿掉）."""
        N = {n['id']: n for n in wf.get('nodes') or []}; L = wf.get('links') or []; lk = {l[0]: l for l in L}
        for n in N.values():                                                 # 略過（bypass）的節點：後面接它的改接它前面同型別的來源（像 ComfyUI 一樣直通）
            if n.get('mode') != 4: continue
            for l in L:
                if l[1] != n['id']: continue
                outs = n.get('outputs') or []; ot = outs[l[2]].get('type') if l[2] < len(outs) else l[5] if len(l) > 5 else None
                src = next((lk[i['link']] for i in n.get('inputs') or [] if i.get('link') in lk and (i.get('type') == ot or ot in (None, '*'))), None)
                if src is not None and N.get(src[1], {}).get('mode') != 4: l[1], l[2] = src[1], src[2]
        cls._ui_drop(wf, [n['id'] for n in N.values() if n.get('mode') in (2, 4)])
        N = {n['id']: n for n in wf['nodes']}; L = wf['links']; lk = {l[0]: l for l in L}

        def from_pe(nid, depth=0):                                           # 這條線的來源是不是「改寫」那一串
            n = N.get(nid)
            if n is None or depth > 6: return False
            if n.get('type') in cls.PE_NODES: return True
            if n.get('type') in ('ComfySwitchNode', 'StringConcatenate', 'RegexReplace'):
                return any(i.get('link') in lk and from_pe(lk[i['link']][1], depth + 1) for i in n.get('inputs') or [])
            return False
        for n in N.values():
            if n.get('type') in cls.PE_NODES or n.get('type') == 'ComfySwitchNode': continue
            for i in n.get('inputs') or []:
                if i.get('link') in lk and str(i.get('type')) == 'STRING' and from_pe(lk[i['link']][1]):
                    i['link'] = None; (n.get('_wset') or {}).pop(i.get('name'), None)
                    if isinstance(i.get('widget'), dict) and isinstance(n.get('widgets_values'), list):
                        n.setdefault('_wset', {})[i['widget'].get('name') or i['name']] = ''
        wf['links'] = [l for l in L if any(i.get('link') == l[0] for i in (N.get(l[3]) or {}).get('inputs') or [])]
        for n in N.values():
            if n.get('type') == 'SaveImageAdvanced':
                n['type'] = 'SaveImage'; n['widgets_values'] = [prefix]; n['outputs'] = []; n.pop('_wset', None)
                n['inputs'] = [i for i in n.get('inputs') or [] if i.get('name') == 'images']
        for n in list(N.values()):                                           # 開關固定（沒接線）：直接接到選到的那邊，另一邊（例如沒用到的空白畫布）就會被清掉
            if n.get('type') != 'ComfySwitchNode': continue
            ins = {i.get('name'): i for i in n.get('inputs') or []}
            if (ins.get('switch') or {}).get('link') is not None: continue
            sw = (n.get('_wset') or {}).get('switch')
            if sw is None: wv = n.get('widgets_values'); sw = wv[0] if isinstance(wv, list) and wv else None
            if not isinstance(sw, bool): continue
            src = next((l for l in wf['links'] if l[0] == (ins.get('on_true' if sw else 'on_false') or {}).get('link')), None)
            if src is None: continue
            for l in wf['links']:
                if l[1] == n['id']: l[1], l[2] = src[1], src[2]
            for l in wf['links']:
                if l[3] == n['id']: l[3] = -1
            wf['links'] = [l for l in wf['links'] if l[3] != -1]; n['inputs'] = []
        outs = [n['id'] for n in N.values() if n.get('type') in comfy.STD_OUTPUTS and n.get('type') not in cls.SHOW_NODES]
        keep = set(outs); stack = list(outs); src = {}
        for l in wf['links']: src.setdefault(l[3], []).append(l[1])
        while stack:
            x = stack.pop()
            for y in src.get(x, []):
                if y not in keep: keep.add(y); stack.append(y)
        cls._ui_drop(wf, [n['id'] for n in wf['nodes'] if n['id'] not in keep])
        for n in wf['nodes']:
            if n.get('type') == 'LoadImage': n['title'] = '📷 照片'
            if n.get('type') == 'ImageScaleToTotalPixels' and isinstance(n.get('widgets_values'), list) and n['widgets_values'] and n['widgets_values'][0] == 'nearest-exact':
                n['widgets_values'][0] = 'lanczos'                             # 縮圖用 lanczos（nearest 邊緣會鋸齒）
        return wf

    IMG_PASS = {'ImageScaleToTotalPixels', 'ImageScale', 'ResizeImageMaskNode', 'VAEEncode', 'ImageScaleBy', 'FluxKontextImageScale'}

    @classmethod
    def _one_image(cls, wf):
        """範本示範「兩張圖合成」：只留第一張照片（一般改圖）。第二張那一串（縮放、VAE 編碼）拿掉；
        ReferenceLatent 接的是第二張的話直接跳過（條件照原本往下傳）."""
        loads = sorted([n for n in wf['nodes'] if n.get('type') == 'LoadImage'], key=lambda n: n['id'])
        if len(loads) < 2: return wf
        N = {n['id']: n for n in wf['nodes']}; L = wf['links']
        def first_slot(n):                                                    # 接到「image_1／image1／image0」的那張當第一張
            for l in L:
                if l[1] == n['id']:
                    tgt = N.get(l[3]) or {}; nm = next((i.get('name') for i in tgt.get('inputs') or [] if i.get('link') == l[0]), '')
                    if re.search(r'image_?[01]$', str(nm)): return 0
            return 1
        loads.sort(key=lambda n: (first_slot(n), n['id']))
        D = {n['id'] for n in loads[1:]}; ch = True
        while ch:
            ch = False
            for l in L:
                if l[1] in D and l[3] not in D and (N.get(l[3]) or {}).get('type') in cls.IMG_PASS: D.add(l[3]); ch = True
        for n in list(wf['nodes']):
            if n.get('type') != 'ReferenceLatent': continue
            lat = next((i for i in n.get('inputs') or [] if i.get('name') == 'latent'), None); cnd = next((i for i in n.get('inputs') or [] if i.get('name') == 'conditioning'), None)
            src_l = next((l for l in L if lat and l[0] == lat.get('link')), None); src_c = next((l for l in L if cnd and l[0] == cnd.get('link')), None)
            if src_l and src_l[1] in D and src_c:
                for l in L:
                    if l[1] == n['id']: l[1], l[2] = src_c[1], src_c[2]
                D.add(n['id'])
        return cls._ui_drop(wf, D)

    @classmethod
    def _img_defaults(cls, wf, tpl=''):
        """官方改圖範本 → 一張照片的一般改圖：清掉改寫／比較節點、只留第一張照片、加速 LoRA 打開、Qwen 2.1 照片縮到約 1024."""
        wf = cls._one_image(cls._tpl_clean(wf, re.sub(r'^image_', '', tpl)[:24] or 'CR'))
        for n in wf['nodes']:
            t = str(n.get('title') or '').lower(); wv = n.get('widgets_values')
            if n.get('type') == 'PrimitiveBoolean' and ('lightning' in t or 'turbo' in t) and isinstance(wv, list) and wv: wv[0] = True   # 例如 FireRed：開 Lightning 8 步
            if n.get('type') == 'TextEncodeQwenImage21':
                n.setdefault('_wset', {})['resolution'] = 1024
                if isinstance(wv, list) and wv: wv[0] = ''
        return wf

    def _tpl_models(self, raw):
        """範本裡寫的模型下載網址記下來（MODEL_SRC 沒列的也能一鍵下載）."""
        try:
            X = dict(self.cfg.get('model_src_x') or {}); n0 = len(X)
            for n in (raw.get('nodes') or []) + [m for g in (raw.get('definitions') or {}).get('subgraphs') or [] for m in g.get('nodes') or []]:
                for m in (n.get('properties') or {}).get('models') or []:
                    nm, url, d = m.get('name'), m.get('url'), m.get('directory')
                    if nm and url and d and url.startswith('https://huggingface.co/') and nm not in self.MODEL_SRC: X[nm] = [d, url, X.get(nm, [0, 0, None])[2]]
            if len(X) != n0: self.cfg.set('model_src_x', X)
        except Exception: self.log.err('記範本的模型網址')

    def model_src(self, fn):
        """模型檔名 → (資料夾, 網址, 大小或 None)."""
        b = os.path.basename(str(fn).replace('\\', '/'))
        s = self.MODEL_SRC.get(b)
        if s: return s
        try:
            import sdcpp as _sd                                               # V0.4.29 ⚡ Stable 分頁要的模型（跟 ComfyUI 共用資料夾）
            s = _sd.MODEL_SRC.get(b)
            if s: return s
        except ImportError: pass
        x = (self.cfg.get('model_src_x') or {}).get(b)
        return tuple(x) if x else None

    VCLOTH = '👗 影片換衣服（照衣服圖）'          # V0.5.13 Grok 研發：影片＋衣服圖
    VCLOTH_KEEP = 'Keep the face, mouth, lips, speaking motion, hair, hands, body motion and background exactly the same.'
    VCLOTH_PROMPT = 'Change only the clothes. ' + VCLOTH_KEEP   # 沒描述、使用者也沒打字時的退路；正常會先看衣服圖再寫進提示詞
    VCLOTH_CAP_ASK = ('Describe only the clothing in this image: colour, garment type, pattern or print, material, fit, and sleeve or length. '
                      'Do not describe any person, face, hair, body, or background. Reply with one short English sentence.')
    VCLOTH_CAP_MODELS = (('qwen3vl_4b_int8_convrot.safetensors', 'stable_diffusion'),   # V0.5.15 衣服圖描述：官方 TextGenerate 節點＋已有的 Qwen3-VL，約 6～8GB
                         ('qwen3vl_8b_w4a8.safetensors', 'qwen_image'),
                         ('qwen3vl_8b_int8_convrot.safetensors', 'qwen_image'))
    VCLOTH_COLOUR = ('black', 'white', 'red', 'blue', 'green', 'yellow', 'pink', 'purple', 'orange', 'brown', 'grey', 'gray', 'beige', 'navy', 'gold', 'silver', 'cream', 'ivory')
    VCLOTH_GARMENT = ('shirt', 'dress', 'skirt', 'pants', 'trousers', 'jeans', 'jacket', 'coat', 'hoodie', 'sweater', 'blouse', 'qipao', 'cheongsam', 'suit', 'shorts', 'top', 'gown', 'robe', 'vest', 'cardigan', 'uniform', 'kimono', 'hanfu')
    SIMPLE_NAME = 'H3 照片動起來'
    # V0.2.40 照 MiniMax 官方提示詞指南（I2VA）：第一行固定的對齊句，空一行，再寫 integrated_multimodal_description／overall_soundscape／non_diegetic_music
    SWAP_TPL = ('Replace the person in <Video 1> with the person in <Picture 1>. Match their face, hairstyle and skin tone exactly, with natural realistic skin. {action} '
                'Keep the original background, clothing, body movements, hand gestures, camera motion and timing unchanged.')
    SIMPLE_TPL = ('For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.\n\n'
                  'integrated_multimodal_description: [Shot 1] Live-action, the person shown in <Picture 1> {action}. The video starts exactly from <Picture 1>: keep the same person, '
                  'face, hairstyle, outfit, background, lighting, colors and framing. Natural, smooth and realistic motion. Static camera, one continuous shot, no new people, no on-screen text.\n'
                  'overall_soundscape: Quiet natural ambience matching the scene.\nnon_diegetic_music: N/A')

    FL_NAME = 'H3 首尾幀生影片'
    FL_TPL = ('How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video, '
              'and Picture 2 (from Shot 1) aligns with the {end}-second mark of the target video.\n\n'
              'integrated_multimodal_description: [Shot 1] Live-action, the scene begins exactly as Picture 1; {action}, with natural, smooth and continuous motion, '
              'and ends exactly as Picture 2. Keep the same people, faces, hairstyles, outfits and place as in the two pictures. One continuous shot, no new people, no on-screen text.\n'
              'overall_soundscape: Quiet natural ambience matching the scene.\nnon_diegetic_music: N/A')
    FAST_NAME = '⚡ FastH3 照片動起來（8 步快）'
    FAST_FL_NAME = '⚡ FastH3 首尾幀（8 步快）'

    @classmethod
    def _fast_defaults(cls, wf, name=''):
        """V0.4.46 FastH3 範本（還沒展開子圖）：預設 4 秒、只打動作就好（程式包成 H3 I2VA 格式）；首尾幀版多一個「尾幀」格子."""
        SG = {str(g.get('id')): g for g in (wf.get('definitions') or {}).get('subgraphs') or []}
        for n in wf.get('nodes') or []:
            g = SG.get(str(n.get('type'))); wv = n.get('widgets_values')
            if g and isinstance(wv, list):
                ins = {x.get('name'): x for x in n.get('inputs') or []}; k = 0
                for gi in g.get('inputs') or []:
                    if str(gi.get('type')) not in comfy.WIDGET_TYPES: continue
                    lab = (ins.get(gi.get('name')) or {}).get('label') or gi.get('label') or gi.get('name') or ''
                    if lab == 'duration' and k < len(wv): wv[k] = 4
                    if gi.get('name') == 'prompt' and k < len(wv): wv[k] = ''
                    k += 1
            if n.get('type') == 'LoadImage': n['title'] = '🎬 首幀（開始畫面）' if name == cls.FAST_FL_NAME else '🧑 照片'
        if name == cls.FAST_FL_NAME:
            wf.setdefault('extra', {})['cr'] = {'simple': True, 'prompt_tpl': cls.FL_TPL, 'placeholder': '中間發生什麼？例如：產品從折起來慢慢展開（8 步快速版）',
                                                'xslots': [{'title': '🏁 尾幀（結束畫面）', 'cls': 'MiniMaxH3ImageToVideo', 'input': 'last_frame', 'like': 'first_frame'}]}
        else:
            wf.setdefault('extra', {})['cr'] = {'simple': True, 'prompt_tpl': cls.SIMPLE_TPL, 'placeholder': '要他做什麼動作？例如：揮手、轉頭對鏡頭微笑（8 步快速版，比一般 H3 快很多）'}
        return wf

    FACE_NAME = 'H3 照片動起來（臉穩定）'
    FACE_TPL = ('subject_definitions:\n<Subject 1> is the person in <Picture 1>.\n<Picture 1> is the first frame of [Shot 1].\n\n'
                'summary:\n[keyframe completion + reference generation] The video starts exactly from <Picture 1>. <Subject 1> {action}.\n\n'
                "retention_analysis:\n<Subject 1> (appears in [Shot 1]): fully_preserved - <Subject 1>'s face, facial identity, facial features, skin tone, hairstyle, makeup and outfit "
                "stay exactly the same as in <Picture 1> for the whole video.\n<Picture 1> ([Shot 1] first frame): fully_preserved - the video starts exactly from <Picture 1>'s framing, "
                'subject state, background and lighting.\n\ndetailed_description:\n[Shot 1] The shot begins from <Picture 1>. Static camera. <Subject 1> {action}, with natural, smooth '
                'and realistic motion. The face stays clearly recognizable as the same person in every frame. No cuts, no new people, no text.\n\n'
                'overall_soundscape:\nQuiet natural ambience matching the scene.\n\nnon_diegetic_music:\nN/A')

    @classmethod
    def _h3_face(cls, wf):
        """官方多格參考範本 → 臉穩定版：照片同時是 <Picture 1> 參考圖（鎖住長相）和第 0 格的引導圖（第一格就是原圖）；其他引導格拿掉；參考圖精細度 max（臉更像）."""
        N = {n['id']: n for n in wf.get('nodes') or []}; L = wf.get('links') or []
        guides = sorted([n for n in N.values() if n.get('type') == 'MiniMaxH3AddGuide'], key=lambda n: n['id'])
        r2v = next((n for n in N.values() if n.get('type') == 'MiniMaxH3ReferenceToVideo'), None)
        if not guides or r2v is None: return wf
        lk = {l[0]: l for l in L}
        ref = next((lk[i['link']][1] for i in r2v.get('inputs') or [] if i.get('name') == 'ref_images.ref_image_0' and i.get('link') in lk), None)
        g0 = guides[0]; drop = set()
        for i in g0.get('inputs') or []:
            if i.get('name') == 'image' and i.get('link') in lk and ref is not None:
                drop.add(lk[i['link']][1]); lk[i['link']][1] = ref; lk[i['link']][2] = 0
            if i.get('name') == 'frame_idx' and i.get('link') in lk:      # 第幾秒 → 0（第一格）
                m = N.get(lk[i['link']][1])
                for j in (m or {}).get('inputs') or []:
                    src = N.get(lk[j['link']][1]) if j.get('link') in lk else None
                    if src is not None and src.get('type') == 'PrimitiveFloat': src['widgets_values'][0] = 0
        for l in L:
            if l[1] == guides[-1]['id'] and guides[-1] is not g0: l[1] = g0['id']; l[2] = 0   # 後面的引導拿掉：取樣直接接第一個引導的輸出
        for g in guides[1:]:
            drop.add(g['id'])
            for i in g.get('inputs') or []:
                if i.get('name') in ('image', 'frame_idx') and i.get('link') in lk:
                    src = lk[i['link']][1]; drop.add(src)
                    if i.get('name') == 'frame_idx':
                        for j in (N.get(src) or {}).get('inputs') or []:
                            if j.get('link') in lk: drop.add(lk[j['link']][1])
        drop.discard(ref); drop.discard(g0['id'])
        cls._ui_drop(wf, drop)
        if isinstance(r2v.get('widgets_values'), list) and len(r2v['widgets_values']) >= 5: r2v['widgets_values'][4] = 'max'
        if N.get(ref): N[ref]['title'] = '📷 照片（第一格＋臉的參考）'
        return wf

    VOICE_NAME = 'H3 照片動起來（臉穩定＋聲音）'

    @classmethod
    def _h3_voice(cls, wf):
        """臉穩定版再加一個 mp4 格子：GetVideoComponents 抽出聲音 → <Audio 1>（參考聲音：說話的嗓音照這段）."""
        nodes = wf.get('nodes') or []; L = wf.setdefault('links', [])
        r2v = next((n for n in nodes if n.get('type') == 'MiniMaxH3ReferenceToVideo'), None)
        if r2v is None: return wf
        nid = max(int(n['id']) for n in nodes) + 1; lid = max([int(l[0]) for l in L] + [int(wf.get('last_link_id') or 0)]) + 1
        ins = r2v.setdefault('inputs', [])
        k = next((i for i, x in enumerate(ins) if x.get('name') == 'ref_audios.ref_audio_0'), None)
        if k is None: ins.append({'name': 'ref_audios.ref_audio_0', 'type': 'AUDIO', 'link': None}); k = len(ins) - 1
        nodes.append({'id': nid, 'type': 'LoadVideo', 'title': '🎤 聲音來源（mp4，抓裡面的聲音）', 'mode': 0, 'inputs': [],
                      'outputs': [{'name': 'VIDEO', 'type': 'VIDEO', 'links': [lid]}], 'widgets_values': ['example.mp4', 'image'], 'properties': {}})
        nodes.append({'id': nid + 1, 'type': 'GetVideoComponents', 'mode': 0, 'inputs': [{'name': 'video', 'type': 'VIDEO', 'link': lid}],
                      'outputs': [{'name': 'images', 'type': 'IMAGE', 'links': []}, {'name': 'audio', 'type': 'AUDIO', 'links': [lid + 1]}, {'name': 'fps', 'type': 'FLOAT', 'links': []}],
                      'widgets_values': [], 'properties': {}})
        L.append([lid, nid, 0, nid + 1, 0, 'VIDEO']); L.append([lid + 1, nid + 1, 1, r2v['id'], k, 'AUDIO']); ins[k]['link'] = lid + 1
        wf['last_node_id'] = nid + 1; wf['last_link_id'] = lid + 1
        return wf

    @classmethod
    def _h3_defaults(cls, wf, tpl, name=''):
        """MiniMax H3 範本（還沒展開子圖）→ 12GB 顯示卡的預設：
        開 Turbo／Lightning LoRA（步數少很多）；「照影片動作重做」加一個參考圖格子（例如戴好帽子的人），影片／參考圖取好懂的名字."""
        SG = {str(g.get('id')): g for g in (wf.get('definitions') or {}).get('subgraphs') or []}
        nodes = wf.get('nodes') or []
        for n in nodes:
            g = SG.get(str(n.get('type'))); wv = n.get('widgets_values')
            if g and isinstance(wv, list):                                   # 子圖節點：照子圖輸入的順序找「turbo_mode」那一格
                ins = {x.get('name'): x for x in n.get('inputs') or []}; k = 0
                for gi in g.get('inputs') or []:
                    if str(gi.get('type')) not in comfy.WIDGET_TYPES: continue
                    lab = (ins.get(gi.get('name')) or {}).get('label') or gi.get('label') or ''
                    if lab == 'turbo_mode' and k < len(wv): wv[k] = True
                    if lab == 'duration' and name in (cls.SIMPLE_NAME, cls.FACE_NAME, cls.VOICE_NAME, cls.FL_NAME) and k < len(wv): wv[k] = 4      # 照片動起來：預設 4 秒
                    k += 1
            t = str(n.get('title') or '')
            if n.get('type') == 'PrimitiveBoolean' and ('lightning' in t.lower() or 'turbo mode' in t.lower()) and isinstance(wv, list) and wv: wv[0] = True   # V0.4.64 預設開 Turbo（4 步，快很多）
            if n.get('type') == 'LoadVideo': n['title'] = '🎬 原影片（照它的動作）'
            if n.get('type') == 'ResolutionSelector' and ('i2v' in tpl or name in (cls.FACE_NAME, cls.VOICE_NAME)) and isinstance(wv, list) and wv: wv[0] = comfy.MATCH_ASPECT   # 圖生影片：預設比例跟原圖一樣
            if name in (cls.FACE_NAME, cls.VOICE_NAME) and n.get('type') == 'PrimitiveFloat' and 'duration' in t.lower() and isinstance(wv, list) and wv: wv[0] = 4
        if name == cls.VOICE_NAME:                                          # 臉穩定＋聲音：<Audio 1> 是這個人的嗓音
            wf = cls._h3_voice(cls._h3_face(wf))
            vt = cls.FACE_TPL.replace('<Picture 1> is the first frame of [Shot 1].', "<Picture 1> is the first frame of [Shot 1].\n<Audio 1> is <Subject 1>'s voice: whenever <Subject 1> speaks, use exactly the same voice timbre, pitch and accent as <Audio 1>.")
            vt = vt.replace('overall_soundscape:\nQuiet natural ambience matching the scene.', "overall_soundscape:\nQuiet natural ambience matching the scene; any speech by <Subject 1> uses the voice from <Audio 1>.")
            wf.setdefault('extra', {})['cr'] = {'simple': True, 'prompt_tpl': vt, 'placeholder': '要他做什麼／說什麼？例如：揮手，笑著說「嗨，大家好」'}
        if name == cls.FACE_NAME:
            wf = cls._h3_face(wf)
            wf.setdefault('extra', {})['cr'] = {'simple': True, 'prompt_tpl': cls.FACE_TPL, 'placeholder': '要他做什麼動作？例如：揮手、轉頭對鏡頭微笑（這個版本臉比較不會跑掉）'}
        if name == cls.FL_NAME:                                              # V0.2.35 首尾幀：第二張圖接到 MiniMaxH3ImageToVideo 的 last_frame（在子圖裡，送出前才接）
            for n in nodes:
                if n.get('type') == 'LoadImage': n['title'] = '🎬 首幀（開始畫面）'
            wf.setdefault('extra', {})['cr'] = {'simple': True, 'prompt_tpl': cls.FL_TPL, 'placeholder': '中間發生什麼？例如：她從坐著慢慢站起來走向鏡頭',
                                                'xslots': [{'title': '🏁 尾幀（結束畫面）', 'cls': 'MiniMaxH3ImageToVideo', 'input': 'last_frame', 'like': 'first_frame'}]}
        if name == cls.SIMPLE_NAME:                                          # 只打動作：程式自己包成 H3 的提示詞；影片比例自動跟照片一樣
            wf.setdefault('extra', {})['cr'] = {'simple': True, 'prompt_tpl': cls.SIMPLE_TPL,
                                                'placeholder': '要他做什麼動作？例如：揮手、轉頭對鏡頭微笑、慢慢走過來'}
        if 'character_swap' in tpl:                                        # V0.4.64 影片換人：影片＝動作來源，照片＝要換成的人
            for n in nodes:
                if n.get('type') == 'LoadVideo': n['title'] = '🎬 原影片（動作、背景、鏡頭都照它）'
                if n.get('type') == 'LoadImage' and 'Picture 1' in str(n.get('title') or ''): n['title'] = '🧑 要換成誰（一張臉清楚的正面照）'
                if n.get('type') == 'ResolutionSelector' and isinstance(n.get('widgets_values'), list) and n['widgets_values']: n['widgets_values'][0] = comfy.MATCH_ASPECT   # V0.4.72 畫質跟照片比例一樣（送出前照 h3_side 長邊算，至少 ~0.5MP，不要縮到畫崩）
                if n.get('type') == 'PrimitiveStringMultiline' and isinstance(n.get('widgets_values'), list) and n['widgets_values']:
                    n['widgets_values'][0] = cls.SWAP_TPL   # 把範本那一長串「copper pilot」預設字換成中性的
            wf.setdefault('extra', {}).setdefault('cr', {}).update({'blank_ok': True, 'prompt_tpl': cls.SWAP_TPL,
                'placeholder': '不用打字也行。要補充的話例如：換上她原本的長髮、表情自然一點'})
        if 'fun_controlnet' in tpl:                                          # 參考圖：接到 MiniMaxH3ReferenceToVideo 的 ref_image_0
            r2v = next((n for n in nodes if n.get('type') == 'MiniMaxH3ReferenceToVideo'), None)
            ins = (r2v or {}).get('inputs') or []
            k = next((i for i, x in enumerate(ins) if x.get('name') == 'ref_images.ref_image_0'), None)
            if r2v is not None and k is not None and ins[k].get('link') is None:
                nid = max(int(n['id']) for n in nodes) + 1; lid = max([int(L[0]) for L in wf.get('links') or []] + [int(wf.get('last_link_id') or 0)]) + 1
                nodes.append({'id': nid, 'type': 'LoadImage', 'title': '🧢 參考圖（例如戴好帽子的人）', 'mode': 0, 'pos': [0, 0], 'size': [300, 300],
                              'inputs': [], 'outputs': [{'name': 'IMAGE', 'type': 'IMAGE', 'links': [lid]}, {'name': 'MASK', 'type': 'MASK', 'links': []}],
                              'widgets_values': ['example.png', 'image'], 'properties': {}})
                wf.setdefault('links', []).append([lid, nid, 0, r2v['id'], k, 'IMAGE']); ins[k]['link'] = lid
                wf['last_node_id'] = nid; wf['last_link_id'] = lid
        return wf

    def gen_templates_auto(self):
        """ComfyUI 開著時：還沒有 H3 流程就自動抓一次（一分鐘最多試一次）."""
        if time.time() - getattr(self, '_tpl_try', 0) < 60: return
        self._tpl_try = time.time()
        old = int(self.cfg.get('tpl_ver') or 0) < self.TPL_VER
        if not self.cfg.get('tpl_dance_v426'):   # V0.4.23 影片換角色改用 INT8／蒸餾範本；V0.4.26 修子圖插座的值（b、c 沒定義）：之前抓過的重抓一次
            for nm in ('🕺 影片換角色（換掉影片裡的人）', '🕺 照片照著影片跳（Wan Animate 2）'):
                if self.cfg.get('tpl_done_' + nm):
                    self.cfg.set('tpl_done_' + nm, False)
                    try:
                        p_ = self.gen_wf_path(nm)
                        if p_.exists(): bk = self.data / 'workflows' / '_old'; bk.mkdir(exist_ok=True); shutil.move(str(p_), str(bk / f'{p_.stem}_{time.strftime("%Y%m%d_%H%M%S")}.json'))
                    except Exception: pass
            self.cfg.set('tpl_dance_v426', True)
        for tpl, nm in self.TEMPLATES:
            key = 'tpl_done_' + nm; redo = old and (self.cfg.get(key) or self.cfg.get('tpl_done_' + tpl)) and self.gen_wf_path(nm).exists()   # 舊版轉錯的：重抓（舊的會備份到 _old）
            if (self.cfg.get(key) and not redo) or not self.comfy_status()['ok']: continue
            F = self.__dict__.setdefault('_tpl_fail', {})
            if time.time() - F.get(nm, 0) < 1800: continue                     # 做不了的（例如 ComfyUI 太舊沒有這個範本）：30 分鐘後再試，不要每分鐘洗 LOG
            try: self.gen_from_template(tpl, nm, force=bool(redo)); self.cfg.set(key, True); F.pop(nm, None)
            except Exception as ex: F[nm] = time.time(); self.log.w(f'生圖：範本 {tpl} 還做不了（30 分鐘後再試）：{ex}')
        if self.comfy_status()['ok']: self.cfg.set('tpl_ver', self.TPL_VER)

    def _awake_loop(self):
        """生圖、下載模型進行中（含排隊）：叫 Windows 不要睡眠。電腦在跑顯示卡時進入睡眠，顯示卡驅動來不及回應會藍畫面（DRIVER_POWER_STATE_FAILURE 0x9F）。
        螢幕還是可以照設定關掉；都做完就放開，Windows 照原本的設定睡眠."""
        if not IS_WIN: return
        import ctypes
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001; on = False
        try:
            while self.alive():
                want = self.cfg.get('keep_awake') is not False and bool(self.gen_active or self.gen_q or any(d['state'] in ('run', 'wait') for d in self.dl.values()))
                if want != on:
                    ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if want else 0)); on = want
                    self.log.w('🔋 ' + ('生圖／下載進行中：先不讓電腦睡眠' if want else '都做完了：電腦照原本的設定睡眠'))
                time.sleep(5)
        except Exception: self.log.err('不讓電腦睡眠')
        finally:
            try: ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)
            except Exception: pass

    # ---- ComfyUI 連線
    def comfy_status_bg(self):
        """手機每 2 秒問一次狀態用：直接回上次的結果，太舊就在背景重查（不讓手機頁面卡在等 ComfyUI 回話）."""
        if time.time() - self.comfy_st['t'] > 5 and not getattr(self, '_cst_busy', False):
            self._cst_busy = True
            def go():
                try: self.comfy_status()
                except Exception: pass
                finally: self._cst_busy = False
            threading.Thread(target=go, name='ComfyStatus', daemon=True).start()
        return self.comfy_status(cached=True)

    def comfy_status(self, force=False, cached=False):
        """{'ok','url','ver','gpu','vram','err'}（5 秒內不重查）。cached＝True：只看上次的結果，不連線（握手用，不能卡住）.
        V0.3.71 連過的網址先用比較長的等待（ComfyUI 正在載模型時會慢），連續 2 次、超過 20 秒都沒回才算「連不到」."""
        S = self.comfy_st
        if not cached and (force or time.time() - S['t'] > 5):
            known = S.get('url') or ''; url, st = '', ''; cu = str(self.cfg.get('comfy_url') or '')
            if cu != S.get('cfgu', cu): known = ''                          # 設定改了網址：重新找
            S['cfgu'] = cu
            if known:
                try: url, st = known, comfy.Comfy(known).get_json('/system_stats', timeout=8)
                except Exception as ex: url, st = '', str(ex)
            if not url and (not known or force or S.get('bad', 0) >= 1):
                url, st = comfy.find_url(self.cfg.get('comfy_url') or known)
            if url:
                if not S.get('url'): S['up_t'] = time.time()                    # 剛連上（剛開／重開過）：重新算「開了多久」
                S.update(url=url, stats=st, err='', bad=0, ok_t=time.time())
            else:
                S['bad'] = S.get('bad', 0) + 1
                if not known or S['bad'] >= 2 and time.time() - S.get('ok_t', 0) > 20: S.update(url='', stats=None, err=str(st))
            S['t'] = time.time()
            if S['url'] and S['url'] != S.get('logged'): S['logged'] = S['url']; self.log.w(f'生圖：連上 ComfyUI {S["url"]}'); threading.Thread(target=self._comfy_learn, name='ComfyLearn', daemon=True).start()
        st = S.get('stats') or {}; sysi = st.get('system') or {}; dev = (st.get('devices') or [{}])[0] if st.get('devices') else {}
        return {'ok': bool(S['url']), 'url': S['url'], 'err': S['err'], 'ver': sysi.get('comfyui_version', ''), 'gpu': dev.get('name', ''),
                'vram': [dev.get('vram_free'), dev.get('vram_total')] if dev else None, 'ram': [sysi.get('ram_free'), sysi.get('ram_total')] if sysi.get('ram_total') else None}

    def _obj_info(self, C):
        """ComfyUI 節點的說明（欄位型別、下拉選項）。連得上就問（每次開程式每個節點問一次），結果存到 Data\\object_info.json，ComfyUI 關著也有選單."""
        def get(cls):
            if C is not None and cls not in self.info_fresh:
                try:
                    v = C.object_info(cls); self.info_fresh.add(cls)
                    if v is not None or cls not in self.comfy_info: self.comfy_info[cls] = v; self._info_dirty = True
                except comfy.ComfyDown: pass
                except Exception: self.info_fresh.add(cls)
            return self.comfy_info.get(cls)
        return get

    def _info_save(self):
        if not getattr(self, '_info_dirty', False): return
        try:
            tmp = self.data / 'object_info.tmp'; tmp.write_text(json.dumps(self.comfy_info, ensure_ascii=False), encoding='utf-8'); os.replace(str(tmp), str(self.data / 'object_info.json'))
            self._info_dirty = False
        except Exception: self.log.err('存 object_info')

    # ---- 流程
    def gen_wf_path(self, name):
        n = re.sub(r'[\\/:*?"<>|]', '_', str(name or '')).strip().strip('.')
        return self.data / 'workflows' / (n + '.json') if n else None

    def gen_wf_load(self, name):
        p = self.gen_wf_path(name)
        if p is None or not p.exists(): raise comfy.ComfyError(f'找不到流程「{name}」（Data\\workflows 裡沒有這個檔）')
        return comfy.load_workflow(p.read_bytes())

    QM_NAME = '兩張圖合併（Qwen 快）'

    def _derive_qwen_merge(self):
        """V0.2.84 從「Qwen 2.1 Turbo 改圖」複製一份合併版：第二張圖送出前接到 TextEncodeQwenImage21 的 images.image_2（Qwen 2.1 原生支援多張參考圖），比 GROK 版快."""
        src, dst = self.gen_wf_path('Qwen 2.1 Turbo 改圖'), self.gen_wf_path(self.QM_NAME)
        if not src or not src.exists() or not dst or dst.exists() or self.cfg.get('qmerge_done'): return
        wf = comfy.load_workflow(src.read_bytes())
        if not comfy.is_ui_format(wf) or not any(n.get('type') == 'TextEncodeQwenImage21' for n in wf.get('nodes') or []): return
        for n in wf.get('nodes') or []:
            if n.get('type') == 'LoadImage': n['title'] = '圖一：人物'
        cr = wf.setdefault('extra', {}).setdefault('cr', {}); cr['xslots'] = [{'title': '圖二：衣服／場景／動作', 'cls': 'TextEncodeQwenImage21', 'input': 'images.image_2'}]
        cr['placeholder'] = '例如：讓圖1的人穿上圖2的衣服'
        self.gen_wf_save(self.QM_NAME, json.dumps(wf, ensure_ascii=False)); self.cfg.set('qmerge_done', True); self.log.w(f'生圖：做好「{self.QM_NAME}」（從 Qwen 2.1 Turbo 改圖複製）')

    COMFY_WF = [('ripple_push_done', 'wf_ltx_ripple.json', 'LTX-Ripple 影片換髮型（3060）.json')]   # V0.3.34 直接放進 ComfyUI 的工作流清單（在 ComfyUI 裡開來用）

    def comfy_push_workflows(self):
        """V0.3.34 內建的 ComfyUI 工作流（App 不跑、給你在 ComfyUI 裡用）放進 ComfyUI 左邊「工作流」清單；只放一次，你改過、刪掉都不會再蓋回來."""
        st = self.comfy_status()
        if not st.get('ok'): return
        C = comfy.Comfy(st['url'])
        for key, fn, nm in self.COMFY_WF:
            src = HERE / fn
            if self.cfg.get(key) or not src.exists(): continue
            try:
                new = C.userdata_put('workflows/' + nm, src.read_bytes())
                self.cfg.set(key, True); self.log.w(f'ComfyUI：工作流「{nm}」' + ('放好了（ComfyUI 左邊「工作流」清單）' if new else '已經有了，沒蓋掉'))
            except Exception as ex: self.log.w(f'ComfyUI：放工作流「{nm}」失敗，等一下再試：{ex}')

    def gen_workflows(self):
        """[{'name','need_img','pos','neg','outputs','err'}]（檔案沒變就用上次分析的）."""
        try: self.gen_presets()
        except Exception: self.log.err('生圖：放內建流程')
        try: self._derive_qwen_merge()
        except Exception: self.log.err('生圖：做 Qwen 合併流程')
        if not self.cfg.get('ripple_push_done') and time.time() - getattr(self, '_rip_try', 0) >= 60:
            self._rip_try = time.time(); threading.Thread(target=self.comfy_push_workflows, name='PushWF', daemon=True).start()
        if time.time() - getattr(self, '_tpl_try', 0) >= 60 and (int(self.cfg.get('tpl_ver') or 0) < self.TPL_VER or not all(self.cfg.get('tpl_done_' + n) for _t, n in self.TEMPLATES)):
            threading.Thread(target=self.gen_templates_auto, name='Templates', daemon=True).start()   # 背景抓，不卡畫面
        L = []; AR = self._arch(); FV = self.wf_favs(); GK = self.wf_groks()
        for p in sorted((self.data / 'workflows').glob('*.json'), key=lambda x: x.stem.lower()):
            try:
                key = (p.stat().st_mtime, p.stat().st_size, len(self.comfy_info)); c = self.wf_cache.get(p.name)
                if not c or c[0] != key:
                    try:
                        wf = comfy.load_workflow(p.read_bytes()); api = comfy.ui_to_api(wf, self._obj_info(None)) if comfy.is_ui_format(wf) else wf
                        info = dict(comfy.summary(api), fmt='一般' if comfy.is_ui_format(wf) else 'API', err='',
                                    cr={k: v for k, v in (((wf.get('extra') or {}).get('cr') or {}) if isinstance(wf, dict) else {}).items() if k in ('simple', 'placeholder', 'match_aspect', 'blank_ok', 'xslots')})
                        xs = [x for x in (info['cr'].get('xslots') or []) if isinstance(x, dict) and x.get('cls') and x.get('input')]
                        if xs:                                               # V0.2.35 額外的照片格子（例如首尾幀的「尾幀」），送出前才接進流程
                            info['n_img'] = int(info.get('n_img') or 0) + len(xs); info['slots'] = list(info.get('slots') or []) + [str(x.get('title') or '圖') for x in xs]
                            info['kinds'] = list(info.get('kinds') or ['image'] * (info['n_img'] - len(xs))) + ['image'] * len(xs); info['need_img'] = True
                    except Exception as ex: info = {'err': str(ex)}
                    c = (key, info); self.wf_cache[p.name] = c
                L.append(dict(c[1], name=p.stem, **({'fav': True, 'cat': FV[p.stem].get('cat') or '', 'ft': FV[p.stem].get('t') or 0} if p.stem in FV else {}), **({'grok': True, 'gt': GK[p.stem].get('t') or 0} if p.stem in GK and p.stem not in FV else {}), **({'arch': True, 'hide': bool(AR[p.stem].get('hide'))} if p.stem in AR else {})))
            except Exception: self.log.err(f'生圖：讀流程 {p.name}')
        return L

    def gen_ptxt(self, wn, ptxt, P, cr):
        """打的字 → 真的送出去的字（影片那幾套會包成官方格式）。跑、輸出工作流都用這個."""
        ptpl = {self.SIMPLE_NAME: self.SIMPLE_TPL, self.FL_NAME: self.FL_TPL, self.FAST_NAME: self.SIMPLE_TPL, self.FAST_FL_NAME: self.FL_TPL}.get(wn) or cr.get('prompt_tpl')   # V0.2.40 照官方 H3 提示詞格式（程式裡的最新版，不用重做流程）
        if ptpl and ptxt.strip() and not re.search(r'Scene\s*:|Shot\s*\d|<Picture|<Video|subject_definitions|integrated_multimodal_description', ptxt):
            dur = next((float(v) for k, v in (P or {}).items() if isinstance(v, (int, float)) and ('duration' in str(k).lower() or any('影片長度' in str(it.get('label')) and it['id'] == k for g in self.gen_params(wn) for it in g['items']))), 4.0)
            mus = '#music' in ptxt; ptxt = ptxt.replace('#music', '').strip()                 # V0.2.53 🎵 配樂開關
            ptxt = ptpl.replace('{action}', ptxt.strip().rstrip('。.')).replace('{end}', f'{max(1.0, dur - 0.05):.2f}')
            if mus: ptxt = ptxt.replace('non_diegetic_music: N/A', 'non_diegetic_music: Soft, warm and gentle background music that fits the mood, at a low volume.')       # 只打動作（例如「揮手」）→ 包成完整的 H3 提示詞
        if wn == self.IA_NAME and not ptxt.strip(): ptxt = self.IA_PROMPT   # V0.4.47 對嘴沒打字：用中性的「對鏡頭講話」（不要範本的仙人掌）
        return ptxt

    @staticmethod
    def gen_xslots(prompt, xs, img):
        if xs:                                                           # V0.2.35 額外的照片格子：接到指定節點的指定入口（例如 H3 的 last_frame）
            base = len(comfy.analyze(prompt)['image'])
            for j, x in enumerate(xs):
                if base + j >= len(img): raise comfy.ComfyError(f'還沒選：{x.get("title") or "第 " + str(base + j + 1) + " 張圖"}')
                tgt = next((k for k, v in prompt.items() if v.get('class_type') == x.get('cls')), None)
                if tgt is None: raise comfy.ComfyError(f'流程裡找不到 {x.get("cls")}（範本可能改版了，到 設定 → 流程 重抓）')
                k = f'crx{j}'; prompt[k] = {'class_type': 'LoadImage', 'inputs': {'image': img[base + j]}, '_meta': {'title': str(x.get('title') or '')}}
                lk = prompt[tgt]['inputs'].get(x.get('like') or ''); src = prompt.get(str(lk[0])) if isinstance(lk, list) else None
                if src and isinstance(src.get('inputs', {}).get('image'), list):   # 照第一張的前處理（例如縮到同樣像素數）也做一份，兩張大小一致
                    prompt[k + 's'] = {'class_type': src['class_type'], 'inputs': dict(src['inputs'], image=[k, 0]), '_meta': {'title': '尾幀縮放'}}; k = k + 's'
                prompt[tgt]['inputs'][x['input']] = [k, 0]

    def gen_tags(self, prompt):
        """「圖1」「圖一」換成那個模型認得的寫法."""
        for k, v in prompt.items():
            if v.get('class_type') == 'TextEncodeQwenImage21' and any(x.startswith('images.image_') and x != 'images.image_1' for x in v['inputs']) and isinstance(v['inputs'].get('prompt'), str):
                v['inputs']['prompt'] = self.qwen21_tags(v['inputs']['prompt'])
        if any(v.get('class_type') == 'ReferenceMultiLatent' and 'images.image1' in v['inputs'] for v in prompt.values()):   # V0.4.94 FLUX 3
            for v in prompt.values():
                if v.get('class_type') == 'CLIPTextEncode' and isinstance(v['inputs'].get('text'), str): v['inputs']['text'] = self.flux3_tags(v['inputs']['text'])

    def gen_cast(self, wf, P):
        """手機調過的參數，只留這個流程有的."""
        return comfy.cast_params(self.gen_params(wf), P or {})

    # ---- V0.5.06 ⭐ 我的最愛：使用者自己匯入、自己管的工作流。記在設定 wf_fav {名字: {cat, t}}，檔案一樣在 Data\\workflows；更新 App 不會動到
    def wf_favs(self): return dict(self.cfg.get('wf_fav') or {})

    def wf_fav(self, name, on=True, cat=None):
        p = self.gen_wf_path(name)
        if on and not (p and p.exists()): raise comfy.ComfyError('找不到這個工作流')
        F = self.wf_favs()
        if on: F[p.stem] = {'cat': str(cat if cat is not None else (F.get(p.stem) or {}).get('cat') or '')[:20], 't': (F.get(p.stem) or {}).get('t') or time.time()}
        else: F.pop(p.stem if p else name, None)
        self.cfg.set('wf_fav', F)
        if on:
            G = self.wf_groks(); G.pop(p.stem, None); self.cfg.set('wf_grok', G)

    # ---- V0.5.12 Grok 研發：自己一份清單，記在設定 wf_grok；不碰 wf_fav
    def wf_groks(self): return dict(self.cfg.get('wf_grok') or {})

    def wf_grok(self, name, on=True):
        p = self.gen_wf_path(name)
        if on and not (p and p.exists()): raise comfy.ComfyError('找不到這個工作流')
        G = self.wf_groks()
        if on:
            G[p.stem] = {'t': (G.get(p.stem) or {}).get('t') or time.time()}
            F = self.wf_favs(); F.pop(p.stem, None); self.cfg.set('wf_fav', F)
        else: G.pop(p.stem if p else name, None)
        self.cfg.set('wf_grok', G)

    def wf_rename(self, name, new):
        p, q = self.gen_wf_path(name), self.gen_wf_path(str(new or '').strip()[:80]); F = self.wf_favs(); G = self.wf_groks()
        if not p or not p.exists(): raise comfy.ComfyError('找不到這個工作流')
        if p.stem not in F and p.stem not in G: raise comfy.ComfyError('只有「我的最愛」或「Grok 研發」裡的可以改名')
        if not q or not q.stem: raise comfy.ComfyError('這個名字不能用')
        if q.exists() and q.name.lower() != p.name.lower(): raise comfy.ComfyError(f'已經有「{q.stem}」了，換一個名字')
        p.rename(q); self.db.x('UPDATE gen_jobs SET wf=? WHERE wf=?', (q.stem, p.stem))
        if p.stem in F: F[q.stem] = F.pop(p.stem); self.cfg.set('wf_fav', F)
        if p.stem in G: G[q.stem] = G.pop(p.stem); self.cfg.set('wf_grok', G)
        self.wf_cache.pop(p.name, None); self.par_cache.pop(p.stem, None); return q.stem

    def wf_add(self, items, cat=''):
        """匯入好幾個到「我的最愛」：[(名字, 內容)]。同名的自己加 (2)，不會蓋掉原本的。回放進去的名字."""
        out = []
        for nm, data in items:
            b = self.gen_wf_path(nm).stem; n = b; i = 2
            while self.gen_wf_path(n).exists(): n = f'{b} ({i})'; i += 1
            n = self.gen_wf_save(n, data); self.wf_fav(n, True, cat); out.append(n)
        return out

    def gen_wf_save(self, name, data):
        if isinstance(data, (bytes, bytearray)) and bytes(data[:8]) == b'\x89PNG\r\n\x1a\n':   # V0.4.94 ComfyUI 存的 PNG 裡面帶著流程
            data = comfy.png_workflow(bytes(data))
            if not data: raise comfy.ComfyError('這張圖裡面沒有帶流程（要 ComfyUI 存出來的原圖；用 LINE 傳過、截圖的都會不見），請跟對方要 .json')
        wf = comfy.load_workflow(data)                                      # 看不懂就丟例外
        if comfy.is_ui_format(wf): self._tpl_models(wf)                     # V0.4.94 檔案裡附的模型下載連結記下來（缺了就能自己抓）
        nm = re.sub(r'\.json$', '', str(name or 'workflow'), flags=re.I); p = self.gen_wf_path(nm)
        if p is None: raise comfy.ComfyError('檔名不對')
        if p.exists():
            bk = self.data / 'workflows' / '_old'; bk.mkdir(exist_ok=True); shutil.copy2(str(p), str(bk / f'{p.stem}_{time.strftime("%Y%m%d_%H%M%S")}.json'))
        p.write_text(json.dumps(wf, ensure_ascii=False, indent=1), encoding='utf-8'); self.wf_cache.pop(p.name, None)
        self.oplog('匯入流程', p.name); self.log.w(f'生圖：匯入流程 {p.name}'); return p.stem

    def gen_params(self, wf):
        """這個流程可以調的參數（分組；常用的打開、其他收合）。ComfyUI 連得上時順便更新下拉選項."""
        p = self.gen_wf_path(wf)
        if p is None or not p.exists(): raise comfy.ComfyError(f'找不到流程「{wf}」')
        st = self.comfy_status(); C = comfy.Comfy(st['url']) if st['ok'] else None
        key = (p.stat().st_mtime, p.stat().st_size, bool(C), len(self.comfy_info)); c = self.par_cache.get(wf)
        if c and c[0] == key: return c[1]
        T = comfy.tunables(self.gen_wf_load(wf), self._obj_info(C)); self._info_save()
        self.par_cache[wf] = ((p.stat().st_mtime, p.stat().st_size, bool(C), len(self.comfy_info)), T); return T

    H3_STEPS = (768, 640, 512)                   # V0.4.75 影片換人爆顯存時長邊退階（到 512 為止）

    @classmethod
    def _side_down(cls, cur):
        """比 cur 小的下一階長邊（768→640→512），沒有更小的回 0."""
        return next((s for s in cls.H3_STEPS if s < int(cur or 0)), 0)

    @staticmethod
    def _hash(x): return hashlib.sha1(json.dumps(x, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()[:12]

    @staticmethod
    def param_brief(P):
        """參數摘要（給清單看）：邊長 960・4 步・CFG 1・euler…"""
        P = P or {}; out = []
        for suf, fmt in (('.scale_to_length', '邊長 {}'), ('.megapixels', '{} MP'), ('.width', '寬 {}'), ('.height', '高 {}'), ('.steps', '{} 步'), ('.cfg', 'CFG {}'),
                         ('.denoise', '強度 {}'), ('.sampler_name', '{}'), ('.scheduler', '{}')):
            for k, v in P.items():
                if k.endswith(suf) and not k.startswith('_'): out.append(fmt.format(v)); break
        return '・'.join(out)

    # ---- ⬇ 模型：流程要哪些模型、ComfyUI 有沒有（問 ComfyUI 的下拉選單，不翻你的資料夾）、缺的一鍵下載
    @staticmethod
    def _mp(params):
        """V0.5.10 手機調過的參數裡，會影響「要哪些模型」的：選的模型檔、開關。回 dict（沒有就是空的）."""
        try: P = json.loads(params or '{}') if isinstance(params, str) else dict(params or {})
        except Exception: P = {}
        return {k: v for k, v in sorted(P.items()) if isinstance(v, bool) or (isinstance(v, str) and v.lower().endswith(comfy.MODEL_EXT))}

    def gen_models(self, wf, C=None, get=None, params=None):
        if C is None and get is None:
            st = self.comfy_status(); C = comfy.Comfy(st['url']) if st['ok'] else None
        get = get or self._obj_info(C); out = []; seen = set()
        names = [wf]
        if wf == self.VCLOTH: names = ['兩張圖合併（Qwen 2.1 省顯存）', '👗 Lucy 只換衣服（測試）']   # 真正跑的是這兩套，不是外面那張空殼
        cap = self._vcloth_cap_model(get) if wf == self.VCLOTH else None
        models = []
        for nm in names:
            try: models.extend(comfy.required_models(self.gen_wf_load(nm), get, params if nm == wf else None))
            except Exception: pass
        for cls, inp, fn, folder in models:
            if fn in seen: continue                                            # V0.4.29 同一個檔（例如兩段影片各讀一次主模型）只列一次
            seen.add(fn)
            typ, _o = comfy._spec(get(cls), inp); opts = typ if isinstance(typ, list) else (_o.get('options') if typ == 'COMBO' else None)
            ok = None if opts is None else (fn in opts or fn.replace('/', '\\') in opts or fn.replace('\\', '/') in opts or bool(self._model_alt(fn, opts)))
            src = self.model_src(fn)
            out.append({'file': fn, 'folder': folder, 'node': cls, 'ok': ok, 'known': bool(src),
                        'size': src[2] if src else None, 'dl': {k: v for k, v in (self.dl.get(fn) or {}).items() if k != 'cancel'}})
        if cap and cap[0] not in seen:
            fn, _typ = cap; opts = None
            try:
                typ, spec = comfy._spec(get('CLIPLoader'), 'clip_name'); opts = typ if isinstance(typ, list) else (spec.get('options') if typ == 'COMBO' else None)
            except Exception: opts = None
            ok = None if opts is None else (fn in opts or bool(self._model_alt(fn, opts)))
            src = self.model_src(fn)
            out.append({'file': fn, 'folder': 'text_encoders', 'node': 'CLIPLoader', 'ok': ok, 'known': bool(src),
                        'size': src[2] if src else None, 'dl': {k: v for k, v in (self.dl.get(fn) or {}).items() if k != 'cancel'}})
        self._info_save()
        for m in out:                                                          # ComfyUI 沒開時不知道有沒有 → 當作有（不擋）
            if m['ok'] is None: m['ok'] = True; m['unknown'] = True
        return out

    def _models_dirs(self, folder):
        """V0.4.33 這種模型可能放的所有資料夾（ComfyUI 登記的＋Desktop 設定的），找 .part 接著下載用."""
        out = []
        try:
            st = self.comfy_status()
            if st['ok']:
                fp = comfy.Comfy(st['url']).get_json('/internal/folder_paths', timeout=10).get(folder)
                paths = fp[0] if isinstance(fp, list) and fp and isinstance(fp[0], list) else (fp if isinstance(fp, list) else [])
                out += [Path(x) for x in paths if isinstance(x, str)]
        except Exception: pass
        try:
            S = json.loads((Path(os.environ.get('APPDATA', '')) / 'Comfy Desktop' / 'settings.json').read_text(encoding='utf-8'))
            out += [Path(x) / folder for x in (S.get('modelsDirs') or []) if isinstance(x, str)]
        except Exception: pass
        seen = set(); res = []
        for d in out:
            k = str(d).lower()
            if k not in seen: seen.add(k); res.append(d)
        return res

    def _dl_pend(self, fn, on):
        """V0.4.33 還沒下載完的記在設定裡：ComfyRemote 重開（更新、當掉）後自動接著下載."""
        P = dict(self.cfg.get('dl_pending') or {})
        if on:
            D = self.dl.get(fn) or {}
            P[fn] = {k: D.get(k) for k in ('folder', 'url', 'size', 'dst')}
        else: P.pop(fn, None)
        self.cfg.set('dl_pending', P)

    def _dl_restore(self):
        for fn, v in (self.cfg.get('dl_pending') or {}).items():
            if fn in self.dl or not isinstance(v, dict) or not v.get('url'): continue
            self.dl[fn] = {'file': fn, 'folder': v.get('folder'), 'url': v.get('url'), 'size': v.get('size') or 0, 'dst': v.get('dst'), 'got': 0, 'state': 'wait', 'msg': '上次沒下載完，接著下載', 'speed': 0}
            self.log.w(f'⬇ 上次沒下載完：{fn}，自動接著下載')

    def _models_dir(self, folder):
        """ComfyUI 放這種模型的資料夾：先問 ComfyUI（/internal/folder_paths），問不到看 ComfyUI Desktop 的設定."""
        try:
            st = self.comfy_status()
            if st['ok']:
                fp = comfy.Comfy(st['url']).get_json('/internal/folder_paths', timeout=10).get(folder)
                paths = fp[0] if isinstance(fp, list) and fp and isinstance(fp[0], list) else (fp if isinstance(fp, list) else [])
                paths = [x for x in paths if isinstance(x, str)]
                pick = next((x for x in paths if 'shared' in x.lower() and os.path.isdir(x)), None) or next((x for x in paths if os.path.isdir(x)), None)
                if pick: return Path(pick)
        except Exception: pass
        try:
            S = json.loads((Path(os.environ.get('APPDATA', '')) / 'Comfy Desktop' / 'settings.json').read_text(encoding='utf-8'))
            d = Path((S.get('modelsDirs') or [])[0]) / folder; d.mkdir(parents=True, exist_ok=True); return d
        except Exception: return None

    def _models_changed(self):
        """模型檔有增減（下載好、刪掉）：讀模型的節點下次要重新問 ComfyUI，「這個流程缺不缺」也重新看。
        V0.4.89 以前只重問內建那幾個讀取節點；新模型專用的讀取節點（名字裡有 Load 的）沒重問，下載好了還以為缺."""
        for c in [c for c in list(self.info_fresh) if c in comfy.MODEL_INPUTS or 'load' in str(c).lower()]: self.info_fresh.discard(c)
        self.par_cache.clear()
        for k in ('_dlp_c', '_needc', '_mhc', '_dfc'): self.__dict__.pop(k, None)
        try: self.__dict__['_cdisk']['t'] = 0                                  # 「效能」頁的「模型佔硬碟」原本 10 分鐘才重算：刪完／抓完馬上看不到變化。現在下次看就重算
        except Exception: pass

    def dl_add(self, files):
        n = 0
        for fn in files:
            src = self.model_src(fn)
            if not src: continue
            D = self.dl.get(fn)
            if D and D['state'] in ('wait', 'run', 'done', 'retry'): continue
            self.dl[fn] = {'file': fn, 'folder': src[0], 'url': src[1], 'size': src[2], 'got': 0, 'state': 'wait', 'msg': '排隊中', 'speed': 0}; n += 1
            self._dl_pend(fn, True)
        if n: self.log.w(f'⬇ 下載模型：排了 {n} 個')
        return n

    def dl_cancel(self, fn):
        D = self.dl.get(fn)
        if not D: return False
        if D['state'] == 'run': D['cancel'] = True
        elif D['state'] == 'wait': D['state'] = 'stop'; D['msg'] = '已取消'
        D['user_stop'] = True; self._dl_pend(fn, False)
        return True

    def _dl_boss(self):
        try: self._dl_restore()
        except Exception: self.log.err('接著下載上次的模型')
        while self.alive():
            try:
                D = next((d for d in self.dl.values() if d['state'] == 'wait'), None)
                if D and not self.bg_hold('dl') and not self._dsp_held('dl_model') and not any(d['state'] == 'run' for d in self.dl.values()):
                    D['state'] = 'run'; self.bg_mark('dl', D['file']); threading.Thread(target=self._dl_job, args=(D,), name='DlJob', daemon=True).start()
                time.sleep(1.0)
            except Exception: self.log.err('下載模型排程'); time.sleep(5)

    def _hf_auth(self, url):
        tok = str(self.cfg.get('hf_token') or '').strip()
        return {'Authorization': 'Bearer ' + tok} if tok and urllib.parse.urlparse(url).hostname in ('huggingface.co', 'hf.co') else {}

    @staticmethod
    def _hf_opener():
        """轉址到別的網域（Hugging Face 的檔案伺服器）時，不要把金鑰帶過去（簽名網址會拒絕）."""
        import urllib.request
        class R(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                n = super().redirect_request(req, fp, code, msg, headers, newurl)
                if n is not None and urllib.parse.urlparse(newurl).hostname != urllib.parse.urlparse(req.full_url).hostname:
                    n.headers.pop('Authorization', None); n.unredirected_hdrs.pop('Authorization', None)
                return n
        return urllib.request.build_opener(R)

    def _size_later(self, fn):
        """背景問模型多大（不卡畫面）；問過的不再問."""
        Q = self.__dict__.setdefault('_szq', set())
        if fn in Q: return
        Q.add(fn); threading.Thread(target=self.model_size, args=(fn,), name='ModelSize', daemon=True).start()

    def model_size(self, fn):
        """還不知道大小的模型：問 Hugging Face（HEAD，不下載），記起來."""
        src = self.model_src(fn)
        if not src or src[2]: return src[2] if src else None
        b = os.path.basename(str(fn).replace('\\', '/')); X = dict(self.cfg.get('model_src_x') or {})
        try:
            import urllib.request
            class NoR(urllib.request.HTTPRedirectHandler):
                def redirect_request(self, *a, **k): return None
            req = urllib.request.Request(src[1], method='HEAD', headers={'User-Agent': 'ComfyRemote', **self._hf_auth(src[1])})
            try: r = urllib.request.build_opener(NoR).open(req, timeout=15); h = r.headers
            except urllib.error.HTTPError as ex: h = ex.headers
            sz = int(h.get('X-Linked-Size') or h.get('Content-Length') or 0)
            if sz > 1000 and b in X: X[b][2] = sz; self.cfg.set('model_src_x', X); return sz
        except Exception: pass
        return None

    DL_CAP = 80                                                              # 下載模型寫硬碟最快幾 MB/s（在調度 App 設了就照設的）

    def _dl_cap(self):
        try:
            import dsplink
            return dsplink.dl_limit() or self.DL_CAP
        except Exception: return self.DL_CAP

    def _dl_job(self, D):
        """下載一個模型：先寫 .part（中斷了下次從斷的地方接著下載），完成才改名。下載好 ComfyUI 不用重開."""
        import urllib.request
        t = self.task('dl', f'⬇ {D["file"]}')
        try:
            d = None; base = os.path.basename(D['file']); best = -1
            cands = ([Path(D['dst']).parent] if D.get('dst') else []) + self._models_dirs(D['folder'])   # V0.4.33 先找有沒有下載到一半的 .part（不管在哪個模型資料夾）→ 從那裡接著
            for c in cands:
                try:
                    if (c / base).is_file(): d = c; best = 1 << 62; break
                    pp = c / (base + '.part')
                    if pp.is_file() and pp.stat().st_size > best: best = pp.stat().st_size; d = c
                except Exception: pass
            if d is None: d = self._models_dir(D['folder'])
            if d is None: raise RuntimeError('找不到 ComfyUI 的模型資料夾（ComfyUI 開著再試一次）')
            d.mkdir(parents=True, exist_ok=True); dst = d / base; part = dst.with_name(dst.name + '.part')
            if D.get('dst') != str(dst): D['dst'] = str(dst); self._dl_pend(D['file'], True)
            if dst.is_file(): D.update(state='done', msg='已經有了', got=dst.stat().st_size); self.done(t, 'done', '已經有了'); return
            try:
                free = shutil.disk_usage(str(d)).free; need = (D.get('size') or 0) - (part.stat().st_size if part.is_file() else 0)
                if need > 0 and free < need + 2e9: raise RuntimeError(f'硬碟空間不夠：要 {fmt_b(need)}，{d.anchor or d} 只剩 {fmt_b(free)}（清一點空間再按下載）')
            except RuntimeError: raise
            except Exception: pass
            got = part.stat().st_size if part.is_file() else 0
            req = urllib.request.Request(D['url'], headers={'User-Agent': 'ComfyRemote', **({'Range': f'bytes={got}-'} if got else {}), **self._hf_auth(D['url'])})
            D['msg'] = '連線中…'; self.log.w(f'⬇ 下載 {D["file"]} → {dst}' + (f'（從 {fmt_b(got)} 接著下載）' if got else ''))
            try: r0 = self._hf_opener().open(req, timeout=60)
            except urllib.error.HTTPError as ex:
                if ex.code in (401, 403):
                    m = re.match(r'https://huggingface\.co/([^/]+/[^/]+)/', D['url']); page = f'https://huggingface.co/{m.group(1)}' if m else 'Hugging Face 模型頁'
                    raise RuntimeError(f'這個模型要先在 Hugging Face 同意授權：用瀏覽器登入後打開 {page} 按「Agree」，再到「⚙ 設定 → ComfyUI → Hugging Face 金鑰」貼上 Read token' + ('' if self.cfg.get('hf_token') else '（目前還沒填金鑰）'))
                raise
            with r0 as r:
                if got and r.status != 206: self.log.w(f'⬇ {D["file"]}：伺服器不給接著下載（{r.status}），只好從頭'); got = 0   # 伺服器不給接續：重新下載
                total = got + int(r.headers.get('Content-Length') or 0); D['size'] = total or D['size']
                g0 = got; t0_ = time.time()
                with open(part, 'ab' if got else 'wb') as f:
                    t1 = time.time(); g1 = got
                    PC = procs.Pace(self._dl_cap, lambda: float(self.perf.cpu or 0) >= 85, lambda: bool(D.get('cancel') or self.stop_all or self._dsp_held('dl_model')), self.log.w)   # V0.4.92 慢慢寫：有上限、電腦忙放慢、硬碟變慢就休息
                    while True:
                        if D.get('cancel') or self.stop_all: raise InterruptedError
                        if self._dsp_held('dl_model'): D['held'] = True; raise InterruptedError   # V0.4.88 🚦 按了先停：抓到一半的留著，放行後接著抓
                        b = r.read(1 << 20)
                        if not b: break
                        f.write(b); got += len(b); D['got'] = got; PC.wrote(f, len(b))
                        if time.time() - t1 >= 1:
                            D['speed'] = (got - g1) / (time.time() - t1); t1 = time.time(); g1 = got
                            D['msg'] = f'{fmt_b(got)}／{fmt_b(total)}　{fmt_b(D["speed"])}/s' + (f'（{PC.why}）' if PC.why else ''); t['pct'] = round(got * 100 / total) if total else None
            if total and got < total: raise RuntimeError(f'只下載到 {fmt_b(got)}／{fmt_b(total)}（網路斷了？再按一次會接著下載）')
            os.replace(str(part), str(dst)); D.update(state='done', msg=f'好了（{fmt_b(got)}）'); self._dl_pend(D['file'], False); dspwork.dl_log(self, got - g0, time.time() - t0_)
            self._models_changed(); self.done(t, 'done', fmt_b(got)); self.log.w(f'⬇ 下載好了：{dst}（{fmt_b(got)}）')
        except InterruptedError:
            if D.pop('held', None) and not D.get('cancel') and not self.stop_all: D.update(state='wait', msg='🚦 效能調度請它先停，放行後接著下載'); self.done(t, 'stop', '先停'); return
            D.update(state='stop', msg='已停（下次按會接著下載）'); D.pop('cancel', None); self.done(t, 'stop', '已停')
        except Exception as ex:
            n = int(D.get('tries') or 0) + 1; D['tries'] = n
            if n <= 8 and not re.search(r'硬碟空間不夠|同意授權|找不到 ComfyUI', str(ex)) and not self.stop_all:   # V0.4.33 網路斷了：自己等一下接著下載（最多 8 次），不用再按
                w = min(120, 10 * n); D.update(state='retry', msg=f'網路斷了，{w} 秒後自動接著下載（第 {n} 次）'); self.done(t, 'stop', f'等 {w} 秒重試'); self.log.w(f'⬇ {D["file"]} 中斷：{ex} → {w} 秒後接著下載（第 {n} 次）')
                def _again(D=D, w=w):
                    time.sleep(w)
                    if D.get('state') == 'retry' and not D.get('user_stop'): D['state'] = 'wait'
                threading.Thread(target=_again, daemon=True).start(); return
            D.update(state='fail', msg=f'失敗：{ex}'); self.done(t, 'fail', str(ex)[:200]); self.log.w(f'⬇ 下載失敗 {D["file"]}：{ex}')

    # ---- 照片、結果檔
    def gen_save_input(self, data, name='', tag=''):
        ext = next((e for m, e in self.GEN_IMG_EXT.items() if bytes(data[:len(m)]) == m), None)
        b = bytes(data[:16])                                                 # V0.4.47 聲音檔：WAV 也是 RIFF 開頭（不是 webp）；手機錄音多半是 m4a
        if b[:4] == b'RIFF' and b[8:12] == b'WAVE': ext = '.wav'
        elif b[:3] == b'ID3' or (len(b) > 1 and b[0] == 0xFF and b[1] in (0xFB, 0xF3, 0xF2, 0xFA)): ext = '.mp3'
        elif b[4:8] == b'ftyp' and b[8:11] in (b'M4A', b'M4B'): ext = '.m4a'
        elif b[:4] == b'OggS': ext = '.ogg'
        elif b[:4] == b'fLaC': ext = '.flac'
        elif len(b) > 1 and b[0] == 0xFF and b[1] in (0xF1, 0xF9): ext = '.aac'
        if not ext and bytes(data[4:8]) == b'ftyp': ext = '.mov' if bytes(data[8:10]) == b'qt' else '.mp4'          # 影片（手機錄的 mp4／mov）
        elif not ext and bytes(data[:4]) == b'\x1a\x45\xdf\xa3': ext = '.webm'
        if not ext: raise comfy.ComfyError('這不是 JPG／PNG／WEBP 照片、MP4／MOV／WEBM 影片，也不是 MP3／WAV／M4A 聲音檔')
        if len(data) > (600e6 if ext in self.VIDEO_EXT else 60e6): raise comfy.ComfyError('檔案太大（照片 60 MB、影片 600 MB 以內）')
        tag = re.sub(r'[^0-9A-Za-z_-]', '', str(tag or ''))[:24]                  # 例如 f0067＝從影片取的第 67 格（歷史紀錄會標出來）
        nm = f'{time.strftime("%Y%m%d_%H%M%S")}_{uuid.uuid4().hex[:6]}{"_" + tag if tag else ""}{ext}'; (self.data / 'inputs' / nm).write_bytes(bytes(data))
        self.log.w(f'生圖：收到照片 {nm}（{fmt_b(len(data))}{"，" + name if name else ""}）'); return nm

    # ================================================================ 👤 人物庫：很多張某人的照片存成一個編號（a01、a02…）；提示詞提到編號 → 自動把他的照片當參考圖帶進去
    PEOPLE_RE = re.compile(r'(?<![A-Za-z0-9])([A-Za-z]\d{2,3})(?![0-9])')

    def _pdir(self): d = self.data / 'people'; d.mkdir(parents=True, exist_ok=True); return d

    def people_list(self):
        out = []
        for d in sorted(self._pdir().iterdir(), key=lambda x: x.name):
            if not d.is_dir() or d.name.startswith('_'): continue
            try: M = json.loads((d / 'meta.json').read_text(encoding='utf-8'))
            except Exception: M = {}
            ph = sorted(p.name for p in d.iterdir() if p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp'))
            order = [x for x in M.get('order') or [] if x in ph] + [x for x in ph if x not in (M.get('order') or [])]
            out.append({'code': d.name, 'name': M.get('name') or '', 'photos': order, 'cover': order[0] if order else ''})
        return out

    def people_get(self, code):
        code = str(code or '').lower()
        return next((p for p in self.people_list() if p['code'] == code), None)

    def people_new(self, name=''):
        used = {p['code'] for p in self.people_list()}
        code = next(f'a{i:02d}' for i in range(1, 1000) if f'a{i:02d}' not in used)
        self.people_save(code, name); return code

    def people_save(self, code, name=None, order=None):
        code = str(code or '').lower()
        if not re.fullmatch(r'[a-z]\d{2,3}', code): raise comfy.ComfyError('編號要像 a01（一個英文字母＋2～3 個數字）')
        d = self._pdir() / code; d.mkdir(parents=True, exist_ok=True)
        try: M = json.loads((d / 'meta.json').read_text(encoding='utf-8'))
        except Exception: M = {}
        if name is not None: M['name'] = str(name)[:40]
        if order is not None: M['order'] = [str(x) for x in order]
        (d / 'meta.json').write_text(json.dumps(M, ensure_ascii=False), encoding='utf-8'); return code

    def people_add_photo(self, code, data):
        code = self.people_save(code)
        ext = self.GEN_IMG_EXT.get(bytes(data[:4]), None) or self.GEN_IMG_EXT.get(bytes(data[:3]), None)
        if not ext: raise comfy.ComfyError('看不懂這張照片（要 JPG／PNG／WEBP）')
        nm = f'{time.strftime("%Y%m%d_%H%M%S")}_{uuid.uuid4().hex[:6]}{ext}'; (self._pdir() / code / nm).write_bytes(bytes(data))
        self.log.w(f'👤 人物庫：{code} 加了一張照片'); return nm

    def people_del(self, code, photo=None):
        code = str(code or '').lower(); d = self._pdir() / code
        if not re.fullmatch(r'[a-z]\d{2,3}', code) or not d.is_dir(): raise comfy.ComfyError('沒有這個人')
        bk = self._pdir() / '_old'; bk.mkdir(exist_ok=True)
        if photo:
            p = d / os.path.basename(str(photo))
            if p.is_file(): shutil.move(str(p), str(bk / f'{code}_{p.name}'))
        else: shutil.move(str(d), str(bk / f'{code}_{time.strftime("%Y%m%d_%H%M%S")}')); self.log.w(f'👤 人物庫：刪除 {code}（搬到 people\\_old）')

    def people_in(self, text):
        """提示詞裡提到的人（照出現順序，不重複）."""
        have = {p['code']: p for p in self.people_list() if p['photos']}; out = []
        for m in self.PEOPLE_RE.finditer(str(text or '')):
            c = m.group(1).lower()
            if c in have and have[c] not in out: out.append(have[c])
        return out

    def _people_inject(self, C, api, jid):
        """送出前：提示詞提到 a01 → 把他的照片上傳到 ComfyUI，接成參考圖，提示詞裡的 a01 換成對應的「圖N」／<Picture N>。回傳說明（記到 LOG）."""
        A = comfy.analyze(api); pos = A.get('pos')
        if not pos: return ''
        text = api[pos[0]]['inputs'].get(pos[1])
        if not isinstance(text, str): return ''
        P = self.people_in(text)
        if not P: return ''
        nid = [max([int(k) for k in api if str(k).isdigit()] + [0]) + 1000]
        def load(code, fn):
            up = C.upload(f'cr_p_{code}_{fn}', (self._pdir() / code / fn).read_bytes())
            k = str(nid[0]); nid[0] += 1; api[k] = {'class_type': 'LoadImage', 'inputs': {'image': up}, '_meta': {'title': f'👤 {code}'}}; return k
        notes = []
        r2v = [k for k, v in api.items() if v.get('class_type') == 'MiniMaxH3ReferenceToVideo']
        qwen = [k for k, v in api.items() if str(v.get('class_type', '')).startswith('TextEncodeQwenImageEdit')]
        q21 = [k for k, v in api.items() if v.get('class_type') == 'TextEncodeQwenImage21']
        ag = None
        for k, v in api.items():                                            # 「images.image_1」這種可以一直加的入口
            hits = [(m.group(1), int(m.group(2))) for x in (v.get('inputs') or {}) for m in [re.match(r'^(images\.image_?)(\d+)$', x)] if m]
            if hits: ag = (k, hits[0][0], 0, [n for _p, n in hits]); break
        if r2v:                                                              # H3 參考生影片：每人最多 3 張（總共最多 9 張參考圖）
            ins = api[r2v[0]]['inputs']; used = sorted(int(x.rsplit('_', 1)[1]) for x in ins if x.startswith('ref_images.ref_image_'))
            nxt = (used[-1] + 1) if used else 0; defs = []
            for p in P:
                tags = []
                for fn in p['photos'][:max(1, int(self.cfg.get('people_refs') or 3))]:
                    if nxt >= 9: break
                    k = load(p['code'], fn); ins[f'ref_images.ref_image_{nxt}'] = [k, 0]; tags.append(f'<Picture {nxt + 1}>'); nxt += 1
                if not tags: continue
                defs.append(f'{p["code"]} is the person shown in {", ".join(tags)}; keep {p["code"]}\'s face, facial identity and features exactly the same as in {", ".join(tags)}.')
                notes.append(f'{p["code"]}（{len(tags)} 張）')
            if defs:
                t = text
                if 'subject_definitions:' in t: t = t.replace('subject_definitions:', 'subject_definitions:\n' + '\n'.join(defs), 1)
                else: t = '\n'.join(defs) + '\n\n' + t
                api[pos[0]]['inputs'][pos[1]] = t
        elif q21:                                                            # Qwen 2.1：images.image_2…image_10，每人一張
            ins = api[q21[0]]['inputs']; t = text
            for p in P:
                slot = next((n for n in range(2, 11) if f'images.image_{n}' not in ins), None)
                if slot is None: notes.append(f'{p["code"]}（放不下：最多 10 張圖）'); continue
                ins[f'images.image_{slot}'] = [load(p['code'], p['photos'][0]), 0]
                t = re.sub(rf'(?<![A-Za-z0-9]){re.escape(p["code"])}(?![0-9])', f'圖{slot}中的人', t, flags=re.I); notes.append(f'{p["code"]}→圖{slot}')
            api[pos[0]]['inputs'][pos[1]] = t
        elif qwen:                                                           # Qwen 改圖（GROK、兩張圖合併）：用空著的 image2／image3，每人一張
            enc = pos[0] if pos[0] in qwen else qwen[0]; t = text
            for p in P:
                slot = next((n for n in (2, 3) if f'image{n}' not in api[enc]['inputs']), None)
                if slot is None: notes.append(f'{p["code"]}（放不下：最多 3 張圖）'); continue
                k = load(p['code'], p['photos'][0])
                for e in qwen:
                    if f'image{slot}' not in api[e]['inputs']: api[e]['inputs'][f'image{slot}'] = [k, 0]
                t = re.sub(rf'(?<![A-Za-z0-9]){re.escape(p["code"])}(?![0-9])', '圖' + '一二三'[slot - 1] + '中的人', t, flags=re.I); notes.append(f'{p["code"]}→圖' + '一二三'[slot - 1])
            api[pos[0]]['inputs'][pos[1]] = t
        elif ag:                                                             # 新模型的「好幾張參考圖」入口（images.image_1、images.image0…）：接在後面，照片先縮到 100 萬像素
            k0, pre, base, used = ag; ins = api[k0]['inputs']; t = text; nxt = max(used) + 1; first1 = min(used)
            for p in P:
                if nxt - first1 >= 3: notes.append(f"{p['code']}（放不下：這個模型最多 3 張參考圖）"); continue
                k = load(p['code'], p['photos'][0]); sk = str(nid[0]); nid[0] += 1
                api[sk] = {'class_type': 'ImageScaleToTotalPixels', 'inputs': {'image': [k, 0], 'upscale_method': 'lanczos', 'megapixels': 1.0, 'resolution_steps': 16}, '_meta': {'title': f'👤 {p["code"]} 縮小'}}
                ins[f'{pre}{nxt}'] = [sk, 0]; num = nxt - first1 + 1
                t = re.sub(rf'(?<![A-Za-z0-9]){re.escape(p["code"])}(?![0-9])', f'圖{num}中的人', t, flags=re.I); notes.append(f'{p["code"]}→圖{num}'); nxt += 1
            api[pos[0]]['inputs'][pos[1]] = t
        else: notes.append('這個流程沒辦法帶人物照片（要用 GROK、Qwen 2.1 Turbo 或「H3 參考生影片／臉穩定」）')
        msg = '👤 人物庫：' + '、'.join(notes); self.log.w(f'生圖：#{jid} {msg}'); return msg

    @staticmethod
    def qwen21_tags(t):
        """「圖1／圖一／圖 2」→ <image1>／<image2>（Qwen-Image 2.1 官方的多圖寫法）."""
        N = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
        return re.sub(r'圖\s*([1-9]|10|[一二三四五六七八九十])(?![0-9])', lambda m: f'<image{N.get(m.group(1)) or int(m.group(1))}>', str(t))

    @classmethod
    def flux3_tags(cls, t):
        """「圖1／圖一」→ <ref_image_0>（FLUX 3 官方的多圖寫法，從 0 開始數）."""
        return re.sub(r'<image(\d+)>', lambda m: f'<ref_image_{int(m.group(1)) - 1}>', cls.qwen21_tags(t))

    def _ref_inject(self, C, api, jid, fn):
        """V0.2.08 📎 參考圖：接到下一個空的圖片入口（GROK＝image2／image3，Qwen 2.1＝images.image_N），提示詞裡的「參考圖」換成「圖N」."""
        A = comfy.analyze(api); pos = A.get('pos')
        if not pos or not isinstance(api[pos[0]]['inputs'].get(pos[1]), str) or '參考圖' not in api[pos[0]]['inputs'][pos[1]]: return ''   # 提示詞沒提到「參考圖」就不帶（忘了拿掉也不會亂改）
        t = api[pos[0]]['inputs'][pos[1]]; up = C.upload('cr_r_' + fn, (self.data / 'inputs' / fn).read_bytes())
        k = str(max([int(x) for x in api if str(x).isdigit()] + [0]) + 2000); api[k] = {'class_type': 'LoadImage', 'inputs': {'image': up}, '_meta': {'title': '📎 參考圖'}}
        qwen = [x for x, v in api.items() if str(v.get('class_type', '')).startswith('TextEncodeQwenImageEdit')]
        q21 = [x for x, v in api.items() if v.get('class_type') == 'TextEncodeQwenImage21']
        tag = ''
        if q21:
            ins = api[q21[0]]['inputs']; slot = next((n for n in range(2, 11) if f'images.image_{n}' not in ins), None)
            if slot: ins[f'images.image_{slot}'] = [k, 0]; tag = f'圖{slot}'
        elif qwen:
            enc = pos[0] if pos[0] in qwen else qwen[0]; slot = next((n for n in (2, 3) if f'image{n}' not in api[enc]['inputs']), None)
            if slot:
                for e in qwen:
                    if f'image{slot}' not in api[e]['inputs']: api[e]['inputs'][f'image{slot}'] = [k, 0]
                tag = '圖' + '一二三'[slot - 1]
        if not tag: api.pop(k, None); self.log.w(f'生圖：#{jid} 📎 參考圖放不下（這個流程沒有空的圖片入口）'); return ''
        api[pos[0]]['inputs'][pos[1]] = t.replace('參考圖', tag)
        self.log.w(f'生圖：#{jid} 📎 參考圖 → {tag}'); return tag

    # ---- 🔬 測速度：同一張圖、同一句、同一個種子，排幾種組合（fp8／INT8 × 960／768 × 有沒有 snofs），看哪個最快、畫質能不能接受
    PROF_CAT = (('算圖', ('KSampler', 'SamplerCustom', 'Sampler')), ('讀圖／提示詞', ('TextEncode', 'CLIPTextEncode')),
                ('編碼／解碼', ('VAEEncode', 'VAEDecode', 'ReferenceLatent')), ('載入模型', ('Loader', 'Lora')), ('讀存圖', ('LoadImage', 'SaveImage', 'Save', 'Scale')))

    @classmethod
    def prof_brief(cls, prof):
        """{'類別': 秒} → 「算圖 38s · 讀圖／提示詞 9s …」（照時間多到少，太短的不列）."""
        C = {}
        for cl, sec in (prof or {}).items():
            cat = next((n for n, keys in cls.PROF_CAT if any(k in cl for k in keys)), '其他')
            C[cat] = C.get(cat, 0) + float(sec or 0)
        L = sorted(C.items(), key=lambda x: -x[1])
        return ' · '.join(f'{k} {v:.0f}s' if v >= 1 else f'{k} {v:.1f}s' for i, (k, v) in enumerate(L) if v >= 0.5 or i == 0)

    BENCH_WFS = [('GROK 改圖（INT8 快）', 'GROK INT8'), ('GROK 改圖（快速）', 'GROK fp8'), ('Qwen 2.1 Turbo 改圖', 'Qwen2.1 Turbo')]

    def gen_benchmark(self, img, prompt, src_wf=''):
        """🔬 測速度：同一張照片、同一個種子，每個模型先暖機一張（載入模型）再正式跑一張，排成同一批。
        GROK 有 INT8 就不測 fp8；模型沒下載完的流程跳過（說明裡會寫）。回傳 (ids, 說明)."""
        names = {w['name']: w for w in self.gen_workflows()}
        if not img or not (self.data / 'inputs' / img).is_file(): raise comfy.ComfyError('這筆沒有原圖可以測')
        V = []; skip = []; grok = False
        for wf, tag in self.BENCH_WFS:
            if wf not in names: continue
            if wf.startswith('GROK') and grok: continue
            if [m for m in self.gen_models(wf) if not m['ok']]: skip.append(tag); continue
            grok = grok or wf.startswith('GROK')
            V.append((wf, f'🔬 {tag}（暖機）')); V.append((wf, f'🔬 {tag}'))
        if not V: raise comfy.ComfyError('沒有可以測的流程（模型都還沒下載）')
        seed = random.randint(1, 2 ** 31); ids = []
        for wf, label in V: ids += self.gen_add(wf, prompt, img, src=label, seed=seed)
        self.gen_set_batch(ids)
        note = f'（{"、".join(skip)} 的模型還沒下載，這次先不測；到生圖頁選那個流程可以一鍵下載）' if skip else ''
        self.log.w(f'🔬 測速度：排了 {len(ids)} 個 {note}'); return ids, note

    # ================================================================ 🧪 比較：同一批照片 × 好幾種流程，排一整晚看哪個好
    def _wf_speed(self):
        """每個流程（熱的，不含載入模型）平均一張幾秒、跑過幾張."""
        R = {}
        for r in self.db.q("SELECT wf, AVG(run_s) a, COUNT(*) n FROM gen_jobs WHERE state='done' AND run_s>0 AND cold<>1 GROUP BY wf"): R[r['wf']] = (r['a'], r['n'])
        return R

    def fast_stat(self, names):
        """🧪 幾套比速度和顯存：每套最近 10 次（不含第一次載模型的）中間值幾秒、顯存和記憶體最高多少。這台、幫手分開算（h＝1 是幫手）."""
        out = []
        for n in names:
          for hp in (0, 1):
            L = self.db.q(f"SELECT run_s, vram, ram FROM gen_jobs WHERE state='done' AND wf=? AND run_s>0 AND cold<>1 AND COALESCE(mach, '') {'NOT IN' if hp else 'IN'} ('local', '') ORDER BY id DESC LIMIT 10", (n,)); T = sorted(r['run_s'] for r in L)
            if T: out.append({'wf': n, 'h': hp, 'sec': round(T[len(T) // 2], 1), 'n': len(T), 'vram': max(r['vram'] or 0 for r in L), 'ram': max(r['ram'] or 0 for r in L)})
        return out

    def cmp_rows(self):
        """比較頁的每一列：清單裡的模型（照推薦順序）＋你自己其他「一張照片改圖」的流程。附模型狀態、平均速度、說明."""
        W = {w['name']: w for w in self.gen_workflows()}; spd = self._wf_speed(); rows = []; seen = set()
        sc = {r[0]: (r[1], r[2]) for r in self.db.q("SELECT CASE WHEN cmp_col<>'' THEN cmp_col ELSE wf END k, AVG(vote), COUNT(*) FROM gen_jobs WHERE vote>0 AND deleted=0 GROUP BY k")}   # 你以前打的平均分數
        def one(nm, tpl='', steps=None, lic='', note=''):
            w = W.get(nm); seen.add(nm)
            r = {'name': nm, 'key': nm, 'wf': nm, 'tpl': tpl, 'steps': steps, 'license': lic, 'note': note, 'ready': bool(w and not w.get('err')), 'err': (w or {}).get('err', ''),
                 'miss': [], 'miss_b': 0, 'dl': 0, 'avg': None, 'n': 0}
            if w and not w.get('err'):
                try:
                    for m in self.gen_models(nm):
                        if m['ok']: continue
                        st = (m.get('dl') or {}).get('state'); sz = m.get('size') or 0
                        if not sz and m['known']: self._size_later(m['file'])
                        r['miss'].append({'file': m['file'], 'size': sz, 'known': m['known'], 'state': st or '', 'got': (m.get('dl') or {}).get('got', 0), 'msg': (m.get('dl') or {}).get('msg', '')})
                        r['miss_b'] += sz; r['dl'] += 1 if st in ('wait', 'run') else 0
                except Exception as ex: r['err'] = str(ex)[:120]
            if nm in spd: r['avg'], r['n'] = round(spd[nm][0], 1), spd[nm][1]
            rows.append(r)
        for nm, tpl, steps, lic, note in self.LINEUP:
            one(nm, tpl, steps, lic, note)
            for key, base, spec, vnote in self.CMP_VARIANTS:                 # 同模型不同設定：緊接在原本那列下面
                if base != nm: continue
                b = dict(rows[-1]); b.update(key=key, name=key, wf=nm, var=spec, note=vnote, avg=None, n=0)
                st = next((v for k, v in spec.items() if k.endswith('steps')), None)
                if st: b['steps'] = st
                rows.append(b)
        for _t, nm in self.EXTRA_TPL:                                        # 文字生圖也能比（不用照片：每個模型生一張，同一個種子）
            w = W.get(nm)
            if '文字生圖' in nm: one(nm, _t, None, '', '文字生圖（不用照片）：每個模型照提示詞生一張'); rows[-1]['t2i'] = True
        for nm, w in W.items():
            if nm in seen or w.get('err') or int(w.get('n_img') or 0) != 1 or 'video' in (w.get('kinds') or []) or not w.get('need_img'): continue
            if any(k in nm for k in ('H3', '影片', '去背', '放大', '補幀')): continue
            one(nm, '', None, '', '你自己的流程')
        for r in rows:
            if r['key'] in sc: r['score'], r['nv'] = round(sc[r['key']][0], 1), sc[r['key']][1]
        return rows

    def disk_free(self):
        """ComfyUI 模型資料夾那顆硬碟還剩多少（比較頁顯示）."""
        try:
            c = getattr(self, '_dfc', None)
            if c and time.time() - c[0] < 30: return c[1]
            d = self._models_dir('diffusion_models'); v = {'free': shutil.disk_usage(str(d)).free, 'path': str(d)} if d else None
            self._dfc = (time.time(), v); return v
        except Exception: return None

    PC_MARKS = {'3060': ('3', '#ff8a3d'), '1060': ('1', '#45d483'), '4080': ('4', '#b48cff')}   # V0.4.59 顏色跟 SortCut／TikLive 一樣
    PC_HOSTS = {'3060': ('3060', 'THE_TOWER', 'THE-TOWER'), '1060': ('1060', 'DESKTOP-797CHJD'), '4080': ('4080', 'LAPTOP-ACTDRP6N')}   # 電腦名稱（跟 SortCut 一樣）   # V0.4.58 共用規則 1：哪台電腦（3060 橘色 3、1060 綠色 1、4080 紫色 4）

    def pc_mark(self):
        """V0.4.58 這台是哪台（共用規則 1，照 TikLive）：設定 pc_mark 優先 → 顯示卡名稱 → 電腦名稱；認不出來回 None."""
        c = getattr(self, '_pcm', None)
        if c: return c
        cands = [str(self.cfg.get('pc_mark') or ''), str((self.perf.gpu or {}).get('name') or ''), platform.node() or os.environ.get('COMPUTERNAME', '')]
        for t in cands:
            k = next((k for k in self.PC_MARKS if any(h in t.upper() for h in self.PC_HOSTS.get(k, (k,)))), None)
            if k:
                d, col = self.PC_MARKS[k]; self._pcm = {'key': k, 'd': d, 'c': col}; return self._pcm
        return None

    # ================================================================ 🖥 兩台 GPU（V0.4.65）：別台電腦（4080）上的 ComfyUI 當算圖幫手；3060 這邊的 CR／手機就看得到，不用兩套
    def helper_add(self, url, name='', pc=''):
        url = str(url or '').strip()
        if not url: raise comfy.ComfyError('請填 4080 上 ComfyUI 的網址（例如 http://100.x.x.x:8188）')
        if not re.match(r'(?i)https?://', url): url = 'http://' + url
        url = url.rstrip('/')
        if not re.match(r'(?i)https?://[^/\s]+', url): raise comfy.ComfyError('網址看起來不對')
        H = [h for h in (self.cfg.get('helpers') or []) if isinstance(h, dict) and h.get('url') != url]
        if len(H) >= 8: raise comfy.ComfyError('幫手最多 8 台')
        H.append({'url': url, 'name': str(name or '').strip() or '幫手', 'pc': str(pc or '').strip()})
        self.cfg.set('helpers', H)
        self.__dict__.setdefault('_hstat', {}).pop(url, None)
        return self.helpers_status(force=True)

    def helper_del(self, url):
        H = [h for h in (self.cfg.get('helpers') or []) if isinstance(h, dict) and h.get('url') != str(url or '')]
        self.cfg.set('helpers', H); self.__dict__.setdefault('_hstat', {}).pop(str(url or ''), None)
        return self.helpers_status()

    def helper_key(self):
        """幫手小程式連回 3060 要用的通關密語（沒有就產生一個，存起來）。V0.4.79"""
        k = str(self.cfg.get('helper_key') or '').strip()
        if not k:
            import secrets as _sc; k = _sc.token_hex(16); self.cfg.set('helper_key', k)
        return k

    # ---- ⬇ 幫手的下載佇列。V0.4.83：存檔（這支程式更新／重開不會丟）、卡住或失敗的自動再交給小程式（它會從斷的地方接著抓）、同一個檔不重複排
    HJ_STALE = 120                                                            # 「下載中」這麼久沒回報＝小程式關了或斷線 → 它下次來問就再交給它
    HJ_RETRY = 30                                                             # 失敗的最多自動再試幾次
    HJ_FINAL = r'空間不夠|No space|WinError 112|HTTP Error 40[134]|同意授權|沒有這個檔|不是模型檔|資料不對|路徑不對'   # 再試也沒用的錯

    def _hj(self):
        Q = self.__dict__.get('_hjobs')
        if Q is None:
            Q = {}
            try:
                j = json.loads((self.data / 'hjobs.json').read_text(encoding='utf-8'))
                if isinstance(j, dict): Q = {str(u): [x for x in v if isinstance(x, dict) and x.get('id') and isinstance(x.get('files'), list)] for u, v in j.items() if isinstance(v, list)}
            except Exception: pass
            self._hjobs = Q
        return Q

    def _hj_save(self):
        try:
            p = self.data / 'hjobs.json'; tmp = p.with_suffix('.tmp')
            tmp.write_text(json.dumps({u: v[-10:] for u, v in self._hj().items() if v}, ensure_ascii=False), encoding='utf-8'); os.replace(str(tmp), str(p))
        except Exception: self.log.err('存幫手的下載佇列')

    def _hj_live(self, j):
        """這個下載工作還會繼續嗎（排隊中、下載中、或失敗了但還會自動再試）."""
        return j.get('state') in ('wait', 'run') or (j.get('state') == 'fail' and not j.get('final') and int(j.get('tries') or 0) < self.HJ_RETRY)

    def helper_dl(self, url, files, wf='', allow=False, rate=0):
        """叫某台幫手下載這些模型檔。files=[{url,folder,name,size}]。排進那台幫手的下載佇列，等它來拿。V0.4.79
        回 {'id','n':新排了幾個,'dup':已經在排／下載中的有幾個}。照片／影片一律不經過這裡，這只是叫 4080 自己連外網把模型抓到它自己硬碟。"""
        url = str(url or ''); files = [f for f in (files or []) if isinstance(f, dict) and f.get('url') and f.get('folder') and f.get('name')]
        if not files: raise comfy.ComfyError('沒有可下載的（這些模型 3060 沒有，也不知道去哪抓）')
        with _HJ_LOCK:
            Q = self._hj().setdefault(url, []); nm = {f['name'] for f in files}
            for j in Q:                                                       # 已經排著（多半是擱置中）的：你現在放行了，一起放
                if allow and self._hj_live(j) and (j.get('kind') or 'download') == 'download' and any(f.get('name') in nm for f in j['files']): j.update(allow=True, rate=rate)
            self._hj_drop(Q, {f['name'] for f in files}, 'delete')
            busy = {f.get('name') for j in Q if self._hj_live(j) and (j.get('kind') or 'download') == 'download' for f in j.get('files') or []}
            new = [f for f in files if f['name'] not in busy]
            if not new: self._hj_save(); return {'id': '', 'n': 0, 'dup': len(files)}
            jid = f'{int(time.time())}{len(Q)}'
            Q.append({'id': jid, 'kind': 'download', 'files': [{'url': f['url'], 'folder': f['folder'], 'name': f['name'], 'size': int(f.get('size') or 0)} for f in new],
                      'state': 'wait', 'done': 0, 'total': len(new), 'now': '', 'pct': 0, 'err': '', 'tries': 0, 't': time.time(), 'wf': str(wf or ''), 'allow': bool(allow), 'rate': rate})
            self._hj_save()
        return {'id': jid, 'n': len(new), 'dup': len(files) - len(new)}

    # ---- V0.5.08 🏢 帶去公司：加起來超過 3 GB 的模型先擱置，等你放行（放行可以限速）。抓到一半才換到公司的網路也一樣，抓好的留著
    def corp_gb(self):
        try: return max(0.0, float(self.cfg.get('corp_free_gb', 3)))
        except Exception: return 3.0

    def _hj_size(self, j):
        """這個下載工作還沒抓的加起來多大；有不知道多大的當作很大."""
        F = (j.get('files') or [])[int(j.get('done') or 0):]
        return float('inf') if any(not int(f.get('size') or 0) for f in F) else sum(int(f['size']) for f in F)

    def _hj_away(self, j):
        return (j.get('kind') or 'download') == 'download' and not j.get('allow') and self.helper_away() and self._hj_size(j) > self.corp_gb() * 1e9

    @staticmethod
    def dl_mb(v):
        """手機填的限速（每秒幾 MB）；0 或空白＝不限."""
        try: v = float(v or 0)
        except (TypeError, ValueError): raise comfy.ComfyError('限速要填數字，例如 1')
        if not 0 <= v <= 80: raise comfy.ComfyError('限速填 0 到 80（0＝不限）')
        return v

    def helper_dl_go(self, url, jid, rate=0):
        """放行一個擱置的下載／改限速（抓到一半也可以改）."""
        rate = self.dl_mb(rate)
        with _HJ_LOCK:
            j = next((j for j in self._hj().get(str(url or '')) or [] if j['id'] == str(jid) and self._hj_live(j)), None)
            if j is None: raise comfy.ComfyError('這個下載已經結束了')
            j.update(allow=True, rate=rate); self._hj_save()
        self.log.w(f'⬇ 幫手下載 #{jid}：你放行了' + (f'，限速每秒 {rate:g} MB' if rate else '，不限速')); return '放行了' + (f'，每秒最多 {rate:g} MB' if rate else '，不限速')

    def helper_feed(self):
        """Comfy 主頁要的：不是「排隊的工作在等」的那些下載（你按「讓 4080 拿模型」的），和一天內抓完的."""
        out = []; now = time.time(); cov = {(k[0], f['name']) for k, e in list(self.need.items()) for f in e.get('files') or []}; on = self.helper_seen()['on']
        for u in self._helper_urls():
            J = {x['id']: x for x in self.helper_jobs(u)}
            for j in (self._hj().get(u) or [])[-10:]:
                if (j.get('kind') or 'download') != 'download' or j['id'] not in J: continue
                dn = j.get('state') == 'done' and j.get('wf') and now - float(j.get('t') or 0) < DAY_S
                if not dn and (not (self._hj_live(j) or j.get('state') == 'fail') or all((u, f['name']) in cov for f in j['files'])): continue
                out.append(dict(J[j['id']], url=u, on=on))
        return out[-6:]

    def _hdl_held(self, url):
        """這台幫手自己的下載，在效能調度被按了「先停」嗎（dl_model_4080）."""
        try:
            import dsplink
            c = dict(dsplink._helpers(self, dsplink._S.get('D'))).get(str(url or '')); return bool(c) and (dsplink.held('dl_model_' + c) or dsplink.now('dl_model_' + c))
        except Exception: return False

    def helper_dl_stop(self, url, jid=''):
        """停掉某台幫手的下載（沒給 id＝那台全部還在跑的）。抓到一半的檔留著，之後再按下載會接著抓。回停了幾個."""
        n = 0
        with _HJ_LOCK:
            for j in self._hj().get(str(url or '')) or []:
                if (not jid or j['id'] == str(jid)) and self._hj_live(j): j['state'] = 'stop'; j['now'] = '已停（再按下載會接著抓）'; j['t'] = time.time(); n += 1
            if n: self._hj_save()
        return n

    def helper_jobs(self, url):
        """某台幫手的下載佇列現況（給畫面看）。只留最近 10 筆。"""
        Q = self._hj().get(str(url or '')) or []; now = time.time(); out = []; hd = bool(Q) and self._hdl_held(url)
        for j in Q[-10:]:
            d = {k: j.get(k) for k in ('id', 'kind', 'state', 'done', 'total', 'now', 'pct', 'err', 'tries', 'final')}
            d['retry'] = j.get('state') == 'fail' and self._hj_live(j)        # 失敗了，但小程式下次來問會自動再試
            d['quiet'] = int(now - float(j.get('t') or now)) if j.get('state') == 'run' else 0   # 「下載中」多久沒消息了
            d['held'] = hd and j.get('kind') != 'delete' and self._hj_live(j)
            d.update(wf=j.get('wf') or '', rate=j.get('rate') or 0, size=sum(int(f.get('size') or 0) for f in j.get('files') or []), away=self._hj_live(j) and self._hj_away(j)); d['net'] = self.net_label() if d['away'] else ''; d['gb'] = self.corp_gb()
            out.append(d)
        return out

    def helper_seen(self):
        """4080 上的下載小程式最近有沒有來問（給畫面看：連上了沒、是不是舊版）."""
        s = self.__dict__.get('_hseen') or {}; hs = self.helper_src() or {}
        age = time.time() - float(s.get('t') or 0) if s.get('t') else None
        return {'on': age is not None and age < 45, 'age': None if age is None else int(age), 'ver': s.get('ver') or '', 'host': s.get('host') or '',
                'old': bool(s.get('t')) and not s.get('ver'), 'cur': hs.get('ver') or '', 'au': s.get('au') or '', 'cu': s.get('cu') or '', 'ls': s.get('ls') or '', 'corp': self.helper_away(), 'net': bool(self._hnet()), 'nn': (s.get('nn') or '').partition(':')[2], 'cl': {'left': len(self._hclean()['q']), 'n': self._hclean().get('n') or 0, 't': self._hclean().get('t') or 0, 'err': self._hclean().get('err') or ''},
                'ctl': {k: c.get(k) for k in ('op', 'st', 'msg')} if (c := self.__dict__.get('_hctl') or {}) and time.time() - c['t'] < 180 else None}

    def helper_src(self):
        """這版程式自帶的幫手小程式原始碼（給它自己更新、也給使用者下載）。回 {'ver','sha','code'}；讀不到回 None."""
        try:
            p = HERE / 'helper_dl.txt'; mt = p.stat().st_mtime_ns; c = self.__dict__.get('_hsrc')
            if not c or c.get('mt') != mt:
                code = p.read_bytes().decode('utf-8'); m = re.search(r"^VER\s*=\s*'([^']+)'", code, re.M)
                c = {'mt': mt, 'ver': m.group(1) if m else '', 'sha': hashlib.sha256(code.encode('utf-8')).hexdigest(), 'code': code}; self._hsrc = c
            return c
        except Exception: return None

    def hwork_src(self, key):
        """小程式來要新版的自己（對了密語才給）."""
        if not key or key != self.helper_key(): raise comfy.ComfyError('密語不對')
        s = self.helper_src()
        if not s: raise comfy.ComfyError('這版沒有帶小程式')
        return {'ok': True, 'ver': s['ver'], 'sha': s['sha'], 'code': s['code']}

    # ---- V0.5.03 🧹 4080 算完就刪：傳過去的照片、那邊做出來的檔，3060 收好之後叫它的小程式刪掉（3060 這份留著）
    HC_WAIT = 20                                                              # 收好之後等幾秒才刪

    def _hclean(self):
        q = self.__dict__.get('_hcl')
        if q is None:
            q = {'q': [], 'n': 0, 't': 0}
            try:
                j = json.loads((self.data / 'hclean.json').read_text(encoding='utf-8'))
                if isinstance(j, dict) and isinstance(j.get('q'), list): q.update(j)
            except Exception: pass
            self._hcl = q
        return q

    def _hclean_save(self):
        p = self.data / 'hclean.json'; t = p.with_suffix('.tmp'); t.write_text(json.dumps(self._hclean(), ensure_ascii=False), encoding='utf-8'); os.replace(str(t), str(p))

    def _hclean_add(self, J, C):
        """一個工作結束：傳過去的照片都可以刪；做出來的檔，要這台確定收到（工作完成）才刪."""
        jid = J['id']; self.__dict__.setdefault('_hsent', {}).pop(jid, None)
        if not J.get('helper') or C is None: return
        r = self.db.one('SELECT state, outs FROM gen_jobs WHERE id=?', (jid,)); F = [(x, '', 'input') for x in sorted(getattr(C, 'sent', ()) or ())]
        try: outs = json.loads(r['outs'] or '[]') if r else []
        except Exception: outs = []
        if r and r['state'] == 'done' and outs and all(self.gen_file(o) for o in outs): F += J.get('hmade') or []
        self.hclean_push(J['helper'], F)

    def hclean_push(self, url, F):
        with _HJ_LOCK:
            Q = self._hclean(); have = {(x['u'], x['f'], x['s'], x['k']): x for x in Q['q']}
            for f, s, k in F:
                if '/' in f and k == 'input': s, _, f = f.rpartition('/')
                e = have.get((url, f, s, k))
                if e: e['t'] = time.time(); e['n'] = 0
                else: Q['q'].append({'u': url, 'f': f, 's': s, 'k': k, 't': time.time(), 'n': 0})
            Q['q'] = Q['q'][-5000:]; F and self._hclean_save()

    def _hclean_take(self, hv):
        """這次可以交代它刪的（最多 200 個）。正在算的工作用到的照片先跳過."""
        if [int(x) for x in re.findall(r'\d+', str(hv))[:3]] < [0, 5, 3]: return []
        now = time.time(); use = {x.rpartition('/')[2] for s in list((self.__dict__.get('_hsent') or {}).values()) for x in list(s)}
        with _HJ_LOCK:
            Q = self._hclean()
            if not Q['q']: return []
            Q['q'] = [x for x in Q['q'] if int(x.get('n') or 0) < 30]; L = [x for x in Q['q'] if now - x['t'] >= self.HC_WAIT and now - float(x.get('g') or 0) > 60 and not (x['k'] == 'input' and x['f'] in use)][:200]
            for x in L: x['g'] = now; x['n'] = int(x.get('n') or 0) + 1
            return [{'f': x['f'], 's': x['s'], 'k': x['k']} for x in L]

    def _hclean_done(self, data):
        ok = {(str(x.get('f')), str(x.get('s')), str(x.get('k'))) for x in (data.get('ok') or []) if isinstance(x, dict)}
        with _HJ_LOCK:
            Q = self._hclean(); Q['q'] = [x for x in Q['q'] if (x['f'], x['s'], x['k']) not in ok]; n = int(data.get('n') or 0); Q['n'] = int(Q.get('n') or 0) + n
            if n: Q['t'] = time.time()
            Q['err'] = str(data.get('err') or '')[:160]; self._hclean_save()
        if n: self.log.w(f'🧹 4080 刪掉 {n} 個算完的檔（這台的都還在）' + (f'；有沒刪掉的：{Q["err"]}' if Q['err'] else ''))
        return {'ok': True}

    # ---- V0.5.03 🏢 公司網路：只有你按過「這裡是公司」的那個網路才省著用；家裡、手機熱點、別的地方都全速
    def _hnet(self):
        s = self.__dict__.get('_hseen') or {}; ip = s.get('ip') or ''
        return s.get('nw') or ('ip:' + ip.rsplit('.', 1)[0] if ip.count('.') == 3 else '')

    def _net_seen(self, ip, nw, nn):
        """小程式說它現在在哪個網路。代碼偶爾問不到：位址沒變就沿用上一次的（不然會被當成離開公司）."""
        s = self.__dict__.setdefault('_hseen', {}); ip = str(ip or '')[:40]; nw = re.sub(r'[^0-9a-f]', '', str(nw or ''))[:16]; nn = re.sub(r'[\x00-\x1f<>]', '', str(nn or ''))[:48]
        if ip and ip == s.get('ip'): nw = nw or s.get('nw') or ''; nn = nn or s.get('nn') or ''
        s.update(ip=ip, nw=nw, nn=nn)

    def net_label(self):
        return ((self.__dict__.get('_hseen') or {}).get('nn') or '').partition(':')[2] or '公司的網路'

    def corp_wifi(self, name, on=True):
        """公司的 Wi-Fi 名稱：可以先打好，4080 一連上就認得."""
        name = str(name or '').strip()[:40]
        if not name: raise comfy.ComfyError('沒有填名稱')
        L = [x for x in (self.cfg.get('corp_wifi') or []) if x.casefold() != name.casefold()]; self.cfg.set('corp_wifi', (L + [name] if on else L)[-20:])
        return f'記住了：4080 連到「{name}」就當作在公司' if on else f'拿掉了「{name}」'

    def helper_corp(self, on):
        n = self._hnet(); k, _x, nn = ((self.__dict__.get('_hseen') or {}).get('nn') or '').partition(':')
        if not n or not self.helper_seen()['on']: raise comfy.ComfyError('4080 的下載小程式沒連上，不知道它現在在哪個網路。先在 4080 開 run_dl_helper.bat')
        L = [x for x in (self.cfg.get('corp_nets') or []) if x != n]; self.cfg.set('corp_nets', (L + [n] if on else L)[-20:])
        if nn and (k == 'wifi' or not on): self.corp_wifi(nn, on)              # 公司常有好幾台基地台：名稱也一起記。有線網路的名稱大家都叫「網路」，不記
        self.log.w('🏢 4080 現在的網路' + ('記成公司：大檔不自動下載' if on else '不是公司：全速'))
        return f'記住了：4080 在這個網路，超過 {self.corp_gb():g} GB 的模型先擱置，等你放行。離開就自動接著抓。' if on else '好，這個網路不算公司，全速'

    def hwork_take(self, key, hv='', hs='', host='', nu='', au='', cu='', ip='', nw='', nn='', ls=''):
        """幫手小程式來拿工作（它會一直來問）。對密語，給它一個要做的下載工作。V0.4.79
        V0.4.83：① 舊版小程式（不報版本的 V0.4.79）不給工作——它在連線中途斷掉時會把沒抓完的檔當成完成，要先換成新的。
        ② 內容跟這邊自帶的不一樣 → 先叫它自己更新（更新不成它會帶 nu=1 來，那就照樣給工作）。
        ③ 下載中卻很久沒回報的（小程式關過、斷線過）、失敗了還能再試的，也會再交給它（它會跳過抓好的、從斷的地方接著）。"""
        if not key or key != self.helper_key(): raise comfy.ComfyError('密語不對')
        now = time.time(); hs0 = self.__dict__.get('_hseen') or {}; self._hseen = {'ip': hs0.get('ip'), 'nw': hs0.get('nw'), 'nn': hs0.get('nn'), 't': now, 'ver': str(hv or '')[:20], 'host': str(host or '')[:60], 'au': str(au or '')[:1], 'cu': str(cu or '')[:1], 'ls': str(ls or '')[:1]}; self._net_seen(ip, nw, nn)
        if not hv: return {}
        src = self.helper_src()
        op = self._hctl_take()                                              # V0.5.16 先交代打開／開機：以前版本不對就先叫它更新，打開指令 120 秒內沒人拿就過期
        if op: return {'kind': 'ctl', 'op': op}
        if hs and src and src['sha'][:16] != str(hs)[:16] and not nu: return {'selfupdate': src['sha'][:16], 'ver': src['ver']}
        L = self._hclean_take(hv)
        if L: return {'kind': 'clean', 'id': 'clean', 'files': L}
        with _HJ_LOCK:
            for url, Q in self._hj().items():
                for j in Q:
                    st = j.get('state'); age = now - float(j.get('t') or 0); n = int(j.get('tries') or 0)
                    again = (st == 'run' and age > self.HJ_STALE) or (st == 'fail' and self._hj_live(j) and age > min(300, 30 * (n + 1)))
                    if j.get('kind') == 'delete' and [int(x) for x in re.findall(r'\d+', str(hv))[:3]] < [0, 4, 88]: continue   # 舊的小程式不會刪檔
                    if j.get('kind') != 'delete' and self._hdl_held(url): continue   # V0.4.93 🚦 效能調度按了「先停」：放行後才交給它
                    if (st == 'wait' or again) and self._hj_away(j):
                        if not j.get('awlog'): j['awlog'] = True; self.log.w(f'🏢 幫手下載 #{j["id"]}：4080 在公司的網路，先擱置，等放行')
                        continue
                    if st == 'wait' or again:
                        if again: j['tries'] = n + 1; j['err'] = ''; self.log.w(f'⬇ 幫手下載 #{j["id"]}：{"失敗過" if st == "fail" else "中斷過"}，再交給小程式接著抓（第 {n + 1} 次）')
                        j['state'] = 'run'; j['t'] = now; j.pop('held', None); self._hj_save()
                        return {'id': j['id'], 'from': url, 'kind': j.get('kind') or 'download', 'files': j['files'], 'rate': j.get('rate') or 0}
        return {}

    def helper_away(self):
        """4080 現在是不是在公司的網路。V0.5.03：只認你按過「這裡是公司」的（V0.5.02 是「不在家就算」，連手機熱點都被擋）。問不到就當不是."""
        nn = ((self.__dict__.get('_hseen') or {}).get('nn') or '').partition(':')[2].casefold()
        return self._hnet() in (self.cfg.get('corp_nets') or []) or bool(nn and nn in {str(x).casefold() for x in self.cfg.get('corp_wifi') or []})

    CTL = {'open': '打開 ComfyUI', 'auto_on': '開機自己啟動', 'auto_off': '取消開機自己啟動', 'cnaux': '安裝抓骨架的節點'}

    def helper_ctl(self, op):
        """V0.5.01 手機按了「▶ 打開 4080 的 ComfyUI」「開機自己啟動」：放著，等那台的小程式來拿（它只認這三個字，檔名寫死在它自己裡面，不能叫它開別的東西）."""
        if op not in self.CTL: raise comfy.ComfyError('不認得的動作')
        s = self.helper_seen()
        if not s['on']: raise comfy.ComfyError('4080 的下載小程式沒開，手機叫不到它。到 4080 點兩下 run_dl_helper.bat；開了以後按「設成開機自己啟動」，下次開機登入就會自己開')
        if [int(x) for x in re.findall(r'\d+', s['ver'])[:3]] < [0, 5, 1]: raise comfy.ComfyError('4080 的小程式正在換新版，等半分鐘再按一次')
        if op == 'cnaux' and [int(x) for x in re.findall(r'\d+', s['ver'])[:3]] < [0, 5, 4]: raise comfy.ComfyError('4080 的小程式正在換新版，等半分鐘再按一次')
        self._hctl = {'op': op, 't': time.time(), 'st': 'wait', 'msg': '已送出，等 4080 來拿…'}; self.log.w(f'🖥 手機叫 4080：{self.CTL[op]}'); return self._hctl

    def _hctl_take(self):
        c = self.__dict__.get('_hctl') or {}
        if c.get('st') != 'wait': return ''
        if time.time() - c['t'] > 180:                                       # 放太久的不做：免得很久以後突然自己打開
            c.update(st='fail', msg='等了 3 分鐘，4080 沒來拿。下載小程式可能沒在跑：到 4080 點兩下 run_dl_helper.bat，再按「設成開機自己啟動」', t=time.time()); return ''
        c.update(st='sent', msg='4080 收到了…'); return c['op']

    def hwork_report(self, key, jid, data):
        """幫手回報某個下載工作的進度／完成／失敗。使用者按了停止 → 回 stop 叫它停手."""
        if not key or key != self.helper_key(): raise comfy.ComfyError('密語不對')
        if str(jid) == 'ctl':
            c = self.__dict__.setdefault('_hctl', {}); d = data or {}
            c.update(st='run' if d.get('run') else ('done' if d.get('ok') else 'fail'), msg=str(d.get('msg') or '')[:200], t=time.time()); self.log.w('🖥 4080：' + c['msg']); return {'ok': True}
        if str(jid) == 'clean': return self._hclean_done(data if isinstance(data, dict) else {})
        r = self._hwork_report(key, jid, data); op = self._hctl_take()          # 它正在下載：趁它回報的時候順便交代
        return dict(r, ctl=op) if op else r

    def _hwork_report(self, key, jid, data):
        data = data if isinstance(data, dict) else {}; now = time.time(); self.__dict__.setdefault('_hseen', {})['t'] = now
        if isinstance(data.get('net'), dict): self._net_seen(*(data['net'].get(k) for k in ('ip', 'nw', 'nn')))
        with _HJ_LOCK:
            for u_, Q in self._hj().items():
                for j in Q:
                    if j['id'] != str(jid): continue
                    if j.get('state') == 'stop': return {'ok': True, 'stop': True}
                    if j.get('kind') != 'delete' and data.get('state') != 'done' and not data.get('err') and (j.get('held') or self._hdl_held(u_)):   # V0.4.93 🚦 抓到一半被按先停：叫它停手、放回排隊；放行後它來問就再交給它，從斷的地方接著
                        if not j.get('held'): self.log.w(f'⬇ 幫手下載 #{j["id"]}：效能調度按了「先停」，抓到一半的留著，放行後接著抓')
                        if data.get('pct') is not None: j['pct'] = data['pct']
                        if data.get('done') is not None: j['done'] = data['done']
                        j.update(state='wait', held=True, t=now); self._hj_save(); return {'ok': True, 'stop': True}
                    if data.get('state') != 'done' and not data.get('err') and self._hj_away(dict(j, done=data.get('done', j.get('done')))):   # 🏢 抓到一半帶去公司了：停手、放回排隊。放行或離開公司，從斷的地方接著
                        self.log.w(f'🏢 幫手下載 #{j["id"]}：4080 換到公司的網路，抓到一半的先擱置')
                        for f in ('pct', 'done'):
                            if data.get(f) is not None: j[f] = data[f]
                        j.update(state='wait', t=now, awlog=True); self._hj_save(); return {'ok': True, 'stop': True}
                    old = (j.get('state'), j.get('done'))
                    for f in ('done', 'total', 'now', 'pct'):
                        if data.get(f) is not None: j[f] = data[f]
                    if data.get('err'):
                        j['state'] = 'fail'; j['err'] = str(data['err'])[:300]
                        if data.get('final') or re.search(self.HJ_FINAL, j['err']): j['final'] = True
                    else:
                        j['state'] = 'done' if data.get('state') == 'done' else 'run'; j['err'] = ''; j.pop('final', None)
                        if j['state'] == 'done': j['pct'] = 100
                    j['t'] = now
                    if (j['state'], j.get('done')) != old:
                        self._hj_save()
                        if j['state'] in ('done', 'fail'): self.log.w(('🧩 幫手刪模型' if j.get('kind') == 'delete' else '⬇ 幫手下載') + f' #{j["id"]}：' + ('全部好了' if j['state'] == 'done' else f'失敗：{j["err"]}'))
                        if j['state'] == 'done': self.__dict__.get('_hcan', {}).clear()   # 模型到齊了：「幫手跑不跑得了」要重新問
                    return {'ok': True, 'rate': j.get('rate') or 0}
        return {'ok': False, 'gone': True}

    def helper_missing_src(self, h, wf, params=None):
        """某台幫手缺的模型裡，CR 知道下載網址的挑出來（給「叫 4080 下載」用）。回 (可下載 files, 不知道網址的檔名)。
        model_src 回的是 (資料夾, 網址, 大小)，不是 dict —— V0.4.79 把它當 dict 用，一按就 AttributeError（V0.4.83 修）。
        檔名一律只留最後一段（跟這台自己下載的放法一樣：放在那個模型資料夾的最上層）。"""
        can = self.helper_can(h, wf, force=True, params=params); ok, unknown = [], []
        if self.h_only():                                                     # V0.5.08 只跟 3060 拿。那台的 ComfyUI 沒開就全部交代，它已經有的會自己跳過
            miss = [m for m in self.gen_models(wf, params=self._mp(params))] if can.get('err') else can.get('miss') or []
            fs, unk = self._need_files(h['url'], [{'file': m['file'], 'folder': m.get('folder') or '', 'size': m.get('size') or 0} for m in miss])
            return [{k: f[k] for k in ('url', 'folder', 'name', 'size')} for f in fs], unk
        if can.get('err'): raise comfy.ComfyError('問不到幫手還缺什麼：' + str(can['err']))
        for m in can.get('miss') or []:
            src = self.model_src(m['file']); url = str(src[1] or '') if src and len(src) > 1 else ''
            name = os.path.basename(str(m['file']).replace('\\', '/'))
            fs = [] if url.startswith('https://') and '/black-forest-labs/' not in url else self._need_files(h['url'], [m])[0]
            if fs: ok.append({k: fs[0][k] for k in ('url', 'folder', 'name', 'size')})
            elif url.startswith('https://'): ok.append({'url': url, 'folder': str(src[0] or m.get('folder') or ''), 'name': name, 'size': int((src[2] if len(src) > 2 else 0) or m.get('size') or 0)})
            else: unknown.append(m['file'])
        return ok, unknown

    def _helper_poll(self, url):
        """問一台幫手的 ComfyUI：在不在、顯示卡、剩多少記憶體、在不在忙。只讀狀態，不送工作、不留東西."""
        try:
            C = comfy.Comfy(url); ss = C.get_json('/system_stats', timeout=6)
            try: q = C.queue()
            except Exception: q = {}
            sysi = ss.get('system') or {}; dev = (ss.get('devices') or [{}])[0] if ss.get('devices') else {}
            run = len(q.get('queue_running') or []); pend = len(q.get('queue_pending') or [])
            return {'online': True, 'gpu': dev.get('name', ''), 'ver': sysi.get('comfyui_version', ''),
                    'vram': [dev.get('vram_free'), dev.get('vram_total')] if dev else None,
                    'ram': [sysi.get('ram_free'), sysi.get('ram_total')] if sysi.get('ram_total') else None,
                    'busy': run > 0, 'run': run, 'pend': pend, 'err': ''}
        except Exception as ex:
            return {'online': False, 'err': str(ex)[:160]}

    def helpers_status(self, force=False):
        """每台幫手的現況（背景查、約 6 秒更新一次，不卡住手機）."""
        C = self.__dict__.setdefault('_hstat', {}); now = time.time(); out = []
        for h in (self.cfg.get('helpers') or []):
            if not isinstance(h, dict) or not h.get('url'): continue
            url = h['url']; e = C.get(url) or {}
            if (force or now - e.get('t', 0) > 6) and not e.get('poll'):
                e['poll'] = True; C[url] = e
                def go(url=url):
                    r = self._helper_poll(url); r['t'] = time.time()
                    if r.get('gpu'):                                          # V0.4.85 記住它是哪張顯示卡：那台沒開的時候，「用哪台算」的選單一樣寫得出是 4080
                        H = [dict(x) for x in (self.cfg.get('helpers') or []) if isinstance(x, dict)]
                        for x in H:
                            if x.get('url') == url and x.get('gpu') != r['gpu']: x['gpu'] = r['gpu']; self.cfg.set('helpers', H); break
                    self._hstat[url] = r
                threading.Thread(target=go, name='HelperPoll', daemon=True).start()
                if force:
                    for _ in range(70):
                        if not (self._hstat.get(url) or {}).get('poll') and (self._hstat.get(url) or {}).get('t'): break
                        time.sleep(0.1)
            st = {k: v for k, v in (C.get(url) or {}).items() if k not in ('poll', 't')}
            out.append(dict(h, **st))
        return out

    def _obj_info_h(self, C):
        """幫手那台 ComfyUI 的節點說明（它的版本、模型清單跟這台不一樣，不能共用這台的快取）。每個工作重新問."""
        cache = {}
        def get(cls):
            if cls not in cache:
                try: cache[cls] = C.object_info(cls)
                except comfy.ComfyDown: raise
                except Exception: cache[cls] = None
            return cache[cls]
        return get

    # V0.4.94 錯誤代碼：紅字最前面〔E03〕這種，截圖就知道是哪一類。對照表在專案文件「ComfyRemote 錯誤代碼和待辦」，號碼定了就不要改
    # （代碼, 認得的字, 你可以自己做什麼）——排前面的先比
    ECODE = (('E01', r'👉|out of memory|記憶體不夠|OutOfMemory', '畫質改小一級，或改用「省顯存」「最小」那兩套'),
             ('E13', r'超過 \d+ 分鐘|沒有進度', '影片改短、畫質改小；大模型第一次載入本來就慢，再跑一次通常會過。一直這樣就按「📋 紀錄」傳給 Claude'),
             ('E02', r'沒有這些節點', '在那台 ComfyUI 的管理器搜尋這些名字，裝好重開；裝不了就換另一台跑'),
             ('E12', r'同意授權|401|403', '用瀏覽器登入 Hugging Face，打開那個模型的頁面按同意，再到 設定 → ComfyUI 貼金鑰'),
             ('E04', r'連不到|斷線|ComfyDown|Connection|timed out|逾時', '看那台的 ComfyUI 有沒有開著，開好再按重跑'),
             ('E03', r'模型|not in list|safetensors', '按下面「🔧 處理缺的模型」：看得到缺哪一個、3060 有沒有，可以直接叫 4080 去拿'),
             ('E05', r'沒有輸出', '流程裡沒有存檔的節點：在電腦版加一個 SaveImage 再存一次'),
             ('E06', r'還沒選|要先選|張照片', '照片格子還有空的，補上再按開始'), ('E07', r'意外關閉|當掉', '重開那台的 ComfyUI，畫質改小再試一次'),
             ('E08', r'硬碟|No space', '硬碟滿了：到 設定 → 模型 刪掉或封存用不到的'), ('E09', r'範本', '先更新 ComfyUI，再重抓範本'),
             ('E10', r'size mismatch|shape|dimension|must match', '模型配錯了（主模型、文字模型、VAE、LoRA 要同一套）：把這句和流程名字截圖給 Claude'),
             ('E11', r'No module|import', '擴充沒裝好：在管理器把它移除再裝一次，重開 ComfyUI'),
             ('E14', r'取不到第一格|沒有 ffmpeg', '確認電腦有 FFmpeg，影片能播，再跑一次'),
             ('E15', r'第一格換衣服', '先確認「兩張圖合併（Qwen 2.1 省顯存）」能跑，衣服圖清楚再試'),
             ('E16', r'這一段換衣服|Lucy', '確認已裝 Lucy-Edit-ComfyUI，畫質改小或影片改短再試'),
             ('E17', r'接影片|放回聲音', '看硬碟空間，再跑一次；還是不行就把這一行截圖'),
             ('E18', r'要一支影片和一張衣服圖|衣服圖不見|影片不見', '影片放第一格、衣服圖放第二格，再按開始'),
             ('E19', r'衣服圖描述|看不出衣服', '這次先照你打的字換；要自動看衣服圖，確認 ComfyUI 有 Generate Text 節點，並下載 Qwen3-VL'))

    @classmethod
    def ecode(cls, msg): return next((c for c, r, _h in cls.ECODE if re.search(r, str(msg), re.I)), 'E99')

    @classmethod
    def emsg(cls, msg):
        """紅字：〔代碼〕原本的話 ＋ 自己可以怎麼做."""
        c = cls.ecode(msg); h = next((h for k, _r, h in cls.ECODE if k == c), '把這一行截圖給 Claude'); return f'〔{c}〕{str(msg)[:1000]}　➡ 怎麼辦：{h}'

    @staticmethod
    def _model_alt(fn, opts):
        """V0.4.94 別人的檔常寫「Qwen\\模型」，這台放在別的子資料夾：檔名一樣的只有一個就用它。沒有回 ''."""
        b = os.path.basename(str(fn).replace('\\', '/')).lower(); L = [o for o in opts or [] if isinstance(o, str) and os.path.basename(o.replace('\\', '/')).lower() == b]
        return L[0] if len(L) == 1 else ''

    def _model_fix(self, prompt, get, jid):
        """送出前：流程裡寫的模型路徑這台沒有、可是別的子資料夾有同名的 → 換成這台的路徑."""
        for v in prompt.values():
            for k, fn in list((v.get('inputs') or {}).items()):
                if not isinstance(fn, str) or not fn.lower().endswith(comfy.MODEL_EXT): continue
                typ, o = comfy._spec(get(v.get('class_type')), k); opts = typ if isinstance(typ, list) else (o.get('options') if typ == 'COMBO' else None)
                if not opts or fn in opts: continue
                x = self._model_alt(fn, opts)
                if x: v['inputs'][k] = x; self.log.w(f'生圖：#{jid} 模型路徑換成這台的：{fn} → {x}')

    def mdl_local(self, name, folder=''):
        """這台的模型資料夾裡有沒有這個檔（只看 ComfyUI 的模型資料夾；清單記 30 秒）。回路徑或 None."""
        c = self.__dict__.get('_mloc'); now = time.time()
        if not c or now - c[0] > 30:
            M = {}
            D = self.mdl_dirs()
            if D: self.cfg.get('mdl_dirs_last') == D or self.cfg.set('mdl_dirs_last', D)
            else: D = self.cfg.get('mdl_dirs_last') or {}                       # ComfyUI 沒開：用上次問到的位置
            D = {k: list(v) for k, v in D.items()}
            for X in self._extra():                                              # V0.5.08 你自己多填的資料夾
                S = [k for k in self.MDL_FOLDERS if os.path.isdir(os.path.join(X, k))]; b_ = os.path.basename(X.rstrip('\\/'))
                for k in S: D.setdefault(k, []).append(os.path.join(X, k))
                if not S: D.setdefault(b_ if b_ in self.MDL_FOLDERS else '', []).append(X)
            for kind, ps in D.items():
                for root in ps:
                    for d, _s, F in os.walk(root):
                        for f in F:
                            if f.lower().endswith(comfy.MODEL_EXT): M.setdefault(f.lower(), []).append((kind, os.path.join(d, f)))
            c = self._mloc = (now, M)
        L = c[1].get(os.path.basename(str(name or '').replace('\\', '/')).lower()) or []
        return next((p for k, p in L if k == folder), L[0][1] if L else None)

    def src_dirs(self):
        """4080 會來拿模型的地方（這台的 models 資料夾）."""
        out = []
        if not self.cfg.get('mdl_dirs_last') and self.comfy_status(cached=True)['ok'] and not self.__dict__.get('_sdb'):   # 還沒問過：背景問一次，下次進來就有
            self._sdb = True; threading.Thread(target=lambda: self.mdl_local(''), name='MdlDirs', daemon=True).start()
        for ps in (self.cfg.get('mdl_dirs_last') or {}).values():
            for p in ps: out.append(os.path.dirname(str(p).rstrip('\\/')))
        return list(dict.fromkeys(out))[:6]

    def _extra(self): return [x.strip() for x in str(self.cfg.get('mdl_extra') or '').split(';') if x.strip()]

    def _dir_ok(self, p):
        """使用者貼的位置（資料夾，或那個模型檔本身）→ 資料夾。不像放模型的就講清楚；不收整顆硬碟."""
        p = str(p or '').strip().strip('"').strip()
        if p.lower().endswith(comfy.MODEL_EXT) and os.path.isfile(p): p = os.path.dirname(p)
        if not os.path.isdir(p): raise comfy.ComfyError(f'3060 上找不到這個位置：{p[:120]}')
        if len(Path(p).parts) < 2: raise comfy.ComfyError('不要填整顆硬碟，填放模型的那個資料夾')
        if any(os.path.isdir(os.path.join(p, k)) for k in self.MDL_FOLDERS): return p
        for i, (d, S, F) in enumerate(os.walk(p)):
            if any(f.lower().endswith(comfy.MODEL_EXT) for f in F): return p
            if i > 200: break
        raise comfy.ComfyError('這個資料夾裡沒有模型檔')

    def src_dir_set(self, p, add=False):
        """4080 多來哪裡拿模型。好幾個用 ; 隔開；add＝加一個，原本的留著."""
        L = [self._dir_ok(x) for x in str(p or '').split(';') if x.strip()]
        if add: L = self._extra() + L
        self.cfg.set('mdl_extra', ';'.join(dict.fromkeys(L))); self.__dict__.pop('_mloc', None); return '記住了，4080 也會來這裡拿' if L else '拿掉了'

    def fix_info(self, jid):
        """V0.5.10 🔧 失敗的那一筆：它要的模型，3060 有沒有、4080 有沒有（看你那次真的選的模型）."""
        r = self.db.one('SELECT * FROM gen_jobs WHERE id=?', (int(jid),))
        if r is None: raise comfy.ComfyError('找不到這一筆')
        P = self._mp(r['params']); self.__dict__.pop('_mloc', None); out = []; h = next((x for x in self.helpers_status() if x.get('url')), None); hm = None; herr = ''
        if h:
            c = self.helper_can(h, r['wf'], force=True, params=P); herr = 'ComfyUI 沒開，不知道有沒有' if c['err'] else ''; hm = None if c['err'] else {m['file'] for m in c['miss']}
        st = self.comfy_status(); C = comfy.Comfy(st['url']) if st['ok'] else None
        for m in self.gen_models(r['wf'], C, params=P):
            fn = m['file']; p = self.mdl_local(fn, m['folder']); src = self.model_src(fn)
            out.append({'file': fn, 'name': os.path.basename(fn.replace('\\', '/')), 'folder': m['folder'], 'size': os.path.getsize(p) if p else int((src[2] if src else 0) or 0), 'have': bool(p), 'at': os.path.dirname(p) if p else '',
                        'ok3': None if C is None or m.get('unknown') else bool(m['ok']), 'ok4': None if hm is None else fn not in hm, 'link': bool(src)})
        out.sort(key=lambda x: (x['have'] and x['ok4'] is not False, x['name'])); return {'id': int(jid), 'wf': r['wf'], 'files': out, 'h4': bool(h), 'h4err': herr, 'on': self.helper_seen()['on'], 'dirs': self.src_dirs() + self._extra(), 'only': self.h_only()}

    # ---- V0.5.08 🧹 一鍵清理模型：哪些很久沒用、刪了拿不拿得回來
    def clean_plan(self, m, days=14):
        m = str(m or ''); now = time.time(); days = max(1, int(days or 14)); R = self.mdl_all(); hs = next((h for h in R['hs'] if h['id'] == m), None)
        if m and (hs is None or not hs['online']): raise comfy.ComfyError('那台的 ComfyUI 沒開，看不到它有哪些模型。打開再按一次')
        if not m and not R['lok']: raise comfy.ComfyError('這台的 ComfyUI 沒開，看不到模型。打開再按一次')
        use = {}; men = {}
        for r in self.db.q("SELECT wf, params, MAX(t1) t FROM gen_jobs WHERE state='done' AND (CASE WHEN COALESCE(mach,'') IN ('','local') THEN '' ELSE mach END)=? GROUP BY wf, params", (m,)):
            if r['wf'] not in men:
                try: men[r['wf']] = self._wf_mentions(r['wf'])
                except Exception: men[r['wf']] = set()
            for b in men[r['wf']] | {os.path.basename(str(v).replace('\\', '/')).lower() for v in self._mp(r['params']).values()}: use[b] = max(use.get(b, 0), float(r['t'] or 0))
        with _HJ_LOCK:
            for j in self._hj().get(m) or []:
                if (j.get('kind') or 'download') == 'download' and (j.get('state') == 'done' or self._hj_live(j)):
                    for f in j['files']: b = f['name'].lower(); use[b] = max(use.get(b, 0), float(j.get('t') or 0))   # 剛抓來、還沒用過的：不算很久沒用
        out = []
        for f in R['files']:
            if m not in f['on'] or m in f['pend']: continue
            b = f['name'].lower(); p = self.mdl_local(f['name'], f['kind']) if m else None; t = max(use.get(b, 0), 0 if m else float(f['t'] or 0)); busy = bool(self._mdl_busy(b, m))
            back = '3060 有，要用再拿' if p else '知道去哪下載' if f['known'] and (not m or not self.h_only()) else ''
            out.append({'name': f['name'], 'kind': f['kind'], 'path': f['path'] if not m else '', 'size': f['size'] or (os.path.getsize(p) if p else 0), 't': t, 'used': f['used'], 'back': back, 'busy': busy, 'tick': bool(m and back and not busy and now - t > days * 86400)})
        out.sort(key=lambda x: (not x['tick'], x['t'], -x['size'])); return {'files': out, 'days': days, 'm': m, 'name': next((x['name'] for x in R['ms'] if x['id'] == m), '')}

    def clean_do(self, m, files):
        """刪你勾的那幾個。正在用的跳過。4080 的一次交代給小程式."""
        m = str(m or ''); L = [f for f in files or [] if isinstance(f, dict) and f.get('name')][:300]; ok = []; bad = []
        if not L: raise comfy.ComfyError('沒有勾')
        if not m:
            for f in L:
                try: self.mdl_del_on('', f['name'], f.get('kind') or '', f.get('path') or ''); ok.append(f['name'])
                except Exception as ex: bad.append(f'{f["name"]}：{ex}')
            return f'刪掉 {len(ok)} 個' + ('。沒刪成：' + '；'.join(bad[:3]) if bad else '')
        if m not in self._helper_urls(): raise comfy.ComfyError('找不到這一台')
        for f in L:
            b = os.path.basename(str(f['name']).replace('\\', '/'))
            if not b.lower().endswith(comfy.MODEL_EXT) or f.get('kind') not in self.MDL_FOLDERS: bad.append(b)
            elif self._mdl_busy(b.lower(), m): bad.append(b + '：正在用')
            else: ok.append({'folder': f['kind'], 'name': b, 'size': 0})
        if ok: self.helper_del_files(m, ok); self.log.w(f'🧹 叫幫手清掉 {len(ok)} 個模型')
        return f'排好刪 {len(ok)} 個' + ('，馬上會刪' if self.helper_seen()['on'] else '，那台的下載小程式打開就會刪') + (f'。跳過 {len(bad)} 個（正在用）' if bad else '')

    def model_link(self, fn, url, folder=''):
        """V0.4.94 你自己貼的模型下載連結。只收 Hugging Face（其他網站多半要登入或檔名對不上）."""
        b = os.path.basename(str(fn or '').replace('\\', '/')); u = str(url or '').strip().split('?')[0].replace('/blob/', '/resolve/')
        m = re.fullmatch(r'https://huggingface\.co/([\w.\-]+/[\w.\-]+)(?:/tree/([^/]+)(?:/.*)?)?/?', u)
        if m and b.lower().endswith(comfy.MODEL_EXT): u = self._hf_find(m.group(1), m.group(2) or 'main', b)   # V0.4.95 貼整個模型頁：自己去裡面找同名的檔
        if not b.lower().endswith(comfy.MODEL_EXT) or not u.startswith('https://huggingface.co/') or '/resolve/' not in u: raise comfy.ComfyError('要貼 Hugging Face 上那個檔案的連結（網址裡有 blob 或 resolve）')
        if not u.lower().endswith(comfy.MODEL_EXT): raise comfy.ComfyError('這個連結不是模型檔（結尾要是 .safetensors 這類）')
        if folder not in self.MDL_FOLDERS: raise comfy.ComfyError('不知道這個模型要放哪個資料夾，這一個沒辦法自動下載')
        X = dict(self.cfg.get('model_src_x') or {}); X[b] = [folder, u, 0]; self.cfg.set('model_src_x', X); self.log.w(f'⬇ 記下模型的下載連結：{b}')

    def mdl_custom(self):
        """自己加的模型清單。沒加過就是空的。"""
        return [dict(x) for x in (self.cfg.get('mdl_custom') or []) if isinstance(x, dict) and x.get('file')]

    def mdl_custom_add(self, file, folder, url='', auto=True):
        """加一筆自己的模型。auto＝用現有的下載網址；不然就貼自己的 Hugging Face 連結。"""
        b = os.path.basename(str(file or '').replace('\\', '/')).strip()
        folder = str(folder or '').strip()
        if not b.lower().endswith(comfy.MODEL_EXT): raise comfy.ComfyError('檔名要是模型檔（例如 .safetensors）')
        if folder not in self.MDL_FOLDERS: raise comfy.ComfyError('請選這個模型要放的資料夾')
        if auto:
            src = self.model_src(b)
            if not src: raise comfy.ComfyError('不知道這個模型去哪下載，請改貼下載連結')
            folder = src[0] or folder
        else:
            self.model_link(b, url, folder)
        L = [x for x in self.mdl_custom() if x.get('file') != b]
        L.append({'file': b, 'folder': folder, 'auto': bool(auto), 'url': '' if auto else str(url or '').strip(), 't': time.time()})
        self.cfg.set('mdl_custom', L); self.log.w(f'⬇ 自己加的模型：{b}'); return b

    def mdl_custom_del(self, file):
        b = os.path.basename(str(file or '').replace('\\', '/'))
        L = [x for x in self.mdl_custom() if x.get('file') != b]
        self.cfg.set('mdl_custom', L); return '拿掉了'

    def mdl_custom_dl(self, file, m=''):
        """下載自己加的模型：走原本的 dl_add／幫手下載（限速、可停、可續傳、公司網路先擱置、4080 只跟 3060 拿）."""
        b = os.path.basename(str(file or '').replace('\\', '/'))
        it = next((x for x in self.mdl_custom() if x.get('file') == b), None)
        if not it: raise comfy.ComfyError('清單裡沒有這個模型')
        src = self.model_src(b)
        if not src: raise comfy.ComfyError('還沒有下載網址，請先貼連結或改成自動下載')
        m = str(m or '')
        if m:
            fs, unk = self._need_files(m, [{'file': b, 'folder': it.get('folder') or src[0], 'size': src[2] or 0}])
            if unk or not fs: raise comfy.ComfyError('4080 只能跟 3060 拿：請先在 3060 下載好這個模型')
            self.helper_dl(m, fs); return f'已請 4080 下載 {b}'
        n = self.dl_add([b]); return f'開始下載 {n} 個模型' if n else '已經在下載或已經有了'

    # ---- V0.5.08 ℹ 這張圖怎麼做出來的：模型、尺寸、步數、提示詞、每個節點
    @staticmethod
    def _api_nodes(api, pos=None, steps=0):
        """ComfyUI 收到的那一份 → 畫流程圖用的節點."""
        N = []
        for k, v in api.items():
            if not isinstance(v, dict): continue
            f = []; L = []
            for t, x in (v.get('inputs') or {}).items():
                if comfy.is_link(x):
                    if str(x[0]) in api: L.append([t, str(x[0]), int(x[1] or 0)])
                elif pos == (k, t): f.append([t, '（你打的字）', ''])
                elif isinstance(x, str) and x.lower().endswith(comfy.MODEL_EXT): f.append([t, os.path.basename(x.replace('\\', '/')), 'm'])
                elif isinstance(x, (str, int, float, bool)): f.append([t, str(x)[:200], ''])
            N.append({'id': k, 'type': str(v.get('class_type')), 'title': str((v.get('_meta') or {}).get('title') or v.get('class_type')), 'f': f, 'in': L, 'miss': bool(v.get('_missing'))})
        return N

    @staticmethod
    def _api_facts(api):
        """從那一份裡挑出人看得懂的：模型、步數、CFG、取樣、種子、負面提示詞。接線進來的數字會往前找."""
        def val(x, n=0):
            while comfy.is_link(x) and n < 12:
                I = (api.get(str(x[0])) or {}).get('inputs') or {}; n += 1
                x = next((I[k] for k in ('value', 'int', 'float', 'number', 'noise_seed', 'seed', 'sampler_name', 'text', 'prompt', 'string') if k in I), None)
            return x
        def text(x, n=0):
            """條件（conditioning）往前找到那段字；清成空白的（ZeroOut）就是沒有."""
            while comfy.is_link(x) and n < 14:
                v = api.get(str(x[0])) or {}; I = v.get('inputs') or {}; n += 1
                if 'ZeroOut' in str(v.get('class_type')): return ''
                t = next((I[k] for k in ('text', 'prompt', 'value', 'string') if k in I), None)
                if isinstance(t, str): return t
                x = t if t is not None else next((y for k, y in I.items() if comfy.is_link(y) and k in ('conditioning', 'negative', 'cond')), None)
            return x if isinstance(x, str) else ''
        M = []; S = []; neg = ''
        for v in api.values():
            if not isinstance(v, dict): continue
            I = v.get('inputs') or {}; c = str(v.get('class_type') or '')
            for k, x in I.items():
                if isinstance(x, str) and x.lower().endswith(comfy.MODEL_EXT):
                    b = os.path.basename(x.replace('\\', '/')); q = (k + c).lower(); kd = 'LoRA' if 'lora' in q else 'VAE' if 'vae' in q else '文字模型' if 'clip' in q and 'ckpt' not in q or 'text_enc' in q else '放大' if 'upscal' in q else '主模型' if re.search('unet|ckpt|checkpoint|diffusion|model', q) else '其他'
                    st = val(I.get('strength_model', I.get('strength'))) if kd == 'LoRA' else None
                    if st == 0 or any(m['file'] == b for m in M): continue
                    M.append({'kind': kd, 'file': b, 'str': st if isinstance(st, (int, float)) else None})
            if isinstance(I.get('sigmas'), str): S.append({'steps': len([y for y in I['sigmas'].split(',') if y.strip()]) - 1})   # 加速版直接寫每一步的數字，沒有「步數」那一格
            if 'noise_seed' in I and not ('steps' in I or 'cfg' in I) and isinstance(sd := val(I['noise_seed']), (int, float)): S.append({'seed': str(int(sd))})
            if 'steps' in I or 'cfg' in I or 'sampler_name' in I:
                x = {k: val(I[a]) for k, a in (('steps', 'steps'), ('cfg', 'cfg'), ('sampler', 'sampler_name'), ('sched', 'scheduler'), ('denoise', 'denoise')) if a in I}; x = {k: y for k, y in x.items() if isinstance(y, (int, float, str)) and y != ''}
                sd = val(I.get('seed', I.get('noise_seed')))
                if isinstance(sd, (int, float)): x['seed'] = str(int(sd))
                if x: S.append(x)
            if not neg and 'negative' in I and ('positive' in I): neg = text(I['negative'])
        O = {'主模型': 0, 'LoRA': 1, '文字模型': 2, 'VAE': 3}; M.sort(key=lambda m: O.get(m['kind'], 9)); one = {}
        for x in S:                                                             # 有的流程拆成好幾個節點（步數在這顆、CFG 在那顆）：同一種值只有一個就併在一起
            for k, y in x.items(): one.setdefault(k, []).append(y)
        return {'models': M, 'neg': neg.strip()[:2000], 'set': {k: list(dict.fromkeys(y))[:4] for k, y in one.items()}}

    def gen_info(self, jid, out='', nodes=False):
        """按「ℹ 詳細資料」才問。圖檔裡有存當時真的跑的那一份就用那一份（最準）；沒有（影片、舊的、合成過的）照紀錄重組."""
        r = self.db.one('SELECT * FROM gen_jobs WHERE id=?', (int(jid),))
        if r is None: raise comfy.ComfyError('找不到這一筆')
        d = self._row(r); outs = [o for o in d['outs'] if isinstance(o, str)]; out = out if out in outs else (outs[0] if outs else ''); api = None; real = False; w, h = d.get('out_w') or 0, d.get('out_h') or 0
        p = self.gen_file(out) if out else None
        if p and str(p).lower().endswith('.png'):
            try:
                b = Path(p).read_bytes(); w, h = int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big'); T = comfy.png_texts(b); a = json.loads(T['prompt']) if T.get('prompt') else None
                if isinstance(a, dict) and comfy.is_api_format(a): api = a; real = True
            except Exception: pass
        if api is None:
            try:
                api, A, _n = comfy._build(self.gen_wf_load(d['wf']), d.get('prompt') or '', d.get('neg') or '', '', self._obj_info(None), need_image=False); comfy.apply_params(api, d['params']); api = comfy.fold_switches(api)
            except Exception: api = {}
        F = self._api_facts(api); u = str(d.get('mach') or d.get('lane') or ''); NM = {x['id']: x['name'] for x in self.arch_machines()}
        o = dict(F, id=d['id'], wf=d['wf'], prompt=d.get('prompt') or '', w=w, h=h, in_w=d.get('in_w') or 0, in_h=d.get('in_h') or 0, run_s=d.get('run_s') or 0, dur=d.get('dur') or 0, sec=max(0, d.get('out_s') or 0), t=d.get('t1') or d.get('t') or 0,
                 mach=NM.get('' if u in ('', 'local') else u) or ('幫手' if u and u != 'local' else '這台'), real=real, n=len(api), brief=d.get('brief') or '')
        if d.get('neg') and not o['neg']: o['neg'] = d['neg']
        if nodes: o['nodes'] = self._api_nodes(api)
        return o

    def wf_graph(self, name, params=None):
        """V0.4.97 🔍 流程圖：真的會送出去的那一份（子圖展開、關著的分支拿掉、手機調過的參數套上去）。回節點、連線、用到的模型."""
        wf = self.gen_wf_load(name); api, A, _n = comfy._build(wf, '', '', '', self._obj_info(None), need_image=False)
        if isinstance(params, dict) and params: comfy.apply_params(api, params)
        api = comfy.fold_switches(api); pos = tuple(A['pos']) if A.get('pos') else None; N = []; steps = 0
        for k, v in api.items():
            ins = v.get('inputs') or {}; f = []; L = []
            for t, x in ins.items():
                if comfy.is_link(x):
                    if str(x[0]) in api: L.append([t, str(x[0]), int(x[1] or 0)])
                elif pos == (k, t): f.append([t, '（你打的字）', ''])
                elif isinstance(x, str) and x.lower().endswith(comfy.MODEL_EXT): f.append([t, os.path.basename(x.replace('\\', '/')), 'm'])
                elif isinstance(x, (str, int, float, bool)): f.append([t, str(x)[:200], ''])
            s = ins.get('steps')
            if isinstance(s, int) and not isinstance(s, bool): steps = max(steps, s)
            elif isinstance(ins.get('sigmas'), str): steps = max(steps, len([y for y in ins['sigmas'].split(',') if y.strip()]) - 1)
            N.append({'id': k, 'type': str(v.get('class_type')), 'title': str((v.get('_meta') or {}).get('title') or v.get('class_type')), 'f': f, 'in': L, 'miss': bool(v.get('_missing'))})
        KD = {'diffusion_models': '主模型', 'unet': '主模型', 'checkpoints': '主模型', 'text_encoders': '文字模型', 'clip': '文字模型', 'vae': 'VAE', 'loras': 'LoRA', 'upscale_models': '放大', 'clip_vision': '看圖', 'controlnet': 'ControlNet', 'model_patches': '補丁'}; M = []
        for m in self.gen_models(name):
            b = os.path.basename(m['file'].replace('\\', '/')); st = next((v['inputs'].get('strength_model', v['inputs'].get('strength')) for v in api.values() if any(isinstance(x, str) and os.path.basename(x.replace('\\', '/')) == b for x in (v.get('inputs') or {}).values())), None)
            M.append({'file': b, 'kind': KD.get(m['folder'], '其他'), 'size': m.get('size') or 0, 'ok': bool(m['ok']) and not m.get('unknown'), 'unknown': bool(m.get('unknown')), 'str': st if isinstance(st, (int, float)) else None, 'fast': bool(re.search(r'lightning|turbo|distill|lcm|hyper|[48][-_ ]?steps?', b, re.I))})
        return {'name': name, 'nodes': N, 'models': M, 'steps': steps}

    def hf_signed(self, fn, folder=''):
        """V0.5.01 要同意授權的模型：用這台的金鑰跟 Hugging Face 換一個臨時下載網址（幾十分鐘就失效，裡面沒有金鑰）給幫手。只給清單裡本來就認得的模型。不行就丟例外."""
        import urllib.request
        src = self.model_src(str(fn or '')); url = str(src[1]) if src and str(src[1] or '').startswith('https://huggingface.co/') else ''
        if not url or (folder and folder != src[0]) or not self.cfg.get('hf_token'): return ''
        class R(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a): return None
        op = self.__dict__.get('_hf_nored') or urllib.request.build_opener(R)
        for _ in range(5):
            try:
                with op.open(urllib.request.Request(url, method='HEAD', headers=dict(self._hf_auth(url), **{'User-Agent': 'ComfyRemote'})), timeout=20): return ''   # 沒有轉址：這個檔拿不到臨時網址
            except urllib.error.HTTPError as ex:
                if ex.code not in (301, 302, 303, 307, 308): raise
                nx = urllib.parse.urljoin(url, ex.headers.get('Location') or '')
            if not nx.startswith('https://'): return ''
            if urllib.parse.urlparse(nx).hostname != 'huggingface.co': return nx
            url = nx
        return ''

    def hf_test(self, fn, tok=''):
        """V0.4.97 🔑 在手機上過授權：（有貼金鑰就先存）→ 真的去問那個檔給不給抓。回 (可以了嗎, 白話, 同意頁)."""
        import urllib.request
        src = self.model_src(str(fn or '')); url = str(src[1]) if src and str(src[1] or '').startswith('https://huggingface.co/') else ''
        m = re.match(r'https://huggingface\.co/[^/]+/[^/]+', url); page = m.group(0) if m else ''; tok = str(tok or '').strip()
        if tok:
            if not re.fullmatch(r'hf_[A-Za-z0-9]{10,}', tok): return False, '這串不像金鑰：要 hf_ 開頭，中間沒有空格', page
            self.cfg.set('hf_token', tok)
        if not page: return False, '這個模型不是從 Hugging Face 抓的', ''
        if not self.cfg.get('hf_token'): return False, '還沒貼金鑰', page
        try:
            with self._hf_opener().open(urllib.request.Request(url, method='HEAD', headers=dict(self._hf_auth(url), **{'User-Agent': 'ComfyRemote'})), timeout=20): return True, '✔ 可以下載了', page
        except urllib.error.HTTPError as ex:
            if ex.code == 401: return False, '金鑰不對或過期了：重新做一把 Read 的再貼', page
            if ex.code == 403: return False, '金鑰有了，但這個模型還沒按同意（或帳號不一樣）：做第 1 步，再按一次「檢查」', page
            return False, f'Hugging Face 回 HTTP {ex.code}，等一下再試', page
        except Exception as ex: return False, f'連不到 Hugging Face：{str(ex)[:80]}', page

    def _hf_find(self, repo, rev, fn):
        """Hugging Face 模型頁裡找同名的檔 → 下載連結。沒有就講裡面有哪些."""
        import urllib.request
        u = f'https://huggingface.co/api/models/{repo}/tree/{urllib.parse.quote(rev)}?recursive=true'
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=dict(self._hf_auth(u), **{'User-Agent': 'ComfyRemote'})), timeout=15) as r: L = json.loads(r.read(8 << 20))
        except Exception as ex: raise comfy.ComfyError(f'打不開這個模型頁（{str(ex)[:80]}），請改貼那個檔案自己的連結')
        F = [str(x.get('path') or '') for x in L if isinstance(x, dict) and x.get('type') == 'file' and str(x.get('path') or '').lower().endswith(comfy.MODEL_EXT)]
        hit = sorted((p for p in F if os.path.basename(p).lower() == fn.lower()), key=len)
        if not hit: raise comfy.ComfyError(f'這一頁沒有「{fn}」' + ('，裡面有：' + '、'.join(os.path.basename(p) for p in F[:6]) if F else '，也沒有別的模型檔'))
        return f'https://huggingface.co/{repo}/resolve/{rev}/{urllib.parse.quote(hit[0])}'

    def wf_pos(self, name, node, field):
        """V0.4.95 你指定哪一個框是提示詞：記在流程檔裡，之後都照這個."""
        p = self.gen_wf_path(name)
        if p is None or not p.exists(): raise comfy.ComfyError('找不到這個流程')
        if (str(node), str(field)) not in {(k, t) for k, t, _n, _v in self._wf_boxes(self.gen_wf_load(name))}: raise comfy.ComfyError('找不到這個框，按「再檢查」')
        raw = json.loads(p.read_bytes().decode('utf-8-sig'))
        if comfy.is_ui_format(raw):
            if not isinstance(raw.get('extra'), dict): raw['extra'] = {}
            raw['extra']['cr_pos'] = f'{node}|{field}'
        else:
            for k, v in raw.items():
                if isinstance(v, dict): (v.get('_meta') or {}).pop('cr_pos', None)
            raw[str(node)].setdefault('_meta', {})['cr_pos'] = str(field)
        t = p.with_suffix('.tmp'); t.write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding='utf-8'); os.replace(str(t), str(p)); self.wf_cache.pop(p.name, None)

    def wf_title(self, name, i, title):
        """V0.4.96 照片格子改名（例如「人物」「衣服」）：記在流程檔裡."""
        p = self.gen_wf_path(name); title = re.sub(r'\s+', ' ', str(title or '')).strip()[:20]
        if p is None or not p.exists() or not title: raise comfy.ComfyError('名字不能空的')
        wf = self.gen_wf_load(name); api = comfy.ui_to_api(wf, self._obj_info(None)) if comfy.is_ui_format(wf) else wf; K = comfy.analyze(api)['image']; i = int(i)
        if not 0 <= i < len(K): raise comfy.ComfyError('找不到這一格，按「再檢查」')
        raw = json.loads(p.read_bytes().decode('utf-8-sig'))
        if comfy.is_ui_format(raw):
            if not isinstance(raw.get('extra'), dict): raw['extra'] = {}
            raw['extra'].setdefault('cr_title', {})[K[i]] = title
        else: raw[K[i]].setdefault('_meta', {})['title'] = title
        t = p.with_suffix('.tmp'); t.write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding='utf-8'); os.replace(str(t), str(p)); self.wf_cache.pop(p.name, None)

    def _wf_boxes(self, wf): return comfy.text_boxes(comfy.ui_to_api(wf, self._obj_info(None)) if comfy.is_ui_format(wf) else wf)

    def ecodes(self):
        """代碼、怎麼辦、最近 7 天出現幾次."""
        N = {}
        for r in self.db.q("SELECT msg FROM gen_jobs WHERE state='fail' AND t>? AND msg LIKE '〔E%'", (time.time() - 7 * 86400,)): c = str(r['msg'])[1:4]; N[c] = N.get(c, 0) + 1
        return [{'c': c, 'fix': h, 'n': N.get(c, 0)} for c, _r, h in sorted(self.ECODE)] + [{'c': 'E99', 'fix': '沒看過的：把那一行截圖給 Claude', 'n': N.get('E99', 0)}]

    @staticmethod
    def _gray32(p):
        """縮成 32×32 灰階（只拿來看是不是全黑、有沒有改到）。做不出來回 None."""
        try:
            from PySide6.QtGui import QImage
            from PySide6.QtCore import Qt
            im = QImage(str(p))
            if im.isNull(): return None
            im = im.scaled(32, 32, Qt.IgnoreAspectRatio, Qt.SmoothTransformation).convertToFormat(QImage.Format_Grayscale8); b = bytes(im.constBits()); n = im.bytesPerLine()
            return b''.join(b[i * n:i * n + 32] for i in range(32))
        except Exception: return None

    def out_warn(self, out, src=''):
        """V0.4.95 結果怪怪的先講：幾乎全黑、跟原圖一樣。沒問題回 ''."""
        a = self._gray32(out)
        if not a: return ''
        if max(a) < 10: return '⚠ 結果是全黑的：多半是 ComfyUI 的加速選項造成（例如 Sage Attention），先拿掉再跑一次'
        b = self._gray32(src) if src else None
        if b and len(b) == len(a) and max(abs(x - y) for x, y in zip(a, b)) < 5: return '⚠ 結果跟原圖幾乎一樣，可能沒改到：把要改的地方講清楚一點，或換一套試'
        return ''

    def wf_check(self, name):
        """🧪 實驗區：匯入的流程能不能跑。每一台各看一次：缺哪些節點、哪些模型，模型怎麼來（link＝有下載連結、copy＝4080 直接跟這台拿、''＝要貼連結）."""
        W = next((w for w in self.gen_workflows() if w['name'] == name), None)
        if W is None: raise comfy.ComfyError(f'找不到流程「{name}」')
        raw = self.gen_wf_load(name); pk = {str(n.get('type')): str((n.get('properties') or {}).get('cnr_id') or (n.get('properties') or {}).get('aux_id') or '') for n in raw.get('nodes') or []} if comfy.is_ui_format(raw) else {}
        st = self.comfy_status(); M = [{'m': '', 'name': '這台', 'on': bool(st['ok']), 'C': comfy.Comfy(st['url']) if st['ok'] else None, 'gpu': (self.perf.gpu or {}).get('name') or ''}]
        on = {x['url']: x.get('online') for x in self.helpers_status(force=True)} if self.cfg.get('helpers') else {}
        for h in self.cfg.get('helpers') or []:
            if isinstance(h, dict) and h.get('url'): M.append({'m': h['url'], 'name': h.get('name') or '幫手', 'on': bool(on.get(h['url'])), 'h': h, 'gpu': h.get('gpu') or ''})
        out = []
        for x in M:
            r = {'m': x['m'], 'name': x['name'], 'gpu': x['gpu'], 'on': x['on'], 'nodes': [], 'miss': [], 'err': ''}; out.append(r)
            if not x['on']: continue
            try:
                if x['m']:
                    e = self.helper_can(x['h'], name, force=True); r['err'] = e['err']; bad = e['nodes']; miss = e['miss']
                else:
                    get = self._obj_info(x['C']); api, _A, _n = comfy._build(raw, '', '', '', get, need_image=False); api = comfy.fold_switches(api)
                    bad = sorted({str(v.get('class_type')) for v in api.values() if v.get('_missing') or get(v.get('class_type')) is None}); miss = [m for m in self.gen_models(name, x['C']) if m['ok'] is False]
                r['nodes'] = [{'n': b, 'pk': pk.get(b) or ''} for b in bad]
                for m in miss:
                    fs, _u = self._need_files(x['m'], [m]); f = fs[0] if fs else {}
                    r['miss'].append({'file': os.path.basename(m['file'].replace('\\', '/')), 'folder': m.get('folder') or '', 'size': f.get('size') or m.get('size') or 0, 'src': 'copy' if str(f.get('url') or '').startswith('cr://') else 'link' if f else ''})
            except Exception as ex: r['err'] = str(ex)[:200]
        self._info_save(); T = [str(n.get('type')) for n in raw.get('nodes') or []] if comfy.is_ui_format(raw) else []; warn = []
        if any('Everywhere' in t for t in T): warn.append('用了「無線」接線（Anything Everywhere），這邊看不到那些線。請在電腦版把它換成真的線再存一次')
        if any(t.startswith(('workflow>', 'workflow/')) for t in T): warn.append('用了舊版的群組節點，這邊拆不開。請在電腦版對它按右鍵 → 轉回一般節點，再存一次')
        off = sum(1 for n in raw.get('nodes') or [] if n.get('mode') in (2, 4)) if comfy.is_ui_format(raw) else 0
        if off: warn.append(f'有 {off} 個節點在電腦版是關著的，這邊也不會跑。要用那些功能，請在電腦版打開再存一次')
        box = []
        try:
            api = comfy.ui_to_api(raw, self._obj_info(None)) if comfy.is_ui_format(raw) else raw; cur = comfy.analyze(api)['pos']
            box = [{'n': k, 't': t, 'title': tt[:40], 's': v.strip()[:60], 'on': cur is not None and (k, t) == tuple(cur)} for k, t, tt, v in comfy.text_boxes(api)][:12]
            LI = {k for k, n in api.items() if n.get('class_type') == 'LoadImage'}
            if any(n.get('class_type') == 'LoadImageMask' for n in api.values()) or any(comfy.is_link(v) and str(v[0]) in LI and v[1] == 1 for n in api.values() for v in (n.get('inputs') or {}).values()): warn.append('這個流程要先在照片上塗遮罩（要改的地方），手機這邊還不能塗給它：結果可能沒改到，或整張都改')
            if 'cr_save' in api: warn.append('檔案裡沒有認得的存檔節點，已經自己補一個')
            if any(isinstance(v, str) and re.match(r'[A-Za-z]:[\\/]', v) for n in api.values() for v in (n.get('inputs') or {}).values()): warn.append('裡面寫死了別人電腦上的資料夾位置，那個節點在這台多半會失敗')
        except Exception: pass
        return {'name': name, 'warn': warn, 'boxes': box, 'err': W.get('err') or '', 'n_img': W.get('n_img') or 0, 'kinds': W.get('kinds') or [], 'slots': W.get('slots') or [], 'pos': W.get('pos') or '', 'outs': W.get('outputs') or [], 'vid': bool(W.get('video_out')), 'mach': out}

    def helper_can(self, h, wf, force=False, params=None):
        """幫手跑不跑得了這個流程：節點都有、模型都在。回 {'ok','miss':[檔],'nodes':[沒有的節點],'err'}（結果記 60 秒）."""
        K = self.__dict__.setdefault('_hcan', {}); params = self._mp(params); key = (h['url'], wf, json.dumps(params, ensure_ascii=False)); e = K.get(key)
        if e and not force and time.time() - e['t'] < (300 if e['ok'] else 180): return e
        r = {'ok': False, 'miss': [], 'nodes': [], 'err': '', 't': time.time()}
        try:
            C = comfy.Comfy(h['url']); get = self._obj_info_h(C); W = self.gen_wf_load(wf)
            api, _A, _n = comfy._build(W, '', '', '', get, need_image=False); comfy.apply_params(api, params); api = comfy.fold_switches(api)
            r['nodes'] = sorted({str(v.get('class_type')) for v in api.values() if v.get('_missing') or get(v.get('class_type')) is None})
            for m in self.gen_models(wf, C, get=get, params=params):
                if not m['ok'] or m.get('unknown'): r['miss'].append({'file': m['file'], 'folder': m['folder'], 'size': m.get('size')})
            r['ok'] = not r['nodes'] and not r['miss']
        except Exception as ex: r['err'] = str(ex)[:200]
        K[key] = r; return r

    def _helper_urls(self):
        return {str(h.get('url') or '') for h in (self.cfg.get('helpers') or []) if isinstance(h, dict)}

    def _local_wanted(self):
        """排隊裡有沒有「這台自己要做」的工作（沒指定的、指定這台的、指定的那台已經被移除的）。只剩指定給幫手的 → 這台不用去開 ComfyUI."""
        with self.lock: Q = list(self.gen_q)
        urls = self._helper_urls()
        for jid in Q:
            r = self.db.one('SELECT lane FROM gen_jobs WHERE id=?', (jid,))
            lane = ((r['lane'] if 'lane' in r.keys() else '') or '') if r else ''
            if not lane or lane == 'local' or lane not in urls: return True
        return False

    def _helper_gone(self, jid, t0, wait=90):
        """幫手算到一半不見了：過一會兒看它的小程式還有沒有在回報。還在＝電腦沒關、是 ComfyUI 自己當掉 → 記一次（同一個工作 2 次就跳過）；也不見了＝關機、睡著 → 不記，等它回來."""
        time.sleep(wait)
        if float((self.__dict__.get('_hseen') or {}).get('t') or 0) < t0 + wait / 2: return
        n = self.gen_crash[jid] = self.gen_crash.get(jid, 0) + 1
        self.log.w(f'生圖：#{jid} 在幫手那台算到一半 ComfyUI 當掉（第 {n} 次）')
        if n < 2: return
        with self.lock:
            if jid not in self.gen_q: return
            self.gen_q.remove(jid)
        self.db.x("UPDATE gen_jobs SET state='fail', msg=?, t1=? WHERE id=?", ('幫手的 ComfyUI 跑這個工作時當掉 2 次（多半是顯存或記憶體不夠：把寬高、每段幾格調小再試），先跳過，後面的繼續', time.time(), jid))

    def helper_off_why(self, h=None):
        """幫手連不到時，寫出可能原因，不要只寫「現在沒開」."""
        h = h or {}; err = str(h.get('err') or '').strip(); s = self.helper_seen(); tail = f'（{err[:80]}）' if err else ''
        if s.get('cu') == '1' and s.get('ls') == '0':
            return '4080 的 ComfyUI 可能沒加 --listen，請用 run_helper.bat 開' + tail
        if s.get('on') and s.get('cu') == '1':
            return '4080 的 ComfyUI 開了，但這台還連不到' + tail + '。若不是剛打開，請確認是用 run_helper.bat 開的（要有 --listen）'
        if s.get('on'):
            return '4080 的 ComfyUI 現在沒開' + tail + '。可以按「打開 4080」'
        if s.get('age') is not None:
            return '連不到 4080' + tail + '。下載小程式也沒連上：到 4080 點兩下 run_dl_helper.bat，再開了按「設成開機自己啟動」'
        return '連不到 4080' + tail + '。先在 4080 開 run_dl_helper.bat，ComfyUI 要用 run_helper.bat 開（要有 --listen）'

    def gpu_tag(self, lane=''):
        """畫面上用的短名：3060、4080。看不出顯示卡就用電腦代號或幫手名字."""
        def short(g):
            m = re.search(r'(?:RTX|GTX)?\s*(\d{3,4})', str(g or ''), re.I)
            return m.group(1) if m else ''
        if not lane or lane == 'local':
            return short((self.comfy_status(cached=True) or {}).get('gpu')) or str((self.pc_mark() or {}).get('key') or '這台')
        h = next((x for x in (self.cfg.get('helpers') or []) if isinstance(x, dict) and str(x.get('url') or '') == str(lane)), {}) or {}
        st = (self.__dict__.get('_hstat') or {}).get(lane) or {}
        return short(st.get('gpu') or h.get('gpu')) or str(h.get('name') or '幫手')

    def gen_run_say(self, ids):
        """按開始之後告訴使用者：哪一台、哪張顯卡在跑；還在等就說在等誰."""
        if not ids: return '沒有排到工作'
        jid = int(ids[0])
        for _ in range(6):
            J = self.gen_active.get(jid)
            if J: return self.gpu_tag(J.get('helper') or 'local') + ' 在跑'
            row = self.db.one('SELECT state, msg, lane FROM gen_jobs WHERE id=?', (jid,))
            if row and row['state'] in ('done', 'fail'): return str(row['msg'] or row['state'])
            if row and row['state'] == 'wait' and row['msg']: return str(row['msg'])
            time.sleep(0.05)
        row = self.db.one('SELECT lane, msg FROM gen_jobs WHERE id=?', (jid,))
        lane = str((row['lane'] if row else '') or '')
        if lane and lane != 'local': return '等 ' + self.gpu_tag(lane) + '：' + str((row['msg'] if row else '') or '還沒開始')
        if lane == 'local': return self.gpu_tag('local') + ' 排隊中'
        return '已排好，正在看哪台有空'

    def _helper_why(self, h, busy):
        """這台幫手現在為什麼不能接工作（可以接回空字串）."""
        if not h.get('online'): return self.helper_off_why(h)
        if h['url'] in busy or h.get('busy') or h.get('pend'): return '那台正在算別的，算完就輪到'
        if time.time() - self.__dict__.setdefault('_hbad', {}).get(h['url'], 0) < 60: return '那台剛剛斷線，一分鐘內會再試'
        return ''

    def _helper_give(self, jid, r, h):
        with self.lock:
            if jid not in self.gen_q: return False
            self.gen_q.remove(jid)
        J = {k: r[k] for k in r.keys()}; J.update(t0=time.time(), msg='準備中…', pct=None, helper=h['url'], helper_name=h.get('name') or '幫手')
        self.gen_active[jid] = J; self.__dict__.setdefault('_hstat', {}).setdefault(h['url'], {})['busy'] = True
        threading.Thread(target=self._gen_job, args=(J,), name='GenJobH', daemon=True).start(); return True

    def _helper_lane(self):
        """排隊裡的工作交給幫手算。有交出去回 True。一台幫手同時只算一個。
        ① 指定給某台幫手的（用哪台算＝那台）：V0.4.84 不用勾「兩台分著跑」、也不看它的顯存被別的程式用掉多少——那台在線、沒在算別的、模型齊就交；
           交不出去的原因寫在工作上（那台沒開／在忙／還缺模型）。這台再忙（CPU 滿載在讓路）也照交：算的是那台。
        ② 沒指定的（自動）：要勾「兩台分著跑」，照 helper_pick 的規矩借；這台有空（而且沒在讓路）時，第一個留給這台。"""
        if not (self.cfg.get('helpers') or []): return False                  # 沒有加幫手：什麼都不用看
        with self.lock: Q = list(self.gen_q)
        if not Q: return False
        busy = {j.get('helper') for j in self.gen_active.values() if j.get('helper')}
        H = {h['url']: h for h in self.helpers_status()}; rows = []
        import dsplink
        nk = {}; R_ = {r['id']: r for i in range(0, min(len(Q), 2000), 500) for r in self.db.q(f'SELECT * FROM gen_jobs WHERE id IN ({",".join("?" * len(Q[i:i + 500]))})', Q[i:i + 500])}
        for jid in Q:                                                         # V0.4.92 每一台、每一種各看前面 13 個：排在前面的被「先停」時，後面別種、別台的照樣輪得到
            r = R_.get(jid)
            if r is None or r['state'] not in ('wait', 'run'): continue
            lane = (r['lane'] if 'lane' in r.keys() else '') or ''; k = (lane, dsplink._kind(self, r['wf'])); nk[k] = nk.get(k, 0) + 1
            if nk[k] <= 13: rows.append((jid, r, lane))
        HR = []                                                               # V0.4.88 🚦 每一台照中央的先後排、被按「先停」的不交
        for u in H:
            W = {j: (j, r, l) for j, r, l in rows if l == u}
            if W: HR += [W[j] for j in self._dsp_sort([(j, x[1]['wf']) for j, x in W.items()], u)]
        VR = {}                                                               # V0.5.10 同一個流程、選了不同模型的：缺的合在一起抓
        for _j, r, l in HR:
            V = VR.setdefault((l, r['wf']), []); p = self._mp(r['params']); p in V or V.append(p)
        for jid, r, lane in HR:                                               # ① 指定幫手的
            h = H.get(lane) if lane and lane != 'local' else None
            if h is None: continue
            why = self._helper_why(h, busy); u = h['url']
            if h.get('online'):                                              # V0.4.89 那台正在算別的也先看模型齊不齊：缺的趁現在先抓，輪到時就能直接做
                V = VR[(u, r['wf'])]; mp = self._mp(r['params'])
                if self._need_live(u, r['wf']) and (len(V) == 1 or not self.helper_can(h, r['wf'], params=mp)['ok']): why = self._need_mark(u, r['wf'], self.need[(u, r['wf'])]['miss'], h.get('name') or '')   # 正在抓：不用再問它缺什麼
                else:
                    c = self.helper_can(h, r['wf'], params=mp)
                    if c['ok']:
                        if len(V) == 1 or all(self.helper_can(h, r['wf'], params=p)['ok'] for p in V): self.need.pop((u, r['wf']), None)
                        if not why:
                            if self._helper_give(jid, r, h): return True
                            continue
                    elif c['miss'] and not c['nodes'] and not c['err']: why = self._need_mark(u, r['wf'], list({m['file']: m for p in V for m in self.helper_can(h, r['wf'], params=p)['miss']}.values()), h.get('name') or '')   # 缺模型：主頁出下載鈕、幾秒後自己叫它下載，抓完自己開始
                    elif not why: why = ('它的 ComfyUI 沒有這個流程要的節點：' + '、'.join(c['nodes'][:3])) if c['nodes'] else ('問不到它：' + str(c['err'] or '')[:80])
            msg = f'等{h.get("name") or "幫手"}：{why}'
            if r['msg'] != msg: self.db.x('UPDATE gen_jobs SET msg=? WHERE id=?', (msg, jid))
        here = lambda r_: dsplink.held(dsplink._kind(self, r_['wf']))          # 這台的這一種被按了「先停」
        h = self.helper_pick(); only = False                                 # ② 自動借
        if not h and any(not l and here(r_) for _j, r_, l in rows): h = self.helper_pick(True); only = True   # V0.4.92 這台被先停、幫手沒停：沒指定哪台的改派給幫手（沒勾「兩台分著跑」也可以）
        if not h or h['url'] in busy: return False
        reserve = None
        if not any(not j.get('helper') for j in self.gen_active.values()) and not self.bg_hold('gen'):   # V0.4.76 這台有空：留「一個這台自己跑得了的工作」（自動／指定本機）給它。V0.4.84 這台正在讓路就不留了（留了它也不會做）
            NC = self.__dict__.get('_needc', {})                                # V0.4.89 這台缺模型、跑不了的不算（不然留給這台、這台又不做，兩邊都不動）
            reserve = next((jid for jid, r_, lane in rows if lane in ('', 'local') and not here(r_) and not (NC.get(r_['wf']) or (0, []))[1]), None)
        for jid, r, lane in rows:
            if only and not here(r): continue
            if jid == reserve or lane: continue                               # 指定這台的幫手不碰；指定幫手的上面處理過了
            if not self.helper_can(h, r['wf'], params=r['params'])['ok']: continue
            if self._dsp_active():
                if dsplink.held(dsplink._kind(self, r['wf']) + '_' + dict(dsplink._helpers(self, dsplink._S.get('D'))).get(h['url'], 'helper')): continue   # 那台的這一種被按了先停
            if self._helper_give(jid, r, h): return True
        return False

    def norm_lane(self, lane):
        """V0.4.76 把「指定算哪台」正規化：''＝自動、'local'＝這台、幫手網址（要真的在清單裡）＝那台幫手；其他一律當自動."""
        lane = str(lane or '').strip()
        if lane in ('', 'local'): return lane
        urls = {str(h.get('url') or '') for h in (self.cfg.get('helpers') or []) if isinstance(h, dict)}
        return lane if lane in urls else ''

    def lane_online(self, url):
        """指定的幫手現在上線嗎（看最近一次問到的現況，不另外連線）."""
        return bool((self.__dict__.get('_hstat') or {}).get(url, {}).get('online'))

    def helper_pick(self, force=False):
        """要借哪一台幫手跑（在線、現在不忙的第一台）。沒有就回 None（用本機）."""
        if (self.cfg.get('gpu_dispatch') or 'off') == 'off' and not force: return None
        bad = self.__dict__.setdefault('_hbad', {})
        for h in self.helpers_status():
            if not h.get('online') or h.get('busy') or h.get('pend'): continue
            if time.time() - bad.get(h['url'], 0) < 300: continue               # 剛斷線過：5 分鐘內先不借
            v = h.get('vram')
            if v and v[1] and (v[0] or 0) / v[1] < 0.6 and not self._dsp_central(): continue   # V0.4.92 中央在管就不用自己看：它會叫別人讓                # 它的顯示卡已經被別的程式用掉一大半（例如 SortCut 在跑）：不搶
            return h
        return None

    def comfy_disk(self, force=False):

        """V0.4.53 💾 ComfyUI 的模型佔那顆硬碟多少：只看 ComfyUI 模型資料夾裡每個檔的「大小」（不打開、不讀內容），其他資料夾都不碰。
        算一次要掃資料夾 → 背景算、10 分鐘更新一次；回傳上次的結果."""
        C = self.__dict__.setdefault('_cdisk', {'t': 0, 'v': None, 'busy': False})
        if (force or time.time() - C['t'] > 600) and not C['busy']:
            C['busy'] = True
            def go():
                try:
                    D = self.mdl_dirs(); roots = []; kinds = {}; seen = set(); tot = 0; n = 0
                    for k, ps in D.items():
                        for r in ps:
                            try: rp = Path(r).resolve()
                            except Exception: continue
                            for p in rp.rglob('*'):
                                try:
                                    if not p.is_file(): continue
                                    key = str(p).lower()
                                    if key in seen: continue
                                    seen.add(key); sz = p.stat().st_size; tot += sz; n += 1; kinds[k] = kinds.get(k, 0) + sz
                                except Exception: pass
                            roots.append(str(rp))
                    base = roots[0] if roots else None
                    du = shutil.disk_usage(base) if base else None
                    C['v'] = {'models': tot, 'files': n, 'kinds': dict(sorted(kinds.items(), key=lambda kv: -kv[1])), 'drive': (os.path.splitdrive(base)[0] or base) if base else '',
                              'total': du.total if du else 0, 'used': du.used if du else 0, 'free': du.free if du else 0, 'at': time.strftime('%H:%M')}
                    C['t'] = time.time()
                except Exception: self.log.err('算模型佔硬碟')
                finally: C['busy'] = False
            threading.Thread(target=go, name='ComfyDisk', daemon=True).start()
        return dict(C['v'] or {}, busy=C['busy'])

    MDL_FOLDERS = ('diffusion_models', 'unet', 'checkpoints', 'text_encoders', 'clip', 'vae', 'loras', 'model_patches', 'controlnet', 'upscale_models', 'clip_vision', 'audio_encoders', 'latent_upscale_models')

    def mdl_dirs(self):
        """ComfyUI 的模型資料夾（問 /internal/folder_paths）→ {種類: [資料夾…]}."""
        out = {}
        try:
            st = self.comfy_status()
            if st['ok']:
                FP = comfy.Comfy(st['url']).get_json('/internal/folder_paths', timeout=10) or {}
                for k in self.MDL_FOLDERS:
                    fp = FP.get(k); ps = fp[0] if isinstance(fp, list) and fp and isinstance(fp[0], list) else (fp if isinstance(fp, list) else [])
                    ps = [x for x in ps if isinstance(x, str) and os.path.isdir(x)]
                    if ps: out[k] = list(dict.fromkeys(ps))
        except Exception: self.log.err('問模型資料夾')
        return out

    def mdl_list(self):
        """模型檔清單：大小、在哪、哪些流程用到（沒用到的可以刪來省空間）."""
        D = self.mdl_dirs(); used = {}
        for w in self.gen_workflows():
            try:
                for _c, _i, fn, _f in comfy.required_models(self.gen_wf_load(w['name']), self._obj_info(None)): used.setdefault(os.path.basename(fn.replace('\\', '/')).lower(), []).append(w['name'])
            except Exception: pass
        files = []; seen = set()
        for kind, ps in D.items():
            for root in ps:
                for p in Path(root).rglob('*'):
                    try:
                        if not p.is_file() or not p.name.lower().endswith(comfy.MODEL_EXT): continue
                        rp = str(p.resolve())
                        if rp in seen: continue
                        seen.add(rp); st = p.stat()
                        files.append({'name': p.name, 'kind': kind, 'path': rp, 'size': st.st_size, 't': st.st_mtime, 'used': sorted(set(used.get(p.name.lower(), [])))})
                    except Exception: pass
        files.sort(key=lambda x: -x['size'])
        disks = {}
        for f in files:
            try:
                a = Path(f['path']).anchor or '/'
                if a not in disks: disks[a] = shutil.disk_usage(a).free
            except Exception: pass
        return {'files': files, 'total': sum(f['size'] for f in files), 'free': disks}

    def mdl_del(self, path):
        """刪一個模型檔（只能刪 ComfyUI 模型資料夾裡的）. 回傳省下的位元組."""
        p = Path(str(path)).resolve(); roots = [Path(x).resolve() for ps in self.mdl_dirs().values() for x in ps]
        if not p.is_file() or not p.name.lower().endswith(comfy.MODEL_EXT) or not any(r == p.parent or r in p.parents for r in roots): raise comfy.ComfyError('只能刪 ComfyUI 模型資料夾裡的模型檔')
        sz = p.stat().st_size; p.unlink()
        for k in [k for k, v in list(self.dl.items()) if v.get('state') == 'done' and os.path.basename(k.replace('\\', '/')).lower() == p.name.lower()]: self.dl.pop(k, None)   # 之後要能再下載
        self._models_changed(); self.oplog('刪模型', p.name); self.log.w(f'🧩 刪掉模型 {p}（{fmt_b(sz)}）'); return sz

    # ---- 🗑 模型頁：每一台各一顆刪除（V0.4.89）。這台＋每台幫手的模型檔合在一張表；哪一台有，那一台的刪除鈕才會出來
    MDL_SAME = {'unet': 'diffusion_models', 'clip': 'text_encoders'}             # ComfyUI 舊名字和新名字是同一種

    def mdl_helper_names(self, url):
        """幫手那台的 ComfyUI 有哪些模型檔：問它的 /models/<種類>（只拿檔名；不看檔案內容，也不經過小程式）。回 {(種類, 檔名小寫): 檔名}."""
        C = comfy.Comfy(url, timeout=10); out = {}; hit = 0
        def add(k, L):
            for x in L if isinstance(L, list) else []:
                if isinstance(x, str) and x.lower().endswith(comfy.MODEL_EXT):
                    b = os.path.basename(x.replace('\\', '/')); out.setdefault((self.MDL_SAME.get(k, k), b.lower()), b)
        for k in self.MDL_FOLDERS:
            if k in self.MDL_SAME: continue                                   # 舊名字：ComfyUI 併在新名字裡回
            try: add(k, C.get_json('/models/' + k)); hit += 1
            except comfy.ComfyDown: raise
            except Exception: continue                                         # 那台的 ComfyUI 沒有這一種資料夾
        if not hit:                                                           # 很舊的 ComfyUI 沒有 /models：改看讀模型的節點（下拉選單裡列了哪些檔）
            get = self._obj_info_h(C)
            for cls, (inp, k) in comfy.MODEL_INPUTS.items():
                typ, o = comfy._spec(get(cls), inp); add(k, typ if isinstance(typ, list) else (o.get('options') if typ == 'COMBO' else None))
        return out

    def mdl_all(self):
        """模型頁的清單：這台的（硬碟上真的有的）＋每台幫手的（它的 ComfyUI 清單裡有的）。每個檔：on＝哪幾台有、pend＝哪幾台已經排好要刪."""
        R = self.mdl_list(); first = {}; files = list(R['files']); hs = []
        for f in files:
            f['on'] = ['']; f['pend'] = []; f['known'] = bool(self.model_src(f['name'])); first.setdefault((self.MDL_SAME.get(f['kind'], f['kind']), f['name'].lower()), f)
        try: MS = self.arch_machines()
        except Exception: MS = [{'id': '', 'name': '這台'}]
        if len(MS) > 1:
            used = None; H = {h['url']: h for h in self.helpers_status()}
            for M in MS[1:]:
                u = M['id']; rec = {'id': u, 'name': M['name'], 'online': False, 'err': '', 'n': 0}
                try:
                    if not (H.get(u) or {}).get('online'): raise comfy.ComfyDown('那台沒開或連不到')
                    names = self.mdl_helper_names(u); rec.update(online=True, n=len(names))
                    with _HJ_LOCK:
                        last = {str(f.get('name') or '').lower(): j for j in self._hj().get(u) or [] for f in j.get('files') or []}   # 每個檔最後一次是叫它下載還是刪
                        pend = {n for n, j in last.items() if j.get('kind') == 'delete' and self._hj_live(j)}
                        gone = {n for n, j in last.items() if j.get('kind') == 'delete' and j.get('state') == 'done' and time.time() - float(j.get('t') or 0) < 3600}   # 小程式剛說刪好了的
                    for (k, b), nm in names.items():
                        f = first.get((k, b))
                        if f is None:
                            if used is None:                                     # 只有那台才有的檔：也要寫哪些流程會用到（有才算，省時間）
                                used = {}
                                for w in self.gen_workflows():
                                    for b_ in self._wf_mods(w['name']): used.setdefault(b_, []).append(w['name'])
                            src = self.model_src(nm)
                            if src and not src[2]: self._size_later(nm)        # 知道去哪下載、還不知道多大：背景問一下，下次進來就有
                            f = first[(k, b)] = {'name': nm, 'kind': k, 'path': '', 'size': int((src[2] if src else 0) or 0), 't': 0, 'used': sorted(set(used.get(b, []))), 'on': [], 'pend': [], 'known': bool(src)}
                            files.append(f)
                        f['on'].append(u)
                        if b in pend: f['pend'].append(u)
                        elif b in gone: f.setdefault('stuck', []).append(u)     # 說刪好了、那台的 ComfyUI 卻還列著：檔不在小程式管的 models 資料夾裡（放在別的地方），它刪不到
                except Exception as ex: rec['err'] = str(ex)[:120]
                hs.append(rec)
        files.sort(key=lambda x: (-x['size'], x['name'].lower()))
        return dict(R, files=files, ms=MS, hs=hs, lok=bool(self.comfy_status(cached=True)['ok']))   # lok：這台的 ComfyUI 開著嗎（沒開就看不到這台的模型）

    def _mdl_busy(self, b, m):
        """排隊中／正在做、而且會在 m 這台用到這個模型檔（檔名小寫）的工作編號。沒指定哪台的（自動）兩台都算."""
        HU = self._helper_urls(); out = []; men = {}
        for r in self.db.q("SELECT id, wf, lane, params FROM gen_jobs WHERE state IN ('wait','run') ORDER BY id LIMIT 300"):
            J = self.gen_active.get(r['id']); lane = str(r['lane'] or '')
            on = str(J.get('helper') or '') if J else lane if lane in HU else '' if lane == 'local' else None
            if on is not None and on != m: continue
            if r['wf'] not in men:
                try: men[r['wf']] = self._wf_mentions(r['wf'])
                except Exception: men[r['wf']] = set()
            if b in men[r['wf']] or b in {os.path.basename(str(v).replace('\\', '/')).lower() for v in self._mp(r['params']).values()}: out.append(int(r['id']))
        return out

    def mdl_del_on(self, m, name, kind='', path=''):
        """模型頁的「刪這一台的」：m＝''（這台）或幫手網址。排隊中／正在做的工作要用它 → 不給刪（不會刪到正在用的）。回訊息.
        這台：現在就刪。幫手：排給它的小程式刪（只刪它 ComfyUI 的 models 資料夾裡名字一樣的檔）。別的流程還要用也可以刪——之後用到，主頁會自己重新下載."""
        m = str(m or ''); b = os.path.basename(str(name or '').replace('\\', '/'))
        if not b or not b.lower().endswith(comfy.MODEL_EXT): raise comfy.ComfyError('這不是模型檔')
        busy = self._mdl_busy(b.lower(), m)
        if busy: raise comfy.ComfyError('排隊中或正在做的工作要用它（#' + '、#'.join(map(str, busy[:5])) + ('…' if len(busy) > 5 else '') + '），做完或取消再刪')
        if m:
            if m not in self._helper_urls(): raise comfy.ComfyError('找不到這一台')
            kind = str(kind or '')
            if kind not in self.MDL_FOLDERS: raise comfy.ComfyError('不知道這個檔放在哪一種資料夾')
            self.helper_del_files(m, [{'folder': kind, 'name': b, 'size': 0}]); self.oplog('刪模型（幫手）', b); self.log.w(f'🧩 叫幫手刪模型 {kind}/{b}')
            return '排好了，那台馬上會刪' if self.helper_seen()['on'] else '排好了：那台的下載小程式打開就會刪'
        L = [f for f in self.mdl_list()['files'] if f['name'].lower() == b.lower()]
        f = next((f for f in L if f['path'] == str(path or '')), None) or (L[0] if L else None)
        if f is None: raise comfy.ComfyError('這台沒有這個檔（可能已經刪了）')
        for k_ in [k_ for k_ in list(self.dl) if os.path.basename(k_.replace('\\', '/')).lower() == b.lower()]: self.dl_cancel(k_)   # 同一個檔正在抓：先停
        for i in range(4):
            try: sz = self.mdl_del(f['path']); break
            except PermissionError:                                            # ComfyUI 還開著那個檔，Windows 不給刪：叫它把模型放掉再試
                if i == 3: raise comfy.ComfyError('ComfyUI 還開著這個檔：等它做完、到「🖥 兩台GPU」按一次「🧹 清記憶體」，或重開 ComfyUI 再刪')
                try: self.mem_clear('', 2)
                except Exception: pass
                time.sleep(1.5)
        return f'刪掉了，省下 {fmt_b(sz)}'

    # ---- 📦 封存（V0.4.88）：3060、4080 用同一種方式。封存一個流程＝主頁看不到、只有它在用的模型刪掉；別的還沒封存的流程也要用的先留著，等那個也封存才刪
    def _arch(self): return {k: dict(v) for k, v in (self.cfg.get('arch') or {}).items() if isinstance(v, dict)}

    def arch_machines(self):
        import dsplink
        class _D: pass
        g = re.search(r'(?:RTX|GTX)\s*(\d{4})', str((self.comfy_status(cached=True) or {}).get('gpu') or ''), re.I)
        me = dsplink._machine(self) or (g.group(1) if g else '這台'); _D.machine = me; H = dict(dsplink._helpers(self, _D))
        return [{'id': '', 'name': me}] + [{'id': u, 'name': c if c != 'helper' else '幫手'} for u, c in H.items()]

    def _wf_mods(self, n):
        """這個流程要的模型 {檔名小寫: (檔名, 資料夾)}."""
        try: return {os.path.basename(fn.replace('\\', '/')).lower(): (os.path.basename(fn.replace('\\', '/')), fd) for _c, _i, fn, fd in comfy.required_models(self.gen_wf_load(n), self._obj_info(None))}
        except Exception: return {}

    def _wf_mentions(self, n):
        """流程檔裡出現過的所有模型檔名（判斷「還有誰在用」用這個：寧可多留，不要刪到別人要用的）."""
        out = set(self._wf_mods(n))
        def walk(x):
            if isinstance(x, dict): [walk(v) for v in x.values()]
            elif isinstance(x, list): [walk(v) for v in x]
            elif isinstance(x, str) and x.lower().endswith(comfy.MODEL_EXT): out.add(os.path.basename(x.replace('\\', '/')).lower())
        walk(json.loads(self.gen_wf_path(n).read_text(encoding='utf-8'))); return out

    def arch_plan(self, names, ms=None):
        """封存這些流程的話，每一台會刪哪些、留哪些（誰還在用）."""
        W = [w['name'] for w in self.gen_workflows()]; names = [n for n in names if n in W]; A = self._arch(); out = []
        if not names: raise comfy.ComfyError('沒有選流程')
        men = {n: self._wf_mentions(n) for n in W}; sdm = {}
        try:
            import sdcpp
            G = self.sd()
            for k in sdcpp.PRESETS:
                L = G.models(k)
                if L and all(m['ok'] for m in L):
                    for m in L: sdm[m['file'].lower()] = 'Stable：' + sdcpp.PRESETS[k]['name']
        except Exception: pass
        local = {f['name'].lower(): f for f in self.mdl_list()['files']}
        for M in self.arch_machines():
            u = M['id']
            if ms is not None and u not in ms: continue
            gone = names + [n for n in W if n not in names and u in (A.get(n) or {}).get('m', [])]
            want = {}
            for n in gone: want.update(self._wf_mods(n))
            mine = set().union(*[set(self._wf_mods(n)) for n in names]); rec = dict(M, files=[], keep=[], online=True, err='')
            have = None
            if u:
                try:
                    C = comfy.Comfy(u); get = self._obj_info_h(C); have = {}
                    for n in gone:
                        for m in self.gen_models(n, C, get=get):
                            have[os.path.basename(m['file'].replace('\\', '/')).lower()] = bool(m['ok'] and not m.get('unknown'))
                except Exception as ex: rec.update(online=False, err=str(ex)[:120]); have = None
            for b, (fn, fd) in want.items():
                by = [n for n in W if n not in gone and b in men[n]] + ([sdm[b]] if not u and b in sdm else [])
                if not u and b not in local: continue
                if have is not None and not have.get(b): continue
                src = self.model_src(fn); sz = local[b]['size'] if not u else int((src[2] if src else 0) or (local.get(b) or {}).get('size') or 0)
                x = {'name': fn, 'folder': fd, 'size': sz, 'known': bool(src), 'path': local[b]['path'] if not u else ''}
                if by:
                    if b in mine: rec['keep'].append(dict(x, by=by))
                else: rec['files'].append(x)
            rec['total'] = sum(f['size'] for f in rec['files']); rec['free_known'] = not u; out.append(rec)
        return {'names': names, 'machines': out}

    def arch_do(self, names, ms):
        """封存：ms＝哪幾台（全部都選＝主頁也收起來）。3060 的現在刪；幫手的排給它的小程式刪."""
        allm = [m['id'] for m in self.arch_machines()]; ms = [m for m in allm if m in ms]
        if not ms: raise comfy.ComfyError('沒有選是哪一台')
        n = self.db.one(f"SELECT COUNT(*) FROM gen_jobs WHERE state IN ('wait','run') AND wf IN ({','.join('?' * len(names))})", list(names))[0] if names else 0
        if n: raise comfy.ComfyError(f'這個流程還有 {n} 個工作在排隊或正在做，做完或取消再封存')
        if '' in ms and not self.mdl_dirs(): raise comfy.ComfyError('這台的 ComfyUI 要開著，才知道模型放在哪裡')
        P = self.arch_plan(names, ms); A = self._arch(); full = set(ms) >= set(allm); msg = []; bad = []
        for x in P['names']:
            r = A.setdefault(x, {'m': []}); r['m'] = sorted(set(r.get('m') or []) | set(ms)); r['hide'] = set(r['m']) >= set(allm); r['t'] = time.time()
        self.cfg.set('arch', A)
        for M in P['machines']:
            if M['id']:
                if M['files']: self.helper_del_files(M['id'], M['files']); msg.append(f'{M["name"]}：排好刪 {len(M["files"])} 個模型' + ('' if self.helper_seen()['on'] else '，等那台的小程式打開就會刪'))
                else: msg.append(f'{M["name"]}：沒有要刪的')
                continue
            fr = 0; k = 0
            if M['files']:
                try: self.mem_clear('', 2)                                     # ComfyUI 還開著那個檔的話，Windows 不給刪
                except Exception: pass
            for f in M['files']:
                for k_ in [k_ for k_ in list(self.dl) if os.path.basename(k_.replace('\\', '/')).lower() == f['name'].lower()]: self.dl_cancel(k_)
                for i in range(4):
                    try: fr += self.mdl_del(f['path']); k += 1; time.sleep(0.3); break   # 一個一個刪、中間歇一下
                    except Exception as ex:
                        if i == 3: bad.append(f'{f["name"]}：{"ComfyUI 還開著它，重開 ComfyUI 再按一次封存" if isinstance(ex, PermissionError) else ex}')
                        else: time.sleep(1.5)
            msg.append(f'{M["name"]}：刪掉 {k} 個模型，省下 {fr / 1e9:.1f} GB')
        kp = sum(len(M['keep']) for M in P['machines'])
        if kp: msg.append(f'別的流程還要用的 {kp} 個先留著')
        self._hcan = {}; self.log.w('📦 封存 ' + '、'.join(P['names']) + '：' + '；'.join(msg + bad)); return {'ok': not bad, 'message': '；'.join(msg + bad), 'hide': full}

    def arch_back(self, names, ms):
        """還原：主頁放回來；ms＝哪幾台要把模型下載回來（可以都不選）."""
        A = self._arch(); msg = []; H = {h['url']: h for h in self.helpers_status()}
        for x in names:
            r = A.get(x)
            if not r: continue
            r['m'] = [m for m in r.get('m') or [] if m not in ms]; r['hide'] = False
            if not r['m']: A.pop(x)
        self.cfg.set('arch', A)
        for u in ms:
            q = 0; unk = []
            for x in names:
                try:
                    if u:
                        fs, un = self.helper_missing_src(H[u], x) if u in H else ([], [])
                        if fs: q += self.helper_dl(u, fs, wf=x)['n']
                        unk += un
                    else:
                        L = [m for m in self.gen_models(x) if not m['ok'] or not self._mdl_here(m['file'])]
                        k = [m['file'] for m in L if m['known']]; unk += [m['file'] for m in L if not m['known']]
                        if k: self.dl_add(k); q += len(k)
                except Exception as ex: msg.append(f'{x}：{ex}')
            msg.append(('幫手' if u else '這台') + (f'：排好下載 {q} 個模型' if q else '：模型都在，不用下載'))
            if unk: msg.append(('3060 也沒有，要先在 3060 下載的：' if u and self.h_only() else '不知道網址、要自己放回去的：') + '、'.join(dict.fromkeys(os.path.basename(z.replace('\\', '/')) for z in unk)))
        self.log.w('📦 還原 ' + '、'.join(names) + '：' + '；'.join(msg)); return {'ok': True, 'message': '還原了' + ('：' + '；'.join(msg) if msg else '')}

    def arch_touch(self, m, wf):
        """V0.4.89 這一台又要把某個流程的模型抓回來了：這一台就不算封存了、主頁也放回來（不然之後封存別的流程時，會把它們共用的模型當成沒人用而刪掉）."""
        A = self._arch(); r = A.get(wf)
        if not r or m not in (r.get('m') or []): return
        r['m'] = [x for x in r['m'] if x != m]; r['hide'] = False
        if not r['m']: A.pop(wf)
        self.cfg.set('arch', A); self.log.w(f'📦 「{wf}」的模型又要抓回{"幫手那台" if m else "這台"}：這一台不算封存了')

    def _mdl_here(self, fn):
        """ComfyUI 的清單有時候還記著剛刪掉的檔：看硬碟上真的在不在."""
        b = os.path.basename(str(fn).replace('\\', '/')).lower(); L = getattr(self, '_mhc', None)
        if not L or time.time() - L[0] > 5: L = self._mhc = (time.time(), {f['name'].lower() for f in self.mdl_list()['files']})
        return b in L[1]

    def helper_del_files(self, url, files):
        """叫幫手的小程式刪模型檔（它只會刪自己 ComfyUI 的 models 資料夾裡的）。還沒下載完的同一個檔先停掉."""
        nm = {f['name'] for f in files}
        with _HJ_LOCK:
            Q = self._hj().setdefault(url, []); self._hj_drop(Q, nm, 'download')
            Q.append({'id': f'{int(time.time())}{len(Q)}d', 'kind': 'delete', 'files': [{'folder': f['folder'], 'name': f['name'], 'size': int(f.get('size') or 0)} for f in files],
                      'state': 'wait', 'done': 0, 'total': len(files), 'now': '', 'pct': 0, 'err': '', 'tries': 0, 't': time.time()}); self._hj_save()

    def _hj_drop(self, Q, names, kind):
        """要下載／要刪同一個檔：以最後按的為準，前面還沒做完的那一種把這些檔拿掉."""
        for j in Q:
            if (j.get('kind') or 'download') != kind or not self._hj_live(j) or not any(f.get('name') in names for f in j['files']): continue
            L = [f for f in j['files'] if f.get('name') not in names]
            if j['state'] == 'run' or not L: j['state'] = 'stop'; j['now'] = '改了，不做了'
            else: j['files'] = L; j['total'] = len(L)

    SLIM_KEEP = ('GROK 改圖（INT8 快）', 'Qwen 2.1 Turbo 改圖')

    def slim_plan(self, extra=()):
        """🧹 精簡：試過但不要的流程（RETIRED_WFS）＋你勾的其他流程（extra）＋只有它們用到的模型檔（留下的流程還在用的不刪）.
        回傳 {wfs, files, total, keep, others:[{name, size}]}：others＝還可以勾的流程，size＝也收掉它可以多省多少."""
        names = {w['name'] for w in self.gen_workflows()}
        gone = [n for n in self.RETIRED_WFS if n in names] + [n for n in (extra or ()) if n in names and n not in self.SLIM_KEEP and n not in self.RETIRED_WFS]
        info = self._obj_info(None); M = {}
        def mods(n):
            if n not in M:
                try: M[n] = {os.path.basename(fn.replace('\\', '/')).lower() for _c, _i, fn, _f in comfy.required_models(self.gen_wf_load(n), info)}
                except Exception: M[n] = set()
            return M[n]
        keep = names - set(gone); used, cand = set(), set()
        for n in keep: used |= mods(n)
        for n in gone: cand |= mods(n)
        cand -= used
        FL = self.mdl_list()['files']; SZ = {}
        for f in FL: SZ[f['name'].lower()] = SZ.get(f['name'].lower(), 0) + f['size']
        files = [f for f in FL if f['name'].lower() in cand] if cand else []
        others = []
        for n in sorted(keep - set(self.SLIM_KEEP)):
            rest = set().union(*[mods(k) for k in keep if k != n]) if len(keep) > 1 else set()
            others.append({'name': n, 'size': sum(SZ.get(m, 0) for m in mods(n) - rest - cand)})
        return {'wfs': gone, 'files': files, 'total': sum(f['size'] for f in files), 'keep': sorted(keep), 'others': others}

    def slim_do(self, extra=()):
        """照 slim_plan 刪：流程檔移到 workflows/_old（可以救回來），模型檔直接刪. 回傳 (流程數, 省下的位元組, 錯誤)."""
        P = self.slim_plan(extra); freed = 0; err = []
        old = self.data / 'workflows' / '_old'; old.mkdir(parents=True, exist_ok=True)
        for n in P['wfs']:
            try:
                f = self.gen_wf_path(n)
                if f.exists(): shutil.move(str(f), str(old / f'{f.stem}_{int(time.time())}{f.suffix}'))
            except Exception as ex: err.append(f'{n}：{ex}')
        for f in P['files']:
            try: freed += self.mdl_del(f['path'])
            except Exception as ex: err.append(f'{f["name"]}：{ex}')
        self.par_cache.clear(); self.log.w(f'🧹 精簡：收掉 {len(P["wfs"])} 個流程、刪掉 {len(P["files"])} 個模型（省 {fmt_b(freed)}）' + (f'；{len(err)} 個失敗' if err else ''))
        return len(P['wfs']), freed, err

    def cmp_dl(self, wfs):
        """勾的流程缺的模型全部排下載（同一個檔只下載一次）."""
        files = []
        for nm in wfs:
            try: files += [m['file'] for m in self.gen_models(nm) if not m['ok'] and m['known']]
            except Exception: pass
        return self.dl_add(list(dict.fromkeys(files)))

    def _var_params(self, wf, spec):
        """變化版的設定（參數名結尾 → 值）換成這個流程真正的參數 id."""
        out = {}
        if not spec: return out
        for g in self.gen_params(wf):
            for it in g['items']:
                for suf, v in spec.items():
                    if it['id'].endswith(suf): out[it['id']] = v
        return out

    def cmp_start(self, imgs, prompt, wfs, n=1, same_seed=True, params=None, neg='', cols=None, vid=''):
        """照片 × 欄（流程或「流程＋不同設定」）排成一批。照欄排（同一個模型的照片連著跑，模型只載入一次）。回傳 (比較編號, 工作 ids, 跳過的).
        V0.4.78 🧪 換人比較：給了 vid（一支影片）時，需要兩個輸入的流程（換人／換角色）就用「照片＋影片」一起排，一次比好幾種換人流程."""
        imgs = [str(x) for x in imgs or [] if x][:60]; vid = str(vid or '')
        VAR = {k: (b, sp) for k, b, sp, _n in self.CMP_VARIANTS}
        if not cols: cols = [{'key': w, 'wf': w} for w in wfs or []]
        cols = [c for c in cols if isinstance(c, dict) and c.get('key')][:40]
        for c in cols:
            if c['key'] in VAR: c['wf'], c['spec'] = VAR[c['key']]
            c['wf'] = str(c.get('wf') or c['key'])
        if not cols: raise comfy.ComfyError('至少勾一個流程')
        T2I = {w['name'] for w in self.gen_workflows() if not w.get('need_img')}
        if not imgs and any(c['wf'] not in T2I for c in cols): raise comfy.ComfyError('先選照片（只勾文字生圖的話可以不用照片）')
        names = {w['name'] for w in self.gen_workflows()}; skip = [c['key'] for c in cols if c['wf'] not in names]; cols = [c for c in cols if c['wf'] in names]
        if not cols: raise comfy.ComfyError('勾的流程都還沒做好（ComfyUI 開著會自動從官方範本做）')
        first = {}
        for i, c in enumerate(cols): first.setdefault(c['wf'], i)
        cols = sorted(cols, key=lambda c: first[c['wf']])                    # 同一個模型的欄排在一起（模型只載入一次）
        rid = int(self.cfg.get('cmp_seq') or 0) + 1; self.cfg.set('cmp_seq', rid)
        seed = random.randint(1, 2 ** 31) if same_seed else -1; ids = []; P = params if isinstance(params, dict) else {}; done = []
        for c in cols:
            pp = dict(P.get(c['wf']) if isinstance(P.get(c['wf']), dict) else {}); pp.update(self._var_params(c['wf'], c.get('spec')))
            if isinstance(c.get('params'), dict): pp.update(c['params'])          # 你自己存的變化欄：那時候的參數
            W2 = next((w for w in self.gen_workflows() if w['name'] == c['wf']), {}) or {}
            need = int(W2.get('n_img') or (1 if W2.get('need_img') else 0)); t2i = not W2.get('need_img')
            mine = []
            for im in ([''] if t2i else imgs):                                  # 文字生圖：不用照片，生一次（結果表放在「✏ 文字生圖」那一列）
                try:
                    if need >= 2 and vid: mine += self.gen_add(c['wf'], prompt, imgs=[im, vid], neg=neg, n=n, src=f'🧪 比較 {rid} · {c["key"]}', seed=seed, params=pp or None)   # 換人：照片＋影片
                    else: mine += self.gen_add(c['wf'], prompt, im, neg, n, src=f'🧪 比較 {rid} · {c["key"]}', seed=seed, params=pp or None)
                except comfy.ComfyError as ex: skip.append(f'{c["key"]}：{ex}'); break
            if mine:
                self.db.x(f'UPDATE gen_jobs SET cmp=?, cmp_col=? WHERE id IN ({",".join("?" * len(mine))})', [rid, c['key']] + mine); ids += mine; done.append(c)
        if not ids: raise comfy.ComfyError('一個都排不進去：' + '；'.join(skip[:3]))
        self.gen_set_batch(ids)
        R = list(self.cfg.get('cmp_runs') or [])
        R.insert(0, {'id': rid, 't': time.time(), 'prompt': prompt, 'imgs': imgs, 'wfs': [c['key'] for c in done], 'colwf': {c['key']: c['wf'] for c in done}, 'n': n, 'seed': seed}); self.cfg.set('cmp_runs', R[:50])
        self.log.w(f'🧪 比較 {rid}：{len(imgs)} 張照片 × {len(done)} 欄 = {len(ids)} 個工作' + (f'（跳過：{"；".join(skip)}）' if skip else ''))
        return rid, ids, skip

    def cmp_runs(self):
        out = []
        for R in self.cfg.get('cmp_runs') or []:
            c = {r['state']: r['c'] for r in self.db.q('SELECT state, COUNT(*) c FROM gen_jobs WHERE cmp=? AND deleted=0 GROUP BY state', (R['id'],))}
            if not c: continue
            eta = 0
            if c.get('wait') or c.get('run'):                                    # 還要多久：每個沒做完的照那個流程跑過的平均（沒跑過當 60 秒；步數多的 4 分鐘）
                spd = self._wf_speed(); st = {n: steps for n, _t, steps, *_ in self.LINEUP}
                for r in self.db.q("SELECT wf FROM gen_jobs WHERE cmp=? AND deleted=0 AND state IN ('wait','run')", (R['id'],)):
                    eta += spd[r['wf']][0] if r['wf'] in spd else (240 if (st.get(r['wf']) or 0) >= 20 else 60)
            out.append(dict(R, counts=c, total=sum(c.values()), eta=round(eta)))
        return out

    def cmp_run(self, rid):
        """一次比較的結果矩陣：列＝照片，欄＝流程；每格是那個工作（狀態、結果圖、秒數、分數）。另附每個流程的平均秒數、平均分數."""
        R = next((x for x in self.cfg.get('cmp_runs') or [] if int(x['id']) == int(rid)), None)
        if R is None: raise comfy.ComfyError('找不到這次比較')
        J = [self._row(r) for r in self.db.q('SELECT * FROM gen_jobs WHERE cmp=? AND deleted=0 ORDER BY id', (int(rid),))]
        cells = {}; S = {}
        for j in J:
            col = j.get('cmp_col') or j['wf']
            cells.setdefault(j['img'], {}).setdefault(col, []).append({k: j.get(k) for k in ('id', 'state', 'outs', 'run_s', 'cold', 'vote', 'msg', 'out_w', 'out_h', 'qpos')})
            s = S.setdefault(col, {'done': 0, 'fail': 0, 'wait': 0, 't': [], 'v': []})
            if j['state'] == 'done': s['done'] += 1; (s['t'].append(j['run_s']) if j['run_s'] and j.get('cold') != 1 else None)
            elif j['state'] == 'fail': s['fail'] += 1
            elif j['state'] in ('wait', 'run'): s['wait'] += 1
            if j.get('vote'): s['v'].append(j['vote'])
        summ = [{'wf': wf, 'done': S.get(wf, {}).get('done', 0), 'fail': S.get(wf, {}).get('fail', 0), 'wait': S.get(wf, {}).get('wait', 0),
                 'avg': round(statistics.mean(S[wf]['t']), 1) if S.get(wf, {}).get('t') else None,
                 'score': round(statistics.mean(S[wf]['v']), 2) if S.get(wf, {}).get('v') else None, 'nv': len(S.get(wf, {}).get('v', []))} for wf in R['wfs']]
        im = [i for i in R['imgs'] if i in cells] or list(R['imgs'])
        if '' in cells: im = im + ['']                                       # 文字生圖那一列
        return dict(R, imgs=im, cells=cells, summary=summ)

    SWAP_METHODS = ('🧑 影片換人（換成照片裡的人）', '🕺 影片換角色（換掉影片裡的人）', '🕺 照片照著影片跳（Wan Animate 2）')   # V0.4.78 換人比較區可以一次排的幾種換人流程

    def swap_methods(self):
        """V0.4.78 現在做得了的「換人」流程（照片＋影片→換人），給比較區一次排好幾種用."""
        have = {w['name'] for w in self.gen_workflows() if not w.get('err')}
        return [m for m in self.SWAP_METHODS if m in have]

    def cmp_champion(self, rid):
        """V0.4.78 這次比較裡分數最高的那一欄（平均星數；同分看票數多的；再同看先出現的）。還沒人評分回 None.回傳欄的 key."""
        R = self.cmp_run(rid); order = {s['wf']: i for i, s in enumerate(R['summary'])}
        cand = [s for s in R['summary'] if s.get('score') is not None]
        if not cand: return None
        best = max(cand, key=lambda s: (s['score'], s['nv'], -order[s['wf']]))
        return best['wf']

    def cmp_make_default(self, rid):
        """V0.4.78 把這次比較的冠軍（你評分最高那欄）設成「換人」的預設流程（cfg swap_default）。回傳那個流程名稱."""
        key = self.cmp_champion(rid)
        if not key: raise comfy.ComfyError('還沒有人評分，先給幾張打個星星再選冠軍')
        R = next((x for x in self.cfg.get('cmp_runs') or [] if int(x['id']) == int(rid)), {}) or {}
        wf = (R.get('colwf') or {}).get(key, key); self.cfg.set('swap_default', wf)
        self.log.w(f'🧪 比較 {rid}：冠軍「{wf}」設成換人的預設流程'); return wf

    def cmp_retry(self, rid):
        """這次比較裡失敗／取消的重跑一次（例如補好 Hugging Face 金鑰、下載好模型之後）。結果表會換成新的那張."""
        rows = self.db.q("SELECT * FROM gen_jobs WHERE cmp=? AND deleted=0 AND state IN ('fail','stop') ORDER BY id", (int(rid),)); ids = []; err = []
        b = (self.db.one('SELECT batch FROM gen_jobs WHERE cmp=? LIMIT 1', (int(rid),)) or [0])[0]
        for r in rows:
            j = self._row(r)
            try:
                new = self.gen_add(j['wf'], j['prompt'], j['img'], j.get('neg') or '', 1, src=j['src'], seed=j['seed'] if (j.get('seed') or -1) >= 0 else -1, params=j['params'] or None)
                self.db.x(f'UPDATE gen_jobs SET cmp=?, cmp_col=?, batch=? WHERE id IN ({",".join("?" * len(new))})', [int(rid), j.get('cmp_col') or '', b] + new)
                self.db.x('UPDATE gen_jobs SET deleted=? WHERE id=?', (time.time(), j['id'])); ids += new   # 舊的失敗紀錄收進回收桶
            except Exception as ex: err.append(str(ex)[:80])
        self.log.w(f'🧪 比較 {rid}：失敗的重跑 {len(ids)} 個' + (f'（{len(err)} 個排不進去：{err[0]}）' if err else ''))
        return ids, err

    def prompts(self):
        """常用提示詞：你存的（最上面）＋最近常用的（照次數）."""
        saved = [str(x) for x in self.cfg.get('saved_prompts') or []]
        rec = [r['prompt'] for r in self.db.q("SELECT prompt, COUNT(*) c, MAX(id) m FROM gen_jobs WHERE prompt<>'' AND deleted=0 GROUP BY prompt ORDER BY c DESC, m DESC LIMIT 30")]
        rec = [x for x in rec if x not in saved and len(x) < 400][:12]
        return {'saved': saved, 'recent': rec}

    def recipes(self): return [x for x in self.cfg.get('recipes') or [] if isinstance(x, dict) and x.get('name')]

    def recipe_save(self, r, on=True):
        """V0.1.98 📌 配方：流程＋提示詞＋設定（畫質等）＋保持臉不變，一鍵套用。存在電腦上，每支手機都看得到. 同名蓋掉."""
        nm = str((r or {}).get('name') or '').strip()[:30]
        L = [x for x in self.recipes() if x['name'] != nm]
        if on and nm:
            L.insert(0, {'name': nm, 'wf': str(r.get('wf') or ''), 'both': bool(r.get('both')), 'prompt': str(r.get('prompt') or '')[:2000],
                         'params': r.get('params') if isinstance(r.get('params'), dict) else {}, 'keep': bool(r.get('keep')),
                         'ref': str(r.get('ref') or '') if re.fullmatch(r'[^/\\]+', str(r.get('ref') or '_')) and '..' not in str(r.get('ref')) and (self.data / 'inputs' / str(r.get('ref') or '_')).is_file() else ''})   # V0.2.25 配方也記參考圖（例如公司制服）
        self.cfg.set('recipes', L[:40]); return L

    def prompt_save(self, p, on=True):
        L = [str(x) for x in self.cfg.get('saved_prompts') or [] if str(x) != p]
        if on and p.strip(): L.insert(0, p.strip())
        self.cfg.set('saved_prompts', L[:60]); return L

    def gen_post(self, jid, idx=0, kind='upscale', src='電腦'):
        """結果再加工：upscale＝SeedVR2 放大 2 倍；interp＝FILM 補幀。第一次用會自動做流程、排下載模型（下載好才跑）. 回傳 (ids, 說明)."""
        wf, tpl, msg = self.POST[kind]
        if not self.gen_wf_path(wf).exists():
            try: self.gen_from_template(tpl, wf)
            except Exception as ex: raise comfy.ComfyError(f'還沒有「{wf}」流程（{ex}）')
        img = self.gen_reuse(jid, idx)
        try: self.dl_add([m['file'] for m in self.gen_models(wf) if not m['ok'] and m['known']])
        except Exception: pass
        return self.gen_add(wf, '', img, src=src), msg

    def _rtx_ok(self, C=None):
        """這台 ComfyUI 有沒有 NVIDIA RTX 的放大節點。有連線（C）就當場問（沒有的時候每次都重問：使用者可能剛裝好）；沒連線看上次記得的."""
        if C is not None and not self.comfy_info.get(self.RTX_NODE): self.info_fresh.discard(self.RTX_NODE)
        try: return bool(self._obj_info(C)(self.RTX_NODE))
        except Exception: return bool(self.comfy_info.get(self.RTX_NODE))

    def up_methods(self):
        """V0.4.86 ✨ 做完放大到 4K：這台有哪幾種放大。rtx＝有裝 NVIDIA RTX 節點（幾秒，不會改內容）；svr＝SeedVR2（官方範本，會補細節，慢）。
        給手機畫面用：不在這裡連 ComfyUI（不卡畫面），背景每分鐘問一次，回上次記得的."""
        if time.time() - getattr(self, '_upm_t', 0) > 60:
            self._upm_t = time.time()
            def chk():
                try:
                    st = self.comfy_status()
                    if not st['ok']: return
                    v = comfy.Comfy(st['url']).object_info(self.RTX_NODE)
                    if bool(v) != bool(self.comfy_info.get(self.RTX_NODE)) or self.RTX_NODE not in self.comfy_info: self.comfy_info[self.RTX_NODE] = v; self._info_dirty = True; self._info_save()
                    self.info_fresh.add(self.RTX_NODE)
                except Exception: pass
            threading.Thread(target=chk, name='UpChk', daemon=True).start()
        return {'rtx': bool(self.comfy_info.get(self.RTX_NODE)), 'svr': True, 'side': int(self.cfg.get('up4k_side') or self.UP_SIDE)}

    def gen_up4k(self, jid, idx=0, how='auto', side=0, src='電腦', lane=None, C=None, rtx=None):
        """V0.4.86 ✨ 放大到 4K：拿 #jid 的第 idx 張結果，排一個放大的工作（長邊放到 side，預設 3840；倍數送出前照圖的大小算）。
        how：'rtx'＝NVIDIA RTX（幾秒，不會改內容）；'svr'＝SeedVR2（會補細節，慢很多）；其他＝有裝 RTX 節點就用它，沒有就 SeedVR2。回傳 (ids, 用了哪一種)."""
        side = max(1024, min(8192, int(side or self.cfg.get('up4k_side') or self.UP_SIDE)))
        if how not in ('rtx', 'svr'):
            if rtx is None and C is None:
                st = self.comfy_status(); C = comfy.Comfy(st['url']) if st['ok'] else None
            how = 'rtx' if (self._rtx_ok(C) if rtx is None else rtx) else 'svr'
        if how == 'rtx':
            wf = self.RTX_UP
            if not self.gen_wf_path(wf).exists(): self.cfg.set('gen_preset9_done', False); self.gen_presets()
        else:
            wf = self.UPSCALE_WF
            if not self.gen_wf_path(wf).exists():
                try: self.gen_from_template(self.POST['upscale'][1], wf)
                except Exception as ex: raise comfy.ComfyError(f'還沒有「{wf}」流程（{ex}）')
            try: self.dl_add([m['file'] for m in self.gen_models(wf) if not m['ok'] and m['known']])
            except Exception: pass
        img = self.gen_reuse(jid, idx)
        if lane is None:
            r = self.db.one('SELECT lane FROM gen_jobs WHERE id=?', (int(jid),)); lane = (r['lane'] if r else '') or ''
        return self.gen_add(wf, '', img, src=src, chain={'kind': 'upfit', 'side': side, 'of': int(jid), 'i': int(idx or 0)}, lane=lane), how

    def _queue_up4k(self, jid, J, U, outs, C=None, hu=''):
        """V0.4.86 圖做好了 → 自動接著放大到 4K：每一張結果各排一個（影片不放；已經夠大的不放）。算哪台、同一批都跟著原本那個工作."""
        U = U if isinstance(U, dict) else {}; side = max(1024, min(8192, int(U.get('side') or self.cfg.get('up4k_side') or self.UP_SIDE))); ids = []; rtx = None
        if hu:                                                                # 這張是幫手那台算的
            if (J.get('lane') or '') not in ('', 'local'):                    # 指定給幫手的：放大也在那台做 → 看那台有沒有 NVIDIA RTX 的節點
                try: rtx = bool(C.object_info(self.RTX_NODE))
                except Exception: rtx = False
            C = None                                                          # 沒指定（自動借的）：放大的工作照一般規則分 → 看這台的
        r = self.db.one('SELECT batch, out_w, out_h FROM gen_jobs WHERE id=?', (jid,)); b0 = int((r['batch'] if r else 0) or 0) or jid
        if r and max(int(r['out_w'] or 0), int(r['out_h'] or 0)) >= side * 0.97:
            self.log.w(f'生圖：#{jid} 已經有 {r["out_w"]}×{r["out_h"]}，不用再放大'); return ids
        for i, o in enumerate(outs[:8]):
            if self.is_video_name(o): continue
            try:
                nid, how = self.gen_up4k(jid, i, str(U.get('how') or 'auto'), side, J.get('src') or '電腦', lane=J.get('lane') or '', C=C, rtx=rtx)
                ids += nid; self.log.w(f'生圖：#{jid} 做好了，接著放大到 4K #{nid[0]}（{"NVIDIA RTX" if how == "rtx" else "SeedVR2"}）')
            except Exception as ex: self.log.w(f'生圖：#{jid} 排 4K 放大失敗（原本的結果還在）：{ex}')
        if ids: self.db.x(f'UPDATE gen_jobs SET batch=? WHERE id IN ({",".join("?" * (len(ids) + 1))})', [b0, jid] + ids)
        return ids

    def _queue_hand(self, jid, J, c, outs):
        """V0.5.19 ✋ 圖做好了 → 接著修手腳：每張結果各排一個，原本那張留著。有勾放大到 4K 的，修完才放大."""
        h = c.get('hand') if isinstance(c.get('hand'), dict) else {}; wf = handfix.NAMES.get(h.get('m')) or handfix.NAMES['q25']; feat = [x for x in ('hand', 'foot') if x in (h.get('feat') or ['hand', 'foot'])] or ['hand', 'foot']; ids = []
        if not self.gen_wf_path(wf).exists(): [self.cfg.set(k, False) for k in ('gen_preset14_done', 'gen_preset15_done', 'gen_preset16_done')]; self.gen_presets()
        b0 = int(J.get('batch') or 0) or jid
        for i, o in enumerate(outs[:8]):
            if self.is_video_name(o): continue
            try:
                ids += self.gen_add(wf, '手和腳修真實', self.gen_reuse(jid, i), src=J.get('src') or '電腦', lane=J.get('lane') or '', chain={'kind': 'handfix', 'feat': feat, 'up': c.get('up') if isinstance(c.get('up'), dict) else None})
            except Exception as ex: self.log.w(f'生圖：#{jid} 排手腳修真實失敗（原本的結果還在）：{ex}')
        if ids: self.db.x(f'UPDATE gen_jobs SET batch=? WHERE id IN ({",".join("?" * (len(ids) + 1))})', [b0, jid] + ids); self.log.w(f'生圖：#{jid} 做好了，接著修手腳 #{ids[0]}（{wf}）')
        return ids

    def _hand_fit(self, prompt, pic, url, c, J, jid):
        """V0.5.19 找手腳的位置，把流程變成一塊一塊修。回傳新的流程（找不到手腳就原圖存出去）."""
        import posedet
        J['msg'] = '找手和腳的位置…'; r = posedet.detect(self, pic, url=url)
        if not r.get('ok') and not r.get('nobody'): raise comfy.ComfyError('手腳修真實要先找到手腳的位置：' + str(r.get('message') or '') + ('。到「兩張圖合併 → 擺姿勢 → 用照片裡的動作」按安裝，裝好再重跑這一張' if r.get('need') else ''))
        W, H = self.img_size(self.data / 'inputs' / pic); B, F = handfix.boxes(r, W, H, c.get('feat') or ('hand', 'foot')) if r.get('ok') else ([], [])
        nh, nf = sum(b[0] == 'hand' for b in B), sum(b[0] == 'foot' for b in B)
        J['hnote'] = '修了 ' + '、'.join(([f'{nh} 塊手'] if nh else []) + ([f'{nf} 塊腳'] if nf else [])) if B else '照片裡看不到手腳，這張沒有改'
        self.log.w(f'生圖：#{jid} 手腳修真實：{J["hnote"]}'); return handfix.build(prompt, W, H, B, F)

    def _up_fit(self, prompt, pic, side, get, jid):
        """V0.4.86 放大到 4K：照這張圖的大小算倍數（長邊放到 side），填進放大節點。NVIDIA RTX 的倍數範圍問 ComfyUI（一般 1～4）；SeedVR2 最多 4 倍。回傳倍數（沒有放大節點回 0）."""
        w, h = self.img_size(pic); L = max(1, w, h); k = 0; svr = any(v.get('class_type') == 'SeedVR2Conditioning' for v in prompt.values())
        for v in prompt.values():
            c = v.get('class_type'); ins = v.get('inputs') or {}
            if c == self.RTX_NODE:
                info = get(c) if get else None
                if get and not info: raise comfy.ComfyError(self.RTX_HELP)
                lo, hi = 1.0, 4.0
                try:
                    opts = ((((info or {}).get('input') or {}).get('required') or {}).get('resize_type') or [None, {}])[1].get('options') or []
                    sp = ((next(o for o in opts if o.get('key') == 'scale by multiplier').get('inputs') or {}).get('required') or {}).get('scale') or [None, {}]
                    lo, hi = float(sp[1].get('min', lo)), float(sp[1].get('max', hi))
                except Exception: pass
                k = round(max(lo, min(hi, side / L)), 2); ins['resize_type'] = 'scale by multiplier'; ins['resize_type.scale'] = k
                for x in ('resize_type.width', 'resize_type.height'): ins.pop(x, None)
            elif svr and c == 'ResizeImageMaskNode' and 'resize_type.multiplier' in ins and not comfy.is_link(ins['resize_type.multiplier']):
                k = round(max(1.0, min(4.0, side / L)), 2); ins['resize_type.multiplier'] = k
        if k: self.log.w(f'生圖：#{jid} 放大到 4K：{w}×{h} × {k} → 約 {int(w * k)}×{int(h * k)}')
        return k

    def cmp_stop(self, rid):
        """這次比較還沒跑的全部取消（做好的留著）."""
        n = 0
        for (jid,) in self.db.q("SELECT id FROM gen_jobs WHERE cmp=? AND state IN ('wait','run')", (int(rid),)):
            try: self.gen_cancel(jid); n += 1
            except Exception: pass
        self.log.w(f'🧪 比較 {rid}：停掉剩下的 {n} 個'); return n

    def cmp_del(self, rid):
        """刪掉一次比較：還在排隊的取消、結果放進回收桶（30 天內可以在歷史紀錄還原），清單拿掉."""
        rid = int(rid)
        for (jid,) in self.db.q("SELECT id FROM gen_jobs WHERE cmp=? AND state IN ('wait','run')", (rid,)):
            try: self.gen_cancel(jid)
            except Exception: pass
        time.sleep(0.3)
        ids = [r[0] for r in self.db.q('SELECT id FROM gen_jobs WHERE cmp=? AND deleted=0', (rid,))]
        n = self.gen_hist_act(ids, 'del') if ids else 0
        self.cfg.set('cmp_runs', [x for x in self.cfg.get('cmp_runs') or [] if int(x['id']) != rid]); self.log.w(f'🧪 刪掉比較 {rid}（{n} 筆進回收桶）'); return n

    def diag(self):
        """🩺 一頁看完：ComfyUI、顯示卡、記憶體、硬碟、金鑰、模型、下載、排隊；每項 ok／warn／bad＋怎麼辦."""
        L = []
        def add(st, title, val, tip=''): L.append({'st': st, 'title': title, 'val': val, 'tip': tip})
        c = self.comfy_status(True); S = {}
        if c['ok']:
            try: S = comfy.Comfy(c['url']).stats() or {}
            except Exception: S = {}
            add('ok', 'ComfyUI', f'已連上 {c["url"]} · {c.get("ver") or ""}')
        else: add('bad', 'ComfyUI', '連不到', '電腦上打開 ComfyUI（Comfy Desktop）；工作會先排隊，開了就自動跑')
        sy = S.get('system') or {}; dv = (S.get('devices') or [{}])[0]
        if dv:
            vt, vf = dv.get('vram_total') or 0, dv.get('vram_free') or 0
            add('ok' if vt >= 11e9 else 'warn', '顯示卡', f'{dv.get("name", "")} · VRAM {fmt_b(vt)}（剩 {fmt_b(vf)}）', '' if vt >= 11e9 else '顯示卡記憶體小：用 Qwen 2.1 Turbo（7B，比較塞得下）')
        if sy.get('ram_total'):
            rt = sy['ram_total']; add('ok' if rt >= 30e9 else 'warn', '電腦記憶體', f'{fmt_b(rt)}（剩 {fmt_b(sy.get("ram_free") or 0)}）', '' if rt >= 30e9 else '記憶體 32GB 以下：大模型（GROK、H3）要靠虛擬記憶體，設大一點（例如 64GB）')
        if sy.get('argv'):
            lv, msg = self.launch_advice(sy['argv'], (dv or {}).get('vram_total') or 0)
            add(lv, 'ComfyUI 啟動參數', ' '.join(x for x in sy['argv'] if x.startswith('--')) or '（沒有）', msg)
        if c['ok']:                                                          # V0.1.95 GROK 再快的路：Nunchaku 4-bit（要自己裝自訂節點，App 不會動你的 ComfyUI）
            nk = []
            for cl in ('NunchakuQwenImageDiTLoader', 'NunchakuFluxDiTLoader'):
                try:
                    if comfy.Comfy(c['url']).object_info(cl): nk.append(cl)
                except Exception: pass
            oi = True
            if nk: add('ok', 'Nunchaku（4-bit 加速）', '已裝' + ('（有 Qwen 改圖用的節點）' if 'NunchakuQwenImageDiTLoader' in nk else '（但沒有 Qwen 用的節點：更新 ComfyUI-nunchaku）'), 'GROK 可以換 nunchaku_qwen_image_edit_2511_balance_int4（RTX 30 系列用 int4）；要做成流程跟 AI 說')
            elif oi: add('ok', 'Nunchaku（4-bit 加速）', '沒裝', 'GROK（20GB）塞不進 12GB 才慢；裝 ComfyUI-nunchaku 自訂節點＋下載 balance_int4 模型（約 12GB）有機會讓 GROK 快很多（網路上在高階顯卡測是好幾倍，3060 要試了才知道）。要裝的話照「使用說明 → GROK 再快一點」，或叫 AI 幫你')
        try:                                                                 # V0.2.15 App 自己的資料夾多大（結果圖、上傳的照片、縮圖）
            def dsz(p): return sum(f.stat().st_size for f in p.rglob('*') if f.is_file()) if p.is_dir() else 0
            o, i, t = dsz(self.data / 'outputs'), dsz(self.data / 'inputs'), dsz(self.data / 'thumbs')
            add('ok', 'App 用掉的空間', f'結果 {fmt_b(o)} · 照片 {fmt_b(i)} · 縮圖 {fmt_b(t)}', '' if o < 30e9 else '結果圖很多了：歷史紀錄「🧹 只留有打星的」或選取後刪除')
        except Exception: pass
        df = self.disk_free()
        if df: add('ok' if df['free'] > 50e9 else 'warn' if df['free'] > 15e9 else 'bad', '模型硬碟', f'剩 {fmt_b(df["free"])}（{df["path"]}）', '' if df['free'] > 50e9 else '空間不多：設定 →「🧩 模型檔」刪掉沒用到的')
        if self.cfg.get('hf_token'): add('ok', 'Hugging Face 金鑰', '已設定')   # V0.3.17 沒設定就不顯示（現在用不到）
        try:
            R = [r for r in self.cmp_rows() if not r.get('var')]; ready = [r for r in R if r['ready'] and not r['miss']]
            mb = {m['file']: m['size'] or 0 for r in R for m in r['miss'] if not m['state']}
            add('ok' if len(ready) == len(R) else 'warn', '比較清單的模型', f'{len(ready)}／{len(R)} 個流程模型齊了' + (f'，還缺 {len(mb)} 個檔（約 {fmt_b(sum(mb.values()))}）' if mb else ''), '' if not mb else '到「🧪 比較」勾想用的，按「⬇ 下載勾選流程缺的模型」')
        except Exception as ex: add('warn', '比較清單的模型', f'讀不到：{ex}')
        try:                                                                 # V0.3.17 四個模式能不能用
            names = {w['name']: w for w in self.gen_workflows()}
            for title, cands in (('🎨 改一張圖', ('GROK 改圖（INT8 快）', 'Qwen 2.1 Turbo 改圖')), ('🧩 兩張圖合併', ('兩張圖合併（Qwen 2.1 省顯存）', '兩張圖合併（INT8 快）', '兩張圖合併（Qwen 快）', '三張圖合併（人物＋衣服＋場景）')),
                                 ('🎬 照片變影片', ('H3 照片動起來', 'H3 照片動起來（臉穩定）')), ('🎞 首尾幀影片', ('H3 首尾幀生影片',))):
                have = [n for n in cands if n in names and not names[n].get('err')]
                if not have: add('warn', title, '流程還沒做好', 'ComfyUI 開著時會自動從官方範本做；也可以在生圖頁點那個模式，會問要不要現在做'); continue
                miss = sorted({m['file'] for n in have for m in self.gen_models(n) if not m['ok']})
                add('ok' if not miss else 'warn', title, f'{len(have)} 個流程可以用' + (f'，缺 {len(miss)} 個模型' if miss else ''), ('缺：' + '、'.join(miss[:3]) + '（生圖頁選那個流程，按「⬇ 下載缺的模型」）') if miss else '')
        except Exception as ex: add('warn', '四個模式', f'讀不到：{ex}')
        bad = [d for d in self.dl.values() if d['state'] == 'fail']; run = [d for d in self.dl.values() if d['state'] in ('wait', 'run')]
        if run: add('ok', '下載中', f'{len(run)} 個：' + '、'.join(d['file'] for d in run[:3]))
        for d in bad[:5]: add('bad', '下載失敗', f'{d["file"]}：{d.get("msg", "")}', '金鑰／網路問題補好後，到比較頁或生圖頁再按一次下載（會接著下載）')
        q = len(self.gen_q) + len(self.gen_active)
        if q: add('ok', '排隊', f'{q} 個工作（含正在跑的）')
        nf = int((self.db.one("SELECT COUNT(*) FROM gen_jobs WHERE state='fail' AND t>?", (time.time() - 86400,)) or [0])[0] or 0)
        if nf: add('warn', '最近 24 小時失敗', f'{nf} 張', '歷史紀錄篩「✖ 失敗」看原因；比較頁可以「↻ 失敗的重跑」')
        return L

    def cmp_vote(self, jid, v):
        v = max(0, min(5, int(v or 0))); self.db.x('UPDATE gen_jobs SET vote=? WHERE id=?', (v, int(jid))); return v

    def gen_file(self, rel):
        """'outputs/…' 或 'inputs/…' → 實際路徑（不能跑出這兩個資料夾）."""
        rel = str(rel or '').replace('\\', '/')
        top = rel.split('/')[0]
        if top not in ('outputs', 'inputs', 'trash', 'people', 'shared', 'shared_trash') or '..' in rel.split('/'): return None
        p = (self.data / rel).resolve(); base = (self.data / top).resolve()
        if base not in p.parents or not p.is_file(): return None
        return p

    # ---- 工作
    def gen_add(self, wf, prompt, img='', neg='', n=1, src='電腦', seed=-1, params=None, imgs=None, mask='', ref='', chain=None, cue='', lane=''):
        """img＝一張照片；imgs＝好幾張（照順序給圖一、圖二…）."""
        imgs = [x for x in (imgs or [img]) if x]; img = imgs[0] if imgs else ''
        n = max(1, min(20, int(n or 1))); wf = str(wf or self.cfg.get('gen_wf') or '')
        W = next((x for x in self.gen_workflows() if x['name'] == wf), None)
        if W is None: raise comfy.ComfyError(f'找不到流程「{wf}」')
        if W.get('err'): raise comfy.ComfyError(f'流程「{wf}」不能用：{W["err"]}')
        need = int(W.get('n_img') or (1 if W.get('need_img') else 0))
        if need and len(imgs) < need: raise comfy.ComfyError('這個流程要先選一張照片' if need == 1 else f'這個流程要 {need} 張照片：' + '、'.join(W.get('slots') or []))
        imgs = imgs[:need] if need else []; img = imgs[0] if imgs else ''
        for x in imgs:
            if '..' in str(x) or re.search(r'[/\\]', str(x)) or not (self.data / 'inputs' / x).is_file(): raise comfy.ComfyError('照片不見了，請重新選一次')
        defs = self.gen_params(wf); eff, sd = comfy.cast_params(defs, params)
        if sd < 0 and seed is not None and int(seed) >= 0: sd = int(seed)
        mods = [it['id'] for g in defs if g['g'] == '模型／LoRA' for it in g['items']]
        ekey = self._hash([wf, eff]); mkey = self._hash([wf, {k: eff.get(k) for k in mods}])
        iw, ih = comfy.img_size((self.data / 'inputs' / img).read_bytes()[:300000]) if img else (0, 0)
        ids = []
        for i in range(n):
            with self.db.lock:
                c = self.db.con.execute('INSERT INTO gen_jobs(t,src,wf,prompt,neg,img,imgs,seed,state,params,ekey,mkey,in_w,in_h) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                                        (time.time(), src, wf, str(prompt or ''), str(neg or ''), img or '', json.dumps(imgs), (sd + i) if sd >= 0 else -1, 'wait',
                                         json.dumps(eff, ensure_ascii=False), ekey, mkey, iw, ih))
                self.db.con.commit(); ids.append(int(c.lastrowid))
        def _safe(n): return bool(n) and re.fullmatch(r'[^/\\]+', str(n)) is not None and '..' not in str(n)   # 只收 inputs 裡的檔名
        mask = mask if _safe(mask) else ''; ref = ref if _safe(ref) else ''
        if mask and img and (self.data / 'inputs' / str(mask)).is_file() and not self.is_video_name(img):
            self.db.x(f'UPDATE gen_jobs SET mask=?, cue=? WHERE id IN ({",".join("?" * len(ids))})', [str(mask), cue if cue in ('gray', 'red') else ''] + ids)
        if isinstance(chain, dict) and chain.get('kind'):                   # V0.4.56 整個存下來（之前只留 6 個欄位：產品介紹的台詞／語言、變形、實拍影片＋產品的設定都被丟掉，後面那段不會接著做）
            self.db.x(f'UPDATE gen_jobs SET chain=? WHERE id IN ({",".join("?" * len(ids))})', [json.dumps(chain, ensure_ascii=False)[:200000]] + ids)
        if ref and (self.data / 'inputs' / str(ref)).is_file() and not self.is_video_name(ref):
            self.db.x(f'UPDATE gen_jobs SET ref=? WHERE id IN ({",".join("?" * len(ids))})', [str(ref)] + ids)
        lane = self.norm_lane(lane)                                          # V0.4.76 指定算哪台：''自動／'local'這台／幫手網址
        if lane: self.db.x(f'UPDATE gen_jobs SET lane=? WHERE id IN ({",".join("?" * len(ids))})', [lane] + ids)
        with self.lock: self.gen_q.extend(ids)
        self.cfg.set('gen_wf', wf); self.log.w(f'生圖：{src}排了 {n} 張（{wf}；{self.param_brief(eff)}）：{str(prompt)[:80]}'); return ids

    BATCH = 500                                                              # 一次送很多：幾張收成一組

    def gen_set_batch(self, ids):
        """同一次送出、超過一個工作 → 標成同一批（用最小的編號當批號）."""
        ids = sorted({int(x) for x in ids or []})
        if len(ids) < 2: return 0
        self.db.x(f'UPDATE gen_jobs SET batch=? WHERE id IN ({",".join("?" * len(ids))})', [ids[0]] + ids); return ids[0]

    def gen_batch_rows(self, b):
        return [self._row(r) for r in self.db.q('SELECT * FROM gen_jobs WHERE batch=? AND deleted=0 ORDER BY id', (int(b),))]

    def gen_cancel(self, jid):
        jid = int(jid)
        with self.lock:
            if jid in self.gen_q:
                self.gen_q.remove(jid); self.db.x("UPDATE gen_jobs SET state='stop', msg='已取消' WHERE id=?", (jid,)); self.log.w(f'生圖：#{jid} 取消（還沒開始）'); return True
        J = self.gen_active.get(jid)
        if J: J['cancel'] = True; self.log.w(f'生圖：#{jid} 取消（中斷 ComfyUI）'); return True
        return False

    def comfy_exe(self):
        """ComfyUI 的程式在哪（設定 comfy_exe；沒設就找常見安裝位置）.
        V0.3.73 加「Comfy Desktop\\Comfy Desktop.exe」（新版 Comfy Desktop 的名字），再找 Programs 底下名字有 comfy 的資料夾."""
        c = str(self.cfg.get('comfy_exe') or '').strip().strip('"')
        if c and os.path.isfile(c): return c
        if getattr(self, '_cexe', None) and os.path.isfile(self._cexe): return self._cexe
        la = os.environ.get('LOCALAPPDATA', ''); L = []
        if la:
            pg = os.path.join(la, 'Programs')
            L += [os.path.join(pg, 'Comfy Desktop', 'Comfy Desktop.exe'), os.path.join(pg, '@comfyorgcomfyui-electron', 'ComfyUI.exe'), os.path.join(pg, 'ComfyUI', 'ComfyUI.exe')]
            try:
                for d in sorted(os.listdir(pg)):
                    if 'comfy' not in d.lower(): continue
                    for f in sorted(os.listdir(os.path.join(pg, d))):
                        if f.lower().endswith('.exe') and 'comfy' in f.lower() and 'uninst' not in f.lower(): L.append(os.path.join(pg, d, f))
            except Exception: pass
        for x in L:
            if os.path.isfile(x): self._cexe = x; return x
        return ''

    def _comfy_open(self, exe):
        """像在桌面上點兩下那樣打開（Windows 用 os.startfile；.bat 也可以），不行再用 cmd start."""
        if os.name == 'nt':
            if self.cfg.get('comfy_min') is not False and exe.lower().endswith('.exe'): self._minimize_later(os.path.basename(exe))
            try: os.startfile(exe); return
            except Exception as ex: self.log.w(f'生圖：直接打開失敗（{ex}），改用 cmd start')
            subprocess.Popen(['cmd', '/c', 'start', '', exe], cwd=os.path.dirname(exe), creationflags=0x08000000); return
        subprocess.Popen([exe], cwd=os.path.dirname(exe), close_fds=True)

    def _minimize_later(self, image, secs=300):
        """V0.3.93 ComfyRemote 幫忙打開的 Comfy Desktop：視窗一出來就縮到工作列（不擋在桌面上）。5 分鐘內新冒出來的視窗（例如 ComfyUI 本身的視窗）也縮；之後你自己點開的不管."""
        def go():
            try:
                import ctypes, ctypes.wintypes as W
                u = ctypes.windll.user32; k = ctypes.windll.kernel32; done = set(); t_end = time.time() + secs
                def pids():
                    try: return procs.by_name({image, 'Comfy Desktop.exe', 'ComfyUI.exe'})   # 會跳兩個視窗：Comfy Desktop 首頁＋ComfyUI 本身，兩個都縮
                    except Exception: return set()
                CB = ctypes.WINFUNCTYPE(ctypes.c_bool, W.HWND, W.LPARAM)
                while time.time() < t_end:
                    P = pids(); hit = []
                    if P:
                        def each(h, _l):
                            pid = W.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
                            if pid.value in P and u.IsWindowVisible(h) and not u.IsIconic(h) and u.GetWindow(h, 4) == 0 and u.GetWindowTextLengthW(h) > 0: hit.append(h)   # 4＝GW_OWNER：只管主視窗
                            return True
                        u.EnumWindows(CB(each), 0)
                    for h in hit:
                        u.ShowWindow(h, 7)                                     # SW_SHOWMINNOACTIVE：縮到工作列、不搶焦點
                        if h not in done: done.add(h); self.log.w('生圖：Comfy Desktop 的視窗縮到工作列了')
                    time.sleep(1.5)
            except Exception as ex: self.log.w(f'生圖：縮小 Comfy Desktop 視窗失敗（不影響）：{ex}')
        threading.Thread(target=go, name='ComfyMin', daemon=True).start()

    def comfy_can(self): return bool(self.comfy_exe() or self._comfy_cmd())

    def _comfy_cmd(self):
        """V0.3.74 學到的 ComfyUI 啟動指令（{'cmd','cwd'}）：有就直接開 ComfyUI 本體，不經過 Comfy Desktop 首頁."""
        c = self.cfg.get('comfy_cmd') or {}
        if self.cfg.get('comfy_direct') is False or not isinstance(c, dict) or 'main.py' not in str(c.get('cmd', '')): return None
        return c

    def _ps_proc(self, pid): return procs.info(pid)

    def _comfy_learn(self):
        """V0.3.74 ComfyUI 開著時，記下它是怎麼啟動的（佔著連接埠的 python 的完整指令；venv 的話用外層那個），下次直接用這個指令開，不用再點「打開 ComfyUI」."""
        if os.name != 'nt': return
        try:
            port = urllib.parse.urlsplit(self.comfy_st.get('url') or '').port
            if not port: return
            pid = next(iter(self._port_pids(port)), 0)
            if not pid: return
            P = self._ps_proc(pid); cl = str(P.get('CommandLine') or '')
            if 'main.py' not in cl: return
            par = self._ps_proc(P.get('ParentProcessId') or 0) if P.get('ParentProcessId') else {}
            pcl = str(par.get('CommandLine') or '')
            if 'main.py' in pcl and 'python' in str(par.get('ExecutablePath') or '').lower(): cl = pcl   # venv 的 python.exe 會再開一個真正的 python：用外層的（才有套件）
            m = re.search(r'"([^"]*main\.py)"', cl) or re.search(r'(\S*main\.py)', cl); cwd = os.path.dirname(m.group(1)) if m and os.path.isabs(m.group(1)) else ''
            new = {'cmd': cl, 'cwd': cwd, 't': int(time.time())}
            old = self.cfg.get('comfy_cmd') or {}
            if not isinstance(old, dict) or old.get('cmd') != cl:
                self.cfg.set('comfy_cmd', new); self.log.w(f'生圖：學到 ComfyUI 的啟動指令（下次自己直接開，不用點「打開 ComfyUI」）：{cl[:200]}')
        except Exception as ex: self.log.w(f'生圖：記 ComfyUI 啟動指令失敗（不影響）：{ex}')

    def _comfy_run(self, c):
        """用學到的指令直接啟動 ComfyUI（開一個縮小的黑視窗，看得到它的訊息；關掉那個視窗就是關 ComfyUI）."""
        si = None
        if os.name == 'nt':
            si = subprocess.STARTUPINFO(); si.dwFlags |= 1; si.wShowWindow = 7                    # SW_SHOWMINNOACTIVE
        subprocess.Popen(c['cmd'], cwd=c.get('cwd') or None, startupinfo=si, close_fds=True, creationflags=(0x00000010 | 0x00000200) if os.name == 'nt' else 0, shell=os.name != 'nt')

    def comfy_launch(self, why='手機'):
        """打開 ComfyUI。5 分鐘內開過就不再開（它可能正在啟動）."""
        exe = self.comfy_exe(); cmd = self._comfy_cmd()
        if not exe and not cmd: return {'ok': False, 'message': '找不到 ComfyUI 的程式：到「設定 → ComfyUI → ComfyUI 程式位置」填 Comfy Desktop.exe（或免安裝版的 run_nvidia_gpu.bat）的完整路徑'}
        if time.time() - getattr(self, '_comfy_launch_t', 0) < 300: return {'ok': False, 'message': '5 分鐘內已經叫它開過了，ComfyUI 可能還在啟動，等一下'}
        if cmd:
            try:
                self._comfy_launch_t = time.time(); self._comfy_run(cmd)
                self.log.w(f'生圖：直接啟動 ComfyUI（{why}）：{cmd["cmd"][:200]}')
                return {'ok': True, 'message': '🚀 直接啟動 ComfyUI 了（不用再點「打開 ComfyUI」；大約 1～2 分鐘，好了會自動接著做）'}
            except Exception as ex: self.log.w(f'生圖：直接啟動失敗（{ex}），改開 Comfy Desktop')
            if not exe: return {'ok': False, 'message': '直接啟動 ComfyUI 失敗，也找不到 Comfy Desktop'}
        try:
            self._comfy_launch_t = time.time(); self._comfy_open(exe)
            self.log.w(f'生圖：打開 ComfyUI（{why}）：{exe}' + ('' if cmd else '（還沒學到直接啟動的指令：新版 Comfy Desktop 可能要再點一次「打開 ComfyUI」；ComfyUI 開著時這邊會自動學）'))
            return {'ok': True, 'message': '🚀 叫 ComfyUI 打開了（啟動大約 1～2 分鐘，好了會自動接著做）' + ('' if cmd else '。如果停在 Comfy 首頁，請點右上角「打開 ComfyUI」一次，之後這邊就會自己直接啟動')}
        except Exception as ex: return {'ok': False, 'message': f'打不開 ComfyUI：{ex}'}

    def _comfy_autofix(self):
        """V0.3.73 連不到 ComfyUI 不空等：等 1 分鐘 → 程式沒在跑就打開、還開著（卡住）就重開；
        之後給它 5 分鐘啟動，還連不到再試一次，再來每 10 分鐘試一次."""
        if self.cfg.get('comfy_autostart') is False or not self.comfy_can() or getattr(self, '_comfy_rs_busy', False): return
        now = time.time(); w0 = getattr(self, 'gen_wait_t', now)
        if getattr(self, '_fix_w', None) != w0: self._fix_w, self._fix_n, self._fix_t = w0, 0, 0
        if now - w0 < 90 or (self._fix_n and now - self._fix_t < (300 if self._fix_n == 1 else 600)): return
        self._fix_n += 1; self._fix_t = now; m = max(1, round((now - w0) / 60))
        if self._comfy_pids(): self.comfy_restart(f'連不到 {m} 分鐘、程式還開著（多半卡住）')
        else: self._comfy_launch_t = 0; self.comfy_launch(f'連不到 {m} 分鐘，自動打開')

    def _port_pids(self, port):
        """Windows：哪些程式在聽這個連接埠."""
        try:
            return procs.listen_pids(port)
        except Exception as ex: self.log.w(f'生圖：查連接埠 {port} 失敗：{ex}'); return set()

    def _comfy_pids(self):
        """V0.3.72 ComfyUI 的程式：佔著 ComfyUI 連接埠的那個（python）＋Comfy Desktop 本體（ComfyUI.exe）."""
        if os.name != 'nt': return []
        P = set()
        try: port = urllib.parse.urlsplit(self.comfy_st.get('url') or self.cfg.get('comfy_url') or 'http://127.0.0.1:8000').port or 8000
        except Exception: port = 8000
        P.update(self._port_pids(port))
        exe = os.path.basename(self.comfy_exe() or 'ComfyUI.exe')
        if exe.lower().endswith('.exe'):
            try: P |= procs.by_name({exe})
            except Exception: pass
        P.discard(os.getpid()); P.discard(0)
        return sorted(P)

    def comfy_restart(self, why='手機'):
        """V0.3.72 🔄 重開 ComfyUI：關掉（連子程式一起）→ 等它真的關了 → 再打開。正在做的工作會自動放回排隊，ComfyUI 好了接著做.
        只重開，不更新（要更新等你在電腦前自己決定）。"""
        if getattr(self, '_comfy_rs_busy', False): return {'ok': False, 'message': '正在重開 ComfyUI 了，等一下'}
        exe = self.comfy_can()
        if not exe: return {'ok': False, 'message': '找不到 ComfyUI 的程式：先到「設定 → 生圖」填 ComfyUI 的位置（Comfy Desktop 的 ComfyUI.exe，或免安裝版的 run_nvidia_gpu.bat），重開後才打得開'}
        self._comfy_rs_busy = True
        def go():
            try:
                P = self._comfy_pids(); self.log.w(f'生圖：🔄 重開 ComfyUI（{why}）：關掉 {P or "（沒找到在跑的）"}')
                for pid in P:
                    try: subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'], capture_output=True, timeout=20, creationflags=0x08000000)
                    except Exception: pass
                for _ in range(30):                                              # 等它關乾淨（最多 30 秒）
                    if not self._comfy_pids(): break
                    time.sleep(1)
                time.sleep(3); self.comfy_st.update(t=0, url='', stats=None, err='重開中', bad=2, ok_t=0); self._comfy_launch_t = 0
                r = self.comfy_launch(why + '：重開'); self._comfy_rs_t = time.time()
                if not r.get('ok'): self.log.w('生圖：重開 ComfyUI：' + r.get('message', ''))
            except Exception: self.log.err('重開 ComfyUI')
            finally: self._comfy_rs_busy = False
        threading.Thread(target=go, name='ComfyRestart', daemon=True).start()
        return {'ok': True, 'message': '🔄 重開 ComfyUI 中：先關掉、再打開（大約 1～2 分鐘）。正在做的會放回排隊，好了自動接著做'}

    def _comfy_daily(self):
        """V0.3.72 每 comfy_restart_h 小時（預設 24）趁空檔重開一次 ComfyUI：這邊沒排隊、沒在做、閒了 10 分鐘以上才動."""
        h = float(self.cfg.get('comfy_restart_h') or 0)
        if h <= 0 or self.gen_q or self.gen_active or not self.comfy_can(): return
        S = self.comfy_st; now = time.time()
        if not S.get('url'): return
        up = S.setdefault('up_t', now)
        if now - up < h * 3600 or now - getattr(self, '_gen_idle_t', now) < 600: return
        if now - getattr(self, '_comfy_rs_t', 0) < h * 3600: S['up_t'] = getattr(self, '_comfy_rs_t', now); return
        try:
            q = comfy.Comfy(S['url']).queue()
            if q.get('queue_running') or q.get('queue_pending'): return       # ComfyUI 自己還有工作（別的地方送的）→ 不動
        except Exception: return
        S['up_t'] = now; self.comfy_restart(f'每 {h:g} 小時趁空檔重開')

    def gen_cancel_many(self, batch=0, run=False):
        """V0.3.39 ⏹ 批量取消：batch＝只取消這一批（同一次送出的），0＝全部；run＝連正在跑的也中斷。一次改完（幾百個也很快）."""
        b = int(batch or 0); n = 0
        with self.lock:
            Q = list(self.gen_q)
            if b:
                bs = {r[0] for r in self.db.q(f'SELECT id FROM gen_jobs WHERE batch=? OR id=?', (b, b))}
                Q = [j for j in Q if j in bs]
            for j in Q: self.gen_q.remove(j)
            for i in range(0, len(Q), 500):
                part = Q[i:i + 500]; self.db.x(f"UPDATE gen_jobs SET state='stop', msg='已取消（批量）' WHERE id IN ({','.join('?' * len(part))})", part)
            n = len(Q)
        k = 0
        if run:
            for jid, J in list(self.gen_active.items()):
                if not b or int(J.get('batch') or 0) == b or jid == b: J['cancel'] = True; k += 1
        if n or k: self.log.w(f'生圖：批量取消 {n} 個排隊' + (f'、中斷 {k} 個正在跑' if k else '') + (f'（第 #{b} 批）' if b else '（全部）'))
        return {'ok': True, 'n': n, 'run': k, 'message': f'⏹ 取消了 {n} 個排隊' + (f'，正在跑的 {k} 個也中斷' if k else '')}

    def gen_qsum(self):
        """排隊總數、每一批還有幾個在排（手機的「取消這一批」用）."""
        with self.lock: Q = list(self.gen_q)
        if not Q and not self.gen_active: return {'n': 0, 'b': {}, 'p': 0, 'u': 0, 'sec': 0}
        B = {}; UP = self._up_wfs(); BB = {}; p = u = 0
        for i in range(0, len(Q), 500):
            part = Q[i:i + 500]
            for jid, bt, wf in self.db.q(f"SELECT id, batch, wf FROM gen_jobs WHERE id IN ({','.join('?' * len(part))})", part):
                k = str(int(bt or 0) or jid); B[k] = B.get(k, 0) + 1
                if wf in UP and bt: u += 1                                      # V0.5.01 「做完放大到 4K」是同一張照片的第二步，不另外算一張
                else: p += 1; BB[k] = BB.get(k, 0) + 1
        return {'n': len(Q), 'b': B, 'p': p, 'u': u, 'bp': BB, 'sec': self._q_sec(Q)}

    def _up_wfs(self): return {self.RTX_UP, self.UPSCALE_WF}

    def _q_sec(self, Q):
        """V0.5.01 全部做完大概還要幾秒：正在算的剩多少＋排隊的每一個（以前只算畫面上那 20 個）；有勾「做完放大到 4K」的加上放大。同樣設定的只估一次."""
        now = time.time(); c = self.__dict__.setdefault('_qsec', {'t': 0, 's': 0})
        if now - c['t'] < 2: return c['s']
        ids = list(self.gen_active) + list(Q); K = {}; s = 0.0
        def est(wf, ek, mk, P, w, h):
            k = (wf, ek, P, w, h)
            if k not in K:
                try: K[k] = float((self.gen_estimate(wf, ek, mk, json.loads(P or '{}'), w, h) or {}).get('sec') or 0)
                except Exception: K[k] = 0
            return K[k]
        for i in range(0, len(ids), 500):
            part = ids[i:i + 500]
            for r in self.db.q(f"SELECT id, wf, ekey, mkey, params, in_w, in_h, chain FROM gen_jobs WHERE id IN ({','.join('?' * len(part))})", part):
                e = est(r['wf'], r['ekey'], r['mkey'], r['params'], r['in_w'] or 0, r['in_h'] or 0) or (300 if '影片' in (r['wf'] or '') else 30); J = self.gen_active.get(r['id'])
                if J and J.get('t_start'): e = max(2.0, e - (now - J['t_start']))
                s += e
                if '"up"' in (r['chain'] or '') and '"upfit"' not in (r['chain'] or ''): s += est(self.RTX_UP, '', '', '{}', 0, 0) or 5
        n = max(1, len({J.get('helper') or '' for J in self.gen_active.values()}))   # 兩台一起算：除以現在在算的台數
        c.update(t=now, s=round(s / n)); return c['s']

    @staticmethod
    def launch_advice(argv, vram=0):
        """V0.1.83 ⚡ 加速檢查：看 ComfyUI 啟動參數有沒有拖慢的設定 → (ok/warn, 建議).
        3060 12GB：--lowvram／--novram／--reserve-vram 太大都會逼模型一直搬進搬出（Qwen 2.1 Turbo 7B 本來整顆放得下）；--cpu 根本沒用顯卡。"""
        A = [str(x) for x in argv or []]; tips = []; bad = False
        def val(k):
            for i, x in enumerate(A):
                if x == k and i + 1 < len(A): return A[i + 1]
                if x.startswith(k + '='): return x.split('=', 1)[1]
            return None
        if '--cpu' in A: bad = True; tips.append('有 --cpu：完全沒用顯示卡，會慢幾十倍，拿掉')
        for k in ('--novram', '--lowvram'):
            if k in A: bad = True; tips.append(f'有 {k}：會逼模型放在記憶體、每一步搬進顯卡，Qwen 2.1 Turbo 會變慢很多；12GB 顯卡拿掉讓 ComfyUI 自己判斷')
        rv = val('--reserve-vram')
        try:
            if rv is not None and float(rv) > 2: bad = True; tips.append(f'--reserve-vram {rv}：保留太多顯示卡記憶體給別人用，模型放不下就變慢；建議 1 以下或拿掉')
        except ValueError: pass
        if '--disable-smart-memory' in A: tips.append('有 --disable-smart-memory：每次都重新載入模型，連續做很多張時比較慢')
        if not any(x in A for x in ('--use-sage-attention', '--use-flash-attention')):
            tips.append('可以試：Python 環境裝 sageattention 後加 --use-sage-attention（網路實測 Qwen 改圖快 10～14%；如果出現全黑的圖就拿掉）')
        if not any(x.startswith('--preview-method') for x in A): tips.append('想在手機看到算到一半的即時預覽：加 --preview-method auto（不影響速度太多）')
        if bad: tips.append('改的地方：Comfy Desktop 左下 ⚙ 設定 → Server-Config（伺服器設定），改完重開 ComfyUI')
        return ('warn' if bad else 'ok'), '；'.join(tips)

    def gen_rerun(self, jid, src='電腦', wf=None, params=None, same_seed=False, n=1, lane=''):
        """再跑一次；wf＝換另一個流程跑（V0.1.81「🏆 用 GROK 精修」：同一張照片、同一句提示詞），params 用那個流程自己的設定."""
        r = self.db.one('SELECT * FROM gen_jobs WHERE id=?', (int(jid),))
        if not r: raise comfy.ComfyError('找不到這個工作')
        try: P = json.loads(r['params'] or '{}')
        except Exception: P = {}
        try: I = json.loads(r['imgs'] or '[]')
        except Exception: I = []
        if wf and wf != r['wf']: P = dict(params or {})
        seed = r['seed'] if same_seed and 'seed' in r.keys() and r['seed'] is not None else -1
        return self.gen_add(wf or r['wf'], r['prompt'], r['img'], r['neg'], max(1, min(8, int(n or 1))), src, seed=seed, params=P, imgs=I or None, mask=(r['mask'] if 'mask' in r.keys() else '') or '', cue=(r['cue'] if 'cue' in r.keys() else '') or '', ref=(r['ref'] if 'ref' in r.keys() else '') or '', lane=lane)

    def gen_reuse(self, jid, idx=0):
        """拿結果當新的照片（再改一次）→ 回傳 inputs 裡的檔名."""
        r = self.db.one('SELECT outs FROM gen_jobs WHERE id=?', (int(jid),)); outs = json.loads(r['outs'] or '[]') if r else []
        if not outs: raise comfy.ComfyError('這個工作沒有結果圖')
        p = self.gen_file(outs[max(0, min(len(outs) - 1, int(idx or 0)))])
        if p is None: raise comfy.ComfyError('結果檔不見了')
        return self.gen_save_input(p.read_bytes(), f'#{jid} 的結果')

    def gen_thumb(self, p, w=480):
        """V0.1.96 縮圖：手機上清單只要小圖（原圖 1～3MB，縮圖 30～60KB），第一次做好存在 Data\\thumbs，之後直接給.
        用 PySide6 的 QImage（電腦版本來就有）；做不出來（沒有 Qt、壞圖）回 None＝給原圖."""
        try:
            w = max(96, min(1024, int(w))); st = p.stat()
            if self.is_video_name(p.name) or st.st_size < 150_000: return None
            t = self.data / 'thumbs' / (hashlib.sha1(f'{p}|{st.st_mtime_ns}|{w}'.encode()).hexdigest()[:20] + '.jpg')
            if t.is_file(): return t
            from PySide6.QtGui import QImage
            from PySide6.QtCore import Qt
            im = QImage(str(p))
            if im.isNull() or max(im.width(), im.height()) <= w: return None
            im = im.scaledToWidth(w, Qt.SmoothTransformation) if im.width() >= im.height() else im.scaledToHeight(w, Qt.SmoothTransformation)
            t.parent.mkdir(parents=True, exist_ok=True); tmp = t.with_suffix('.tmp')
            if not im.save(str(tmp), 'JPG', 82): return None
            os.replace(str(tmp), str(t)); return t
        except Exception: return None

    def gen_top(self, jid):
        """V0.3.05 ⏫ 排隊中的工作移到最前面（下一個就做它）."""
        jid = int(jid)
        with self.lock:
            if jid not in self.gen_q: return False
            self.gen_q.remove(jid); self.gen_q.appendleft(jid)
        self._pick_wf = None; self._jump = 0; return True

    def gen_preview(self, jid):
        """V0.2.86 正在跑的工作最新的預覽圖 bytes（沒有就 None）."""
        J = self.gen_active.get(int(jid)); pv = (J or {}).get('_pv')
        return pv[1] if pv and time.time() - pv[0] < 120 else None

    def gen_hide(self, jid):
        self.db.x('UPDATE gen_jobs SET hidden=1 WHERE id=?', (int(jid),)); self.oplog('生圖：從清單移除', f'#{jid}（檔案留著）'); return True

    def _row(self, r):
        d = {k: r[k] for k in r.keys()}
        for k, dv in (('outs', []), ('params', {}), ('imgs', [])):
            try: d[k] = json.loads(d.get(k) or json.dumps(dv))
            except Exception: d[k] = dv
        PM = self.pose_srcs(); d['sk'] = {x: PM[x] for x in dict.fromkeys(list(d.get('imgs') or []) + [d.get('img') or '', d.get('ref') or '']) if x in PM}   # V0.5.03 這幾張是照片抓出來的骨架
        d['brief'] = self.param_brief(d['params'])
        try: d['pbrief'] = self.prof_brief(json.loads(d.get('prof') or '{}'))
        except Exception: d['pbrief'] = ''
        if d.get('deleted'):                                                   # 回收桶裡的：縮圖改指到 trash 裡的檔
            try: T = json.loads(d.get('trash') or '{}')
            except Exception: T = {}
            d['outs'] = [T.get(o, o) for o in d['outs']]; d['tins'] = {('inputs/' + x): T.get('inputs/' + x) for x in (d.get('imgs') or [])}
        try: d['gpu'] = self.job_gpu(d)
        except Exception: d['gpu'] = ''
        return d

    @staticmethod
    def _px_guess(P, iw, ih):
        """照參數猜輸出大概幾個像素（預估時間用）."""
        r = (min(iw, ih) / max(iw, ih)) if iw and ih else 1.0
        for k, v in P.items():
            if k.endswith('.scale_to_length') and isinstance(v, (int, float)):
                side = P.get(k.rsplit('.', 1)[0] + '.scale_to_side', 'longest')
                return v * v * (r if side in ('longest', 'width', 'height') else 1 / max(r, 0.05))
            if k.endswith('.megapixels') and isinstance(v, (int, float)): return v * 1e6
        w = next((v for k, v in P.items() if k.endswith('.width') and isinstance(v, (int, float)) and v > 0), 0)
        h = next((v for k, v in P.items() if k.endswith('.height') and isinstance(v, (int, float)) and v > 0), 0)
        return w * h if w and h else None

    def job_gpu(self, d):
        """工作實際跑的顯卡簡稱：3060、4080。還沒開始、又是自動分派的，先不寫。取不到就寫這台或幫手。不寫主機名、不寫網址."""
        mach = str((d or {}).get('mach') or '')
        if not mach and (d or {}).get('state') == 'wait':
            lane = str((d or {}).get('lane') or '')
            if lane == 'local': mach = 'local'
            elif lane: mach = lane
        if not mach: return ''
        def short(g):
            m = re.search(r'(?:RTX|GTX)?\s*(\d{3,4})', str(g or ''), re.I)
            return m.group(1) if m else ''
        if mach == 'local':
            return short((self.comfy_status(cached=True) or {}).get('gpu')) or str((self.pc_mark() or {}).get('key') or '') or '這台'
        h = next((x for x in (self.cfg.get('helpers') or []) if isinstance(x, dict) and str(x.get('url') or '') == mach), {}) or {}
        st = (self.__dict__.get('_hstat') or {}).get(mach) or {}
        got = short(st.get('gpu') or h.get('gpu'))
        return got or '幫手'

    def _vid_dur(self, name):
        """inputs 裡這支影片幾秒。問過就記住，預估時間才不會每次重讀."""
        name = Path(str(name or '')).name
        if not name: return 0.0
        c = self.__dict__.setdefault('_vdur', {})
        if name not in c:
            try: c[name] = float((self.video_info(self.data / 'inputs' / name) or {}).get('dur') or 0)
            except Exception: c[name] = 0.0
        return float(c.get(name) or 0)

    def _wf_med(self, wf, default):
        rows = [float(r['run_s']) for r in self.db.q("SELECT run_s FROM gen_jobs WHERE state='done' AND wf=? AND run_s>0 ORDER BY id DESC LIMIT 12", (wf,))]
        return float(statistics.median(rows)) if rows else float(default)

    def vcloth_est(self, d, J=None):
        """影片換衣服的預估。沒有這個流程的紀錄時：看衣服、第一格、Qwen 合併、每段 Lucy、接起來各自用預設或既有流程的紀錄。
        第一段 Lucy 跑完後，改用實際每段秒數乘上剩下的段數."""
        J = J or {}; imgs = d.get('imgs') if isinstance(d.get('imgs'), list) else []
        if not imgs:
            try: imgs = json.loads(d.get('imgs') or '[]')
            except Exception: imgs = []
        vid = next((x for x in imgs if self.is_video_name(x)), '') or (d.get('img') if self.is_video_name(d.get('img') or '') else '')
        nseg = int(J.get('nseg') or d.get('nseg') or 0)
        if not nseg:
            dur = self._vid_dur(vid) if vid else 0
            nseg = max(1, int((dur + 4.999) // 5)) if dur else 1
        hist = [float(r['run_s']) for r in self.db.q("SELECT run_s FROM gen_jobs WHERE state='done' AND wf=? AND run_s>0 ORDER BY id DESC LIMIT 12", (self.VCLOTH,))]
        segs = [float(x) for x in (J.get('seg_s') or []) if x]
        qwen = self._wf_med('兩張圖合併（Qwen 2.1 省顯存）', 45)
        lucy = (sum(segs) / len(segs)) if segs else self._wf_med('👗 Lucy 只換衣服（測試）', 75)
        total = (float(statistics.median(hist)) if hist and not segs else 20 + 4 + qwen + lucy * nseg + 8)
        t0 = float(J.get('t_start') or d.get('t_start') or 0); now = time.time(); left = total
        if t0 and (d.get('state') == 'run' or J):
            left = max(3.0, total - (now - t0))
            if segs:
                left_n = max(0, nseg - len(segs))
                cur = 0.0
                if int(J.get('seg') or 0) > len(segs) and J.get('seg_t0'): cur = max(0.0, lucy - (now - float(J['seg_t0'])))
                left = max(3.0, lucy * left_n + cur + 8)
            total = (now - t0) + left
        return {'sec': round(total, 1), 'left': round(left, 1), 'n': len(hist) or len(segs), 'nseg': nseg, 'how': '影片換衣服：各步加總' if not hist or segs else '同流程以前跑過的時間'}

    def _vcloth_say(self, J, jid, text):
        """製作中卡片上的那一句：做到哪一步，大約還要多久."""
        try:
            est = self.vcloth_est(J, J); left = est.get('left') or 0
            if left: text = f'{text}，大約還要 {fmt_t(left)}'
            J['est_sec'] = est.get('sec')
        except Exception: self.log.err('影片換衣服預估時間')
        J['msg'] = text; self.db.x('UPDATE gen_jobs SET msg=? WHERE id=?', (text, jid))

    def gen_estimate(self, wf, ekey, mkey, P=None, iw=0, ih=0):
        """用以前跑過的紀錄預估「運算時間」：同流程同設定的中位數；沒有就用同流程、照像素×步數換算（僅供參考）。
        要載入模型（換了模型、ComfyUI 剛開）時優先看以前「冷啟動」的紀錄."""
        if wf == self.VCLOTH: return self.vcloth_est({'wf': wf, 'imgs': [], 'img': ''})
        cold = self.gen_hot != mkey; ck = (wf, ekey, cold, iw * 7 + ih); c = self.est_cache.get(ck)
        if c and time.time() - c[0] < 15: return c[1]
        rows = self.db.q("SELECT run_s,cold,out_w,out_h,ekey,params FROM gen_jobs WHERE state='done' AND wf=? AND run_s>0 ORDER BY id DESC LIMIT 300", (wf,))
        med = lambda L: float(statistics.median(L)) if L else None
        def pick(L):
            if cold:
                C_ = [r for r in L if r['cold'] == 1]
                if C_: return C_
            return [r for r in L if r['cold'] != 1] or L
        out = None; same = [r for r in rows if r['ekey'] == ekey]
        if same:
            L = pick(same)[:15]; out = {'sec': med([r['run_s'] for r in L]), 'n': len(L), 'how': '同流程、同設定'}
        elif rows:
            L = pick(rows)[:40]; P = P or {}; steps = lambda Q: sum(v for k, v in Q.items() if k.endswith('.steps') and isinstance(v, (int, float))) or 1
            px = self._px_guess(P, iw, ih); rates = []
            for r in L:
                try: Q = json.loads(r['params'] or '{}')
                except Exception: Q = {}
                if r['out_w'] and r['out_h'] and px: rates.append(r['run_s'] * max(0.2, min(5.0, px * steps(P) / (r['out_w'] * r['out_h'] * steps(Q)))))
            if rates: out = {'sec': med(rates), 'n': len(rates), 'how': '同流程、照解析度×步數換算（僅供參考）'}
            else: out = {'sec': med([r['run_s'] for r in L]), 'n': len(L), 'how': '同流程、設定不同（僅供參考）'}
        if out is not None: out['cold'] = cold
        self.est_cache[ck] = (time.time(), out); return out

    @staticmethod
    def _prog(d, now):
        """整體進度（0～99%）：有以前的時間紀錄 → 照「已跑多久／預估多久」（最接近真的）；沒有 → 照跑到第幾個節點＋這個節點第幾步；都沒有 → 取樣步數."""
        est = (d.get('est') or {}).get('sec'); ts = d.get('t_start') or 0; tot = d.get('ntot') or 0
        if not ts: return {'prog': 0.0, 'prog_how': 'wait'}
        if est: return {'prog': round(min(99.0, (now - ts) / est * 100), 1), 'prog_how': 'time'}
        if tot:
            st = (d['step'] / d['max']) if d.get('max') else 0; inner = min(1.0, (d.get('ndone', 0) + d.get('ncached', 0) + st) / tot)
            if d.get('seg') and d.get('nseg'): return {'prog': round(min(99.0, (d['seg'] - 1 + inner) / d['nseg'] * 100), 1), 'prog_how': 'seg'}   # 影片分段：第幾段＋這段做到哪
            return {'prog': round(min(99.0, inner * 100), 1), 'prog_how': 'node'}
        return {'prog': float(d.get('pct') or 0), 'prog_how': 'step'}

    def gen_jobs(self, limit=30):
        Q = list(self.gen_q); L = []; now = time.time(); rows = self.db.q('SELECT * FROM gen_jobs WHERE hidden=0 AND deleted=0 ORDER BY id DESC LIMIT ?', (int(limit),))
        have = {r['id'] for r in rows}; more = [i for i in list(self.gen_active) + Q[:int(limit)] if i not in have]   # V0.5.01 排很多的時候：正在算的、排最前面的一定要在（以前只拿最新的 20 筆，正在算的反而看不到）
        if more: rows = list(rows) + list(self.db.q(f"SELECT * FROM gen_jobs WHERE id IN ({','.join('?' * len(more))}) ORDER BY id DESC", more))
        UP = self._up_wfs()
        for r in rows:
            d = self._row(r); J = self.gen_active.get(d['id']); d['up'] = bool(d['wf'] in UP and d.get('batch'))
            if J:
                d.update(state='run', stall=bool(J.get('stall')), pct=J.get('pct'), msg=('🖥 ' + str(J.get('helper_name') or '幫手') + '｜' if J.get('helper') else '') + J.get('msg', ''), step=J.get('step'), max=J.get('max'), t_start=J.get('t_start') or 0,
                         ndone=J.get('ndone') or 0, ncached=J.get('ncached') or 0, ntot=J.get('ntot') or 0, seg=J.get('seg') or 0, nseg=J.get('nseg') or 0)
            elif d['state'] == 'wait' and d['id'] in Q:
                d['qpos'] = Q.index(d['id']) + 1
                if self.gen_wait: d['msg'] = '等 ComfyUI 開…'
            if d['state'] in ('wait', 'run'):
                try: d['est'] = self.vcloth_est(d, J) if d.get('wf') == self.VCLOTH else self.gen_estimate(d['wf'], d['ekey'], d['mkey'], d['params'], d['in_w'], d['in_h'])
                except Exception: d['est'] = None
            if d['state'] == 'run': d.update(self._prog(d, now))
            L.append(d)
        ahead = 0.0                                                         # 排隊的：前面的都做完大概要多久
        for d in sorted([x for x in L if x['state'] in ('wait', 'run')], key=lambda x: (x['state'] != 'run', x.get('qpos') or 0)):
            e = (d.get('est') or {}).get('sec')
            if d['state'] == 'run':
                if e: ahead += max(0.0, e - (now - (d.get('t_start') or now)))
            else:
                d['eta'] = ahead if ahead else None
                ahead += e or 0
        return L

    def gen_history(self, q='', state='', wf='', offset=0, limit=50, view=''):
        """歷史紀錄：搜尋提示詞、篩狀態／流程、分頁。view＝''（平常）／hidden（已隱藏）／trash（回收桶）."""
        W = ['deleted>0'] if view == 'trash' else ['deleted=0', 'vote>=4'] if view == 'star' else ['deleted=0', 'hist_hidden=1' if view == 'hidden' else 'hist_hidden=0']; A = []   # star＝⭐ 你打 4 星以上的
        if q: W.append('(prompt LIKE ? OR CAST(id AS TEXT)=?)'); A += [f'%{q}%', str(q).lstrip('#')]
        if state: W.append('state=?'); A.append(state)
        if wf and '|' in wf:                                                 # V0.2.73 好幾個流程一起篩（四個模式）
            L = [x for x in wf.split('|') if x][:20]; W.append(f'wf IN ({",".join("?" * len(L))})'); A += L
        elif wf: W.append('wf=?'); A.append(wf)
        where = (' WHERE ' + ' AND '.join(W)) if W else ''
        # 分頁照「組」算：同一批算一組，整批一起給（不會被分頁切開）；offset／limit／total 都是組數
        U = OrderedDict()
        for jid, b in self.db.q(f'SELECT id, batch FROM gen_jobs{where} ORDER BY id DESC', A): U.setdefault(-jid if view == 'star' else (b or -jid), []).append(jid)
        keys = list(U)[max(0, int(offset)):max(0, int(offset)) + max(1, min(200, int(limit)))]; total = len(U)
        ids = [i for k in keys for i in U[k]][:2000]
        rows = self.db.q(f'SELECT * FROM gen_jobs WHERE id IN ({",".join("?" * len(ids))}) ORDER BY id DESC', ids) if ids else []
        cnt = {k: int((self.db.one(f'SELECT COUNT(*) FROM gen_jobs WHERE {w}') or [0])[0] or 0) for k, w in (('hidden', 'deleted=0 AND hist_hidden=1'), ('trash', 'deleted>0'), ('star', 'deleted=0 AND vote>=4'))}
        UP = self._up_wfs()
        return {'rows': [dict(self._row(r), up=bool(r['wf'] in UP and r['batch'])) for r in rows], 'total': total, 'units': len(keys), 'counts': cnt, 'wfs': [r[0] for r in self.db.q('SELECT DISTINCT wf FROM gen_jobs ORDER BY wf')]}

    TRASH_DAYS = 30

    def gen_hist_act(self, ids, a):
        """歷史紀錄的動作（可以一次好幾筆）：hide 隱藏／unhide 取消隱藏／del 刪除（檔案搬進 Data\\trash，30 天內可以還原）／restore 還原／purge 永久刪除."""
        ids = [int(x) for x in ids or []][:500]; n = 0; busy = set(self.gen_active) | set(self.gen_q)
        for jid in ids:
            r = self.db.one('SELECT * FROM gen_jobs WHERE id=?', (jid,))
            if not r: continue
            if a == 'hide': self.db.x('UPDATE gen_jobs SET hist_hidden=1 WHERE id=?', (jid,)); n += 1
            elif a == 'unhide': self.db.x('UPDATE gen_jobs SET hist_hidden=0 WHERE id=?', (jid,)); n += 1
            elif a == 'del' and not r['deleted']:
                if jid in busy or r['state'] in ('wait', 'run'): continue          # 還在排隊／跑的不刪（先取消）
                n += self._trash_job(r)
            elif a == 'restore' and r['deleted']: n += self._untrash_job(r)
            elif a == 'purge' and r['deleted']:
                try: T = json.loads(r['trash'] or '{}')
                except Exception: T = {}
                for tr in T.values():
                    p = self.gen_file(tr)
                    if p is not None:
                        try: p.unlink()
                        except Exception: pass
                try: shutil.rmtree(self.data / 'trash' / str(jid), ignore_errors=True)
                except Exception: pass
                self.db.x('DELETE FROM gen_jobs WHERE id=?', (jid,)); n += 1
        if n: self.oplog(f'歷史紀錄：{a}', '、'.join(f'#{i}' for i in ids[:50])); self.log.w(f'歷史紀錄：{a} {n} 筆（{"、".join(f"#{i}" for i in ids[:20])}）')
        return n

    def _files_used_elsewhere(self, rel, jid):
        nm = rel.split('/')[-1]
        return bool(self.db.one("SELECT 1 FROM gen_jobs WHERE id<>? AND deleted=0 AND (img=? OR imgs LIKE ? OR outs LIKE ?) LIMIT 1", (jid, nm, f'%{nm}%', f'%{nm}%')))

    def _trash_job(self, r):
        jid = int(r['id']); T = {}; td = self.data / 'trash' / str(jid); td.mkdir(parents=True, exist_ok=True)
        try: outs = json.loads(r['outs'] or '[]')
        except Exception: outs = []
        try: ins = ['inputs/' + x for x in (json.loads(r['imgs'] or '[]') or ([r['img']] if r['img'] else [])) if x]
        except Exception: ins = []
        for rel in outs + ins:
            if rel.startswith('inputs/') and self._files_used_elsewhere(rel, jid): continue      # 照片別的工作還在用：不搬
            p = self.gen_file(rel)
            if p is None: continue
            dst = td / p.name
            try: shutil.move(str(p), str(dst)); T[rel] = f'trash/{jid}/{p.name}'
            except Exception: self.log.err(f'刪除 #{jid}：搬 {rel}')
        self.db.x('UPDATE gen_jobs SET deleted=?, trash=? WHERE id=?', (time.time(), json.dumps(T, ensure_ascii=False), jid)); return 1

    def _untrash_job(self, r):
        jid = int(r['id'])
        try: T = json.loads(r['trash'] or '{}')
        except Exception: T = {}
        for rel, tr in T.items():
            src = self.gen_file(tr); dst = self.data / rel
            if src is None or dst.exists(): continue
            try: dst.parent.mkdir(parents=True, exist_ok=True); shutil.move(str(src), str(dst))
            except Exception: self.log.err(f'還原 #{jid}：搬回 {rel}')
        self.db.x("UPDATE gen_jobs SET deleted=0, trash='{}' WHERE id=?", (jid,)); return 1

    def gen_trash_purge_old(self, slow=None):
        """回收桶放超過 30 天的：真的刪掉."""
        old = [int(r['id']) for r in self.db.q('SELECT id FROM gen_jobs WHERE deleted>0 AND deleted<?', (time.time() - self.TRASH_DAYS * 86400,))]
        if old:
            n = 0
            for i in old:
                if self.stop_all: break
                if slow: slow(); time.sleep(0.5)
                n += self.gen_hist_act([i], 'purge')
            self.log.w(f'回收桶：超過 {self.TRASH_DAYS} 天的 {n} 筆永久刪除')

    def gen_stats(self):
        """時間統計：每個「流程＋設定」跑了幾次、平均（中位數）運算時間，冷啟動（要載入模型）分開算."""
        rows = self.db.q("SELECT wf,ekey,params,run_s,dur,cold,out_w,out_h,t FROM gen_jobs WHERE state='done' AND run_s>0 ORDER BY id DESC LIMIT 3000"); G = {}
        for r in rows:
            g = G.setdefault((r['wf'], r['ekey']), {'wf': r['wf'], 'params': r['params'], 'warm': [], 'cold': [], 'dur': [], 'px': [], 'last': r['t']})
            (g['cold'] if r['cold'] == 1 else g['warm']).append(r['run_s']); g['dur'].append(r['dur'])
            if r['out_w']: g['px'].append(f'{r["out_w"]}×{r["out_h"]}')
        out = []
        for g in G.values():
            try: P = json.loads(g['params'] or '{}')
            except Exception: P = {}
            med = lambda L: round(float(statistics.median(L)), 1) if L else None
            out.append({'wf': g['wf'], 'brief': self.param_brief(P), 'n': len(g['warm']) + len(g['cold']), 'warm': med(g['warm']), 'cold': med(g['cold']),
                        'warm_n': len(g['warm']), 'cold_n': len(g['cold']), 'dur': med(g['dur']), 'size': max(set(g['px']), key=g['px'].count) if g['px'] else '', 'last': g['last']})
        return sorted(out, key=lambda x: -x['last'])

    # ---- ⬇ 缺模型自己下載（V0.4.89）：排了工作、要算的那台卻沒有模型 → 主頁「製作中」當場出下載鈕，NEED_WAIT 秒沒動作就自己下載；
    #      工作一直留在排隊，模型到齊自己開始。同一台、同一個流程只記一筆：第二組工作進來只是排隊，不重新倒數、不重複排下載
    NEED_WAIT = 6                                                            # 幾秒沒動作就自己下載。手機大約 1 秒後才知道，畫面上從 5 開始倒數，數到 0 剛好開始

    NEED_MSG = re.compile(r'^(還缺 |還缺模型：|等模型下載完|模型下載失敗|模型排好下載了|這台沒有這個流程的模型)')   # _need_msg 會寫在工作上的那幾句

    def h_only(self): return self.cfg.get('h_src_only', True) is not False     # V0.5.08 4080 缺模型只跟這台拿，不連外面的網站（使用者定的，預設開）

    def _need_files(self, m, miss):
        """缺的模型分成「CR 知道去哪下載的」和「不知道的」。幫手那台只收 https（它的小程式只認 https）."""
        files = []; unk = []
        for x in miss:
            fn = str(x['file']); b = os.path.basename(fn.replace('\\', '/')); src = self.model_src(fn); url = str(src[1] or '') if src and len(src) > 1 else ''
            if m and self.h_only():
                fd = str(x.get('folder') or (src[0] if src else '') or ''); fd = fd if fd in self.MDL_FOLDERS else str((src[0] if src else '') or ''); p = self.mdl_local(b, fd) if fd in self.MDL_FOLDERS else None
                if p: files.append({'file': fn, 'name': b, 'folder': fd, 'url': 'cr://model', 'size': os.path.getsize(p)})
                else: unk.append(b)
                continue
            if m and '/black-forest-labs/' in url and (src[0] or '') in self.MDL_FOLDERS and self.mdl_local(b, src[0]):   # V0.4.97 要同意授權的：幫手沒有金鑰（也不把金鑰傳出去），這台有就直接跟這台拿
                files.append({'file': fn, 'name': b, 'folder': src[0], 'url': 'cr://model', 'size': os.path.getsize(self.mdl_local(b, src[0]))}); continue
            if m and '/black-forest-labs/' in url and self.cfg.get('hf_token'):   # V0.5.01 這台也沒有：幫手來問的時候，這台用金鑰換一個臨時下載網址給它（金鑰不出門）
                files.append({'file': fn, 'name': b, 'folder': str(src[0] or ''), 'url': 'cr://model', 'size': int((src[2] if len(src) > 2 else 0) or x.get('size') or 0)}); continue
            if url and (not m or url.startswith('https://')):
                files.append({'file': fn, 'name': b, 'folder': str(src[0] or x.get('folder') or ''), 'url': url, 'size': int((src[2] if len(src) > 2 else 0) or x.get('size') or 0)}); continue
            p = self.mdl_local(b, x.get('folder') or '') if m and (x.get('folder') or '') in self.MDL_FOLDERS else None   # V0.4.94 不知道網址、可是這台有 → 幫手直接跟這台拿
            if p: files.append({'file': fn, 'name': b, 'folder': x['folder'], 'url': 'cr://model', 'size': os.path.getsize(p)})
            else: unk.append(b)
        return files, unk

    def _need_hjob(self, m, name):
        """幫手那台最近一個要下載這個檔的工作."""
        for j in reversed(self._hj().get(m) or []):
            if (j.get('kind') or 'download') == 'download' and any(f.get('name') == name for f in j.get('files') or []): return j
        return None

    def _need_prog(self, e):
        """這一筆現在還缺的檔，各自下載到哪了：{'live'／'fail'／'stop'／'none'／'done' 各幾個, 'err', 'pct', 'now'}."""
        m = e['m']; R = {'live': 0, 'fail': 0, 'stop': 0, 'none': 0, 'done': 0, 'err': '', 'pct': None, 'now': ''}; fs = e.get('files') or []
        if m:
            J = {}
            for f in fs:
                j = self._need_hjob(m, f['name']); s = (j or {}).get('state')
                st = 'none' if j is None else 'live' if self._hj_live(j) else s if s in ('done', 'fail', 'stop') else 'none'; R[st] += 1
                if st == 'live': J[j['id']] = j
                if st == 'fail' and not R['err']: R['err'] = str(j.get('err') or '')
            if J:
                j = list(J.values())[-1]; s = j.get('state')
                R['pct'] = int(j.get('pct') or 0) if s == 'run' else 0
                R['now'] = str(j.get('now') or '') if s == 'run' else ('剛剛沒抓成，會自己再試：' + str(j.get('err') or '')[:80]) if s == 'fail' else '🚦 效能調度按了「先停」：放行後才會抓' if self._hdl_held(m) else ''
        else:
            got = tot = 0; cur = {f['name'] for f in fs}
            for f in fs:
                D = self.dl.get(f['file']); s = (D or {}).get('state')
                if D and (D.get('cancel') or (s == 'retry' and D.get('user_stop'))): s = 'stop'   # 按了停、下載那條線還沒收尾／正在等重試：已經算停了
                st = 'none' if D is None else 'live' if s in ('wait', 'run', 'retry') else s if s in ('done', 'fail', 'stop') else 'none'; R[st] += 1
                if st == 'fail' and not R['err']: R['err'] = re.sub(r'^失敗：', '', str(D.get('msg') or ''))
                if s == 'run' or (s == 'retry' and not R['now']): R['now'] = f['name'] + '　' + str(D.get('msg') or '')
            for b, f in (e.get('all') or {}).items():
                D = self.dl.get(f['file']) or {}; sz = int(D.get('size') or f.get('size') or 0); tot += sz
                got += min(int(D.get('got') or 0), sz) if b in cur else sz
            R['pct'] = min(99, int(got * 100 / tot)) if tot else None
            if R['live'] and not any((self.dl.get(f['file']) or {}).get('state') == 'run' for f in fs):   # 排著卻沒在抓：講為什麼（不要只寫「馬上開始」）
                if self.bg_hold('dl'): R['now'] = '「下載模型」被暫停了：到上面「背景」按繼續才會抓'
                elif self._dsp_held('dl_model'): R['now'] = '🚦 效能調度按了「先停」：放行後才會抓'
        return R

    def _need_set_hold(self, e, on):
        """「先不要」記在設定裡（更新程式、重開都記得）；那個流程沒有工作在等了才忘掉."""
        k = [e['m'], e['wf']]; L0 = [list(x) for x in (self.cfg.get('need_hold') or []) if isinstance(x, (list, tuple)) and len(x) == 2]; L = [x for x in L0 if x != k]
        if on: L.append(k); e['state'] = 'hold'
        if L != L0: self.cfg.set('need_hold', L)

    def _need_go(self, e, auto=True, allow=None, rate=0):
        """開始下載這一筆缺的模型（auto＝倒數完自己來；False＝你按了「下載」）。同一個檔已經在排／在抓的不會重複排."""
        m = e['m']; fs = e.get('files') or []; e['err'] = ''; e.pop('dn_t', None); e.pop('dn_re', None); e['auto'] = bool(auto and e.get('auto', True))
        try:
            if not fs: raise comfy.ComfyError('沒有可以下載的')
            if m: e['allow'] = (not auto) if allow is None else allow; self.helper_dl(m, [{'url': f['url'], 'folder': f['folder'], 'name': f['name'], 'size': f['size']} for f in fs], wf=e['wf'], allow=e['allow'], rate=rate)
            else:
                for f in fs:
                    D = self.dl.get(f['file']) or {}
                    if D.get('state') == 'done' or (D.get('state') == 'retry' and D.get('user_stop')): self.dl.pop(f['file'], None)   # 以前抓過後來被刪掉的、停在「等重試」的：要能再抓
                self.dl_add([f['file'] for f in fs if (self.dl.get(f['file']) or {}).get('state') not in ('wait', 'run', 'retry')])
            e['state'] = 'dl'; self._need_set_hold(e, False); self.arch_touch(m, e['wf'])
            self.log.w(f'⬇ {e.get("name") or ("幫手" if m else "這台")}：開始下載「{e["wf"]}」缺的 {len(fs)} 個模型（約 {fmt_b(sum(f["size"] for f in fs))}），抓完排隊的工作自己開始')
        except Exception as ex: e.update(state='fail', err=str(ex)[:300]); self.log.w(f'⬇ 「{e["wf"]}」缺的模型排不了下載：{ex}')

    def _need_mark(self, m, wf, miss, name=''):
        """m 這台（''＝這台、幫手網址＝那台）跑 wf 還缺 miss＝[{'file','folder','size'}]。記起來、往下一步走，回要寫在工作上的那句話。
        第一次看到 → 倒數 NEED_WAIT 秒（按了「先不要」就停在那裡）→ 自己排下載 → 等它抓完。有 CR 不知道去哪下載的 → 講明白要自己放，不會假裝在下載."""
        now = time.time(); k = (m, wf); files, unk = self._need_files(m, miss); e = self.need.get(k)
        if e is None:
            hold = [m, wf] in [list(x) for x in (self.cfg.get('need_hold') or []) if isinstance(x, (list, tuple))]
            e = self.need[k] = {'m': m, 'wf': wf, 't': now, 'state': 'hold' if hold else 'count', 'err': '', 'all': {}, 'name': ''}
            self.log.w(f'⬇ {name or ("幫手" if m else "這台")}跑「{wf}」還缺 {len(miss)} 個模型：' + '、'.join(os.path.basename(str(x['file']).replace('\\', '/')) for x in miss[:6])
                       + ('（有不知道去哪下載的，要自己放）' if unk else '（之前按過「先不要」，等你按下載）' if hold else f'（{self.NEED_WAIT} 秒內沒按「先不要」就自己下載）'))
        e.update(seen=now, files=files, unknown=unk, miss=list(miss))
        if name: e['name'] = name
        for f in files: e['all'].setdefault(f['name'], f)
        if unk: e['state'] = 'cant'; e['prog'] = {}
        else:
            if e['state'] == 'cant': e.update(state='count', t=now)
            big = sum(f['size'] for f in files) > self.corp_gb() * 1e9 or any(not f['size'] for f in files)
            away = bool(m) and big and self.helper_away() and not e.get('allow') and not all((j := self._need_hjob(m, f['name'])) and j.get('allow') and self._hj_live(j) for f in files)   # 4080 在公司的網路：大檔不自動抓，等你放行（離開公司自己接著）
            if away and e['state'] in ('count', 'dl'): e.update(state='hold', away=True)
            elif not away and e.get('away'): e['away'] = False; e['state'] == 'hold' and e.update(state='count', t=now)
            P = self._need_prog(e); n = len(files); st = e['state']
            if not away and st in ('count', 'hold', 'fail') and P['live'] == n: e['state'] = 'dl'; self._need_set_hold(e, False)   # 已經在下載了（你自己在別的地方按過）
            elif st == 'count' and now - e['t'] >= self.NEED_WAIT: self._need_go(e); P = self._need_prog(e)
            elif st == 'dl':
                if P['live']: e.pop('dn_t', None)
                elif P['fail']: e.update(state='fail', err=P['err'] or '下載失敗')
                elif P['stop'] and not self.stop_all: self._need_set_hold(e, True)   # 你把下載停掉了：不會自己再開始
                elif P['none']: self._need_go(e); P = self._need_prog(e)       # 下載紀錄不見了（程式重開過）：重新排
                else:                                                          # 都說抓好了，可是那台的 ComfyUI 還是說沒有
                    e.setdefault('dn_t', now)
                    if not m and not e.get('dn_re'): e['dn_re'] = True; self._models_changed()
                    if now - e['dn_t'] > (240 if m else 30):
                        e.update(state='fail', err='抓好了，可是 ComfyUI 的清單裡還是沒有：' + '、'.join(f['name'] for f in files[:3]) + '（把那台的 ComfyUI 重開一次，再按下載）')
            e['prog'] = P
        return self._need_msg(e)

    def _need_msg(self, e):
        """寫在排隊工作上的那句話."""
        st = e['state']; n = len(e.get('files') or []) + len(e.get('unknown') or []); P = e.get('prog') or {}
        if st == 'cant':
            U = e.get('unknown') or []
            if e['m'] and self.h_only(): return '還缺模型：' + '、'.join(U[:3]) + ('…' if len(U) > 3 else '') + '（3060 也沒有：先在 3060 下載，4080 會自己來拿）'
            return '還缺模型：' + '、'.join(U[:3]) + ('…' if len(U) > 3 else '') + ('（CR 不知道去哪下載：要在那台的 ComfyUI 自己下載）' if e['m'] else '（CR 不知道去哪下載：要自己放進 ComfyUI）')
        if st == 'count': return f'還缺 {n} 個模型，幾秒後自己下載'
        if st == 'hold' and e.get('away'): return f'還缺 {n} 個模型。下載已擱置：4080 連到「{self.net_label()}」（主頁「製作中」可以放行）'
        if st == 'hold': return f'還缺 {n} 個模型，還沒下載（主頁「製作中」按「⬇ 下載」才會開始）'
        if st == 'fail': return '模型下載失敗：' + str(e.get('err') or '')[:120] + '（主頁「製作中」可以按「再下載」）'
        if e['m'] and not self.helper_seen()['on']: return '模型排好下載了，可是那台的下載小程式沒開（打開它就會開始抓）'
        return '等模型下載完' + (f'（{P["pct"] // 5 * 5}%）' if P.get('pct') is not None else '')   # 工作上每 5% 才改一次（少寫資料庫）；細的進度在主頁那張卡

    def _need_live(self, m, wf):
        """這一筆正在抓嗎（是 → 不用再去問那台缺什麼，等它抓完再看）."""
        e = self.need.get((m, wf))
        return bool(e and e['state'] == 'dl' and e.get('miss') and self._need_prog(e)['live'])

    def _need_local(self, wf, lane='local'):
        """這台跑這個流程還缺模型嗎。不缺回 ''；缺 → 記起來（倒數、自己下載），回要寫在工作上的話。
        ComfyUI 沒開就不知道（當作不缺，等它開了再看）；有 CR 不知道去哪下載的 → 回 ''，讓工作照舊失敗、把話講清楚（不會卡在排隊裡沒人理）."""
        c = self.__dict__.setdefault('_needc', {}); now = time.time(); x = c.get(wf)
        if x and now - x[0] < (2 if x[1] else 10): miss = x[1]
        else:
            miss = []
            try:
                st = self.comfy_status(cached=True)
                if st['ok']:
                    PV = (self.__dict__.get('_pvar') or {}).get(wf) or [{}]; allm = lambda C: list({m['file']: m for p in PV for m in self.gen_models(wf, C, params=p) if not m['ok']}.values())   # V0.5.10 排隊裡選了哪些模型就看哪些
                    C = comfy.Comfy(st['url']); miss = allm(C)
                    if miss and ('', wf) not in self.need:                      # 第一次發現缺：重新問一次 ComfyUI（手上的清單可能是舊的），免得白下載
                        self._models_changed(); miss = allm(C)
            except Exception: miss = []
            self.__dict__.setdefault('_needc', {})[wf] = (now, miss)
        if not miss or any(not m['known'] for m in miss): self.need.pop(('', wf), None); return ''
        if not lane and ('', wf) not in self.need and (self.cfg.get('gpu_dispatch') or 'off') != 'off':   # 自動、又勾了「兩台分著跑」：有模型的那台有空就會接，這台不用為了它下載
            try:
                if any(h.get('online') and self.helper_can(h, wf)['ok'] for h in self.helpers_status()): return '這台沒有這個流程的模型：等有模型的那台有空'
            except Exception: pass
        return self._need_mark('', wf, miss)

    def _need_scan(self):
        """每秒看一次排隊：「這台要做」的工作缺不缺模型（不用等輪到它才發現，這台正在算別的也先抓）；沒有工作在等的那幾筆收掉."""
        now = time.time()
        if now - self.__dict__.get('_need_t', 0) < 1: return
        self._need_t = now; t0 = self.__dict__.setdefault('_need_t0', now)
        if not self.gen_q and not self.need and not self.cfg.get('need_hold'): return
        HU = self._helper_urls(); want = set(); loc = {}
        PV = {}
        for r in self.db.q("SELECT id, wf, msg, lane, params FROM gen_jobs WHERE state='wait' ORDER BY id LIMIT 3000"):   # 整個排隊都看（不只前面幾個）：排在很後面的也算「還有工作在等」
            lane = str(r['lane'] or ''); m = lane if lane in HU else ''
            want.add((m, r['wf']))
            if not m:
                loc.setdefault((r['wf'], lane if lane == 'local' else ''), []).append((r['id'], r['msg'])); V = PV.setdefault(r['wf'], []); p = self._mp(r['params'])
                if p not in V and len(V) < 8: V.append(p)
        if PV != self.__dict__.get('_pvar'): self._pvar = PV; self.__dict__.pop('_needc', None)
        if not self.bg_pause.get('gen'):
            for (wf, lane), L in loc.items():
                msg = self._need_local(wf, lane)
                ch = [jid for jid, old in L if old != msg] if msg else [jid for jid, old in L if self.NEED_MSG.match(old or '')]   # 模型到齊了：把「等模型下載完」那句擦掉（這台還在算別的時，不要一直寫著在等下載）
                if ch: self.db.x(f'UPDATE gen_jobs SET msg=? WHERE id IN ({",".join("?" * len(ch))})', [msg] + ch)
        for k in [k for k in list(self.need) if k not in want]:
            e = self.need.pop(k, None)
            if e and e.get('auto') and e.get('state') == 'dl' and not self.stop_all: self._need_drop(e)   # 工作取消了：它自己開始的下載也停（你按「下載」的不停）
        if now - t0 > 15:                                                     # 剛開程式時排隊還沒讀回來：先不要把「先不要」忘掉
            H = [list(x) for x in (self.cfg.get('need_hold') or []) if isinstance(x, (list, tuple)) and len(x) == 2]; K = [x for x in H if tuple(x) in want]
            if len(K) != len(self.cfg.get('need_hold') or []): self.cfg.set('need_hold', K)

    def need_held(self, m=''):
        """按了「先不要下載」、還有工作在等的那幾筆，一共幾個檔."""
        return sum(len(e.get('files') or []) for k, e in list(self.need.items()) if k[0] == m and e.get('state') == 'hold')

    def need_release(self, m, want=None):
        """效能調度按了「繼續」：m 這台按過「先不要下載」的（want(流程) 為真的那幾個）解開、開始下載。回幾個流程."""
        ok = lambda wf: want is None or want(wf); S = {wf for k, wf in ((x[0], x[1]) for x in (self.cfg.get('need_hold') or []) if isinstance(x, (list, tuple)) and len(x) == 2) if k == m and ok(wf)}
        for (u, wf), e in list(self.need.items()):
            if u == m and e.get('state') == 'hold' and ok(wf): S.add(wf); self._need_go(e, auto=False, allow=False)   # 公司網路的擱置不在這裡解：要到主頁放行、選限速
        if S: self.cfg.set('need_hold', [x for x in (self.cfg.get('need_hold') or []) if not (isinstance(x, (list, tuple)) and len(x) == 2 and x[0] == m and x[1] in S)])
        return len(S)

    def _need_drop(self, e):
        """沒有工作在等這些模型了（都取消了）：倒數完「自己開始」的下載也停掉，不要白抓幾十 GB（抓到一半的留著，下次接著抓）。
        你自己按「下載」的不停；別的工作也在等同一個檔的不停."""
        m = e['m']; others = {f['name'] for x in list(self.need.values()) if x['m'] == m for f in x.get('files') or []}; n = 0
        if m:
            J = {j['id']: j for j in [self._need_hjob(m, f['name']) for f in e.get('files') or []] if j and self._hj_live(j)}
            for jid, j in J.items():
                if not any(f.get('name') in others for f in j.get('files') or []): n += self.helper_dl_stop(m, jid)
        else:
            for f in e.get('files') or []:
                if f['name'] not in others and (self.dl.get(f['file']) or {}).get('state') in ('wait', 'run', 'retry'): n += 1 if self.dl_cancel(f['file']) else 0
        if n: self.log.w(f'⬇ 「{e["wf"]}」的工作取消了：自己開始的模型下載也停掉（抓到一半的留著，下次接著抓）')

    def need_list(self):
        """主頁「製作中」那張「還缺模型」卡要的資料：只列還有工作在等的."""
        now = time.time(); out = []
        if not self.need: return out
        try: NM = {x['id']: x['name'] for x in self.arch_machines()}
        except Exception: NM = {}
        on = None
        for (m, wf), e in list(self.need.items()):
            if now - e.get('seen', 0) > 20: continue
            if m and on is None: on = bool(self.helper_seen()['on'])
            P = e.get('prog') or {}; fs = e.get('files') or []
            out.append({'m': m, 'mn': NM.get(m) or e.get('name') or ('幫手' if m else '這台'), 'wf': wf, 'state': e['state'],
                        'left': round(max(0.0, self.NEED_WAIT - (now - e['t'])), 1) if e['state'] == 'count' else 0,
                        'files': [{'name': f['name'], 'size': f['size']} for f in fs], 'unknown': list(e.get('unknown') or []), 'size': sum(f['size'] for f in fs),
                        'pct': P.get('pct'), 'now': P.get('now') or '', 'err': e.get('err') or '', 'on': bool(not m or on), 'away': bool(e.get('away')) and e['state'] == 'hold', 'net': self.net_label() if m else '', 'gb': self.corp_gb(), 'rate': next((j.get('rate') or 0 for f in fs if m and (j := self._need_hjob(m, f['name']))), 0),
                        'only': bool(m) and self.h_only(), 'via': self._via(e) if m and e.get('unknown') and self.h_only() else None})
        return out

    def _via(self, e):
        """3060 也沒有的那幾個：3060 知道去哪抓的有幾個、正在抓的抓到哪."""
        F = [str(x['file']) for x in e.get('miss') or [] if os.path.basename(str(x['file']).replace('\\', '/')) in (e.get('unknown') or [])]; K = [f for f in F if self.model_src(f)]; D = [self.dl.get(f) or {} for f in K]
        live = [d for d in D if d.get('state') in ('wait', 'run', 'retry')]; tot = sum(int(d.get('size') or 0) for d in live)
        return {'n': len(K), 'all': len(F), 'live': len(live), 'pct': int(sum(int(d.get('got') or 0) for d in live) * 100 / tot) if tot else 0, 'files': K}

    def need_act(self, m, wf, op, rate=0):
        """主頁那張卡的按鈕：go＝現在下載、hold＝先不要、stop＝把正在抓的停掉."""
        e = self.need.get((str(m or ''), str(wf or '')))
        if e is None: raise comfy.ComfyError('這個已經不用了（模型到齊了，或工作取消了）')
        if op == 'via':                                                       # V0.5.08 先抓到 3060（官方來源、你按了才抓），抓完 4080 自己來拿
            v = self._via(e)
            if not v['n']: raise comfy.ComfyError('3060 也不知道去哪抓：到 3060 的 ComfyUI 用管理器下載')
            self.dl_add([f for f in v['files'] if (self.dl.get(f) or {}).get('state') not in ('wait', 'run', 'retry')]); return '3060 開始抓了，抓好 4080 會自己來拿'
        if op == 'rate':
            J = {j['id'] for f in e.get('files') or [] if (j := self._need_hjob(e['m'], f['name'])) and self._hj_live(j)}; rate = self.dl_mb(rate)
            for i in J: self.helper_dl_go(e['m'], i, rate)
            return f'改成每秒最多 {rate:g} MB' if rate else '改成不限速'
        if op == 'go':
            if not e.get('files') or e.get('unknown'): raise comfy.ComfyError('這些模型 CR 不知道去哪下載，要自己放')
            self._need_go(e, auto=False, rate=self.dl_mb(rate)); e['away'] = False
            if e['state'] == 'fail': raise comfy.ComfyError(e['err'])
            return '開始下載，抓完會自己開始做' if not e['m'] or self.helper_seen()['on'] else '排好了：那台的下載小程式打開就會開始抓'
        if op == 'hold': self._need_set_hold(e, True); self.log.w(f'⬇ 「{e["wf"]}」缺的模型：按了先不要'); return '好，先不下載。工作留在排隊，要的時候按「⬇ 下載」'
        if op == 'stop':
            if e['m']:
                for jid in {j['id'] for j in [self._need_hjob(e['m'], f['name']) for f in e.get('files') or []] if j and self._hj_live(j)}: self.helper_dl_stop(e['m'], jid)
            else:
                for f in e.get('files') or []: self.dl_cancel(f['file'])
            self._need_set_hold(e, True); return '停了。抓到一半的留著，再按下載會接著抓'
        raise comfy.ComfyError('不認得的動作')

    def _dl_pending(self, wf):
        """這個流程缺的模型裡，有沒有正在下載／排隊下載的（有 → 先跑別的，等它下載完）."""
        if not any(d['state'] in ('wait', 'run') for d in self.dl.values()): return False
        c = getattr(self, '_dlp_c', {}); now = time.time()
        if wf in c and now - c[wf][0] < 15: return c[wf][1]
        try: v = any((self.dl.get(m['file']) or {}).get('state') in ('wait', 'run') for m in self.gen_models(wf) if not m['ok'])
        except Exception: v = False
        c[wf] = (now, v); self._dlp_c = c; return v

    def _gen_pick(self):
        """下一個要跑的：照排隊順序，但模型還在下載的流程先跳過（可以「下載＋排隊」一起按了就去睡）.
        V0.1.87 同模型先跑：排隊前面幾個裡有跟剛剛同一個流程的，就先跑它（GROK 20GB 和 Qwen 互換一次要重新載入十幾秒）；
        最多連續插隊 6 次，別的流程不會一直等."""
        with self.lock: Q = list(self.gen_q)
        if len(Q) > 1:                                                       # 你臨時送的單張（不是 🧪 比較那一大批）先跑：早上比較還沒跑完也不用等
            cm = {r[0]: r[1] for r in self.db.q(f'SELECT id, cmp FROM gen_jobs WHERE id IN ({",".join("?" * len(Q))})', Q)}
            Q = [j for j in Q if not cm.get(j)] + [j for j in Q if cm.get(j)]
        kd = {}
        if Q and self._dsp_active():                                                                # V0.4.88 🚦 中央在管：順位高的那一種先做，被按「先停」的留在排隊
            R = {r['id']: r for r in self.db.q(f'SELECT id, wf, lane FROM gen_jobs WHERE id IN ({",".join("?" * len(Q[:500]))})', Q[:500])}; HU = self._helper_urls()
            loc = [(j, R[j]['wf']) for j in Q if j in R and str(R[j]['lane'] or '') not in HU]
            Q = self._dsp_sort(loc)
            if self._dsp_central() or self._dsp_active():
                import dsplink
                kd = {j: dsplink._kind(self, w) for j, w in loc}
        ok = []; nmsg = {}
        for jid in Q:
            r = self.db.one('SELECT wf, msg, lane FROM gen_jobs WHERE id=?', (jid,))
            if r is None: break
            lane = (r['lane'] if 'lane' in r.keys() else '') or ''           # V0.4.76 指定了某台幫手 → 這台（本機）不搶。V0.4.84 那台沒開也不頂上，等它（會指定別台，多半就是這台正忙著別的事；要這台做就選「這台」或「自動」）
            if lane and lane != 'local' and lane in self._helper_urls(): continue
            nk = (r['wf'], lane == 'local')                                   # V0.4.89 這台缺模型：留在排隊，自己下載（倒數、進度寫在工作上），抓完才輪到它；別的流程先跑
            if nk not in nmsg: nmsg[nk] = self._need_local(r['wf'], 'local' if lane == 'local' else '') or ('等模型下載完' if self._dl_pending(r['wf']) else '')
            if nmsg[nk]:
                if r['msg'] != nmsg[nk]: self.db.x('UPDATE gen_jobs SET msg=? WHERE id=?', (nmsg[nk], jid))
                continue
            ok.append((jid, r['wf']))
            if len(ok) >= 8 or (len(ok) == 1 and ok[0][1] == getattr(self, '_pick_wf', None)): break
        if not ok: return None
        if kd: ok = [x for x in ok if kd.get(x[0]) == kd.get(ok[0][0])]     # 同模型先跑只在同一種裡面插隊
        last = getattr(self, '_pick_wf', None); pick = ok[0]
        if last and pick[1] != last and getattr(self, '_jump', 0) < 6:
            same = next((x for x in ok if x[1] == last), None)
            if same: pick = same; self._jump = getattr(self, '_jump', 0) + 1
            else: self._jump = 0
        else: self._jump = 0
        with self.lock:
            try: self.gen_q.remove(pick[0])
            except ValueError: return None
        self._pick_wf = pick[1]; return pick[0]

    # ---- 🚦 效能調度（公版 v3，V0.4.87）：照中央的。dsplink 每次現拿（熱更新後用新的）；它出任何錯都不影響工作
    def _dsp_gate(self, J, C=None, again=False):
        try:
            import dsplink
            return dsplink.gate(self, J, C, again)
        except InterruptedError: raise                                      # 等的時候使用者按了取消
        except Exception: self.log.err('效能調度：開始前問中央'); return 0.0

    def _dsp_central(self, told=False):
        """中央在管嗎（told＝剛剛還有工作寫著「先停」的也算：中央不管了要把那行字拿掉）."""
        try:
            import dsplink
            return dsplink.central() or bool(told and dsplink._S.get('told'))
        except Exception: return False

    def _dsp_active(self):
        """要照中央排一下嗎：中央在管、有被按「先停」的（總開關關著也算），或剛剛還有工作寫著「先停」（要把那行字拿掉）."""
        try:
            import dsplink
            return dsplink.active() or bool(dsplink._S.get('told'))
        except Exception: return False

    def _dsp_sort(self, rows, url=''):
        try:
            import dsplink
            return dsplink.sort_ids(self, rows, url)
        except Exception: self.log.err('效能調度：排先後'); return [i for i, _w in rows]

    def _dsp_held(self, aid):
        try:
            import dsplink
            return dsplink.held(aid) or dsplink.now(aid)
        except Exception: return False

    def _dsp_rest(self, J, sec):
        try:
            import dsplink
            return dsplink.rest(self, J, sec)
        except Exception: return 0.0

    def _dsp_leave(self, J, worked=0.0):
        try:
            import dsplink
            dsplink.leave(self, J, worked)
        except Exception: pass

    # ---- 🧹 做完清記憶體（V0.4.88）。以前只記在記憶體裡、一更新程式就忘了，幫手那台就一直佔著幾十 GB
    MEM_WAIT = (60, 120, 300)                                                 # 做完多久清；沒清掉再等多久試

    def _mem_stat(self, C):
        ss = C.get_json('/system_stats', timeout=8) or {}; y = ss.get('system') or {}; d = (ss.get('devices') or [{}])[0] or {}
        return {'ram': y.get('ram_free'), 'ramt': y.get('ram_total'), 'vram': d.get('vram_free'), 'vramt': d.get('vram_total'), 'torch': d.get('torch_vram_total') or 0}

    def mem_clear(self, url='', wait=12):
        """叫這一台的 ComfyUI 把模型清出顯示卡和記憶體，看清掉多少。它正在算東西就不動（丟 ComfyError）. 回傳 {t,before,after,ok}."""
        if any(str(j.get('helper') or '') == url and j.get('submitted') for j in self.gen_active.values()): raise comfy.ComfyError('正在算圖，做完會自己清')
        u = url
        if not u:
            st = self.comfy_status()
            if not st['ok']: raise comfy.ComfyDown('這台的 ComfyUI 沒開')
            u = st['url']
        C = comfy.Comfy(u); q = C.queue() or {}
        if q.get('queue_running') or q.get('queue_pending'): raise comfy.ComfyError('ComfyUI 還在算別的，先不清')
        a = self._mem_stat(C); C.free(); b = a; t0 = time.time()
        while time.time() - t0 < wait:
            time.sleep(min(2, max(0.2, wait / 6))); b = self._mem_stat(C)
        setattr(self, '_last_wf_h' if url else '_last_wf', None)
        r = self.mem_last[url] = {'t': time.time(), 'before': a, 'after': b, 'ok': b['torch'] < 1.5 * 2**30}
        g = lambda x: f'{(x or 0) / 2**30:.1f}'
        self.log.w(f'🧹 清記憶體（{"幫手" if url else "這台"}）：記憶體剩 {g(a["ram"])} → {g(b["ram"])} GB、顯存剩 {g(a["vram"])} → {g(b["vram"])} GB' + ('' if r['ok'] else '（ComfyUI 還抓著顯存沒放）')); return r

    def _mem_tick(self):
        now = time.time()
        if self.cfg.get('gen_free_idle') is False: return
        if self._mem_boot:                                                   # 程式剛打開：上次做完可能還沒清，每一台都清一次
            self._mem_boot = False
            for u in [''] + list(self._helper_urls()): self.mem.setdefault(u, {'t': now, 'n': 0})
        for u, m in list(self.mem.items()):
            if m.get('run'): continue
            if any(str(j.get('helper') or '') == u for j in self.gen_active.values()) or (not u and getattr(self, 'sd_busy', False)): m['t'] = now; continue
            if now - m['t'] < self.MEM_WAIT[min(m['n'], len(self.MEM_WAIT) - 1)]: continue
            m['run'] = True

            def go(u=u, m=m):
                ok = False
                try: ok = self.mem_clear(u)['ok']
                except Exception as ex:
                    if m['n'] == 0 and not isinstance(ex, comfy.ComfyDown): self.log.w(f'🧹 清記憶體（{"幫手" if u else "這台"}）：{ex}')
                m['n'] += 1; m['t'] = time.time(); m['run'] = False
                if (ok or m['n'] >= len(self.MEM_WAIT)) and self.mem.get(u) is m: self.mem.pop(u, None)   # 中間又做了別的（換了一個新的 m）就不拿掉
            threading.Thread(target=go, name='MemClear', daemon=True).start()

    def _gen_boss(self):
        while self.alive():
            try:
                if self.gen_q or self.gen_active: self._gen_idle_t = time.time()
                elif time.time() - getattr(self, '_daily_ck', 0) > 60: self._daily_ck = time.time(); self._comfy_daily()   # V0.3.72 每天趁空檔重開 ComfyUI
                if self.gen_active: self.comfy_status()                       # V0.3.71 做的時候也更新顯示卡記憶體（握手只看這份，不自己連線）
                try: self._need_scan()                                        # V0.4.89 ⬇ 排隊的工作缺模型：倒數、自己下載、抓完自己開始
                except Exception: self.log.err('缺模型自己下載')
                self._mem_tick()                                              # V0.4.88 🧹 做完 1 分鐘：叫那一台的 ComfyUI 把模型清出記憶體（每台各記各的，更新／重開程式也不會忘）
                if self.gen_q and not self.bg_pause.get('gen'):               # V0.4.68 🖥 幫手那一道：幫手有空、模型齊 → 排隊裡它跑得了的交給它。V0.4.84 不看「這台很忙自動讓路」（忙的是這台，算的是那台）——只有你按暫停才停
                    try:
                        if self._helper_lane(): continue
                    except Exception: self.log.err('幫手排程')
                if self.gen_q and not any(not j.get('helper') for j in self.gen_active.values()) and not self.bg_hold('gen') and not getattr(self, 'sd_busy', False) and self._local_wanted():   # V0.4.84 排隊裡只剩指定給幫手的 → 這台不用開 ComfyUI   # V0.4.61 🎤 唱歌分析在用顯示卡也先等   # V0.4.29 ⚡ Stable 在用顯示卡 → Comfy 生圖先等
                    st = self.comfy_status()
                    if not st['ok']:
                        if not self.gen_wait: self.log.w(f'生圖：連不到 ComfyUI，{len(self.gen_q)} 個工作等它開'); self.gen_wait_t = time.time()
                        self.gen_wait = st['err'] or '連不到 ComfyUI'; self.gen_hot = None
                        self._comfy_autofix()                                 # V0.3.73 連不到就自動打開／重開，不空等
                        time.sleep(3); continue
                    if self.gen_wait: self.log.w('生圖：ComfyUI 回來了，繼續'); self.gen_wait = ''
                    jid = self._gen_pick()
                    if jid is None: time.sleep(0.5 if any(e.get('state') == 'count' for e in list(self.need.values())) else 2); continue   # 缺模型正在倒數：看勤一點，時間到就開始抓
                    if jid:
                        r = self.db.one('SELECT * FROM gen_jobs WHERE id=?', (jid,))
                        if r and r['state'] in ('wait', 'run'):
                            J = {k: r[k] for k in r.keys()}; J.update(t0=time.time(), msg='準備中…', pct=None); self.gen_active[jid] = J; self.bg_mark('gen', f'#{jid} {J["prompt"][:40]}')
                            threading.Thread(target=self._gen_job, args=(J,), name='GenJob', daemon=True).start(); continue
                elif self.gen_wait and self.gen_q and not self._local_wanted(): self.gen_wait = ''   # V0.4.84 剩下的都是指定給幫手的：不用再提醒「這台的 ComfyUI 沒開」
                time.sleep(0.5)
            except Exception: self.log.err('生圖排程'); time.sleep(5)

    # ---- 跑一個 ComfyUI 工作（送出 → websocket 收進度 → 等 history）。分段影片會連續叫好幾次
    def _run_one(self, C, url, prompt, J, t, jid, t0):
        if J.get('helper'):                                                  # V0.5.03 幫手那邊算完會刪檔：每個工作的檔名都不一樣，才不會拿到「上次算過、但檔案已經刪了」的舊結果
            J['pfx'] = J.get('pfx', 0) + 1; prompt = {k: dict(n, inputs=dict(n['inputs'], filename_prefix=f'{n["inputs"]["filename_prefix"]}_{jid}_{J["pfx"]}')) if isinstance(n, dict) and isinstance((n.get('inputs') or {}).get('filename_prefix'), str) else n for k, n in prompt.items()}
            self.__dict__.setdefault('_hsent', {})[jid] = C.sent             # 正在用的照片：清理的時候跳過
        R = self._run_one_(C, url, prompt, J, t, jid, t0)
        if J.get('helper'): J.setdefault('hmade', []).extend(comfy.made_files(R[0]))
        return R

    def _run_one_(self, C, url, prompt, J, t, jid, t0):
        ws = None; cid = 'cr-' + uuid.uuid4().hex; cached = set(); ok_end = True
        try:
            try: ws = comfy.WS(url, cid)
            except Exception as ex: self.log.w(f'生圖：websocket 連不上（改成定時查）：{ex}'); ws = None
            for k in ('nseen', 'max', 'step', 'pct', 'ndone', 'ncached'): J.pop(k, None)
            J['ntot'] = len(prompt)
            pid = C.queue_prompt(prompt, cid); J['pid'] = pid; J['submitted'] = True; t_sub = time.time(); ok_end = False
            dead = time.time() + max(1, int(self.cfg.get('gen_timeout_min') or 60)) * 60; last_h = 0; fin = False; fin_t = 0; H = None; started = False
            pre = f'第 {J["seg"]}／{J["nseg"] or "?"} 段 · ' if J.get('seg') else ''
            J['msg'] = pre + '送出了，等 ComfyUI…'
            act_t = J['act_t'] = time.time(); last_q = time.time(); lost = 0; J.pop('stall', None)
            stall_min = float(self.cfg.get('gen_stall_min') or 8); auto_min = float(self.cfg.get('gen_stall_auto_min') or 0)
            if re.search(r'H3|影片|video', J.get('wf') or '', re.I): stall_min *= 2; auto_min *= 1.5   # 影片一步比較久
            while True:
                if J.get('cancel') or self.stop_all: C.cancel(pid); raise InterruptedError
                # V0.3.42 卡住的處理：①ComfyUI 弄丟這個工作（重開／更新過）→ 馬上重新送出，不用等 60 分鐘 ②很久沒進度 → 提醒、可以按「中斷重來」，太久自動重來一次
                if time.time() - last_q > float(self.cfg.get('gen_lost_check_sec') or 15) and not fin:
                    last_q = time.time()
                    try:
                        q = C.queue(); ids = {x[1] for k in ('queue_running', 'queue_pending') for x in (q.get(k) or []) if len(x) > 1}
                        if pid in ids: lost = 0
                        elif not C.history(pid):
                            lost += 1
                            if lost >= 2: raise comfy.ComfyDown('ComfyUI 裡找不到這個工作了（多半重開或更新過），重新送出')
                    except comfy.ComfyDown as ex:
                        if 'ComfyUI 裡找不到' in str(ex): raise
                    except Exception: pass
                idle_m = (time.time() - act_t) / 60
                if started and idle_m >= stall_min and not J.get('stall'):
                    J['stall'] = time.time(); info = ''
                    try:
                        ss = C.get_json('/system_stats', timeout=8) or {}; dv = (ss.get('devices') or [{}])[0]; sy = ss.get('system') or {}
                        info = f"（顯示卡記憶體剩 {(dv.get('vram_free') or 0) / 2**30:.1f}／{(dv.get('vram_total') or 0) / 2**30:.0f} GB、RAM 剩 {(sy.get('ram_free') or 0) / 2**30:.1f}／{(sy.get('ram_total') or 0) / 2**30:.0f} GB）"
                    except Exception: info = '（ComfyUI 連問狀態都沒回：多半記憶體不夠，在用硬碟當記憶體）'
                    J['stall_info'] = info; J['msg'] = pre + f'⚠ {idle_m:.0f} 分鐘沒有進度{info}'; self.log.w(f'生圖：#{jid} ComfyUI {idle_m:.0f} 分鐘沒有進度{info}')
                if J.get('restart') or (started and auto_min and idle_m >= auto_min and not J.get('auto_rs')):
                    why = '你按了中斷重來' if J.get('restart') else f'{idle_m:.0f} 分鐘沒有進度，自動中斷、清記憶體、重排'
                    self.log.w(f'生圖：#{jid} {why}'); J['auto_rs'] = True
                    try: C.cancel(pid)
                    except Exception: pass
                    try: C.free(); setattr(self, '_last_wf_h' if J.get('helper') else '_last_wf', None)
                    except Exception: pass
                    self.gen_restarted = getattr(self, 'gen_restarted', {}); n_ = self.gen_restarted.get(jid, 0)
                    self.gen_crs = getattr(self, 'gen_crs', set())
                    if J.get('auto_rs') and not J.get('restart') and n_ >= 1 and jid not in self.gen_crs and self.cfg.get('comfy_restart_stall') is not False and self.comfy_can() and not J.get('helper'):
                        self.gen_crs.add(jid); self.comfy_restart(f'#{jid} 清記憶體後又卡住')   # V0.3.72 第二次卡住：先重開 ComfyUI（多半是它的視窗卡住，例如跳出更新）再試，不算次數
                    else: self.gen_restarted[jid] = n_ + 1
                    J['requeue'] = True; J.pop('restart', None); raise InterruptedError
                if time.time() > dead: C.cancel(pid); raise comfy.ComfyError(f'超過 {self.cfg.get("gen_timeout_min")} 分鐘還沒好，先停掉')
                m = None
                if ws is not None:
                    try: m = ws.recv(1.0)
                    except Exception: ws.close(); ws = None
                else: time.sleep(1.0)
                if isinstance(m, dict) and (m.get('type') == '_preview' or (m.get('data') or {}).get('prompt_id') == pid):
                    if J.get('stall') and m.get('type') in ('progress', 'executing'): J.pop('stall', None)
                    act_t = J['act_t'] = time.time()
                if isinstance(m, dict) and m.get('type') == '_preview':
                    if started: J['_pv'] = (time.time(), m['data']['img'])   # 最新一張預覽（只放記憶體）
                    continue
                if isinstance(m, dict):
                    tp = m.get('type'); d = m.get('data') or {}; mine = d.get('prompt_id') in (None, pid)
                    if tp == 'status' and not started:
                        n = ((d.get('status') or {}).get('exec_info') or {}).get('queue_remaining')
                        if n: J['msg'] = pre + f'ComfyUI 排隊中（還有 {n} 個）'
                    elif tp == 'execution_start' and mine:
                        started = True; J['msg'] = pre + '開始跑…'
                        if not J.get('t_start'): J['t_start'] = time.time(); self.db.x('UPDATE gen_jobs SET t_start=? WHERE id=?', (J['t_start'], jid))
                    elif tp == 'execution_cached' and mine: cached.update(str(x) for x in (d.get('nodes') or []))
                    elif tp == 'executing' and mine and d.get('prompt_id') == pid:
                        started = True; J.setdefault('t_start', time.time()); now = time.time(); P_ = J.setdefault('_prof', {})
                        if J.get('_pn'): P_[J['_pn']] = P_.get(J['_pn'], 0) + now - J.get('_pt', now)   # 上一個節點花的時間（照節點類別加總）
                        J['_pn'] = (prompt.get(str(d.get('node'))) or {}).get('class_type') if d.get('node') is not None else None; J['_pt'] = now
                        if d.get('node') is None: fin = True
                        else:
                            J.setdefault('nseen', set()).add(str(d['node'])); J['ndone'] = len(J['nseen']) - 1; J['ncached'] = len(cached)   # 第幾個節點（算整體進度）
                            cls = (prompt.get(str(d['node'])) or {}).get('class_type', str(d['node'])); J['node'] = cls
                            if not J.get('max'): J['msg'] = pre + f'執行 {cls}…'
                    elif tp == 'progress' and mine:
                        v, mx = d.get('value') or 0, d.get('max') or 0
                        if mx: J['step'] = v; J['max'] = mx; J['pct'] = t['pct'] = round(v * 100 / mx); J['msg'] = pre + f'生成中 {v}／{mx} 步'
                    elif tp == 'execution_error' and mine:
                        raise comfy.ComfyError(comfy.mem_hint(f'{d.get("node_type", "")}：{d.get("exception_message", "執行錯誤")}'.strip('：')))
                    elif tp == 'execution_interrupted' and mine:
                        if J.get('cancel'): raise InterruptedError
                        raise comfy.ComfyError('ComfyUI 那邊中斷了這個工作')
                    elif tp == 'execution_success' and mine: fin = True
                if fin and not fin_t: fin_t = time.time()
                if fin or time.time() - last_h > (5 if ws is not None else 2):
                    last_h = time.time(); H = C.history(pid)
                    if H:
                        S = H.get('status') or {}
                        if S.get('status_str') == 'error':
                            em = next((x[1] for x in S.get('messages') or [] if isinstance(x, list) and len(x) > 1 and x[0] == 'execution_error'), {})
                            raise comfy.ComfyError(comfy.mem_hint(f'{em.get("node_type", "")}：{em.get("exception_message", "ComfyUI 執行失敗")}'.strip('：')))
                        if S.get('completed') or (H.get('outputs') and S.get('status_str') == 'success') or (H.get('outputs') and not S): break
                    if fin and not H and time.time() - fin_t > 30: raise comfy.ComfyError('ComfyUI 說做完了，但查不到結果')
            ok_end = True
            return H or {}, cached, (ws is not None or bool(cached)), t_sub
        finally:
            if ws is not None: ws.close()
            if J.get('pid') and not ok_end:               # 我們這邊失敗了：ComfyUI 那邊還在跑的要停掉，不然後面的工作要排在它後面等
                try: C.cancel(J['pid']); self.log.w(f'生圖：#{jid} 失敗，叫 ComfyUI 停掉還在跑的（prompt {J["pid"][:8]}）')
                except Exception: pass

    def shelf(self):
        """V0.5.03 📁 共用資料夾（見 shelf.py）."""
        s = self.__dict__.get('_shelf')
        if s is None:
            import shelf as _sh
            s = self._shelf = _sh.Shelf(self)
        return s

    # ---- V0.5.03 🦴 從照片抓出來的骨架圖：記它是哪張照片來的、關節在哪（歷史看得到、可以存進骨架庫）
    def pose_marks(self):
        try: j = json.loads((self.data / 'poseimg.json').read_text(encoding='utf-8')); return j if isinstance(j, dict) else {}
        except Exception: return {}

    def pose_mark(self, img, d):
        n = re.compile(r'[\w.\-]+'); P = d.get('P')
        if not (n.fullmatch(str(img or '')) and (self.data / 'inputs' / img).is_file()): raise comfy.ComfyError('找不到這張骨架圖')
        if not (isinstance(P, list) and len(P) == 18 and all(isinstance(q, list) and len(q) == 3 for q in P)): raise comfy.ComfyError('骨架資料不對')
        src = str(d.get('src') or ''); X = d.get('X') if isinstance(d.get('X'), dict) and len(json.dumps(d['X'])) < 20000 else {}
        with _HJ_LOCK:
            M = self.pose_marks(); M[img] = {'src': src if n.fullmatch(src) else '', 'P': [[round(float(v), 1) for v in q] for q in P], 'cw': int(d.get('cw') or 720), 'ch': int(d.get('ch') or 960), 'X': X, 't': time.time()}
            while len(M) > 3000: M.pop(next(iter(M)))
            p = self.data / 'poseimg.json'; t = p.with_suffix('.tmp'); t.write_text(json.dumps(M, ensure_ascii=False), encoding='utf-8'); os.replace(str(t), str(p)); self._pmk = {k: v.get('src') or '' for k, v in M.items()}

    def pose_srcs(self):
        """{骨架圖: 原照片}，給歷史紀錄用（放在記憶體裡，不用每次讀檔）."""
        if self.__dict__.get('_pmk') is None: self._pmk = {k: v.get('src') or '' for k, v in self.pose_marks().items()}
        return self._pmk

    def sd(self):
        """V0.4.29 ⚡ Stable 分頁（stable-diffusion.cpp，見 sdcpp.py）."""
        t = getattr(self, '_sd', None)
        if t is None:
            import sdcpp as _sd
            t = self._sd = _sd.SDCPP(self)
        return t

    def tg(self):
        """V0.4.14 Telegram 登入版下載（tg.py）."""
        t = getattr(self, '_tg', None)
        if t is None:
            import tg as _tg
            t = self._tg = _tg.TG(self)
        return t

    def igdl(self):
        """V0.3.35 📸 IG 下載（從 TikLive 搬過來，見 igdl.py）."""
        g = getattr(self, '_igdl', None)
        if g is None:
            import igdl as _ig
            g = self._igdl = _ig.IGDL(self)
        return g

    def _ffmpeg(self, name='ffmpeg'):
        for c in (self.root / f'{name}.exe', self.root / name, HERE.parent / f'{name}.exe'):
            if c.is_file(): return str(c)
        return shutil.which(name) or ''

    def video_last_frame(self, rel):
        """影片最後一格存成 inputs 裡的照片 → 檔名."""
        p = self.gen_file(rel); ff = self._ffmpeg()
        if p is None or not ff: raise comfy.ComfyError('取不到影片最後一格（沒有 ffmpeg？）')
        tmp = p.with_name(p.stem + '_last.png')
        procs.run([ff, '-v', 'error', '-y', '-sseof', '-0.2', '-i', str(p), '-frames:v', '1', '-update', '1', str(tmp)], capture_output=True, timeout=120, **({'creationflags': 0x08000000} if IS_WIN else {}))
        if not tmp.is_file(): raise comfy.ComfyError('取不到影片最後一格')
        try: return self.gen_save_input(tmp.read_bytes(), '長片接續')
        finally:
            try: tmp.unlink()
            except Exception: pass

    def video_first_frame(self, src):
        """影片第一格存成 inputs 裡的照片。手機錄的 MOV／HEVC／WEBM、開頭不是關鍵影格時，換幾種讀法；都失敗就把 ffmpeg 的原因留下來."""
        ff = self._ffmpeg(); p = Path(src)
        if p.suffix.lower() not in self.VIDEO_EXT and (self.data / 'inputs' / p.name).is_file(): p = self.data / 'inputs' / p.name
        elif not p.is_file() and (self.data / 'inputs' / Path(str(src)).name).is_file(): p = self.data / 'inputs' / Path(str(src)).name
        if not ff or not p.is_file(): raise comfy.ComfyError('取不到第一格（沒有 ffmpeg 或影片不見）')
        tmpd = Path(tempfile.mkdtemp()); err = ''
        tries = (['-i', str(p), '-map', '0:v:0', '-frames:v', '1'],
                 ['-ss', '0.1', '-i', str(p), '-map', '0:v:0', '-frames:v', '1'],
                 ['-i', str(p), '-vf', 'select=eq(n\\,0)', '-frames:v', '1'],
                 ['-i', str(p), '-map', '0:v:0', '-frames:v', '1', '-f', 'image2', '-vcodec', 'mjpeg'])
        try:
            for i, args in enumerate(tries):
                out = tmpd / ('first.jpg' if i == len(tries) - 1 else 'first.png')
                try: out.unlink()
                except Exception: pass
                r = procs.run([ff, '-v', 'error', '-y', *args, str(out)], capture_output=True, timeout=120, **({'creationflags': 0x08000000} if IS_WIN else {}))
                if out.is_file() and out.stat().st_size > 32: return self.gen_save_input(out.read_bytes(), '影片第一格')
                err = ((r.stderr or b'').decode('utf-8', 'replace') if isinstance(r.stderr, (bytes, bytearray)) else str(r.stderr or '')).strip() or err
            why = '；'.join(x.strip() for x in err.splitlines() if x.strip())[-180:]
            raise comfy.ComfyError('取不到第一格' + (f'：{why}' if why else ''))
        finally: shutil.rmtree(tmpd, ignore_errors=True)

    def video_split_secs(self, src, sec=5):
        """把影片切成大約 sec 秒一段，回 inputs 檔名."""
        ff = self._ffmpeg(); p = Path(src); vi = self.video_info(p)
        if not ff or not p.is_file(): raise comfy.ComfyError('切影片失敗（沒有 ffmpeg 或影片不見）')
        dur = float(vi.get('dur') or 0) or 1; out = []; t = 0.0; i = 0
        tmpd = Path(tempfile.mkdtemp())
        try:
            while t < dur - 0.05:
                i += 1; dst = tmpd / f's{i:02d}.mp4'
                procs.run([ff, '-v', 'error', '-y', '-ss', f'{t:.3f}', '-t', f'{sec:.3f}', '-i', str(p), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-an', str(dst)], capture_output=True, timeout=300, **({'creationflags': 0x08000000} if IS_WIN else {}))
                if dst.is_file() and dst.stat().st_size > 100: out.append(self.gen_save_input(dst.read_bytes(), f'分段{i}', f'seg{i}.mp4'))
                t += sec
            if not out: raise comfy.ComfyError('切影片失敗')
            return out
        finally: shutil.rmtree(tmpd, ignore_errors=True)

    def video_mux_copy(self, rel, orig):
        """把原影片聲音原樣拷回去（能 copy 就 copy）."""
        ff = self._ffmpeg(); p = self.gen_file(rel); src = self.data / 'inputs' / str(orig or '')
        if not ff or p is None or not src.is_file(): raise comfy.ComfyError('放回聲音失敗')
        out = p.with_name(p.stem + '_原聲.mp4'); kw = {'creationflags': 0x08000000} if IS_WIN else {}
        r = procs.run([ff, '-v', 'error', '-y', '-i', str(p), '-i', str(src), '-map', '0:v:0', '-map', '1:a:0?', '-c:v', 'copy', '-c:a', 'copy', '-shortest', str(out)], capture_output=True, timeout=600, **kw)
        if r.returncode or not out.is_file():
            r = procs.run([ff, '-v', 'error', '-y', '-i', str(p), '-i', str(src), '-map', '0:v:0', '-map', '1:a:0?', '-c:v', 'copy', '-c:a', 'aac', '-shortest', str(out)], capture_output=True, timeout=600, **kw)
        if r.returncode or not out.is_file(): raise comfy.ComfyError('放回聲音失敗')
        return str(out.relative_to(self.data)).replace('\\', '/')

    def _vcloth_cap_model(self, get):
        """衣服圖描述要用的文字模型：這台已經有的優先，都沒有就指定比較小的 4B（之後可以下載）。"""
        opts = None
        try:
            typ, spec = comfy._spec(get('CLIPLoader'), 'clip_name'); opts = typ if isinstance(typ, list) else (spec.get('options') if isinstance(spec, dict) and typ == 'COMBO' else None)
        except Exception: opts = None
        if isinstance(opts, list):
            for fn, typ in self.VCLOTH_CAP_MODELS:
                if fn in opts or self._model_alt(fn, opts): return (fn, typ)
        return self.VCLOTH_CAP_MODELS[0]

    def _vcloth_says_clothes(self, user, desc):
        """使用者自己打的字已經寫到衣服：描述裡的顏色和衣服種類，提示詞裡都有。"""
        u, d = str(user or '').lower(), str(desc or '').lower()
        cols = [c for c in self.VCLOTH_COLOUR if re.search(r'\b' + c + r'\b', d)]
        gars = [g for g in self.VCLOTH_GARMENT if re.search(r'\b' + g + r'\b', d)]
        return bool(cols and gars and any(c in u for c in cols) and any(g in u for g in gars))

    def vcloth_prompt(self, user, desc):
        """Lucy 提示詞。沒打字：用衣服描述組成固定句。有打字：描述已在句子裡、或顏色＋衣服種類都寫了，就用原本的；否則把描述接在後面。"""
        user = str(user or '').strip(); desc = re.sub(r'\s+', ' ', str(desc or '')).strip().strip('"')
        if not desc: return user or self.VCLOTH_PROMPT
        built = f'Change only the clothes to {desc.rstrip(".")}. {self.VCLOTH_KEEP}'
        if not user or user == self.VCLOTH_PROMPT or 'match the reference outfit' in user: return built
        if desc.lower() in user.lower() or self._vcloth_says_clothes(user, desc): return user
        return user.rstrip() + ' Change only the clothes to ' + desc.rstrip('.') + '.'

    def _hist_text(self, H):
        """ComfyUI history 裡 PreviewAny／Generate Text 寫出的字."""
        for o in ((H or {}).get('outputs') or {}).values():
            if not isinstance(o, dict): continue
            for k in ('text', 'result', 'string', 'generated_text'):
                v = o.get(k)
                if isinstance(v, list) and v and isinstance(v[0], str) and v[0].strip(): return v[0].strip()
                if isinstance(v, str) and v.strip(): return v.strip()
        return ''

    def _vcloth_caption(self, C, url, cloth, J, t, jid, t0):
        """用 ComfyUI 內建 Generate Text＋Qwen3-VL 看衣服圖，只回衣服描述。失敗回 ''，呼叫的人改用原本的提示詞。"""
        try:
            get = self._obj_info(C)
            if not get('TextGenerateV2') or not get('CLIPLoader') or not get('LoadImage'): return ''
            fn, typ = self._vcloth_cap_model(get)
            src = self.data / 'inputs' / cloth
            if not src.is_file(): return ''
            up = C.upload('cr_' + cloth, src.read_bytes())
            api = {
                '1': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': fn, 'type': typ, 'device': 'default'}},
                '2': {'class_type': 'LoadImage', 'inputs': {'image': up}},
                '3': {'class_type': 'TextGenerateV2', 'inputs': {'clip': ['1', 0], 'images.image1': ['2', 0], 'prompt': self.VCLOTH_CAP_ASK, 'max_length': 180, 'sampling_mode': 'off', 'thinking': False, 'use_default_template': True}},
            }
            if get('PreviewAny'): api['4'] = {'class_type': 'PreviewAny', 'inputs': {'source': ['3', 0]}}
            H, _c, _o, _ts = self._run_one(C, url, api, J, t, jid, t0)
            text = re.sub(r'\s+', ' ', self._hist_text(H)).strip()
            text = re.sub(r'<think>.*?</think>', '', text, flags=re.I | re.S).strip()
            if len(text) < 8 or text.lower() in ('none', 'n/a'): return ''
            return text[:400]
        except InterruptedError: raise
        except Exception:
            self.log.err('衣服圖描述'); return ''

    def _vcloth_one(self, C, url, wf, imgs, prompt, J, t, jid, t0):
        """跑一套現成流程，回 outputs 相對路徑."""
        up = []
        for x in imgs:
            src = self.data / 'inputs' / x
            if not src.is_file(): raise comfy.ComfyError('衣服圖不見了，請重新選一次' if not self.is_video_name(x) else '影片不見了，請重新選一次')
            up.append(C.upload('cr_' + x, src.read_bytes()))
        raw = self.gen_wf_load(wf); get_ = self._obj_info(C)
        api, _info = comfy.prepare(raw, up, prompt, '', J.get('seed') or -1, get_)   # V0.5.16 prepare 只回 (流程, 說明)，以前拆成三個值，第一格換衣服會炸
        H, _c, _o, _ts = self._run_one(C, url, api, J, t, jid, t0)
        od = self.data / 'outputs' / time.strftime('%Y%m%d'); od.mkdir(parents=True, exist_ok=True); outs = []
        for i, (fn, sub, tp) in enumerate(comfy.output_files(H)):
            data = C.view(fn, sub, tp); safe = re.sub(r'[^\w.\-]', '_', fn); p = od / f'{jid}_vc_{i}_{safe}'; p.write_bytes(data)
            outs.append(f'outputs/{od.name}/{p.name}')
        if not outs: raise comfy.ComfyError('跑完了但沒有輸出')
        return outs

    def _vcloth_run(self, C, url, J, t, jid, t0):
        """V0.5.13 影片換衣服：第一格用 Qwen 合併換衣服，每段約 5 秒用 Lucy 只換衣服，接起來、原聲拷回。整支在同一台跑（分段接續比較穩，不拆兩台平行）。"""
        try: L = [x for x in json.loads(J.get('imgs') or '[]') if x] or ([J['img']] if J.get('img') else [])
        except Exception: L = [J['img']] if J.get('img') else []
        vid = next((x for x in L if self.is_video_name(x)), ''); cloth = next((x for x in L if x and not self.is_video_name(x)), '')
        if not vid or not cloth: raise comfy.ComfyError('這個流程要一支影片和一張衣服圖')
        src = self.data / 'inputs' / Path(str(vid)).name   # 只收 inputs 裡的檔名；就算前面多了路徑也只拿檔名
        user_pr = (J.get('prompt') or '').strip()
        try:
            dur = self._vid_dur(vid); J['nseg'] = max(1, int((dur + 4.999) // 5)) if dur else 1
        except Exception: J['nseg'] = J.get('nseg') or 1
        J.setdefault('t_start', t0); self._vcloth_say(J, jid, '看衣服圖…')
        desc = self._vcloth_caption(C, url, cloth, J, t, jid, t0)
        if desc:
            J['vdesc'] = desc; self.log.w(f'生圖：#{jid} 衣服描述：{desc}')
            self._vcloth_say(J, jid, '衣服描述：' + desc)
        else:
            note = self.emsg('看不出衣服圖的內容，這次先照原本的提示詞換')
            J['vnote'] = note; self.log.w(f'生圖：#{jid} {note}')
            self._vcloth_say(J, jid, note)
        pr = self.vcloth_prompt(user_pr, desc)
        self._vcloth_say(J, jid, '取影片第一格…')
        frame = self.video_first_frame(src)
        self._vcloth_say(J, jid, '第一格換衣服…')
        try:
            still = self._vcloth_one(C, url, '兩張圖合併（Qwen 2.1 省顯存）', [frame, cloth], '讓圖1的人穿上圖2的衣服。衣服的款式、顏色、圖案、材質都要跟圖2一樣，自然合身；圖1人物的臉、五官、髮型、身材、姿勢和背景完全不變', J, t, jid, t0)
        except Exception as ex: raise comfy.ComfyError('第一格換衣服失敗：' + str(ex)[:300])
        if not still: raise comfy.ComfyError('第一格換衣服失敗：沒有圖')
        self._vcloth_say(J, jid, '切開影片…')
        segs_in = self.video_split_secs(src, 5); J['nseg'] = len(segs_in); done = []; J['seg_s'] = []
        for i, seg in enumerate(segs_in):
            J['seg'] = i + 1; J['seg_t0'] = time.time(); self._vcloth_say(J, jid, f'第 {i + 1}／{len(segs_in)} 段換衣服')
            try: self._dsp_gate(J, C, again=True)
            except TypeError: self._dsp_gate(J, C)
            try: got = self._vcloth_one(C, url, '👗 Lucy 只換衣服（測試）', [seg], pr, J, t, jid, t0)
            except Exception as ex: raise comfy.ComfyError(f'這一段換衣服失敗（第 {i + 1} 段）：' + str(ex)[:240])
            vid_out = next((x for x in got if self.is_video_name(x)), '')
            if not vid_out: raise comfy.ComfyError(f'這一段換衣服失敗（第 {i + 1} 段）：沒有影片')
            done.append(vid_out); J['seg_s'].append(max(0.1, time.time() - J['seg_t0']))
        self._vcloth_say(J, jid, '把每一段接起來…')
        fin = done[0] if len(done) == 1 else self.video_concat(done)
        self._vcloth_say(J, jid, '放回原本的聲音…')
        try: fin = self.video_mux_copy(fin, vid)
        except Exception as ex: raise comfy.ComfyError('放回聲音失敗：' + str(ex)[:200])
        self.log.w(f'生圖：#{jid} 影片換衣服完成：{len(done)} 段 → {fin}（第一格參考 {still[0]}）')
        return [fin]

    def video_concat(self, rels):
        """好幾段影片接成一支（同一個流程做的，格式一樣，直接接；接不起來就重新編碼）→ outputs 裡的相對路徑."""
        ff = self._ffmpeg(); P = [self.gen_file(r) for r in rels]
        if not ff or not all(P): raise comfy.ComfyError('接不起來（沒有 ffmpeg 或影片不見了）')
        out = P[-1].with_name(f'長片_{len(P)}段_{time.strftime("%H%M%S")}.mp4'); lst = out.with_suffix('.txt')
        lst.write_text(''.join(f"file '{str(x).replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'\n" for x in P), encoding='utf-8')
        kw = {'creationflags': 0x08000000} if IS_WIN else {}
        r = procs.run([ff, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(out)], capture_output=True, timeout=600, **kw)
        if r.returncode or not out.is_file():
            procs.run([ff, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(out)], capture_output=True, timeout=1200, **kw)
        try: lst.unlink()
        except Exception: pass
        if not out.is_file(): raise comfy.ComfyError('接影片失敗')
        return str(out.relative_to(self.data)).replace('\\', '/')

    def video_add_audio(self, rel, orig):
        """V0.4.56 長片接好後放回原影片的聲音（照影片長度截）→ 新檔的相對路徑；原影片沒有聲音就照舊."""
        ff = self._ffmpeg(); p = self.gen_file(rel); src = self.data / 'inputs' / str(orig or '')
        if not ff or p is None or not orig or not src.is_file(): return rel
        out = p.with_name(p.stem + '_有聲.mp4'); kw = {'creationflags': 0x08000000} if IS_WIN else {}
        r = procs.run([ff, '-v', 'error', '-y', '-i', str(p), '-i', str(src), '-map', '0:v:0', '-map', '1:a:0?', '-c:v', 'copy', '-c:a', 'aac', '-shortest', str(out)], capture_output=True, timeout=600, **kw)
        if r.returncode or not out.is_file(): return rel
        return str(out.relative_to(self.data)).replace('\\', '/')

    def gen_gif(self, rel, width=480, fps=12):
        """V0.2.92 影片 → GIF（LINE、聊天軟體可以直接動）：ffmpeg 兩段式調色盤，存在影片旁邊；做過就直接給."""
        p = self.gen_file(rel)
        if p is None or not self.is_video_name(p.name): raise comfy.ComfyError('找不到這支影片')
        ff = self._ffmpeg()
        if not ff: raise comfy.ComfyError('電腦上找不到 ffmpeg（影片功能需要它）')
        out = p.with_name(p.stem + f'_{int(width)}.gif')
        if not out.is_file():
            vf = f'fps={int(fps)},scale={int(width)}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=192[p];[b][p]paletteuse=dither=bayer:bayer_scale=4'
            r = procs.run([ff, '-v', 'error', '-y', '-i', str(p), '-vf', vf, '-loop', '0', str(out)], capture_output=True, timeout=300, **({'creationflags': 0x08000000} if IS_WIN else {}))
            if r.returncode or not out.is_file(): raise comfy.ComfyError('轉 GIF 失敗：' + (r.stderr.decode('utf-8', 'replace')[-200:] if r.stderr else ''))
        return str(out.relative_to(self.data)).replace('\\', '/')

    def _video_frames(self, path, start=0.0, dur=0.0):
        """影片有幾格、每秒幾格（ffprobe；沒有就回 (None, None)）。有設定「從第幾秒、只用幾秒」就照那段算."""
        fp = self._ffmpeg('ffprobe')
        if not fp: return None, None
        rc, out, _e = run([fp, '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets,r_frame_rate', '-of', 'json', str(path)], timeout=120)
        try:
            S = json.loads(out)['streams'][0]; n = int(S['nb_read_packets']); a, _, b = str(S['r_frame_rate']).partition('/'); fps = float(a) / float(b or 1)
        except Exception: return None, None
        n = max(0, n - int(round(float(start or 0) * fps)))
        if dur and dur > 0: n = min(n, int(float(dur) * fps))
        return n, fps

    # ---- 從影片挑格（電腦版用；手機版在瀏覽器裡直接截）
    SCAIL_NEUTRAL = ('The person from the reference image performs exactly the same movements as the person in the video. '
                     'Keep the original video\'s background, lighting and camera unchanged. Natural, smooth motion, high quality.')

    def _scail_fix(self, prompt, J, jid):
        """V0.4.30 影片換角色（SCAIL-2）：
        ①每一段的正向提示詞都換成你打的（沒打＝中性描述），不留範本的「蘋果園、拿蘋果」（第 2 段以後本來也會留著範本的字）
        ②去背找人的字「girl, handkerchief」（範本影片專用）→ 「person」
        ③拿掉範本的「第一段預覽」輸出，只留完整影片."""
        txt = (J.get('prompt') or '').strip() or self.SCAIL_NEUTRAL; n = 0
        for v in list(prompt.values()):
            if v.get('class_type') != 'WanSCAILToVideo': continue
            lk = (v.get('inputs') or {}).get('positive')
            src = prompt.get(str(lk[0])) if comfy.is_link(lk) else None
            if src and src.get('class_type') == 'CLIPTextEncode' and isinstance(src['inputs'].get('text'), str): src['inputs']['text'] = txt; n += 1
        m = 0
        for v in prompt.values():
            if v.get('class_type') == 'CLIPTextEncode' and str(v['inputs'].get('text', '')).strip().lower() == 'girl, handkerchief': v['inputs']['text'] = 'person'; m += 1
        SAVES = ('SaveVideo', 'VHS_VideoCombine', 'SaveWEBM', 'SaveAnimatedWEBP')
        def _anc(k, seen=None):
            seen = set() if seen is None else seen
            if k in seen or k not in prompt: return seen
            seen.add(k)
            for x in (prompt[k].get('inputs') or {}).values():
                if comfy.is_link(x): _anc(str(x[0]), seen)
            return seen
        sv = [k for k, v in prompt.items() if v.get('class_type') in SAVES]
        full = [k for k in sv if any(prompt[a].get('class_type') == 'BatchImagesNode' for a in _anc(k))]   # V0.4.33 完整影片＝接在「把每段接起來」後面的那個存檔
        prev = [k for k in sv if k not in full] if full else [k for k in sv if 'first seg' in str((prompt[k].get('_meta') or {}).get('title', '')).lower()]
        self.log.w(f'生圖：#{jid} 影片換角色：存影片的節點 {len(sv)} 個，完整那支 {full or "?"}，要拿掉的預覽 {prev or "無"}')
        if prev and len(sv) > len(prev):
            for k in prev: prompt.pop(k, None)
            keep = comfy.prune(prompt, [k for k, v in prompt.items() if v.get('class_type') in ('SaveVideo', 'VHS_VideoCombine', 'SaveImage', 'PreviewImage')])
            for k in [k for k in prompt if k not in keep]: prompt.pop(k, None)
        self.log.w(f'生圖：#{jid} 影片換角色：{n} 段的提示詞換成' + ('你打的' if (J.get('prompt') or '').strip() else '中性描述（保留原影片背景）') + (f'、找人的字改成 person' if m else '') + ('、拿掉第一段預覽' if prev else ''))

    def _to16(self, x, src, jid, fps=16):
        """影片轉成每秒 fps 格（16：影片換裝；24：Lucy）。已經是就不轉；轉過的留著下次用."""
        vi = self.video_info(src)
        if abs(vi['fps'] - fps) <= 0.6 or (fps == 16 and vi['fps'] <= 16.5): return x, src
        nx = Path(x).stem + f'_{fps}fps.mp4'; dst = self.data / 'inputs' / nx
        if not dst.is_file():
            ff = self._ffmpeg()
            if not ff: return x, src
            rc, out, err = run([ff, '-v', 'error', '-y', '-i', str(src), '-vf', f'fps={fps}', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(dst)], timeout=600)
            if rc != 0 or not dst.is_file(): raise RuntimeError((err or out)[-200:])
        self.log.w(f'生圖：#{jid} 原影片每秒 {vi["fps"]:.0f} 格 → 轉成 {fps} 格（{vi["dur"]:.1f} 秒，長度不變）')
        return nx, dst

    IA_NAME = '🗣 照聲音對嘴（LTX-2.3）'
    IA_PROMPT = ('The person in the image is talking to the camera with accurate lip-sync, natural facial expressions and small natural head and hand movements, '
                 'holding the product steady. Static camera, same person, same outfit, same background and lighting as the image.')

    def audio_dur(self, path):
        """聲音檔幾秒（ffprobe）."""
        fp = self._ffmpeg('ffprobe')
        if not fp: raise comfy.ComfyError('找不到 ffprobe.exe（放在程式資料夾，和 ffmpeg.exe 一起）')
        rc, out, err = run([fp, '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', str(path)], timeout=60)
        try: return float(json.loads(out)['format']['duration'])
        except Exception: raise comfy.ComfyError('讀不到這個聲音檔：' + (err or out)[-200:])

    def img_size(self, path):
        fp = self._ffmpeg('ffprobe')
        if not fp: return (1024, 1024)
        rc, out, err = run([fp, '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'json', str(path)], timeout=30)
        try: S = json.loads(out)['streams'][0]; return (int(S['width']), int(S['height']))
        except Exception: return (1024, 1024)

    @staticmethod
    def ia2v_dims(w, h, side=1024):
        """V0.4.47 LTX 對嘴：照照片比例，長邊 side（第一段用一半解析度算，再放大 2 倍），64 的倍數."""
        k = side / max(1, w, h); return max(256, int(w * k) // 64 * 64), max(256, int(h * k) // 64 * 64)

    def _ia2v_fix(self, prompt, wf, aname, dur, wh, jid):
        """V0.4.47 🗣 照聲音對嘴（LTX-2.3 ia2v）：聲音檔放進 LoadAudio、長度＝聲音長度（最多 cfg ia2v_max 秒）、寬高照照片比例、不用 AI 改寫提示詞."""
        T = {str(n.get('id')): str(n.get('title') or '') for n in (wf.get('nodes') or []) if isinstance(wf, dict)}
        mx = float(self.cfg.get('ia2v_max') or 12); d = round(min(max(1.0, dur), mx), 2)
        g = self.perf.gpu or {}; side = int(self.cfg.get('ia2v_side') or (1024 if (g.get('mem_t') or 12288) / 1024 <= 12.5 else 1280))
        W, H = self.ia2v_dims(*wh, side=side); n = 0
        for k, v in prompt.items():
            ins = v.get('inputs') or {}; c = v.get('class_type'); t = T.get(str(k), '').lower()
            if c == 'LoadAudio': ins['audio'] = aname; n += 1
            elif c == 'PrimitiveFloat' and 'duration' in t: ins['value'] = d
            elif c == 'PrimitiveInt' and t == 'width': ins['value'] = W
            elif c == 'PrimitiveInt' and t == 'height': ins['value'] = H
            elif c == 'PrimitiveBoolean' and 'enhance' in t: ins['value'] = False
        if not n: raise comfy.ComfyError('這個流程沒有「讀聲音」節點（LoadAudio）')
        self.log.w(f'生圖：#{jid} 照聲音對嘴：聲音 {dur:.1f} 秒' + (f'（只用前 {d:.0f} 秒）' if dur > d else '') + f'，影片 {W}×{H}')

    def tts_voices(self):
        """V0.4.47 Windows 內建語音（System.Speech）有哪些：[{name, lang}]."""
        if not IS_WIN: return []
        ps = "Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.GetInstalledVoices() | ForEach-Object { $_.VoiceInfo.Name + '|' + $_.VoiceInfo.Culture.Name }"
        try:
            o = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, timeout=40, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
            return [{'name': a, 'lang': b} for a, _, b in (x.strip().partition('|') for x in o.stdout.decode('utf-8', 'replace').splitlines()) if a and b]
        except Exception: return []

    TTS_LANG = {'zh': ('zh-TW', 'zh-CN', 'zh-HK'), 'en': ('en-US', 'en-GB'), 'ja': ('ja-JP',), 'ko': ('ko-KR',)}

    def tts(self, text, lang='zh', voice='', rate=0):
        """V0.4.47 電腦內建語音念稿 → 存成 WAV（inputs）→ (檔名, 秒數). 發音照字念，比 AI 自己講準，但聲音比較像機器."""
        if not IS_WIN: raise comfy.ComfyError('電腦內建語音只有 Windows 有')
        text = str(text or '').strip()[:1200]
        if not text: raise comfy.ComfyError('沒有稿子')
        V = self.tts_voices()
        if voice and not any(v['name'] == voice for v in V): voice = ''
        if not voice:
            pre = self.TTS_LANG.get(lang) or (lang,)
            voice = next((v['name'] for p in pre for v in V if v['lang'].lower() == p.lower()), '') or next((v['name'] for v in V if v['lang'].lower().startswith(pre[0][:2].lower())), '')
        if not voice: raise comfy.ComfyError(f'這台電腦沒有{ {"zh": "中文", "en": "英文", "ja": "日文", "ko": "韓文"}.get(lang, lang)}語音（Windows 設定 → 時間與語言 → 語音 → 新增語音）；或改用「上傳聲音檔」')
        nm = f'{time.strftime("%Y%m%d_%H%M%S")}_{uuid.uuid4().hex[:6]}_tts.wav'; dst = self.data / 'inputs' / nm
        tf = self.data / 'inputs' / (nm + '.txt'); tf.write_text(text, encoding='utf-8')
        q = lambda x: "'" + str(x).replace("'", "''") + "'"
        ps = (f"Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.SelectVoice({q(voice)}); $s.Rate={max(-10, min(10, int(rate or 0)))}; "
              f"$s.SetOutputToWaveFile({q(dst)}); $s.Speak([IO.File]::ReadAllText({q(tf)}, [Text.Encoding]::UTF8)); $s.Dispose()")
        try: o = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, timeout=120, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
        finally:
            try: tf.unlink()
            except Exception: pass
        if not dst.is_file() or dst.stat().st_size < 1000: raise comfy.ComfyError('念稿失敗：' + o.stderr.decode('utf-8', 'replace')[-200:])
        d = self.audio_dur(dst); self.log.w(f'生圖：電腦語音（{voice}）念好稿 {nm}（{d:.1f} 秒）'); return nm, d, voice

    LUCY_TAIL = 'Realistic fabric texture with natural folds, wrinkles and lighting that matches the scene.'

    UP_V = 'SeedVR2 影片放大（1080p）'

    def _svr_fix(self, prompt, vid, jid):
        """V0.4.57 SeedVR2 影片放大：長邊放到約 1920（cfg lucy_up_side）、最多 2 倍；切段算（12GB 不爆）；每秒格數照原影片."""
        vi = self.video_info(vid); tgt = int(self.cfg.get('lucy_up_side') or 1920); k = round(max(1.0, min(2.0, tgt / max(1, vi['w'], vi['h']))), 3)
        for key, v in prompt.items():
            c = v.get('class_type'); ins = v.get('inputs') or {}
            if c == 'ResizeImageMaskNode' and 'resize_type.multiplier' in ins and not comfy.is_link(ins['resize_type.multiplier']): ins['resize_type.multiplier'] = k
            elif c == 'PrimitiveBoolean' and not comfy.is_link(ins.get('value')) and any(comfy.is_link(x) and str(x[0]) == str(key) for v2 in prompt.values() if v2.get('class_type') == 'ComfySwitchNode' for x in (v2.get('inputs') or {}).values()): ins['value'] = True
            elif c == 'CreateVideo' and not comfy.is_link(ins.get('fps')): ins['fps'] = round(vi['fps'], 3)
        self.log.w(f'生圖：#{jid} SeedVR2 放大：{vi["w"]}×{vi["h"]} × {k} → 約 {int(vi["w"] * k)}×{int(vi["h"] * k)}，切段算')

    def _queue_up(self, jid, J, idx):
        """V0.4.57 Lucy 做好 → 自動排 SeedVR2 放大（流程沒有就從官方範本做一個）."""
        if not self.cfg.get('lucy_up', True): return
        try:
            if not any(w['name'] == self.UP_V for w in self.gen_workflows()): self.gen_from_template('utility_seedvr2_3b_int8_upscale_video', self.UP_V)
            inp = self.gen_reuse(jid, idx)
            nid = self.gen_add(self.UP_V, '', inp, '', 1, J.get('src') or '電腦', imgs=[inp])
            b0 = int(J.get('batch') or 0) or jid; self.db.x(f'UPDATE gen_jobs SET batch=? WHERE id IN ({",".join("?" * (len(nid) + 1))})', [b0, jid] + nid)
            self.log.w(f'生圖：#{jid} 👗 Lucy 做好了，接著 SeedVR2 放大到 1080p #{nid[0]}')
        except Exception as ex: self.log.w(f'生圖：#{jid} 排 SeedVR2 放大失敗（Lucy 的結果還在）：{ex}')

    LUCY_K = 5   # 長片：每段開頭放上一段結果的最後 5 格（Wan 的 VAE 一格＋四格一組 → 剛好兩個 latent 格）

    def _lucy_fix(self, prompt, vid, jid, seg=None, C=None):
        """V0.4.52 👗 Lucy Edit 1.1（Wan2.2 5B）：照影片比例、長邊照顯示卡（12GB：832）、最多 81 格（每秒 24 格約 3.4 秒）、
        提示詞：官方建議用 Change 開頭、20～30 個字描述材質／版型；只打中文短句就幫它包一下."""
        vi = self.video_info(vid); g = self.perf.gpu or {}; vram = (g.get('mem_t') or 12288) / 1024
        side = int(self.cfg.get('lucy_side') or 1280)                     # V0.4.57 預設 1280（Lucy 底下的 Wan2.2 5B 本來就是 720p）；設定可以選 832／1024
        cap = int(self.cfg.get('lucy_frames') or 81)
        w0, h0 = max(1, vi['w']), max(1, vi['h']); k = side / max(w0, h0)
        W, H = max(32, int(w0 * k) // 32 * 32), max(32, int(h0 * k) // 32 * 32)
        F = int(vi['frames']); n = min(cap, F); n = max(5, (n - 1) // 4 * 4 + 1)
        pos = comfy.analyze(prompt).get('pos'); K = self.LUCY_K; start = 0; nn = n
        if seg and isinstance(seg, dict) and seg.get('prev'):               # V0.4.56 長片第 2 段起：開頭接上一段結果的最後 K 格 → 衣服接得上，做完再把這 K 格切掉
            start = int(seg.get('start') or 0); nn = max(4, min(cap - K, F - start)); tot = (K + nn - 1) // 4 * 4 + 1; nn = tot - K
            pv = self.data / 'inputs' / str(seg['prev'])
            if not pv.is_file() or C is None: raise comfy.ComfyError('長片：上一段的結果不見了')
            pn = int(self.video_info(pv)['frames']); up = C.upload('cr_' + pv.name, pv.read_bytes())
            rs = next(k for k, v in prompt.items() if v.get('class_type') == 'ResizeImageMaskNode')
            enc = next(k for k, v in prompt.items() if v.get('class_type') == 'VAEEncode')
            cv = next(k for k, v in prompt.items() if v.get('class_type') == 'CreateVideo')
            T = lambda k, c, **i: prompt.__setitem__(k, {'class_type': c, 'inputs': i, '_meta': {'title': '長片：接上一段'}})
            T('ls_lv', 'LoadVideo', file=up); T('ls_gc', 'GetVideoComponents', video=['ls_lv', 0])
            T('ls_tail', 'ImageFromBatch', image=['ls_gc', 0], batch_index=max(0, pn - K), length=K)
            rsi = dict(prompt[rs]['inputs']); rsi['input'] = ['ls_tail', 0]; prompt['ls_rs'] = {'class_type': 'ResizeImageMaskNode', 'inputs': rsi}
            T('ls_cat', 'ImageBatch', image1=['ls_rs', 0], image2=[rs, 0]); prompt[enc]['inputs']['pixels'] = ['ls_cat', 0]
            T('ls_cut', 'ImageFromBatch', image=prompt[cv]['inputs']['images'], batch_index=K, length=nn); prompt[cv]['inputs']['images'] = ['ls_cut', 0]
            n = nn
        for key, v in prompt.items():
            c = v.get('class_type'); ins = v.get('inputs') or {}
            if c == 'ResizeImageMaskNode':
                ins['resize_type.width'], ins['resize_type.height'] = W, H
                if ins.get('scale_method') == 'center': ins['scale_method'] = 'lanczos'
            elif c == 'ImageFromBatch' and key not in ('ls_tail', 'ls_cut') and not comfy.is_link(ins.get('length')): ins['length'] = n; ins['batch_index'] = start
            elif c == 'CreateVideo' and not comfy.is_link(ins.get('fps')): ins['fps'] = round(vi['fps'], 3)
        if pos and isinstance(prompt[pos[0]]['inputs'].get(pos[1]), str):
            t = prompt[pos[0]]['inputs'][pos[1]].strip().rstrip('。.')
            if t and not re.match(r'(change|replace|add|remove|transform|make|turn)\b', t, re.I): t = f'Change the outfit of the person: {t}'
            if t and 'fabric texture' not in t: t += '. ' + self.LUCY_TAIL
            prompt[pos[0]]['inputs'][pos[1]] = t
        self.log.w(f'生圖：#{jid} 👗 Lucy：顯示卡 {vram:.0f}GB → {W}×{H}、{n} 格（{n / max(1, vi["fps"]):.1f} 秒）；原影片 {w0}×{h0}' + (f'；長片從第 {start} 格（{start / 24:.1f} 秒）接著做' if start else ''))
        return {'F': F, 'n': n, 'start': start}

    def _capy_fix(self, prompt, vid, jid, info=None):
        """V0.4.41 影片換裝（Capybara）：範本是 960×960、121 格（給大顯示卡）。3060 12GB 會在 CLIPVisionEncode 爆顯存（一次吃整支影片）。
        → 長邊照顯示卡縮（12GB：640）、保持影片比例（不裁成正方形）、格數照影片長度（12GB 最多 65 格＝16 格／秒 4 秒）、輸出每秒格數＝影片的."""
        vi = self.video_info(vid); g = self.perf.gpu or {}; vram = (g.get('mem_t') or 12288) / 1024
        side = int(self.cfg.get('vedit_side') or (640 if vram <= 12.5 else 832 if vram <= 16.5 else 960))
        cap = int(self.cfg.get('vedit_frames') or (65 if vram <= 12.5 else 97 if vram <= 16.5 else 121))
        w0, h0 = max(1, vi['w']), max(1, vi['h']); k = side / max(w0, h0)
        W, H = max(16, int(w0 * k) // 16 * 16), max(16, int(h0 * k) // 16 * 16)
        n = min(cap, int(vi['frames'])); n = max(5, (n - 1) // 4 * 4 + 1)
        for v in prompt.values():
            c = v.get('class_type'); ins = v.get('inputs') or {}
            if c == 'HunyuanVideo15ImageToVideo':
                if not comfy.is_link(ins.get('length')): ins['length'] = n
                for key, val in (('width', W), ('height', H)):
                    x = ins.get(key)
                    if comfy.is_link(x) and prompt.get(str(x[0]), {}).get('class_type') == 'PrimitiveInt': prompt[str(x[0])]['inputs']['value'] = val
                    elif not comfy.is_link(x): ins[key] = val
            elif c == 'ImageFromBatch' and not comfy.is_link(ins.get('length')): ins['length'] = n
            elif c == 'CreateVideo' and not comfy.is_link(ins.get('fps')): ins['fps'] = round(vi['fps'], 3)
        self.log.w(f'生圖：#{jid} 影片換裝：顯示卡 {vram:.0f}GB → {W}×{H}、{n} 格（{n / max(1, vi["fps"]):.1f} 秒）、每秒 {vi["fps"]:.0f} 格；原影片 {w0}×{h0}、{vi["frames"]} 格')
        pos = comfy.analyze(prompt).get('pos'); pv = prompt.get(str(pos[0]), {}).get('inputs', {}) if pos else {}
        utxt = pv.get(pos[1]) if pos and isinstance(pv.get(pos[1]), str) else ''
        if self.cfg.get('vedit_keep', False):   # V0.4.51 你看過：遮罩貼回去的邊很難看 → 先關掉（設定 vedit_keep 可以再開）
            try: self._keep_parts(prompt, jid, utxt, info)
            except Exception as ex: self.log.w(f'生圖：#{jid} 影片換裝：貼回原本的臉和手失敗（照原本的跑）：{ex}')
        if utxt.strip() and 'fabric texture' not in utxt:                    # V0.4.50 布料質感：加一句寫實布料的描述（提示詞是中文也可以）
            pv[pos[1]] = utxt.rstrip('。. ') + '. Photorealistic, realistic fabric texture with natural folds, wrinkles and lighting matching the scene.'

    VEDIT_FACE_RE = re.compile(r'眼鏡|墨鏡|妝|口紅|帽|耳環|口罩|鬍|髮|頭|臉|表情|\b(glasses|sunglasses|makeup|lipstick|hats?|caps?|earrings?|mask|beard|hair|head|face|smile)\b', re.I)
    VEDIT_HAND_RE = re.compile(r'手套|戒指|指甲|手錶|手鍊|手環|手上|手裡|手拿|拿著|\b(gloves?|rings?|nails?|watch|bracelets?|hands?|holding)\b', re.I)

    def _keep_parts(self, prompt, jid, txt='', info=None):
        """V0.4.50 影片換裝：衣服換好之後，把原影片的臉和手貼回去（SAM3 找臉、手 → 邊緣柔化 → 原影片那幾塊蓋回去）。
        影片模型會整張重畫，臉和手指常常變得不像；背景本來就不會變。提示詞有要改臉／手（眼鏡、帽子、戒指、手套…）就不貼那個部位."""
        cv = next((k for k, v in prompt.items() if v.get('class_type') == 'CreateVideo' and comfy.is_link((v.get('inputs') or {}).get('images'))), None)
        rs = next((k for k, v in prompt.items() if v.get('class_type') == 'ResizeImageMaskNode' and comfy.is_link((v.get('inputs') or {}).get('input'))
                   and prompt.get(str(v['inputs']['input'][0]), {}).get('class_type') == 'ImageFromBatch'), None)
        if not cv or not rs: return
        sam = 'sam3.1_multiplex_fp16.safetensors'
        if info:
            try:
                ch = ((info('CheckpointLoaderSimple') or {}).get('input') or {}).get('required', {}).get('ckpt_name', [[]])[0]
                if isinstance(ch, list) and ch and sam not in ch: self.log.w(f'生圖：#{jid} 影片換裝：沒有 SAM3 模型（{sam}），這次不貼回原本的臉和手'); return
            except Exception: pass
        parts = [w for w, rx in (('face', self.VEDIT_FACE_RE), ('hand', self.VEDIT_HAND_RE)) if not rx.search(txt)]
        if not parts: self.log.w(f'生圖：#{jid} 影片換裝：提示詞有改到臉和手，不貼回原本的'); return
        gen = prompt[cv]['inputs']['images']; P = lambda k, c, **i: prompt.__setitem__(k, {'class_type': c, 'inputs': i, '_meta': {'title': '保留原本的臉和手'}})
        P('kp_sam', 'CheckpointLoaderSimple', ckpt_name=sam)
        P('kp_txt', 'CLIPTextEncode', clip=['kp_sam', 1], text=', '.join(parts))
        P('kp_det', 'SAM3_Detect', model=['kp_sam', 0], image=[rs, 0], conditioning=['kp_txt', 0], threshold=0.35, refine_iterations=2, individual_masks=False)
        P('kp_grow', 'GrowMask', mask=['kp_det', 0], expand=int(self.cfg.get('vedit_keep_grow') or 6), tapered_corners=True)
        P('kp_mi', 'MaskToImage', mask=['kp_grow', 0]); P('kp_blur', 'ImageBlur', image=['kp_mi', 0], blur_radius=6, sigma=2.5)
        P('kp_m', 'ImageToMask', image=['kp_blur', 0], channel='red')
        P('kp_mix', 'ImageCompositeMasked', destination=gen, source=[rs, 0], x=0, y=0, resize_source=True, mask=['kp_m', 0])
        prompt[cv]['inputs']['images'] = ['kp_mix', 0]
        self.log.w(f'生圖：#{jid} 影片換裝：換好後把原影片的' + '、'.join({'face': '臉', 'hand': '手'}[w] for w in parts) + '貼回去（SAM3 找位置，邊緣柔化）')


    def stage_prompt(self, line, lang='en', place='', tr=False, i2va=False):
        """V0.4.42 🎤 產品介紹：一段台詞 → H3 臉穩定版的完整提示詞（對嘴講話、手上拿著產品、聲音是現場收音）."""
        L = {'en': 'English', 'zh': 'Mandarin Chinese', 'tw': 'Taiwanese-accented Mandarin Chinese', 'ja': 'Japanese', 'ko': 'Korean'}.get(lang, 'English')
        q = str(line).strip().replace('"', "'")
        if tr: q = f'(a natural, fluent {L} translation of this line) {q}'   # 沒填這個語言的稿：叫模型自己翻（實驗，不保證準）
        where = place or 'on a large keynote stage with a big screen behind and spotlights'
        if i2va:                                                             # V0.4.46 FastH3（I2VA 格式，沒有 subject_definitions）
            return ('For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.\n\n'
                    f'integrated_multimodal_description: [Shot 1] Live-action, static medium shot. The person shown in <Picture 1> stands {where}, holding the product in one hand, '
                    f'looks at the audience, holds up the product, makes natural presenter hand gestures with the free hand, and says in {L} with accurate lip-sync and a confident, friendly tone: "{q}". '
                    'The video starts exactly from <Picture 1>: keep the same face, hairstyle, outfit, product shape, color and logo, background and lighting. One continuous shot, no new people, no on-screen text.\n'
                    f'overall_soundscape: Clear close-microphone speech in {L}: "{q}", with light room reverb.\nnon_diegetic_music: N/A')
        return ('subject_definitions:\n<Subject 1> is the person in <Picture 1>.\n<Picture 1> is the first frame of [Shot 1].\n\n'
                f'summary:\n[keyframe completion + reference generation] The video starts exactly from <Picture 1>. <Subject 1> stands {where}, holding the product in one hand, '
                f'and presents it to the audience, speaking in {L}.\n\n'
                "retention_analysis:\n<Subject 1> (appears in [Shot 1]): fully_preserved - <Subject 1>'s face, facial identity, hairstyle, skin tone and outfit stay exactly the same as in <Picture 1>. "
                "The product in <Subject 1>'s hand keeps exactly the same shape, color, logo and details as in <Picture 1>.\n<Picture 1> ([Shot 1] first frame): fully_preserved - background and lighting.\n\n"
                f'detailed_description:\n[Shot 1] Static medium shot. <Subject 1> looks at the audience, holds up the product, makes natural presenter hand gestures with the free hand, '
                f'and says in {L} with accurate lip-sync and a confident, friendly tone: "{q}". No cuts, no new people, no on-screen text.\n\n'
                f'overall_soundscape:\nClear close-microphone speech of <Subject 1> in {L}: "{q}", with a light large-hall reverb and faint audience ambience.\n\n'
                'non_diegetic_music:\nN/A')

    def blank_prompt(self, name):
        """V0.4.34 沒打提示詞時要送什麼：照流程名稱給一句中性描述（保持照片原樣），看不出來就留白——不用範本自己的預設字（那些都是範本例子，不是你要的）."""
        n = str(name or '')
        if re.search(r'照著.*跳|Animate', n, re.I): return self.ANIM2_NEUTRAL
        if re.search(r'換角色|換掉影片裡的人|SCAIL', n, re.I): return self.SCAIL_NEUTRAL
        if re.search(r'動起來|變影片|圖生影片|首尾|i2v|image.?to.?video|FLF', n, re.I):
            return 'Natural, gentle motion. Keep the person, face, clothing and background from the image unchanged. Stable camera.'
        return ''

    ANIM2_NEUTRAL = ('Character appearance description: the character in the reference image, keep the same face, body, fur or hair, and clothing exactly. '
                     'Background description: keep the background of the reference image.')
    ANIM2_POSE = 'a reference video of the character performing the movements'

    def _anim2_fix(self, prompt, J, jid):
        """V0.4.34 照片照著影片跳（Wan Animate 2）：沒打字就不要用範本的「公仔街舞、下雨霓虹街」；描述動作影片的那句（範本寫穿制服的小貓）改成中性."""
        txt = (J.get('prompt') or '').strip() or self.ANIM2_NEUTRAL; n = m = 0
        def _set(lk, val):
            src = prompt.get(str(lk[0])) if comfy.is_link(lk) else None
            if not src: return 0
            if src.get('class_type') == 'CLIPTextEncode':
                t = src['inputs'].get('text')
                if comfy.is_link(t):
                    up = prompt.get(str(t[0]))
                    if up and 'value' in up.get('inputs', {}): up['inputs']['value'] = val; return 1
                    return 0
                src['inputs']['text'] = val; return 1
            return 0
        for v in prompt.values():
            if v.get('class_type') != 'WanAnimate2ToVideo': continue
            ins = v.get('inputs') or {}
            n += _set(ins.get('positive'), txt)
            if 'positive_pose' in ins: m += _set(ins.get('positive_pose'), self.ANIM2_POSE)
        self.log.w(f'生圖：#{jid} 照著跳：{n} 個提示詞換成' + ('你打的' if (J.get('prompt') or '').strip() else '中性描述（照片的人和背景）') + (f'、{m} 個動作影片描述改中性' if m else ''))

    def video_info(self, path):
        """影片：共幾格、每秒幾格、長度（秒）、寬高。沒有 ffprobe 會丟錯."""
        fp = self._ffmpeg('ffprobe')
        if not fp: raise comfy.ComfyError('找不到 ffprobe.exe（放在程式資料夾，和 ffmpeg.exe 一起）')
        rc, out, err = run([fp, '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets,r_frame_rate,width,height:format=duration', '-of', 'json', str(path)], timeout=180)
        try:
            J = json.loads(out); S = J['streams'][0]; a, _, b = str(S['r_frame_rate']).partition('/')
            return {'frames': int(S['nb_read_packets']), 'fps': float(a) / float(b or 1), 'dur': float((J.get('format') or {}).get('duration') or 0), 'w': int(S.get('width') or 0), 'h': int(S.get('height') or 0)}
        except Exception: raise comfy.ComfyError('讀不到這支影片：' + (err or out)[-200:])

    def video_frame(self, path, n, fps, side=960):
        """第 n 格（從 0 算）→ JPG bytes，拿來預覽（用時間跳，快）."""
        ff = self._ffmpeg()
        if not ff: raise comfy.ComfyError('找不到 ffmpeg.exe')
        t = max(0.0, (int(n) + 0.5) / max(1e-6, float(fps)))
        p = procs.run([ff, '-v', 'error', '-ss', f'{t:.4f}', '-i', str(path), '-frames:v', '1', '-vf', f"scale='min({side},iw)':-2", '-q:v', '3', '-f', 'image2pipe', '-vcodec', 'mjpeg', '-'],
                           capture_output=True, timeout=60, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
        if not p.stdout: raise comfy.ComfyError('這一格讀不到：' + p.stderr.decode('utf-8', 'replace')[-200:])
        return p.stdout

    def video_extract(self, path, frames):
        """把指定的第幾格（從 0 算）原尺寸存成 JPG 放進照片資料夾，回傳檔名（照 frames 的順序）。用 select 一格一格對，保證是那一格."""
        ff = self._ffmpeg()
        if not ff: raise comfy.ComfyError('找不到 ffmpeg.exe')
        F = sorted({max(0, int(x)) for x in frames})[:200]
        if not F: return []
        tmp = self.data / 'inputs' / f'_frames_{uuid.uuid4().hex[:6]}'; tmp.mkdir(parents=True, exist_ok=True)
        try:
            sel = '+'.join(f'eq(n\\,{x})' for x in F)
            rc, _o, err = run([ff, '-v', 'error', '-i', str(path), '-vf', f"select='{sel}'", '-vsync', '0', '-q:v', '2', str(tmp / '%04d.jpg')], timeout=900)
            got = sorted(tmp.glob('*.jpg'))
            if not got: raise comfy.ComfyError('取不出來：' + err[-200:])
            out = [self.gen_save_input(g.read_bytes(), f'{Path(path).name} 第 {x} 格', f'f{x:04d}') for x, g in zip(F, got)]
            self.log.w(f'生圖：從影片 {Path(path).name} 取了 {len(out)} 格：{F}'); return out
        finally: shutil.rmtree(tmp, ignore_errors=True)

    def _run_segments(self, C, url, prompt0, J, t, jid, t0, od, vid_local):
        """影片換主角（Wan Animate 2）：每段 length 格，第 2 段起用上一段最後一格接續（continue_motion），
        最後用 FFmpeg 接起來、放回原影片的聲音。ComfyUI 還沒有原生的迴圈節點，所以由這個程式一段一段送."""
        anim = next(k for k, v in prompt0.items() if v.get('class_type') == 'WanAnimate2ToVideo')
        L = int(prompt0[anim]['inputs'].get('length') or 81)
        sl = next((v['inputs'] for v in prompt0.values() if v.get('class_type') == 'Video Slice'), {})
        start = float(sl.get('start_time') or 0); dur = float(sl.get('duration') or 0)
        F, fps = self._video_frames(vid_local, start, dur) if vid_local else (None, None)
        nseg = (1 + -(-max(0, F - L) // max(1, L - 1))) if F else None
        J['nseg'] = nseg; segs = []; prev = ''; off = 0; first_cached = None; t_sub0 = 0
        self.log.w(f'生圖：#{jid} 影片分段：{F or "?"} 格、每段 {L} 格 → {nseg or "?"} 段')
        RS = self.__dict__.setdefault('_seg_res', {}); R0 = RS.pop(jid, None); k0 = 0
        if R0 and R0['url'] == url and R0['L'] == L and all(x.is_file() for x in R0['segs']):   # V0.4.88 🚦 上次做到一半讓位給別的 → 從停的那一段接著做
            k0 = R0['k']; prompt0 = R0['prompt0']; segs = list(R0['segs']); off = R0['off']; first_cached = R0['fc']; tseg = time.time()
            prev = C.upload(f'cr_last_{jid}_{k0:02d}.png', R0['png']); self.log.w(f'生圖：#{jid} 從第 {k0 + 1} 段接著做')
        for k in range(k0, nseg or 80):
            J['seg'] = k + 1; p = json.loads(json.dumps(prompt0)); p[anim]['inputs']['video_frame_offset'] = off
            if prev: p['9900'] = {'class_type': 'LoadImage', 'inputs': {'image': prev}}; p[anim]['inputs']['continue_motion'] = ['9900', 0]
            if k > k0:
                self._dsp_rest(J, time.time() - tseg)
                try: self._dsp_gate(J, C, again=True)
                except InterruptedError:
                    if J.get('requeue') and not J.get('cancel') and len(RS) < 5: RS[jid] = {'url': url, 'L': L, 'k': k, 'prompt0': prompt0, 'segs': list(segs), 'off': off, 'fc': first_cached, 'png': png}
                    raise
            tseg = time.time()
            try: H, cached, okc, t_sub = self._run_one(C, url, p, J, t, jid, t0)
            except comfy.ComfyError as ex:
                if k and 'nothing left to read' in str(ex): break                # 不知道總格數時：讀到影片尾巴就停
                raise
            if first_cached is None: first_cached = (cached, okc, t_sub)
            vids = []; last = None
            for fn, sub, tp in comfy.output_files(H):
                if re.search(r'\.(mp4|webm|mov|mkv)$', fn, re.I): vids.append((fn, sub, tp))
                elif re.search(r'\.(png|jpg|webp)$', fn, re.I): last = (fn, sub, tp)
            if not vids: raise comfy.ComfyError(f'第 {k + 1} 段跑完了但沒有影片輸出')
            sp = od / f'{jid}_seg{k + 1:02d}.mp4'; sp.write_bytes(C.view(*vids[0])); segs.append(sp)
            eff = max(0, off - 1) if prev else off; off = eff + L                  # 下一段從哪一格開始讀動作影片（跟節點自己算的一樣）
            if F and off >= F: break
            if not last: break
            J['msg'] = f'第 {k + 1} 段好了，準備下一段…'; png = C.view(*last); prev = C.upload(f'cr_last_{jid}_{k + 1:02d}.png', png)
        J['msg'] = '把每一段接起來…'; ff = self._ffmpeg()
        if len(segs) == 1 and not ff: return [segs[0]], first_cached
        if not ff:
            self.log.w(f'生圖：#{jid} 找不到 FFmpeg，給你 {len(segs)} 段分開的影片'); return segs, first_cached
        lst = od / f'{jid}_list.txt'; lst.write_text(''.join(f"file '{x.as_posix()}'\n" for x in segs), encoding='utf-8')
        out = od / f'{jid}_final.mp4'
        cmd = [ff, '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst)]
        if vid_local:
            if start: cmd += ['-ss', f'{start:.3f}']
            cmd += ['-i', str(vid_local)]
        cmd += ['-map', '0:v:0'] + (['-map', '1:a:0?'] if vid_local else []) + ['-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k']
        if F and fps: cmd += ['-t', f'{F / fps:.3f}']
        cmd += ['-shortest', '-movflags', '+faststart', str(out)]
        rc, _o, er = run(cmd, timeout=3600, prio='below')
        try: lst.unlink()
        except Exception: pass
        if rc != 0 or not out.is_file():
            self.log.w(f'生圖：#{jid} 接影片失敗（給你分開的 {len(segs)} 段）：{er[-400:]}'); return segs, first_cached
        for x in segs:                                                          # 接好了，分段的檔搬到 _segments（留著，需要可以找）
            try: (od / '_segments').mkdir(exist_ok=True); os.replace(str(x), str(od / '_segments' / x.name))
            except Exception: pass
        return [out], first_cached

    def joblog_path(self, jid):
        return self.data / 'joblogs' / f'job_{int(jid)}.txt'

    def _joblog_start(self, J):
        """V0.4.33 每個生圖工作一份紀錄（Data\\joblogs\\job_編號.txt）：設定、這段時間的所有紀錄，每 5 秒記一次 CPU、記憶體、借 SSD 多少、顯示卡、顯存、跑到哪一步。
        卡住、很慢的時候把這份傳給 Claude 就看得出卡在哪."""
        jid = J['id']; p = self.joblog_path(jid); p.parent.mkdir(parents=True, exist_ok=True)
        try:
            old = sorted(p.parent.glob('job_*.txt'), key=lambda x: x.stat().st_mtime)[:-150]
            for o in old: o.unlink()
        except Exception: pass
        st = {'stop': False, 'p': p, 'lock': threading.Lock(), 't0': time.time(), 'S': [], 'err': 0}
        def w(line):                                                         # V0.4.55 每行打開→寫→關（之前一直開著的檔，在 Windows 上後面的行都沒寫進去）；寫失敗會記在 LOG
            with st['lock']:
                try:
                    with open(p, 'a', encoding='utf-8', errors='replace') as fh: fh.write(line + '\n')
                except Exception as ex:
                    st['err'] += 1
                    if st['err'] <= 3:
                        try:
                            with open(self.log.d / 'app_log.txt', 'a', encoding='utf-8') as fh2: fh2.write(f'[{now_s()}] 工作紀錄寫不進去 #{jid}：{type(ex).__name__}: {ex}\n')
                        except Exception: pass
        g = self.perf.gpu or {}; gb = lambda b: f'{(b or 0) / 1e9:.1f}'
        w(f'===== #{jid} 開始 {now_s()}　ComfyRemote V{self.version} =====')
        w(f'流程：{J.get("wf")}')
        w(f'提示詞：{(J.get("prompt") or "")[:300]}')
        w(f'照片／影片：{J.get("imgs") or J.get("img") or ""}　參數：{J.get("params") or "{}"}')
        w(f'電腦：記憶體 {gb(self.perf.ram_total)} GB　顯示卡 {g.get("name", "?")} 顯存 {(g.get("mem_t") or 0) / 1024:.1f} GB　驅動 {g.get("drv", "?")}')
        w('欄位：時間 經過 | 進度 | CPU | 記憶體 已用/總共 | 認可（超過記憶體＝在借 SSD） | 顯示卡使用率 | 顯存 已用/總共 | 溫度')
        st['tap'] = lambda line: w('  ' + line)
        try:                                                                 # V0.4.56 找到了：熱更新後 LOG 還是舊的那個（沒有 taps）→ 這裡出錯，整個紀錄就只剩開頭
            if not isinstance(getattr(self.log, 'taps', None), list): self.log.taps = []
            self.log.taps.append(st['tap'])
        except Exception as ex: w(f'（過程紀錄抄不到：{type(ex).__name__}: {ex}；重開 ComfyRemote 一次就會有）')
        def loop():
            while not st['stop']:
                try:
                    P = self.perf; g = P.gpu or {}; e = int(time.time() - st['t0'])
                    nd = J.get('node') or ''; stp = f' {J.get("step")}/{J.get("max")}步' if J.get('max') else ''
                    w(f'[{time.strftime("%H:%M:%S")}] +{e // 60:02d}:{e % 60:02d} | {J.get("pct", "")}% {nd}{stp} | CPU {P.cpu:.0f}% | 記憶體 {gb(P.ram_used)}/{gb(P.ram_total)} GB | '
                      f'認可 {gb(P.commit_used)}/{gb(P.commit_total)} GB{"（借 SSD " + gb(P.commit_used - P.ram_total) + " GB）" if P.commit_used > P.ram_total > 0 else ""} | '
                      f'GPU {g.get("util", "?")}% | 顯存 {(g.get("mem") or 0) / 1024:.1f}/{(g.get("mem_t") or 0) / 1024:.1f} GB | {g.get("temp", "?")}°C')
                    st['S'].append({'e': e, 'gu': g.get('util'), 'vm': g.get('mem'), 'vt': g.get('mem_t'), 'tp': g.get('temp'), 'cpu': P.cpu,
                                    'sw': max(0.0, (P.commit_used - P.ram_total) / 1e9) if P.commit_used and P.ram_total else 0.0, 'nd': nd})
                except Exception as ex:                                      # V0.4.55 這一行出錯也寫出來（之前整段吞掉，紀錄就只剩開頭）
                    st['lerr'] = st.get('lerr', 0) + 1
                    if st['lerr'] <= 3: w(f'[{time.strftime("%H:%M:%S")}] （這一筆讀不到：{type(ex).__name__}: {ex}）')
                for _ in range(5):
                    if st['stop']: break
                    time.sleep(1)
        threading.Thread(target=loop, name='JobLog', daemon=True).start(); return st

    @staticmethod
    def joblog_diag(S, msg='', argv=None):
        """V0.4.48 🩺 每 5 秒的紀錄 → 一句話說慢在哪（借 SSD、顯示卡在等、顯存滿、太熱、最久的一步）。跑不到 1 分鐘不說."""
        S = [x for x in S or [] if isinstance(x, dict)]; A = [str(a) for a in (argv or [])]; m = str(msg or '').lower(); tips = []
        oom = any(k in m for k in ('out of memory', 'outofmemory', 'oom', 'allocation on device', 'cuda error: out'))   # V0.4.49 💡 照 2026 新版 ComfyUI（Dynamic VRAM）的建議
        if oom and '--disable-pinned-memory' not in A: tips.append('💡 顯存不夠（OOM）：官方建議先在 ComfyUI 的啟動參數加 --disable-pinned-memory（速度幾乎不變）')
        bad = [f for f in ('--highvram', '--novram', '--gpu-only', '--disable-dynamic-vram', '--disable-fast-disk') if f in A]
        if bad: tips.append(f'⚠ ComfyUI 啟動參數有 {" ".join(bad)}：新版 ComfyUI 這樣會關掉 Dynamic VRAM／SSD 直讀，12GB＋32GB 反而變慢，建議拿掉')
        if len(S) < 12 or (S[-1].get('e') or 0) < 60: return '；'.join(tips)
        n = len(S); out = []; R = S[min(6, n - 1):] or S                    # 前 30 秒多半在載入，不算「顯示卡在等」
        num = lambda v: v if isinstance(v, (int, float)) else None
        sw = [x.get('sw') or 0 for x in S]; swm = max(sw); swp = sum(1 for v in sw if v > 0.5) / n
        gu = [num(x.get('gu')) for x in R]; gu = [v for v in gu if v is not None]
        idle = sum(1 for v in gu if v < 25) / len(gu) if gu else 0
        vf = [x for x in S if num(x.get('vm')) and num(x.get('vt'))]; full = sum(1 for x in vf if x['vm'] >= 0.95 * x['vt']) / len(vf) if vf else 0
        tp = max([num(x.get('tp')) or 0 for x in S]); cpu = [num(x.get('cpu')) or 0 for x in R]
        if swm >= 1: out.append(f'💾 借 SSD 最多 {swm:.0f} GB（{swp * 100:.0f}% 的時間）：記憶體不夠，模型在硬碟搬來搬去，會慢很多')
        if idle >= 0.35: out.append(f'⏳ 顯示卡有 {idle * 100:.0f}% 的時間在等' + ('（多半是在借 SSD 搬模型）' if swm >= 1 else '（在載入／搬模型或讀檔）' if sum(cpu) / max(1, len(cpu)) < 85 else '（CPU 滿載：在轉檔／解碼）'))
        if full >= 0.5 and idle >= 0.2: out.append(f'🧱 顯存幾乎全滿（{full * 100:.0f}% 的時間）：模型放不下會邊搬邊算；解析度／格數調小會快')
        if tp >= 83: out.append(f'🔥 顯示卡最高 {tp:.0f}°C，可能過熱降速')
        C = {}
        for x in S:
            k = str(x.get('nd') or '').strip()
            if k: C[k] = C.get(k, 0) + 1
        if C:
            k, c = max(C.items(), key=lambda kv: kv[1])
            if c / n >= 0.3: out.append(f'🐢 最久的一步：{k}（約 {c * 5 // 60} 分 {c * 5 % 60} 秒）')
        if not [o for o in out if not o.startswith('🐢')] and not oom: out.insert(0, '✔ 顯示卡一直在全力算、沒有借 SSD（就是模型本身要算這麼久）')
        if swm >= 4 and '--fast-disk' not in A: tips.append('💡 記憶體不夠在借 SSD：模型檔都放在 NVMe 的話，新版 ComfyUI 會自動直接從 SSD 讀（--fast-disk）；模型在傳統硬碟／外接碟的話，搬到 NVMe 會快很多；記憶體 32GB 加到 64GB 效果最大')
        return '；'.join(out + tips)

    def _joblog_stop(self, st, J):
        if not st: return
        st['stop'] = True
        try: self.log.taps.remove(st['tap'])
        except Exception: pass
        try:
            r = self.db.one('SELECT state, msg, dur FROM gen_jobs WHERE id=?', (J['id'],))
            e = int(time.time() - st['t0'])
            dg = ''
            try:
                r2 = self.db.one('SELECT msg FROM gen_jobs WHERE id=?', (J['id'],))
                dg = self.joblog_diag(st['S'], (r2['msg'] if r2 else '') or '', ((self.comfy_st.get('stats') or {}).get('system') or {}).get('argv') if isinstance(self.comfy_st.get('stats'), dict) else None)
                if dg: self.db.x('UPDATE gen_jobs SET diag=? WHERE id=?', (dg, J['id']))
            except Exception: pass
            with st['lock']:
                with open(st['p'], 'a', encoding='utf-8', errors='replace') as fh:
                    fh.write((f'🩺 診斷：{dg}\n' if dg else '') + f'===== #{J["id"]} 結束 {now_s()}：{(r["state"] if r else "?")} {(r["msg"] if r else "") or ""}（這一輪 {e // 60} 分 {e % 60} 秒）=====\n\n')
        except Exception: self.log.err('工作紀錄結尾')

    def _hwatch(self, W, url, gap=2.0):
        """V0.4.95 幫手算的時候，每 2 秒問它的 ComfyUI 顯存、記憶體用多少，記最高的."""
        C = comfy.Comfy(url)
        while W['J'].get('id') in self.gen_active:
            if W['J'].get('t_start'):
                try:
                    s = C.stats() or {}; y = s.get('system') or {}; d = (s.get('devices') or [{}])[0] or {}
                    if d.get('vram_total'): W['vram'] = max(W['vram'], float(d['vram_total']) - float(d.get('vram_free') or 0))
                    if y.get('ram_total'): W['ram'] = max(W['ram'], float(y['ram_total']) - float(y.get('ram_free') or 0))
                except Exception: pass
            time.sleep(gap)

    def _gen_job(self, J):
        jid = J['id']; t = self.task('gen', f'🎨 #{jid} {J["prompt"][:40]}'); t0 = time.time(); C = None
        W = {'J': J, 'vram': 0.0, 'ram': 0.0}
        if not J.get('helper'): getattr(self.perf, 'watch', []).append(W)
        else: threading.Thread(target=self._hwatch, args=(W, J['helper']), name='HelperPeak', daemon=True).start()
        try: jl = self._joblog_start(J)
        except Exception: jl = None; self.log.err('工作紀錄')
        try:
            self.db.x("UPDATE gen_jobs SET state='run', msg='', mach=? WHERE id=?", (str(J.get('helper') or 'local'), jid))
            hu = J.get('helper')                                             # V0.4.68 🖥 這個工作交給幫手（別台電腦的 ComfyUI）算：照片／影片傳過去、成品抓回這台，紀錄都在這台
            if hu:
                try: comfy.Comfy(hu).get_json('/system_stats', timeout=8)
                except Exception as ex: raise comfy.ComfyDown(f'幫手連不到（{ex}）')
                st = {'ok': True, 'url': hu}; self.log.w(f'生圖：#{jid} 交給幫手「{J.get("helper_name") or hu}」算')
            else:
                st = self.comfy_status()
                if not st['ok']: st = self.comfy_status(force=True)
                if not st['ok']: raise comfy.ComfyDown(st['err'] or '連不到 ComfyUI')       # 還沒送出：放回排隊等 ComfyUI，不算失敗
            C = comfy.Comfy(st['url']); wf = self.gen_wf_load(J['wf'])
            if hu: self.__dict__.setdefault('_hsent', {})[jid] = C.sent       # V0.5.03 這個工作傳過去的照片：正在用，清理時跳過
            get_ = self._obj_info_h(C) if hu else self._obj_info(C)
            miss = [m for m in self.gen_models(J['wf'], C, get=get_, params=self._mp(J.get('params'))) if not m['ok']]
            if miss:                                                         # V0.4.89 都是 CR 會下載的：不算失敗——放回排隊、自己下載，抓完再做。有不知道去哪下載的才算失敗
                fs_, unk_ = self._need_files(hu or '', miss)
                if ((fs_ and not unk_) or (hu and self.h_only())) and not J.get('cancel') and not self.stop_all:
                    if hu: [self._hcan.pop(k_, None) for k_ in [k_ for k_ in self.__dict__.get('_hcan', {}) if k_[:2] == (hu, J['wf'])]]
                    else: self.__dict__.pop('_needc', None)
                    RQ = self.__dict__.setdefault('_need_rq', {}); RQ[jid] = RQ.get(jid, 0) + 1
                    if RQ[jid] <= 20:                                          # 保險：同一個工作一直在這裡繞（不該發生）就不要再放回去
                        self.log.w(f'生圖：#{jid} 要做了才發現{"幫手那台" if hu else "這台"}缺模型，放回排隊、自己下載')
                        J['requeue'] = True; raise InterruptedError
                raise comfy.ComfyError(('幫手那台' if hu else '') + '還缺模型：' + '、'.join(m['file'] for m in miss) + ('（CR 不知道去哪下載：要在那台的 ComfyUI 自己下載）' if hu else '（CR 不知道去哪下載：要自己放進 ComfyUI 的模型資料夾）'))
            self._dsp_gate(J, C)                                             # V0.4.87 🚦 效能調度：有接上中央、而且總開關開著 → 先問可不可以算（別的軟體要整張顯示卡時在這裡等）；沒接上就直接過
            if (J.get('wf') or '') == self.VCLOTH:                           # V0.5.13 影片換衣服：自己的分段流程，不跑外面那張空殼
                outs = self._vcloth_run(C, st['url'], J, t, jid, t0)
                t_end = time.time(); run_s = max(0.0, t_end - t0); J['_run_s'] = run_s
                done_msg = '1 支影片' + (f'；衣服描述：{J["vdesc"]}' if J.get('vdesc') else '') + (f'；{J["vnote"]}' if J.get('vnote') else '')
                self.db.x("UPDATE gen_jobs SET state='done', msg=?, outs=?, dur=?, t1=?, run_s=?, t_start=? WHERE id=?",
                          (done_msg, json.dumps(outs), run_s, time.time(), run_s, J.get('t_start') or t0, jid))
                try: self.db.x('UPDATE gen_jobs SET out_s=? WHERE id=?', (dspwork.vid_sec(self, outs, True) or -1.0, jid))
                except Exception: self.log.err('量影片幾秒')
                try: self.db.x('UPDATE gen_jobs SET prof=? WHERE id=?', (json.dumps({'看衣服': 0, 'Lucy每段': round(sum(J.get('seg_s') or []) / max(1, len(J.get('seg_s') or [])), 2), '全部': round(run_s, 2)}, ensure_ascii=False), jid))
                except Exception: pass
                self.est_cache.clear()
                self.gen_done[0] += 1; self.done(t, 'done', f'1 支影片，運算 {run_s:.1f} 秒'); self.log.w(f'生圖：#{jid} 完成 1 支影片，運算 {run_s:.1f} 秒')
                return
            if '影片換人' in (J['wf'] or '') and self.cfg.get('h3_fine'):   # V0.4.74 精細：關掉 Turbo → 用 Full 20 步（慢、細節多）。預設關（Turbo 4 步）
                off = 0
                for n in (wf.get('nodes') or []):
                    if n.get('type') == 'PrimitiveBoolean' and 'turbo' in str(n.get('title') or '').lower() and isinstance(n.get('widgets_values'), list) and n['widgets_values']:
                        n['widgets_values'][0] = False; off += 1
                if off: self.log.w(f'生圖：#{jid} 精細模式：關掉 Turbo，改用 Full 步數（比較慢、細節多）')
            try: L = [x for x in json.loads(J.get('imgs') or '[]') if x] or ([J['img']] if J['img'] else [])
            except Exception: L = [J['img']] if J['img'] else []
            img = []; vid_local = None
            capy = bool(re.search(r'影片換裝|capybara', J['wf'] or '', re.I)); lucy = 'Lucy' in (J['wf'] or '')
            for i, x in enumerate(L):
                src = self.data / 'inputs' / x
                if lucy and self.is_video_name(x):                                   # V0.4.52 Lucy：每秒 24 格（官方範例）
                    try: x, src = self._to16(x, src, jid, 24)
                    except Exception as ex: self.log.w(f'生圖：#{jid} 轉 24 格失敗（用原影片）：{ex}')
                if capy and self.is_video_name(x):                                   # V0.4.41 影片換裝：先轉成每秒 16 格（格數少一半，顯示卡記憶體才夠；長度不變）
                    try: x, src = self._to16(x, src, jid)
                    except Exception as ex: self.log.w(f'生圖：#{jid} 轉 16 格失敗（用原影片）：{ex}')
                J['msg'] = '上傳到 ComfyUI…' + (f'（{i + 1}／{len(L)}）' if len(L) > 1 else ''); img.append(C.upload('cr_' + x, src.read_bytes()))
                if self.is_video_name(x) and vid_local is None: vid_local = src
            try: P = json.loads(J.get('params') or '{}')
            except Exception: P = {}
            aud = P.pop('_audio', None) if isinstance(P, dict) else None
            lseg = P.pop('_seg', None) if isinstance(P, dict) else None          # V0.4.56 👗 Lucy 長片：這是第幾段（從第幾格開始、上一段的結果）          # V0.4.47 🗣 照聲音對嘴：聲音檔（inputs 裡的檔名）
            cr = ((wf.get('extra') or {}).get('cr') or {}) if isinstance(wf, dict) else {}; ptxt = J['prompt']
            ptxt = self.gen_ptxt(J['wf'], ptxt, P, cr)
            blank = None if (ptxt.strip() or cr.get('blank_ok') or (self.TPL_CR.get(J['wf']) or {}).get('blank_ok')) else self.blank_prompt(J['wf'])   # V0.4.34 沒打字：不用範本預設的字
            if blank is not None: self.log.w(f'生圖：#{jid} 沒打提示詞 → ' + (f'用中性描述「{blank[:40]}…」' if blank else '留白') + '（不用範本自己的預設字）')
            prompt, info = comfy.prepare(wf, img, ptxt, J['neg'], J['seed'], get_, params=P, blank=blank); self._info_save()
            xs = [x for x in (cr.get('xslots') or []) if isinstance(x, dict)]
            self.gen_xslots(prompt, xs, img)
            try: self._model_fix(prompt, get_, jid)
            except Exception: self.log.err('換模型路徑')
            try: self._people_inject(C, prompt, jid)
            except Exception as ex: self.log.w(f'生圖：#{jid} 人物庫帶入失敗（照原本的跑）：{ex}')
            if J.get('ref') and (self.data / 'inputs' / J['ref']).is_file():
                try: self._ref_inject(C, prompt, jid, J['ref'])
                except Exception as ex: self.log.w(f'生圖：#{jid} 參考圖帶入失敗（照原本的跑）：{ex}')
            try:                                                             # V0.3.23 Qwen 2.1 多張圖：官方寫法用 <image1> <image2> 指圖，把「圖1／圖一／圖二中的人」換成這種
                self.gen_tags(prompt)
            except Exception as ex: self.log.w(f'生圖：#{jid} 圖片標記轉換失敗（照原本的跑）：{ex}')
            if J.get('mask') and img and (self.data / 'inputs' / J['mask']).is_file():   # 🖌 只改塗到的地方：模型照常改整張，最後只把塗到的範圍貼回原圖（其他地方一個像素都不動）
                mk = C.upload('cr_' + J['mask'], (self.data / 'inputs' / J['mask']).read_bytes())
                if comfy.apply_mask(prompt, img[0], mk, cue=J.get('cue') or ''): self.log.w(f'生圖：#{jid} 只改塗到的地方（其他地方保持原圖）')
            marked = any(v.get('class_type') == 'ResolutionSelector' and (v.get('inputs') or {}).get('aspect_ratio') == comfy.MATCH_ASPECT for v in prompt.values())
            if marked or cr.get('match_aspect'):
                pic = next((x for x in L if not self.is_video_name(x)), None)
                h3 = any('MiniMaxH3' in str(v.get('class_type') or '') for v in prompt.values())   # V0.4.72 H3 影片換人：照「畫質」選的長邊算（至少 ~0.5MP），別的流程照舊
                side = int((self.__dict__.get('gen_h3down') or {}).get(jid) or self.cfg.get('h3_side') or 768) if h3 else 0   # V0.4.75 爆顯存退過一階就用退過的長邊
                wh = comfy.match_aspect(prompt, *comfy.img_size_shown((self.data / 'inputs' / pic).read_bytes()[:300000]), only_marked=not cr.get('match_aspect'), side=side) if pic else None
                if wh: self.log.w(f'生圖：#{jid} 影片比例跟照片一樣 → {wh[0]}×{wh[1]}')
                for v in prompt.values():                                    # 沒照片可以對：改回一般比例，ComfyUI 才認得
                    if v.get('class_type') == 'ResolutionSelector' and (v.get('inputs') or {}).get('aspect_ratio') == comfy.MATCH_ASPECT: v['inputs']['aspect_ratio'] = '16:9 (Widescreen)'
            lwk = '_last_wf_h' if hu else '_last_wf'
            if self.cfg.get('gen_free_switch') is not False and getattr(self, lwk, None) not in (None, J['wf']):
                try: C.free(); self.log.w(f'生圖：換流程（{getattr(self, lwk, None)} → {J["wf"]}），先叫 ComfyUI 把上一個流程的模型清出記憶體')   # 大模型（H3 好幾十 GB）不會兩套一起塞在記憶體
                except Exception as ex: self.log.w(f'生圖：清記憶體失敗（不影響）：{ex}')
            setattr(self, lwk, J['wf'])
            loaders = [k for k, v in prompt.items() if 'loader' in str(v.get('class_type', '')).lower()]
            self.db.x('UPDATE gen_jobs SET seed=? WHERE id=?', (int(info['seed']), jid))
            self.log.w(f'生圖：#{jid} 送出（種子 {info["seed"]}）' + ('　' + '；'.join(info['notes']) if info['notes'] else ''))
            od = self.data / 'outputs' / time.strftime('%Y%m%d'); od.mkdir(parents=True, exist_ok=True); outs = []; ow = oh = 0
            if any(v.get('class_type') == 'WanSCAILToVideo' for v in prompt.values()):   # V0.4.27 保險：舊流程裡算段落起點的 b（每段 81 格）、c（重疊 5 格）沒值 → 補上
                for v in prompt.values():
                    if v.get('class_type') == 'ComfyMathExpression':
                        ex = str((v.get('inputs') or {}).get('expression') or ''); ins = v['inputs']
                        if re.search(r'\bb\b', ex) and 'values.b' not in ins: ins['values.b'] = 81
                        if re.search(r'\bc\b', ex) and 'values.c' not in ins: ins['values.c'] = 5
            if aud or any(v.get('class_type') == 'LoadAudio' for v in prompt.values()):   # V0.4.47 🗣 照聲音對嘴：聲音檔上傳、長度和寬高照聲音／照片
                ap = self.data / 'inputs' / str(aud or '')
                if not aud or not re.fullmatch(r'[\w.\-]+', str(aud)) or not ap.is_file(): raise comfy.ComfyError('還沒放聲音檔（Stable 分頁「🗣 照稿對嘴」）')
                pic = next((x for x in L if not self.is_video_name(x)), None)
                J['msg'] = '上傳聲音到 ComfyUI…'; an = C.upload('cr_' + str(aud), ap.read_bytes())
                self._ia2v_fix(prompt, wf, an, self.audio_dur(ap), self.img_size(self.data / 'inputs' / pic) if pic else (1024, 1024), jid)
            try: upc = json.loads(J.get('chain') or '{}') if J.get('chain') else {}
            except Exception: upc = {}
            upside = int(upc.get('side') or 0) if isinstance(upc, dict) and upc.get('kind') == 'upfit' else (int(self.cfg.get('up4k_side') or self.UP_SIDE) if J['wf'] == self.RTX_UP else 0)
            if upside and vid_local is None and L:                             # V0.4.86 ✨ 放大到 4K：倍數照這張圖的大小算（長邊放到 3840）
                try: self._up_fit(prompt, self.data / 'inputs' / L[0], upside, get_, jid)
                except comfy.ComfyError: raise
                except Exception as ex: self.log.w(f'生圖：#{jid} 4K 倍數算不出來（照流程原本的倍數跑）：{ex}')
            if J['wf'] in handfix.NAMES.values() and L: prompt = self._hand_fit(prompt, L[0], st['url'], upc if isinstance(upc, dict) else {}, J, jid)   # V0.5.19 ✋
            if any(v.get('class_type') == 'SeedVR2Conditioning' for v in prompt.values()) and vid_local is not None:   # V0.4.57 SeedVR2 影片放大
                try: self._svr_fix(prompt, vid_local, jid)
                except Exception as ex: self.log.w(f'生圖：#{jid} SeedVR2 調整失敗（照範本跑）：{ex}')
            if any(v.get('class_type') == 'LucyConditionConcatNode' for v in prompt.values()) and vid_local is not None:   # V0.4.52 👗 Lucy：尺寸、格數照影片和顯示卡
                LI = self._lucy_fix(prompt, vid_local, jid, lseg, C)
                if not lseg and not J.get('chain') and LI['F'] <= LI['n'] + 8 and self.cfg.get('lucy_up', True):   # V0.4.57 短片：做完直接放大
                    J['chain'] = json.dumps({'kind': 'lup'}); self.db.x('UPDATE gen_jobs SET chain=? WHERE id=?', (J['chain'], jid))
                if not lseg and not J.get('chain') and LI['F'] > LI['n'] + 8 and self.cfg.get('lucy_long', True):   # 影片比一段長：這段做完自動接著做下一段，最後接成一支
                    nseg = min(int(self.cfg.get('lucy_max_segs') or 4), 1 + -(-(LI['F'] - LI['n']) // max(1, LI['n'] - self.LUCY_K)))
                    J['chain'] = json.dumps({'kind': 'lseq', 'F': LI['F'], 'next': LI['n'], 'segs': [], 'left': nseg - 1, 'orig': J.get('img') or '', 'params': P})
                    self.db.x('UPDATE gen_jobs SET chain=? WHERE id=?', (J['chain'], jid))
                    self.log.w(f'生圖：#{jid} 👗 Lucy 長片：影片 {LI["F"] / 24:.1f} 秒，分 {nseg} 段做（每段接著上一段的最後 {self.LUCY_K} 格，衣服才會一樣），最後接成一支' + ('（太長了，只做前面這幾段）' if nseg >= int(self.cfg.get('lucy_max_segs') or 4) else ''))
            if any(v.get('class_type') == 'HunyuanVideo15ImageToVideo' for v in prompt.values()) and vid_local is not None:   # V0.4.41 影片換裝：照顯示卡大小調格數、尺寸
                try: self._capy_fix(prompt, vid_local, jid, get_)
                except Exception as ex: self.log.w(f'生圖：#{jid} 影片換裝調整失敗（照範本跑）：{ex}')
            if any(v.get('class_type') == 'WanSCAILToVideo' for v in prompt.values()):   # V0.4.30 影片換角色：範本自己的「蘋果園」提示詞、「girl, handkerchief」去背字不能留
                try: self._scail_fix(prompt, J, jid)
                except Exception as ex: self.log.w(f'生圖：#{jid} 影片換角色調整失敗（照範本跑）：{ex}')
            if any(v.get('class_type') == 'WanAnimate2ToVideo' for v in prompt.values()):   # V0.4.34 照片照著影片跳：範本的「公仔、下雨霓虹街、穿制服的小貓」提示詞不能留
                try: self._anim2_fix(prompt, J, jid)
                except Exception as ex: self.log.w(f'生圖：#{jid} 照著跳調整失敗（照範本跑）：{ex}')
            if sum(1 for v in prompt.values() if v.get('class_type') == 'WanSCAILToVideo') >= 2 and vid_local is not None:   # V0.4.26 SCAIL-2 長影片：照影片長度自動加段（每段都對照圖一的照片）
                try:
                    F_ = int(self.video_info(vid_local)['frames']); L1 = 81
                    for v in prompt.values():
                        if v.get('class_type') == 'ImageFromBatch' and isinstance((v.get('inputs') or {}).get('length'), int) and comfy.is_link(v['inputs'].get('image')): L1 = int(v['inputs']['length']); break
                    need = min(int(self.cfg.get('scail_max_seg') or 24), 1 + -(-max(0, F_ - L1) // max(1, L1 - 5)))
                    _vi = self.video_info(vid_local)
                    self.log.w(f'生圖：#{jid} 原影片 {F_} 格、每秒 {_vi["fps"]:.1f} 格（{_vi["dur"]:.1f} 秒）→ 要 {need} 段（每段 {L1} 格、重疊 5 格）')
                    if need > 2:
                        got = comfy.scail_unroll(prompt, need); J['nseg'] = got
                        self.log.w(f'生圖：#{jid} 影片 {F_} 格 → 分 {got} 段做（每段 {L1} 格、重疊 5 格，每段都對照你的照片）')
                except Exception as ex: self.log.w(f'生圖：#{jid} 長影片分段失敗（照範本的 2 段做）：{ex}')
            try:
                nf = len(prompt); prompt = comfy.fold_switches(prompt)   # V0.4.71 送出前：關著的開關那一邊（沒開的「放大」「長片」）整段拿掉。真機上那些節點是存在的，但沒下載的模型會讓 ComfyUI 連沒跑到的節點也驗證、擋下來（#921）。放在所有 _fix 之後，SeedVR2 那種「送出前才打開開關」的才不會被誤砍
                if len(prompt) != nf: self.log.w(f'生圖：#{jid} 沒開到的分支（例如放大／長片）先拿掉 {nf - len(prompt)} 個節點，ComfyUI 才不會因為那邊沒下載的模型擋下來')
            except Exception as ex: self.log.w(f'生圖：#{jid} 收起沒用到的分支失敗（照原本的送）：{ex}')
            try:
                nd = comfy.dedupe_loaders(prompt)
                if nd: self.log.w(f'生圖：#{jid} 重複的讀模型節點合併了 {nd} 個（同一個模型只讀一份進記憶體）')
            except Exception as ex: self.log.w(f'生圖：#{jid} 合併讀模型節點失敗（照原本的跑）：{ex}')
            if any(v.get('class_type') == 'WanAnimate2ToVideo' for v in prompt.values()):
                files, (cached, okc, t_sub) = self._run_segments(C, st['url'], prompt, J, t, jid, t0, od, vid_local)
                outs = [f'outputs/{od.name}/{p.name}' for p in files]
            else:
                H, cached, okc, t_sub = self._run_one(C, st['url'], prompt, J, t, jid, t0)
                J['msg'] = '下載結果…'
                for i, (fn, sub, tp) in enumerate(comfy.output_files(H)[:40]):
                    data = C.view(fn, sub, tp); safe = re.sub(r'[^\w.\-]', '_', fn); p = od / f'{jid}_{i}_{safe}'; p.write_bytes(data)
                    if not ow: ow, oh = comfy.img_size(data)
                    outs.append(f'outputs/{od.name}/{p.name}')
            if not outs: raise comfy.ComfyError('跑完了但沒有輸出（流程裡有 SaveImage／SaveVideo 嗎？）')
            t_end = time.time(); ts = J.get('t_start') or t_sub or t0; run_s = max(0.0, t_end - ts); J['_run_s'] = run_s
            cold = (1 if any(k not in cached for k in loaders) else 0) if okc and J.get('t_start') else -1
            dur = time.time() - t0; kind = '段影片' if J.get('nseg') or J.get('seg') else '張'
            self.db.x("UPDATE gen_jobs SET state='done', msg=?, outs=?, dur=?, t1=?, run_s=?, t_start=?, cold=?, out_w=?, out_h=? WHERE id=?",
                      (f'{len(outs)} {"支影片" if any(self.is_video_name(o) for o in outs) else "張"}', json.dumps(outs), dur, time.time(), run_s, ts, cold, ow, oh, jid))
            if W['ram']: self.db.x('UPDATE gen_jobs SET vram=?, ram=? WHERE id=?', (W['vram'], W['ram'], jid))
            try:
                src = str(J.get('img') or ''); wn = '' if any(self.is_video_name(o) for o in outs) else self.out_warn(self.data / outs[0], self.data / 'inputs' / src if src and not self.is_video_name(src) and not re.search('放大|4K|手腳修', str(J.get('wf') or '')) else '')
                if wn: self.db.x("UPDATE gen_jobs SET msg=msg||? WHERE id=?", (' ' + wn, jid)); self.log.w(f'生圖：#{jid} {wn}')
            except Exception: self.log.err('看結果有沒有怪怪的')
            if J.get('hnote'): self.db.x('UPDATE gen_jobs SET msg=msg||? WHERE id=?', ('　✋ ' + J['hnote'], jid))
            try: self.db.x('UPDATE gen_jobs SET prof=? WHERE id=?', (json.dumps({k: round(v, 2) for k, v in (J.get('_prof') or {}).items() if k}), jid))
            except Exception: pass
            try:
                if any(self.is_video_name(o) for o in outs): self.db.x('UPDATE gen_jobs SET out_s=? WHERE id=?', (dspwork.vid_sec(self, outs, True) or -1.0, jid))
            except Exception: self.log.err('量影片幾秒')
            if not J.get('helper'): self.gen_hot = J.get('mkey') or self.gen_hot
            self.est_cache.clear()
            if J.get('chain'):                                               # V0.2.54 🪄 一鍵首尾幀：改好的圖當尾幀，原圖當首幀，接著排影片
                try:
                    c = json.loads(J['chain']); img0 = J.get('img') or ''
                    if c.get('kind') == 'fl' and img0 and outs and not self.is_video_name(outs[0]):
                        last = self.gen_reuse(jid, 0)
                        nid = self.gen_add(c['wf'], c.get('prompt') or J['prompt'], img0, '', 1, J.get('src') or '電腦', params=c.get('params') or None, imgs=[img0, last])
                        self.gen_set_batch([jid] + nid); self.log.w(f'生圖：#{jid} 尾幀做好了，接著排首尾幀影片 #{nid[0]}')
                    if c.get('kind') == 'mix2' and outs and not self.is_video_name(outs[0]) and c.get('wf') and c.get('imgs'):   # V0.4.85 🖼 圖片「要加什麼」勾了三個以上：第一步（例如姿勢＋衣服）好了 → 拿這張當圖1，接著做第二步（例如商品＋場景）
                        IM_ = json.loads(J.get('imgs') or '[]') or []; first = self.gen_reuse(jid, 0); refs = [str(x) for x in [(IM_[1] if len(IM_) > 1 else '') if y == '@2' else y for y in c['imgs']] if x and re.fullmatch(r'[^/\\]+', str(x)) and '..' not in str(x)][:2]
                        nid = self.gen_add(c['wf'], c.get('prompt') or '', first, '', 1, J.get('src') or '電腦', params=c.get('params') or None, imgs=[first] + refs, lane=J.get('lane') or '',
                                           chain={'kind': 'hand', 'hand': c['hand'], 'up': c.get('up')} if isinstance(c.get('hand'), dict) else {'kind': 'up', 'up': c['up']} if isinstance(c.get('up'), dict) else None)   # V0.4.86 有勾「做完放大到 4K」：最後一步做完才放大
                        b0 = int(J.get('batch') or 0) or jid; self.db.x(f'UPDATE gen_jobs SET batch=? WHERE id IN ({",".join("?" * (len(nid) + 1))})', [b0, jid] + nid)
                        self.log.w(f'生圖：#{jid} 第一步好了，接著做第二步 #{nid[0]}（{c["wf"]}）')
                    if c.get('kind') == 'hand' and outs: self._queue_hand(jid, J, c, outs)   # V0.5.19 ✋ 手腳修真實
                    if (c.get('kind') == 'up' or (c.get('kind') == 'handfix' and isinstance(c.get('up'), dict))) and outs: self._queue_up4k(jid, J, c.get('up'), outs, C, hu)   # V0.4.86 ✨ 做完放大到 4K
                    if c.get('kind') == 'morph1' and outs and not self.is_video_name(outs[0]):   # V0.4.44 🔄 產品變形：①手上拿著「收起來」的產品好了 → ②同一張圖把產品換成「展開」的樣子
                        A = self.gen_reuse(jid, 0)
                        nid = self.gen_add(c['mwf'], c.get('p2') or '', A, '', 1, J.get('src') or '電腦', params=c.get('mparams') or None, imgs=[A, c['open']],
                                           chain={'kind': 'morph2', 'A': A, 'vwf': c['vwf'], 'vp': c.get('vp') or '', 'vparams': c.get('vparams'), 'rev': c.get('rev')})
                        b0 = int(J.get('batch') or 0) or jid; self.db.x(f'UPDATE gen_jobs SET batch=? WHERE id IN ({",".join("?" * (len(nid) + 1))})', [b0, jid] + nid)
                        self.log.w(f'生圖：#{jid} 變形第 1 張（收起來）好了，接著做第 2 張（展開）#{nid[0]}')
                    if c.get('kind') == 'morph2' and outs and not self.is_video_name(outs[0]) and c.get('A'):   # ③兩張當首尾幀 → 中間變形的影片
                        B = self.gen_reuse(jid, 0); a0, b1 = (B, c['A']) if c.get('rev') else (c['A'], B)
                        nid = self.gen_add(c['vwf'], c.get('vp') or '', a0, '', 1, J.get('src') or '電腦', params=c.get('vparams') or None, imgs=[a0, b1])
                        b0 = int(J.get('batch') or 0) or jid; self.db.x(f'UPDATE gen_jobs SET batch=? WHERE id IN ({",".join("?" * (len(nid) + 1))})', [b0, jid] + nid)
                        self.log.w(f'生圖：#{jid} 變形兩張都好了，接著做變形影片 #{nid[0]}')
                    if c.get('kind') == 'vprod' and outs and not self.is_video_name(outs[0]) and c.get('video'):   # V0.4.44 📹 實拍影片＋產品：第一格合好產品 → 影片換角色（合好的那張當新的人，原影片的動作、背景照舊）
                        first = self.gen_reuse(jid, 0)
                        nid = self.gen_add(c['wf'], c.get('prompt') or '', first, '', 1, J.get('src') or '電腦', params=c.get('params') or None, imgs=[first, c['video']])
                        b0 = int(J.get('batch') or 0) or jid; self.db.x(f'UPDATE gen_jobs SET batch=? WHERE id IN ({",".join("?" * (len(nid) + 1))})', [b0, jid] + nid)
                        self.log.w(f'生圖：#{jid} 第一格放好產品了，接著做整支影片 #{nid[0]}')
                    if c.get('kind') == 'stage' and outs and not self.is_video_name(outs[0]):   # V0.4.42 🎤 產品介紹：合併好的「主講人拿著產品」→ 一段一段講台詞的影片，接成一支
                        first = None
                        for M in (c.get('multi') or [{'lang': c.get('lang') or 'en', 'lines': c.get('lines') or []}]):   # V0.4.45 多國語言：同一張圖，每種語言各做一支（嘴型照那個語言）
                          P0 = [self.stage_prompt(x, M.get('lang') or 'en', c.get('place') or '', M.get('tr'), i2va=str(c.get('wf') or '').startswith('⚡ FastH3')) for x in (M.get('lines') or []) if str(x).strip()]
                          if P0:
                            first = first or self.gen_reuse(jid, 0)
                            nid = self.gen_add(c['wf'], P0[0], first, '', 1, J.get('src') or '電腦', params=c.get('params') or None,
                                               chain={'kind': 'seq', 'wf': c['wf'], 'prompts': P0[1:], 'params': c.get('params'), 'segs': []} if len(P0) > 1 else None)
                            b0 = int(J.get('batch') or 0) or jid; self.db.x(f'UPDATE gen_jobs SET batch=? WHERE id IN ({",".join("?" * (len(nid) + 1))})', [b0, jid] + nid)
                            self.log.w(f'生圖：#{jid} 主講人拿產品的圖好了，接著做 {M.get("lang")} {len(P0)} 段講話影片（#{nid[0]} 起）')
                    if c.get('kind') == 'lseq' and outs and self.is_video_name(outs[0]):   # V0.4.56 👗 Lucy 長片：做好一段 → 下一段（開頭接這段的最後幾格）→ 全部接成一支、放回原影片的聲音
                        segs = list(c.get('segs') or []) + [outs[0]]; nx = int(c.get('next') or 0); F = int(c.get('F') or 0)
                        if int(c.get('left') or 0) > 0 and nx < F - 4:
                            prev = self.gen_reuse(jid, 0); sd = self.db.one('SELECT seed FROM gen_jobs WHERE id=?', (jid,))
                            step = int(self.cfg.get('lucy_frames') or 81) - self.LUCY_K
                            pp = dict(c.get('params') or {}); pp['_seg'] = {'start': nx, 'prev': prev}
                            nid = self.gen_add(J['wf'], J['prompt'], c.get('orig') or J.get('img') or '', J.get('neg') or '', 1, J.get('src') or '電腦',
                                               seed=int(sd['seed']) if sd and sd['seed'] is not None else -1, params=pp,
                                               chain={'kind': 'lseq', 'F': F, 'next': nx + step, 'segs': segs, 'left': int(c['left']) - 1, 'orig': c.get('orig'), 'params': c.get('params')})
                            b0 = int(J.get('batch') or 0) or jid; self.db.x(f'UPDATE gen_jobs SET batch=? WHERE id IN ({",".join("?" * (len(nid) + 1))})', [b0, jid] + nid)
                            self.log.w(f'生圖：#{jid} 👗 Lucy 長片第 {len(segs)} 段好了，接著做下一段 #{nid[0]}（從 {nx / 24:.1f} 秒開始）')
                        elif len(segs) > 1:
                            fin = self.video_concat(segs)
                            try: fin = self.video_add_audio(fin, c.get('orig') or '')
                            except Exception as ex: self.log.w(f'生圖：#{jid} 長片放回聲音失敗（沒有聲音也可以看）：{ex}')
                            outs.append(fin); self.db.x('UPDATE gen_jobs SET outs=? WHERE id=?', (json.dumps(outs), jid))
                            self.log.w(f'生圖：#{jid} 👗 Lucy 長片 {len(segs)} 段接好了：{fin}'); self._queue_up(jid, J, len(outs) - 1)
                        else: self._queue_up(jid, J, 0)
                    if c.get('kind') == 'lup' and outs and self.is_video_name(outs[0]): self._queue_up(jid, J, 0)
                    if c.get('kind') == 'seq' and outs and self.is_video_name(outs[0]):   # V0.3.13 🎞 長片：這段的最後一格接下一段，全部做完接成一支
                        segs = list(c.get('segs') or []) + [outs[0]]; rest = [x for x in (c.get('prompts') or []) if str(x).strip()]
                        if rest:
                            last = self.video_last_frame(outs[0])
                            nid = self.gen_add(c['wf'], rest[0], last, '', 1, J.get('src') or '電腦', params=c.get('params') or None,
                                               chain={'kind': 'seq', 'wf': c['wf'], 'prompts': rest[1:], 'params': c.get('params'), 'segs': segs})
                            b0 = int(J.get('batch') or 0) or jid; self.db.x(f'UPDATE gen_jobs SET batch=? WHERE id IN ({",".join("?" * (len(nid) + 1))})', [b0, jid] + nid)   # 整串同一組
                            self.log.w(f'生圖：#{jid} 長片第 {len(segs)} 段好了，接著排下一段 #{nid[0]}')
                        elif len(segs) > 1:
                            fin = self.video_concat(segs); outs.append(fin); self.db.x('UPDATE gen_jobs SET outs=? WHERE id=?', (json.dumps(outs), jid))
                            self.log.w(f'生圖：#{jid} 長片 {len(segs)} 段接好了：{fin}')
                except Exception as ex: self.log.w(f'生圖：#{jid} 接著排下一個失敗：{ex}')
            self.gen_done[0] += 1; self.done(t, 'done', f'{len(outs)} 個檔，運算 {run_s:.1f} 秒'); self.log.w(f'生圖：#{jid} 完成 {len(outs)} 個檔，運算 {run_s:.1f} 秒（全部 {dur:.1f} 秒，{"冷啟動" if cold == 1 else "熱" if cold == 0 else "?"}）　⏱ {self.prof_brief(J.get("_prof"))}')
        except InterruptedError:
            nrs = (getattr(self, 'gen_restarted', {}) or {}).get(jid, 0)
            if J.get('requeue') and not self.stop_all and nrs >= 2 and J.get('auto_rs'):   # V0.3.48 卡住兩次：改用比較省記憶體的流程重做；沒有可以換的就跳過，後面的繼續
                alt = {'GROK 改圖（INT8 快）': 'Qwen 2.1 Turbo 改圖', '兩張圖合併（INT8 快）': self.QM_NAME}.get(J.get('wf') or '')
                if alt and self.cfg.get('gen_stall_switch') is not False and (self.gen_wf_path(alt) or Path('/nonexist')).exists():
                    self.db.x("UPDATE gen_jobs SET state='wait', wf=?, params='{}', msg=? WHERE id=?", (alt, f'卡住兩次，改用「{alt}」（比較省記憶體）重做', jid))
                    with self.lock: self.gen_q.appendleft(jid)
                    self.log.w(f'生圖：#{jid} 卡住兩次，改用「{alt}」重做'); self.done(t, 'stop', f'卡住兩次，改用 {alt}'); J['requeue'] = False
                else:
                    msg = '卡住兩次（多半記憶體不夠），先跳過，後面的繼續'
                    self.db.x("UPDATE gen_jobs SET state='fail', msg=?, t1=? WHERE id=?", (msg, time.time(), jid)); self.log.w(f'生圖：#{jid} {msg}'); self.done(t, 'fail', msg)
                    J['requeue'] = False
            elif J.get('requeue') and not self.stop_all:
                self.db.x("UPDATE gen_jobs SET state='wait', msg='' WHERE id=?", (jid,))
                with self.lock: self.gen_q.appendleft(jid)
                self.done(t, 'stop', '停止（放回排隊）')
                if (getattr(self, 'gen_restarted', {}) or {}).get(jid): self.db.x("UPDATE gen_jobs SET msg='卡住了，清掉記憶體重新排' WHERE id=?", (jid,))
            elif self.stop_all: self.done(t, 'stop', '關程式，下次接著做')
            else: self.__dict__.get('_seg_res', {}).pop(jid, None); self.db.x("UPDATE gen_jobs SET state='stop', msg='已取消', t1=? WHERE id=?", (time.time(), jid)); self.done(t, 'stop', '已取消')
        except comfy.ComfyDown as ex:                                       # ComfyUI 關掉了：放回排隊最前面，等它回來
            if J.get('helper'): self.__dict__.setdefault('_hstat', {}).pop(J['helper'], None); self.__dict__.setdefault('_hbad', {})[J['helper']] = time.time()   # 幫手斷線：5 分鐘內先不借它，工作放回排隊（這台自己做也行）
            else: self.comfy_st.update(t=0, ok_t=0, bad=max(1, self.comfy_st.get('bad', 0))); self.gen_hot = None
            if J.get('helper') and J.get('submitted'): threading.Thread(target=self._helper_gone, args=(jid, time.time()), daemon=True).start(); n = 0   # V0.4.92 幫手那台關機不算這個工作的錯：等它回來再接
            elif self.stop_all or winend.ending(): n = 0                          # V0.4.98 正在關機：ComfyUI 比我們先關，不算它弄當的
            else: n = self.gen_crash.get(jid, 0) + (1 if J.get('submitted') else 0); self.gen_crash[jid] = n
            if n >= 2:                                                         # 同一個工作跑到一半 ComfyUI 不見 2 次：多半是這個工作把它弄當了（顯存／記憶體不夠），跳過它
                msg = 'ComfyUI 跑這個工作時關掉／當掉了 2 次（多半是顯存或記憶體不夠：把寬高、每段幾格調小再試），先跳過，後面的繼續'
                self.log.w(f'生圖：#{jid} 失敗：{msg}')
                try: self.db.x("UPDATE gen_jobs SET state='fail', msg=?, dur=?, t1=? WHERE id=?", (msg, time.time() - t0, time.time(), jid))
                except Exception: pass
                self.done(t, 'fail', msg[:200])
            else:
                self.log.w(f'生圖：#{jid} ComfyUI 不見了，放回排隊（{ex}）')
                try: self.db.x("UPDATE gen_jobs SET state='wait', msg='', t_start=0 WHERE id=?", (jid,))
                except Exception: pass
                if not self.stop_all:
                    with self.lock: self.gen_q.appendleft(jid)
                self.done(t, 'stop', 'ComfyUI 斷線，放回排隊')
        except Exception as ex:
            if winend.ending():                                                 # V0.4.98 正在關機：什麼錯都不算失敗，開機後自己接著做
                try: self.db.x("UPDATE gen_jobs SET state='wait', msg='', t_start=0 WHERE id=?", (jid,))
                except Exception: pass
                self.done(t, 'stop', '電腦要關機，下次接著做'); return
            msg = str(ex) if isinstance(ex, comfy.ComfyError) else f'{type(ex).__name__}: {ex}'
            R = self.__dict__.setdefault('gen_retry', {})
            if '👉' in msg and C is not None and self.cfg.get('gen_auto_retry') is not False and not self.stop_all:   # 記憶體不夠：清乾淨再試一次（整晚排隊不要因為偶爾一次就掉一張）
                def _oom_free():
                    try: C.free(); setattr(self, '_last_wf_h' if J.get('helper') else '_last_wf', None)
                    except Exception: pass
                if R.get(jid, 0) < 1:
                    R[jid] = R.get(jid, 0) + 1; _oom_free()
                    self.log.w(f'生圖：#{jid} 記憶體不夠，清掉 ComfyUI 記憶體後自動再試一次'); time.sleep(3)
                    self.db.x("UPDATE gen_jobs SET state='wait', msg='記憶體不夠，清乾淨再試一次', t_start=0 WHERE id=?", (jid,))
                    with self.lock: self.gen_q.appendleft(jid)
                    self.done(t, 'stop', '記憶體不夠，再試一次'); return
                if '影片換人' in (J['wf'] or ''):                               # V0.4.75 還是爆：換人就把長邊退一階（768→640→512）再試
                    HD = self.__dict__.setdefault('gen_h3down', {})
                    nxt = self._side_down(HD.get(jid) or self.cfg.get('h3_side') or 768)
                    if nxt:
                        HD[jid] = nxt; R[jid] = 0; _oom_free()
                        self.log.w(f'生圖：#{jid} 顯存不夠，長邊退到 {nxt} 再試一次'); time.sleep(3)
                        self.db.x("UPDATE gen_jobs SET state='wait', msg=?, t_start=0 WHERE id=?", (f'顯存不夠，長邊退到 {nxt} 再試', jid))
                        with self.lock: self.gen_q.appendleft(jid)
                        self.done(t, 'stop', f'顯存不夠，長邊退到 {nxt}'); return
            if not isinstance(ex, comfy.ComfyError): self.log.err(f'生圖 #{jid}')
            else: self.log.w(f'生圖：#{jid} 失敗：{msg}')
            try: self.db.x("UPDATE gen_jobs SET state='fail', msg=?, dur=?, t1=? WHERE id=?", (self.emsg(msg), time.time() - t0, time.time(), jid))
            except Exception: pass
            self.done(t, 'fail', msg[:200])
            if '👉' in msg and C is not None:                                 # 記憶體不夠失敗：清一次，後面排隊的才有機會
                try: C.free(); setattr(self, '_last_wf_h' if J.get('helper') else '_last_wf', None)
                except Exception: pass
        finally:
            if W in getattr(self.perf, 'watch', []): self.perf.watch.remove(W)
            self.gen_active.pop(jid, None); self.mem[str(J.get('helper') or '')] = {'t': time.time(), 'n': 0}
            self._dsp_leave(J, J.get('_run_s') or 0)                         # V0.4.87 🚦 跟中央講這個做完了（後面還有就接著等，沒有就讓給別人）
            if self.gen_q: self.log.w(f'生圖：#{jid} 結束，接著做排隊的 {len(self.gen_q)} 個')
            self._joblog_stop(jl, J)
            try: self._hclean_add(J, C)
            except Exception: self.log.err('排幫手清理')

    # ================================================================ 資料庫每日備份
    def _backup_loop(self):
        for _ in range(60):
            if not self.alive(): return
            time.sleep(1)
        while self.alive():
            try:
                if self.cfg.get('db_backup') is not False:
                    d = self.data / 'db_backup'; d.mkdir(exist_ok=True); tag = time.strftime('%Y%m%d')
                    if not list(d.glob(f'app_{tag}_*.sqlite3')):
                        self.db.backup_to(d / f'app_{tag}_{time.strftime("%H%M%S")}.sqlite3'); shutil.copy2(str(self.data / 'settings.json'), str(d / f'settings_{tag}.json'))
                        keep = max(1, int(self.cfg.get('db_backup_keep') or 7))
                        for o in sorted(d.glob('app_*.sqlite3'))[:-keep]: o.unlink()
                        self.log.w(f'資料庫備份好了（{d}）')
            except Exception: self.log.err('資料庫備份')
            for _ in range(1800):
                if not self.alive(): return
                time.sleep(1)

    # ================================================================ 畫面／手機共用的狀態
    def info(self):
        if time.time() - self.info_c['t'] < 1.0: return self.info_c['v']
        v = {'demo_wait': len(self.demo_q), 'demo_run': len(self.demo_active), 'demo_done': self.demo_done[0],
             'gen_wait': len(self.gen_q), 'gen_run': len(self.gen_active), 'gen_done': self.gen_done[0],
             'items': int((self.db.one('SELECT COUNT(*) FROM items') or [0])[0] or 0), 'cpu': round(self.perf.cpu, 1), 'ram': round(self.perf.ram, 1)}
        self.info_c = {'t': time.time(), 'v': v}; return v
