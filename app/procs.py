"""V0.4.92 這套軟體自己用多少電腦（效能調度的 CPU 份量、共用規則 3「搬檔一定要慢」）. 沒有 Qt.

- use_cpu()：這個程式＋它開的子程式（FFmpeg、sd-cli、下載工具…）實際用掉整台 CPU 的幾 %。一個一個程式算再加起來（子程式結束也不會變成負的）。
- set_cap(pct)：子程式全部放在同一個 Windows 工作物件裡，CPU 硬上限 pct %（100＝不限）；主程式當掉，它們跟著結束。
- run()／adopt()：開子程式用（run 跟 subprocess.run 一樣用）。打開 ComfyUI、更新程式不要走這裡（它們要活得比主程式久）。
- Pace：寫大檔案時限速。平常照上限；電腦很忙降速；硬碟明顯變慢就停下來休息。
"""
import builtins
import os
import subprocess
import threading
import time

WIN = os.name == 'nt'
_S = builtins.__dict__.setdefault('_ak_procs', {'job': None, 'cap': 100, 'err': '', 'prev': {}, 't': 0.0, 'use': None})   # 熱更新後共用同一個工作物件
_LK = threading.Lock()
MB = 1 << 20

if WIN:
    import ctypes
    from ctypes import wintypes as W
    K = ctypes.WinDLL('kernel32', use_last_error=True)

    class PE(ctypes.Structure):
        _fields_ = [('dwSize', W.DWORD), ('cntUsage', W.DWORD), ('pid', W.DWORD), ('heap', ctypes.c_size_t), ('mod', W.DWORD), ('threads', W.DWORD), ('ppid', W.DWORD), ('pri', W.LONG), ('flags', W.DWORD), ('exe', W.WCHAR * 260)]

    class BASIC(ctypes.Structure):
        _fields_ = [('a', ctypes.c_longlong), ('b', ctypes.c_longlong), ('LimitFlags', W.DWORD), ('c', ctypes.c_size_t), ('d', ctypes.c_size_t), ('e', W.DWORD), ('f', ctypes.c_size_t), ('g', W.DWORD), ('h', W.DWORD)]

    class EXT(ctypes.Structure):
        _fields_ = [('Basic', BASIC), ('Io', ctypes.c_ulonglong * 6), ('p', ctypes.c_size_t), ('q', ctypes.c_size_t), ('r', ctypes.c_size_t), ('s', ctypes.c_size_t)]

    class RATE(ctypes.Structure):
        _fields_ = [('Flags', W.DWORD), ('CpuRate', W.DWORD)]
    for _n, _r, _a in (('CreateToolhelp32Snapshot', W.HANDLE, [W.DWORD, W.DWORD]), ('Process32FirstW', W.BOOL, [W.HANDLE, ctypes.POINTER(PE)]), ('Process32NextW', W.BOOL, [W.HANDLE, ctypes.POINTER(PE)]),
                       ('OpenProcess', W.HANDLE, [W.DWORD, W.BOOL, W.DWORD]), ('CloseHandle', W.BOOL, [W.HANDLE]), ('GetProcessTimes', W.BOOL, [W.HANDLE] + [ctypes.POINTER(W.FILETIME)] * 4),
                       ('CreateJobObjectW', W.HANDLE, [ctypes.c_void_p, W.LPCWSTR]), ('AssignProcessToJobObject', W.BOOL, [W.HANDLE, W.HANDLE]),
                       ('SetInformationJobObject', W.BOOL, [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD])):
        _f = getattr(K, _n); _f.restype = _r; _f.argtypes = _a


