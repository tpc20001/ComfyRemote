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
print('WINTEST_OK')
