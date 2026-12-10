# 給 TikLive：怎麼收到 ComfyRemote 交辦的事（handoff/1）

ComfyRemote 有東西要 TikLive 配合時，會用「交辦單」（Markdown 檔）放在這台電腦上。TikLive 讀到後寫進自己的 log，跟著 log 一起上傳 GitHub。使用者之後叫 TikLive 的 Claude「讀 log」，Claude 就會看到這些交辦、照著做。

## 放在哪

`%LOCALAPPDATA%\AppHandshake\handoff\TikLive\`

這跟握手是同一個資料夾，`handoff\<收件程式名>\` 底下就是給那個程式的交辦。

- `*.md`：交辦單本身，例如 `HANDOFF_to_TikLive_01_wake.md`。
- `index.json`：清單，每一筆是 `{"id": "01_wake", "file": "HANDOFF_to_TikLive_01_wake.md", "from": "ComfyRemote", "ver": "0.3.92", "sha": "…", "t": 1796900000}`。
- ComfyRemote 每次啟動都會同步這個資料夾。同一份交辦內容改了，`sha` 就會變。

## TikLive 要做的

1. 每次上傳 log 前（例如每 6 小時那次），讀 `handoff\TikLive\index.json`。
2. 找出還沒處理的交辦：該 id 沒有 `<id>.ack` 檔，或 `.ack` 裡記的 `sha` 跟現在的不一樣。
3. 把那幾份 `.md` 的完整內容附進這次上傳的 log，前後加上清楚的標記，例如：
   - `=== 來自 ComfyRemote 的交辦 01_wake（V0.3.92）===`
   - `=== 交辦結束 ===`
4. 寫一個 `<id>.ack`，內容是 `{"sha": "…", "t": 時間, "state": "logged"}`，代表「已經放進 log，等 Claude 處理」。
5. Claude 照交辦做完、發版後，把 `state` 改成 `"done"`，並加上 `"ver": "TikLive 的版本"`。ComfyRemote 的設定頁會顯示每份交辦的狀態：還沒收到、已進 log、已完成。

## 給 TikLive 的 Claude

讀 log 看到上面的標記時，就照交辦單的內容做。做完發版，再把 ack 標成 done（可以做成 TikLive 啟動時自動標：新版本有實作的交辦 id 就標 done）。
