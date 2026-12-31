# 給 TikLive：Comfy Remote「⏰ 喚醒 3060」要 1060 多開的三件事

> 先前這份交辦已經完成。這次修訂只拿掉公開庫裡的 3060 私人網址，沒有新的交辦內容。

Comfy Remote 是**瀏覽器裡的網頁**（手機 Chrome 的 PWA），不是原生 App。

- 它的網址是 `https://<3060電腦名稱>.<你的tailnet>.ts.net:7761`，伺服器就在 3060 上。
- 3060 睡著時，這頁是從手機的快取打開的，再由瀏覽器直接呼叫 1060。
- 所以照原本說明文件的「備註」，1060 要加跨網域（CORS）。另外還要用 https，因為 https 頁面呼叫 http 會被瀏覽器直接擋掉（mixed content）。

Comfy Remote V0.3.86 已經照原本的 API 寫好。呼叫的就是原本那三個 API，流程不變：

1. `POST /login`
2. `GET /api/pc/helper/live`
3. `POST /api/pc/helper/wake`（body 帶 `pw`）

送出時帶 `credentials: 'include'`，每個請求也多帶一個標頭 `X-TLM-PW: <網頁密碼>`。

## 1060 要做的

1. **用 https 網址開放**：用 Tailscale Serve 把 TikLive 網頁掛到 1060 的 ts.net 網址。
   - 例如 `tailscale serve --bg --https=8765 http://127.0.0.1:8765`。
   - 結果像 `https://<1060 機器名>.<你的tailnet>.ts.net:8765`。
   - 手機的 Comfy Remote 設定就填這個網址。
2. **這三個路徑加 CORS**（`/login`、`/api/pc/helper/live`、`/api/pc/helper/wake`）：
   - `Access-Control-Allow-Origin`：只允許本機私人設定裡記下的 3060 網址，絕對不要用 `*`，因為要帶 cookie。
   - `Access-Control-Allow-Credentials: true`
   - `Access-Control-Allow-Headers: Content-Type, X-TLM-PW`
   - `Access-Control-Allow-Methods: GET, POST, OPTIONS`
   - `OPTIONS`（預檢）直接回 `204`，回應帶上面這幾個標頭，不用檢查登入。
3. **跨網站登入**（兩個方法擇一，建議兩個都做）：
   - **cookie**：`tlm_s` 在 https 下加 `SameSite=None; Secure`，跨網站才帶得過去。
   - **標頭（比較穩）**：這兩個 API 也接受 `X-TLM-PW` 標頭當登入，密碼對就放行。這樣不用 cookie，也就不會佔用 1060 那 20 個登入名額。
     - 原因：Chrome 之後可能會擋第三方 cookie。

## 已經遵守的規則

- **只有按按鈕才叫醒**：不自動、不定時。
- **密碼只存在手機上**：存在那支手機的瀏覽器裡，不寫進 log、不放進網址。
- **查狀態有節制**：最快 5 秒一次，只在按了喚醒後的 3 分鐘內查；醒了就改問 3060 自己，不再查 1060。
- **連線逾時 10 秒**。
- **只重新登入一次**：收到 `401` 才重新登入一次。

## 再加一個（V0.3.87 起會用到）：重開幫手電腦

如果 3060 開著（`awake: true`），但 ComfyRemote 沒有回應（程式沒開或當掉），手機畫面會出現「🔁 重開 3060（透過 1060）」按鈕。ComfyRemote 本身設成開機自動執行，所以 3060 重開機後它會自己起來。

```
POST {BASE}/api/pc/helper/reboot
Cookie: tlm_s=...（或標頭 X-TLM-PW）
Content-Type: application/json

{"pw": "1060 的網頁密碼"}
```

- **1060 要做的事**：請 3060 上的 TikLive 幫手版執行重開機，例如 `shutdown /r /t 5 /f`。
- **成功時回傳**：`{"ok": true, "message": "叫 3060 重新開機了"}`。
- **3060 沒回應時**：回 `{"ok": false, "message": "3060 沒回應，沒辦法叫它重開（先用喚醒）"}`。
- **還沒做這個功能的話**：回 404 就好。ComfyRemote 收到 404 會顯示「TikLive 還沒有這個功能」。
- **CORS**：跟另外兩個 API 一樣要加。
- **呼叫時機**：一樣只有使用者在手機按確認後才會呼叫，不會自動呼叫。
