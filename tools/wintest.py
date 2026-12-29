"""在真的 Windows（GitHub 雲端打包那台）上測 procs.py：CPU 硬上限真的壓得住、量得到子程式、主程式被強制關掉時子程式跟著結束."""
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'app'))
import procs  # noqa: E402

BUSY = [sys.executable, '-c', 'while 1: pass']
if len(sys.argv) > 1:                                                           # 當「主程式」：開一個子程式、印出代號，然後被強制關掉
    p = procs.adopt(subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])); print(p.pid, flush=True); time.sleep(120)
if os.name != 'nt': print('不是 Windows，跳過'); sys.exit(0)


def measure(sec=6.0):
    procs._S['t'] = 0.0; procs.use_cpu(); time.sleep(sec); return procs.use_cpu()


n = os.cpu_count(); L = [procs.adopt(subprocess.Popen(BUSY)) for _ in range(n)]
try:
    assert not procs._S['err'], procs._S['err']
    time.sleep(1); full = measure(); assert procs.set_cap(20), procs._S['err']; time.sleep(1); low = measure(); assert procs.set_cap(100); time.sleep(1); back = measure()
    print(f'{n} 核心：不限 {full:.1f}%、限 20% → {low:.1f}%、放開 → {back:.1f}%')
    assert full > 60 and 10 < low < 30 and back > 60, (full, low, back)
finally: [p.kill() for p in L]
assert procs.run(['cmd', '/c', 'echo hi'], capture_output=True, timeout=20).stdout.strip() == b'hi'
q = subprocess.Popen([sys.executable, __file__, 'main'], stdout=subprocess.PIPE); kid = int(q.stdout.readline()); time.sleep(1); assert kid in procs._table(); q.kill(); q.wait(); time.sleep(3)
assert kid not in procs._table(), '主程式被強制關掉，子程式要跟著結束'
# V0.4.98 共用規則 8：直接問 Windows、正在關機就不開新的程式
import socket  # noqa: E402
import winend  # noqa: E402
import nvml  # noqa: E402
me = os.getpid(); exe = os.path.basename(sys.executable); assert me in procs.by_name({exe.upper()}), '用名字找得到自己'
for fam, ip in ((socket.AF_INET, '127.0.0.1'), (socket.AF_INET6, '::1')):
    s = socket.socket(fam); s.bind((ip, 0)); s.listen(); port = s.getsockname()[1]; assert procs.listen_pids(port) == {me}, (ip, port, procs.listen_pids(port)); s.close(); assert not procs.listen_pids(port)
k = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)', '有 空格 main.py']); time.sleep(1); i = procs.info(k.pid)
assert i['ParentProcessId'] == me and '有 空格 main.py' in i['CommandLine'] and os.path.samefile(i['ExecutablePath'], sys.executable) and not procs.info(0), i; k.kill()
print('看得到指令：', i['CommandLine'][:120]); print('顯示卡（雲端沒有，應該是 None）：', nvml.read())
assert not winend._sys() and not winend.ending(); winend.install(); assert __import__('ctypes').windll.kernel32.GetErrorMode() & 1, '開不起來不跳視窗'; hit = []; winend.on_end(lambda: hit.append(1)); assert procs.run(['cmd', '/c', 'echo a'], capture_output=True).returncode == 0
try:
    from PySide6.QtWidgets import QApplication, QWidget
except ImportError: print('沒有 PySide6，跳過 Qt 那段'); winend.begin('測試')
else:
    import ctypes
    app = QApplication([]); app.commitDataRequest.connect(lambda m: winend.begin('Qt')); w = QWidget(); w.show(); app.processEvents(); h = int(w.winId())
    f = ctypes.windll.user32.SendMessageW; f.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]; f.restype = ctypes.c_ssize_t
    r = f(h, 0x0011, 0, 0); print('送 WM_QUERYENDSESSION → 回', r, '收到', hit, winend._S['why']); assert r == 1 and hit == [1], '要收到，而且不擋關機'
for c in (lambda: subprocess.run(['powershell', '-Command', '1']), lambda: subprocess.Popen('cmd /c exit'), lambda: os.system('exit'), lambda: os.startfile('notepad.exe')):
    try: c(); raise SystemExit('關機中不該開得起來')
    except OSError as ex: assert '正在關機' in str(ex), ex
assert hit == [1] and winend._S['blocked'] == 4; winend.cancel(); assert procs.run(['cmd', '/c', 'echo a'], capture_output=True).returncode == 0
# V0.5.09 問 Windows「下載」「桌面」在哪（字型資料夾只有真的問到才對得上；問不到會回 home）
import wfkit  # noqa: E402
f = wfkit._shell('{FD228CB7-AE11-4AE3-864C-16F3910AB8FE}', 'no'); print('字型', f, '下載', wfkit._shell('{374DE290-123F-4565-9164-39C4925E467B}', 'Downloads')); assert f.name.lower() == 'fonts' and f.is_dir(), f
print('WINTEST_OK')
