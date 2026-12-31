# 給 TikLive：3060 開著、ComfyRemote 被關掉時，幫忙把它打開

> 先前這份交辦已經完成。這次修訂只拿掉公開庫裡的 3060 私人網址，沒有新的交辦內容。

ComfyRemote V0.3.96 / V0.3.97 起已經做好手機這邊。

## 狀況

3060 是開著的，網路、Tailscale、TikLive 幫手版都正常，只有 ComfyRemote 這個程式被關掉了。例如被誤關、當掉，或更新失敗。這時手機打開 ComfyRemote，會看到這樣的畫面：

> 🔌 3060 開著，但 ComfyRemote 沒開
> ▶ 打開 ComfyRemote（透過 1060） ／ 🔁 重開 3060（透過 1060）

這兩顆按鈕都要 TikLive 配合，請做下面三件事。第 1 件最重要。

## 1. 1060 新增 API：叫幫手電腦打開某個程式

```
POST {BASE}/api/pc/helper/launch
Cookie: tlm_s=...（或標頭 X-TLM-PW: <網頁密碼>）
Content-Type: application/json

{"pw": "1060 的網頁密碼", "app": "ComfyRemote"}
```

**1060 收到後**：轉給 3060 的 TikLive 幫手版，讓它打開 `app` 指定的程式。

**3060 幫手版怎麼知道程式在哪**：讀 `%LOCALAPPDATA%\AppHandshake\ComfyRemote.launch.json`。ComfyRemote 每 60 秒會寫一次這個檔，格式如下：

```json
{"proto": "buddy/1", "app": "ComfyRemote", "exe": "C:\\...\\ComfyRemote.exe", "args": [], "cwd": "C:\\...", "pid": 1234, "t": 1796900000, "keep": true}
```

**打開的方式**：
- 用 `exe` 加上 `args`，工作目錄設成 `cwd`，用分離的方式開（`DETACHED_PROCESS`），不要綁在 TikLive 身上。
- 先用 `tasklist /FI "PID eq <pid>"` 查一下：那個 pid 還在，就不要再開一個，直接回 `{"ok": true, "message": "ComfyRemote 已經在跑了"}`。
- 只開 `app` 是 `ComfyRemote` 的，或是在白名單裡的。不要開任意路徑。

**要回傳什麼**：

| 情況 | 回傳 |
|---|---|
| 成功 | `{"ok": true, "message": "叫 3060 打開 ComfyRemote 了"}` |
| 找不到 launch.json | `{"ok": false, "message": "3060 上找不到 ComfyRemote 的啟動資料（它要先開過一次）"}` |
| 3060 沒回應 | `{"ok": false, "message": "3060 沒回應（睡著了？先用喚醒）"}` |

手機按下後，會每 5 秒問一次 ComfyRemote 起來了沒，最多 3 分鐘。

## 2. 1060 新增 API：重開幫手電腦（備案）

```
POST {BASE}/api/pc/helper/reboot
{"pw": "1060 的網頁密碼"}
```

讓 3060 的幫手版執行 `shutdown /r /t 5 /f`，成功時回 `{"ok": true, "message": "叫 3060 重新開機了"}`。ComfyRemote 設成開機自動執行，所以重開後會自己起來。

## 3. 3060 幫手版：互相守護（自動，不用按）

**ComfyRemote 被關掉時**：如果 `ComfyRemote.launch.json` 的 `t` 超過 3 分鐘沒更新、`keep` 是 `true`、而且 pid 已經不在了，幫手版就用上面的方式把它打開。

**反過來，幫手版也要寫自己的檔**：每 60 秒寫一次 `%LOCALAPPDATA%\AppHandshake\TikLive.launch.json`，格式同上，`app` 填 `"TikLive"`。這樣 TikLive 被關掉時，ComfyRemote 也會幫它打開。

**兩個保險**：
- 每 2 分鐘看一次就好。
- 剛開機、剛睡醒的前 3 分鐘先不判斷。
- 同一個程式 10 分鐘內最多開一次。

完整規則請看交辦單 `02_buddy`。

## 共通要求（`01_wake` 也有寫）

- **https**：1060 要用 Tailscale Serve 提供 https 網址，例如 `https://<1060>.<你的tailnet>.ts.net:8765`。
- **跨網域（CORS）**：`/login`、`/api/pc/helper/live`、`/wake`、`/reboot`、`/launch` 這幾個都要加：
  - 只允許本機私人設定裡記下的 3060 網址，絕對不要用 `*`。
  - 要允許帶 cookie（Allow-Credentials）。
  - 允許的標頭要有 `Content-Type, X-TLM-PW`。
  - `OPTIONS` 預檢一律回 204。
- **登入**：除了 cookie 之外，也接受 `X-TLM-PW` 標頭當作登入。
- **只有使用者按了按鈕才做**：除了第 3 件的互相守護，其他都不要自動做。

## 做完之後

請在 `%LOCALAPPDATA%\AppHandshake\handoff\TikLive\03_open_cr.ack` 寫入：

```json
{"sha": "<index.json 裡這份的 sha>", "state": "done", "ver": "TikLive 版本"}
```

寫好後，ComfyRemote 設定頁的「📨 交辦給 TikLive 的事」就會顯示 ✅。
