# 給 TikLive：跟 ComfyRemote 互相守護（buddy/1）

這是給 3060 上的 TikLive 幫手版用的。目的是同一台電腦上，ComfyRemote 和 TikLive 誰沒在跑，另一個就把它打開。只有兩個都沒開時才救不了。

ComfyRemote 從 V0.3.89 起已經照下面這套做好了。TikLive 照著做，就能反過來幫 ComfyRemote。

## 交換的地方

`%LOCALAPPDATA%\AppHandshake\`

就是「握手」用的同一個資料夾。

## 1. 每 60 秒寫一次自己的「怎麼打開我」

檔名是 `<程式名>.launch.json`，例如 `TikLive.launch.json`：

```json
{"proto": "buddy/1", "app": "TikLive", "exe": "C:\\...\\TikLive.exe", "args": [], "cwd": "C:\\...", "pid": 1234, "t": 1796900000, "keep": true}
```

- `exe`／`args`／`cwd`：別人要怎麼把你打開。exe 要是完整路徑。
- `pid`：你自己的行程編號。
- `t`：現在的時間（Unix 秒），每 60 秒更新一次，這就是心跳。
- `keep`：一般都是 `true`。
  - 使用者自己按「結束」關掉時，最後寫一次 `false`，意思是「是使用者關的，不要幫我打開」。
  - 電腦關機、當掉、被系統關掉的，都保持 `true`。
- 寫法：先寫 `.ltmp` 暫存檔，再改名蓋過去，別人才不會讀到寫一半的檔案。

## 2. 每 2 分鐘看一次別人的 `*.launch.json`

跳過 `proto` 不是 `buddy/1` 的、跳過自己的。其他的，以下條件**全部成立**才幫它打開：

1. `keep` 是 `true`
2. `t` 已經超過 **3 分鐘**沒更新
3. 那個 `pid` 已經不在了。用 `tasklist /FI "PID eq <pid>"` 查；查不到就當它還在，寧可不開也不要開兩個
4. 這個程式 **10 分鐘內**還沒幫它開過

打開的方式：用 `exe`＋`args`，工作目錄設成 `cwd`，用分離的方式開，不要綁在自己身上。打開後寫一行 log。

## 3. 兩個保險

- **剛啟動的頭 3 分鐘不判斷**：先等大家把自己的檔案寫好。
- **電腦剛從睡眠醒來的 3 分鐘內也不判斷**：發現自己的計時器一下子跳了很久，就是剛醒。這時大家的 `t` 都是舊的，不能據此去開別人。

## ComfyRemote 那邊

- 檔名是 `ComfyRemote.launch.json`，`app` 是 `"ComfyRemote"`。
- 設定裡有「🤝 跟 TikLive 互相守護」開關，預設開。
