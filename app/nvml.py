"""V0.4.98 直接問顯示卡驅動（nvml.dll）用量，不用每 2 秒開一次 nvidia-smi.exe（共用規則 8：少開小程式）. 讀不到就回 None，呼叫的人改用 nvidia-smi."""
import ctypes
import os
import time

_S = {'lib': None, 'h': None, 'bad': 0}


class Util(ctypes.Structure): _fields_ = [('gpu', ctypes.c_uint), ('memory', ctypes.c_uint)]


class Mem2(ctypes.Structure): _fields_ = [('version', ctypes.c_uint), ('total', ctypes.c_ulonglong), ('reserved', ctypes.c_ulonglong), ('free', ctypes.c_ulonglong), ('used', ctypes.c_ulonglong)]


def _paths():
    if os.name != 'nt': return ['libnvidia-ml.so.1']
    return [os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32', 'nvml.dll'), os.path.join(os.environ.get('ProgramFiles', r'C:\Program Files'), 'NVIDIA Corporation', 'NVSMI', 'nvml.dll')]


def _ok(rc):
    if rc: raise OSError(f'nvml {rc}')


def _open(paths=None):
    for p in paths or _paths():
        try: L = ctypes.CDLL(p); break
        except OSError: continue
    else: raise OSError('沒有 nvml')
    _ok(L.nvmlInit_v2()); n = ctypes.c_uint(1); L.nvmlDeviceGetCount_v2(ctypes.byref(n)); best = None
    for i in range(max(1, n.value)):                                            # 一台兩張卡（3060＋1080）：看顯存大的那張，生圖用的是它
        h = ctypes.c_void_p(); m = Mem2(); m.version = ctypes.sizeof(Mem2) | (2 << 24)
        if L.nvmlDeviceGetHandleByIndex_v2(i, ctypes.byref(h)) or L.nvmlDeviceGetMemoryInfo_v2(h, ctypes.byref(m)): continue
        if best is None or m.total > best[0]: best = (m.total, h)
    if best is None: raise OSError('沒有顯示卡')
    _S.update(lib=L, h=best[1])


def read(paths=None):
    """跟 nvidia-smi 一樣的那幾個數字（MiB、%、度）；讀不到回 None。連續 3 次不行就 1 分鐘再試一次."""
    if _S['bad'] >= 3 and time.time() - _S.get('t', 0) < 60: return None
    _S['t'] = time.time()
    try:
        if _S['lib'] is None: _open(paths)
        L, h = _S['lib'], _S['h']; R = ctypes.byref; nm = ctypes.create_string_buffer(96); dv = ctypes.create_string_buffer(80); u = Util(); e = ctypes.c_uint(); d = ctypes.c_uint(); x = ctypes.c_uint(); t = ctypes.c_uint()
        m = Mem2(); m.version = ctypes.sizeof(Mem2) | (2 << 24)
        _ok(L.nvmlDeviceGetUtilizationRates(h, R(u))); _ok(L.nvmlDeviceGetMemoryInfo_v2(h, R(m))); _ok(L.nvmlDeviceGetTemperature(h, 0, R(t))); _ok(L.nvmlDeviceGetName(h, nm, 96)); _ok(L.nvmlSystemGetDriverVersion(dv, 80))
        L.nvmlDeviceGetEncoderUtilization(h, R(e), R(x)); L.nvmlDeviceGetDecoderUtilization(h, R(d), R(x))
        if not m.total or m.used > m.total: raise OSError('數字不對')
        _S['bad'] = 0
        return {'name': nm.value.decode('utf-8', 'replace'), 'util': float(u.gpu), 'enc': float(e.value), 'dec': float(d.value), 'mem': float(m.used >> 20), 'mem_t': float(m.total >> 20), 'temp': float(t.value), 'drv': dv.value.decode('utf-8', 'replace')}
    except Exception:
        _S.update(lib=None, h=None, bad=_S['bad'] + 1); return None