# ---------- 量自己用多少 ----------
def _table():
    """現在有哪些程式：{pid: ppid}."""
    out = {}
    if WIN:
        h = K.CreateToolhelp32Snapshot(2, 0)
        if not h or h == W.HANDLE(-1).value: return out
        try:
            e = PE(); e.dwSize = ctypes.sizeof(PE); ok = K.Process32FirstW(h, ctypes.byref(e))
            while ok: out[int(e.pid)] = int(e.ppid); ok = K.Process32NextW(h, ctypes.byref(e))
        finally: K.CloseHandle(h)
        return out
    for n in os.listdir('/proc'):
        if n.isdigit():
            try:
                with open(f'/proc/{n}/stat') as f: out[int(n)] = int(f.read().rsplit(')', 1)[1].split()[1])
            except Exception: pass
    return out


def _times(pid):
    """(什麼時候開的, 用了幾秒 CPU)；看不到回 None."""
    if WIN:
        h = K.OpenProcess(0x1000, False, pid)                                    # PROCESS_QUERY_LIMITED_INFORMATION
        if not h: return None
        try:
            a, b, c, d = W.FILETIME(), W.FILETIME(), W.FILETIME(), W.FILETIME(); f = lambda x: (x.dwHighDateTime << 32) | x.dwLowDateTime
            return (f(a) / 1e7, (f(c) + f(d)) / 1e7) if K.GetProcessTimes(h, ctypes.byref(a), ctypes.byref(b), ctypes.byref(c), ctypes.byref(d)) else None
        finally: K.CloseHandle(h)
    try:
        with open(f'/proc/{pid}/stat') as f: v = f.read().rsplit(')', 1)[1].split()
        hz = os.sysconf('SC_CLK_TCK'); return int(v[19]) / hz, (int(v[11]) + int(v[12])) / hz
    except Exception: return None


def mine():
    """這個程式和它開的子程式（一層一層往下）。程式代號會被重複使用：比爸爸還早開的不算."""
    T = _table(); kids = {}; me = os.getpid(); t0 = _times(me)
    for p, q in T.items(): kids.setdefault(q, []).append(p)
    out = {me: t0} if t0 else {}; todo = [me]
    while todo:
        q = todo.pop()
        for p in kids.get(q, []):
            if p in out or p == q: continue
            t = _times(p)
            if t and out.get(q) and t[0] >= out[q][0] - 1: out[p] = t; todo.append(p)
    return out


def self_cpu():
    """只有主程式自己用掉整台的幾 %（上一次 use_cpu 量到的）."""
    return _S.get('me') or 0.0


def use_cpu():
    """整套（含子程式）用掉整台 CPU 的幾 %。1 秒內重複問就回上次的；第一次還沒得比 → None."""
    with _LK:
        now = time.monotonic(); dt = now - _S['t']
        if _S['t'] and dt < 1.0: return _S['use']
        cur = {}
        try: cur = {(p, v[0]): v[1] for p, v in mine().items()}
        except Exception as ex: _S['err'] = f'{type(ex).__name__}: {ex}'[:120]; return None
        pv = _S['prev']; first = not _S['t']; _S['prev'] = cur; _S['t'] = now
        if first: return None
        _S['me'] = 100.0 * sum(max(0.0, c - pv.get(k, c)) for k, c in cur.items() if k[0] == os.getpid()) / dt / max(1, os.cpu_count() or 1)
        s = sum(max(0.0, c - pv.get(k, 0.0)) for k, c in cur.items())           # 新開的：從 0 算起
        _S['use'] = max(0.0, min(100.0, 100.0 * s / dt / max(1, os.cpu_count() or 1))); return _S['use']


# ---------- V0.4.98 直接問 Windows（以前開 tasklist、netstat、PowerShell 來查；共用規則 8：少開小程式）----------
def by_name(names):
    """現在有哪些程式叫這些名字（不分大小寫）→ {pid}."""
    if not WIN: return set()
    N = {str(n).lower() for n in names}; out = set(); h = K.CreateToolhelp32Snapshot(2, 0)
    if not h or h == W.HANDLE(-1).value: return out
    try:
        e = PE(); e.dwSize = ctypes.sizeof(PE); ok = K.Process32FirstW(h, ctypes.byref(e))
        while ok:
            if str(e.exe).lower() in N: out.add(int(e.pid))
            ok = K.Process32NextW(h, ctypes.byref(e))
    finally: K.CloseHandle(h)
    return out


