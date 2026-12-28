"""V0.4.98 Windows 要關機、重開、登出時自己乖乖收工（試算表共用規則 8）. 沒有 Qt.

- ending()：是不是正在關機。兩個來源：Qt 收到「要關機了」（app.py 叫 begin）；自己問 Windows（GetSystemMetrics(SM_SHUTTINGDOWN)，不開程式、幾乎不花時間）。
- install()：這個程式裡所有「開別的程式」的地方（subprocess、os.system、os.startfile）都先過這一關：正在關機就不開。
  放在最底層，之後新加的功能不用記得要檢查。
- on_end(f)：正在關機時要做的事，只做一次。poll() 每秒由效能那條線叫一次，Qt 沒通知到也接得住。
"""
import builtins
import os
import subprocess
import threading

WIN = os.name == 'nt'
_S = builtins.__dict__.setdefault('_ak_winend', {'on': False, 'why': '', 'f': [], 'blocked': 0, 'done': False, 'inst': False})   # 熱更新後共用同一份
_LK = threading.Lock()


class Ending(OSError):
    """正在關機，不開新的程式（OSError：原本「開不起來」的處理都接得住）."""


def _sys():
    if not WIN: return False
    try:
        import ctypes
        return bool(ctypes.windll.user32.GetSystemMetrics(0x2000))              # SM_SHUTTINGDOWN
    except Exception: return False


def ending(): return bool(_S['on'] or _S.get('sys', _sys)())


def on_end(f): _S['f'] = [f]                                                   # 只留一個（熱更新後換成新的那個）


def begin(why=''):
    """開始收工。重複叫沒關係."""
    with _LK:
        _S['on'] = True; _S['why'] = _S['why'] or why
        if _S['done']: return
        _S['done'] = True
    for f in list(_S['f']):
        try: f()
        except Exception: pass


def poll():
    if not _S['on'] and _S.get('sys', _sys)(): begin('Windows 正在關機')
    return _S['on']


def cancel():
    """關機被取消：可以照常開程式了."""
    with _LK: _S.update(on=False, why='', done=False)


def _gate(what):
    if ending():
        _S['blocked'] += 1
        raise Ending(f'Windows 正在關機，不開新的程式（{os.path.basename(str(what))[:40]}）')


def install():
    if _S['inst']: return
    _S['inst'] = True
    if WIN:                                                                     # V0.5.01 FusionStitch 提的：子程式會繼承，剛好在關機那一瞬間開不起來也只是安靜結束，不跳 0xc0000142 的視窗
        try: import ctypes; k = ctypes.windll.kernel32; k.SetErrorMode(k.GetErrorMode() | 1)
        except Exception: pass
    p0 = subprocess.Popen.__init__

    def init(self, args, *a, **k):
        _gate(args if isinstance(args, str) else (list(args) or [''])[0] if not isinstance(args, os.PathLike) else args)
        return p0(self, args, *a, **k)
    subprocess.Popen.__init__ = init
    s0 = os.system

    def system(c): _gate(str(c).split(' ')[0]); return s0(c)
    os.system = system
    if hasattr(os, 'startfile'):
        f0 = os.startfile

        def startfile(p, *a, **k): _gate(p); return f0(p, *a, **k)
        os.startfile = startfile