def listen_pids(port):
    """哪些程式在聽這個 TCP 連接埠 → {pid}（IPv4、IPv6 都看）."""
    if not WIN: return set()
    import socket
    f = ctypes.WinDLL('iphlpapi').GetExtendedTcpTable; f.restype = W.DWORD; out = set()
    for fam, row, ip, ipid in ((socket.AF_INET, 24, 8, 20), (socket.AF_INET6, 56, 20, 52)):   # 一列多長、埠在哪、程式代號在哪
        n = W.DWORD(0); f(None, ctypes.byref(n), False, fam, 3, 0)                 # TCP_TABLE_OWNER_PID_LISTENER
        for _ in range(4):                                                      # 中間又多了連線 → 不夠大，再問一次
            b = ctypes.create_string_buffer(max(8, n.value + 1024)); n = W.DWORD(len(b))
            if f(b, ctypes.byref(n), False, fam, 3, 0) == 0:
                r = b.raw
                for i in range(int.from_bytes(r[:4], 'little')):
                    x = r[4 + i * row:4 + (i + 1) * row]
                    if int.from_bytes(x[ip:ip + 2], 'big') == int(port): out.add(int.from_bytes(x[ipid:ipid + 4], 'little'))
                break
    return out


def info(pid):
    """這個程式的執行檔、完整指令、是誰開的（以前開 PowerShell 問，一次一兩秒）。看不到回 {}."""
    if not WIN or not pid: return {}
    h = K.OpenProcess(0x1000, False, int(pid))
    if not h: return {}
    try:
        n = W.DWORD(32768); b = ctypes.create_unicode_buffer(n.value); q = K.QueryFullProcessImageNameW; q.argtypes = [W.HANDLE, W.DWORD, W.LPWSTR, ctypes.POINTER(W.DWORD)]
        exe = b.value if q(h, 0, b, ctypes.byref(n)) else ''
        nt = ctypes.WinDLL('ntdll').NtQueryInformationProcess; nt.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.ULONG, ctypes.POINTER(W.ULONG)]; nt.restype = ctypes.c_long
        need = W.ULONG(0); nt(h, 60, None, 0, ctypes.byref(need)); c = ''           # ProcessCommandLineInformation（Windows 8.1 以後）
        if need.value:
            r = ctypes.create_string_buffer(need.value + 8)
            if nt(h, 60, r, need.value, ctypes.byref(need)) >= 0:
                ln = int.from_bytes(r.raw[:2], 'little'); z = 2 * ctypes.sizeof(ctypes.c_void_p); c = r.raw[z:z + ln].decode('utf-16-le', 'replace')
        return {'ProcessId': int(pid), 'ParentProcessId': _table().get(int(pid), 0), 'ExecutablePath': exe, 'CommandLine': c}
    finally: K.CloseHandle(h)


# ---------- 子程式的硬上限 ----------
def _job():
    if not WIN: return None
    if _S['job'] is None:
        h = K.CreateJobObjectW(None, None)
        if not h: _S['err'] = f'CreateJobObject {ctypes.get_last_error()}'; return None
        x = EXT(); x.Basic.LimitFlags = 0x2000                                    # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not K.SetInformationJobObject(h, 9, ctypes.byref(x), ctypes.sizeof(x)): _S['err'] = f'KILL_ON_JOB_CLOSE {ctypes.get_last_error()}'
        _S['job'] = h; _S['cap'] = 100
    return _S['job']


def set_cap(pct):
    """子程式加起來最多用整台 CPU 的幾 %（100＝不限）。回有沒有設成功."""
    pct = max(3, min(100, int(round(pct))))
    with _LK:
        if pct == _S['cap'] and (_S['job'] is not None or not WIN): return True
        h = _job()
        if h is None: _S['cap'] = pct; return not WIN
        r = RATE(0 if pct >= 100 else 0x5, 0 if pct >= 100 else pct * 100)         # ENABLE | HARD_CAP；單位是萬分之一
        if not K.SetInformationJobObject(h, 15, ctypes.byref(r), ctypes.sizeof(r)): _S['err'] = f'CPU 上限 {ctypes.get_last_error()}'; return False
        _S['cap'] = pct; return True


def adopt(p):
    """剛開的子程式（Popen）放進工作物件：吃上限、主程式當掉跟著結束."""
    if not WIN: return p
    try:
        with _LK: h = _job()
        if h is not None and not K.AssignProcessToJobObject(h, int(p._handle)): _S['err'] = f'AssignProcess {ctypes.get_last_error()}'   # 先工作物件、再程式
    except Exception as ex: _S['err'] = f'{type(ex).__name__}: {ex}'[:120]
    return p


def run(a, capture_output=False, timeout=None, check=False, input=None, **kw):
    """跟 subprocess.run 一樣，多了：放進工作物件."""
    if capture_output: kw['stdout'] = subprocess.PIPE; kw['stderr'] = subprocess.PIPE
    if input is not None: kw['stdin'] = subprocess.PIPE
    with subprocess.Popen(a, **kw) as p:
        adopt(p)
        try: o, e = p.communicate(input, timeout=timeout)
        except subprocess.TimeoutExpired as ex:
            p.kill()
            if WIN: ex.stdout, ex.stderr = p.communicate()
            else: p.wait()
            raise
        except BaseException: p.kill(); raise
        r = subprocess.CompletedProcess(p.args, p.returncode, o, e)
    if check: r.check_returncode()
    return r


# ---------- 寫大檔案：慢慢來 ----------
class Pace:
    """每寫一塊叫一次 wrote(f, n)。cap()＝上限（MB/s，0＝不限）；busy()＝電腦現在很忙嗎；stop()＝要停了嗎（休息時每 0.2 秒看一次）。
    每 STEP 真的寫進硬碟一次、量花多久：慢到 SLOW MB/s 以下＝硬碟忙不過來 → 停下來休息（越來越久，最多 60 秒），好了再接著寫."""
    STEP = 64 * MB; SLOW = 20.0; BUSY_CAP = 20.0

    def __init__(self, cap, busy=None, stop=None, log=None):
        self.cap = cap; self.busy = busy or (lambda: False); self.stop = stop or (lambda: False); self.log = log or (lambda m: None)
        self.t = time.monotonic(); self.n = 0; self.un = 0; self.bad = 0; self.rested = 0.0; self.why = ''

    def _sleep(self, s):
        t = time.monotonic() + s
        while not self.stop():
            z = t - time.monotonic()
            if z <= 0: return
            time.sleep(min(0.2, z))

    def wrote(self, f, n):
        self.n += n; self.un += n
        if self.un >= self.STEP:
            t0 = time.monotonic(); f.flush(); os.fsync(f.fileno()); dt = time.monotonic() - t0; mb = self.un / MB; self.un = 0
            if dt > 1.0 and mb / dt < self.SLOW:
                self.bad += 1; z = min(60.0, 5.0 * 2 ** (self.bad - 1)); self.why = '硬碟很忙，休息一下'; self.rested += z
                self.log(f'💾 硬碟變慢（寫 {mb:.0f} MB 花了 {dt:.0f} 秒）：先休息 {z:.0f} 秒再接著寫'); self._sleep(z); self.t = time.monotonic(); self.n = 0
            else: self.bad = 0; self.why = ''
        c = float(self.cap() or 0)
        if self.busy(): c = min(c, self.BUSY_CAP) if c else self.BUSY_CAP; self.why = self.why or '電腦很忙，放慢'
        elif self.why == '電腦很忙，放慢': self.why = ''
        if c:
            z = self.n / MB / c - (time.monotonic() - self.t)
            if z > 0: self._sleep(min(z, 5.0))
        if time.monotonic() - self.t > 3: self.t = time.monotonic(); self.n = 0      # 每 3 秒重新算：不把之前慢的「存起來」之後一次衝
