"""📱 手機網頁的整個頁面（HTML＋CSS＋JS 一個檔，不用網路上的東西）。V0.1.03 起外觀照 TikLive 手機版：
上面正中間浮動按鈕「📊 效能／🖥 背景／🎨 排隊」→ 浮動視窗（寬 70%、高度可拖）；分頁 生圖／歷史紀錄／設定；
設定裡分「設定／流程／更新包」，設定左邊分類（可搜尋）、右邊內容；更新包：選檔 → 先看改了什麼 → 確定更新；可以退回前面的版本。
__VER__／__NAME__／__TITLE__／__ACCENT__ 會換成 brand.json 和程式版本。"""

PAGE = r"""<!doctype html>
<html lang="zh-Hant" data-mode="dark"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#0a0e13"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes">
<link rel="manifest" href="manifest.webmanifest"><link rel="icon" href="icon-192.png"><link rel="apple-touch-icon" href="apple-touch-icon.png">
<title>__NAME__</title>
<style>
/* ===== 顏色、字型：照 TikLive 手機版 ===== */
:root{--bg:#0e1116;--nav:#0a0e13;--panel:#11161c;--card:#151a21;--line:#252c35;--line2:#2a3340;--text:#e8ecf2;--strong:#fff;--sub:#8994a4;--muted:#7f8a99;--hover:#161e28;
--tab:#11161c;--tabon:#1d2733;--tabline:#4dc9ff;--track:#2a3038;--btn:#171d26;--btnh:#222b37;--sel:#263342;
--green:#45d483;--red:#ff4d6d;--purple:#9b6dff;--orange:#f0ad4e;--pink:#ff5c8a;--blue:#4dc9ff;--accent:__ACCENT__;--safe:env(safe-area-inset-bottom,0px)}
html[data-mode=light]{--bg:#f3f5f8;--nav:#e8ecf1;--panel:#fff;--card:#fff;--line:#d5dce4;--line2:#c2cbd6;--text:#1b2430;--strong:#0b121a;--sub:#5d6978;--muted:#6b7685;--hover:#dde4ec;
--tab:#fff;--tabon:#d3e6fb;--tabline:#0a84c6;--track:#dfe5ec;--btn:#fff;--btnh:#e7ecf2;--sel:#d3e6fb}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;background:var(--bg);color:var(--text);font:14px/1.4 system-ui,-apple-system,"Segoe UI","Microsoft JhengHei","PingFang TC",sans-serif}
button{font:inherit;cursor:pointer;color:inherit}
header{position:sticky;top:0;z-index:20;background:var(--nav);border-bottom:1px solid var(--line);padding-top:env(safe-area-inset-top,0px)}
.bar{display:flex;align-items:center;justify-content:space-between;padding:8px 12px 6px}
.logo{font-weight:800;font-size:15px;color:var(--strong);display:flex;align-items:center;gap:7px;letter-spacing:.2px;white-space:nowrap;flex:none}
.logo i{width:9px;height:9px;border-radius:50%;background:var(--accent);box-shadow:0 0 8px var(--accent)}
.rt{display:flex;align-items:center;justify-content:flex-end;gap:8px;min-width:0;flex:1;margin-left:8px}
.ver{font-size:11px;color:var(--sub);border:1px solid var(--line);border-radius:8px;padding:1px 6px;white-space:nowrap;font-variant-numeric:tabular-nums}

nav{display:flex;gap:4px;padding:0 8px 8px}
nav button{flex:2 1 0;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:13.5px;background:var(--tab);border:1px solid var(--line);color:var(--sub);border-radius:9px;padding:8px 0;font-weight:700}
nav button.on{background:var(--tabon);border-color:var(--tabline);color:var(--strong)}nav button.tset{flex:1.3 1 0;font-size:13px}
nav em{font-style:normal;margin-left:5px;background:var(--green);color:#06210f;border-radius:9px;padding:0 6px;font-size:11px}
main{padding:10px 10px calc(30px + var(--safe))}
.toast{position:fixed;left:50%;top:76px;transform:translateX(-50%);background:var(--panel);border:1px solid var(--line2);color:var(--text);padding:8px 14px;border-radius:10px;z-index:9900;font-size:13px;display:none;max-width:90vw;text-align:center;box-shadow:0 6px 20px rgba(0,0,0,.4)}
.empty{color:var(--sub);text-align:center;padding:34px 0}
.btn{display:block;width:100%;margin-top:10px;padding:13px;border:0;border-radius:10px;background:var(--accent);color:#fff;font-size:16px;font-weight:800;text-align:center;text-decoration:none}
.btn.s{background:var(--btn);border:1px solid var(--line);color:var(--text);font-size:15px}.btn:disabled{opacity:.5}
.seg{display:flex;border:1px solid var(--line);border-radius:9px;overflow:hidden;flex:none}
.seg button{background:var(--card);border:0;border-left:1px solid var(--line);color:var(--sub);height:40px;min-width:34px;padding:0 9px;font-weight:800}
.seg button:first-child{border-left:0}.seg button.on{background:var(--tabon);color:var(--strong)}
/* ===== 設定：上面「設定／流程／更新包」，左邊分類（可搜尋）、右邊內容 ===== */
.stabs{display:flex;gap:6px;margin-bottom:10px}
.stabs button{flex:1;min-width:0;background:var(--tab);border:1px solid var(--line);color:var(--sub);border-radius:9px;padding:8px 2px;font-weight:700;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.stabs button[data-p=set]{flex:3}.stabs button.on{background:var(--tabon);border-color:var(--tabline);color:var(--strong)}
.s2{display:flex;gap:10px;align-items:flex-start}
.scat{position:sticky;top:calc(var(--hh,96px) + 8px);flex:none;width:clamp(92px,26vw,200px);display:flex;flex-direction:column;gap:5px;max-height:calc(100vh - var(--hh,96px) - 20px);overflow-y:auto}
.scat .sch{font-size:11px;color:var(--sub);margin:6px 4px 0;font-weight:700}
.scat button{text-align:left;background:var(--tab);border:1px solid var(--line);color:var(--sub);border-radius:9px;padding:9px 8px;font-weight:700;font-size:13px;line-height:1.25}
.scat button.on{background:var(--tabon);border-color:var(--tabline);color:var(--strong)}
.scat button small{display:block;font-size:10.5px;font-weight:400;opacity:.7;margin-top:2px;line-height:1.3}
@media (max-width:520px){.scat button small{display:none}
@media (max-width:620px){.s2{flex-direction:column;gap:8px}.scat{position:sticky;top:calc(var(--hh,96px) + 4px);z-index:5;width:100%;max-height:none;flex-direction:row;overflow-x:auto;overflow-y:hidden;gap:6px;padding:4px 0 6px;background:var(--bg);scrollbar-width:none}.scat::-webkit-scrollbar{display:none}
 .scat .sch{display:none}.scat button{flex:none;white-space:nowrap;padding:8px 12px;border-radius:999px}.scat .ssearch{flex:none;width:120px}#sbody{width:100%}}}
.ssearch{width:100%;height:34px;border-radius:9px;border:1px solid var(--line);background:var(--card);color:inherit;padding:0 8px;font-size:13px;margin-bottom:2px}
#sbody{flex:1;min-width:0}
.stt{font-size:19px;margin:2px 2px 12px;color:var(--strong)}
.ssec{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:6px 14px;margin-bottom:14px}
.ssec h3{font-size:13px;color:var(--accent);margin:10px 0 2px;letter-spacing:.5px}
.srow{padding:12px 2px;border-bottom:1px solid var(--line)}.srow:last-child{border-bottom:0}.srow>b{display:block;color:var(--strong);margin-bottom:8px}
.srow small{display:block;color:var(--sub);font-size:12px;margin-top:6px}.srow .seg{display:inline-flex;flex-wrap:wrap}.srow .seg button{height:36px}
.snote{color:var(--sub);font-size:12px;margin:12px 2px 0}
/* ===== 更新包 ===== */
.ufile{position:relative;overflow:hidden}.ufile input{position:absolute;inset:0;opacity:0;cursor:pointer;font-size:0}
.ucard{border:1px solid var(--accent);border-radius:12px;padding:12px;margin-top:10px}.ucard .uvs{font-size:17px;font-weight:800;color:var(--strong)}
.ucard ul,.upk ul{margin:8px 0 0;padding-left:18px;font-size:13.5px;line-height:1.55}
.utag{font-size:12px;padding:1px 8px;border-radius:99px;margin-left:6px;background:var(--accent);color:#fff;vertical-align:2px}.utag.old{background:var(--orange);color:#111}.utag.same{background:var(--btn);color:var(--text);border:1px solid var(--line)}
.uok{color:#45d483;font-weight:700;margin-top:8px}.ubad{color:#ff6577;margin-top:8px}.uwarn{color:#f0ad4e;font-size:13px;margin-top:8px}
.ubtns{display:flex;gap:8px}.ubtns .btn{flex:1}.umsg{margin-top:8px;min-height:18px;font-size:14px}
.upk{border:1px solid var(--line);border-radius:12px;padding:10px 12px;margin-top:8px}.uh{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}.ut{font-size:12px;color:var(--sub)}.uh small{color:var(--sub);font-size:12px}
.upk details summary{color:var(--sub);font-size:12.5px;margin-top:4px;cursor:pointer}
/* ===== 上面正中間浮動按鈕＋浮動視窗（照 TikLive） ===== */
#sysFab{position:fixed;top:calc(env(safe-area-inset-top,0px) + 7px);left:50%;transform:translateX(-50%);z-index:9810;display:flex;gap:6px;pointer-events:none}
#sysFab button{pointer-events:auto;position:relative;height:24px;padding:0 8px;border-radius:12px;border:1px solid rgba(140,150,165,.5);background:rgba(18,22,30,.88);color:#fff;font-weight:800;font-size:11px;margin:0;cursor:pointer;white-space:nowrap;box-shadow:0 2px 8px rgba(0,0,0,.35);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px)}
#sysFab button.on{background:#1f8ef1;border-color:#1f8ef1}
#sysFab em{position:absolute;top:-7px;right:-6px;font-style:normal;font-size:10px;line-height:14px;min-width:14px;padding:0 4px;border-radius:7px;background:#45d483;color:#06210f;font-weight:900}
#sysFab em[hidden]{display:none}
#sysPop{position:fixed;inset:0;z-index:9800;background:rgba(0,0,0,.28)}
.sysPopW{position:absolute;left:15%;width:70%;top:calc(env(safe-area-inset-top,0px) + 38px);height:50%;display:flex;flex-direction:column;background:var(--bg);color:var(--text);border:1px solid rgba(140,150,165,.45);border-radius:12px;box-shadow:0 14px 40px rgba(0,0,0,.6);overflow:hidden}
.sysPopW>*{zoom:.78}
@media (min-width:900px){.sysPopW{left:calc(50% - 360px);width:720px}}
@media (max-width:420px){.sysPopW{left:4%;width:92%}}
.sysPopH{display:flex;align-items:center;gap:8px;padding:8px 10px;border-bottom:1px solid rgba(127,127,127,.25)}.sysPopH b{font-size:15px;white-space:nowrap}.sysPopN{flex:1;font-size:11.5px;opacity:.6;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sysPopX{width:40px;height:32px;margin:0;border:0;border-radius:9px;background:rgba(127,127,127,.18);color:inherit;font-size:16px;cursor:pointer}
.sysPopB{flex:1 1 auto;min-height:0;overflow-y:auto;overscroll-behavior:contain;padding:8px 10px 12px;-webkit-overflow-scrolling:touch}.sysPopB .stt{display:none}
.sysPopR{flex:none;height:22px;display:flex;align-items:center;justify-content:center;cursor:ns-resize;touch-action:none;border-top:1px solid rgba(127,127,127,.25);background:rgba(127,127,127,.06)}
.sysPopR i{width:56px;height:5px;border-radius:3px;background:rgba(160,170,185,.6)}.sysPopR.on{background:rgba(31,142,241,.18)}.sysPopR.on i{background:#1f8ef1}
@media (pointer:coarse){.sysPopR{height:34px}.sysPopR i{width:70px;height:6px}}
/* ===== 電腦效能（照 TikLive：大圖＋小格子） ===== */
.pfbig canvas.pfcv{width:100%;height:170px;display:block;margin-top:6px}
.pfhd{display:flex;justify-content:space-between;align-items:baseline;padding-top:10px}.pfhd b{font-size:18px}.pfhd span{font-size:22px;font-weight:800;color:var(--strong)}
.pfax{display:flex;justify-content:space-between;font-size:11px;color:var(--sub);margin:3px 0 6px}
.pfdt{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:8px 14px;padding:6px 0 12px}.pfdt div{display:flex;flex-direction:column}.pfdt span{font-size:12px;color:var(--sub)}.pfdt b{font-size:15px;color:var(--strong);word-break:break-all}
.pft{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;margin-bottom:14px}
.pftl{display:flex;gap:8px;align-items:center;text-align:left;background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:8px;color:var(--text)}
.pftl.on{border-color:var(--accent);background:var(--tabon)}.pftl canvas{width:56px;height:40px;flex:none}.pftl div{min-width:0;display:flex;flex-direction:column}
.pftl b{font-size:13px;color:var(--strong)}.pftl span{font-size:15px;font-weight:800}.pftl small{font-size:11px;color:var(--sub);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pftemp{display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:8px;padding:8px 0 12px}
.pftemp div{background:var(--btn);border:1px solid var(--line);border-radius:10px;padding:8px 10px;display:flex;flex-direction:column}.pftemp span{font-size:12px;color:var(--sub)}.pftemp b{font-size:20px;color:var(--strong)}
.pftemp b.warm{color:#f0ad4e}.pftemp b.hot{color:#ff4d6d}
/* ===== 後台狀態（照 TikLive） ===== */
.bgs{display:flex;flex-direction:column;gap:8px;font-size:13.5px}.bgsHd{display:flex;align-items:baseline;gap:10px}.bgsHd b{font-size:16px}.bgsSum{font-size:13px;opacity:.85}.bgsNote{font-size:12px;opacity:.7}
.bgsC{border:1px solid var(--line);border-radius:12px;padding:8px 10px;background:var(--card)}.bgsC.idle{opacity:.6;padding:6px 10px}
.bgsCH{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.bgsCH b{flex:1}.bgsCH span{font-size:12px;opacity:.8}.bgsCN{font-size:11.5px;opacity:.65;margin:2px 0 4px}
.bgsI{display:flex;align-items:center;gap:8px;padding:6px 0;border-top:1px solid var(--line)}.bgsI>i{font-style:normal;flex:none;width:18px;text-align:center}.bgsI.run>i{color:#3ccf8e}.bgsI.wait>i{opacity:.7}
.bgsT{flex:1;min-width:0}.bgsT b{display:block;font-size:13px;font-weight:650;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.bgsT small{font-size:11.5px;opacity:.7}
.bgsT u{display:block;height:4px;border-radius:2px;background:rgba(127,127,127,.25);margin-top:4px;overflow:hidden}.bgsT u s{display:block;height:100%;background:#3fb6f2;text-decoration:none}
.bgsI button,.bgsB{flex:none;height:28px;padding:0 10px;border-radius:999px;border:1px solid rgba(255,101,119,.55);background:transparent;color:#ff6577;font-weight:700;cursor:pointer}
.bgsB.g{border-color:rgba(69,212,131,.6);color:#45d483}.bgsB.n{border-color:var(--line2);color:var(--text)}
.bgsLst{max-height:252px;overflow-y:auto;overscroll-behavior:contain}.bgsGuard{color:#f0ad4e;font-weight:700}
/* ===== 共用小元件（生圖、歷史用） ===== */
.grow{flex:1;min-width:0}.mu{color:var(--sub);font-size:12px}
.tic{font-style:normal}@media(max-width:560px){.tic{display:none}nav button{font-size:12.5px!important;padding:8px 0!important}nav{gap:3px;padding:0 6px 8px}}
.psbar{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-top:8px}.psgrp{margin-top:8px;border:1px solid var(--line);border-radius:12px;padding:6px 10px}.psgrp>summary{cursor:pointer;font-weight:700;padding:4px 0}.psgrp .row{margin-top:6px}
.pill{background:var(--btn);border:1px solid var(--line2);border-radius:14px;padding:4px 11px;font-size:12.5px;color:var(--text)}
.pill:hover{background:var(--btnh)}.pill.ok{border-color:var(--green);color:var(--green)}.pill.wa{border-color:var(--orange);color:var(--orange)}.pill.er{border-color:var(--red);color:var(--red)}
.pill.acc{background:var(--accent);border-color:var(--accent);color:#fff;font-weight:800}a.pill{text-decoration:none}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:10px 14px;margin:0 0 14px}
.panel h3{margin:4px 0 8px;font-size:13px;color:var(--accent);letter-spacing:.5px}
.row{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.pg{height:6px;background:var(--track);border-radius:3px;overflow:hidden}.pg i{display:block;height:100%;background:var(--blue)}
.it{border-top:1px solid var(--line);padding:7px 0}.it:first-child{border-top:0}
input,select{background:var(--card);border:1px solid var(--line2);border-radius:8px;padding:6px 8px;color:var(--strong);font:inherit}
pre{white-space:pre-wrap;word-break:break-all;font-size:11.5px;background:var(--card);border-radius:8px;padding:8px;max-height:60vh;overflow:auto}
#login{max-width:320px;margin:18vh auto;text-align:center}#login input{width:100%;font-size:20px;text-align:center;letter-spacing:4px;margin:12px 0}
textarea{width:100%;background:var(--card);border:1px solid var(--line2);border-radius:10px;padding:9px 10px;color:var(--strong);font:inherit;font-size:15px;resize:vertical}
.gpicks{width:80%;margin:0 auto;display:flex;gap:8px;align-items:stretch}.gpicks .drop{flex:1;min-width:0;width:auto;margin:0 0 8px;padding:10px 6px}.gpicks.multi .drop img{max-height:22vh}
.slt{font-size:12px;font-weight:800;color:var(--strong);margin-bottom:4px}
.drop{width:80%;margin:0 auto 8px;border:2px dashed var(--line2);border-radius:12px;padding:18px 10px;text-align:center;color:var(--sub);cursor:pointer}   /* 80% 寬：左右留空，手指在邊邊滑才不會點到選照片 */
.drop img{max-width:100%;max-height:30vh;border-radius:8px;display:block;margin:0 auto}
.big{width:100%;padding:12px;font-size:16px;border-radius:12px;margin-top:8px}
.gsel{flex:1;min-width:0}
.job{border-top:1px solid var(--line);padding:9px 0}.job:first-child{border-top:0}
.clamp{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.th{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0;align-items:center}
.th img{height:120px;max-width:46%;object-fit:cover;border-radius:8px;cursor:pointer;background:var(--card)}.th img.src,.th video.src{height:60px;opacity:.75;border-radius:8px}
.vo{display:flex;flex-direction:column;gap:4px;align-items:flex-start}.vo video{max-height:46vh;max-width:100%;border-radius:8px;background:#000}
#gmod{margin-top:6px}#gmod .bgsC{border-color:var(--orange)}
/* 進度條 */.gpbw{display:flex;align-items:center;gap:8px;margin:6px 0 3px}.gpbw .gpb{flex:1;height:10px;border-radius:5px}.gpbw .gpb i{background:linear-gradient(90deg,#1f8ef1,#4dc9ff);border-radius:5px;transition:width .9s linear}.gpp{font-size:13px;color:var(--strong);min-width:42px;text-align:right;font-variant-numeric:tabular-nums}
/* 歷史：照日期收摺、精簡、選取 */
.hday{border-top:1px solid var(--line);padding:4px 0}.hday:first-child{border-top:0}.hday>summary{cursor:pointer;padding:6px 0;font-size:14px}
#hl.compact .job{padding:6px 0}#hl.compact .job:not(.open) .hx{display:none}#hl.compact .job:not(.open) .clamp{-webkit-line-clamp:1}
#hl.compact .job:not(.open) .th img,#hl.compact .job:not(.open) .th video{height:44px;max-width:30%}#hl.compact .job:not(.open) .vo .pill{display:none}#hl.compact .job{cursor:pointer}
.pill.on{background:var(--tabon);border-color:var(--tabline);color:var(--strong)}
.hck{width:20px;height:20px;margin:0 2px 0 0}
#hsb{position:fixed;left:8px;right:8px;bottom:calc(8px + var(--safe));z-index:9700;background:var(--panel);border:1px solid var(--tabline);border-radius:12px;padding:8px 10px;display:flex;flex-wrap:wrap;gap:6px;align-items:center;box-shadow:0 6px 24px rgba(0,0,0,.5)}
#hsb>span{flex:1 1 100%}
body.hsel main{padding-bottom:150px}
#gpar details{border-top:1px solid var(--line);padding:2px 0}#gwi{font-size:11.5px;line-height:1.35}#gpar summary{cursor:pointer;padding:3px 0;font-size:13px}
.pgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(96px,1fr));grid-auto-flow:row dense;gap:5px 8px;padding:3px 0 6px}
.pc{display:flex;flex-direction:column;gap:1px;min-width:0}.pc>label{font-size:11px;color:var(--sub);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pc input,.pc select{width:100%;min-width:0;height:32px;padding:3px 6px;font-size:13px;border-radius:7px}
.pc.w2{grid-column:span 2}.pc.wf{grid-column:1/-1}
.pc.b{flex-direction:row;align-items:center;gap:6px;font-size:12px;color:var(--text);cursor:pointer;align-self:end;height:32px}.pc.b input{width:18px;height:18px;flex:none}.pc.b span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#ov{position:fixed;inset:0;background:#06070a;z-index:9850;display:none;flex-direction:column;align-items:center;justify-content:center;padding:env(safe-area-inset-top,0) 8px env(safe-area-inset-bottom,0)}
#cmp{position:relative;display:none;touch-action:none;user-select:none;-webkit-user-select:none;max-width:100%;max-height:78vh;overflow:hidden;border-radius:6px}
#cmp img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;max-height:none;pointer-events:none}
#cmpb{position:absolute;inset:0;clip-path:inset(0 0 0 50%)}
#cmpsk{position:absolute;inset:0;width:100%;height:100%;object-fit:fill;mix-blend-mode:screen;opacity:.9;pointer-events:none;display:none}
#cmpl{position:absolute;top:0;bottom:0;left:50%;width:3px;margin-left:-1.5px;background:#fff;box-shadow:0 0 6px #000}
#cmpl i{position:absolute;top:50%;left:50%;width:38px;height:38px;margin:-19px 0 0 -19px;border-radius:50%;background:#fff;box-shadow:0 0 8px #000}
#cmpl i:after{content:'⇆';position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#222;font-size:20px;font-style:normal;font-weight:900}
#cmp .cl,#cmp .cr{position:absolute;top:8px;background:rgba(0,0,0,.55);color:#fff;border-radius:8px;padding:2px 8px;font-size:12px}#cmp .cl{left:8px}#cmp .cr{right:8px}
#ov>img{max-width:80vw;max-height:78vh;object-fit:contain}
#ov .ovnav{position:absolute;top:50%;margin-top:-28px;width:44px;height:56px;border:0;border-radius:10px;background:rgba(255,255,255,.14);color:#fff;font-size:28px;font-weight:900;z-index:2}
#ovp{left:4px}#ovnx{right:4px}#ovn{position:absolute;top:calc(8px + env(safe-area-inset-top,0px));left:0;right:0;text-align:center;color:#ccc;font-size:12.5px}
#fpk{position:fixed;inset:0;z-index:9860;background:#05080c;display:none;flex-direction:column;padding:calc(8px + env(safe-area-inset-top,0px)) 10px calc(10px + env(safe-area-inset-bottom,0px));overflow-y:auto}
#fpk video{width:100%;max-height:46vh;background:#000;border-radius:8px;object-fit:contain}
#fpk .fpn{font-size:22px;font-weight:900;text-align:center;margin:6px 0 2px}#fpk .fpn small{font-size:13px;color:var(--sub);font-weight:600}
#fpr{width:100%;height:34px;margin:4px 0}
#fpk .fpb{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}#fpk .fpb button{padding:12px 0;font-size:15px;font-weight:800}
#fpsel{display:flex;gap:6px;overflow-x:auto;padding:6px 0;min-height:86px}#fpsel .fc{position:relative;flex:0 0 auto;text-align:center;font-size:11.5px;color:var(--sub)}
#fpsel .fc img{height:64px;border-radius:6px;display:block;border:2px solid transparent}#fpsel .fc.cur img{border-color:var(--accent)}
#fpsel .fc i{position:absolute;top:-4px;right:-4px;width:20px;height:20px;border-radius:50%;background:var(--red);color:#fff;font-style:normal;font-size:12px;line-height:20px}
details.hgrp{border:1px solid var(--tabline);border-radius:12px;margin:6px 0;background:rgba(139,92,246,.05)}
details.hgrp>summary{list-style:none;padding:8px 10px;cursor:pointer}details.hgrp>summary::-webkit-details-marker{display:none}
details.hgrp>summary .gT{display:flex;gap:6px;align-items:center;flex-wrap:wrap}details.hgrp>summary .gT:before{content:'▸';color:var(--sub)}details.hgrp[open]>summary .gT:before{content:'▾'}
details.hgrp>summary .gS{display:flex;gap:3px;overflow:hidden;margin-top:5px}details.hgrp>summary .gS img{height:42px;border-radius:4px}
details.hgrp>.gB{padding:0 8px 8px}details.hgrp .job{margin-left:6px}
.mg{border:1px solid var(--tabline);border-radius:10px;padding:6px;margin:4px 0 8px;background:var(--panel)}
.wfB{display:flex;gap:6px;align-items:flex-start}.wfB>div{flex:1 1 0;min-width:0;display:flex;flex-direction:column;gap:6px}.wfI{position:relative;border-radius:8px;overflow:hidden;background:#111;cursor:zoom-in}.wfI img{width:100%;height:auto;display:block}.wfI i{position:absolute;left:4px;bottom:4px;background:rgba(0,0,0,.55);color:#fff;font:700 11px/1.5 system-ui;padding:0 5px;border-radius:4px}.wfI i.k{left:auto;right:4px}.wfI i.g{left:auto;right:4px;width:22px;height:22px;padding:0;box-sizing:border-box;border:2px solid #0b0e13;border-radius:50%;color:#0b0e13;font:800 13px/18px system-ui;text-align:center}.wfI i.g+i.k{right:30px}.gcntg{white-space:nowrap;font-weight:700}.gcntg i.g{display:inline-block;width:20px;height:20px;border-radius:50%;color:#0b0e13;font:800 13px/20px system-ui;text-align:center;vertical-align:-3px}.wfI i.v{bottom:auto;top:4px;color:#ffd479}
.mgH{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin-bottom:5px}.mgH b{font-size:14px}
.mgPg{position:relative;overflow:hidden;background:#000;border-radius:6px}
.mgGrid{position:relative;margin:0 auto}.mgG{position:absolute;overflow:hidden;background:#111;cursor:zoom-in}
.mgG img{width:100%;height:100%;object-fit:cover;object-position:50% var(--mgfy,50%);display:block;pointer-events:none}
.mgLb{position:absolute;transform:translateY(-100%);background:rgba(0,0,0,.55);color:#fff;font-size:11px;font-weight:700;padding:0 5px;border-radius:4px;z-index:900;pointer-events:none;white-space:nowrap}
.mgGrip{height:20px;display:flex;align-items:center;justify-content:center;cursor:ns-resize;touch-action:none;margin-top:2px}.mgGrip i{width:56px;height:5px;border-radius:3px;background:var(--sub);opacity:.6}.mgGrip.on i{background:var(--accent);opacity:1}
.mgTool{display:flex;flex-wrap:wrap;gap:5px;align-items:center;margin-top:4px}.mgTool button{padding:6px 9px;font-size:13px}
.mgFy{display:inline-flex;align-items:center;gap:2px;border:1px solid var(--tabline);border-radius:9px;padding:1px}.mgFy button{padding:5px 7px;border:0;background:transparent}.mgFy em{font-style:normal;min-width:28px;text-align:center;font-size:12px}
.mgLy{display:flex;flex-wrap:wrap;gap:4px;margin-top:5px}.mgLy button{padding:5px 9px;font-size:13px}.mgLy button.on{background:var(--accent);color:#fff;border-color:var(--accent)}
.mgOpt{margin-top:6px;border-top:1px dashed var(--tabline);padding-top:6px;display:grid;gap:6px}.mgOpt .r{display:flex;align-items:center;gap:6px;flex-wrap:wrap}.mgOpt .r>b{min-width:52px;font-size:12.5px}
.mgOpt .seg2 button{padding:4px 8px;font-size:12.5px}.mgOpt .seg2 button.on{background:var(--accent);color:#fff}
.ftag{display:inline-block;background:rgba(139,92,246,.18);color:#c4b5fd;border-radius:6px;padding:0 6px;font-size:11.5px;font-weight:700}
#ov .row{margin-top:10px;justify-content:center}
/* 🖥 網頁版：大螢幕置中、寬一點 */
body.pc main,body.pc header .bar,body.pc nav{max-width:1100px;margin-left:auto;margin-right:auto}

/* ===== 🎨 生圖頁 V2：卡片分段＋方格縮圖＋底部固定「開始」 ===== */
nav{gap:8px;padding:2px 12px 10px}
nav button{border-radius:12px;padding:9px 0;transition:background .15s,border-color .15s}
nav button.on{background:linear-gradient(180deg,rgba(124,92,255,.22),rgba(124,92,255,.08));border-color:rgba(140,110,255,.75);box-shadow:0 0 0 1px rgba(140,110,255,.18) inset}
#genv{display:flex;flex-direction:column;gap:12px;max-width:760px;margin:0 auto}
.gstat{display:flex;gap:6px;align-items:center;overflow-x:auto;scrollbar-width:none}.gstat::-webkit-scrollbar{display:none}
.gstat span{display:inline-flex;align-items:center;gap:6px;height:26px;padding:0 10px;border-radius:13px;background:var(--card);border:1px solid var(--line);font-size:12px;color:var(--sub);white-space:nowrap}
.gstat span.ok{color:var(--green);border-color:rgba(69,212,131,.35)}.gstat span.bad{color:var(--red);border-color:rgba(255,77,109,.4)}
.gstat i{width:7px;height:7px;border-radius:50%;background:currentColor;box-shadow:0 0 6px currentColor}
.gcard{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:14px}
.ghd{display:flex;align-items:center;gap:8px;margin-bottom:12px}.ghd b{font-size:15px;color:var(--strong)}.ghd .mu{font-size:12px}
.gnum{width:22px;height:22px;border-radius:50%;flex:none;display:inline-flex;align-items:center;justify-content:center;font-size:12px;font-weight:800;color:#fff;background:linear-gradient(135deg,#8b5cf6,#4f7cff)}
#genv .gpicks{width:100%;margin:0}#genv .gpicks:not(.multi) #gpick{border:0;padding:0;margin:0;width:100%;cursor:default;text-align:left}
.gtiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(72px,1fr));gap:8px}
.gtiles.one{grid-template-columns:minmax(0,200px) 84px}
.gtile{position:relative;aspect-ratio:3/4;border-radius:12px;overflow:hidden;background:var(--card);border:1px solid var(--line)}
.gtile img{width:100%;height:100%;object-fit:cover;display:block}
.gtile .gx{position:absolute;top:5px;right:5px;width:26px;height:26px;border-radius:50%;border:0;background:rgba(10,12,16,.62);color:#fff;font-size:13px;line-height:26px;padding:0;-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px)}
.gtile .gx:active{background:var(--red)}
.gtile .gi{position:absolute;left:5px;top:5px;min-width:20px;height:20px;padding:0 6px;border-radius:10px;background:rgba(10,12,16,.6);color:#fff;font-size:11px;font-weight:800;line-height:20px;text-align:center}
.gtile .ftag{position:absolute;left:5px;bottom:5px;background:rgba(124,92,255,.85);color:#fff}
.gadd{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;border:1.5px dashed var(--line2);background:transparent;color:var(--sub);cursor:pointer;font-size:28px;font-weight:300}
.gadd small{font-size:11.5px;font-weight:600}.gadd:active{background:var(--hover)}
.gempty{display:flex;flex-direction:column;align-items:center;gap:6px;padding:28px 12px;border:1.5px dashed var(--line2);border-radius:14px;color:var(--sub);cursor:pointer;text-align:center}
.gempty .ic{width:52px;height:52px;border-radius:16px;display:flex;align-items:center;justify-content:center;font-size:26px;background:linear-gradient(135deg,rgba(139,92,246,.25),rgba(79,124,255,.18))}
.gempty b{color:var(--strong);font-size:15px}
.gfoot{display:flex;align-items:center;gap:8px;margin-top:12px;flex-wrap:wrap}
.gbadge{display:inline-flex;align-items:center;gap:5px;height:26px;padding:0 10px;border-radius:13px;background:rgba(139,92,246,.16);color:#c4b5fd;font-size:12.5px;font-weight:800}
html[data-mode=light] .gbadge{color:#6d28d9}
.gclr{margin-left:auto;height:28px;padding:0 12px;border-radius:14px;border:1px solid rgba(255,77,109,.45);background:transparent;color:var(--red);font-size:12.5px;font-weight:700}
.gsrc{display:flex;gap:8px;margin-top:12px}
.gchip{flex:1;display:inline-flex;align-items:center;justify-content:center;gap:6px;height:38px;border-radius:12px;border:1px solid var(--line2);background:var(--btn);color:var(--text);font-size:13px;font-weight:600}
.gchip:active{background:var(--btnh)}
#genv textarea{border-radius:12px;padding:12px;font-size:16px;line-height:1.5;min-height:92px;background:var(--card);border-color:var(--line2)}
#genv textarea:focus,#genv select:focus,#genv input:focus{outline:none;border-color:#8b5cf6;box-shadow:0 0 0 3px rgba(139,92,246,.18)}
.gppl{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:8px}.gppl:empty{display:none}
.gppl button{height:28px;padding:0 10px;border-radius:14px;border:1px solid rgba(77,201,255,.4);background:rgba(77,201,255,.08);color:var(--blue);font-size:12.5px;font-weight:700}
.gppl .mu{font-size:11.5px}
#gh3{margin-top:8px}#gh3 a{color:var(--blue);font-weight:700;text-decoration:none}
#gnd{margin-top:10px}#gnd summary{font-size:12.5px;cursor:pointer}#gnd textarea{min-height:60px;margin-top:6px;font-size:14px}
#genv select{-webkit-appearance:none;appearance:none;height:46px;border-radius:12px;padding:0 34px 0 14px;font-size:15px;background:var(--card) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8'%3E%3Cpath d='M1 1l5 5 5-5' stroke='%238994a4' stroke-width='1.8' fill='none' stroke-linecap='round'/%3E%3C/svg%3E") no-repeat right 13px center}
.gbig{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:10px}.gbb{display:flex;flex-direction:column;align-items:flex-start;gap:2px;padding:12px 12px;border-radius:14px;border:1.5px solid var(--line);background:var(--card2,rgba(255,255,255,.04));color:var(--text);text-align:left;min-height:74px}
.gbb .ic{font-size:20px}.gbb b{font-size:14.5px}.gbb small{color:var(--sub);font-size:12px}.gbb.on{border-color:var(--accent);background:color-mix(in srgb,var(--accent) 16%,transparent)}.gbb.both{grid-column:1/-1;flex-direction:row;align-items:center;gap:10px;min-height:0;padding:9px 12px}
.gtcat,.gtlist{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:8px}
.gtcat,.gpls{flex-wrap:nowrap!important;overflow-x:auto;scrollbar-width:none;-webkit-overflow-scrolling:touch;padding-bottom:2px;mask-image:linear-gradient(90deg,#000 88%,transparent)}.gtcat::-webkit-scrollbar,.gpls::-webkit-scrollbar{display:none}.gtcat>*,.gpls>*{flex:none}.gtlist{padding:8px;border-radius:12px;background:rgba(255,255,255,.03);border:1px dashed var(--line)}
.gpc.on{border-color:var(--accent);color:var(--text);background:color-mix(in srgb,var(--accent) 18%,transparent)}.gpc.kp input{display:none}
.gqual{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:8px 0 2px}.gqual:empty{display:none}.gqual small{opacity:.6;font-size:11px}
#mkdot{position:absolute;border-radius:50%;border:2px solid #fff;background:rgba(255,45,85,.35);pointer-events:none}
.gcr.gmk{left:auto;right:6px}.gcr.gmk.on{background:#ff2d55}
.gcr{position:absolute;left:6px;bottom:6px;border:0;border-radius:999px;padding:4px 9px;font-size:12px;font-weight:700;background:rgba(0,0,0,.6);color:#fff;backdrop-filter:blur(4px)}
.crsc{overflow:auto;max-width:100%;max-height:calc(100vh - 230px);-webkit-overflow-scrolling:touch}
.shc{gap:6px;flex-wrap:wrap;align-items:center}.shd{display:grid;grid-template-columns:repeat(auto-fill,minmax(104px,1fr));gap:8px;margin-bottom:12px}.shf{background:var(--card,#151821);border:1px solid var(--tabline);border-radius:12px;padding:6px;color:var(--strong);display:flex;flex-direction:column;gap:3px;text-align:left;min-width:0}.shf img,.shf i{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:8px;background:rgba(127,127,127,.15);display:flex;align-items:center;justify-content:center;font-size:30px;font-style:normal}.shf b{font-size:14px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.shf small{color:var(--sub)}
.shg{display:grid;grid-template-columns:repeat(auto-fill,minmax(104px,1fr));gap:8px}.shi{position:relative;border-radius:10px;overflow:hidden;background:var(--card,#151821);cursor:pointer;border:3px solid transparent}.shi img{width:100%;aspect-ratio:1;object-fit:cover;display:block}.shi small{display:block;padding:3px 6px;font-size:11px;line-height:1.35;color:var(--sub);overflow-wrap:anywhere;max-height:46px;overflow:hidden}.shi.on{border-color:#8b5cf6}.shi.on::after{content:"✔";position:absolute;right:4px;top:4px;background:#8b5cf6;color:#fff;border-radius:50%;width:24px;height:24px;display:flex;align-items:center;justify-content:center}
.shb{position:sticky;bottom:calc(8px + var(--safe));display:flex;gap:6px;flex-wrap:wrap;align-items:center;background:var(--panel);border:1px solid var(--tabline);border-radius:12px;padding:10px;margin-top:10px;z-index:5}body.pc .shd,body.pc .shg{grid-template-columns:repeat(auto-fill,minmax(150px,1fr))}
#shOv{position:fixed;inset:0;z-index:10070;background:var(--bg,#0d0f14);overflow:auto;padding:calc(10px + env(safe-area-inset-top,0px)) 12px 24px}#svOv{position:fixed;inset:0;z-index:10080;background:rgba(0,0,0,.94);display:flex;flex-direction:column;align-items:center;gap:10px;padding:calc(10px + env(safe-area-inset-top,0px)) 12px calc(14px + var(--safe))}#svOv>img{flex:1;min-height:0;max-width:100%;object-fit:contain}
.shp{position:fixed;inset:0;z-index:10090;background:rgba(0,0,0,.7);display:flex;align-items:center;justify-content:center;padding:16px}.shpi{background:var(--card,#151821);color:var(--strong);border-radius:16px;padding:16px;width:min(380px,100%);max-height:86vh;overflow:auto;display:flex;flex-direction:column;gap:10px}#shkB{position:fixed;left:12px;right:12px;bottom:calc(90px + var(--safe));z-index:100010;background:var(--panel,#1b2030);border:1px solid #45d483;color:var(--strong);border-radius:12px;padding:12px;display:flex;gap:10px;align-items:center;justify-content:space-between}
.pzt{display:inline-flex;flex-direction:column;align-items:center;gap:3px}
/* V0.5.04 瀑布流：照片照原本的比例，哪一欄短就往哪一欄放（順序不變） */
.mas{display:grid;grid-auto-rows:4px;column-gap:8px!important;row-gap:0!important}.mas>*{align-self:start;min-width:0}.mas img{width:100%!important;height:auto!important;aspect-ratio:auto 1/1!important;object-fit:cover;max-width:none!important;max-height:none!important;background:rgba(127,127,127,.15)}.mas>.ofI,.mas>.plI,.mas>.gtile{aspect-ratio:auto!important;height:auto;min-height:44px}
.shg{-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}.shg img{pointer-events:none;-webkit-user-drag:none}.shg.drag{touch-action:none}.shg .shi{transition:transform .12s}.shi.on img{opacity:.75}
#genv.favm #gkind,#genv.favm #gmode,#genv.favm #grcp,#genv.favm #gbig,#genv.favm #gvar,#genv.favm #gtour{display:none!important}.gfavb .gkb{padding-top:8px;padding-bottom:8px}.shpi input[type=checkbox]{width:22px!important;height:22px;flex:none;margin:0}.shpi label.row{flex-wrap:nowrap;align-items:center}.favl{margin-top:8px;max-height:46vh;overflow:auto}.fvrow{display:flex;gap:8px;align-items:center;padding:8px;border:1px solid var(--line);border-radius:12px;margin-bottom:6px;cursor:pointer}.fvrow>div{flex:1;min-width:0}.fvrow b{display:block;overflow-wrap:anywhere;font-size:14.5px}.fvrow small{display:block;font-size:12px}.fvrow.on{border-color:#8b5cf6;background:rgba(139,92,246,.18)}.docr{border:1px solid var(--tabline);border-radius:12px;padding:10px;display:flex;flex-direction:column;gap:5px}.docr b{overflow-wrap:anywhere}.docr.on{border-color:#45d483}
#crp{position:fixed;inset:0;z-index:100000;background:#0b0d12;display:flex;flex-direction:column;align-items:center;gap:10px;padding:12px;padding-bottom:calc(12px + env(safe-area-inset-bottom))}
.crtop{display:flex;gap:8px;align-items:center;width:100%;max-width:900px;color:#fff}.crwrap{position:relative;touch-action:none;flex:none}.crwrap canvas{display:block;border-radius:6px}
#crr{position:absolute;border:2px solid #fff;box-shadow:0 0 0 9999px rgba(0,0,0,.55);cursor:move;touch-action:none}#crr::after{content:attr(data-sz);position:absolute;left:4px;top:4px;font-size:11px;color:#fff;background:rgba(0,0,0,.5);padding:1px 5px;border-radius:6px}
#crr .crh{position:absolute;right:-14px;bottom:-14px;width:30px;height:30px;border-radius:50%;background:#fff;border:3px solid var(--accent);cursor:nwse-resize}#crr .crh.tl{right:auto;bottom:auto;left:-14px;top:-14px}#crr .crh.tr{bottom:auto;top:-14px;cursor:nesw-resize}#crr .crh.bl{right:auto;left:-14px;cursor:nesw-resize}#crr:has(.tl)::after{left:20px}
#fcOv{position:fixed;inset:0;z-index:100000;background:#0b0d12;color:#fff;display:flex;flex-direction:column;align-items:center;gap:10px;padding:calc(12px + env(safe-area-inset-top,0px)) 12px calc(14px + var(--safe))}#fcOv canvas{touch-action:none;border-radius:8px;max-width:100%}#fcOv .row{gap:8px;flex-wrap:wrap;justify-content:center;align-items:center}
.crbar{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;max-width:900px}#crp .gpc{color:#fff}
.slim{margin-top:10px;padding:10px;border:1px solid var(--line);border-radius:12px}.slr{gap:8px;padding:6px 0;border-bottom:1px dashed var(--line);font-size:13.5px}
.grcp{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:0 0 10px}.grcp:empty{display:none}.gpc.rc{border-color:var(--accent);font-weight:700}.gpc.rc i{font-style:normal;opacity:.5;margin-left:6px}
.gref{margin-top:8px}.grefh{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-top:6px}.grefh img{width:44px;height:44px;object-fit:cover;border-radius:8px;cursor:pointer;border:1px solid var(--line)}.grefc{display:flex;gap:10px;align-items:center;padding:8px;border:1px solid var(--accent);border-radius:12px}.grefc img{width:54px;height:54px;object-fit:cover;border-radius:8px}.grefc .mu{font-size:12px}
#ovi.ovz,#cmp.ovz{transform:scale(2.5);transition:transform .15s;position:relative;z-index:2}#ovi,#cmp{transition:transform .15s}
.ovact{display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin-top:8px}.ovact .pill{display:inline-flex;align-items:center;justify-content:center;height:40px;padding:0 16px;font-size:14.5px}.ovact.sm .pill{height:34px;padding:0 12px;font-size:13px;background:rgba(255,255,255,.06)}.ovact.sm .pill.er{color:var(--red)}
.ovpt{cursor:pointer;color:#ddd;font-size:13px;max-width:min(92vw,720px);margin:0 auto 4px;text-align:center;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.gadv{margin-top:10px}.gadv>summary{cursor:pointer;padding:10px 12px;border:1px solid var(--line);border-radius:12px;font-weight:700;list-style:none}.gadv>summary::-webkit-details-marker{display:none}.gadv[open]>summary{margin-bottom:8px}
.gfold{margin:8px 0}.gfold>summary{cursor:pointer;list-style:none;display:flex;align-items:center;gap:8px;min-height:40px;padding:6px 12px;border:1px solid var(--line);border-radius:12px;font-weight:700;font-size:13.5px;color:var(--strong)}.gfold>summary::-webkit-details-marker{display:none}.gfold>summary small{font-weight:400;color:var(--sub);flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.gfold>summary:after{content:'▾';color:var(--sub);margin-left:auto}.gfold[open]>summary:after{content:'▴'}.gfold[open]>summary{margin-bottom:8px}
.pwi{border:1px solid var(--line);border-radius:12px;padding:10px 12px;margin-top:8px;font-size:14px;line-height:1.6}.pwi.on{border-color:var(--accent)}.pwi .en{color:var(--sub);font-size:12.5px;margin-top:4px}
.gadv.flat>summary{display:none}#gwi.big{display:none}
.gmb{display:grid;grid-template-columns:repeat(2,1fr);gap:6px;margin-bottom:8px}.gmb .gbb{min-height:0;padding:9px 8px}.gmb .gbb b{font-size:13.5px}.gmb .gbb small{font-size:11px;line-height:1.3}
.gmode{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:0 0 12px}.gmo{display:flex;flex-direction:column;align-items:center;gap:2px;padding:10px 4px;border-radius:14px;border:1.5px solid var(--line);background:var(--card);color:var(--sub)}
.gmo span{font-size:22px}.gmo b{font-size:12.5px;color:var(--text)}.gmo.on{border-color:var(--accent);background:color-mix(in srgb,var(--accent) 18%,var(--card))}.gmo.on b{color:var(--strong,#fff)}.gmo.off{opacity:.45}
.gvar{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px}.gvar:empty{display:none}
.gtool{margin-bottom:8px}.tgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}.tbtn{display:flex;flex-direction:column;align-items:center;gap:1px;padding:8px 2px;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--text)}
.tbtn span{font-size:20px}.tbtn b{font-size:12.5px}.tbtn small{font-size:10px;color:var(--sub);line-height:1.2;text-align:center}.tbtn.on{border-color:var(--accent);background:color-mix(in srgb,var(--accent) 16%,var(--card))}
.gwrow{display:flex;gap:8px}.gwrow #gw{flex:1;min-width:0;font-weight:700}.gwrow #gc{flex:none;width:92px}
#gwi{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;font-size:12px}
#gwi .gt{display:inline-flex;align-items:center;height:24px;padding:0 9px;border-radius:12px;background:var(--card);border:1px solid var(--line);color:var(--sub);white-space:nowrap;max-width:100%;overflow:hidden;text-overflow:ellipsis}
#gpar{margin-top:12px;display:flex;flex-direction:column;gap:8px}
#genv #gpar details{border:1px solid var(--line);border-radius:12px;padding:0 12px;background:var(--card)}
#genv #gpar summary{list-style:none;display:flex;align-items:center;gap:6px;padding:11px 0;font-size:14px}
#genv #gpar summary::-webkit-details-marker{display:none}
#genv #gpar summary:after{content:'';margin-left:auto;width:8px;height:8px;border-right:2px solid var(--sub);border-bottom:2px solid var(--sub);transform:rotate(45deg);transition:transform .15s;margin-top:-4px}
#genv #gpar details[open]>summary:after{transform:rotate(-135deg);margin-top:4px}
#genv #gpar details[open]{padding-bottom:12px}
#genv .pgrid{grid-template-columns:repeat(auto-fill,minmax(100px,1fr));gap:10px;padding:2px 0 0}
#genv .pc{gap:4px}#genv .pc>label{font-size:11.5px}
#genv .pc input,#genv .pc select{height:40px;border-radius:10px;font-size:14px;padding:0 10px;background-color:var(--panel)}
#genv .pc select{padding-right:28px;background-position:right 10px center}
#genv .pc.b{height:40px}
#gpr{height:30px;border-radius:15px}#gpc{font-size:12px}
#gmod .bgsC{border-radius:12px;margin-top:10px}
.ggobar{position:sticky;bottom:calc(10px + var(--safe));z-index:6;padding-top:4px}
.ggo{width:100%;height:56px;border:0;border-radius:16px;color:#fff;font-size:18px;font-weight:900;letter-spacing:2px;background:linear-gradient(135deg,#8b5cf6 0%,#6d5dfc 55%,#4f7cff 100%);box-shadow:0 10px 28px rgba(109,93,252,.45),0 0 0 1px rgba(255,255,255,.08) inset;transition:transform .08s}
.ggo:active{transform:scale(.985)}.ggo:disabled{opacity:.55}
.ggo small{display:block;font-size:11.5px;font-weight:600;letter-spacing:0;opacity:.85;margin-top:1px}
#gj .job{padding:12px 0}#gj .empty2{display:flex;flex-direction:column;align-items:center;gap:4px;padding:14px 4px;text-align:center;color:var(--sub);font-size:13px}
#gj .empty2 b{color:var(--text);font-size:14px}

/* ===== 🧪 比較 ===== */
nav button{font-size:13.5px;white-space:nowrap}
.chero{background:linear-gradient(135deg,rgba(139,92,246,.16),rgba(79,124,255,.08));border-color:rgba(139,92,246,.35)}.chero b{font-size:16px;color:var(--strong)}.chero .mu{margin-top:4px;line-height:1.5}
.crow{border:1px solid var(--line);border-radius:12px;background:var(--card);margin-bottom:8px;transition:border-color .15s}.crow.on{border-color:rgba(139,92,246,.6)}
.crow>summary{list-style:none;display:flex;align-items:center;gap:10px;padding:10px 12px;cursor:pointer}.crow>summary::-webkit-details-marker{display:none}
.crow>summary:after{content:'';flex:none;width:8px;height:8px;border-right:2px solid var(--sub);border-bottom:2px solid var(--sub);transform:rotate(45deg);margin:-4px 4px 0 0}.crow[open]>summary:after{transform:rotate(-135deg);margin-top:4px}
.cck input{width:22px;height:22px;accent-color:#8b5cf6}.cnm{flex:1;min-width:0}.cnm b{font-size:14.5px;color:var(--strong)}
.cbs{display:flex;flex-wrap:wrap;gap:5px;margin-top:4px}.cbadge{display:inline-flex;align-items:center;height:21px;padding:0 8px;border-radius:11px;font-size:11.5px;background:var(--panel);border:1px solid var(--line);color:var(--sub);white-space:nowrap}
.cbadge.ok{color:var(--green);border-color:rgba(69,212,131,.4)}.cbadge.er{color:var(--red);border-color:rgba(255,77,109,.4)}.cbadge.wa{color:var(--orange);border-color:rgba(240,173,78,.4)}.cbadge.bl{color:var(--blue);border-color:rgba(77,201,255,.4)}
.cbody{padding:0 12px 12px}.cnote{font-size:12.5px;color:var(--text);margin:2px 0 6px}.cmiss{font-size:12px;background:var(--panel);border-radius:8px;padding:6px 8px;margin:6px 0;line-height:1.6;word-break:break-all}
.cpar .pgrid{grid-template-columns:repeat(auto-fill,minmax(96px,1fr))}
.cmxw{overflow-x:auto;-webkit-overflow-scrolling:touch;border:1px solid var(--line);border-radius:12px}
.cmxt{border-collapse:separate;border-spacing:0;font-size:12px}.cmxt th,.cmxt td{border-bottom:1px solid var(--line);padding:6px;vertical-align:top;text-align:center;background:var(--card)}
.cmxt th{position:sticky;top:0;z-index:2;min-width:120px;max-width:150px;font-weight:600;color:var(--sub)}.cmxt th b{display:block;color:var(--strong);font-size:12.5px;line-height:1.3}
.cmxt .c0{position:sticky;left:0;z-index:3;min-width:74px;background:var(--panel)}.cmxt td.c0 img{width:62px;height:78px;object-fit:cover;border-radius:6px;opacity:.85}
.cx img{width:126px;height:150px;object-fit:cover;border-radius:8px;cursor:zoom-in;display:block;margin:0 auto}.cx.wait,.cx.run,.cx.fail,.cx.none{color:var(--sub);min-height:150px;vertical-align:middle}.cx.run{color:var(--blue)}.cx.fail{color:var(--red)}
.ct{font-size:11px;color:var(--sub);margin-top:3px}.cbest{color:var(--green);font-weight:800}
.cstar{display:inline-flex;gap:1px;margin-top:2px}.cstar i{font-style:normal;font-size:19px;line-height:22px;color:var(--line2);cursor:pointer;padding:0 1px}.cstar i.on{color:#ffc53d}
.crank{margin-top:10px;border:1px solid var(--line);border-radius:12px;padding:10px 12px;background:var(--card)}.csweet{font-size:14px;margin-bottom:6px;color:var(--strong)}.csweet b{color:var(--green)}
.crk{display:flex;align-items:center;gap:8px;padding:5px 0;border-top:1px solid var(--line);font-size:13px}.crk:first-of-type{border-top:0}.crk .cn{width:20px;height:20px;border-radius:50%;background:var(--panel);display:inline-flex;align-items:center;justify-content:center;font-size:11px;font-weight:800}.crk small{color:var(--sub)}
@media (max-width:460px){#sysFab{left:auto;right:76px;transform:none;gap:4px}#sysFab button{padding:0 6px;font-size:10.5px}.logo{font-size:14px}}
#ovs{margin-top:8px;color:#ddd;font-size:13.5px}.ovsb{display:flex;align-items:center;gap:8px;justify-content:center;flex-wrap:wrap}.ovsb b{color:#fff}#ovs .cstar i{font-size:28px;line-height:30px;padding:0 3px;color:#555}#ovs .cstar i.on{color:#ffc53d}
.crow.isvar{margin-left:18px;border-style:dashed}.cvar{color:var(--sub);font-weight:400}
.gpls{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}.gpc{display:inline-flex;align-items:center;gap:4px;height:28px;padding:0 10px;border-radius:14px;border:1px solid var(--line2);background:var(--card);color:var(--text);font-size:12.5px;cursor:pointer;max-width:100%;white-space:nowrap;overflow:hidden}
.gpc.sv{border-color:rgba(255,197,61,.45)}.gpc i{font-style:normal;color:var(--sub);margin-left:2px;padding:0 2px}.gpc.add{border-style:dashed;color:var(--sub)}.gpc.more{color:var(--blue);border-color:transparent;background:transparent}
.gmlb{display:flex;align-items:center;gap:8px;margin-top:10px;font-size:12.5px;color:var(--sub)}.gmlb input{width:18px;height:18px;flex:none}
.cprog{border:1px solid var(--line);border-radius:12px;padding:10px 12px;margin-bottom:10px;background:var(--card)}
.cone .row{margin-bottom:8px}.cone0{display:flex;align-items:center;gap:10px;margin-bottom:10px}.cone0 img{width:70px;height:90px;object-fit:cover;border-radius:8px}
.cgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:10px}.cgc{border:1px solid var(--line);border-radius:12px;padding:8px;background:var(--card);text-align:center}
.cgh{display:flex;align-items:baseline;gap:6px;margin-bottom:6px;text-align:left}.cgh b{flex:1;font-size:12.5px;line-height:1.3;color:var(--strong)}
.cgc img{width:100%;aspect-ratio:3/4;object-fit:cover;border-radius:8px;cursor:zoom-in;display:block}.cgx{aspect-ratio:3/4;display:flex;align-items:center;justify-content:center;color:var(--sub);border-radius:8px;background:var(--panel)}
.cgc .cstar i{font-size:24px;line-height:28px}
/* ===== 歷史紀錄 V2：一筆一張卡片 ===== */
#hl .job{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px;margin:10px 0;border-top:1px solid var(--line)}
#hl .job:first-child{border-top:1px solid var(--line)}
#hl details.hgrp .job{margin:8px 0;background:var(--panel)}
#hl .job .row b:first-child{font-size:15px;color:var(--strong)}
#hl .job .clamp{margin-top:4px;color:var(--text);font-size:13.5px}
#hl .th{gap:8px;margin:10px 0}#hl .th img{border-radius:10px;box-shadow:0 2px 10px rgba(0,0,0,.25)}
#hl .job .row.hx .pill{height:32px;padding:0 11px;font-size:12.5px}
#hl details.hday>summary{list-style:none;display:flex;align-items:center;gap:8px;padding:10px 2px;font-size:15px}#hl details.hday>summary::-webkit-details-marker{display:none}
#hl details.hday>summary:before{content:'▸';color:var(--sub)}#hl details.hday[open]>summary:before{content:'▾'}
details.hgrp{border-radius:14px}
.gdh{display:flex;align-items:baseline;gap:8px;margin:12px 0 8px;border-top:1px solid var(--line);padding-top:12px}.gdh b{color:var(--strong)}
.gdi{position:relative;display:block}.gdv{display:block;width:100%;margin-top:4px;border:0;border-radius:8px;padding:6px 0;font-size:11.5px;font-weight:800;background:rgba(0,0,0,.65);color:#fff}.gdi i{position:absolute;left:4px;top:4px;font-style:normal;font-size:12px;background:rgba(0,0,0,.55);border-radius:8px;padding:1px 4px;pointer-events:none}.gdi i.m{left:auto;right:4px}.gdi i.v{top:auto;bottom:6px;color:#ffc53d;font-weight:800}.gdi i.n{left:auto;right:4px;top:auto;bottom:6px;font-weight:800}
.gds{display:grid;grid-template-columns:repeat(auto-fill,minmax(88px,1fr));gap:8px}.gds img,.gds video{width:100%;aspect-ratio:3/4;object-fit:cover;border-radius:10px;cursor:zoom-in;background:var(--panel)}
.gwq{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:8px}.gwq:empty{display:none}.gwq .mu{font-size:12px}
body.dragon #gpick,body.dragon #cpick{outline:3px dashed #8b5cf6;outline-offset:6px;border-radius:14px}
.gnews{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:12px 14px;border-radius:14px;background:linear-gradient(135deg,rgba(69,212,131,.16),rgba(77,201,255,.1));border:1px solid rgba(69,212,131,.45)}.gnews b{color:var(--strong)}.gnews span{flex:1 1 100%;font-size:12.5px;color:var(--sub)}
.cgc.corig{border-style:dashed;opacity:.92}
/* 🖥 網頁版（大螢幕）：比較結果圖放大 */
body.pc #genv{max-width:1100px}body.pc .cx img{width:210px;height:260px}body.pc .cmxt th{min-width:200px;max-width:230px}body.pc .cgrid{grid-template-columns:repeat(auto-fill,minmax(240px,1fr))}
body.pc .gtiles{grid-template-columns:repeat(auto-fill,minmax(120px,1fr))}
.crec{display:grid;grid-template-columns:repeat(auto-fill,minmax(64px,1fr));gap:6px;margin-top:8px}.crec:empty{display:none}.crec img{width:100%;aspect-ratio:3/4;object-fit:cover;border-radius:8px;cursor:pointer;opacity:.7;border:2px solid transparent}.crec img.on{opacity:1;border-color:#8b5cf6}
.cgrid .cgc img,.cgrid .cgx{aspect-ratio:var(--ar,3/4)!important;object-fit:contain!important;background:#0b0e12}
.cgrid.wide{grid-template-columns:repeat(auto-fill,minmax(260px,1fr))}
.cmxt .cx img{object-fit:contain;background:#0b0e12}.cmxt td.c0 img{object-fit:contain;background:#0b0e12}
/* 看大圖：上一張／下一張放在下面，單手大拇指按得到；兩邊的小箭頭只在電腦大螢幕顯示 */
.ovbot{display:flex;align-items:center;gap:10px;width:min(560px,94vw);margin:10px auto 4px}
.ovbot button{flex:1;height:52px;border-radius:14px;border:1px solid rgba(255,255,255,.22);background:#262b35;color:#fff;font-size:17px;font-weight:800}
.ovbot button:active{background:rgba(139,92,246,.55)}.ovbot button:disabled{opacity:.3}.ovbot span{min-width:64px;text-align:center;color:#ccc;font-size:13px}
@media (max-width:820px){.ovnav{display:none!important}}
@media (max-width:385px){.logo{font-size:0!important;gap:0}.logo i{margin-right:0}}@media (max-width:385px) and (min-width:0){#sysFab button{padding-left:8px!important;padding-right:8px!important}}
/* V0.3.44 提示詞區分頁＋最後送出預覽 */
@media(max-width:560px){#ver{display:none}}
@media(min-width:1100px){.hdg{display:grid;grid-template-columns:repeat(auto-fill,minmax(380px,1fr));gap:10px;align-items:start}.hdg>details.hgrp{grid-column:1/-1}.tkdG{grid-template-columns:repeat(auto-fill,minmax(150px,1fr))}#igd,.igdA{max-width:none}}   /* V0.3.59 平板：歷史紀錄、IG 多欄 */
@media(min-width:1100px){#genv:not(:has(>#gjsec)){max-width:1200px}#genv:has(>#gjsec){display:grid;grid-template-columns:minmax(0,1fr) minmax(360px,460px);max-width:1560px;align-items:start;column-gap:18px}#genv:has(>#gjsec)>*{grid-column:1;min-width:0}#genv>#gjsec{grid-column:2;grid-row:1/span 40;position:sticky;top:110px;max-height:calc(100vh - 200px);overflow:auto}body.pc main,body.pc header .bar,body.pc nav{max-width:1560px}}   /* V0.3.58 平板／寬螢幕：右邊固定「製作中」 */
.gtabs{display:flex;gap:6px;margin-top:10px;overflow-x:auto;scrollbar-width:none}.gtabs::-webkit-scrollbar{display:none}.gtabs button{flex:1;min-width:76px;padding:9px 6px;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--text);font-weight:700;font-size:14px;white-space:nowrap}.gtabs button.on{background:color-mix(in srgb,var(--accent) 22%,var(--card));border-color:var(--accent);color:var(--strong)}.gtabs button[hidden]{display:none}.gtabs button small{font-weight:400;color:var(--sub);margin-left:3px}
.gtp{display:none;margin-top:8px}.gtp.on{display:block}.gtp .gadv{margin-top:0}.gtp .gadv>summary{display:none}
.gfin{margin-top:8px;border:1px solid var(--line);border-radius:12px;padding:8px 10px;font-size:13.5px;background:var(--card)}.gfin .h{display:flex;gap:6px;align-items:center;flex-wrap:wrap}.gfin .h b{flex:1 1 100%;color:var(--strong);white-space:nowrap}.gfin ol{margin:6px 0 0;padding-left:22px}.gfin li{margin:3px 0;word-break:break-word}.gfin li i{font-style:normal;color:var(--accent)}
/* V0.3.41 🏷 提示詞積木／📚 整篇範本 */
.pkC{border:1px solid var(--line);border-radius:12px;padding:8px 10px;margin:6px 0;background:var(--card)}.pkCn{font-weight:700;font-size:13.5px;color:var(--strong);margin-bottom:6px;user-select:none;-webkit-user-select:none}.pkCn small{font-weight:400;color:var(--sub)}
.pkOs{display:flex;flex-wrap:wrap;gap:6px}.pkO{border:1px solid var(--line);background:transparent;color:var(--text);border-radius:999px;padding:6px 12px;font-size:14px;max-width:100%;text-align:left;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none}.pkO.on{background:var(--accent);border-color:var(--accent);color:#fff}.pkAdd{border:1px dashed var(--line);background:transparent;color:var(--sub);border-radius:999px;padding:6px 12px}

.pdL{display:flex;flex-direction:column;gap:6px}.pdI{border:1px solid var(--line);border-radius:12px;padding:8px 10px;background:var(--card);user-select:none;-webkit-user-select:none;-webkit-touch-callout:none;cursor:pointer}.pdI b{color:var(--strong)}.pdI .mu{font-size:12.5px;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#pkOv{position:fixed;inset:0;z-index:2147482500;background:rgba(0,0,0,.6);display:flex;align-items:center;justify-content:center;padding:14px}#pkOv .pkW{width:min(560px,100%);background:var(--bg);border:1px solid var(--line);border-radius:16px;padding:14px;display:flex;flex-direction:column;gap:10px;max-height:90vh}
#pkOv input,#pkOv textarea{width:100%;box-sizing:border-box;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--text);padding:10px;font-size:15px}#pkOv textarea{min-height:40vh}#pkOv .pkB{display:flex;gap:8px;flex-wrap:wrap}#pkOv .pkB .btn{flex:1;min-width:90px}
/* V0.4.87 🚦 效能調度：公版按鈕（照抄 TikLive「效能調度公版 v3」第 4 節，不要改） */
.dsp{position:relative;display:inline-grid;place-items:center;width:28px;height:28px;border-radius:8px;border:1px solid #374151;background:#111827;font-size:16px;line-height:1;text-decoration:none;cursor:pointer}
.dsp i{position:absolute;right:-2px;bottom:-2px;width:8px;height:8px;border-radius:50%;border:1.5px solid #0b0f14;background:#6b7280}
.dsp[data-m=central] i{background:#22c55e}.dsp[data-m=view] i{background:#9ca3af}.dsp[data-m=fallback] i{background:#ef4444}
#dsp{margin-right:8px;vertical-align:middle;flex:0 0 auto}   /* 這一行是 ComfyRemote 自己的：跟旁邊的 Lv 隔開一點 */
@media (max-width:460px){#sysFab{right:50px}#dsp{margin-right:0}}   /* 手機：上面那排浮動鈕往左讓出 🚦 的位置（不然 🚦 被蓋住、按不到） */
/* V0.3.36 ☁ 雲端更新 */
#tabs button.cun::after{content:"☁";font-size:12px;margin-left:3px;vertical-align:super}
.cup{border:1px solid var(--line);border-radius:12px;padding:10px 12px;margin-bottom:10px;background:var(--card)}.cup .cuh{font-weight:700;color:var(--strong)}.cup ul{margin:6px 0 0;padding-left:20px;font-size:13px}.cup .cubs{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}.cup .cubs .btn{flex:1;min-width:110px}.cup .cuw{margin-top:8px;padding:8px;border-radius:10px;border:1px solid var(--orange);font-size:13px}.cup .cubar{height:6px;border-radius:4px;background:var(--line);margin-top:8px;overflow:hidden}.cup .cubar i{display:block;height:100%;background:var(--accent)}.cup label{display:flex;gap:8px;align-items:center;font-size:13px;margin-top:10px;color:var(--sub)}
/* V0.3.35 📸 IG（從 TikLive 搬過來） */
.tkdSelBar[hidden],#igd [hidden],.tkdOv [hidden]{display:none!important}
.tkdEmpty{padding:30px;text-align:center;color:var(--sub)}
.tkdTop{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.tkdTop input{flex:1 1 140px;min-width:0;padding:8px 10px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:inherit;font-size:14px}
.tkdTop select{padding:7px 6px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:inherit;font-size:13.5px;max-width:48%}
.tkdTop button{flex:0 0 auto;padding:7px 14px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:inherit;font-size:15px}

.tkdG{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}
@media (min-width:700px){.tkdG{grid-template-columns:repeat(6,1fr)}}
.tkdC{cursor:pointer;min-width:0}.tkdC b{display:block;font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:3px}.tkdC small{display:block;font-size:10.5px;color:var(--sub)}
.tkdIm{position:relative;height:0;padding-top:177.78%;background:#14171d;border-radius:8px;overflow:hidden}.tkdIm img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}

.tkdBar{display:flex;gap:6px;align-items:center;margin-top:6px}.tkdBar span{flex:1;font-size:12.5px;color:var(--sub)}.tkdBar button,.tkdSelBar button{padding:6px 10px;border-radius:9px;border:1px solid var(--line);background:var(--card);color:inherit;font-size:13px;white-space:nowrap}
.tkdSelBar{position:sticky;bottom:0;z-index:5;display:flex;gap:6px;align-items:center;padding:8px;margin-top:8px;border-radius:12px;background:var(--card);border:1px solid #45d483;box-shadow:0 -4px 14px rgba(0,0,0,.35)}.tkdSelBar span{flex:1;font-size:13px}.tkdSelBar #tkdSelSave{background:#2a6b45;border-color:#45d483;color:#fff;font-weight:700}
.tkdCk{display:none;position:absolute;left:4px;top:4px;width:22px;height:22px;border-radius:50%;border:2px solid #fff;background:rgba(0,0,0,.45);color:transparent;text-decoration:none;font-size:13px;line-height:18px;text-align:center}.tkdSelOn .tkdCk{display:block}.tkdC.on .tkdCk{background:#2ecc71;color:#fff}.tkdC.on .tkdIm{outline:3px solid #2ecc71;outline-offset:-3px}
.tkdGot{position:absolute;right:3px;top:3px;font-style:normal;font-size:11px;background:rgba(0,0,0,.6);border-radius:4px;padding:0 3px}
.tkdI{max-width:100%;max-height:100%;object-fit:contain}.tkdImg .tkdSk,.tkdImg .tkdCt [data-k=pp],.tkdImg .tkdRt,.tkdImg .tkdTm{display:none}
.tkdIm em{position:absolute;right:3px;bottom:3px;font-style:normal;font-size:10.5px;background:rgba(0,0,0,.65);color:#fff;padding:0 4px;border-radius:4px}
.tkdOv{position:fixed;inset:0;z-index:2147483000;padding-top:env(safe-area-inset-top,0px);background:#000;display:flex;flex-direction:column;color:#eee}
.tkdPh{display:flex;align-items:center;gap:8px;padding:6px 8px}
.tkdPh button{font-size:18px;padding:4px 12px;border-radius:10px;background:#1b1f27;border:1px solid #2b313c;color:#eee}
.tkdNm{flex:1;min-width:0;display:flex;flex-direction:column}.tkdNm small{font-size:11.5px;color:#9aa3b2}
.tkdDl{padding:8px 12px;border-radius:10px;background:#2a6b45;border:1px solid #45d483;color:#fff;text-decoration:none;font-size:14px;white-space:nowrap}
.tkdSt{position:relative;flex:1;min-height:0;touch-action:none;display:flex;align-items:center;justify-content:center}
.tkdV{max-width:100%;max-height:100%;width:100%;height:100%;object-fit:contain}.tkdN{display:none}
.tkdSw{display:none;position:absolute;left:50%;top:40%;transform:translate(-50%,-50%);background:rgba(0,0,0,.7);padding:10px 16px;border-radius:12px;text-align:center;pointer-events:none}
.tkdSw b{display:block;font-size:22px}.tkdSw small{font-size:12px;color:#ccc}.tkdSw i{display:block;height:4px;background:#333;border-radius:2px;margin-top:6px;width:140px}.tkdSw u{display:block;height:100%;background:#4dc9ff;border-radius:2px;width:0}
.tkdSk{width:calc(100% - 16px);margin:4px 8px}
.tkdCt{display:flex;gap:6px;align-items:center;padding:4px 8px}
.tkdCt button{font-size:16px;padding:6px 12px;border-radius:10px;background:#1b1f27;border:1px solid #2b313c;color:#eee}
.tkdCt select{padding:6px;border-radius:10px;background:#1b1f27;border:1px solid #2b313c;color:#eee}.tkdTm{margin-left:auto;font-size:12.5px;color:#9aa3b2}
.tkdTip{font-size:11px;color:#8a93a3;padding:2px 8px 10px}
.tkdSyncL{display:flex;gap:8px;align-items:center;margin:10px 2px 0;font-size:13.5px}.tkdSyncL input{width:20px;height:20px}   /* TK_V1.0.82 */
.igck{margin-top:12px;border:1px solid var(--line2);border-radius:12px;padding:8px 12px}.igck summary{cursor:pointer;font-weight:700;font-size:14px}.igck summary small{font-weight:400;opacity:.7}.igckB{font-size:13px;line-height:1.6}.igckB ol{padding-left:20px;margin:6px 0}.igckB input{width:100%;box-sizing:border-box;padding:9px 10px;border-radius:9px;border:1px solid var(--line2);background:transparent;color:inherit;margin:6px 0}.igckR{display:flex;gap:8px}.igckR .btn{flex:1}   /* TK_V1.0.80 */
.igdA textarea{width:100%;min-height:84px;box-sizing:border-box;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--text);padding:10px;font-size:15px}.igdA .btn{margin-top:8px;width:100%}#igm{display:none;margin-top:8px;padding:8px 10px;border-radius:10px;font-size:13.5px;background:var(--card);border:1px solid var(--line)}#igm.err{border-color:var(--red)}#igm.ok{border-color:var(--green)}.igdDir{font-size:12px;color:var(--sub);margin-top:8px;display:flex;gap:8px;align-items:center}.igdDir button{font-size:12px;padding:3px 8px;border-radius:8px;border:1px solid var(--line);background:transparent;color:var(--sub)}
#totop{position:fixed;right:12px;bottom:calc(150px + env(safe-area-inset-bottom,0px));z-index:9600;width:42px;height:42px;border-radius:50%;border:1px solid var(--line2);background:var(--panel);color:var(--strong);font-size:18px;font-weight:800;box-shadow:0 4px 14px rgba(0,0,0,.35);display:none;cursor:pointer}#totop.on{display:block}
#genv>:empty{display:none}
@media(max-width:480px){nav{gap:4px;padding:0 6px 8px}nav button,nav button.tset{flex:1 1 auto;font-size:12.5px;padding:8px 2px}}
#hmode{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none}#hmode::-webkit-scrollbar{display:none}#hmode>*{flex:0 0 auto}
/* 排隊中的卡片縮成精簡一列：一行提示詞＋小縮圖＋按鈕 */
#gj .jw .clamp{-webkit-line-clamp:1}#gj .jw>.mu.hx,#gj .jw>.hx:not(.row){display:none}#gj .jw .th{margin:4px 0}#gj .jw>.th{flex:0 0 auto}#gj .jw .th img.src,#gj .jw .th video.src{height:40px;width:40px;max-width:none;opacity:.6}#gj .jw .row.hx .pill{height:30px;font-size:12px}#gj .jw .row:first-child .mu{font-size:11px}#gj .jw{display:flex;flex-wrap:wrap;align-items:center;column-gap:8px}#gj .jw>.row:first-child,#gj .jw>.clamp{flex-basis:100%}#gj .jw>.row.hx{flex:1;margin:0}
#ovx{position:absolute;top:calc(10px + env(safe-area-inset-top,0px));right:10px;width:42px;height:42px;padding:0;border-radius:50%;z-index:3;font-size:16px}
#igsb{position:fixed;left:50%;transform:translateX(-50%);top:calc(var(--hh,96px) + 8px);z-index:9700;width:min(560px,calc(100% - 20px));display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:12px 14px;border-radius:14px;background:var(--panel);border:1.5px solid var(--line2);box-shadow:0 8px 24px rgba(0,0,0,.45);font-weight:700;color:var(--strong)}#igsb.ok{border-color:#2ea043}#igsb.bad{border-color:#e5534b}#igsb>#igsx{margin-left:auto}#igsb b{font-size:20px;color:var(--accent)}
#psOv{position:fixed;inset:0;z-index:10050;background:var(--bg,#0b0f14);overflow:auto;padding:calc(10px + env(safe-area-inset-top,0px)) 12px 20px}#psOv .pshd{display:flex;gap:8px;align-items:center;margin-bottom:8px}#psOv .pshd select{flex:1;min-width:0}#psOv{max-width:720px;margin:0 auto}
.pcm{display:inline-flex;align-items:center;justify-content:center;min-width:20px;height:20px;border-radius:50%;color:#0b0e13;font:800 13px/1 Arial,sans-serif;margin-left:6px;border:2px solid #0b0e13;box-sizing:border-box;vertical-align:middle}
/* V0.4.85 圖片／影片兩塊；圖片「要加什麼」用勾的 */
.gkind{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:0 0 10px}
.gkb{display:flex;flex-direction:column;align-items:center;gap:1px;padding:10px 6px;border-radius:14px;border:1.5px solid var(--line);background:var(--card);color:var(--sub)}
.gkb span{font-size:22px}.gkb b{font-size:15.5px;color:var(--text)}.gkb small{font-size:11px;color:var(--sub);text-align:center;line-height:1.3}
.gkb.on{border-color:var(--accent);background:color-mix(in srgb,var(--accent) 22%,var(--card))}.gkb.on b{color:var(--strong,#fff)}
.mxrow{display:grid;grid-template-columns:repeat(2,1fr);gap:6px;margin-bottom:8px}
.mxt{display:grid;grid-template-columns:auto auto 1fr;align-items:center;column-gap:6px;padding:9px 10px;border-radius:12px;border:1.5px solid var(--line);background:var(--card2,rgba(255,255,255,.04));color:var(--text);text-align:left}
.mxt i{font-style:normal;font-size:18px;color:var(--sub);line-height:1}.mxt span{font-size:18px}.mxt b{font-size:14px}.mxt small{grid-column:1/-1;color:var(--sub);font-size:11.5px;line-height:1.3;margin-top:3px}
.mxt.on{border-color:var(--accent);background:color-mix(in srgb,var(--accent) 16%,transparent)}.mxt.on i{color:var(--accent)}
.mxc{display:flex;gap:10px;align-items:flex-start;padding:10px;border:1px solid var(--line2);border-radius:12px;margin-bottom:8px}.mxc.need{border-color:var(--orange)}
.mxth{flex:none;width:84px;height:112px;border-radius:10px;overflow:hidden;background:#0b0e13;display:flex;align-items:center;justify-content:center;color:var(--sub);font-size:12px;border:1px dashed var(--line2)}
.mxth img{width:100%;height:100%;object-fit:cover}
.mxb{flex:1;min-width:0;display:grid;gap:7px}.mxb .row{gap:6px;flex-wrap:wrap}.mxb .pill{height:32px;font-size:12.5px}
.mxh{display:flex;gap:5px;align-items:center;flex-wrap:wrap}.mxh img{width:40px;height:40px;object-fit:cover;border-radius:7px;border:1px solid var(--line);cursor:pointer}
.mxsum{font-size:13px;line-height:1.65;padding:8px 10px;border-radius:10px;background:rgba(255,255,255,.04)}
.mxd{margin-top:6px}.mxd pre{white-space:pre-wrap;word-break:break-all;font-size:12px;line-height:1.6;background:#0b0e13;border:1px solid var(--line2);border-radius:8px;padding:8px;margin:6px 0}
</style></head><body><button id="totop" title="回到最上面" onclick="scrollTo({top:0,behavior:'smooth'})">⬆</button>
<header><div class="bar"><div class="logo"><i></i>__NAME__</div><div class="rt"><a id="dsp" class="dsp" data-m="off" title="" target="_blank" rel="noopener">🚦<i></i></a><span class="ver" id="ver" title="程式版本">V__VER__</span></div></div>
<nav id="tabs"></nav></header>
<main id="v"></main>
<div class="toast" id="toast"></div>
<div id="ov"><div id="ovn"></div><button class="ovnav" id="ovp" title="上一張（←）">‹</button><button class="ovnav" id="ovnx" title="下一張（→）">›</button><img id="ovi"><div id="cmp"><img id="cmpa"><div id="cmpb"><img id="cmpbi"><img id="cmpsk" alt=""></div><div id="cmpl"><i></i></div><span class="cl">舊</span><span class="cr">新</span></div><div id="ovs"></div><div class="ovbot"><button id="ovp2">‹ 上一張</button><span id="ovn2"></span><button id="ovnx2">下一張 ›</button></div><div class="ovact"><button class="pill" id="ovinf" style="display:none">ℹ 詳細資料</button><button class="pill" id="ovr">✏ 再改這張</button><button class="pill" id="ovof" title="這張存進衣服庫，之後換衣服用">👗 存進衣服庫</button><button class="pill" id="ovsh" title="存一份到共用資料夾，每支手機、平板都看得到">📁 存到共用</button><button class="pill" id="ovsk" style="display:none" title="在「新」那邊疊上當參考的骨架線，看有沒有照著擺">🦴 顯示參考骨骼</button><button class="pill" id="ovpng" style="display:none" title="綠色背景變透明，存成去背 PNG">⬇ 透明 PNG</button><button class="pill acc" id="ovo" style="display:none"></button><a class="pill" id="ovd" download>⬇ 存</a><button class="pill" id="ovshr" style="display:none">📤 分享</button></div>
<div class="ovact sm"><button class="pill" id="ovm3" title="同一張照片、同一句，換隨機種子再做 3 張，挑最好的">🎲 再 3 張</button><button class="pill" id="ovc">⇆ 對比</button><button class="pill" id="ovab" style="display:none"></button><button class="pill" id="ovpair" style="display:none" title="原圖和結果拼成一張存到手機">💾 存對比圖</button><button class="pill" id="ovan" style="display:none" title="這張照片動起來（照片變影片）">🎬 動起來</button><button class="pill" id="ovfl" style="display:none" title="原圖當開始、這張當結束，做成影片">🎞 首尾幀</button><button class="pill" id="ovtpl" style="display:none" title="這張的提示詞存成「📚 範本」或加進「🏷 積木」">📌 存提示詞</button><button class="pill er" id="ovdel" style="display:none" title="放進回收桶">🗑</button><button class="pill" id="ovu" style="display:none">✨ 放大</button><button class="pill" id="ovx" title="關（也可以往下滑）">✖</button></div><div class="mu" style="margin-top:6px;color:#aaa">左右滑換張 · 往下滑關掉 · 點兩下放大</div></div>
<div id="fpk"><div class="row"><b style="font-size:16px">🎞 從影片挑格</b><span class="grow"></span><button class="pill" id="fpx">✖ 關</button></div>
 <div class="mu" id="fpi" style="margin:2px 0 6px"></div><video id="fpv" playsinline muted preload="auto"></video>
 <div class="fpn">第 <span id="fpn">0</span> 格 <small id="fpt"></small></div>
 <input type="range" id="fpr" min="0" max="0" step="1" value="0">
 <div class="fpb"><button class="pill" data-d="-10">⏪ −10</button><button class="pill" data-d="-1">◀ −1</button><button class="pill" data-d="1">+1 ▶</button><button class="pill" data-d="10">+10 ⏩</button></div>
 <button class="pill acc big" id="fpadd" style="margin-top:8px">＋ 選這一格</button>
 <div class="mu" style="margin-top:6px">已選（點縮圖跳回那一格，✕ 取消）：</div><div id="fpsel"></div>
 <div class="row" style="margin-top:4px"><span class="mu">每秒格數</span><select id="fpfps"></select><span class="mu" id="fpfn"></span></div>
 <button class="pill acc big" id="fpok" style="margin-top:8px" disabled>✔ 加到照片</button></div>
<script>
"use strict";
const $=s=>document.querySelector(s),$$=(s,e=document)=>[...e.querySelectorAll(s)];
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const lnk=s=>esc(s).replace(/https:\/\/[^\s<>()（）]+/g,u=>`<a href="${u}" target="_blank" rel="noopener" style="color:var(--blue)">${u}</a>`);   // 訊息裡的網址可以點
const LS={get:(k,d)=>{try{const v=localStorage.getItem('app_'+k);return v==null?d:JSON.parse(v)}catch(e){return d}},set:(k,v)=>{try{localStorage.setItem('app_'+k,JSON.stringify(v))}catch(e){}}};
let IMGDIAG=0;document.addEventListener('error',async e=>{const im=e.target;if(!im||!/^(IMG|VIDEO)$/.test(im.tagName))return;const src=im.currentSrc||im.src||'';if(!/\/api\/img/.test(src)||IMGDIAG)return;IMGDIAG=1;
  let a='?',b='?';try{const r=await fetch(src,{credentials:'same-origin'});a=r.status+' '+(r.headers.get('content-type')||'')+' '+(await r.blob()).size+'B'}catch(x){a='連不到：'+x}
  try{const r=await fetch(src,{headers:{'x-app-token':TOK}});b=r.status+''}catch(x){b='×'}
  const m=`🖼 圖片顯示不出來（診斷）：網址 ${a}／帶標頭 ${b}／登入碼 ${TOK?'有':'沒有'}／${navigator.userAgent.slice(0,90)}`;LS.set('imgdiag',m);toast(m+'　← 請截圖給 Claude',15000)},true);   // V0.3.32 圖片破圖時自動診斷一次
let TT;function toast(t,ms=2600){const d=$('#toast');d.textContent=t;d.style.display='block';clearTimeout(TT);TT=setTimeout(()=>d.style.display='none',ms)}
let TOK=LS.get('tok','');const S={stab:LS.get('stab','set'),scat:LS.get('scat','comfy'),setQ:''};
async function api(u,body,raw){const o={headers:{'x-app-token':TOK}};if(body!==undefined){o.method='POST';if(raw){o.body=body}else{o.body=JSON.stringify(body);o.headers['Content-Type']='application/json'}}
  const r=await fetch(u,o);let j={};try{j=await r.json()}catch(e){}if(r.status===401&&j.login){showLogin();throw new Error('login')}return j}
const U=(p,q)=>{q=Object.assign({},q||{});if(['/api/img','/api/zip','/api/igfile','/api/igthumb','/api/docget'].includes(p)&&TOK)q.k=TOK;return p+'?'+new URLSearchParams(q).toString()};   // V0.3.31 看圖／下載網址帶登入碼（有的平板、App 內瀏覽器不送 cookie）
const fmtB=b=>{b=+b||0;return b>=1e12?(b/1e12).toFixed(2)+' TB':b>=1e9?(b/1e9).toFixed(2)+' GB':b>=1e6?(b/1e6).toFixed(0)+' MB':(b/1e3).toFixed(0)+' KB'};
function setMode(m){document.documentElement.dataset.mode=m;LS.set('mode',m)}setMode(LS.get('mode','dark'));
function setView(v){document.body.classList.toggle('pc',v==='pc');LS.set('view',v)}            // 手機版／網頁版：設定 → 外觀
setView(new URLSearchParams(location.search).get('pc')?'pc':LS.get('view','m'));
const hh=()=>document.documentElement.style.setProperty('--hh',($('header').getBoundingClientRect().height|0)+'px');addEventListener('resize',hh);

function showLogin(){$('#tabs').innerHTML='';$('#v').innerHTML=`<div id="login"><h2>🔒 __NAME__</h2><div class="mu">輸入電腦上設定的 PIN</div><input id="pin" type="password" inputmode="text" autocomplete="current-password"><button class="btn" id="go">登入</button></div>`;
  const go=async()=>{const r=await fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({pin:$('#pin').value})});const j=await r.json().catch(()=>({}));
    if(j.ok){TOK=j.token;LS.set('tok',TOK);boot()}else toast(j.message||'登入失敗',4000)};
  $('#go').onclick=go;$('#pin').onkeydown=e=>{if(e.key==='Enter')go()};setTimeout(()=>$('#pin').focus(),100)}

// ---- 分頁：生圖／歷史紀錄／設定（效能、背景、排隊在上面正中間的浮動按鈕）
const TABS=[['gen','<i class="tic">🎨 </i>Comfy',rGen,''],['sd','<i class="tic">⚡ </i>Stable',rSd,''],['gpu','<i class="tic">🖥 </i>兩台GPU',rGpu,''],['cmp','<i class="tic">🧪 </i>比較',rCmp,''],['hist','歷史',rHist,''],['sh','<i class="tic">📁 </i>共用',a=>rSh(a),''],['ig','<i class="tic">⬇ </i>下載',rIg,''],['set','設定',rSet,'tset']];
let CUR=new URLSearchParams(location.search).get('tab')||LS.get('tab','gen'),TIMER=null;if(!TABS.find(x=>x[0]===CUR))CUR='gen';
function tabs(){$('#tabs').innerHTML=TABS.map(([k,n,_f,c])=>`<button data-t="${k}" class="${k===CUR?'on':''} ${c}">${n}${k==='gen'?'<em id="nrun" hidden></em>':''}</button>`).join('');
  $$('#tabs button').forEach(b=>b.onclick=()=>{CUR=b.dataset.t;LS.set('tab',CUR);tabs();show();scrollTo(0,0)});hh();if(typeof cuBadge==='function'&&CUI)cuBadge()}
// V0.3.70 歷史紀錄／IG 很長時，右下角出現 ⬆ 回到最上面
addEventListener('scroll',()=>{const b=document.getElementById('totop');if(b)b.classList.toggle('on',scrollY>1400&&(CUR==='hist'||CUR==='ig'))},{passive:true});
// 流程參數的輸入框（生圖頁、比較頁共用）
function pInp(it,O,k){const v=it.id in O?O[it.id]:(it.type==='seed'?'':it.value),a=`${k}="${esc(it.id)}" data-t="${it.type}"`,num=it.type==='int'||it.type==='float'||it.type==='seed';
  if(it.type==='choice')return `<select ${a}>${it.choices.map(c=>`<option ${String(c)===String(v)?'selected':''}>${esc(c)}</option>`).join('')}</select>`;
  if(it.presets)return `<select ${a}>${[...new Set([...it.presets,+v])].sort((x,y)=>x-y).map(c=>`<option value="${c}" ${+c===+v?'selected':''}>${c}${c===it.value?' ✓':''}</option>`).join('')}</select>`;
  if(it.type==='bool')return `<input type="checkbox" ${a} ${v?'checked':''}>`;
  if(num)return `<input type="number" inputmode="decimal" ${a} value="${esc(v)}" ${it.type==='seed'?'placeholder="隨機"':''} ${it.min!=null?`min="${it.min}"`:''} ${it.max!=null?`max="${it.max}"`:''} step="${it.step||(it.type==='float'?'any':1)}">`;
  return `<input ${a} value="${esc(v)}">`}
// ================= V0.3.84 手機「返回」：先關掉開著的視窗 → 再回上一個分頁 → 再回生圖首頁 → 在首頁再按一次才離開
const BACKOV=['dnOv','iaOv','mfOv','ofOv','stOv','vcOv','veOv','vpOv','vtOv'];
let TSTACK=[],SHOWN='',NAVBK=false,EXITT=0;
function backLayer(){const vis=e=>e&&e.isConnected&&!e.hidden&&getComputedStyle(e).display!=='none';
  const k=document.getElementById('tkdOv');if(vis(k)){const x=k.querySelector('[data-k="x"]');if(x){x.click();return true}}
  const wg=$('#wgOv');if(wg){wg.remove();return true}const p=$('#pkOv');if(p){p.click();if(p.isConnected)p.remove();return true}
  const h=$('#hsOv');if(h){h.remove();return true}
  const c=$('#crp');if(vis(c)){const x=$('#crx')||$('#mkx');if(x)x.click();else c.remove();return true}
  if(vis($('#fcOv'))){$('#fcOv')._no();return true}if(vis($('#svOv'))){$('#svOv').remove();return true}if(vis($('#shOv'))){if(SH.p)shGo(SH.p.split('/').slice(0,-1).join('/'));else shClose();return true}
  if(vis($('#psOv'))){psClose();return true}   // V0.5.02 擺姿勢、衣服庫…這些小視窗，按返回也要關得掉
  for(const id of BACKOV){const e=$('#'+id);if(vis(e)){e.style.display='none';return true}}
  if(vis($('#fpk'))){fpClose();return true}
  if(vis($('#ov'))){$('#ovx').click();return true}
  if($('#sysPop')){sysPopClose();return true}
  return false}
function navArm(){try{history.pushState({ck:'app'},'')}catch(e){}}
try{const st=history.state&&history.state.ck;if(!st)history.replaceState({ck:'base'},'');if(st!=='app')navArm()}catch(e){}
let LEAVING=false;
addEventListener('popstate',()=>{
  if(LEAVING)return history.back();                      // 正在離開：一路退出去
  if(backLayer())return navArm();
  let prev;do{prev=TSTACK.pop()}while(prev&&prev===CUR);if(!prev&&CUR!=='gen')prev='gen';
  if(prev&&prev!==CUR){NAVBK=true;CUR=prev;LS.set('tab',CUR);tabs();show();scrollTo(0,0);NAVBK=false;return navArm()}
  if(Date.now()-EXITT<2500){LEAVING=true;history.back();return}       // 首頁連按兩次：真的離開
  EXITT=Date.now();toast('再按一次「返回」就離開',2000);navArm()});
// V0.3.98 🧩 一鍵裝節點
async function ndPaint(){const e=$('#ndL');if(!e)return;let j;try{j=await api('/api/nodes')}catch(x){e.textContent='讀不到';return}
  const J=j.job,busy=j.busy;
  e.innerHTML=(j.catalog||[]).map(it=>{const h=(j.have||{})[it.id];return `<div class="row" style="gap:8px;align-items:center;margin:6px 0;flex-wrap:wrap"><div style="flex:1;min-width:200px"><b>${esc(it.name)}</b><div class="mu" style="font-size:12px">${esc(it.note||'')}</div></div>${h?'<span style="color:#2ea043;font-weight:700">✔ 已裝好</span>':''}<button class="pill ${h?'':'acc'}" data-ni="${it.id}" ${busy?'disabled':''}>${h?'重新安裝':'安裝'}</button></div>`}).join('')
   +`<div class="row" style="gap:6px;margin-top:8px"><input id="ndR" class="gsel" style="flex:1" placeholder="其他節點：貼 GitHub 網址（https://github.com/作者/專案）"><button class="pill" id="ndRG" ${busy?'disabled':''}>安裝</button></div>`
   +(j.where?`<div class="mu" style="font-size:12px;margin-top:6px">裝到：${esc(j.where)}${j.py?'':'（⚠ 還不知道 ComfyUI 的 python，套件可能要自己補）'}</div>`:'<div class="mu" style="font-size:12px;margin-top:6px">⚠ ComfyUI 要開著、連得上，才知道裝到哪</div>')
   +(J?`<div style="margin-top:8px;padding:8px;border-radius:10px;background:var(--panel2,rgba(255,255,255,.04))"><b>${esc(J.name)}：${busy?'⏳ '+esc(J.step):J.ok?'✔ 完成':'✖ '+esc(J.step)}</b><div class="mu" style="font-size:12px;white-space:pre-wrap;max-height:160px;overflow:auto">${(j.log||[]).map(x=>esc(x.m)).join('\n')}</div></div>`:'');
  e.querySelectorAll('[data-ni]').forEach(b=>b.onclick=async()=>{const it=j.catalog.find(x=>x.id===b.dataset.ni);if(!confirm(`安裝「${it.name}」？\n\n會下載程式到電腦、裝需要的套件，然後重開 ComfyUI（正在做的會放回排隊）。`))return;const r=await api('/api/nodes',{id:it.id});toast(r.message||'',5000);ndPaint()});
  const g=$('#ndRG');if(g)g.onclick=async()=>{const v=$('#ndR').value.trim();if(!v)return;if(!confirm(`安裝 ${v}？\n\n⚠ 只裝你信得過的節點：它的程式會在電腦上執行。`))return;const r=await api('/api/nodes',{id:'custom',repo:v});toast(r.message||'',5000);ndPaint()};
  clearTimeout(ndPaint._t);if(busy&&CUR==='set')ndPaint._t=setTimeout(ndPaint,3000)}
// ================= V0.3.98 🦴 擺姿勢（雛形）：選一種工具擺好姿勢 → 骨架圖當「參考圖」→ GROK 照這個動作改
const PS_SRC=[['m','📱 手機 3D 人偶'],['lib','📚 骨架庫（從照片抓動作、存起來下次用）'],['ope','🌐 3D Openpose Editor']];   // V0.4.06 手機不能直接用的（Posegeni、PromptChain、VNCCS、DocKr）拿掉
// OpenPose 18 點：0鼻 1脖 2右肩 3右肘 4右腕 5左肩 6左肘 7左腕 8右髖 9右膝 10右踝 11左髖 12左膝 13左踝 14右眼 15左眼 16右耳 17左耳（人的右邊＝畫面左邊）
const PS_LIMB=[[1,2],[1,5],[2,3],[3,4],[5,6],[6,7],[1,8],[8,9],[9,10],[1,11],[11,12],[12,13],[1,0],[0,14],[14,16],[0,15],[15,17]];
const PS_COL=[[255,0,0],[255,85,0],[255,170,0],[255,255,0],[170,255,0],[85,255,0],[0,255,0],[0,255,85],[0,255,170],[0,255,255],[0,170,255],[0,85,255],[0,0,255],[85,0,255],[170,0,255],[255,0,255],[255,0,170],[255,0,85]];
const PS_PAR=[1,-1,1,2,3,1,5,6,1,8,9,1,11,12,0,0,14,15];
const PS_STAND=[[0,-155,10],[0,-140,0],[-20,-138,0],[-24,-110,0],[-26,-82,3],[20,-138,0],[24,-110,0],[26,-82,3],[-10,-90,0],[-11,-48,2],[-12,-6,0],[10,-90,0],[11,-48,2],[12,-6,0],[-3,-159,8],[3,-159,8],[-7,-157,0],[7,-157,0]];
const PS_PRE={'🧍 站好':[],'🙋 揮手':[[5,[20,-138,0]],[6,[36,-160,0]],[7,[40,-188,4]]],'🙌 雙手舉高':[[3,[-26,-165,0]],[4,[-28,-192,0]],[6,[26,-165,0]],[7,[28,-192,0]]],
 '💁 叉腰':[[3,[-38,-112,-4]],[4,[-14,-92,4]],[6,[38,-112,-4]],[7,[14,-92,4]]],'🚶 走路':[[3,[-26,-111,8]],[4,[-24,-84,16]],[6,[24,-111,-8]],[7,[22,-84,-14]],[9,[-11,-50,14]],[10,[-12,-8,4]],[12,[11,-49,-10]],[13,[12,-8,-22]]],
 '🪑 坐著':[[8,[-10,-60,0]],[9,[-11,-60,40]],[10,[-12,-20,42]],[11,[10,-60,0]],[12,[11,-60,40]],[13,[12,-20,42]],[0,[0,-125,10]],[1,[0,-110,0]],[2,[-20,-108,0]],[3,[-24,-80,6]],[4,[-20,-62,26]],[5,[20,-108,0]],[6,[24,-80,6]],[7,[20,-62,26]],[14,[-3,-129,8]],[15,[3,-129,8]],[16,[-7,-127,0]],[17,[7,-127,0]]],
 // V0.4.16 更多現成動作
 '🏃 跑步':[[3,[-26,-116,14]],[4,[-20,-100,30]],[6,[26,-114,-12]],[7,[24,-94,-4]],[9,[-11,-62,28]],[10,[-12,-30,22]],[12,[11,-50,-14]],[13,[12,-14,-34]]],
 '🦘 跳起來':[[3,[-34,-160,0]],[4,[-48,-180,0]],[6,[34,-160,0]],[7,[48,-180,0]],[9,[-12,-52,8]],[10,[-12,-22,-18]],[12,[12,-52,8]],[13,[12,-22,-18]]],
 '🏋 蹲下':[[8,[-12,-50,-10]],[11,[12,-50,-10]],[9,[-16,-40,26]],[10,[-14,-6,0]],[12,[16,-40,26]],[13,[14,-6,0]],[0,[0,-115,18]],[1,[0,-100,8]],[2,[-20,-98,8]],[5,[20,-98,8]],[3,[-22,-82,30]],[4,[-20,-80,56]],[6,[22,-82,30]],[7,[20,-80,56]],[14,[-3,-119,16]],[15,[3,-119,16]],[16,[-7,-117,8]],[17,[7,-117,8]]],
 '🧎 跪著':[[8,[-10,-48,0]],[11,[10,-48,0]],[9,[-11,-6,6]],[10,[-12,-4,-36]],[12,[11,-6,6]],[13,[12,-4,-36]],[0,[0,-113,10]],[1,[0,-98,0]],[2,[-20,-96,0]],[3,[-24,-68,0]],[4,[-26,-40,3]],[5,[20,-96,0]],[6,[24,-68,0]],[7,[26,-40,3]],[14,[-3,-117,8]],[15,[3,-117,8]],[16,[-7,-115,0]],[17,[7,-115,0]]],
 '🧘 盤腿坐':[[8,[-10,-14,0]],[11,[10,-14,0]],[9,[-34,-8,10]],[10,[8,-4,16]],[12,[34,-8,10]],[13,[-8,-4,18]],[0,[0,-79,10]],[1,[0,-64,0]],[2,[-20,-62,0]],[5,[20,-62,0]],[3,[-28,-36,6]],[4,[-32,-12,10]],[6,[28,-36,6]],[7,[32,-12,10]],[14,[-3,-83,8]],[15,[3,-83,8]],[16,[-7,-81,0]],[17,[7,-81,0]]],
 '🛌 躺著':[[1,[-62,-10,0]],[0,[-76,-18,0]],[2,[-60,-8,20]],[5,[-60,-8,-20]],[3,[-34,-6,24]],[4,[-8,-6,26]],[6,[-34,-6,-24]],[7,[-8,-6,-26]],[8,[-12,-8,10]],[11,[-12,-8,-10]],[9,[30,-8,11]],[10,[72,-6,12]],[12,[30,-8,-11]],[13,[72,-6,-12]],[14,[-77,-20,3]],[15,[-77,-20,-3]],[16,[-74,-12,7]],[17,[-74,-12,-7]]],
 '🙆 雙手抱胸':[[3,[-26,-112,10]],[4,[8,-116,16]],[6,[26,-112,10]],[7,[-8,-118,14]]],
 '👍 比讚':[[3,[-26,-112,8]],[4,[-24,-118,30]]],
 '👉 指前方':[[3,[-22,-138,28]],[4,[-22,-138,56]]],
 '🤳 自拍':[[3,[-30,-150,20]],[4,[-26,-170,40]]],
 '🙇 鞠躬':[[1,[0,-128,30]],[0,[0,-132,46]],[2,[-20,-126,28]],[5,[20,-126,28]],[3,[-22,-102,34]],[4,[-22,-80,36]],[6,[22,-102,34]],[7,[22,-80,36]],[14,[-3,-136,46]],[15,[3,-136,46]],[16,[-7,-136,36]],[17,[7,-136,36]]],
 '🕺 跳舞':[[3,[-38,-150,0]],[4,[-54,-168,0]],[6,[40,-126,4]],[7,[54,-110,8]],[12,[22,-50,4]],[13,[30,-8,0]]],
 '🥋 出拳':[[3,[-22,-130,24]],[4,[-20,-136,52]],[6,[26,-116,14]],[7,[10,-140,20]],[9,[-16,-48,14]],[10,[-18,-6,20]],[12,[16,-48,-10]],[13,[18,-6,-18]]]};
if(LS.get('scat','')==='cloud')LS.set('scat','diag');
let PS={lock:LS.get('pslock',''),src:['m','ope','lib'].includes(LS.get('psrc','m'))?LS.get('psrc','m'):'m',P:null,yaw:0,pitch:0,sel:-1,vz:1,vx:0,vy:0,gnd:LS.get('psgnd','1')!=='0',ptr:new Map()};document.addEventListener('click',e=>{if(e.target&&e.target.id==='gposeb')psOpen();if(e.target&&e.target.id==='goutb')ofOpen();if(e.target&&e.target.id==='gdanb')dnOpen();if(e.target&&e.target.id==='gvedb')veOpen();if(e.target&&e.target.id==='gstgb')stOpen()});
function psGround(){if(!PS.gnd||!PS.P)return;const m=Math.max(...PS.P.slice(0,14).map(p=>p[1]));if(Math.abs(m)>.01)PS.P=PS.P.map(p=>[p[0],p[1]-m,p[2]])}   // V0.4.02 腳踩地板：最低的關節貼地（坐著不會飛在空中）
function psReset(k){PS.X=null;PS.body='m';PS.P=PS_STAND.map(p=>p.slice());for(const [i,v] of (PS_PRE[k]||[]))PS.P[i]=v.slice();PS.sel=-1;psGround()}
function psProj(p,W,H,v){v=v||{vz:1,vx:0,vy:0};const cy=Math.cos(PS.yaw),sy=Math.sin(PS.yaw),cp=Math.cos(PS.pitch),sp=Math.sin(PS.pitch);
  let x=p[0]*cy+p[2]*sy,z=-p[0]*sy+p[2]*cy,y=p[1]+85;const y2=y*cp-z*sp,z2=y*sp+z*cp;const f=600/(600-z2),k=Math.min(W,H)/215*v.vz;return [W/2+v.vx+x*f*k,H/2+v.vy+y2*f*k,z2]}
function psUnproj(sx,sy,zc,W,H){const k=Math.min(W,H)/215*PS.vz,f=600/(600-zc),x=(sx-W/2-PS.vx)/(f*k),y2=(sy-H/2-PS.vy)/(f*k);const cp=Math.cos(PS.pitch),sp=Math.sin(PS.pitch);
  const y=y2*cp+zc*sp,z=-y2*sp+zc*cp;const ca=Math.cos(PS.yaw),sa=Math.sin(PS.yaw);return [x*ca-z*sa,y-85,x*sa+z*ca]}
function psKids(i){const o=[];for(let j=0;j<18;j++)if(PS_PAR[j]===i){o.push(j,...psKids(j))}return o}
function psDraw(){const c=$('#psC');if(!c)return;const W=c.width,H=c.height,g=c.getContext('2d');g.clearRect(0,0,W,H);
  if(PS.bg&&PS.bgOn&&PS.bg.im&&PS.bg.im.complete){g.globalAlpha=.4;g.drawImage(PS.bg.im,W/2+PS.vx-W/2*PS.vz,H/2+PS.vy-H/2*PS.vz,W*PS.vz,H*PS.vz);g.globalAlpha=1}   // V0.4.05 疊原圖
  const Q=PS.P.map(p=>psProj(p,W,H,PS));const k=Math.min(W,H)/215*PS.vz;
  psFloor(g,W,H,k);   // V0.4.30 地板格線＋前方箭頭＋每個關節在地上的影子（看得出前後）
  const B=[[1,2,7],[1,5,7],[2,3,6],[3,4,5],[5,6,6],[6,7,5],[1,8,9],[1,11,9],[8,11,9],[8,9,8],[9,10,7],[11,12,8],[12,13,7],[1,0,5]].map(([a,b,w])=>({a,b,w,z:(Q[a][2]+Q[b][2])/2})).sort((u,v)=>u.z-v.z);
  for(const b of B){const A=Q[b.a],C=Q[b.b],sh=Math.max(.45,Math.min(1,.75+b.z/80));g.strokeStyle=`rgb(${Math.round(200*sh)},${Math.round(190*sh)},${Math.round(180*sh)})`;g.lineCap='round';g.lineWidth=b.w*k*1.6;g.beginPath();g.moveTo(A[0],A[1]);g.lineTo(C[0],C[1]);g.stroke()}
  const h=Q[0],n=Q[1];g.fillStyle='rgb(215,205,195)';g.beginPath();g.arc(h[0]*.7+n[0]*.3,h[1]-6*k,12*k,0,7);g.fill();
  Q.forEach((q,i)=>{if(i>13)return;g.fillStyle=i===PS.sel?'#ff3d7f':'rgba(139,92,246,.95)';g.beginPath();g.arc(q[0],q[1],(i===PS.sel?7:5)*k/1.6,0,7);g.fill()});
  {const bk=psBack();if(!bk){g.fillStyle='#333';[14,15].forEach(i=>{const e=Q[i];g.beginPath();g.arc(h[0]*.7+n[0]*.3+(e[0]-h[0])*.9,h[1]-8*k,1.8*k,0,7);g.fill()})}
   psExtra(g,W,H,PS,Math.max(2,k*1.2),bk);
   g.font=`bold ${Math.round(W/26)}px sans-serif`;g.fillStyle=bk?'#ffb020':'rgba(255,255,255,.7)';g.fillText(bk?'背面（背對鏡頭）':'正面',12,Math.round(W/20))}   // V0.4.10 看得出現在是正面還是背面
  if(PS.sel>=0)psGuide(g,W,H,k);psGizmo(g,W,H);
  {const bad=psCheck();const el=$('#psWarn');if(el)el.innerHTML=bad.length?`⚠ ${bad.map(b=>b.t).join('、')}（模型容易畫壞）<button class="pill" id="psFix" style="margin-left:6px">🩺 自動修正</button>`:'';const fx=$('#psFix');if(fx)fx.onclick=()=>{psSnap();psFixKnees();psDraw();toast('🩺 膝蓋改成往前彎',1500)}}}
// V0.4.36 自動檢查姿勢：膝蓋往後折（反關節）會被標出來，可以一鍵修正（把膝蓋翻到大腿～小腿連線的前面）
function psFront(){const P=PS.P,r=[P[2][0]-P[5][0],P[2][1]-P[5][1],P[2][2]-P[5][2]],u=[0,-1,0];const f=[r[1]*u[2]-r[2]*u[1],r[2]*u[0]-r[0]*u[2],r[0]*u[1]-r[1]*u[0]],l=Math.hypot(...f)||1;return f.map(v=>v/l)}
function psKnee(h,k,a){const P=PS.P,H=P[h],K=P[k],A=P[a],d=[A[0]-H[0],A[1]-H[1],A[2]-H[2]],L2=d[0]*d[0]+d[1]*d[1]+d[2]*d[2]||1,t=((K[0]-H[0])*d[0]+(K[1]-H[1])*d[1]+(K[2]-H[2])*d[2])/L2,C=[H[0]+d[0]*t,H[1]+d[1]*t,H[2]+d[2]*t];return {C,off:[K[0]-C[0],K[1]-C[1],K[2]-C[2]]}}
function psCheck(){if(!PS.P||PS.P.length<14)return[];const f=psFront(),out=[];for(const [h,k,a,nm] of [[8,9,10,'右膝反折'],[11,12,13,'左膝反折']]){const {off}=psKnee(h,k,a),fw=off[0]*f[0]+off[1]*f[1]+off[2]*f[2];if(fw<-6)out.push({t:nm,h,k,a})}return out}
function psFixKnees(){const f=psFront();for(const b of psCheck()){const {C,off}=psKnee(b.h,b.k,b.a),fw=off[0]*f[0]+off[1]*f[1]+off[2]*f[2];PS.P[b.k]=PS.P[b.k].map((v,i)=>v-2*fw*f[i])}}
// V0.4.30 3D 畫面（照 PlateCut 3D 預覽的做法）：地板格線、影子、軸向小圖示、拖關節時的方向線
const PS_AX={x:[[1,0,0],'#ff5a5a','↔ 左右'],y:[[0,-1,0],'#45d483','↕ 上下'],z:[[0,0,1],'#43a8ff','⤢ 前後']};
function psFloor(g,W,H,k){const G=66,st=22,pr=p=>psProj(p,W,H,PS),ln=(a,b)=>{const A=pr(a),B=pr(b);g.beginPath();g.moveTo(A[0],A[1]);g.lineTo(B[0],B[1]);g.stroke()};
  const C=[[-G,0,-G],[G,0,-G],[G,0,G],[-G,0,G]].map(pr);g.fillStyle=Math.sin(PS.pitch)<0?'rgba(120,135,160,.16)':'rgba(120,135,160,.07)';g.beginPath();C.forEach((q,i)=>i?g.lineTo(q[0],q[1]):g.moveTo(q[0],q[1]));g.closePath();g.fill();
  g.lineWidth=1;g.strokeStyle='rgba(255,255,255,.09)';for(let a=-G;a<=G+.1;a+=st){ln([a,0,-G],[a,0,G]);ln([-G,0,a],[G,0,a])}
  g.lineWidth=2;g.strokeStyle='rgba(255,90,90,.55)';ln([-G,0,0],[G,0,0]);g.strokeStyle='rgba(67,168,255,.55)';ln([0,0,-G],[0,0,G]);
  const f=pr([0,0,G+9]);g.font=`bold ${Math.round(W/34)}px sans-serif`;g.fillStyle='rgba(67,168,255,.9)';g.textAlign='center';g.fillText('前',f[0],f[1]+5);g.textAlign='start';
  if(!PS.P)return;g.fillStyle='rgba(0,0,0,.45)';PS.P.forEach((p,i)=>{if(i>13)return;const q=pr([p[0],0,p[2]]);g.beginPath();g.ellipse(q[0],q[1],3.2*k/1.6,1.6*k/1.6,0,0,7);g.fill()})}
function psGuide(g,W,H,k){const p=PS.P[PS.sel],pr=q=>psProj(q,W,H,PS),A=pr(p);   // 拖的關節：三個方向線＋鎖住的那條加粗
  const sh=pr([p[0],0,p[2]]);g.setLineDash([4,4]);g.lineWidth=1;g.strokeStyle='rgba(255,255,255,.35)';g.beginPath();g.moveTo(A[0],A[1]);g.lineTo(sh[0],sh[1]);g.stroke();g.setLineDash([]);
  for(const [key,[d,col]] of Object.entries(PS_AX)){const on=PS.lock===key;if(PS.lock&&!on)continue;const L=on?60:22,B=pr([p[0]+d[0]*L,p[1]+d[1]*L,p[2]+d[2]*L]),B2=pr([p[0]-d[0]*L,p[1]-d[1]*L,p[2]-d[2]*L]);g.strokeStyle=col;g.lineWidth=on?3:2;g.globalAlpha=on?.95:.7;g.beginPath();g.moveTo(B2[0],B2[1]);g.lineTo(B[0],B[1]);g.stroke()}
  g.globalAlpha=1;const t=PS.lock?('只往 '+PS_AX[PS.lock][2]):'自由：沿著畫面拖';g.font=`bold ${Math.round(W/28)}px sans-serif`;g.fillStyle=PS.lock?PS_AX[PS.lock][1]:'rgba(255,255,255,.85)';g.fillText(t+(PS.axWarn?'（這個方向正對著你，轉一下視角才拉得動）':''),12,H-14)}
function psGizmo(g,W,H){const o=[W-70,H-70],R=44,cy=Math.cos(PS.yaw),sy=Math.sin(PS.yaw),cp=Math.cos(PS.pitch),sp=Math.sin(PS.pitch);   // 右下角：現在的 X（左右）、Y（上下）、Z（前後）朝哪
  g.fillStyle='rgba(0,0,0,.35)';g.beginPath();g.arc(o[0],o[1],R+14,0,7);g.fill();
  const L=Object.entries(PS_AX).map(([key,[d,col,nm]])=>{const x=d[0]*cy+d[2]*sy,z=-d[0]*sy+d[2]*cy,y=d[1];const y2=y*cp-z*sp,z2=y*sp+z*cp;return {key,col,nm,x,y:y2,z:z2}}).sort((a,b)=>a.z-b.z);
  g.lineWidth=3;g.font=`bold ${Math.round(W/40)}px sans-serif`;for(const a of L){g.strokeStyle=a.col;g.globalAlpha=a.z<0?.45:1;g.beginPath();g.moveTo(o[0],o[1]);g.lineTo(o[0]+a.x*R,o[1]+a.y*R);g.stroke();g.fillStyle=a.col;g.fillText(a.nm.slice(2),o[0]+a.x*R*1.15-10,o[1]+a.y*R*1.15+5)}g.globalAlpha=1}
function psOpenPose(W,H){const c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d');g.fillStyle='#000';g.fillRect(0,0,W,H);
  const Q=PS.P.map(p=>psProj(p,W,H)),sw=Math.max(3,W/180),bk=psBack(),HID=bk?new Set([0,14,15]):new Set();   // V0.4.10 背對鏡頭：不畫鼻子、眼睛（OpenPose 的慣例，模型才分得出正反面）
  PS_LIMB.forEach(([a,b],i)=>{if(HID.has(a)||HID.has(b))return;const A=Q[a],B=Q[b],mx=(A[0]+B[0])/2,my=(A[1]+B[1])/2,L=Math.hypot(A[0]-B[0],A[1]-B[1])/2,an=Math.atan2(A[1]-B[1],A[0]-B[0]);g.globalAlpha=.6;g.fillStyle=`rgb(${PS_COL[i].join()})`;g.beginPath();g.ellipse(mx,my,L,sw,an,0,7);g.fill()});
  psExtra(g,W,H,null,sw,bk);
  g.globalAlpha=1;Q.forEach((q,i)=>{if(HID.has(i))return;g.fillStyle=`rgb(${PS_COL[i].join()})`;g.beginPath();g.arc(q[0],q[1],sw,0,7);g.fill()});return c}
const PS_HE=[[0,1],[1,2],[2,3],[3,4],[0,5],[5,6],[6,7],[7,8],[0,9],[9,10],[10,11],[11,12],[0,13],[13,14],[14,15],[15,16],[0,17],[17,18],[18,19],[19,20]];
function psExtra(g,W,H,v,sw,bk){if(!PS.X)return;const pr=p=>psProj(p,W,H,v||undefined);   // V0.4.13 手指（彩虹線＋藍點）、臉（白點），OpenPose 的畫法
  [['rh',4],['lh',7]].forEach(([k,a])=>{const h=PS.X[k];if(!h)return;const Q=h.map(q=>q[2]>0?pr([PS.P[a][0]+q[0],PS.P[a][1]+q[1],PS.P[a][2]]):null);
    g.lineWidth=Math.max(1,sw*.5);PS_HE.forEach(([x,y],i)=>{if(!Q[x]||!Q[y])return;g.strokeStyle=`hsl(${i/PS_HE.length*360},100%,50%)`;g.beginPath();g.moveTo(Q[x][0],Q[x][1]);g.lineTo(Q[y][0],Q[y][1]);g.stroke()});
    g.fillStyle='#00f';Q.forEach(q=>{if(!q)return;g.beginPath();g.arc(q[0],q[1],Math.max(1,sw*.45),0,7);g.fill()})});
  if(PS.X.face&&!bk){g.fillStyle='#fff';PS.X.face.forEach(q=>{if(!(q[2]>0))return;const s=pr([PS.P[0][0]+q[0],PS.P[0][1]+q[1],PS.P[0][2]]);g.beginPath();g.arc(s[0],s[1],Math.max(1,sw*.35),0,7);g.fill()})}}
// V0.4.19 人偶：復原／重做、鏡像、手勢、轉頭
function psSnap(){if(!PS.P)return;PS.hist=(PS.hist||[]).concat([JSON.stringify({P:PS.P,X:PS.X})]).slice(-50);PS.fut=[]}
function psUndo(d){const A=d>0?(PS.hist||[]):(PS.fut||[]),B=d>0?(PS.fut=PS.fut||[]):(PS.hist=PS.hist||[]);if(!A.length)return toast(d>0?'沒有可以復原的':'沒有可以重做的',1200);B.push(JSON.stringify({P:PS.P,X:PS.X}));const o=JSON.parse(A.pop());PS.P=o.P;PS.X=o.X;psDraw()}
const PS_SWAP=[[2,5],[3,6],[4,7],[8,11],[9,12],[10,13],[14,15],[16,17]];
function psMirror(){const P=PS.P.map(p=>[-p[0],p[1],p[2]]);PS_SWAP.forEach(([a,b])=>{const t=P[a];P[a]=P[b];P[b]=t});PS.P=P;
  if(PS.X){const X={};if(PS.X.face)X.face=PS.X.face.map(q=>[-q[0],q[1],q[2]]);if(PS.X.lh)X.rh=PS.X.lh.map(q=>[-q[0],q[1],q[2]]);if(PS.X.rh)X.lh=PS.X.rh.map(q=>[-q[0],q[1],q[2]]);PS.X=X}}
// 手：21 點（OpenPose 手），指向下的樣板，照「手肘→手腕」的方向轉過去
const PS_HANDS=[['open','✋ 張開'],['fist','✊ 握拳'],['v','✌ YA'],['up','👍 讚']];
function psHandPts(k){const F=[[-3,[[-3,2],[-5,4],[-6,6],[-7,8]]],[-1.5,[[-2,6],[-2,9],[-2,11],[-2,13]]],[0,[[0,6],[0,9.5],[0,12],[0,14]]],[1.5,[[2,6],[2,9],[2,11],[2,13]]],[3,[[3.5,5.5],[3.8,8],[4,9.5],[4,11]]]];
  const curl=f=>f[1].map((q,j)=>j===0?q:[q[0]*.9,f[1][0][1]+(j===1?2:j===2?3.2:2.6)+(j===3?-1:0)]);   // 彎起來：指尖縮回掌心
  const fingers=F.map((f,i)=>{const open=k==='open'||(k==='v'&&(i===1||i===2))||(k==='up'&&i===0);let q=open?f[1]:curl(f);if(k==='up'&&i===0)q=[[-3,2],[-5,1],[-6,-2],[-6.5,-5]];return q});
  return [[0,0]].concat(...fingers)}
function psHands(k){const P=PS.P,X=PS.X?{...PS.X}:{};[['rh',3,4],['lh',6,7]].forEach(([nm,el,wr])=>{const dx=P[wr][0]-P[el][0],dy=P[wr][1]-P[el][1],a=Math.atan2(dx,dy),c=Math.cos(a),s2=Math.sin(a),mir=nm==='lh'?-1:1;
    X[nm]=psHandPts(k).map(([x,y])=>{x*=mir;return [x*c+y*s2,-x*s2+y*c,1]})});PS.X=X;toast('手勢套好了（左右手都一樣；可以再按「⇋ 鏡像」）',1800)}
function psHead(k){const P=PS.P,n=P[1],H=[0,14,15,16,17];if(!PS.head0)PS.head0={};
  if(k==='0'){const S=PS_STAND;const d=[P[1][0]-S[1][0],P[1][1]-S[1][1],P[1][2]-S[1][2]];H.forEach(i=>P[i]=S[i].map((v,j)=>v+d[j]));if(PS.X&&PS.X.face)PS.X.face=PS.X.face;return}
  const ang=k==='l'||k==='u'?.45:-.45,c=Math.cos(ang),s2=Math.sin(ang);
  H.forEach(i=>{const x=P[i][0]-n[0],y=P[i][1]-n[1],z=P[i][2]-n[2];if(k==='l'||k==='r')P[i]=[n[0]+x*c+z*s2,n[1]+y,n[2]-x*s2+z*c];else P[i]=[n[0]+x,n[1]+y*c-z*s2,n[2]+y*s2+z*c]})}
// V0.4.22 體型：女＝肩窄臀寬、小孩＝頭大腿短（以脖子為中心縮放，再踩回地上）
function psBody(k){const P=PS.P,n=P[1],hip=[(P[8][0]+P[11][0])/2,(P[8][1]+P[11][1])/2,(P[8][2]+P[11][2])/2];const cur=PS.body||'m';if(cur===k)return;
  const SH={m:1,f:.86,k:.8},HP={m:1,f:1.12,k:.85},SC={m:1,f:.95,k:.68};const r=x=>x;
  const sx=(i,c,f)=>{P[i]=[c[0]+(P[i][0]-c[0])*f,P[i][1],P[i][2]]};
  [2,5].forEach(i=>sx(i,n,SH[k]/SH[cur]));[8,11].forEach(i=>sx(i,hip,HP[k]/HP[cur]));
  const f=SC[k]/SC[cur];for(let i=0;i<18;i++){if([0,14,15,16,17].includes(i))continue;P[i]=[n[0]+(P[i][0]-n[0])*f,n[1]+(P[i][1]-n[1])*f,n[2]+(P[i][2]-n[2])*f]}
  PS.body=k;const g=PS.gnd;PS.gnd=true;psGround();PS.gnd=g;toast({m:'體型：男',f:'體型：女',k:'體型：小孩'}[k],1200)}
function psBack(){if(!PS.P)return false;const q=PS.P.map(p=>psProj(p,100,100));return q[0][2]<q[1][2]-3}
async function psUse(blob,how){if(!blob)return toast('✖ 這個姿勢畫不出來，換一個試試',4000);const ov=$('#psOv');if(ov)ov.style.display='none';toast('上傳姿勢圖…',20000);   // V0.5.02 先收起來再上傳：以前網路一慢，整個視窗就卡著不關
  const no=m=>{if(ov)ov.style.display='';toast('✖ 上傳失敗：'+m+'。姿勢還在，再按一次「用這個姿勢」',6000)};let r;
  try{r=await Promise.race([api('/api/gen_upload',await blob.arrayBuffer(),true),new Promise((_,x)=>setTimeout(()=>x(new Error('電腦 20 秒沒有回應')),20000))])}catch(e){return no(e.message||'連不到電腦')}
  if(!r.ok)return no(r.message||'');
  if(mxShow()||mpShow()){const bk=PS.src!=='ope'&&psBack();mxSet(mpShow()?'mpose':'pose',{img:r.img,kind:'sk',back:bk,ph:'',sk:'',pmsg:'',say:PS.src==='ope'?'':mxSay(PS.P.map(p=>psProj(p,720,960).slice(0,2).concat(1)))});psClose();return toast(`🦴 姿勢好了（${how}${bk?'，背面':''}）：已經勾上「擺姿勢」`,4000)}   // V0.4.85
  GREF=r.img;LS.set('gref',GREF);gRef();const g=$('#gp');const bk=PS.src!=='ope'&&psBack(),PT=LS.get('psprm','short')==='wf'?'讓圖一人物嚴格遵循圖二姿態圖動作改變':'讓人物擺出參考圖姿勢';if(g&&(!g.value.trim()||/^讓(人物擺出參考圖姿勢|圖一人物嚴格遵循圖二姿態圖動作改變)(，背對鏡頭)?$/.test(g.value.trim()))){g.value=PT+(bk?'，背對鏡頭':'');g.dispatchEvent(new Event('input'))}   // V0.4.04 只有提示詞是空的才填，而且只填這一句
  psClose();toast(`🦴 姿勢好了（${how}${bk?'，背面':''}）：當成參考圖，按「開始」就照這個動作改`,5000)}
function psFromKps(j){const w=j.w||1,h=j.h||1,cw=720,ch=Math.max(480,Math.min(1280,Math.round(720*h/w)));const sv=[PS.yaw,PS.pitch,PS.vz,PS.vx,PS.vy];PS.yaw=0;PS.pitch=0;PS.vz=1;PS.vx=0;PS.vy=0;
  const sx=cw/w,sy=ch/h,P=PS_STAND.map(p=>p.slice()),done=[];(j.kps||[]).forEach((q,i)=>{if(q[2]>0){const m=psUnproj(q[0]*sx,q[1]*sy,0,cw,ch);P[i]=[m[0],m[1],0];done[i]=1}});
  const fill=i=>{if(done[i])return;const pa=PS_PAR[i];if(pa>=0){fill(pa);P[i]=P[pa].map((v,k)=>v+PS_STAND[i][k]-PS_STAND[pa][k])}done[i]=1};for(let i=0;i<18;i++)fill(i);
  const X={};[['rh',4],['lh',7],['face',0]].forEach(([k,a])=>{const v=j[k];if(!v)return;X[k]=v.map(q=>{if(!(q[2]>0))return [0,0,0];const m=psUnproj(q[0]*sx,q[1]*sy,0,cw,ch);return [m[0]-P[a][0],m[1]-P[a][1],1]})});   // V0.4.13 手指、臉：存成相對手腕／鼻子
  if(!(j.kps[0]&&j.kps[0][2]>0)&&((j.kps[16]&&j.kps[16][2]>0)||(j.kps[17]&&j.kps[17][2]>0)))[0,14,15].forEach(i=>P[i][2]=P[1][2]-10);   // 照片只看得到耳朵、沒有臉 → 背面
  [PS.yaw,PS.pitch,PS.vz,PS.vx,PS.vy]=sv;return {P,cw,ch,X:Object.keys(X).length?X:null}}
// ---- V0.4.06 📚 骨架庫：自己的「Posegeni」——真實照片反偵測出骨架 → 分類存起來 → 之後點一下就用（存在電腦，每支手機都看得到）
const PS_CATS=['站','坐','躺','蹲跪','走跑跳','手勢','其他'];
function psThumb(P,cw,ch){const sv=PS.P;PS.P=P;const c=psOpenPose(Math.round(160*cw/Math.max(cw,ch)),Math.round(160*ch/Math.max(cw,ch)));PS.P=sv;return c.toDataURL('image/png')}
async function psSave(P,cw,ch,name,cat,src,X){const sx=PS.X;PS.X=X||null;const th=psThumb(P,cw,ch);PS.X=sx;return api('/api/poses',{op:'save',P,cw,ch,name,cat,src:src||'',X:X||{},th})}
function psCatPick(def){const v=prompt('存到哪個分類？（'+PS_CATS.join('、')+'，或自己打新的）',def||LS.get('pscat','站'));if(v===null)return null;const c=v.trim()||'其他';LS.set('pscat',c);return c}
async function psLib(){const B=$('#psB');if(!B)return;B.innerHTML='<div class="mu" style="padding:10px">讀取骨架庫…</div>';const j=await api('/api/poses');const L=(j&&j.items)||[];
  const cats=[...new Set([...PS_CATS,...L.map(x=>x.cat)])].filter(c=>L.some(x=>x.cat===c));const cur=PS.lcat&&cats.includes(PS.lcat)?PS.lcat:'';
  B.innerHTML=`<div class="row" style="gap:6px;align-items:center;margin-bottom:8px"><button class="pill" id="plBack">‹ 回人偶</button><b style="flex:1">📚 骨架庫 <span class="mu">${L.length} 個</span></b><button class="pill acc" id="plAdd">📷 用照片建</button><button class="pill" id="plImp" title="OpenPoses 等網站下載的 .zip 或 .json">📥 匯入骨架檔</button><button class="pill" id="plBi" title="把人偶的 ${Object.keys(PS_PRE).length} 個現成動作存進來（分類：內建）">＋ 內建動作</button><button class="pill" id="plExp" title="存成 OpenPose JSON（給別的軟體用）">⬇ 匯出</button></div>
    <div class="row" style="gap:6px;flex-wrap:wrap;margin-bottom:8px"><button class="pill ${cur?'':'acc'}" data-lc="">全部</button>${cats.map(c=>`<button class="pill ${c===cur?'acc':''}" data-lc="${esc(c)}">${esc(c)} <small>${L.filter(x=>x.cat===c).length}</small></button>`).join('')}</div>
    <div class="row" style="gap:6px;margin-bottom:8px"><input id="plQ" class="gsel" style="flex:1" placeholder="🔎 找名字" value="${esc(PS.lq||'')}"><select id="plO" class="gsel" style="width:auto">${[['new','新的在前'],['old','舊的在前'],['name','照名字']].map(([k,n])=>`<option value="${k}" ${(PS.lo||'new')===k?'selected':''}>${n}</option>`).join('')}</select>${cur?`<button class="pill" id="plRen" title="這個分類整個改名">✎ 分類改名</button>`:''}</div>
    <div id="plG" style="display:grid;grid-template-columns:repeat(4,1fr);gap:6px">${L.filter(x=>(!cur||x.cat===cur)&&(!PS.lq||String(x.name).toLowerCase().includes(PS.lq.toLowerCase()))).sort((a,b)=>PS.lo==='old'?a.t-b.t:PS.lo==='name'?String(a.name).localeCompare(String(b.name),'zh-Hant'):b.t-a.t).map(x=>`<div class="plI" data-id="${x.id}" style="position:relative;background:#000;border-radius:10px;overflow:hidden;cursor:pointer;aspect-ratio:3/4;display:flex;align-items:center;justify-content:center">${x.th?`<img src="${x.th}" style="max-width:100%;max-height:100%">`:'🦴'}<small style="position:absolute;left:0;right:0;bottom:0;background:rgba(0,0,0,.6);padding:2px 4px;font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(x.name)}</small><button data-del="${x.id}" style="position:absolute;top:2px;right:2px;border:0;background:rgba(0,0,0,.55);color:#fff;border-radius:50%;width:24px;height:24px">✕</button>${x.src?`<img src="${IMGT('inputs/'+x.src)}" style="position:absolute;right:3px;bottom:20px;width:30%;border-radius:4px;border:1px solid #fff4;opacity:.9">`:''}<button data-ed="${x.id}" style="position:absolute;top:2px;left:2px;border:0;background:rgba(0,0,0,.55);color:#fff;border-radius:50%;width:24px;height:24px">✎</button></div>`).join('')||'<div class="mu" style="grid-column:1/-1;padding:16px;line-height:1.7">還沒有骨架。按「📷 用照片建」選幾張真人照片（可以一次選很多張），電腦會用 DWPose 抓出動作存進來；或在人偶擺好按「💾 存進骨架庫」。</div>'}</div>
    <input type="file" id="plF" accept="image/*" multiple style="display:none"><input type="file" id="plJ" accept=".zip,.json,application/zip,application/json" multiple style="display:none"><div id="plM" class="mu" style="margin-top:8px;white-space:pre-line"></div>`;
  {const q=$('#plQ');let tm=0;q.oninput=()=>{clearTimeout(tm);tm=setTimeout(()=>{PS.lq=q.value.trim();psLib().then(()=>{const q2=$('#plQ');if(q2){q2.focus();q2.setSelectionRange(q2.value.length,q2.value.length)}})},350)};$('#plO').onchange=e=>{PS.lo=e.target.value;psLib()};   // V0.4.11 搜尋、排序、整類改名
   const rn=$('#plRen');if(rn)rn.onclick=async()=>{const n=prompt(`「${cur}」改成什麼？（打已經有的分類＝合併過去）`,cur);if(!n||!n.trim()||n.trim()===cur)return;for(const x of L.filter(y=>y.cat===cur))await api('/api/poses',{op:'edit',id:x.id,cat:n.trim()});PS.lcat=n.trim();psLib()}}
  mas($('#plG'));$('#plBack').onclick=()=>{PS.src='m';LS.set('psrc','m');psPaint()};B.querySelectorAll('[data-lc]').forEach(b=>b.onclick=()=>{PS.lcat=b.dataset.lc;psLib()});
  $('#plG').onclick=async e=>{const d=e.target.closest('[data-del]'),ed=e.target.closest('[data-ed]');
    if(d){e.stopPropagation();if(!confirm('從骨架庫刪掉這個？'))return;await api('/api/poses',{op:'del',id:d.dataset.del});return psLib()}
    if(ed){e.stopPropagation();const x=L.find(y=>y.id===ed.dataset.ed);const n=prompt('名字',x.name);if(n===null)return;const c=psCatPick(x.cat);if(c===null)return;await api('/api/poses',{op:'edit',id:x.id,name:n.trim()||x.name,cat:c});return psLib()}
    const it=e.target.closest('.plI');if(!it)return;const x=L.find(y=>y.id===it.dataset.id);if(!x)return;PS.P=x.P.map(q=>q.slice());PS.X=x.X&&Object.keys(x.X).length?x.X:null;PS.bg={cw:x.cw,ch:x.ch};PS.bgOn=false;if(x.src){const im=new Image();im.src=IMGT('inputs/'+x.src);im.onload=()=>psDraw();PS.bg.im=im;PS.bg.nm=x.src}PS.yaw=0;PS.pitch=0;PS.vz=1;PS.vx=0;PS.vy=0;PS.gnd=false;PS.sel=-1;PS.src='m';LS.set('psrc','m');psPaint();toast(`🦴 用「${x.name}」：可以再拖關節調，好了按「✔ 用這個姿勢」`,4000)};
  $('#plBi').onclick=async()=>{const have=new Set(L.filter(x=>x.cat==='內建').map(x=>x.name)),ks=Object.keys(PS_PRE).filter(k=>!have.has(k));if(!ks.length)return toast('內建動作都已經在裡面了',2000);   // V0.4.21
    const sv=[PS.P,PS.X];for(const k of ks){psReset(k);await psSave(PS.P,720,900,k,'內建','',null)}[PS.P,PS.X]=sv;toast(`＋ 加了 ${ks.length} 個內建動作（分類：內建）`,3000);PS.lcat='內建';psLib()};
  $('#plExp').onclick=()=>{const vis=L.filter(x=>!cur||x.cat===cur);if(!vis.length)return toast('沒有可以匯出的',1500);const sv=[PS.P,PS.yaw,PS.pitch];PS.yaw=0;PS.pitch=0;   // V0.4.21 OpenPose JSON（跟 ControlNet／DWPose 一樣的格式）
    const out=vis.map(x=>{PS.P=x.P;const W=x.cw||720,H=x.ch||900,k=[];PS.P.forEach(p=>{const q=psProj(p,W,H);k.push(Math.round(q[0]*10)/10,Math.round(q[1]*10)/10,1)});return {name:x.name,cat:x.cat,canvas_width:W,canvas_height:H,people:[{pose_keypoints_2d:k}]}});[PS.P,PS.yaw,PS.pitch]=sv;
    const b=new Blob([JSON.stringify(out,null,1)],{type:'application/json'}),a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=`骨架庫_${cur||'全部'}_${vis.length}個.json`;document.body.appendChild(a);a.click();a.remove();toast(`⬇ 匯出 ${vis.length} 個`,2500)};
  $('#plAdd').onclick=()=>pickUp($('#plF'));$('#plImp').onclick=()=>{if(!LS.get('plimpTip',false)){LS.set('plimpTip',true);alert('哪裡找現成骨架：\n・OpenPoses（openposes.com，免費、可商用）每個姿勢都有 JSON，也有整包\n・其他 OpenPose 格式的 .json 或 .zip 都可以\n\n壓縮檔裡的資料夾名字會變成分類。')}$('#plJ').click()};
  $('#plJ').onchange=async()=>{const fs=[...$('#plJ').files];if(!fs.length)return;const M=$('#plM');let ok=0,bad=[];   // V0.4.12 匯入現成骨架
    for(const f of fs){if(M)M.textContent=`📥 讀 ${f.name}…`;let j=null;try{j=await api(U('/api/poseimp',{n:f.name}),await f.arrayBuffer(),true)}catch(e){}
      if(!j||!j.ok){bad.push(f.name+'：'+((j&&j.message)||'讀不到'));continue}
      for(let i=0;i<j.items.length;i++){const x=j.items[i];if(M&&i%10===0)M.textContent=`📥 ${f.name}：存 ${i+1}／${j.items.length}…`;const F=psFromKps(x);try{await psSave(F.P,F.cw,F.ch,x.name,x.cat,'',F.X);ok++}catch(e){bad.push(x.name)}}}
    toast(`📥 匯入 ${ok} 個骨架${bad.length?'，失敗 '+bad.length:''}`,5000);PS.lcat='';await psLib();const M2=$('#plM');if(M2&&bad.length)M2.textContent='✖ '+bad.slice(0,8).join('\n')};
  $('#plF').onchange=async()=>{const fs=[...$('#plF').files];if(!fs.length)return;const cat=psCatPick();if(cat===null)return;const M=$('#plM');let ok=0,bad=[];
    for(let i=0;i<fs.length;i++){const f=fs[i];if(M)M.textContent=`🔍 ${i+1}／${fs.length}：${f.name} 抓骨架中…（ComfyUI）`;
      try{const bl=await shrink(f),r=await api('/api/gen_upload',await bl.arrayBuffer(),true);if(!r.ok)throw new Error(r.message||'上傳失敗');
        const j=await api(U('/api/posedet',{img:r.img}));if(!j.ok){if(j.need){bad.push(j.message);break}throw new Error(j.message)}
        const F=psFromKps(j);await psSave(F.P,F.cw,F.ch,f.name.replace(/\.[^.]+$/,'').slice(0,30),cat,r.img,F.X);ok++}catch(e){bad.push(f.name+'：'+e.message)}}
    toast(`📚 存進「${cat}」${ok} 個${bad.length?'，失敗 '+bad.length+' 個':''}`,5000);await psLib();const M2=$('#plM');if(M2&&bad.length)M2.textContent='✖ '+bad.join('\n')}}
async function tgPaint(j){const W=$('#tgW');if(!W)return;if(!j)try{j=await api('/api/tg')}catch(e){j=null}if(!j)return W.innerHTML='<span class="mu">讀不到</span>';   // V0.4.14 Telegram 登入
  const msg=j.message?`<div class="${j.ok===false?'err':'mu'}" style="display:block;margin:4px 0">${esc(j.message)}</div>`:'';
  if(!j.have)return W.innerHTML=`<small class="mu">${esc(j.msg||'')}</small><br><small class="mu">公開頻道的貼文不用登入，直接貼網址就能抓</small>`;
  if(j.user)W.innerHTML=`<div>✔ 已登入：<b>${esc(j.user)}</b></div>${msg}<small class="mu">貼 t.me/頻道/123 或 t.me/c/數字/123（私人頻道）就會用這個帳號抓</small><br><button class="pill" id="tgOut" style="margin-top:6px">登出</button>`;
  else if(!j.api)W.innerHTML=`${msg}<small class="mu">① 用電腦或手機瀏覽器到 <b>my.telegram.org</b> 登入 → API development tools → 隨便建一個 App，拿到 api_id、api_hash</small><input id="tgI" class="gsel" style="width:100%;margin-top:6px" inputmode="numeric" placeholder="api_id（數字）"><input id="tgH" class="gsel" style="width:100%;margin-top:6px" placeholder="api_hash（32 個英數字）" autocomplete="off"><button class="pill acc" id="tgA" style="margin-top:6px">存好，下一步</button>`;
  else if(j.step==='code')W.innerHTML=`${msg}<input id="tgC" class="gsel" style="width:100%" inputmode="numeric" placeholder="Telegram App 收到的驗證碼" autocomplete="one-time-code"><button class="pill acc" id="tgCb" style="margin-top:6px">登入</button>`;
  else if(j.step==='pw')W.innerHTML=`${msg}<input id="tgP" type="password" class="gsel" style="width:100%" placeholder="兩步驟驗證密碼" autocomplete="current-password"><button class="pill acc" id="tgPb" style="margin-top:6px">登入</button>`;
  else W.innerHTML=`${msg}<input id="tgN" class="gsel" style="width:100%" inputmode="tel" placeholder="手機號碼（含國碼，例如 +886912345678）"><button class="pill acc" id="tgNb" style="margin-top:6px">傳驗證碼</button> <button class="pill" id="tgRe" style="margin-top:6px">重填 api</button>`;
  const go=async(d,b)=>{if(b){b.disabled=true;b.textContent='處理中…'}let r=null;try{r=await api('/api/tg',d)}catch(e){}tgPaint(r||{ok:false,message:'連不到電腦',have:true,api:true})};
  const on=(id,f)=>{const b=$('#'+id);if(b)b.onclick=()=>f(b)};
  on('tgA',b=>go({a:'api',api_id:$('#tgI').value,api_hash:$('#tgH').value},b));on('tgNb',b=>go({a:'phone',phone:$('#tgN').value},b));on('tgCb',b=>go({a:'code',code:$('#tgC').value},b));
  on('tgPb',b=>go({a:'pw',pw:$('#tgP').value},b));on('tgOut',b=>{if(confirm('登出 Telegram？'))go({a:'logout'},b)});on('tgRe',()=>tgPaint({...j,api:false,message:''}))}
// ---- V0.4.18 🕺 影片換角色：一鍵切到對的流程（SCAIL-2 換掉影片裡的人／Wan Animate 2 照片照著跳）
const DN_WF=[['🕺 影片換角色（換掉影片裡的人）','換掉影片裡的人','背景、鏡頭、動作都是原影片的，只有人換掉（像「江南大叔 → 黃仁勳」）。SCAIL-2'],['🕺 照片照著影片跳（Wan Animate 2）','讓照片裡的人照著跳','照片的人照影片的動作跳，背景用照片的（也可以在提示詞寫想要的背景）'],
  ['🕺 照片照著影片跳（Wan Animate 2）','🐶 讓狗狗（寵物）照著跳','第一格放狗狗照片（全身、清楚，最好是站著或坐著看鏡頭），第二格放人跳舞的影片 → 狗狗學人的動作跳。Wan Animate 2 官方說可以做動物；會先幫你填好提示詞，可以改品種、背景','Character appearance description: the dog in the reference image, keep its breed, fur color and pattern, face, ears and body proportions exactly the same; it stands up on its hind legs and dances like a person, cute and natural. Background description: keep the background of the reference image.']];   // V0.4.34 寵物跳舞：不用 Filmora，本機用 Wan Animate 2（不用抓骨架，動物也可以）
function dnOpen(){let ov=$('#dnOv');if(!ov){ov=document.createElement('div');ov.id='dnOv';ov.style.cssText='position:fixed;inset:0;z-index:10050;background:rgba(0,0,0,.6);display:flex;align-items:flex-end;justify-content:center';document.body.appendChild(ov);ov.onclick=e=>{if(e.target===ov)ov.style.display='none'}}ov.style.display='flex';
  const have=n=>(GWFS||[]).some(x=>x.name===n);
  ov.innerHTML=`<div style="background:var(--card,#151821);border-radius:16px 16px 0 0;padding:16px;width:min(560px,100%);max-height:80vh;overflow:auto"><b style="font-size:17px">🕺 影片換角色</b><p class="mu" style="margin:6px 0 10px;line-height:1.6">放兩樣東西就好：<b>第一格放照片</b>（要換上去的人，清楚、正面、全身最好）、<b>第二格放跳舞影片</b>（先用 5 秒左右試；直的影片預設 512×896）。選一種：</p>
   ${DN_WF.map(([n,t,d],i)=>`<button class="btn" data-dn="${i}" style="display:block;width:100%;text-align:left;margin:6px 0;padding:12px;${have(n)?'':'opacity:.6'}"><b>${t}</b><br><small class="mu">${d}${have(n)?'':'<br>⚠ 還沒有這個流程：ComfyUI 開著時會自動從官方範本做好（ComfyUI 要更新到最新版）；做好後到「設定 → 流程」按缺的模型下載'}</small></button>`).join('')}
   <button class="pill" id="dnX" style="margin-top:6px">取消</button></div>`;
  $('#dnX').onclick=()=>{ov.style.display='none'};
  ov.querySelectorAll('[data-dn]').forEach(b=>b.onclick=()=>{const [n]=DN_WF[+b.dataset.dn];if(!have(n))return toast('還沒有這個流程：開著 ComfyUI 等 1 分鐘，或到「設定 → 流程」按「從官方範本抓」',5000);
    $('#gw').value=n;LS.set('gwf',n);gWfInfo();const pt=DN_WF[+b.dataset.dn][3];if(pt){LS.set('gprompt',pt);const g=$('#gp');if(g)g.value=pt}
    ov.style.display='none';toast(pt?'🐶 選好了：第一格放狗狗照片、第二格放跳舞影片，提示詞已經填好（可以改），按「開始」':'🕺 選好了：上面放照片和影片，按「開始」（第一次會比較久）',6000);scrollTo({top:0,behavior:'smooth'})})}
// ---- V0.4.28 👗 影片換裝（獨立功能，不跟其他合併，方便知道錯在哪）：影片＋一句話 → 只改衣服顏色、款式、配件
const VE_WF='👗 影片換裝（打字改衣服、顏色、配件）',VE_EX=[['粉紅色（款式不變）','Change her top to pink, keep the same style and fabric, keep everything else exactly the same'],['加眼鏡','Add black round glasses to the person, keep everything else exactly the same'],['換鞋子','Change the shoes to red high heels, keep everything else exactly the same'],['整套換','Change her outfit to a white summer dress with thin straps, keep face, hair, motion and background the same']];
// V0.4.42 🎤 產品介紹影片：主講人照片＋產品照片 → ①合成「主講人在台上拿著產品」②台詞切成一段一段，每段 H3 對嘴講話（有聲音）③自動接成一支
const ST_PLACE={office:['💼 會議室','in a modern company meeting room with a presentation screen behind'],stage:['🎤 發表會舞台','on a large keynote stage with a big screen behind and spotlights, in front of an audience'],studio:['📺 攝影棚','in a bright modern TV studio with soft lights'],booth:['🏢 展場攤位','at a busy trade-show booth with product displays'],street:['🌆 戶外街頭','on a lively city street, vlog style']};
const ST_LANG={zh:'中文',en:'英文',ja:'日文',ko:'韓文'};
function stSplit(t,lang){t=String(t||'').replace(/\s+/g,' ').trim();if(!t)return[];const lim=lang==='en'?11:lang==='ko'?16:18,sent=t.match(/[^.!?。！？]+[.!?。！？]?/g)||[t],out=[];let cur='';const len=x=>lang==='en'?x.trim().split(/\s+/).filter(Boolean).length:x.replace(/\s/g,'').length;
  for(const s0 of sent){const s=s0.trim();if(!s)continue;if(len(s)>lim){if(cur)out.push(cur),cur='';const w=lang==='en'?s.split(/\s+/):Array.from(s);let b=[];for(const x of w){b.push(x);if(b.length>=lim){out.push(lang==='en'?b.join(' '):b.join(''));b=[]}}if(b.length)out.push(lang==='en'?b.join(' '):b.join(''));continue}
    const sp=lang==='en'?' ':'';if(len(cur+sp+s)<=lim)cur=(cur?cur+sp:'')+s;else{if(cur)out.push(cur);cur=s}}if(cur)out.push(cur);return out.slice(0,12)}
let STF={p:null,q:null};
// V0.4.47 🗣 照稿對嘴：照片＋聲音（電腦念稿或上傳）→ LTX-2.3 對嘴影片
const IA='🗣 照聲音對嘴（LTX-2.3）';let IAS={p:null,img:'',aud:'',dur:0,V:null};
async function iaOpen(){let ov=$('#iaOv');if(!ov){ov=document.createElement('div');ov.id='iaOv';ov.style.cssText='position:fixed;inset:0;z-index:10050;background:rgba(0,0,0,.6);display:flex;align-items:flex-end;justify-content:center';document.body.appendChild(ov);ov.onclick=e=>{if(e.target===ov)ov.style.display='none'}}ov.style.display='flex';
  const src=LS.get('iasrc','tts'),lg=LS.get('ialang','zh');
  ov.innerHTML=`<div style="background:var(--card,#151821);border-radius:18px 18px 0 0;padding:14px;width:min(640px,100%);max-height:92vh;overflow:auto"><div class="row" style="align-items:center"><b style="font-size:17px;flex:1">🗣 照稿對嘴</b><button class="pill" id="iaX">✕</button></div>
  <div class="mu" style="font-size:12.5px;margin:6px 0">①放照片（例如「產品介紹影片」做好的那張「你拿著產品」）②準備聲音 ③按開始 → 照片裡的人照這段聲音講話。聲音多長，影片就多長（最多 12 秒）。</div>
  <label class="drop" style="display:block;text-align:center;cursor:pointer;padding:8px"><input type="file" accept="image/*" id="iaF" hidden><div id="iaVp">${IAS.p?`<img src="${URL.createObjectURL(IAS.p)}" style="max-width:100%;max-height:20vh;border-radius:8px">`:'🧑 要講話的人的照片<br><span class="mu" style="font-size:12px">臉清楚、正面最好</span>'}</div></label>
  <div class="psbar"><span class="mu">聲音</span><button class="pill ${src==='tts'?'acc':''}" data-ias="tts">🗣 電腦念稿</button><button class="pill ${src==='up'?'acc':''}" data-ias="up">📁 上傳聲音檔</button></div>
  <div id="iaA"></div><div id="iaPlay" style="margin-top:6px">${IAS.aud?`<audio controls src="${IMGU('inputs/'+IAS.aud)}" style="width:100%"></audio><div class="mu" style="font-size:12px">${IAS.dur.toFixed(1)} 秒</div>`:''}</div>
  <details style="margin-top:8px"><summary class="mu" style="font-size:13px;cursor:pointer">動作／場景（可以不填）</summary><textarea id="iaP" style="width:100%;box-sizing:border-box;min-height:60px" placeholder="不填＝對鏡頭講話、拿好產品、背景不變。英文效果好，例如：he smiles and points at the product while talking">${esc(LS.get('iaprompt',''))}</textarea></details>
  <button class="btn" id="iaGo" style="width:100%;margin-top:8px">▶ 開始對嘴</button><div id="iaS" class="mu" style="font-size:12.5px;margin-top:6px"></div>
  <div class="mu" style="font-size:12px;margin-top:6px">💡 電腦念稿用的是 Windows 內建語音：字念得準，但聲音比較像機器。要更自然：請同事念一次錄下來上傳，或用翻譯 App 念出來錄起來。第一次用要下載 LTX-2.3 模型（約 40GB）。</div></div>`;
  const play=()=>{$('#iaPlay').innerHTML=IAS.aud?`<audio controls src="${IMGU('inputs/'+IAS.aud)}" style="width:100%"></audio><div class="mu" style="font-size:12px">${IAS.dur?IAS.dur.toFixed(1)+' 秒':''}</div>`:''};
  const area=async()=>{const s=LS.get('iasrc','tts'),A=$('#iaA');
    if(s==='up'){A.innerHTML=`<label class="drop" style="display:block;text-align:center;cursor:pointer;padding:10px"><input type="file" accept="audio/*,.mp3,.wav,.m4a" id="iaAf" hidden>📁 選聲音檔（MP3、WAV、M4A）</label>`;
      $('#iaAf').onchange=async e=>{const f=e.target.files[0];if(!f)return;$('#iaS').textContent='上傳聲音中…';try{const r=await api('/api/gen_upload',await f.arrayBuffer(),true);if(!r.ok)throw new Error(r.message);IAS.aud=r.img;IAS.dur=0;play();$('#iaS').textContent='✔ 聲音放好了'}catch(e){$('#iaS').textContent='✖ '+e.message}};return}
    const L=LS.get('ialang','zh');A.innerHTML=`<div class="psbar"><span class="mu">語言</span>${Object.entries(ST_LANG).map(([k,v])=>`<button class="pill ${k===L?'acc':''}" data-ial="${k}">${v}</button>`).join('')}</div>
      <textarea id="iaT" style="width:100%;box-sizing:border-box;min-height:80px" placeholder="貼上要講的稿（這個語言）">${esc(LS.get('iatext_'+L,LS.get('sttext_'+L,'')))}</textarea>
      <div class="row" style="gap:6px;align-items:center;margin-top:6px"><select id="iaV" style="flex:1;min-width:0;max-width:60vw"><option value="">自動選這個語言的語音</option></select><span class="mu" style="font-size:12px">速度</span><input type="range" id="iaR" min="-5" max="5" value="${LS.get('iarate',0)}" style="width:90px"></div>
      <button class="btn" id="iaTts" style="width:100%;margin-top:6px">🗣 念出來（試聽）</button>`;
    $$('[data-ial]',ov).forEach(b=>b.onclick=()=>{LS.set('ialang',b.dataset.ial);area()});$('#iaT').oninput=e=>LS.set('iatext_'+L,e.target.value);$('#iaR').onchange=e=>LS.set('iarate',+e.target.value);
    if(!IAS.V){try{IAS.V=(await api('/api/tts')).voices||[]}catch(e){IAS.V=[]}}
    const pre={zh:'zh',en:'en',ja:'ja',ko:'ko'}[L],V=IAS.V.filter(v=>v.lang.toLowerCase().startsWith(pre));
    if($('#iaV'))$('#iaV').innerHTML=(V.length?'<option value="">自動選這個語言的語音</option>':`<option value="">這台電腦沒有${ST_LANG[L]}語音（Windows 設定→時間與語言→語音→新增）</option>`)+V.map(v=>`<option ${LS.get('iavoice_'+L,'')===v.name?'selected':''}>${esc(v.name)}</option>`).join('');
    $('#iaV').onchange=e=>LS.set('iavoice_'+L,e.target.value);
    $('#iaTts').onclick=async()=>{const t=$('#iaT').value.trim();if(!t)return toast('先貼稿');const b=$('#iaTts');b.disabled=true;b.textContent='念稿中…';
      try{const r=await api('/api/tts',{text:t,lang:L,voice:$('#iaV').value,rate:+$('#iaR').value});if(!r.ok)throw new Error(r.message);IAS.aud=r.audio;IAS.dur=r.dur;play();$('#iaS').textContent=`✔ 用「${r.voice}」念好了（${r.dur.toFixed(1)} 秒）`}catch(e){$('#iaS').textContent='✖ '+e.message}finally{b.disabled=false;b.textContent='🗣 念出來（試聽）'}}};
  $('#iaX').onclick=()=>ov.style.display='none';
  $('#iaF').onchange=e=>{const f=e.target.files[0];if(!f)return;IAS.p=f;IAS.img='';$('#iaVp').innerHTML=`<img src="${URL.createObjectURL(f)}" style="max-width:100%;max-height:20vh;border-radius:8px">`};
  $$('[data-ias]',ov).forEach(b=>b.onclick=()=>{LS.set('iasrc',b.dataset.ias);$$('[data-ias]',ov).forEach(x=>x.classList.toggle('acc',x===b));area()});
  $('#iaP').oninput=e=>LS.set('iaprompt',e.target.value);area();
  $('#iaGo').onclick=async()=>{if(!IAS.p&&!IAS.img)return toast('先放照片');if(!IAS.aud)return toast('先準備聲音（念稿或上傳）');const b=$('#iaGo'),st=$('#iaS');b.disabled=true;
    try{if(!(await tplPrep('video_ltx2_3_ia2v',[IA],st,false,'✔ 對嘴流程準備好了','LTX-2.3 對嘴')))return;
      if(!IAS.img){st.textContent='上傳照片中…';const r=await api('/api/gen_upload',await (await shrink(IAS.p)).arrayBuffer(),true);if(!r.ok)throw new Error(r.message||'上傳失敗');IAS.img=r.img}
      const r=await api('/api/gen_run',{wf:IA,prompt:$('#iaP').value.trim(),neg:'',imgs:[IAS.img],n:1,params:Object.assign({},LS.get('gpar:'+IA,{}),{_audio:IAS.aud})});
      if(!r.ok)throw new Error(r.message||'排不進去');ov.style.display='none';toast('✔ 排好了：照片照聲音對嘴（在歷史看進度）',6000)}catch(e){st.textContent='✖ '+e.message;toast('✖ '+e.message,6000)}finally{b.disabled=false}}}
const FH=['⚡ FastH3 照片動起來（8 步快）','⚡ FastH3 首尾幀（8 步快）'];
const fhPrep=(st,quiet)=>tplPrep('video_fastvideo_fasth3_i2v',FH,st,quiet,'✔ FastH3 準備好了：生圖頁選「⚡ FastH3 照片動起來」，或產品介紹影片選「⚡ 快速」','FastH3');
async function tplPrep(tpl,FH,st,quiet,okmsg,lab){const say=t=>{if(st)st.textContent=t};   // V0.4.46 從官方範本做流程、缺的模型排下載；回傳 true＝可以跑了
  try{for(const n of FH)if(!GWFS.some(w=>w.name===n)){say('從 ComfyUI 官方範本做流程中…（ComfyUI 要開著）');const r=await api(U('/api/gen_tpl',{tpl,name:n}),{});if(!r.ok)throw new Error(r.message||'做不了流程（ComfyUI 可能要更新）')}
    try{const j=await api('/api/gen?full=1');if(j.ok&&j.wfs)GWFS=j.wfs.filter(w=>!w.hide);if(j.ok&&j.upm)GUPM=j.upm}catch(e){}
    const m=await api(U('/api/models',{wf:FH[0]}));const miss=(m.items||[]).filter(x=>!x.ok&&x.known);
    if(!miss.length){say(okmsg);return true}
    const gb=miss.reduce((a,x)=>a+(x.size||0),0)/1e9;if(!quiet&&!confirm(`${lab} 還缺 ${miss.length} 個模型（約 ${gb.toFixed(1)} GB）：\n${miss.map(x=>x.file).join('\n')}\n\n現在開始下載？`)){say('還缺模型：'+miss.map(x=>x.file).join('、'));return false}
    const d=await api('/api/models',{a:'dl',files:miss.map(x=>x.file)});say((d.message||'開始下載')+'：到「⬇ 下載」看進度，下載好再按一次');return false}catch(e){say('✖ '+e.message);toast('✖ '+e.message,6000);return false}}
const stLangs=()=>{const L=LS.get('stlangs',['zh']);return Array.isArray(L)&&L.length?L.filter(k=>ST_LANG[k]):['zh']};
function stPlan(){const L=stLangs(),T=k=>String(LS.get('sttext_'+k,'')).trim(),src=L.find(k=>T(k))||Object.keys(ST_LANG).find(k=>T(k)),tr=LS.get('sttr',true);   // 每種語言：有自己的稿就照稿；沒有就（勾了的話）用第一份稿叫 AI 翻
  return L.map(k=>T(k)?{lang:k,lines:stSplit(T(k),k)}:(tr&&src?{lang:k,lines:stSplit(T(src),src),tr:true}:{lang:k,lines:[]})).filter(m=>m.lines.length)}
function stOpen(){let ov=$('#stOv');if(!ov){ov=document.createElement('div');ov.id='stOv';ov.style.cssText='position:fixed;inset:0;z-index:10050;background:rgba(0,0,0,.6);display:flex;align-items:flex-end;justify-content:center';document.body.appendChild(ov);ov.onclick=e=>{if(e.target===ov)ov.style.display='none'}}ov.style.display='flex';
  const pl=LS.get('stplace','office');
  ov.innerHTML=`<div style="background:var(--card,#151821);border-radius:18px 18px 0 0;padding:14px;width:min(640px,100%);max-height:92vh;overflow:auto"><div class="row" style="align-items:center"><b style="font-size:17px;flex:1">🎤 產品介紹影片</b><button class="pill" id="stX">✕</button></div>
  <div class="mu" style="font-size:12.5px;margin:6px 0">一鍵做完：①合成「你拿著產品」②AI 看著你的稿直接講（聲音和嘴型都是 AI 做的，不用你自己講）③一段一段接成一支。<b>勾好幾種語言＝同一張圖，每種語言各做一支，嘴型照那個語言。</b></div>
  <div class="row" style="gap:8px"><label class="drop" style="flex:1;text-align:center;cursor:pointer;padding:8px"><input type="file" accept="image/*" id="stFp" hidden><div id="stVp">🧑 你的照片<br><span class="mu" style="font-size:12px">全身或上半身、臉清楚（例如在會議室拍的）</span></div></label>
    <label class="drop" style="flex:1;text-align:center;cursor:pointer;padding:8px"><input type="file" accept="image/*" id="stFq" hidden><div id="stVq">📦 產品 render 圖<br><span class="mu" style="font-size:12px">單獨一個、背景乾淨最好</span></div></label></div>
  <div class="psbar"><span class="mu">場景</span><button class="pill ${pl==='keep'?'acc':''}" data-stp="keep">📷 照片原本的地方</button>${Object.entries(ST_PLACE).map(([k,v])=>`<button class="pill ${k===pl?'acc':''}" data-stp="${k}">${v[0]}</button>`).join('')}</div>
  <div class="psbar"><span class="mu">講話影片用</span><button class="pill ${LS.get('steng','face')==='fast'?'acc':''}" data-ste="fast">⚡ 快速（FastH3 8 步，新）</button><button class="pill ${LS.get('steng','face')!=='fast'?'acc':''}" data-ste="face">🙂 穩定（H3 臉穩定）</button></div>
  <div class="psbar"><span class="mu">要做哪些語言（可以多選）</span>${Object.entries(ST_LANG).map(([k,v])=>`<button class="pill ${stLangs().includes(k)?'acc':''}" data-stl="${k}">${v}</button>`).join('')}</div>
  <div id="stTx"></div>
  <label class="row" style="gap:6px;margin-top:6px;font-size:13px"><input type="checkbox" id="stTr" ${LS.get('sttr',true)?'checked':''}> 沒寫稿的語言，用第一份稿讓 AI 自己翻（實驗，可能不準；要準就自己貼那個語言的稿）</label>
  <div id="stInfo" class="mu" style="font-size:12.5px;margin:6px 0"></div>
  <button class="btn" id="stGo" style="width:100%">▶ 一鍵開始</button>
  <div class="mu" style="font-size:12px;margin-top:6px">💡 一段約 4～5 秒，兩句＝約 10 秒。發音不準的話：①稿寫短一點、一句一個意思 ②專有名詞照發音寫（例如「蓋普」不要寫英文縮寫）③那個語言自己貼稿，不要用 AI 翻。之後會再加「先用語音合成念稿、再對嘴」的更準做法。</div></div>`;
  const tx=()=>{$('#stTx').innerHTML=stLangs().map(k=>`<div style="margin-top:8px"><div class="mu" style="font-size:12.5px">${ST_LANG[k]}稿</div><textarea data-stt="${k}" style="width:100%;box-sizing:border-box;min-height:${k===stLangs()[0]?90:56}px" placeholder="${k==='zh'?'例如：大家好！今天要介紹我們最新的產品。它更輕、更快、更耐用。':k==='en'?'e.g. Hi everyone! Today I am excited to show you our brand new product.':k==='ja'?'例：皆さん、こんにちは！今日は新製品をご紹介します。':'예: 안녕하세요! 오늘은 저희 신제품을 소개합니다.'}${k!==stLangs()[0]?'（可以空著＝AI 從第一份稿翻）':''}">${esc(LS.get('sttext_'+k,k==='en'?LS.get('sttext',''):''))}</textarea></div>`).join('');
    $$('[data-stt]',ov).forEach(t=>t.oninput=()=>{LS.set('sttext_'+t.dataset.stt,t.value);info()})};
  const info=()=>{const P=stPlan();$('#stInfo').innerHTML=P.length?P.map(m=>`<div style="margin-top:4px"><b>${ST_LANG[m.lang]}</b>：${m.lines.length} 段（約 ${m.lines.length*5} 秒）${m.tr?'<span style="color:#f0ad4e">　AI 翻譯</span>':''}<br>`+m.lines.map((x,i)=>`<span>${i+1}. ${esc(x)}</span>`).join('<br>')+'</div>').join(''):'先寫稿'};
  ['p','q'].forEach(k=>{const v=k==='p'?'#stVp':'#stVq';$(k==='p'?'#stFp':'#stFq').onchange=e=>{const f=e.target.files[0];if(!f)return;STF[k]=f;$(v).innerHTML=`<img src="${URL.createObjectURL(f)}" style="max-width:100%;max-height:18vh;border-radius:8px">`};if(STF[k])$(v).innerHTML=`<img src="${URL.createObjectURL(STF[k])}" style="max-width:100%;max-height:18vh;border-radius:8px">`});
  $('#stX').onclick=()=>ov.style.display='none';
  ov.querySelectorAll('[data-stp]').forEach(b=>b.onclick=()=>{LS.set('stplace',b.dataset.stp);ov.querySelectorAll('[data-stp]').forEach(x=>x.classList.toggle('acc',x===b))});
  ov.querySelectorAll('[data-stl]').forEach(b=>b.onclick=()=>{let L=stLangs();L=L.includes(b.dataset.stl)?L.filter(x=>x!==b.dataset.stl):L.concat(b.dataset.stl);if(!L.length)L=[b.dataset.stl];LS.set('stlangs',L);ov.querySelectorAll('[data-stl]').forEach(x=>x.classList.toggle('acc',L.includes(x.dataset.stl)));tx();info()});
  $('#stTr').onchange=e=>{LS.set('sttr',e.target.checked);info()};tx();info();
  ov.querySelectorAll('[data-ste]').forEach(b=>b.onclick=()=>{LS.set('steng',b.dataset.ste);ov.querySelectorAll('[data-ste]').forEach(x=>x.classList.toggle('acc',x===b))});
  $('#stGo').onclick=async()=>{const P=stPlan();if(!STF.p||!STF.q)return toast('先選你的照片和產品圖');if(!P.length)return toast('先寫稿');
    const MW=['兩張圖合併（INT8 快）','兩張圖合併（Qwen 快）'].find(n=>GWFS.some(x=>x.name===n))||(GWFS.find(x=>/兩張圖合併/.test(x.name))||{}).name;
    if(LS.get('steng','face')==='fast'&&!(await fhPrep(null)))return toast('⚡ FastH3 還沒準備好（模型下載中或做不了流程）；先選「🙂 穩定」也可以',7000);
    const VW=(LS.get('steng','face')==='fast'?[FH[0]]:['H3 照片動起來（臉穩定）','H3 照片動起來']).find(n=>GWFS.some(x=>x.name===n));if(!MW||!VW)return toast('找不到「兩張圖合併」或「H3 照片動起來」流程（先到設定匯入官方範本）',6000);
    const b=$('#stGo');b.disabled=true;try{const up=async f=>{const bl=await shrink(f);const r=await api('/api/gen_upload',await bl.arrayBuffer(),true);if(!r.ok)throw new Error(r.message||'上傳失敗');return r.img};
      b.textContent='上傳照片中…';const a=await up(STF.p),c=await up(STF.q);const k=LS.get('stplace','office'),pl=k==='keep'?null:(ST_PLACE[k]||ST_PLACE.office);
      const pr=`Put the product from image 2 into the hand of the person in image 1, held naturally at chest height and presented toward the camera with a confident smile${pl?`, and place the person ${pl[1]}`:''}. Keep the person's face, hairstyle, skin tone, body and outfit exactly the same as image 1${pl?'':', and keep the original place, background and lighting of image 1'}. Keep the product exactly the same shape, color, logo and details as image 2, at a realistic size in the hand. Photorealistic.`;
      const r=await api('/api/gen_run',{wf:MW,prompt:pr,neg:'',imgs:[a],slots:[[a],[c]],n:1,params:LS.get('gpar:'+MW,{}),chain:{kind:'stage',wf:VW,multi:P,place:pl?pl[1]:'in the same place as the photo',params:LS.get('gpar:'+VW,{})}});
      if(!r.ok)throw new Error(r.message||'排不進去');ov.style.display='none';toast(`✔ 排好了：先合成圖，再做 ${P.map(m=>ST_LANG[m.lang]+' '+m.lines.length+' 段').join('、')}，每種語言各接成一支（在歷史看進度）`,8000);gJobs&&gJobs()}catch(e){toast('✖ '+e.message,6000)}finally{b.disabled=false;b.textContent='▶ 一鍵開始'}}}
// V0.4.44 📹 實拍影片＋產品、🔄 產品變形：共用的小視窗
function xOv(id,title,body){let ov=$('#'+id);if(!ov){ov=document.createElement('div');ov.id=id;ov.style.cssText='position:fixed;inset:0;z-index:10050;background:rgba(0,0,0,.6);display:flex;align-items:flex-end;justify-content:center';document.body.appendChild(ov);ov.onclick=e=>{if(e.target===ov)ov.style.display='none'}}ov.style.display='flex';
  ov.innerHTML=`<div style="background:var(--card,#151821);border-radius:18px 18px 0 0;padding:14px;width:min(640px,100%);max-height:92vh;overflow:auto"><div class="row" style="align-items:center"><b style="font-size:17px;flex:1">${title}</b><button class="pill" data-xx="1">✕</button></div>${body}</div>`;
  ov.querySelector('[data-xx]').onclick=()=>ov.style.display='none';return ov}
const XF={};
function xPick(ov,key,acc){const inp=ov.querySelector(`[data-xf="${key}"]`),v=ov.querySelector(`[data-xv="${key}"]`);const show=()=>{const f=XF[key];if(f)v.innerHTML=/^video\//.test(f.type)?`<video src="${URL.createObjectURL(f)}#t=0.3" muted playsinline style="max-width:100%;max-height:18vh;border-radius:8px"></video>`:`<img src="${URL.createObjectURL(f)}" style="max-width:100%;max-height:16vh;border-radius:8px">`};inp.accept=acc;inp.onchange=e=>{if(e.target.files[0]){XF[key]=e.target.files[0];show()}};show()}
const xBox=(k,t,sub)=>`<label class="drop" style="flex:1;text-align:center;cursor:pointer;padding:8px;min-width:30%"><input type="file" data-xf="${k}" hidden><div data-xv="${k}">${t}<br><span class="mu" style="font-size:12px">${sub}</span></div></label>`;
const xWf=(L,re)=>L.find(n=>GWFS.some(x=>x.name===n))||(re?(GWFS.find(x=>re.test(x.name))||{}).name:'');
async function xUp(f,raw){const bl=raw?f:await shrink(f);const r=await api('/api/gen_upload',await bl.arrayBuffer(),true);if(!r||!r.ok)throw new Error((r&&r.message)||'上傳失敗');return r.img}
const XMW=()=>xWf(['兩張圖合併（INT8 快）','兩張圖合併（Qwen 快）'],/兩張圖合併/);
function vpOpen(){const ov=xOv('vpOv','📹 實拍影片＋產品放手上',`<div class="mu" style="font-size:12.5px;margin:6px 0">拍的訣竅：手掌攤開或比出拿東西的手勢、手不要動太快、不要被擋住；先拍 3～5 秒（超過 5 秒只用前 5 秒）。</div>
  <div class="row" style="gap:8px">${xBox('vv','🎬 你拍的影片','3～5 秒')}${xBox('vq','📦 產品 render 圖','單獨一個、背景乾淨')}</div>
  <textarea id="vpT" style="width:100%;box-sizing:border-box;min-height:60px;margin-top:8px" placeholder="（可以不寫）怎麼拿：例如「用右手掌心托著，產品正面朝鏡頭」">${esc(LS.get('vptext',''))}</textarea>
  <button class="btn" id="vpGo" style="width:100%;margin-top:8px">▶ 開始（①第一格放產品 ②整支影片換上）</button>
  <div class="mu" style="font-size:12px;margin-top:6px">第②步用「影片換角色」，你之前 5 秒跑過約 16 分鐘。第①步那張圖不滿意，可以在歷史按「再跑一次」換一張，再自己用影片換角色接。</div>`);
  xPick(ov,'vv','video/*');xPick(ov,'vq','image/*');$('#vpT').oninput=e=>LS.set('vptext',e.target.value);
  $('#vpGo').onclick=async()=>{if(!XF.vv||!XF.vq)return toast('先選影片和產品圖');const MW=XMW(),SC=xWf(['🕺 影片換角色（換掉影片裡的人）'],/影片換角色/);if(!MW||!SC)return toast('找不到「兩張圖合併」或「影片換角色」流程',5000);
    const b=$('#vpGo');b.disabled=true;try{b.textContent='上傳影片中…';let v=await xUp(XF.vv,true);const I=await api(U('/api/vframe',{img:v,t:0}));if(!I.ok)throw new Error(I.message||'抽不到第一格');
      if(I.dur>5.2){b.textContent='只取前 5 秒…';const t=await api('/api/vtrim',{img:v,s:0,d:5,f16:true});if(t&&t.ok)v=t.img}
      b.textContent='上傳產品圖…';const q=await xUp(XF.vq),how=$('#vpT').value.trim();
      const pr=`Image 1 is a frame from a real video. Put the product from image 2 into the person's hand in image 1${how?' ('+how+')':', held naturally and presented toward the camera'}. Keep everything else in image 1 exactly the same: the person, face, hair, clothes, hand pose, room, lighting and framing. Keep the product exactly as in image 2 (shape, color, logo, details) at a realistic size and perspective. Photorealistic.`;
      const r=await api('/api/gen_run',{wf:MW,prompt:pr,neg:'',imgs:[I.img],slots:[[I.img],[q]],n:1,params:LS.get('gpar:'+MW,{}),chain:{kind:'vprod',wf:SC,video:v,prompt:'The person is holding the product in their hand during the whole video. Keep the original video background, lighting and camera.',params:LS.get('gpar:'+SC,{})}});
      if(!r.ok)throw new Error(r.message||'排不進去');ov.style.display='none';toast('✔ 排好了：先做第一格（產品放手上），好了自動接著做整支影片（在歷史看進度）',7000);gJobs&&gJobs()}catch(e){toast('✖ '+e.message,6000)}finally{b.disabled=false;b.textContent='▶ 開始（①第一格放產品 ②整支影片換上）'}}}
function mfOpen(){const rev=LS.get('mfrev',false);const ov=xOv('mfOv','🔄 產品在手上展開／折疊',`<div class="mu" style="font-size:12.5px;margin:6px 0">會做 3 個工作：①你拿著「收起來」的產品 ②同一張改成「展開」的產品 ③兩張當首尾幀，中間讓產品變形（H3 首尾幀，有聲音）。</div>
  <div class="row" style="gap:8px;flex-wrap:wrap">${xBox('mp','🧑 你的照片','全身或上半身')}${xBox('mc','📦 收起來的 render','折疊／關閉狀態')}${xBox('mo','📦 展開的 render','展開／打開狀態')}</div>
  <div class="psbar"><span class="mu">方向</span><button class="pill ${rev?'':'acc'}" data-mr="0">收起來 → 展開</button><button class="pill ${rev?'acc':''}" data-mr="1">展開 → 收起來</button></div>
  <textarea id="mfT" style="width:100%;box-sizing:border-box;min-height:60px;margin-top:8px" placeholder="（可以不寫）怎麼變形：例如「兩側板子往外滑開，上蓋往上掀開，中間亮起藍光」">${esc(LS.get('mftext',''))}</textarea>
  <button class="btn" id="mfGo" style="width:100%;margin-top:8px">▶ 開始（3 個工作會自動接著做）</button>`);
  xPick(ov,'mp','image/*');xPick(ov,'mc','image/*');xPick(ov,'mo','image/*');$('#mfT').oninput=e=>LS.set('mftext',e.target.value);
  ov.querySelectorAll('[data-mr]').forEach(b=>b.onclick=()=>{LS.set('mfrev',b.dataset.mr==='1');ov.querySelectorAll('[data-mr]').forEach(x=>x.classList.toggle('acc',x===b))});
  $('#mfGo').onclick=async()=>{if(!XF.mp||!XF.mc||!XF.mo)return toast('三張圖都要選');const MW=XMW(),FW=xWf(['H3 首尾幀生影片'],/首尾幀/);if(!MW||!FW)return toast('找不到「兩張圖合併」或「H3 首尾幀生影片」流程',5000);
    const b=$('#mfGo');b.disabled=true;try{b.textContent='上傳中…';const p=await xUp(XF.mp),c=await xUp(XF.mc),o=await xUp(XF.mo);const how=$('#mfT').value.trim(),rv=LS.get('mfrev',false);
      const p1=`Put the product from image 2 into the hand of the person in image 1, held naturally at chest height and presented toward the camera. Keep the person, face, hair, clothes, room, lighting and framing of image 1 exactly the same. Keep the product exactly as in image 2 (shape, color, logo, details) at a realistic size and perspective. Photorealistic.`;
      const p2=`Image 1 shows a person holding a product. Replace only the product in the person's hand with the product from image 2, which is the same product in its opened, expanded state: same position in the hand, same grip, same scale and perspective. Keep everything else in image 1 exactly identical.`;
      const act=`the product in the person's hand smoothly and mechanically ${rv?'folds and closes from its open state back into its closed compact state':'unfolds and expands from its closed compact state into its fully open state'}${how?', '+how:', parts sliding and rotating precisely into place'}, while the person keeps holding it steady and watches it with a confident smile`;
      const r=await api('/api/gen_run',{wf:MW,prompt:p1,neg:'',imgs:[p],slots:[[p],[c]],n:1,params:LS.get('gpar:'+MW,{}),chain:{kind:'morph1',mwf:MW,open:o,p2,mparams:LS.get('gpar:'+MW,{}),vwf:FW,vp:act,vparams:LS.get('gpar:'+FW,{}),rev:rv}});
      if(!r.ok)throw new Error(r.message||'排不進去');ov.style.display='none';toast('✔ 排好了：①收起來 → ②展開 → ③變形影片，會自動一個接一個做（在歷史看進度）',7000);gJobs&&gJobs()}catch(e){toast('✖ '+e.message,6000)}finally{b.disabled=false;b.textContent='▶ 開始（3 個工作會自動接著做）'}}}
function veOpen(){let ov=$('#veOv');if(!ov){ov=document.createElement('div');ov.id='veOv';ov.style.cssText='position:fixed;inset:0;z-index:10050;background:rgba(0,0,0,.6);display:flex;align-items:flex-end;justify-content:center';document.body.appendChild(ov);ov.onclick=e=>{if(e.target===ov)ov.style.display='none'}}ov.style.display='flex';
  const have=(GWFS||[]).some(x=>x.name===VE_WF);
  ov.innerHTML=`<div style="background:var(--card,#151821);border-radius:16px 16px 0 0;padding:16px;width:min(560px,100%);max-height:85vh;overflow:auto"><b style="font-size:17px">👗 影片換裝</b>
   <p class="mu" style="margin:6px 0 10px;line-height:1.6">影片裡的人、動作、鏡頭、背景都不變，<b>只改你寫的那樣</b>（衣服顏色、款式、加眼鏡、換鞋子…）。放<b>一支影片</b>（先用 5 秒左右；太長按影片下面的「✂ 選片段」），提示詞寫要改什麼（英文效果最好）。這是獨立的流程，跟影片換角色分開。<br>⚠ 模型約 37 GB，3060 會借用記憶體和 SSD，跑比較慢，第一次請先用短的試。</p>
   ${have?'':'<div class="err" style="display:block;margin-bottom:8px">還沒有這個流程：ComfyUI 開著等 1 分鐘會自動做好（ComfyUI 要新版），做好後選它，下面會出現「⬇ 下載缺的模型」</div>'}
   <div class="mu" style="margin-bottom:4px">點一個例子放進提示詞（可以再改）：</div>${VE_EX.map(([t,p],i)=>`<button class="pill" data-ve="${i}" style="margin:3px">${t}</button>`).join('')}
   <div class="row" style="gap:6px;margin-top:12px"><button class="pill" id="veX">取消</button><button class="btn" id="veGo" style="flex:1">✔ 用影片換裝</button></div></div>`;
  $('#veX').onclick=()=>{ov.style.display='none'};let pick=null;ov.querySelectorAll('[data-ve]').forEach(b=>b.onclick=()=>{pick=VE_EX[+b.dataset.ve][1];ov.querySelectorAll('[data-ve]').forEach(x=>x.classList.toggle('acc',x===b))});
  $('#veGo').onclick=()=>{if(!have)return toast('還沒有這個流程：開著 ComfyUI 等 1 分鐘再試',4000);$('#gw').value=VE_WF;LS.set('gwf',VE_WF);gWfInfo();const g=$('#gp');if(g&&pick){g.value=pick;g.dispatchEvent(new Event('input'))}ov.style.display='none';toast('👗 選好了：點最上面「🎬 點這裡選影片」放一支影片，確認提示詞，按「開始」',6000);scrollTo({top:0,behavior:'smooth'})}}
// ---- V0.4.16 👗 衣服庫：衣服照片分類存起來（存在電腦），點一下當參考圖、提示詞空的就填「讓人物換上參考圖的衣服」
async function ofSaveFile(src,f){const c=prompt('存進衣服庫：哪個分類？（'+OF_CATS.join('、')+'，或自己打新的）',LS.get('ofcat','上衣'));if(c===null)return;const cat=c.trim()||'其他';LS.set('ofcat',cat);
  const r=await api('/api/outfits',{op:'file',src,f,cat});toast(r&&r.ok?r.message:'✖ '+((r&&r.message)||'沒存到'),3500)}
const OF_MODES=[['all','整套','讓人物換上參考圖的衣服'],['top','只換上衣','讓人物換上參考圖的上衣，褲子、鞋子不變'],['bottom','只換褲裙','讓人物換上參考圖的褲子或裙子，上衣不變'],['shoes','只換鞋子','讓人物換上參考圖的鞋子'],['acc','加配件','讓人物戴上參考圖的配件（包包、帽子、首飾），衣服不變']];
const OF_CATS=['上衣','褲子裙子','洋裝','外套','制服','泳裝','睡衣','鞋子包包','配件','其他'];let OF={cat:'',q:''};
async function ofOpen(){let ov=$('#ofOv');if(!ov){ov=document.createElement('div');ov.id='ofOv';ov.style.cssText='position:fixed;inset:0;z-index:10050;background:var(--bg,#0d0f14);overflow:auto;padding:calc(10px + env(safe-area-inset-top,0px)) 12px 20px';document.body.appendChild(ov)}ov.style.display='block';
  ov.innerHTML='<div class="mu" style="padding:12px">讀取衣服庫…</div>';const j=await api('/api/outfits');const L=(j&&j.items)||[];const cats=OF_CATS.concat([...new Set(L.map(x=>x.cat))].filter(c=>!OF_CATS.includes(c))).filter(c=>L.some(x=>x.cat===c));const cur=cats.includes(OF.cat)?OF.cat:'';
  ov.innerHTML=`<div class="row" style="gap:6px;align-items:center;margin-bottom:8px"><b style="flex:1;font-size:17px">👗 衣服庫 <span class="mu">${L.length} 件</span></b><button class="pill ${OF.multi?'acc':''}" id="ofMul" title="選 2～3 件（例如上衣＋褲子），拼成一張參考圖">☑ 多選拼一張</button><button class="pill acc" id="ofAdd">📷 加衣服照片</button>${GREF?'<button class="pill" id="ofRef">＋ 現在的參考圖</button>':''}<button class="pill" id="ofX">✕</button></div>
   <div class="row" style="gap:6px;flex-wrap:wrap;margin-bottom:8px"><button class="pill ${cur?'':'acc'}" data-oc="">全部</button>${cats.map(c=>`<button class="pill ${c===cur?'acc':''}" data-oc="${esc(c)}">${esc(c)} <small>${L.filter(x=>x.cat===c).length}</small></button>`).join('')}</div>
   ${cur?`<div class="row" style="gap:6px;margin-bottom:8px"><button class="pill" id="ofRen">✎ 「${esc(cur)}」改名／合併</button><button class="pill" id="ofDelC">🗑 拿掉這個分類（衣服移到「其他」）</button></div>`:''}
   <div class="row" style="gap:6px;flex-wrap:wrap;margin-bottom:8px;align-items:center"><span class="mu">換：</span>${OF_MODES.map(([k,t])=>`<button class="pill ${LS.get('ofmode','all')===k?'acc':''}" data-om="${k}">${t}</button>`).join('')}</div>
   <div class="row" style="gap:6px;margin-bottom:8px"><input id="ofQ" class="gsel" style="flex:1" placeholder="🔎 找名字" value="${esc(OF.q)}"><select id="ofO" class="gsel" style="width:auto">${[['new','新加的在前'],['used','最近用過'],['name','照名字']].map(([k,t])=>`<option value="${k}" ${(OF.o||'new')===k?'selected':''}>${t}</option>`).join('')}</select></div>
   <div id="ofG" style="display:grid;grid-template-columns:repeat(4,1fr);gap:6px">${L.filter(x=>(!cur||x.cat===cur)&&(!OF.q||String(x.name).toLowerCase().includes(OF.q.toLowerCase()))).sort((a,b)=>{const U=LS.get('ofused',{});return OF.o==='used'?(U[b.id]||0)-(U[a.id]||0):OF.o==='name'?String(a.name).localeCompare(String(b.name),'zh-Hant'):(b.t||0)-(a.t||0)}).map(x=>`<div class="ofI" data-id="${x.id}" style="position:relative;border-radius:10px;overflow:hidden;cursor:pointer;aspect-ratio:3/4;background:#111"><img src="${IMGT('inputs/'+x.img)}" loading="lazy" style="width:100%;height:100%;object-fit:cover"><small style="position:absolute;left:0;right:0;bottom:0;background:rgba(0,0,0,.6);padding:2px 4px;font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(x.name)}</small><button data-del="${x.id}" style="position:absolute;top:2px;right:2px;border:0;background:rgba(0,0,0,.55);color:#fff;border-radius:50%;width:24px;height:24px">✕</button><button data-ed="${x.id}" style="position:absolute;top:2px;left:2px;border:0;background:rgba(0,0,0,.55);color:#fff;border-radius:50%;width:24px;height:24px">✎</button></div>`).join('')||'<div class="mu" style="grid-column:1/-1;padding:16px;line-height:1.7">還沒有衣服。按「📷 加衣服照片」選幾張衣服照片（網拍圖、平拍、別人穿的都可以，一次可以選很多張），分類存起來；之後點一下就當參考圖，幫照片裡的人換上。</div>'}</div>
   <input type="file" id="ofF" accept="image/*" multiple style="display:none"><div id="ofM" class="mu" style="margin-top:8px"></div>
   ${OF.multi?`<div style="position:sticky;bottom:0;background:var(--card,#151821);padding:10px;margin-top:8px;border-radius:12px"><label class="row" style="gap:6px;margin-bottom:8px"><input type="checkbox" id="ofAng" ${OF.ang?'checked':''}> 這幾張是同一件衣服的不同角度（正面、側面、背面）</label><button class="btn" id="ofUse" style="width:100%">✔ 用選的 ${(OF.sel||[]).length} 件（拼成一張當參考圖）</button></div>`:''}`;
  ov.querySelectorAll('.ofI').forEach(el=>{if(OF.multi&&(OF.sel||[]).includes(el.dataset.id))el.style.outline='3px solid var(--accent,#8b5cf6)'});
  mas($('#ofG'));$('#ofMul').onclick=()=>{OF.multi=!OF.multi;OF.sel=[];ofOpen()};
  if($('#ofAng'))$('#ofAng').onchange=e=>{OF.ang=e.target.checked};
  if($('#ofUse'))$('#ofUse').onclick=async()=>{const X=(OF.sel||[]).map(id=>L.find(y=>y.id===id)).filter(Boolean);if(X.length<2)return toast('至少選 2 件',2000);   // V0.4.20 拼圖：左右排、同高
    $('#ofUse').disabled=true;$('#ofUse').textContent='拼圖中…';const ims=await Promise.all(X.map(x=>new Promise(r=>{const i=new Image();i.crossOrigin='anonymous';i.onload=()=>r(i);i.onerror=()=>r(null);i.src=IMGU('inputs/'+x.img)})));
    const G=ims.filter(Boolean),H=1024,W=G.reduce((a,i)=>a+Math.round(i.naturalWidth*H/i.naturalHeight),0)+(G.length-1)*16;const c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d');g.fillStyle='#fff';g.fillRect(0,0,W,H);let x0=0;G.forEach(i=>{const w=Math.round(i.naturalWidth*H/i.naturalHeight);g.drawImage(i,x0,0,w,H);x0+=w+16});
    const bl=await new Promise(r=>c.toBlob(r,'image/jpeg',.92));const r=await api('/api/gen_upload',await bl.arrayBuffer(),true);if(!r.ok){toast('✖ 上傳失敗',3000);return ofOpen()}
    if(mxShow()){mxSet('cloth',{img:r.img,part:'衣服',names:OF.ang?'':X.map(x=>x.name).join('＋'),ang:!!OF.ang});OF.multi=false;OF.sel=[];ov.style.display='none';return toast(`👗 ${X.length} ${OF.ang?'個角度':'件'}拼成一張，已經勾上「換衣服」`,4000)}   // V0.4.85
    GREF=r.img;LS.set('gref',GREF);gRef();const g2=$('#gp');if(g2&&(!g2.value.trim()||OF_MODES.some(m=>g2.value.trim()===m[2]))){g2.value=OF.ang?'讓人物換上參考圖的衣服（參考圖裡是同一件衣服的不同角度，照人物的方向畫，只穿這一件）':'讓人物換上參考圖裡的這幾件衣服（'+X.map(x=>x.name).join('＋')+'）';g2.dispatchEvent(new Event('input'))}
    OF.multi=false;OF.sel=[];ov.style.display='none';toast(`👗 ${X.length} 件拼成一張當參考圖了，按「開始」`,4000)};
  const cat=d=>{const v=prompt('存到哪個分類？（'+OF_CATS.join('、')+'，或自己打新的）',d||LS.get('ofcat','上衣'));if(v===null)return null;const c=v.trim()||'其他';LS.set('ofcat',c);return c};
  $('#ofX').onclick=()=>{ov.style.display='none'};   // V0.4.22 分類改名、拿掉
  const mv=async to=>{for(const x of L.filter(y=>y.cat===cur))await api('/api/outfits',{op:'edit',id:x.id,cat:to});OF.cat=to;ofOpen()};
  if($('#ofRen'))$('#ofRen').onclick=()=>{const n=prompt(`「${cur}」改成什麼？（打已經有的分類＝合併過去）`,cur);if(n&&n.trim()&&n.trim()!==cur)mv(n.trim())};
  if($('#ofDelC'))$('#ofDelC').onclick=()=>{if(confirm(`拿掉「${cur}」這個分類？裡面的衣服移到「其他」（不會刪掉）`))mv('其他')};$('#ofO').onchange=e=>{OF.o=e.target.value;ofOpen()};ov.querySelectorAll('[data-om]').forEach(b=>b.onclick=()=>{LS.set('ofmode',b.dataset.om);ofOpen()});ov.querySelectorAll('[data-oc]').forEach(b=>b.onclick=()=>{OF.cat=b.dataset.oc;ofOpen()});
  {const q=$('#ofQ');let tm=0;q.oninput=()=>{clearTimeout(tm);tm=setTimeout(()=>{OF.q=q.value.trim();ofOpen().then(()=>{const q2=$('#ofQ');if(q2){q2.focus();q2.setSelectionRange(q2.value.length,q2.value.length)}})},350)}}
  if($('#ofRef'))$('#ofRef').onclick=async()=>{const n=prompt('這件衣服叫什麼？','衣服');if(n===null)return;const c=cat();if(c===null)return;const r=await api('/api/outfits',{op:'save',img:GREF,name:n.trim()||'衣服',cat:c});toast(r.message||'',3000);ofOpen()};
  $('#ofAdd').onclick=()=>pickUp($('#ofF'));
  $('#ofF').onchange=async()=>{const fs=[...$('#ofF').files];if(!fs.length)return;const c=cat();if(c===null)return;let ok=0,bad=0;
    for(let i=0;i<fs.length;i++){$('#ofM').textContent=`上傳 ${i+1}／${fs.length}…`;try{const bl=await shrink(fs[i]),r=await api('/api/gen_upload',await bl.arrayBuffer(),true);if(!r.ok)throw 0;const s=await api('/api/outfits',{op:'save',img:r.img,name:fs[i].name.replace(/\.[^.]+$/,'').slice(0,30),cat:c});if(!s.ok)throw 0;ok++}catch(e){bad++}}
    toast(`👗 存進「${c}」${ok} 件${bad?'，失敗 '+bad:''}`,4000);OF.cat=c;ofOpen()};
  $('#ofG').onclick=async e=>{const d=e.target.closest('[data-del]'),ed=e.target.closest('[data-ed]');
    if(d){e.stopPropagation();if(!confirm('從衣服庫刪掉這件？'))return;await api('/api/outfits',{op:'del',id:d.dataset.del});return ofOpen()}
    if(ed){e.stopPropagation();const x=L.find(y=>y.id===ed.dataset.ed);const n=prompt('名字',x.name);if(n===null)return;const c=cat(x.cat);if(c===null)return;await api('/api/outfits',{op:'edit',id:x.id,name:n.trim()||x.name,cat:c});return ofOpen()}
    const it=e.target.closest('.ofI');if(!it)return;const x=L.find(y=>y.id===it.dataset.id);if(!x)return;
    if(OF.multi){OF.sel=OF.sel||[];const k=OF.sel.indexOf(x.id);if(k>=0)OF.sel.splice(k,1);else if(OF.sel.length<3)OF.sel.push(x.id);else return toast('最多 3 件',1500);it.style.outline=OF.sel.includes(x.id)?'3px solid var(--accent,#8b5cf6)':'';const u=$('#ofUse');if(u)u.textContent=`✔ 用選的 ${OF.sel.length} 件（拼成一張當參考圖）`;return}
    {const U=LS.get('ofused',{});U[x.id]=Date.now();LS.set('ofused',U)}
    if(mxShow()){const pm={all:'衣服',top:'上衣',bottom:'下身（褲子或裙子）',shoes:'鞋子',acc:'包包和配件'}[LS.get('ofmode','all')]||'衣服';mxSet('cloth',{img:x.img,part:pm,names:'',ang:false});ov.style.display='none';return toast(`👗 「${x.name}」放好了，已經勾上「換衣服」`,3500)}   // V0.4.85
    GREF=x.img;LS.set('gref',GREF);gRef();const g=$('#gp'),om=(OF_MODES.find(m=>m[0]===LS.get('ofmode','all'))||OF_MODES[0]);if(g&&(!g.value.trim()||OF_MODES.some(m=>g.value.trim()===m[2]))){g.value=om[2];g.dispatchEvent(new Event('input'))}
    ov.style.display='none';toast(`👗 用「${x.name}」當參考圖：按「開始」就幫照片裡的人換上`,4500)}}
async function psDetect(nm0){const nm=typeof nm0==='string'?nm0:(GIMGS||[]).find(x=>typeof x==='string'&&x&&!ISV(x));if(!nm)return toast('先在「🎨 生圖」放一張照片，再按偵測',4000);
  const b=$('#psDet');if(b){b.disabled=true;b.textContent='🔍 抓骨架中…（ComfyUI）'}let j=null;try{j=await api(U('/api/posedet',{img:nm}))}catch(e){}
  if(b){b.disabled=false;b.textContent='🔍 偵測原圖姿勢'}
  if(!j||!j.ok){toast('✖ '+((j&&j.message)||'連不到電腦'),6000);if(j&&j.need){setTimeout(()=>{if(confirm('要現在到「設定 → 🧩 裝節點」安裝嗎？')){psClose();S.stab='set';S.scat='nodes';LS.set('stab','set');LS.set('scat','nodes');CUR='set';LS.set('tab','set');tabs();show()}},300)}return}
  if(j.people&&j.people.length>1){const k=prompt(`照片裡有 ${j.people.length} 個人（照大小排，1＝最大的那個），要第幾個？`,'1');if(k===null)return;const x=j.people[Math.max(0,Math.min(j.people.length-1,(parseInt(k)||1)-1))];if(x&&x.ok)j=x}   // V0.4.20
  PS.yaw=0;PS.pitch=0;PS.vz=1;PS.vx=0;PS.vy=0;PS.gnd=false;const F=psFromKps(j),K=j.kps;const im=new Image();im.src=IMGT('inputs/'+nm);PS.bg={cw:F.cw,ch:F.ch,im,nm};PS.bgOn=true;im.onload=()=>psDraw();
  PS.P=F.P;PS.X=F.X;PS.sel=-1;psPaint();toast(`🔍 抓到 ${K.filter(q=>q[2]>0).length} 個關節（已疊原圖、先關掉「腳貼地」）：拖關節微調`,5000)}
function psClose(){const o=$('#psOv');if(o)o.remove()}
function psOpen(){psClose();if(!PS.P)psReset('🧍 站好');const o=document.createElement('div');o.id='psOv';document.body.appendChild(o);psPaint()}
function psPaint(){const o=$('#psOv');if(!o)return;const s=PS.src;
  o.innerHTML=`<div class="pshd"><b>🦴 擺姿勢</b><select id="psS" class="gsel">${PS_SRC.map(([k,n])=>`<option value="${k}" ${k===s?'selected':''}>${n}</option>`).join('')}</select><button class="pill" id="psX">✕</button></div><div id="psB"></div>`;
  $('#psX').onclick=psClose;$('#psS').onchange=e=>{PS.src=e.target.value;LS.set('psrc',PS.src);psPaint()};const B=$('#psB');
  if(s==='lib'){psLib();return}
  const up=`<button class="btn" id="psUp" style="margin-top:10px">📎 選剛存的姿勢圖</button><input type="file" id="psF" accept="image/*" style="display:none">`;
  if(s==='m'){B.innerHTML=`<div class="mu" style="margin:4px 0 6px;font-size:12.5px">從<b style="color:#a78bfa">紫色關節</b>旁邊拖就可以，不用壓在點上；懶得拖就點下面的動作範本。下面先選「拖關節往哪」就只會往那個方向動（右下角小圖示＝現在的左右／上下／前後）。<b>單指拖空白</b>＝轉視角、<b>雙指</b>＝捏合縮放＋一起移動；電腦：左鍵轉、右鍵移、滾輪縮放。</div>
    <canvas id="psC" width="${PS.bg?PS.bg.cw:720}" height="${PS.bg?PS.bg.ch:900}" style="width:100%;max-height:58vh;object-fit:contain;background:radial-gradient(#1b2230,#0b0f14);border-radius:14px;touch-action:none"></canvas>
    <div class="psbar"><span class="mu">視角</span>${[['f','正面'],['s','側面'],['b','背面'],['t','俯視'],['o','斜看']].map(([k,t])=>`<button class="pill" data-vw="${k}">${t}</button>`).join('')}<button class="pill" id="psZ0" title="放大、移動回原位">⟲ 歸位</button></div>
    <div class="psbar"><span class="mu">拖關節往</span>${[['','✋ 自由'],['x','↔ 左右'],['y','↕ 上下'],['z','⤢ 前後']].map(([k,t])=>`<button class="pill ${(PS.lock||'')===k?'acc':''}" data-lk="${k}" ${k?`style="border-color:${PS_AX[k][1]}"`:''}>${t}</button>`).join('')}</div>
    <div id="psWarn" style="color:#f0ad4e;font-size:13px;margin-top:6px"></div>
    <div class="row" style="gap:8px;align-items:center;margin:6px 0"><span class="mu">轉身</span><input type="range" id="psYaw" min="-180" max="180" value="${Math.round(PS.yaw*57.3)}" style="flex:1"><span class="mu">俯視</span><input type="range" id="psPit" min="-85" max="85" value="${Math.round(-PS.pitch*57.3)}" style="width:28%"></div>
    <details class="psgrp" open><summary>🧍 動作範本</summary><div class="row" style="gap:6px;flex-wrap:wrap">${Object.keys(PS_PRE).map(k=>`<button class="pill" data-pp="${k}">${k}</button>`).join('')}<label class="pill" style="white-space:nowrap"><input type="checkbox" id="psGd" ${PS.gnd?'checked':''}> 🦶 腳貼地</label><label class="pill" style="white-space:nowrap"><input type="checkbox" id="psKn" ${LS.get('pskn',true)?'checked':''}> 🦵 拖膝蓋時腳不動</label><button class="pill" id="psVf" title="生圖照片裡的影片，抽某一秒的畫面來偵測姿勢">🎞 從影片抽一格</button><button class="pill acc" id="psLib">📚 骨架庫</button><button class="pill" id="psSv">💾 存進骨架庫</button><button class="pill acc" id="psDet" title="用 ComfyUI 的 DWPose 從生圖的第一張照片抓動作">🔍 偵測原圖姿勢</button>${PS.bg&&PS.bg.im?`<label class="pill" style="white-space:nowrap"><input type="checkbox" id="psBgOn" ${PS.bgOn?'checked':''}> 🖼 疊原圖</label><button class="pill" id="psBgX">✕ 不用原圖</button>`:''}</div>
</details>
    <details class="psgrp"><summary>✋ 手、頭、體型、復原</summary><div class="row" style="gap:6px;flex-wrap:wrap;margin-bottom:6px"><select id="psPrm" class="gsel" style="width:100%" title="提示詞空的時候自動填哪一種寫法">${[['short','提示詞：讓人物擺出參考圖姿勢'],['wf','提示詞：圖一照圖二姿態（你的工作流寫法）']].map(([k,t])=>`<option value="${k}" ${LS.get('psprm','short')===k?'selected':''}>${t}</option>`).join('')}</select><button class="pill" id="psUn" title="復原">↶ 復原</button><button class="pill" id="psRe" title="重做">↷ 重做</button><button class="pill" id="psMir" title="左右翻轉">⇋ 鏡像</button>
      <span class="mu" style="align-self:center">手：</span>${PS_HANDS.map(([k,t])=>`<button class="pill" data-hd="${k}">${t}</button>`).join('')}
      <span class="mu" style="align-self:center">體型：</span>${[['m','男'],['f','女'],['k','小孩']].map(([k,t])=>`<button class="pill" data-bd="${k}">${t}</button>`).join('')}
      <span class="mu" style="align-self:center">頭：</span>${[['l','👈 看左'],['r','👉 看右'],['u','⬆ 抬頭'],['d','⬇ 低頭'],['0','正前方']].map(([k,t])=>`<button class="pill" data-hh="${k}">${t}</button>`).join('')}</div></details>
    <button class="btn" id="psGo" style="margin-top:10px;width:100%">✔ 用這個姿勢</button>`;
    const c=$('#psC');psDraw();
    $('#psYaw').oninput=e=>{PS.yaw=e.target.value/57.3;psDraw()};$('#psPit').oninput=e=>{PS.pitch=-e.target.value/57.3;psDraw()};
    B.querySelectorAll('[data-vw]').forEach(b=>b.onclick=()=>{const V={f:[0,0],s:[-1.5708,0],b:[3.1416,0],t:[0,-1.3],o:[-.6,-.5]}[b.dataset.vw];PS.yaw=V[0];PS.pitch=V[1];syncS();psDraw()});   // V0.4.30 一鍵視角
    B.querySelectorAll('[data-lk]').forEach(b=>b.onclick=()=>{PS.lock=b.dataset.lk;LS.set('pslock',PS.lock);B.querySelectorAll('[data-lk]').forEach(x=>x.classList.toggle('acc',x===b));psDraw()});
    B.querySelectorAll('[data-pp]').forEach(b=>b.onclick=()=>{psSnap();psReset(b.dataset.pp);psDraw()});
    B.querySelectorAll('[data-hd]').forEach(b=>b.onclick=()=>{psSnap();psHands(b.dataset.hd);psDraw()});B.querySelectorAll('[data-hh]').forEach(b=>b.onclick=()=>{psSnap();psHead(b.dataset.hh);psDraw()});B.querySelectorAll('[data-bd]').forEach(b=>b.onclick=()=>{psSnap();psBody(b.dataset.bd);psDraw()});
    $('#psPrm').onchange=e=>LS.set('psprm',e.target.value);$('#psUn').onclick=()=>psUndo(1);$('#psRe').onclick=()=>psUndo(-1);$('#psMir').onclick=()=>{psSnap();psMirror();psDraw()};
    $('#psDet').onclick=()=>psDetect();$('#psVf').onclick=async()=>{const v=(GIMGS||[]).find(x=>typeof x==='string'&&ISV(x));if(!v)return toast('先在「🎨 生圖」放一支影片（⬇ 下載的影片可以按「🕺 當跳舞影片」），再按這顆',5000);   // V0.4.21
      const t=prompt('要影片第幾秒的動作？（例如 2.5）',LS.get('psvt','1'));if(t===null)return;LS.set('psvt',t);toast('🎞 抽畫面中…',2000);const r=await api(U('/api/vframe',{img:v,t:parseFloat(t)||0}));if(!r||!r.ok)return toast('✖ '+((r&&r.message)||'抽不到'),4000);psDetect(r.img)};$('#psLib').onclick=()=>{PS.src='lib';LS.set('psrc','lib');psPaint()};$('#psSv').onclick=async()=>{const n=prompt('這個姿勢叫什麼？','我的姿勢');if(n===null)return;const c=psCatPick();if(c===null)return;const cw=PS.bg?PS.bg.cw:720,ch=PS.bg?PS.bg.ch:900;const j=await psSave(PS.P,cw,ch,n.trim()||'姿勢',c,PS.bg&&PS.bg.nm||'',PS.X);toast(j.ok?j.message:'✖ '+(j.message||'沒存到'),3500)};if($('#psBgOn')){$('#psBgOn').onchange=e=>{PS.bgOn=e.target.checked;psDraw()};$('#psBgX').onclick=()=>{PS.bg=null;psPaint()}}
    const pt=e=>{const r=c.getBoundingClientRect(),sc=Math.min(r.width/c.width,r.height/c.height),ox=(r.width-c.width*sc)/2,oy=(r.height-c.height*sc)/2;return [(e.clientX-r.left-ox)/sc,(e.clientY-r.top-oy)/sc]};
    const syncS=()=>{$('#psYaw').value=Math.round(PS.yaw*57.3);$('#psPit').value=Math.round(-PS.pitch*57.3)},wrap=y=>y>Math.PI?y-2*Math.PI:y<-Math.PI?y+2*Math.PI:y;
    const two=()=>{const [A,B]=[...PS.ptr.values()];return {d:Math.hypot(A.x-B.x,A.y-B.y)||1,a:Math.atan2(B.y-A.y,B.x-A.x),mx:(A.x+B.x)/2,my:(A.y+B.y)/2}};
    const sc=()=>{const r=c.getBoundingClientRect();return Math.max(c.width/r.width,c.height/r.height)};
    // V0.4.02 手勢：手機＝單指拖空白平移、雙指捏合縮放＋扭轉轉身（雙指上下＝俯視）；電腦＝左鍵拖空白轉、右鍵/中鍵拖平移、滾輪縮放
    c.oncontextmenu=e=>e.preventDefault();
    c.onwheel=e=>{e.preventDefault();PS.vz=Math.max(.3,Math.min(6,PS.vz*(e.deltaY>0?.89:1.12)));psDraw()};
    c.onpointerdown=e=>{c.setPointerCapture(e.pointerId);PS.ptr.set(e.pointerId,{x:e.clientX,y:e.clientY});
      if(PS.ptr.size===2){if(PS.sel>=0)psGround();PS.sel=-1;PS.orb=null;PS.pan=null;PS.g2={...two(),vz:PS.vz,vx:PS.vx,vy:PS.vy};return}
      if(PS.ptr.size>2)return;
      const [x,y]=pt(e),Q=PS.P.map(p=>psProj(p,c.width,c.height,PS));let bi=-1,bd=1e9;Q.forEach((q,i)=>{if(i>13)return;const d=Math.hypot(q[0]-x,q[1]-y);if(d<bd){bd=d;bi=i}});
      const mouse=e.pointerType==='mouse';
      if(mouse&&e.button!==0){PS.pan={x:e.clientX,y:e.clientY,vx:PS.vx,vy:PS.vy};return}   // V0.4.30 右鍵／中鍵拖＝移動畫面
      if(bd>95){PS.orb={x:e.clientX,y:e.clientY,yaw:PS.yaw,pit:PS.pitch};return}             // 單指／左鍵拖空白＝轉視角（手機、電腦一樣）
      psSnap();PS.sel=bi;PS.d0=[x,y];PS.q0=[Q[bi][0]-x,Q[bi][1]-y];PS.p0=PS.P[bi].slice();PS.axWarn=false;psDraw()};
    c.onpointermove=e=>{if(!PS.ptr.has(e.pointerId))return;PS.ptr.set(e.pointerId,{x:e.clientX,y:e.clientY});
      if(PS.g2&&PS.ptr.size===2){const g=PS.g2,t=two(),k=sc();PS.vz=Math.max(.3,Math.min(6,g.vz*t.d/g.d));PS.vx=g.vx+(t.mx-g.mx)*k;PS.vy=g.vy+(t.my-g.my)*k;psDraw();return}   // V0.4.30 雙指＝捏合縮放＋一起移動畫面（不再扭轉轉身，免得亂轉）
      if(PS.pan){const k=sc();PS.vx=PS.pan.vx+(e.clientX-PS.pan.x)*k;PS.vy=PS.pan.vy+(e.clientY-PS.pan.y)*k;psDraw();return}
      if(PS.orb){const o=PS.orb;PS.yaw=wrap(o.yaw+(e.clientX-o.x)*.01);PS.pitch=Math.max(-1.5,Math.min(1.5,o.pit-(e.clientY-o.y)*.01));syncS();psDraw();return}   // 手指往右＝人跟著往右轉；往下拖＝從上面看
      if(PS.sel<0)return;const [x,y]=pt(e),i=PS.sel,q=psProj(PS.P[i],c.width,c.height,PS);let t=psUnproj(x+PS.q0[0],y+PS.q0[1],q[2],c.width,c.height);const pa=PS_PAR[i];
      if(PS.lock&&PS.p0){const d=PS_AX[PS.lock][0],a0=psProj(PS.p0,c.width,c.height,PS),a1=psProj(PS.p0.map((v,k)=>v+d[k]*10),c.width,c.height,PS),ux=a1[0]-a0[0],uy=a1[1]-a0[1],L2=ux*ux+uy*uy;   // V0.4.30 鎖方向：滑動量投影到那個軸在畫面上的方向
        PS.axWarn=L2<9;if(PS.axWarn){psDraw();return}const m=((x-PS.d0[0])*ux+(y-PS.d0[1])*uy)/L2*10;t=PS.p0.map((v,k)=>v+d[k]*m)}
      let np=t;if(pa>=0&&i!==8&&i!==11){const P0=PS.P[pa],L=Math.hypot(...PS.P[i].map((v,k)=>v-P0[k])),d=t.map((v,k)=>v-P0[k]),n=Math.hypot(...d)||1;np=P0.map((v,k)=>v+d[k]/n*L)}
      const dl=np.map((v,k)=>v-PS.P[i][k]);if((i===9||i===12)&&LS.get('pskn',true)){const A=PS.P[i+1],L=Math.hypot(...PS.P[i].map((v,k)=>v-A[k])),d=np.map((v,k)=>A[k]-v),n=Math.hypot(...d);PS.P[i]=np;if(n>.01)PS.P[i+1]=np.map((v,k)=>v+d[k]/n*L);psDraw();return}   // V0.5.03 拖膝蓋：腳留在原地（小腿長度不變，拉太遠才被帶著走）
      const mv=i===1?[...Array(18).keys()]:[i,...psKids(i)];for(const j of mv)PS.P[j]=PS.P[j].map((v,k)=>v+dl[k]);psDraw()};
    c.onpointerup=c.onpointercancel=e=>{PS.ptr.delete(e.pointerId);if(PS.sel>=0)psGround();PS.sel=-1;PS.orb=null;PS.pan=null;if(PS.ptr.size<2)PS.g2=null;psDraw()};
    $('#psZ0').onclick=()=>{PS.vz=1;PS.vx=0;PS.vy=0;psDraw()};
    $('#psKn').onchange=e=>LS.set('pskn',e.target.checked);
    $('#psGd').onchange=e=>{PS.gnd=e.target.checked;LS.set('psgnd',PS.gnd?'1':'0');psGround();psDraw()};
    $('#psGo').onclick=()=>(PS.bg?psOpenPose(Math.round(1024*PS.bg.cw/Math.max(PS.bg.cw,PS.bg.ch)),Math.round(1024*PS.bg.ch/Math.max(PS.bg.cw,PS.bg.ch))):psOpenPose(768,1024)).toBlob(b=>psUse(b,'手機 3D 人偶'),'image/png');return}
  if(s==='ope'){const u='https://zhuyu1997.github.io/open-pose-editor/';
    B.innerHTML=`<div class="snote" style="line-height:1.7">${s==='ope'?'3D 人偶，選關節用手指轉；擺好按它的「Generate」→ 存「OpenPose」那張圖到手機。':''}<br>存好後按下面「📎 選剛存的姿勢圖」。</div>${`<iframe id="psFr" src="${u}" allow="fullscreen; clipboard-write" style="width:100%;height:62vh;border:0;border-radius:12px;background:#fff;margin-top:8px"></iframe>${up}<div class="row" style="gap:6px;margin-top:6px;flex-wrap:wrap"><button class="pill" id="psFs">⛶ 全螢幕</button><a class="pill" href="${u}" target="_blank" rel="noopener">看到「拒絕連線」或一片空白？改用新分頁開 ↗</a></div>`}`;   // V0.4.03 直接在 App 裡開
    if($('#psFr')){const f=$('#psFr');$('#psFs').onclick=()=>{const fs=f.style.position==='fixed';Object.assign(f.style,fs?{position:'',inset:'',height:'62vh',zIndex:'',borderRadius:'12px',margin:'8px 0 0'}:{position:'fixed',inset:'0',height:'100%',zIndex:'10060',borderRadius:'0',margin:'0'});$('#psFs').textContent=fs?'⛶ 全螢幕':'✕ 離開全螢幕';if(!fs){$('#psFs').style.cssText='position:fixed;z-index:10061;top:calc(8px + env(safe-area-inset-top,0px));right:8px'}else $('#psFs').style.cssText=''}}}
  const u2=$('#psUp');if(u2){u2.onclick=()=>$('#psF').click();$('#psF').onchange=async()=>{const f=$('#psF').files[0];if(!f)return;psUse(await shrink(f),PS_SRC.find(x=>x[0]===s)[1])}}}
function show(){{const b=document.getElementById('igsb');if(b)b.style.display=CUR==='gen'?'':'none'}if(CUR!==SHOWN){if(SHOWN&&!NAVBK&&TSTACK[TSTACK.length-1]!==SHOWN){TSTACK.push(SHOWN);if(TSTACK.length>20)TSTACK.shift()}SHOWN=CUR}clearInterval(TIMER);if(CUR!=='hist'){HSEL=null;const b=$('#hsb');if(b)b.remove()}const t=TABS.find(x=>x[0]===CUR)||TABS[0];t[2]();TIMER=setInterval(()=>{if(!document.hidden)t[2](true)},2000)}

// ================= 🎨 生圖：選照片 → 打提示詞 → （調參數）→ 開始；電腦上的 ComfyUI 跑完結果自動出現在下面
let GLINE={},GSI=LS.get('gslots',[]),GSF=[],GACT=null,GIMGS=LS.get('gimgs',LS.get('gimg','')?[LS.get('gimg','')]:[]),GFILES=[],GWFS=[],GLAST='',GMP=2,GDEF=[],GOFF=0,GJ=[];
const GST={wait:['⏳ 排隊中','var(--orange)'],run:['▶ 生成中','var(--blue)'],done:['✔ 完成','var(--green)'],fail:['✖ 失敗','var(--red)'],stop:['⏹ 已取消','var(--sub)']};
const H3SK="Scene: (整體：地點、時間、人物外觀、氣氛。英文寫效果最好)\nShot 1 (0.00s): (畫面和動作), (鏡頭：close-up / medium shot / wide shot，slow push-in / handheld …).\nShot 2 (2.50s): The camera cuts to (新的畫面). (人物) says in Chinese, softly: \"我們走吧。\"\noverall_soundscape: (環境聲、音效，例如 rain on the window, footsteps)\nnon_diegetic_music: (配樂，例如 soft piano melody；不要配樂寫 N/A)";
const IMGU=f=>U('/api/img',{f});const IMGT=f=>U('/api/img',{f,w:480});const FTAG=n=>{const m=/_f(\d{4,})\.\w+$/.exec(String(n||''));return m?`<span class="ftag">🎞 第 ${+m[1]} 格</span> `:''};const ISV=f=>/\.(mp4|mov|webm|mkv|m4v)$/i.test(String(f||''));
const fmtT=s=>{s=Math.max(0,Math.round(+s||0));const h=Math.floor(s/3600),m=Math.floor(s%3600/60),x=s%60;return h?`${h}:${String(m).padStart(2,'0')}:${String(x).padStart(2,'0')}`:`${m}:${String(x).padStart(2,'0')}`};
const SNOW=()=>Date.now()/1000+GOFF;
// 每秒更新畫面上的計時（不用等下一次問電腦）
// ---- 進度條：一直都在（還沒開始跑＝0%）。有以前的時間紀錄 → 照時間每秒往前走；沒有 → 照節點＋步數
// V0.2.86 正在跑的時候顯示 ComfyUI 的即時預覽（ComfyUI 有開預覽才有；沒有就不顯示）
setInterval(()=>{if(document.hidden)return;$$('img.gpv[data-pv]').forEach(im=>{const u=U('/api/gen_prev',{id:im.dataset.pv,t:Date.now()});fetch(u,{headers:{'x-app-token':TOK}}).then(r=>r.status===200?r.blob():null).then(b=>{if(!b)return;const o=GPVU[im.dataset.pv];GPVU[im.dataset.pv]=URL.createObjectURL(b);$$(`img.gpv[data-pv="${im.dataset.pv}"]`).forEach(x=>{x.src=GPVU[im.dataset.pv];x.style.display=''});if(o)setTimeout(()=>URL.revokeObjectURL(o),5000)}).catch(()=>{})})},2500);const GPVU={};
// V0.3.08 失敗原因白話＋下一步
function gFailTip(m){m=String(m||'');const T=[[/out of memory|OOM|記憶體不足|CUDA error|allocate/i,'顯示卡記憶體不夠：畫質改 ⚡ 快、影片改短一點（3～4 秒）再跑；或先關掉電腦上其他吃顯卡的程式'],
  [/連不到|ComfyDown|Connection|refused/i,'電腦上的 ComfyUI 沒開或當掉了：打開 Comfy Desktop，工作會自動接著跑'],
  [/沒有這些節點|自訂節點/,'ComfyUI 少了這個流程要的節點：更新 ComfyUI，或到 設定 → 流程 重抓範本'],[/超過 \d+ 分鐘/,'跑太久被停掉：影片改短、畫質改快，或到 設定 → ComfyUI 把逾時調長'],[/照片不見了/,'照片被刪掉了：重新選一次']];
  const t=T.find(([re])=>re.test(m));return t?`<div class="mu" style="font-size:12.5px;margin-top:2px">💡 ${t[1]}</div>`:''}
function gBar(j){const p=j.prog||0,est=j.est&&j.est.sec&&j.prog_how==='time'?j.est.sec:'';
  return `<div class="gpbw"><div class="pg gpb" data-pts="${j.t_start||''}" data-pest="${est}"><i style="width:${p}%"></i></div><b class="gpp">${j.t_start?Math.round(p)+'%':'準備中'}</b></div>`}
setInterval(()=>{$$('.gpb[data-pest]').forEach(e=>{const ts=+e.dataset.pts,es=+e.dataset.pest;if(!ts||!es)return;const p=Math.min(99,(SNOW()-ts)/es*100);e.firstElementChild.style.width=p+'%';const t=e.nextElementSibling;if(t)t.textContent=Math.round(p)+'%'})},1000);
setInterval(()=>{$$('[data-ts]').forEach(e=>{const t=SNOW()-(+e.dataset.ts);let x='⏱ '+fmtT(t);const es=+e.dataset.est;
  if(es){x+=` ／ 預估 ${fmtT(es)}`;x+=t<es?`（還剩約 ${fmtT(es-t)}）`:'（比預估久）'}e.textContent=x})},1000);
function gWf(){return GWFS.find(x=>x.name===$('#gw').value)||{}}
// 最近用過的流程：一鍵切換
function gWq(){const b=$('#gwq');if(!b)return;const cur=$('#gw').value,H=LS.get('gwf_hist',[]).filter(n=>GWFS.some(w=>w.name===n)&&n!==cur&&gKindOf(n)===GKIND).slice(0,4);
  b.innerHTML=H.length?'<span class="mu">最近用：</span>'+H.map(n=>`<button class="gpc" data-gwq="${esc(n)}">${esc(n)}</button>`).join(''):'';
  b.onclick=e=>{const x=e.target.closest('[data-gwq]');if(!x)return;$('#gw').value=x.dataset.gwq;gWfInfo()}}
// V0.2.37 最上面四個模式（你最常做的四件事）：🎨 改一張圖／🧩 兩張圖合併／🎬 照片變影片／🎞 首尾幀影片；點了自動選好流程，下面只顯示這個模式用得到的東西
const MPW='兩張圖合併＋擺姿勢（Qwen 2.1）';   // V0.5.02 兩張圖合併時勾了「擺姿勢」就用這套（圖三＝骨架）
const GMODES=[['edit','🎨','改一張圖',['GROK 改圖（INT8 快）','Qwen 2.1 Turbo 改圖']],['merge','🧩','兩張圖合併',['兩張圖合併（Qwen 2.1 省顯存）','兩張圖合併（INT8 快）','兩張圖合併（Qwen 快）','兩張圖合併（FLUX 3 最小）',MPW,'三張圖合併（人物＋衣服＋場景）','兩張圖合併']],
 ['vid','🎬','照片變影片',['H3 照片動起來','H3 照片動起來（臉穩定）','H3 照片動起來（臉穩定＋聲音）','H3 圖生影片']],['fl','🎞','首尾幀影片',['H3 首尾幀生影片']]];
// V0.4.94 🧪 同樣功能的幾套，一次各跑一遍比速度和顯存
const MALL=['兩張圖合併（INT8 快）','兩張圖合併（Qwen 2.1 省顯存）','兩張圖合併（FLUX 3 最小）'],mAll=()=>MALL.filter(n=>GWFS.some(x=>x.name===n)),
 MNOTE={'兩張圖合併（Qwen 2.1 省顯存）':'🪶 Qwen 2.1：3 個模型約 14 GB。⚠ 研究用，不能商用','兩張圖合併（FLUX 3 最小）':'🪶 FLUX 3 Klein：3 個模型約 11 GB，最小。第一次要先在 Hugging Face 同意授權。年收入 500 萬美元以下可商用'};
const gModeOf=n=>(GMODES.find(m=>m[3].includes(n))||[''])[0];
function gMode(){const box=$('#gmode');if(!box||!GWFS.length)return;const cur=gModeOf($('#gw').value),has=m=>m[3].some(n=>GWFS.some(w=>w.name===n));
  {const ML=GMODES.filter(m=>GMK[m[0]]===GKIND);box.style.gridTemplateColumns=`repeat(${ML.length||1},1fr)`;box.innerHTML=ML.map(m=>`<button class="gmo ${m[0]===cur?'on':''} ${has(m)?'':'off'}" data-gm="${m[0]}"><span>${m[1]}</span><b>${m[2]}</b></button>`).join('')}
  box.onclick=e=>{const b=e.target.closest('[data-gm]');if(!b)return;const m=GMODES.find(x=>x[0]===b.dataset.gm),av=m[3].filter(n=>GWFS.some(w=>w.name===n));
    if(!av.length){const T={fl:['video_minimax_h3_i2v','H3 首尾幀生影片'],vid:['video_minimax_h3_i2v','H3 照片動起來']}[m[0]];if(!T)return toast('還沒有這個模式的流程',4000);
      if(!confirm(`「${m[2]}」的流程還沒做好。\n現在從你 ComfyUI 裡的官方範本做一個？（ComfyUI 要開著；模型沒有的話會再提示下載）`))return;toast('從範本做流程中…',15000);
      api(U('/api/gen_tpl',{tpl:T[0],name:T[1]}),{}).then(async r=>{toast(r.message||(r.ok?'好了':'失敗'),5000);if(r.ok){LS.set('gwf',T[1]);show()}});return}
    const last=LS.get('gmode_wf:'+m[0],''),pm=gModeOf($('#gw').value)||'other',g=$('#gp');if(pm!==m[0]&&g){LS.set('gprompt:'+pm,g.value);g.value=LS.get('gprompt:'+m[0],'');LS.set('gprompt',g.value)}   // 每個模式記自己的提示詞
    $('#gw').value=av.includes(last)?last:av[0];LS.set('gboth',false);gWfInfo();scrollTo({top:0,behavior:'smooth'})};
  const vs=$('#gvar');if(vs){const m=GMODES.find(x=>x[0]===cur),av=m?m[3].filter(n=>GWFS.some(w=>w.name===n)&&(n!==MPW||$('#gw').value===MPW)):[];
    vs.innerHTML=cur&&cur!=='edit'&&av.length>1?av.map(n=>`<button class="gpc ${n===$('#gw').value?'on':''}" data-gv="${esc(n)}">${esc(n.replace(/^H3 /,'').replace(/^兩張圖合併（INT8 快）/,'GROK 合併（舊）').replace(/^兩張圖合併（Qwen 快）/,'⚡ Qwen 合併').replace(/^兩張圖合併（Qwen 2.1 省顯存）/,'🏆 Qwen 2.1').replace(/^兩張圖合併（FLUX 3 最小）/,'🪶 FLUX 3 最小').replace(/^兩張圖合併/,'合併（舊 fp8）').replace(/^三張圖合併.*/,'＋場景（三張）'))}</button>`).join(''):'';
    const MP=['兩張圖合併（INT8 快）','兩張圖合併（Qwen 快）'];if(cur==='merge'&&MP.every(n=>GWFS.some(x=>x.name===n))&&MP.includes($('#gw').value))vs.innerHTML+=`<button class="gpc ${LS.get('gboth_m',false)?'on':''}" data-gbm="1" title="GROK 和 Qwen 合併各做一次">🔁 兩個都跑</button>`;   // V0.2.85
    if(cur==='merge'&&mAll().length>1&&mAll().includes($('#gw').value))vs.innerHTML+=`<button class="gpc ${LS.get('gall_m',false)?'on':''}" data-gall="1" title="GROK、Qwen 2.1、FLUX 3 用同樣的照片各做一次，結果會寫秒數和顯存">🧪 ${mAll().length} 套比速度和顯存</button>`;
    if(cur==='merge'&&(LS.get('gall_m',false)||MNOTE[$('#gw').value]))vs.innerHTML+=`<div class="mu" style="flex-basis:100%;font-size:12.5px">${LS.get('gall_m',false)&&mAll().includes($('#gw').value)?'🧪 每一套都跑。張數選 2，看第二張的秒數（第一張要載模型，不準）。沒有的模型會先下載':esc(MNOTE[$('#gw').value]||'')}<div id="gstat"></div></div>`,gStat();
    if(cur==='vid'&&GWFS.some(x=>x.name==='H3 首尾幀生影片'))vs.innerHTML+=`<button class="gpc" data-gloop="1" title="開始和結束是同一張，影片可以無限重播接不出縫">🔁 無縫循環</button>`;
    vs.onclick=e=>{if(e.target.closest('[data-gall]')){LS.set('gall_m',!LS.get('gall_m',false));LS.set('gboth_m',false);gMode();return}if(e.target.closest('[data-gbm]')){LS.set('gall_m',false);LS.set('gboth_m',!LS.get('gboth_m',false));gMode();toast(LS.get('gboth_m')?'🔁 GROK、Qwen 合併各做一次':'只跑選的那個',1500);return}if(e.target.closest('[data-gloop]')){gLoop();return}const b=e.target.closest('[data-gv]');if(!b)return;$('#gw').value=b.dataset.gv;gWfInfo()}}
  if(cur)LS.set('gmode_wf:'+cur,$('#gw').value);
  const isE=cur==='edit'||!cur,ismulti=(gWf().n_img||0)>1;['#gbig'].forEach(q=>{const x=$(q);if(x)x.style.display=cur==='edit'?'':'none'});
  ['#gref','#gtpl'].forEach(q=>{const x=$(q);if(x)x.style.display=ismulti||/影片|H3/.test($('#gw').value)||(q==='#gref'&&mxOn().length)?'none':''});{const ml=$('.gmlb');if(ml)ml.style.display=cur==='vid'||cur==='fl'?'none':''}}
// V0.3.22 {紅色|藍色|白色} 變化寫法：一句展開成好幾句各做一張（最多 24 句）
function gExpand(t){const m=/\{([^{}]*\|[^{}]*)\}/.exec(t);if(!m)return [t];return m[1].split('|').flatMap(o=>gExpand(t.slice(0,m.index)+o.trim()+t.slice(m.index+m[0].length)))}
// V0.2.54 🪄 一鍵首尾幀：只有開始畫面時，先用 🏆 GROK 把它改成「結束的樣子」（同一句話），做好自動接著做首尾幀影片
async function gChainFL(w,p){if(!p)return toast('先打一句：中間發生什麼（例如：她從椅子上站起來）',4000);
  const ED=[LS.get('fl_ed','GROK 改圖（INT8 快）'),'GROK 改圖（INT8 快）','Qwen 2.1 Turbo 改圖'].find(n=>GWFS.some(x=>x.name===n));if(!ED)return toast('還沒選：🏁 尾幀（結束畫面）',4000);
  if(!confirm(`還沒選結束畫面。\n要不要先用「${ED}」把這張改成結束的樣子（照你寫的「${p}」），做好自動接著做首尾幀影片？\n\n兩段都會排進去（改圖約 1 分鐘＋影片幾分鐘）。\n（按取消可以改用另一個改圖流程）`)){const o=ED==='GROK 改圖（INT8 快）'?'Qwen 2.1 Turbo 改圖':'GROK 改圖（INT8 快）';if(GWFS.some(x=>x.name===o)&&confirm(`改用「${o}」做結束畫面？`)){LS.set('fl_ed',o);return gChainFL(w,p)}return}
  const b=$('#ggo');b.disabled=true;try{let nm=GIMGS[0];if(!nm&&GFILES[0]){const f=GFILES[0];f._taken=true;nm=f._p?await f._p.catch(()=>null):null;
      if(!nm){const bl=await shrink(f),r=await api('/api/gen_upload',await bl.arrayBuffer(),true);if(!r.ok)return toast('上傳失敗',4000);nm=r.img}GIMGS=[nm];GFILES=[];LS.set('gimgs',GIMGS)}
    const r=await api('/api/gen_run',{wf:ED,prompt:p+GKEEP+'，這是同一個場景過了幾秒之後的樣子',imgs:[nm],n:1,params:LS.get('gpar:'+ED,{}),chain:{kind:'fl',wf:w.name,prompt:p+(LS.get('vmusic',false)?' #music':''),params:LS.get('gpar:'+w.name,{})}});
    toast(r.ok?'🪄 排好了：先改圖做結束畫面，做好自動接著做影片':(r.message||'失敗'),5000);if(r.ok){gJobs();gPrev()}}finally{b.disabled=false}}
// V0.2.62 綠幕去背：越綠越透明，邊緣半透明＋去掉綠色反光（spill），存成 PNG
async function gKeyOut(u,id){toast('去背中…',8000);try{const im=await new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=no;i.src=u});
  const c=document.createElement('canvas');c.width=im.naturalWidth;c.height=im.naturalHeight;const g=c.getContext('2d');g.drawImage(im,0,0);const d=g.getImageData(0,0,c.width,c.height),a=d.data;
  for(let i=0;i<a.length;i+=4){const r=a[i],gg=a[i+1],b=a[i+2],m=Math.max(r,b),k=gg-m;if(k>40){const t=Math.min(1,(k-40)/60);a[i+3]=Math.round(255*(1-t))}if(gg>m)a[i+1]=m+Math.round((gg-m)*0.15)}
  g.putImageData(d,0,0);c.toBlob(bl=>{const x=document.createElement('a'),v=URL.createObjectURL(bl);x.href=v;x.download=`去背_${id||''}.png`;document.body.appendChild(x);x.click();x.remove();setTimeout(()=>URL.revokeObjectURL(v),30000);toast('✔ 透明 PNG 存好了',3000)},'image/png')}
  catch(e){toast('去背失敗：'+e,4000)}}
// V0.2.71 🔁 無縫循環影片：首尾幀用同一張（開始＝結束），做出來可以一直重播（動圖、桌布、商品展示）
async function gLoop(){let nm=GIMGS[0];if(!nm&&GFILES[0]){const f=GFILES[0];nm=f._p?await f._p.catch(()=>null):null}if(!nm)return toast('先選一張照片（已經傳好的）',3000);
  GIMGS=[nm];GFILES=[];LS.set('gimgs',GIMGS);GSI=[];GSI[1]=[nm];GSF=[];LS.set('gslots',GSI);$('#gw').value='H3 首尾幀生影片';const g=$('#gp');
  if(!g.value.trim()||/^(waves|slowly|walks|gently|dances|turns|stays|looks)/.test(g.value))g.value='gently moves and breathes naturally, a soft breeze moves the hair and clothes slightly, then returns to exactly the same pose';LS.set('gprompt',g.value);
  gWfInfo();gPrev();toast('🔁 開始＝結束＝同一張：做出來可以無縫重播（動作寫小一點效果最好）',4500)}
// V0.2.41 ⏭ 影片接下一段：瀏覽器把影片跳到最後、畫到畫布上存成照片（H3 單支最長約 15 秒，接龍做長片）
function vLastFrame(u){return new Promise((ok,no)=>{const v=document.createElement('video');v.muted=true;v.playsInline=true;v.preload='auto';v.src=u;
  const t=setTimeout(()=>no('逾時'),20000);v.onloadedmetadata=()=>{v.currentTime=Math.max(0,v.duration-0.05)};
  v.onseeked=()=>{clearTimeout(t);const c=document.createElement('canvas');c.width=v.videoWidth;c.height=v.videoHeight;c.getContext('2d').drawImage(v,0,0);c.toBlob(b=>b?ok(b):no('畫不出來'),'image/png')};v.onerror=()=>{clearTimeout(t);no('讀不到影片')}})}
// V0.2.56 🧰 圖生圖工具箱：一鍵設定好「提示詞＋要不要塗／裁＋建議流程」，有選項的先問一下（例如證件照底色、要改成什麼字）
const TOOLS=[
 {k:'erase',ic:'🧽',n:'消除',d:'塗掉不要的東西',kw:'路人 雜物 去掉 移除 刪掉',mask:1,cue:'gray',p:'把照片裡灰色的那一塊補好：補上跟周圍一致、自然連貫的背景，看不出來曾經有東西，其他地方不變'},
 {k:'id',ic:'🪪',n:'證件照',d:'白／藍底、正面',crop:3/4,ask:['底色',['白色','淺藍色','紅色']],p:'改成標準證件照：正面看鏡頭、表情自然、肩膀擺正，{0}純色背景，柔和均勻的攝影棚打光，穿著整齊的深色正裝，保持人物的臉、五官和髮型完全不變'},
 {k:'text',ic:'🔤',n:'改字',d:'招牌、海報上的字',ask:['新的字（指定哪段就寫：舊字→新字）',null],p:'把圖片裡的主要文字改成「{0}」，字型、顏色、粗細、大小、位置和透視都跟原本一樣，其他地方不變'},
 {k:'addt',ic:'🆎',n:'加標題',d:'在圖上加字',ask:['標題文字',null],p:'在圖片上方空白處加上大標題「{0}」，字體漂亮清楚、跟畫面風格搭配，不要擋到人物的臉'},
 {k:'old',ic:'🖼',n:'老照片修復',d:'去刮痕、上色',p:'修復這張老照片：去掉刮痕、污點、摺痕和雜訊，補上自然真實的顏色，讓畫面清楚，保持人物的臉和五官完全不變'},
 {k:'light',ic:'💡',n:'重新打光',d:'換光線氣氛',ask:['光線',['黃金時段暖光','柔和攝影棚光','電影感冷色調','夜晚霓虹燈','陰天柔光']],p:'把整張照片的光線改成{0}，陰影、反光和膚色自然，保持人物、姿勢和背景內容不變'},
 {k:'age',ic:'⏳',n:'年齡變化',d:'變老／變年輕',ask:['變成',['年輕 10 歲','老 20 歲','小時候的樣子','80 歲的樣子']],p:'讓圖中的人看起來{0}，一看就知道是同一個人，五官特徵、髮色、衣服和背景不變'},
 {k:'expr',ic:'😄',n:'換表情',d:'笑、驚訝…',ask:['表情',['開心大笑','自然微笑','驚訝','嘟嘴','閉眼微笑']],p:'讓圖中的人{0}，臉型、五官、髮型、衣服、姿勢和背景都不變'},
 {k:'toon',ic:'🧸',n:'頭像／貼圖',d:'Q 版、動漫、公仔',ask:['風格',['Q 版貼圖（白邊）','日系動漫頭像','3D 公仔','美式卡通']],p:'把圖中的人變成{0}，保留他的臉部特徵、髮型和衣服顏色，乾淨的白色背景'},
 {k:'beauty',ic:'✨',n:'自然美顏',d:'不假的那種',den:0.6,p:'自然地美化人物：皮膚乾淨有光澤、去掉痘痘和黑眼圈、牙齒自然白，保留皮膚質感，臉型和五官完全不變，不要過度磨皮'},
 {k:'body',ic:'🧍',n:'身材微調',d:'自然修身',ask:['調整',['看起來瘦一點','腿長一點','站姿挺一點']],p:'讓圖中的人{0}，自然不誇張，臉、衣服和背景不變，背景線條不要變形'},
 {k:'line',ic:'✏',n:'線稿上色',d:'素描→彩色',p:'把這張線稿或素描上色，變成完整精緻的彩色插畫，顏色自然協調，線條和構圖位置不變'},
 {k:'photo',ic:'📷',n:'畫變照片',d:'插畫→寫實',p:'把這張插畫或卡通變成寫實照片，真實的皮膚、布料和光影，人物特徵、姿勢和構圖不變'},
 {k:'room',ic:'🛋',n:'室內換風格',d:'裝潢設計',ask:['風格',['北歐風','日式無印風','工業風','現代奢華風','溫馨鄉村風']],p:'把這個房間的裝潢和家具改成{0}，保持房間的格局、窗戶和門的位置不變，光線自然'},
 {k:'season',ic:'🍂',n:'換季節天氣',d:'下雪、櫻花…',ask:['變成',['下雪的冬天','櫻花盛開的春天','金黃的秋天','下雨天','晴朗的夏天']],p:'把整個場景變成{0}，人物和建築不變，天空、地面、樹木和光線跟著季節天氣自然改變'},
 {k:'place',ic:'📦',n:'放進東西',d:'把參考圖的東西放進去',mask:1,ref:1,cue:'red',p:'把參考圖裡的東西自然地放在紅色那一塊的位置，紅色要完全去掉，東西的大小比例、角度、光線和陰影都跟場景一致'},
 {k:'cut',ic:'✂',n:'去背（透明）',d:'做貼圖、去背圖',kw:'背景 透明 PNG 摳圖',p:'把背景換成純綠色（#00FF00）的單色背景，主體完整保留、邊緣乾淨清楚，主體本身不要有綠色的反光'},
 {k:'sheet',ic:'🧾',n:'三視圖',d:'正面、側面、背面',p:'生成這個角色的三視圖：正面、側面、背面三個全身像並排，同一個人、同一套衣服和髮型，白色背景，比例一致'},
 {k:'sharp',ic:'🔍',n:'變清楚',d:'模糊、小圖變清晰',kw:'放大 畫質 高清 解析度',den:0.55,hq:1,p:'讓這張照片變清楚：提高清晰度、補上自然的細節（頭髮、皮膚、布料紋理），去掉模糊和雜訊，內容、構圖、顏色和人物長相完全不變'},
 {k:'filter',ic:'🎞',n:'濾鏡調色',d:'日系、復古、黑白',kw:'顏色 色調 調色',den:0.7,ask:['風格',['日系清新','復古底片','黑白經典','電影感','暖色溫馨','冷色高級']],p:'把整張照片調成{0}的色調和質感，只改顏色、光影和顆粒感，內容、構圖和人物長相完全不變'},
 {k:'pose',ic:'🤸',n:'換姿勢',d:'叉腰、比 YA、回眸…',kw:'動作 姿勢',ask:['姿勢',['雙手叉腰站著','比 YA 自拍','側身回眸看鏡頭','坐在椅子上翹腳','開心跳起來','雙手抱胸','手托下巴思考','走路的動態抓拍']],p:'讓圖中的人改成{0}的姿勢，臉、五官、髮型、衣服和背景完全不變，手指和身體比例自然'},
 {k:'hair',ic:'💇',n:'換髮型',d:'髮型、髮色',kw:'頭髮 染髮',ask:['換成',['短髮鮑伯頭','長直髮','大波浪捲髮','綁馬尾','丸子頭','金色頭髮','奶茶色頭髮','粉紅色頭髮','銀灰色頭髮']],p:'把圖中人物的頭髮換成{0}，髮絲自然、跟臉型搭配，臉、五官、衣服和背景完全不變'},
 {k:'makeup',ic:'💄',n:'換妝容',d:'淡妝、韓系、派對',kw:'化妝 口紅',ask:['妝容',['自然淡妝','韓系水光妝','日系可愛妝','歐美派對妝','復古紅唇','素顏感']],p:'幫圖中人物畫上{0}，五官和臉型完全不變，皮膚質感自然，其他地方不變'},
 {k:'set',ic:'📸',n:'寫真組圖',d:'同一人 6 種場景',multi:['在咖啡廳窗邊，自然光，拿著咖啡杯微笑','在海邊夕陽下，海風吹動頭髮','在城市街頭夜景，霓虹燈光，時尚穿搭','在花園裡，春天的花海，柔和光線','在純白攝影棚，專業棚拍光，正面半身','在圖書館書架前，溫暖的光線，看著鏡頭'],p:''},
 {k:'stk',ic:'😆',n:'LINE 貼圖組',d:'同一人 8 種表情',multi:['開心大笑比讚，旁邊寫「讚」','害羞摀臉，旁邊寫「害羞」','生氣跺腳，旁邊寫「哼」','驚訝張嘴，旁邊寫「蛤？」','哭哭流淚，旁邊寫「嗚嗚」','比愛心，旁邊寫「愛你」','鞠躬，旁邊寫「謝謝」','揮手，旁邊寫「掰掰」'],p:''},
 {k:'sky',ic:'🌅',n:'換天空',d:'藍天、晚霞、星空',ask:['天空',['晴朗藍天白雲','夕陽晚霞','滿天星空和銀河','雨後彩虹','戲劇性的雲']],p:'把照片裡的天空換成{0}，地面、建築、人物和其他東西不變，整體光線和色調跟著新天空自然調整'},
 {k:'pet',ic:'🐶',n:'寵物',d:'穿衣、擬人、頭像',ask:['變成',['穿上可愛的毛衣','戴上小帽子和圍巾','擬人化成穿西裝的紳士','卡通頭像（白底）','坐在小沙發上的寫真']],p:'讓照片裡的寵物{0}，保持牠的品種、毛色、花紋和臉完全不變'},
 {k:'prod',ic:'🛍',n:'商品組圖',d:'主圖＋情境＋特寫',multi:['商品放在純白背景上，乾淨的電商主圖，柔和陰影','商品放在溫馨的居家情境裡，自然光，生活感','商品特寫，看得清楚材質和細節，淺景深','商品放在大理石桌面上，高級感的光線','商品漂浮在柔和的漸層背景上，有倒影'],p:''},
 {k:'outfit',ic:'👔',n:'換衣服',d:'打字選，不用衣服圖',kw:'穿搭 服裝 衣服 西裝 洋裝',ask:['換成',['白襯衫配牛仔褲','黑色西裝','紅色晚禮服','休閒運動服','日式和服','韓系針織毛衣']],p:'把圖中人物的衣服換成{0}，衣服合身、布料皺褶和光影自然，臉、五官、髮型、姿勢和背景都不變'},
 {k:'bg',ic:'🏙',n:'換背景',d:'打字選，不用場景圖',kw:'背景 場景 地點',ask:['換到',['海邊沙灘','東京街頭','咖啡廳裡','雪山','純白攝影棚','森林小徑']],p:'把背景換成{0}，人物的臉、姿勢、衣服完全不變，光線方向、色調和陰影跟新背景一致，邊緣自然'},
 {k:'bw',ic:'🌈',n:'黑白上色',d:'黑白照變彩色',kw:'上色 彩色 黑白',den:0.7,p:'幫這張黑白照片上色：自然真實的膚色、衣服和背景顏色，色彩協調不過度飽和，內容、構圖和人物五官完全不變'},
 {k:'car',ic:'🚗',n:'換色／材質',d:'車、衣服、家具',ask:['改成',['亮紅色','消光黑','珍珠白','金屬銀','木紋']],p:'把圖中主要物品的顏色或材質改成{0}，形狀、細節、反光和背景不變'}];
let GCUE=null,TQ='';   // 工具要的局部提示方式（提示詞沒被換掉才算）
const TCAT=[['🧑 人像',['id','beauty','expr','pose','hair','makeup','outfit','age','body','toon','sheet','set','stk']],['🧹 修圖',['erase','place','sharp','old','bw','cut','filter']],['🔤 文字',['text','addt']],['🎨 場景風格',['bg','light','sky','season','room','car','line','photo','pet','prod']]];
function gTool(){const box=$('#gtool');if(!box)return;{const tp=$('#gtpl'),hm=$('#gref');if(tp&&hm&&tp.closest('#gtool'))hm.after(tp)}const w=gWf();if(gModeOf(w.name)!=='edit'&&!(w.need_img&&(w.n_img||0)<=1&&!/H3|影片/.test(w.name))){const tp=$('#gtpl'),hm=$('#gref');if(tp&&hm&&tp.closest('#gtool'))hm.after(tp);box.innerHTML='';return}const op=LS.get('gtool_o2',false);
  box.innerHTML=`<details class="gadv" ${op?'open':''} id="gtd"><summary>🧰 工具箱 <span class="mu">點一個，提示詞和要做的事自動設好</span></summary><div class="row" style="gap:6px;flex-wrap:wrap;margin-bottom:8px">${LS.get('trecent',[]).length?`<button class="gpc ${LS.get('tcat',0)===-1?'on':''}" data-tc2="-1">🕘 最近</button>`:''}${TCAT.map((c,i)=>`<button class="gpc ${i===LS.get('tcat',0)?'on':''}" data-tc2="${i}">${c[0]}</button>`).join('')}<input id="tq" class="gsel" placeholder="🔍 找工具" style="flex:1;min-width:90px;height:30px;padding:0 10px" value="${esc(TQ)}"></div><div class="tgrid">${(TQ?TOOLS.filter(t=>(t.n+t.d+(t.kw||'')).includes(TQ)).map(t=>t.k):LS.get('tcat',0)===-1?LS.get('trecent',[]):(TCAT[LS.get('tcat',0)]||TCAT[0])[1]).map(k=>TOOLS.find(t=>t.k===k)).filter(Boolean).map(t=>`<button class="tbtn" data-tk="${t.k}"><span>${t.ic}</span><b>${t.n}</b><small>${t.d}</small></button>`).join('')}</div><div id="task"></div><div id="gtplhost" style="margin-top:6px"></div></details>`;
  const tp=$('#gtpl');if(tp)$('#gtplhost').appendChild(tp);   // V0.2.72 常用改法收進工具箱裡（第二區少一排）
  box.querySelector('.row').onclick=e=>{const c=e.target.closest('[data-tc2]');if(!c)return;TQ='';LS.set('tcat',+c.dataset.tc2);gTool()};
  const tq=$('#tq');tq.oninput=()=>{TQ=tq.value.trim();gTool();const n=$('#tq');n.focus();n.setSelectionRange(n.value.length,n.value.length)};
  $('#gtd').ontoggle=()=>LS.set('gtool_o2',$('#gtd').open);
  box.querySelector('.tgrid').onclick=e=>{const b=e.target.closest('[data-tk]');if(!b)return;const t=TOOLS.find(x=>x.k===b.dataset.tk);LS.set('trecent',[t.k].concat(LS.get('trecent',[]).filter(k=>k!==t.k)).slice(0,8));$$('.tbtn',box).forEach(x=>x.classList.toggle('on',x===b));
    if(t.multi){const g=$('#gp'),keep=t.k==='set'?'，保持人物的臉、五官、髮型和身材完全不變':t.k==='stk'?'。把圖中的人畫成 Q 版可愛貼圖，保留他的臉部特徵和髮型，粗白邊，背景是純綠色（#00FF00），字是可愛的手寫字':'，商品的形狀、顏色、Logo 和細節完全不變';g.value=t.multi.map(x=>x+keep).join('\n\n');g.rows=12;LS.set('gprompt',g.value);$('#gml').checked=true;LS.set('gml',true);gMlInfo();GCUE=null;
      toast(`${t.ic} ${t.n}：${t.multi.length} 句各做一張（同一個種子、收成一組），可以刪掉不要的行`,4000);return}   // V0.2.91 組圖
    const go=v=>{const g=$('#gp');g.value=t.p.replace('{0}',v||'');if(t.k==='text'&&/→|->/.test(v||'')){const [o,n]=v.split(/→|->/).map(x=>x.trim());g.value=`把圖片裡的「${o}」改成「${n}」，字型、顏色、粗細、大小、位置和透視都跟原本一樣，其他文字和地方都不變`}GCUE=t.cue?{cue:t.cue,p:g.value.slice(0,12)}:null;
      setTimeout(()=>{let it=null;GDEF.forEach(G=>G.items.forEach(x=>{if(!it&&/\.denoise$/.test(x.id))it=x}));if(it){const O=LS.get(PK(),{});if(t.den)O[it.id]=t.den;else delete O[it.id];LS.set(PK(),O);gParams()}},t.k==='erase'||t.k==='id'?600:50);LS.set('gprompt',g.value);$('#task').innerHTML='';   // 工具建議的改動幅度（美顏用輕輕修）
      if(BIG.some(x=>x[0]==='GROK 改圖（INT8 快）')&&GWFS.some(x=>x.name==='GROK 改圖（INT8 快）')&&$('#gw').value!=='GROK 改圖（INT8 快）'&&['text','addt','id','old','erase'].includes(t.k)){$('#gw').value='GROK 改圖（INT8 快）';LS.set('gboth',false);gWfInfo()}
      if(t.hq)setTimeout(()=>{const b=$$('#gqual [data-gq]');if(b.length===3)b[2].click()},700);   // 變清楚：畫質自動用 🔍 精細
      if(!GIMGS.length&&!GFILES.length){toast(`${t.ic} ${t.n}：提示詞設好了，先選照片`,3000);return}
      if(t.ref&&!GREF){toast('📦 先按下面「📎 加參考圖」選要放進去的東西，再塗要放的位置',5000);$('#grf').click();setTimeout(()=>mkOpen(0),400);return}
      if(t.mask){toast(t.k==='erase'?'🧽 塗你要去掉的東西，塗好按「好了」再按開始':'塗要放東西的位置，塗好按「好了」再按開始',3500);mkOpen(0);return}
      if(t.crop){toast('🪪 先框出頭和肩膀（3:4），框好按「用這個範圍」再按開始',4000);crOpen(0,t.crop);return}
      toast(`${t.ic} ${t.n}：設好了，按開始（可以再改提示詞）`,2500)};
    if(!t.ask)return go();const [lab,opts]=t.ask,ta=$('#task');
    ta.innerHTML=opts?`<div class="row" style="gap:6px;flex-wrap:wrap;margin-top:8px"><span class="mu">${esc(lab)}：</span>${opts.map(o=>`<button class="gpc" data-to="${esc(o)}">${esc(o)}</button>`).join('')}</div>`
      :`<div class="row" style="gap:6px;margin-top:8px"><input id="tin" class="gsel" placeholder="${esc(lab)}"><button class="pill acc" id="tok">好</button></div>`;
    if(opts)ta.onclick=e=>{const o=e.target.closest('[data-to]');if(o)go(o.dataset.to)};else{const i=$('#tin');i.focus();$('#tok').onclick=()=>{if(!i.value.trim())return toast('先打字');go(i.value.trim())};i.onkeydown=e=>{if(e.key==='Enter')$('#tok').click()}}}}
// V0.2.38 🎬 影片常用動作：點一下填英文動作（H3 看英文最準；要說話可以寫中文對白）
const GVACT=[['👋 揮手打招呼','waves hello at the camera with a warm smile'],['😊 轉頭微笑','slowly turns their head toward the camera and smiles'],['🚶 走向鏡頭','walks slowly toward the camera'],
 ['💁 撥頭髮','gently brushes their hair behind the ear and smiles'],['🗣 對鏡頭說話','looks at the camera and smiles; the person (S1) says: <d>[Chinese] 大家好，歡迎來到我的頻道</d>'],['💃 輕輕跳舞','dances gently to soft music, swaying side to side'],
 ['🔄 轉一圈','turns around slowly in a full circle'],['🎥 鏡頭推近','stays still while the camera slowly pushes in to a close-up'],['🌀 鏡頭環繞','stays still while the camera slowly orbits around them'],
 ['🍃 微風吹動','stands still and breathes naturally while a gentle breeze moves their hair and clothes; leaves in the background sway softly'],['😂 開心大笑','bursts into natural, joyful laughter'],['📸 換幾個拍照姿勢','strikes three different relaxed poses for the camera, one after another'],['☕ 喝一口飲料','lifts the cup, takes a sip, and smiles']];
const GFACT=[['🚶 走過去','walks naturally from the first position to the last position'],['🪑 坐下／站起','smoothly changes posture from the first frame to the last frame'],['🔄 轉身','turns around slowly'],
 ['🎥 鏡頭移動','the camera moves smoothly from the first framing to the last framing'],['🌅 時間變化','the light and scene gradually change, like time passing'],['😄 表情變化','the facial expression changes naturally from the first frame to the last frame'],['✨ 變身換裝','spins once and the outfit magically transforms into the outfit in the last frame, with sparkling light']];
function gVact(){const box=$('#gvact');if(!box)return;const n=$('#gw').value,L=/首尾幀/.test(n)?GFACT:/H3/.test(n)?GVACT:null;if(!L){box.innerHTML='';return}
  box.innerHTML=`${/首尾幀/.test(n)?'':`<label class="gpc kp ${LS.get('vseq',false)?'on':''}" title="每一行是一段，做完一段用最後一格接下一段，最後自動接成一支長片"><input type="checkbox" id="gvseq" ${LS.get('vseq',false)?'checked':''}>🎞 長片（每行一段）</label>`}<button class="gpc" id="gsay">🗣 加一句台詞</button><label class="gpc kp ${LS.get('vmusic',false)?'on':''}"><input type="checkbox" id="gvmus" ${LS.get('vmusic',false)?'checked':''}>🎵 配樂</label><span class="mu">🎬 常用動作</span>${L.map(([z,e])=>`<button class="gpc" data-va="${esc(e)}">${z}</button>`).join('')}`;
  $('#gsay').onclick=()=>{const t=prompt('要說什麼？（中文就好，會用官方對白格式，嘴型和聲音比較對得上）');if(!t||!t.trim())return;const g=$('#gp');const base=g.value.trim().replace(/[.。]+$/,'')||'looks at the camera';
    g.value=base.replace(/;?\s*the person \(S1\) says: <d>.*?<\/d>/,'')+`; the person (S1) says: <d>[Chinese] ${t.trim()}</d>`;LS.set('gprompt',g.value);toast('🗣 加好了（影片 4 秒大約說一句短的）',2500)};   // V0.2.81
  const sq=$('#gvseq');if(sq)sq.onchange=()=>{LS.set('vseq',sq.checked);if(sq.checked){$('#gml').checked=false;LS.set('gml',false);const g=$('#gp');if(!g.value.includes('\n')){g.value=(g.value.trim()||'walks slowly toward the camera')+'\nstops and waves hello with a smile\nturns around and walks away';g.rows=5;LS.set('gprompt',g.value)}}gVact();toast(sq.checked?'🎞 長片：每一行一段（一段 3～4 秒），做完自動接成一支':'一般影片',3500)};
  $('#gvmus').onchange=()=>{LS.set('vmusic',$('#gvmus').checked);gVact();toast($('#gvmus').checked?'🎵 影片會加輕柔的背景配樂':'不加配樂（只有環境聲）',1800)};
  box.onclick=e=>{const b=e.target.closest('[data-va]');if(!b)return;const g=$('#gp');g.value=b.dataset.va;LS.set('gprompt',g.value);toast('填好了（英文 H3 比較聽得懂，可以直接改）',2500)}}
// V0.2.49 兩張圖的模式也能「從最近用過的挑」：先選要放進哪一格，再點小圖（不用每次從相簿找）
async function gMrec(w){const box=$('#gmrec');if(!box)return;const n=w.n_img||0;if(n<2||(w.kinds||[]).includes('video')){box.innerHTML='';return}
  const T=(w.slots||[]).map((t,i)=>String(t).replace(/^[^：:]*[：:]\s*/,'')||('圖'+(i+1)));let tg=Math.min(LS.get('gmrec_t',1),n-1);
  box.innerHTML=`<div class="row" style="gap:6px;margin-top:10px"><button class="gchip" id="gmrb">🕘 從最近用過的挑</button><button class="gchip" id="gmsw" title="圖一和圖二對調">⇄ 圖一圖二對調</button></div><div id="gmrl"></div>`;
  $('#gmsw').onclick=async()=>{let a0=GIMGS[0];if(!a0&&GFILES[0]){a0=GFILES[0]._p?await GFILES[0]._p.catch(()=>null):null}let b0=(GSI[1]||[])[0];if(!b0&&(GSF[1]||[])[0]){const f=GSF[1][0],bl=await shrink(f),r=await api('/api/gen_upload',await bl.arrayBuffer(),true);b0=r.ok?r.img:null}
    if(!a0||!b0)return toast('兩格都要先有照片（而且傳好了）');GIMGS=[b0];GFILES=[];LS.set('gimgs',GIMGS);GSI[1]=[a0];GSF[1]=[];LS.set('gslots',GSI);gPrev();gPrevSlot(1);toast('⇄ 對調了',1200)};
  $('#gmrb').onclick=async()=>{const L=$('#gmrl');if(L.innerHTML){L.innerHTML='';return}const r=await api(U('/api/cmp',{a:'recent'}));const I=r.imgs||[];
    const draw=()=>{L.innerHTML=`<div class="row" style="gap:6px;margin:8px 0 4px;flex-wrap:wrap"><span class="mu">放進：</span>${T.map((t,i)=>`<button class="gpc ${i===tg?'on':''}" data-mt="${i}">${['圖一','圖二','圖三','圖四'][i]||i+1}・${esc(t)}</button>`).join('')}</div>
      <div class="crec">${I.length?I.map(x=>`<img src="${IMGT('inputs/'+x)}" data-mi="${esc(x)}" loading="lazy">`).join(''):'<span class="mu">還沒有用過的照片</span>'}</div>${PP.length?`<div class="mu" style="margin:6px 0 2px">👤 人物庫</div><div class="crec">${PP.map(([c,f])=>`<img src="${IMGT('people/'+c+'/'+f)}" data-pp="${esc(c+'/'+f)}" title="${esc(c)}" loading="lazy">`).join('')}</div>`:''}`};
    const pr=await api('/api/people');const PP=((pr&&pr.people)||[]).filter(x=>x.photos.length).flatMap(x=>x.photos.slice(0,3).map(f=>[x.code,f]));draw();   // V0.2.93 人物庫的照片也能直接放進格子
    L.onclick=e=>{const t=e.target.closest('[data-mt]');if(t){tg=+t.dataset.mt;LS.set('gmrec_t',tg);draw();return}const m=e.target.closest('[data-mi]');if(!m)return;const x=m.dataset.mi;
      if(tg===0){GIMGS=[x];GFILES=[];LS.set('gimgs',GIMGS);gPrev()}else{GSI[tg]=[x];GSF[tg]=[];LS.set('gslots',GSI);gPrevSlot(tg)}toast(`✔ 放進${['圖一','圖二','圖三','圖四'][tg]}`,1200)};
    L.addEventListener('click',async e=>{const q=e.target.closest('[data-pp]');if(!q)return;const b=await (await fetch(IMGU('people/'+q.dataset.pp),{headers:{'x-app-token':TOK}})).blob();const r=await api('/api/gen_upload',await b.arrayBuffer(),true);if(!r.ok)return toast('放不進去：'+(r.message||''));
      if(tg===0){GIMGS=[r.img];GFILES=[];LS.set('gimgs',GIMGS);gPrev()}else{GSI[tg]=[r.img];GSF[tg]=[];LS.set('gslots',GSI);gPrevSlot(tg)}toast(`✔ 人物庫的照片放進${['圖一','圖二','圖三','圖四'][tg]}`,1500)})}}
// V0.3.15 新功能導覽：版本有大更新時，生圖頁最上面一張小卡（看過按 ✕ 就不再出現）
const TOUR_V='0.4';function gTour(){const b=$('#gtour');if(!b)return;if(LS.get('tour_seen','')===TOUR_V){b.innerHTML='';return}
  b.innerHTML=`<div class="gnews" style="flex-direction:column;align-items:stretch"><div class="row"><b class="grow">✨ 提示詞建議用法</b><button class="pill" id="gtx">✕ 知道了</button></div>
   <div class="mu" style="line-height:1.7;font-size:13px">① 打字框：寫這次臨時想要的（例如「人物面帶笑容」）。<br>② 🏷 積木：常換的東西建成分類（場景、上衣、動作…），點選就加在後面，不選就不加。<br>③ 📚 範本：整篇很多段的存起來，點一下帶上來，每段做一次（多篇文字）。<br>④ 送出前看「📝 會送出 N 個提示詞」確認。<br>⑤ 看了前一兩張不滿意：卡片上「⏹ 取消這一批」。<br>右上角「Lv」：跟 SortCut、GoPro 分電腦效能。</div></div>`;
  $('#gtx').onclick=()=>{LS.set('tour_seen',TOUR_V);gTour()}}
// V0.2.36 🧩 兩張圖合併：三種合法（圖一＝人物）——換衣服／換場景／照動作，點一下就填好寫得很完整的提示詞
const GMRG=[['👗 換衣服','圖二放衣服（模特兒穿的、平拍的都可以）','讓圖1的人穿上圖2的衣服。衣服的款式、顏色、圖案、材質都要跟圖2一樣，自然合身；圖1人物的臉、五官、髮型、身材、姿勢和背景完全不變'],
 ['🏞 換場景','圖二放場景（地點、房間、風景）','把圖1的人放進圖2的場景裡。圖1人物的臉、五官、髮型、衣服和身材完全不變；場景照圖2，光線、色調和陰影跟圖2一致，人的大小比例自然，像真的在那裡拍的'],
 ['🧍 照動作','圖二放想要的姿勢（任何人做的都可以）','讓圖1的人做出跟圖2一模一樣的姿勢和動作，手、腳、頭和身體的角度都一樣。圖1人物的臉、五官、髮型、衣服和背景完全不變，只改姿勢'],
 ['👫 兩人合照','圖二放另一個人（2511 最拿手的）','讓圖1的人和圖2的人站在一起自然地合照，圖1的人在左邊、圖2的人在右邊，兩個人的臉、五官、髮型和衣服都跟原圖完全一樣，背景用圖1的，光線一致'],
 ['🛍 拿著商品','圖二放商品（包包、飲料、手機…）','讓圖1的人自然地拿著圖2的商品，手勢自然、握法合理，商品的外型、顏色、文字和標誌都跟圖2一模一樣、大小比例正確；圖1人物的臉、五官、髮型、衣服和背景完全不變'],
 ['🎨 照畫風','圖二放想要的畫風（插畫、油畫…）','把圖1畫成圖2的畫風：筆觸、色彩、線條和質感都照圖2；圖1的人物特徵、姿勢、構圖和內容不變，不要畫進圖2裡的人或東西']];
// V0.5.19 收合：平常收著，點標題展開；每一塊各自記住開著還是收著
const fold=(k,t,sub,inner,def)=>`<details class="gfold" data-fold="${k}" ${LS.get('fold:'+k,!!def)?'open':''}><summary><span>${t}</span><small>${sub||''}</small></summary>${inner}</details>`;
document.addEventListener('toggle',e=>{const d=e.target;if(d&&d.matches&&d.matches('details.gfold[data-fold]'))LS.set('fold:'+d.dataset.fold,d.open)},true);
// V0.5.18 💇 換衣服多一個勾：髮型也照圖二（圖二是公仔、別人扮的角色，整套穿到圖一身上）
const hairTwo=()=>LS.get('ghair2',true);
const hairBox=(on,at,two)=>`<label class="gpc ${on?'on':''}" style="display:flex;height:auto;white-space:normal;text-align:left;line-height:1.45;align-items:center;gap:8px;margin:0 0 8px;padding:9px 12px;cursor:pointer"><input type="checkbox" ${at} ${on?'checked':''}><span><b>💇 髮型也照圖二</b><br><small>整套 cosplay：頭髮、髮箍、圍巾、衣服、褲子、鞋子。臉還是圖一</small></span></label>${on?'<div class="mu" style="font-size:12px;margin:-2px 0 8px">圖二要看得到整個頭和全身，裁切不要切到頭髮。有用「🖌 只改圖一的哪裡」的話，頭髮的地方也要塗到。</div>':''}${on&&two?`<div class="row" style="gap:6px;flex-wrap:wrap;margin:0 0 8px"><button class="gpc ${hairTwo()?'on':''}" data-h2s="1">🪜 分兩步：先衣服、再頭髮（比較穩，時間兩倍）</button><button class="gpc ${hairTwo()?'':'on'}" data-h2s="0">⚡ 一次做完</button></div>`:''}`;
const hairOn=()=>/^兩張圖合併/.test(gWf().name||'')&&LS.get('gmrg_m',0)===0&&!!LS.get('ghair',false),hairQ=q=>hairOn()?hairPrompt(q):q,hairAny=()=>hairOn()||(mxOn().includes('cloth')&&!!MX.cloth.hair);
function gMrg(w){const box=$('#gmrg');if(!box)return;if(/^三張圖合併/.test(w.name||'')){box.innerHTML='<div class="mu" style="margin-bottom:6px">👗＋🏞 圖一人物、圖二衣服、圖三場景，一次換好（提示詞已經寫好，可以補細節）</div>';const g=$('#gp');if(g&&(!g.value.trim()||GMRG.some(m=>m[2]===g.value.trim()))){g.value='讓圖1的人穿上圖2的衣服，站在圖3的場景裡。圖1人物的臉、五官、髮型和身材完全不變；衣服的款式、顏色、材質跟圖2一樣；場景、光線和色調跟圖3一致，看起來像真的在那裡拍的';LS.set('gprompt',g.value)}return}
  if(!/^兩張圖合併/.test(w.name||'')||(w.n_img||0)<2){box.innerHTML='';return}const cur=LS.get('gmrg_m',0);
  const g0=$('#gp');if(g0){g0.placeholder='點上面一種，或自己寫（圖1＝人物、圖2＝衣服／場景／動作）';if(!g0.value.trim()||/站在圖3的場景裡/.test(g0.value)){g0.value=GMRG[cur][2];LS.set('gprompt',g0.value)}}
  const PARTS=[['整套','衣服'],['上衣','上衣'],['褲子／裙子','下身（褲子或裙子）'],['外套','外套'],['鞋子','鞋子'],['包包／配件','包包和配件'],['帽子','帽子']];   // V0.2.89 只換某一件
  box.innerHTML=fold('mrg',GMRG[cur][0],'換別種：換場景、照動作、合照…',`<div class="gmb">${GMRG.map((m,i)=>`<button class="gbb ${i===cur?'on':''}" data-mg="${i}"><b>${m[0]}</b><small>${m[1]}</small></button>`).join('')}</div>`)
   +(cur===0?`${fold('part','只換某一件','上衣、褲子、鞋子…',`<div class="row" style="gap:6px;flex-wrap:wrap;margin:0 0 8px">${PARTS.map(([n,w2])=>`<button class="gpc" data-mp="${esc(w2)}">${n}</button>`).join('')}</div>`)}${hairBox(LS.get('ghair',false),'id="ghair"',true)}`:'')
   +(cur===1?`<div class="row" style="gap:6px;flex-wrap:wrap;margin:-2px 0 8px"><span class="mu">放哪裡：</span>${[['中間','站在畫面中間'],['左邊','站在畫面左邊三分之一處'],['右邊','站在畫面右邊三分之一處'],['坐著','自然地坐在場景裡適合坐的地方'],['遠一點','站在比較遠的地方，人小一點、看得到整個場景'],['近一點','靠近鏡頭，拍到上半身']].map(([n,w2])=>`<button class="gpc" data-ms="${esc(w2)}">${n}</button>`).join('')}</div>`:'');   // V0.2.90
  const hb=$('#ghair');if(hb)hb.onchange=()=>{LS.set('ghair',hb.checked);toast(hb.checked?'💇 髮型和整套配件都照圖二':'髮型留圖一的',2500);gMrg(w);gMx();gPrevSlot(1)};
  wearShow();
  box.onclick=e=>{const hs=e.target.closest('[data-h2s]');if(hs){LS.set('ghair2',hs.dataset.h2s==='1');return gMrg(w)}const sp=e.target.closest('[data-ms]');if(sp){const g=$('#gp');g.value=`把圖1的人放進圖2的場景裡，${sp.dataset.ms}。圖1人物的臉、五官、髮型、衣服和身材完全不變；場景照圖2，光線、色調和陰影跟圖2一致，人的大小比例自然，像真的在那裡拍的`;LS.set('gprompt',g.value);toast('位置設好了',1500);return}
    const pp=e.target.closest('[data-mp]');if(pp){const x=pp.dataset.mp,g=$('#gp');g.value=x==='衣服'?GMRG[0][2]:`讓圖1的人換上圖2的${x}，${x}的款式、顏色、圖案和材質都跟圖2一樣，自然合身；圖1人物身上其他的衣物、臉、五官、髮型、身材、姿勢和背景完全不變`;LS.set('gprompt',g.value);toast(`只換${x}（其他衣服不動）`,2000);return}
    const b=e.target.closest('[data-mg]');if(!b)return;const i=+b.dataset.mg,g=$('#gp');if(g.value.trim()&&!GMRG.some(m=>m[2]===g.value.trim())&&!confirm('換成「'+GMRG[i][0]+'」的提示詞？（現在的字會被換掉）'))return;
    LS.set('gmrg_m',i);g.value=GMRG[i][2];LS.set('gprompt',g.value);gMrg(w);
    const TIP=['想讓臉和背景一個像素都不動：按圖一下面「🖌 只改圖一的哪裡」塗衣服那塊','想讓人一個像素都不動：「🖌 只改圖一的哪裡」塗人物，再按「🔁 反過來：塗的保留」','圖二的姿勢越清楚（全身、正面）越準；可以再補一句「左手插口袋」這種細節','兩個人的照片光線、角度接近，合起來比較自然','商品圖越清楚（去背、正面）越準；有文字的商品用 INT8 品質比較好','圖二只要能看出畫風就好，越有特色越明顯'];
    toast(`${GMRG[i][0]}：${GMRG[i][1]}。💡 ${TIP[i]}`,6000)}}
/* V0.4.97 🔑 要同意授權的模型：手機上三步做完，不用動電腦 */
async function hfOpen(file,again){const q=await api('/api/wf_lab',{a:'hf',file}).catch(()=>({}));if(q.ok){toast('✔ 已經可以下載了，開始抓',3000);return again()}const old=$('#pkOv');if(old)old.remove();const o=document.createElement('div');o.id='pkOv';const A='class="btn s" target="_blank" rel="noopener" style="margin-top:6px"';
  o.innerHTML=`<div class="pkW"><b style="color:var(--strong)">🔑 這個模型要先同意授權</b><div class="mu" style="word-break:break-all">${esc(file)}<br>用手機就可以，免費，做一次就好。</div>
   <div><b>1. 登入，按「Agree」同意</b><a ${A} href="${esc(q.page||'https://huggingface.co')}">打開同意頁</a></div>
   <div><b>2. 做一把 Read 金鑰，複製</b><a ${A} href="https://huggingface.co/settings/tokens/new?tokenType=read">打開金鑰頁</a></div>
   <div><b>3. 貼在這裡</b><input id="hfV" type="password" autocomplete="off" placeholder="hf_ 開頭的那串（已經貼過就留空）" style="margin-top:6px"></div>
   <div id="hfM" style="color:var(--orange);font-size:14px">${esc(q.message||'')}</div><div class="pkB"><button class="btn g" id="hfG">檢查，好了就下載</button><button class="btn s" id="hfN">關掉</button></div></div>`;
  document.body.appendChild(o);$('#hfN').onclick=()=>o.remove();$('#hfG').onclick=async()=>{const b=$('#hfG');b.disabled=true;$('#hfM').textContent='檢查中…';const r=await api('/api/wf_lab',{a:'hf',file,tok:$('#hfV').value}).catch(()=>({message:'連不到電腦'}));b.disabled=false;if(!r.ok){$('#hfM').textContent=r.message||'失敗';return}o.remove();toast('✔ 可以了，開始下載',3000);again()}}
/* V0.4.97 🔍 流程圖：跟電腦版一樣的節點和連線，兩指放大、拖著走；每一塊有中文標題，上面先列用到的模型 */
const WGC=t=>/lora/i.test(t)?'#c77d2e':/load.*(image|video)|image.*load/i.test(t)?'#2f7d8c':/load/i.test(t)?'#7a5bd0':/sampler|guider|sigma|noise|schedul/i.test(t)?'#2f6fc4':/save|preview|video_?combine/i.test(t)?'#2f8f56':/encode|text|condition|reference/i.test(t)?'#8c7a2f':'#4b5563';
const WGZ=[[/lora/i,'LoRA（外掛小模型）'],[/^LoadImage|load.*image/i,'讀照片'],[/load.*video/i,'讀影片'],[/dual.*clip.*load|clip.*load|text.*encoder.*load/i,'文字模型（看懂你的字和照片）'],[/clip.?vision/i,'看圖模型'],[/unet.*load|diffusion.*load|checkpoint.*load/i,'主模型（負責畫圖）'],[/vae.*load/i,'VAE 模型（把結果變成圖）'],[/upscale.*load/i,'放大模型'],
 [/vae.*decode/i,'把結果變成圖'],[/vae.*encode/i,'把照片變成模型看得懂的'],[/zeroout/i,'清空負面提示'],[/reference/i,'參考照片'],[/text.*encode|clip.*encode/i,'提示詞'],[/guider|guidance/i,'提示詞的力道'],[/random.*noise/i,'隨機種子'],[/sigma|schedul/i,'每一步怎麼走'],[/samplerselect/i,'取樣方法'],[/modelsampling/i,'主模型的取樣設定'],[/sampler/i,'開始算圖'],
 [/save.*video|video.*combine/i,'存影片'],[/save.*image|image.*save/i,'存圖'],[/preview/i,'預覽'],[/upscale|rtx|superres/i,'放大'],[/scale|resize/i,'調整照片大小'],[/empty.*latent/i,'空白畫布（輸出大小）'],[/latent/i,'畫布'],[/cache|compile|attention|cfgnorm/i,'加速／省顯存設定'],[/crop|pad/i,'裁切／補邊'],[/mask/i,'遮罩'],[/audio/i,'聲音'],[/createvideo/i,'把圖接成影片'],[/getimagesize|size/i,'量大小'],[/primitive|int$|float$|string|boolean|math/i,'一個設定值'],[/switch/i,'開關']];
const wgT=n=>{const z=WGZ.find(x=>x[0].test(n.type));return z?z[1]:n.title};
const wgCut=(s,m)=>{let w=0,o='';for(const c of String(s)){w+=c.charCodeAt(0)>255?2:1;if(w>m)return o+'…';o+=c}return o};
function wgLayout(N){const W=280,GX=90,GY=26,B={};N.forEach(n=>B[n.id]=n);const cut=wgCut;
  const dep={},D=(id,g)=>{if(dep[id]!=null)return dep[id];if(g.has(id))return 0;g.add(id);let d=0;B[id].in.forEach(l=>{if(B[l[1]])d=Math.max(d,D(l[1],g)+1)});g.delete(id);return dep[id]=d};N.forEach(n=>D(n.id,new Set()));
  const out={};N.forEach(n=>n.in.forEach(l=>(out[l[1]]=out[l[1]]||[]).push(n.id)));
  N.slice().sort((a,b)=>dep[b.id]-dep[a.id]).forEach(n=>{const o=out[n.id];if(o)dep[n.id]=Math.max(dep[n.id],Math.min(...o.map(x=>dep[x]))-1)});
  N.forEach(n=>{n.L=[];n.f.forEach(([k,v,m])=>{v=String(v).replace(/\s+/g,' ');if(m){n.L.push([k,'k']);(v.match(/.{1,36}/g)||[v]).forEach(x=>n.L.push([x,'m']))}else n.L.push([cut(k+'：'+v,40),''])});n.w=W;n.h=52+n.in.length*18+n.L.length*17+12});
  const C=[];N.forEach(n=>(C[dep[n.id]]=C[dep[n.id]]||[]).push(n));const pos=n=>n.y+n.h/2;C.forEach((c,i)=>c&&c.forEach(n=>n.x=i*(W+GX)));
  const stack=c=>{let y=-c.reduce((a,n)=>a+n.h+GY,-GY)/2;c.forEach(n=>{n.y=y;y+=n.h+GY})};C.forEach(c=>c&&stack(c));
  for(let k=0;k<6;k++)(k%2?C.slice().reverse():C).forEach(c=>{if(!c)return;c.forEach(n=>{const Q=(k%2?(out[n.id]||[]):n.in.map(l=>l[1])).map(x=>B[x]).filter(Boolean);n.b=Q.length?Q.reduce((a,x)=>a+pos(x),0)/Q.length:pos(n)});c.sort((a,b)=>a.b-b.b);stack(c)});
  return B}
function wgSvg(N){const B=wgLayout(N),o={},H=52;N.forEach(n=>n.in.forEach(l=>{const s=o[l[1]]=o[l[1]]||[];if(!s.includes(l[2]))s.push(l[2])}));Object.values(o).forEach(s=>s.sort((a,b)=>a-b));
  const PC=['#b39ddb','#ffd54f','#ff8a80','#81c784','#64b5f6','#f48fb1'],oy=(n,s)=>n.y+H+(o[n.id]||[]).indexOf(s)*18+8;let E='',R='';
  N.forEach(n=>n.in.forEach((l,i)=>{const a=B[l[1]];if(!a)return;const x1=a.x+a.w,y1=oy(a,l[2]),x2=n.x,y2=n.y+H+i*18+8,d=Math.max(40,Math.abs(x2-x1)/2);E+=`<path d="M${x1} ${y1}C${x1+d} ${y1} ${x2-d} ${y2} ${x2} ${y2}" fill="none" stroke="${PC[(l[2]+a.type.length)%6]}" stroke-width="2.2" opacity=".85"/>`}));
  N.forEach(n=>{let y=n.y+H;R+=`<g><rect x="${n.x}" y="${n.y}" width="${n.w}" height="${n.h}" rx="9" fill="#23262e" stroke="${n.miss?'#ff5d6c':'#3b404c'}" stroke-width="${n.miss?3:1}"/><path d="M${n.x} ${n.y+44}v-35a9 9 0 0 1 9-9h${n.w-18}a9 9 0 0 1 9 9v35z" fill="${WGC(n.type)}"/><text x="${n.x+10}" y="${n.y+20}" fill="#fff" font-size="15" font-weight="700">${esc(wgT(n).slice(0,24))}</text><text x="${n.x+10}" y="${n.y+37}" fill="#fff" opacity=".75" font-size="11">${esc(wgCut((n.title!==n.type?n.title+' · ':'')+n.type,42))}</text>`;
    n.in.forEach((l,i)=>R+=`<circle cx="${n.x}" cy="${y+i*18+8}" r="4" fill="#9aa4b5"/><text x="${n.x+10}" y="${y+i*18+12}" fill="#aab3c2" font-size="11">${esc(l[0].slice(0,34))}</text>`);(o[n.id]||[]).forEach(s=>R+=`<circle cx="${n.x+n.w}" cy="${oy(n,s)}" r="4" fill="#9aa4b5"/>`);y+=n.in.length*18;
    n.L.forEach((t,i)=>R+=`<text x="${n.x+10}" y="${y+i*17+13}" fill="${t[1]==='m'?'#ffd479':t[1]==='k'?'#8d97a8':'#d5dae3'}" font-size="11.5" ${t[1]==='m'?'font-weight="700"':''}>${esc(t[0])}</text>`);R+='</g>'});
  const x0=Math.min(...N.map(n=>n.x))-24,y0=Math.min(...N.map(n=>n.y))-24;return {svg:E+R,box:[x0,y0,Math.max(...N.map(n=>n.x+n.w))+24-x0,Math.max(...N.map(n=>n.y+n.h))+24-y0]}}
async function wgOpen(wf){toast('讀取流程圖…',1500);const r=await api('/api/wf_lab',{a:'graph',wf,params:LS.get('gpar:'+wf,{})}).catch(()=>null);if(!r||!r.ok||!r.nodes)return toast((r&&r.message)||'讀不到',4000);if(!r.nodes.length)return toast('這個流程是空的',3000);wgShow(r)}
function wgShow(r){
  const old=$('#wgOv');if(old)old.remove();const G=wgSvg(r.nodes),o=document.createElement('div');o.id='wgOv';o.style.cssText='position:fixed;inset:0;z-index:2147482400;background:#15171c;display:flex;flex-direction:column;color:#e8ebf1';
  o.innerHTML=`<div style="padding:calc(10px + env(safe-area-inset-top)) 12px 8px;border-bottom:1px solid #333845"><div style="display:flex;gap:8px;align-items:center"><b style="flex:1;font-size:16px">${esc(r.name)}</b><button class="btn s" id="wgX" style="width:auto;flex:none;margin:0;padding:9px 16px">✕ 關</button></div>
   <div id="wgM" style="max-height:30vh;overflow:auto;font-size:13px;line-height:1.55;margin-top:6px">${r.models.map(m=>`<div><b style="color:#9fb4ff">${m.kind}${m.fast&&m.kind==='LoRA'?'（加速）':''}</b> <span style="color:#ffd479;word-break:break-all">${esc(m.file)}</span>${m.size?' · '+fmtB(m.size):''}${m.str!=null?' · 強度 '+m.str:''}${m.unknown?'':m.ok?' · ✔ 有':' · ✖ 還沒下載'}</div>`).join('')||'沒有讀到模型'}${r.steps?`<div><b style="color:#9fb4ff">步數</b> ${r.steps}</div>`:''}${r.models.some(m=>m.kind==='LoRA')?'':'<div style="color:#9aa4b5">這套沒有掛 LoRA'+(r.models.some(m=>m.fast)?'（加速已經做在主模型裡）':'')+'</div>'}</div></div>
   <svg id="wgS" style="flex:1;min-height:0;width:100%;touch-action:none;user-select:none;-webkit-user-select:none" font-family="system-ui,sans-serif">${G.svg}</svg>
   <div style="display:flex;gap:8px;padding:8px 12px calc(8px + env(safe-area-inset-bottom));border-top:1px solid #333845"><button class="btn s" data-z="1.5" style="flex:1;margin:0;padding:10px">＋ 放大</button><button class="btn s" data-z="0.667" style="flex:1;margin:0;padding:10px">－ 縮小</button><button class="btn s" data-z="0" style="flex:1;margin:0;padding:10px">看全部</button></div>`;
  document.body.appendChild(o);const s=$('#wgS');let V=G.box.slice();const set=()=>s.setAttribute('viewBox',V.map(x=>x.toFixed(1)).join(' ')),fit=()=>{const w=s.clientWidth||1,h=s.clientHeight||1,B=G.box,k=Math.max(B[2]/w,B[3]/h);V=[B[0]+B[2]/2-w*k/2,B[1]+B[3]/2-h*k/2,w*k,h*k];set()};
  const zoom=(k,x,y)=>{const b=s.getBoundingClientRect(),f=Math.min(G.box[2]*4,Math.max(120,V[2]/k))/V[2],px=V[0]+(x-b.left)/b.width*V[2],py=V[1]+(y-b.top)/b.height*V[3];V=[px-(px-V[0])*f,py-(py-V[1])*f,V[2]*f,V[3]*f];set()};
  const P=new Map();let ds=0,mid=null;const two=()=>{const [a,b]=[...P.values()];return [Math.hypot(a[0]-b[0],a[1]-b[1])||1,(a[0]+b[0])/2,(a[1]+b[1])/2]};const pan=(dx,dy)=>{V[0]-=dx/s.clientWidth*V[2];V[1]-=dy/s.clientHeight*V[3];set()};
  s.onpointerdown=e=>{try{s.setPointerCapture(e.pointerId)}catch(_){}P.set(e.pointerId,[e.clientX,e.clientY]);if(P.size===2){const t=two();ds=t[0];mid=[t[1],t[2]]}};
  s.onpointermove=e=>{const q=P.get(e.pointerId);if(!q)return;const n=[e.clientX,e.clientY];P.set(e.pointerId,n);if(P.size===1)pan(n[0]-q[0],n[1]-q[1]);else if(P.size===2){const t=two();pan(t[1]-mid[0],t[2]-mid[1]);zoom(t[0]/ds,t[1],t[2]);ds=t[0];mid=[t[1],t[2]]}};
  s.onpointerup=s.onpointercancel=e=>P.delete(e.pointerId);s.onwheel=e=>{e.preventDefault();zoom(e.deltaY<0?1.2:0.833,e.clientX,e.clientY)};
  $$('[data-z]',o).forEach(b=>b.onclick=()=>{const z=+b.dataset.z,q=s.getBoundingClientRect();z?zoom(z,q.left+q.width/2,q.top+q.height/2):fit()});$('#wgX').onclick=()=>o.remove();fit();if(V[2]>1000){const h=s.clientHeight/s.clientWidth;V=[G.box[0],G.box[1]+G.box[3]/2-1000*h/2,1000,1000*h];set()}}   // 直的手機：一打開就看得到字，從最左邊開始
function gWfInfo(){const w=gWf();gKindSync();gUp();gWq();gBig();gMrg(w);gMode();gVact();gTool();if((w.n_img||0)<=1)gPrev();if(GREF)gRef();const isB=BIG.some(b=>b[0]===w.name)||!!gModeOf(w.name),ad=$('#gadv');if(ad){ad.classList.toggle('flat',!isB);ad.open=!isB||LS.get('gadv_open',false);ad.ontoggle=()=>{if(!ad.classList.contains('flat'))LS.set('gadv_open',ad.open)}}setTimeout(()=>{const wi=$('#gwi');if(wi)wi.classList.toggle('big',isB&&!w.err)},0);const need=!!w.need_img;
  const T=x=>x?`<span class="gt">${x}</span>`:'';   // V0.3.76 只留要注意的（影片、多張、找不到提示詞欄位），一般的不顯示

  $('#gwi').innerHTML=w.err?`<span style="color:var(--red)">✖ ${esc(w.err)}</span>`:T(need?((w.kinds||[]).includes('video')?`📷 ${(w.kinds||[]).filter(k=>k==='image').length} 張照片＋🎬 ${(w.kinds||[]).filter(k=>k==='video').length} 支影片${w.segmented?' · 分段跑':''}`:(w.n_img||0)>1?`📷 要 ${w.n_img} 張照片`:''):'不用照片')
    +(w.pos||(w.cr||{}).blank_ok?'':T('⚠ 找不到提示詞欄位'))+(w.outputs&&w.outputs.length&&((w.kinds_out||'')==='video'||/video/i.test(w.outputs.join('')))?'<span class="gt">🎬 出影片</span>':'')+(GLINE[w.name]?`<span class="gt">${GLINE[w.name].steps} 步</span><span class="gt" title="${esc(GLINE[w.name].lic)}">${/Apache|MIT/.test(GLINE[w.name].lic)?'✔ 可商用':/不能商用|非商用|NC|研究/.test(GLINE[w.name].lic)?'⚠ 不能商用':'授權看說明'}</span><div class="mu" style="flex-basis:100%;margin-top:2px">${esc(GLINE[w.name].note)}</div>`:'');
  const cr=w.cr||{};$('#gh3').style.display=/H3|minimax/i.test(w.name||'')&&!cr.simple?'':'none';
  $('#gp').placeholder=cr.placeholder||'想怎麼改？例如：把衣服換成紅色連身裙';
  $('#gnd').style.display=w.neg?'':'none';$('#gcard1').style.display=need?'':'none';$('#gfolder').style.display=(w.n_img||0)>1?'none':'';gSlots(w);gMrec(w);gModels();LS.set('gwf',w.name||'');gParams();gMx()}
// ---- 參數：常用的打開，其他（模型／LoRA、各節點）收合；改過的會變色，記在這支手機（每個流程分開記）
const PK=()=>'gpar:'+$('#gw').value;
async function gParams(){const box=$('#gpar');box.innerHTML='<div class="mu">讀取參數中…</div>';const wf=$('#gw').value;if(!wf){box.innerHTML='';return}
  const r=await api(U('/api/gen_params',{wf}));if($('#gw').value!==wf)return;if(!r.ok){box.innerHTML=`<div class="mu">${esc(r.message||'讀不到參數')}</div>`;return}
  GDEF=r.groups||[];const O=LS.get(PK(),{});GDEF.forEach(g=>g.items.forEach(it=>{if(it.id in O&&String(O[it.id])===String(it.type==='seed'?'':it.value))delete O[it.id]}));LS.set(PK(),O);const GOK=BIG.some(b=>b[0]===wf)||gModeOf(wf)?'gopenB':'gopen',OPEN=LS.get(GOK,{});   // 定案的兩個流程：參數預設收起來（有畫質三段就夠），自己打開會記住
  const inp=it=>pInp(it,O,'data-p');
  // 一格一個參數、能擠就擠：短的一列放好幾個，名字很長的（模型檔名）佔兩格或整列
  const wid=it=>{const L=it.type==='choice'?Math.max(...it.choices.map(c=>String(c).length),0):it.type==='str'?String(it.value||'').length+6:0;return L>26?' wf':L>11?' w2':''};
  const short=t=>String(t).replace(/（[^）]*）/g,'').replace(/\([^)]*\)/g,'').trim()||t;
  const cell=it=>it.type==='bool'?`<label class="pc b" title="${esc(it.label+' · '+(it.node||''))}">${inp(it)}<span data-l="${esc(it.id)}">${esc(short(it.label))}</span></label>`
    :`<div class="pc${wid(it)}" title="${esc(it.label+' · '+(it.node||''))}"><label data-l="${esc(it.id)}">${esc(it.type==='seed'?'種子':short(it.label))}</label>${inp(it)}</div>`;
  const MAIN=GDEF.filter(g=>g.g==='常用'||g.g==='模型／LoRA'),NODE=GDEF.filter(g=>g.g!=='常用'&&g.g!=='模型／LoRA'),nN=NODE.reduce((a,g)=>a+g.items.length,0);
  const det=(k,title,n,inner)=>`<details data-g="${esc(k)}" ${(k in OPEN?OPEN[k]:k==='常用'&&!BIG.some(b=>b[0]===wf)&&!gModeOf(wf))?'open':''}><summary><b>${title}</b> <span class="mu">${n} 項</span></summary>${inner}</details>`;
  box.innerHTML=MAIN.map(g=>det(g.g,(g.g==='常用'?'⚙ ':'🧩 ')+esc(g.g),g.items.length,`<div class="pgrid">${g.items.map(cell).join('')}</div>`)).join('')   // 其他每個節點的設定都收在同一個「🔧 其他節點設定」裡
    +(NODE.length?det('_nodes','🔧 其他節點設定',nN,NODE.map(g=>`<div class="mu" style="font-weight:700;margin:6px 0 1px">${esc(g.g)}</div><div class="pgrid">${g.items.map(cell).join('')}</div>`).join('')):'')
    +`<div class="row" style="margin-top:4px"><span class="grow mu" id="gpc"></span><button class="pill" id="gpr">↺ 還原流程預設</button></div>`;
  $$('#gpar details').forEach(d=>d.ontoggle=()=>{const o=LS.get(GOK,{});o[d.dataset.g]=d.open;LS.set(GOK,o)});
  $$('#gpar [data-p]').forEach(x=>x.onchange=gParSave);$('#gpr').onclick=()=>{LS.set(PK(),{});gParams();toast('已還原成流程本來的設定')};gParMark()}
function gParVal(x){const t=x.dataset.t;if(t==='bool')return x.checked;if(t==='int'||t==='float')return x.value===''?null:+x.value;if(t==='seed')return x.value===''?'':+x.value;return x.value}
function gParSave(){const O={};const D={};GDEF.forEach(g=>g.items.forEach(it=>D[it.id]=it));
  $$('#gpar [data-p]').forEach(x=>{const it=D[x.dataset.p];const v=gParVal(x);if(it&&v!==null&&String(v)!==String(it.type==='seed'?'':it.value))O[x.dataset.p]=v});LS.set(PK(),O);gParMark()}
// V0.4.86 ✨ 做完放大到 4K（只有圖片那邊）：勾了 → 圖做好自動接一個放大的工作（長邊放到 3840；原本那張留著）。兩種：⚡ NVIDIA RTX（ComfyUI 有裝那個節點才有；幾秒，不改內容）／✨ SeedVR2（會補細節，慢）
let GUPM={rtx:false,svr:true,side:3840};
const gUpOk=()=>{const w=gWf();return GKIND==='img'&&!!w.name&&!gIsVid(w)&&!/放大|去背|補幀/.test(w.name)};
const gUpHow=()=>LS.get('gup_how','auto')==='svr'||!GUPM.rtx?'svr':'rtx';
const gUpVal=()=>gUpOk()&&LS.get('gup',false)?{how:LS.get('gup_how','auto')==='auto'?'auto':gUpHow(),side:GUPM.side||3840}:null;
function gUp(){gHand();gMood();wearShow();const box=$('#gup');if(!box)return;if(!gUpOk()){box.innerHTML='';return}
  const on=!!LS.get('gup',false),eff=gUpHow(),sd=GUPM.side||3840;
  box.innerHTML=`<label class="row" style="gap:6px;font-size:13px;cursor:pointer;margin:0" title="圖做好之後，自動接著放大（長邊約 ${sd}）。原本那張也會留著"><input type="checkbox" id="gupc" ${on?'checked':''}> ✨ 做完放大到 4K</label>`+(on?`<button class="gpc ${eff==='rtx'?'on':''}" data-gup="rtx" title="NVIDIA RTX：幾秒就好，畫面變銳利乾淨，不會改內容">⚡ NVIDIA RTX<small> ${GUPM.rtx?'幾秒':'沒裝'}</small></button><button class="gpc ${eff==='svr'?'on':''}" data-gup="svr" title="SeedVR2：會自己補細節（皮膚、頭髮、布料），慢很多、比較吃顯示卡記憶體">✨ SeedVR2<small> 補細節、慢</small></button><small style="flex-basis:100%">${eff==='rtx'?'圖做好會自動接著放大（長邊約 '+sd+'），原本那張也留著。NVIDIA RTX 幾秒就好、不會改內容。想省時間：畫質選「⚡ 快」再放大。':GUPM.rtx?'圖做好會自動接著放大（長邊約 '+sd+'），原本那張也留著。SeedVR2 會自己補細節，比較慢、比較吃顯示卡記憶體（第一次要下載模型）。':'這台 ComfyUI 沒裝 NVIDIA RTX 的節點，先用 SeedVR2（會補細節，比較慢；第一次要下載模型）。要裝 RTX：ComfyUI 的 Manager 搜尋「RTX」，裝好重開 ComfyUI。'}</small>`:'');
  $('#gupc').onchange=e=>{LS.set('gup',e.target.checked);gUp();toast(e.target.checked?'✨ 圖做好會自動放大到 4K':'不自動放大了',1600)};
  box.querySelectorAll('[data-gup]').forEach(b=>b.onclick=()=>{const k=b.dataset.gup;if(k==='rtx'&&!GUPM.rtx)return toast('這台 ComfyUI 沒裝 NVIDIA RTX 的節點：ComfyUI 的 Manager 搜尋「RTX」，裝好重開 ComfyUI',6000);LS.set('gup_how',k);gUp()})}
// V0.5.19 ✋ 手腳修真實：圖做好後自動找手和腳，一塊一塊放大重畫再貼回去（臉和其他地方不動；原本那張留著）
const HNDM=[['q25','Qwen 2511','改圖最穩，先試這個'],['q21','Qwen 2.1','跟換衣服同一套，不用換模型'],['f3','FLUX 3','新的、比較省']];
const handVal=()=>gUpOk()&&LS.get('ghand',false)?{m:LS.get('ghand_m','q25'),feat:['hand','foot'].filter(k=>LS.get('ghand_'+k,true))}:null;
function gHand(){const box=$('#ghand');if(!box)return;if(!gUpOk()||/^✋/.test(gWf().name||'')){box.innerHTML='';return}const on=!!LS.get('ghand',false),M=LS.get('ghand_m','q25');
  box.innerHTML=`<label class="row" style="gap:6px;font-size:13px;cursor:pointer;margin:0"><input type="checkbox" id="ghandc" ${on?'checked':''}> ✋ 手指、腳趾修真實</label>`+(on?`<span class="row" style="gap:6px;flex-wrap:wrap">${[['hand','✋ 手'],['foot','🦶 腳']].map(([k,n])=>`<button class="gpc ${LS.get('ghand_'+k,true)?'on':''}" data-hf="${k}">${n}</button>`).join('')}</span><span class="row" style="gap:6px;flex-wrap:wrap"><span class="mu">用：</span>${HNDM.map(([k,n,t])=>`<button class="gpc ${k===M?'on':''}" data-hm="${k}">${n}<small> ${t}</small></button>`).join('')}</span><small style="flex-basis:100%">圖做好會多做一張：自動找到手和腳，放大重畫再貼回去，臉不動，原本那張也留著。有穿鞋襪、手套的照原樣。</small>`:'');
  $('#ghandc').onchange=e=>{LS.set('ghand',e.target.checked);gHand()};
  box.querySelectorAll('[data-hf]').forEach(b=>b.onclick=()=>{const k='ghand_'+b.dataset.hf,o=b.dataset.hf==='hand'?'ghand_foot':'ghand_hand',v=!LS.get(k,true);if(!v&&!LS.get(o,true))return toast('手和腳至少留一個；都不要就把上面的勾拿掉',3000);LS.set(k,v);gHand()});
  box.querySelectorAll('[data-hm]').forEach(b=>b.onclick=()=>{LS.set('ghand_m',b.dataset.hm);gHand()})}
// V0.5.19 🌅 畫面氣氛：打一句短的 → AI 寫 5／10 種（中文＋英文）→ 挑一個，開始時接在提示詞後面
const moodOk=()=>gUpOk()&&!/^✋/.test(gWf().name||''),moodVal=()=>moodOk()?String(LS.get('gmood','')||'').trim():'',moodQ=q=>moodVal()?moodPrompt(q,moodVal()):q;
const PWS=[['','都可以'],['sun','🌅 陽光'],['hdr','📷 HDR 真實'],['film','🎬 電影感'],['day','📱 自然']];let PWB=0,PWO=false;
function gMood(){const box=$('#gmood');if(!box)return;if(!moodOk()){box.innerHTML='';return}const M=LS.get('gmood',''),L=LS.get('pw_items',[]),st=LS.get('pw_s',''),n=LS.get('pw_n',5),en=LS.get('pw_en',false);
  box.innerHTML=fold('mood','🌅 光線和氣氛',M?'✔ '+esc(M):'一句話，AI 幫你寫好幾種來挑',`${M?`<div class="pwi on"><b>這次會加上</b><div>${esc(M)}</div><div class="row" style="gap:6px;margin-top:6px"><button class="pill" data-pw="edit">✎ 改</button><button class="pill" data-pw="clr">✕ 不要了</button></div></div>`:''}
   <textarea id="pwT" rows="2" placeholder="例如：窗外夕陽照進來，空氣裡有微粒" style="margin-top:8px">${esc(LS.get('pw_t',''))}</textarea>
   <div class="row" style="gap:6px;flex-wrap:wrap;margin-top:6px">${PWS.map(([k,t])=>`<button class="gpc ${k===st?'on':''}" data-pws="${k}">${t}</button>`).join('')}</div>
   <div class="row" style="gap:6px;flex-wrap:wrap;margin-top:8px"><button class="pill acc" data-pw="go" ${PWB?'disabled':''}>${PWB?'寫作中…':`✍ 幫我寫 ${n} 種`}</button><button class="pill" data-pw="n">改成 ${n===5?10:5} 種</button><button class="pill" data-pw="raw">直接用我打的</button></div><div class="mu" id="pwM" style="font-size:12.5px;margin-top:6px"></div>
   ${L.length&&M&&!PWO?`<button class="pill" data-pw="more" style="margin-top:8px">看上次寫的 ${L.length} 種</button>`:L.length?`<div class="row" style="gap:6px;margin-top:8px"><span class="mu">挑了以後用：</span><button class="gpc ${en?'':'on'}" data-pwl="0">中文</button><button class="gpc ${en?'on':''}" data-pwl="1">英文</button></div>${L.map((x,i)=>`<div class="pwi ${M&&(M===x.zh||M===x.en)?'on':''}"><b>${i+1}.</b> ${esc(x.zh)}<div class="en">${esc(x.en)}</div><div class="row" style="gap:6px;margin-top:6px"><button class="pill acc" data-pwu="${i}">✔ 用這個</button><button class="pill" data-pwp="${i}">放進提示詞框</button></div></div>`).join('')}`:''}`);
  const T=$('#pwT');T.oninput=()=>LS.set('pw_t',T.value);const set=m=>{PWO=false;LS.set('gmood',m);gMood()};
  box.onclick=e=>{const g=q=>e.target.closest(q);let b;if(b=g('[data-pws]')){LS.set('pw_s',b.dataset.pws);return gMood()}if(b=g('[data-pwl]')){LS.set('pw_en',b.dataset.pwl==='1');return gMood()}
    if(b=g('[data-pwu]')){const x=L[+b.dataset.pwu];set(LS.get('pw_en',false)&&x.en?x.en:x.zh);return toast('✔ 開始的時候會加上這一段',2000)}
    if(b=g('[data-pwp]')){const x=L[+b.dataset.pwp],p=$('#gp'),t=LS.get('pw_en',false)&&x.en?x.en:x.zh;p.value=(p.value.trim()?p.value.trim().replace(/[，；。,.\s]+$/,'')+'。':'')+t;LS.set('gprompt',p.value);gFit();return toast('放進提示詞框了，可以再改',2000)}
    if(!(b=g('[data-pw]')))return;const a=b.dataset.pw;if(a==='more'){PWO=true;return gMood()}if(a==='clr')return set('');if(a==='n'){LS.set('pw_n',n===5?10:5);return gMood()}
    if(a==='edit'){const v=prompt('改成：',M);if(v!==null)set(v.trim());return}const t=T.value.trim();if(!t)return toast('先寫一句想要的感覺',2500);if(a==='raw')return set(t);if(a==='go')pwGo(t,n,st)}}
// V0.5.21 👗 補穿著：AI 看衣服圖，寫三種描述 → 浮窗挑一個 → 放進提示詞（再挑一次會換掉上一次的）
const wearOn=()=>(/^兩張圖合併/.test(gWf().name||'')&&LS.get('gmrg_m',0)===0)||mxOn().includes('cloth');
function wearShow(){const b=$('#gpwear');if(b)b.style.display=wearOn()?'':'none'}
async function wearGo(again){const mx=mxOn().includes('cloth');if(!mx&&(GSF[1]||[]).length){toast('照片還在傳，等一下…',20000);await gSlotUp(1);toast('',1)}const L=mx?[MX.cloth.img].filter(Boolean):(GSI[1]||[]),im=L[0];if(!im)return toast('先放衣服圖（圖二）',3000);
  const C=LS.get('wear',{}),show=I=>{const o=kitBox(`<div class="row" style="align-items:center"><b style="flex:1;font-size:17px">👗 哪一個最像？</b><button class="pill" data-kx="1">✕</button></div><div class="row" style="gap:10px;flex-wrap:nowrap;align-items:center"><img src="${IMGT('inputs/'+im)}" style="width:64px;max-height:96px;object-fit:contain;border-radius:8px"><span class="mu" style="font-size:13px">點一個就放進提示詞，放進去還可以改。${L.length>1?'圖二有好幾張，這是看第一張寫的。':''}</span></div>${I.map((x,i)=>`<button class="pwi" data-wr="${i}" style="text-align:left;color:var(--strong);background:transparent;margin-top:0;font:inherit;font-size:14.5px;line-height:1.6;cursor:pointer;white-space:normal">${esc(x.zh)}</button>`).join('')}<button class="pill" data-wa="1">🔄 都不像，再看一次</button>`,520);
    o.addEventListener('click',e=>{const b=e.target.closest('[data-wr]');if(b){const g=$('#gp');g.value=wearPut(g.value,I[+b.dataset.wr].zh,!mx);LS.set('gprompt',g.value);gFit();gMx();o.remove();return toast('👗 穿著放進提示詞了',2000)}if(e.target.closest('[data-wa]')){o.remove();wearGo(true)}})};
  if(!again&&C[im])return show(C[im]);
  const o=kitBox(`<b style="font-size:17px">👗 看圖二的穿著…</b><div class="mu" id="wrM">送出…</div><button class="pill" data-kx="1">關掉</button>`),say=x=>{const m=o.querySelector('#wrM');if(m)m.textContent=x};
  try{let r=await api('/api/pwrite',{img:im,m:gLaneCur()});const id=r.id;let bad=0;while(r.ok&&!r.items&&o.isConnected){await new Promise(z=>setTimeout(z,1200));try{r=await api(U('/api/pwrite',{id}));bad=0}catch(e){if(++bad>8)throw e;r={ok:true};continue}if(r.busy)say(`看圖中… ${r.sec} 秒（第一次要載入模型；有圖在做會排在後面）`)}
    if(r.items){const D=LS.get('wear',{});D[im]=r.items;const k=Object.keys(D);if(k.length>40)delete D[k[0]];LS.set('wear',D)}if(!o.isConnected)return;if(!r.ok)return say('✖ '+(r.message||'沒成功'));show(r.items)}catch(e){say('✖ 連不到電腦，再按一次')}}
async function pwGo(t,n,s){if(PWB)return;PWB=1;gMood();const say=x=>{const m=$('#pwM');if(m)m.textContent=x};say('送出…');try{let r=await api('/api/pwrite',{t,n,s,m:gLaneCur()});const id=r.id;let bad=0;
    while(r.ok&&!r.items){await new Promise(z=>setTimeout(z,1200));try{r=await api(U('/api/pwrite',{id}));bad=0}catch(e){if(++bad>8)throw e;r={ok:true};continue}if(r.busy)say(`寫作中… ${r.sec} 秒（第一次要載入模型；有圖在做會排在後面）`)}
    PWB=0;if(r.ok){PWO=true;LS.set('pw_items',r.items);gMood();toast(`✔ 寫好 ${r.items.length} 種，挑一個`,2500)}else{gMood();say('✖ '+(r.message||'沒成功'))}}catch(e){PWB=0;gMood();say('✖ 連不到電腦，再按一次')}}
// V0.1.84 畫質三段：⚡ 快（邊長 ×0.75）／標準（流程本來的）／🔍 精細（×1.33）。改的是流程裡的輸出尺寸參數（GROK 輸出邊長、Qwen 2.1 resolution），跟下面參數同一份
function gQual(){const box=$('#gqual');if(!box)return;if(/影片換人/.test($('#gw').value||'')){box.innerHTML='';return}   // V0.4.73 換人改用 gH3q（長邊），不要再出一條百萬像素的畫質
  let it=null;GDEF.forEach(g=>g.items.forEach(x=>{if(!it&&/\.(scale_to_length|resolution|megapixels)$/.test(x.id)&&(x.type==='int'||x.type==='float'))it=x}));
  if(!it||!+it.value){box.innerHTML='';return}const O=LS.get(PK(),{}),d=+it.value,cur=it.id in O?+O[it.id]:d,mp=/megapixels$/.test(it.id),r64=v=>mp?Math.round(v*100)/100:Math.max(256,Math.round(v/64)*64);   // 影片（H3）改的是百萬像素：小一點快很多
  const L=mp?[[r64(d*.55),'⚡ 快','約一半時間、畫面小一點'],[d,'標準','流程本來的'],[r64(d*1.4),'🔍 精細','比較慢、比較吃記憶體']]:[[r64(d*.75),'⚡ 快','約 0.6 倍時間'],[d,'標準','流程本來的'],[r64(d*1.33),'🔍 精細','約 1.7 倍時間、細節多']];
  box.innerHTML=`<span class="mu">畫質</span>${L.map(([v,n,t])=>`<button class="gpc ${v===cur?'on':''}" data-gq="${v}" title="${t}">${n}<small> ${v}${mp?'MP':''}</small></button>`).join('')}${L.some(x=>x[0]===cur)?'':`<span class="mu">（自訂 ${cur}）</span>`}`;
  box.onclick=e=>{const b=e.target.closest('[data-gq]');if(!b)return;const v=+b.dataset.gq,O=LS.get(PK(),{});if(v===d)delete O[it.id];else O[it.id]=v;LS.set(PK(),O);gParams();toast(v===d?'畫質：標準':`畫質：輸出 ${v}`,1400)}}
// V0.4.73 🧑 影片換人畫質：長邊 512／768／832（預設 768），全域設定 h3_side；送出前照它＋照片比例算、至少 ~0.5MP（太小畫會崩）。只在換人流程顯示
function gH3q(){const box=$('#gh3q');if(!box)return;const wf=$('#gw').value||'';if(!/影片換人/.test(wf)){box.innerHTML='';return}
  box.innerHTML=`<span class="mu">畫質</span>${[[512,'⚡ 快'],[768,'標準'],[832,'🔍 清楚']].map(([v,n])=>`<button class="gpc" data-h3q="${v}" title="長邊 ${v}；比例跟照片一樣，太小會自動拉到至少 0.5MP">${n}<small> ${v}</small></button>`).join('')}<label class="row" style="gap:5px;font-size:12.5px;margin-left:4px"><input type="checkbox" id="gh3fine"> 🔍 精細（關 Turbo、20 步，慢但細節多）</label><span class="mu" style="font-size:11.5px">比例跟照片一樣、太小自動拉到至少 0.5MP</span>`;
  (async()=>{try{const c=(await api('/api/settings')).cfg||{};const sd=+c.h3_side||768;$$('#gh3q [data-h3q]').forEach(b=>b.classList.toggle('on',+b.dataset.h3q===sd));const f=$('#gh3fine');if(f){f.checked=!!c.h3_fine;f.onchange=async()=>{try{await api('/api/settings',{h3_fine:f.checked})}catch(x){}toast(f.checked?'精細：關 Turbo、20 步（慢但細節多）':'精細：關（Turbo 4 步，快）',1600)}}}catch(e){}})();
  box.onclick=async e=>{const b=e.target.closest('[data-h3q]');if(!b)return;const v=+b.dataset.h3q;try{await api('/api/settings',{h3_side:v})}catch(x){}$$('#gh3q [data-h3q]').forEach(x=>x.classList.toggle('on',x===b));toast('換人畫質：長邊 '+v,1400)}}
// V0.4.76 用哪台算：自動／這台（3060）／某台幫手（4080）。只有加了幫手才顯示；手機看得到
let GLANES=null,GLT=0,GLME={};
const gGpuS=g=>{const m=/(RTX|GTX)\s*(\d{3,4})(\s*(Ti|SUPER))?/i.exec(String(g||''));return m?m[2]+(m[4]?' '+m[4]:''):''};   // 「NVIDIA GeForce RTX 4080 Laptop GPU」→「4080」
const gLaneNm=h=>{const g=gGpuS(h.gpu),n=String(h.name||'').trim();return '🖥 '+(g&&!n.includes(g)?g+(n?'（'+n+'）':''):(n||h.url))};   // V0.4.85 選單直接寫哪張顯示卡（只寫「幫手」會忘記是哪台）
let GLDL={};
async function gLane(){const box=$('#glanebar');if(!box)return;
  if(GLANES===null||Date.now()-GLT>20000){try{const r=await api('/api/helpers');GLANES=(r&&r.helpers)||[];GLME=(r&&r.me)||{};GLDL=(r&&r.dlh)||{}}catch(e){GLANES=GLANES||[]}GLT=Date.now()}   // V0.4.84 每 20 秒重問一次：選單上看得到那台現在有沒有開
  if(!GLANES.length){box.innerHTML='';return}
  const LK='glane:'+GKIND,cur=LS.get(LK,'');   // V0.4.85 圖片、影片各記各的
  box.innerHTML=`<span class="mu">用哪台算</span><select id="glane" class="gsel"><option value="">自動（有空的先跑）</option><option value="local">🖥 這台（${esc(gGpuS(GLME.gpu)||'本機')}）</option>${GLANES.map(h=>`<option value="${esc(h.url)}">${esc(gLaneNm(h))}${h.online?'':'（連不到）'}</option>`).join('')}</select>${GLANES.some(h=>!h.online)?`<button class="pill acc" id="glo">▶ 打開 4080</button>`:''}`;
  {const o=$('#glo');if(o)o.onclick=()=>hCtl(o,'open')}
  const s=$('#glane');s.value=cur;if(s.value!==cur){s.value='';LS.set(LK,'')}   // 存的幫手已經移除 → 回自動
  s.onchange=()=>{LS.set(LK,s.value);gModels();const hp=s.value&&s.value!=='local';toast('用哪台算：'+s.selectedOptions[0].textContent+(hp?'。這台再忙也會交過去；那台沒開就等它，不會改成這台算':''),hp?4500:1400)}}
// V0.2.38 影片長度快選：3／4／6／8 秒（H3 越長越久、越吃記憶體；先用短的試動作）
function gDur(){const box=$('#gdur');if(!box)return;let it=null;GDEF.forEach(g=>g.items.forEach(x=>{if(!it&&/duration|影片長度/i.test(x.id+' '+x.label)&&!/影片前幾秒/.test(x.label)&&(x.type==='int'||x.type==='float'))it=x}));
  if(!it){box.innerHTML='';return}const O=LS.get(PK(),{}),d=+it.value,cur=it.id in O?+O[it.id]:d;
  box.innerHTML=`<span class="mu">長度</span>${[3,4,6,8,10].map(v=>`<button class="gpc ${v===cur?'on':''}" data-gd="${v}">${v} 秒</button>`).join('')}<span class="mu" style="font-size:11.5px">越長越慢，先用短的試</span>`;
  box.onclick=e=>{const b=e.target.closest('[data-gd]');if(!b)return;const v=+b.dataset.gd,O=LS.get(PK(),{});if(v===d)delete O[it.id];else O[it.id]=v;LS.set(PK(),O);gParams();toast(`影片長度 ${v} 秒`,1200)}}
// V0.2.52 H3 Turbo 步數快選：官方 8 步 Turbo LoRA 也可以只跑 4 步（lightx2v 說明：8 或 4 步都能用），算圖時間大約一半
function gTst(){const box=$('#gtst');if(!box)return;let it=null;GDEF.forEach(g=>g.items.forEach(x=>{if(!it&&/turbo_steps|Turbo 步數/i.test(x.id+' '+x.label)&&x.type==='int')it=x}));
  if(!it){box.innerHTML='';return}const O=LS.get(PK(),{}),d=+it.value,cur=it.id in O?+O[it.id]:d;
  box.innerHTML=`<span class="mu">步數</span>${[[4,'⚡ 4 步','快一倍'],[8,'8 步','標準']].map(([v,n,t])=>`<button class="gpc ${v===cur?'on':''}" data-gt="${v}" title="${t}">${n}</button>`).join('')}<span class="mu" style="font-size:11.5px">4 步快一倍，動作細節少一點</span>`;
  box.onclick=e=>{const b=e.target.closest('[data-gt]');if(!b)return;const v=+b.dataset.gt,O=LS.get(PK(),{});if(v===d)delete O[it.id];else O[it.id]=v;LS.set(PK(),O);gParams();toast(`Turbo ${v} 步`,1200)}}
// V0.2.59 改動幅度（重繪強度）：輕輕修（0.6，保留更多原圖）／中（0.8）／完全照提示詞改（1.0）
function gDen(){const box=$('#gden');if(!box)return;let it=null;GDEF.forEach(g=>g.items.forEach(x=>{if(!it&&/\.denoise$/.test(x.id)&&x.type==='float')it=x}));const w=gWf();
  if(!it||/H3|影片/.test(w.name)||(w.n_img||0)>1){box.innerHTML='';return}const O=LS.get(PK(),{}),d=+it.value,cur=it.id in O?+O[it.id]:d;
  box.innerHTML=`<span class="mu">改動幅度</span>${[[0.6,'🪶 輕輕修'],[0.8,'中'],[1,'完全照提示詞']].map(([v,n])=>`<button class="gpc ${Math.abs(v-cur)<0.01?'on':''}" data-gn="${v}">${n}</button>`).join('')}`;
  box.onclick=e=>{const b=e.target.closest('[data-gn]');if(!b)return;const v=+b.dataset.gn,O=LS.get(PK(),{});if(Math.abs(v-d)<0.001)delete O[it.id];else O[it.id]=v;LS.set(PK(),O);gParams();toast(v<1?`改動幅度 ${v}：保留比較多原圖（美顏、調色、小修適合）`:'完全照提示詞改',2200)}}
function gParMark(){gQual();gH3q();gLane();gDur();gTst();gDen();const O=LS.get(PK(),{});$$('#gpar [data-l]').forEach(e=>e.style.color=e.dataset.l in O?'var(--accent)':'');const n=Object.keys(O).length;$('#gpc').textContent=n?`改了 ${n} 項（紫色）`:'都是流程本來的設定'}
async function shrink(file){const mp=+GMP||0;let bmp;
  try{bmp=await createImageBitmap(file,{imageOrientation:'from-image'})}catch(e){bmp=await new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=no;i.src=URL.createObjectURL(file)})}
  const w=bmp.width,h=bmp.height,k=mp>0?Math.min(1,Math.sqrt(mp*1e6/(w*h))):1;
  if(k>=1&&/jpe?g|png|webp/i.test(file.type))return file;
  const c=document.createElement('canvas');c.width=Math.max(8,Math.round(w*k));c.height=Math.max(8,Math.round(h*k));c.getContext('2d').drawImage(bmp,0,0,c.width,c.height);
  return await new Promise(ok=>c.toBlob(ok,'image/jpeg',0.92))}
// ---- ⬇ 這個流程缺哪些模型（問 ComfyUI 有沒有這個檔名，不翻你的資料夾）；可以一鍵下載到 ComfyUI 的模型資料夾
let GMT=null;
const gLaneV=()=>{const e=$('#glane');return e?e.value:LS.get('glane:'+GKIND,'')};   // 「用哪台算」現在選的（選單還沒畫出來就看上次記的）
async function gModels(){const box=$('#gmod');if(!box)return;const wf=$('#gw').value,ln=gLaneV(),hp=!!ln&&ln!=='local';clearTimeout(GMT);let r;try{r=await api(U('/api/models',hp?{wf,m:ln}:{wf}))}catch(e){return}
  if(!r.ok||$('#gw').value!==wf||gLaneV()!==ln){box.innerHTML='';return}
  if(r.m){   // V0.4.89 「用哪台算」選了幫手：這裡看的是那一台缺什麼，按鈕也是叫那一台下載（以前只看這台，選 4080 也會叫你下載到這台）
    const H=r.items||[],hc=H.filter(m=>m.known&&!m.live),hl=H.some(m=>m.live),hg=hc.reduce((a,m)=>a+(m.size||0),0);if(r.off||!H.length){box.innerHTML='';return}
    box.innerHTML=`<div class="bgsC"><div class="bgsCH"><b>⚠ ${esc(r.mn)} 還缺 ${H.length} 個模型</b></div>${H.map(m=>`<div class="bgsI"><i>${m.live?'⬇':'·'}</i><div class="bgsT"><b>${esc(m.file)}</b><small>${esc(m.folder||'')}${m.size?' · '+fmtB(m.size):''}${m.live?' · 那台正在抓':''}${m.known?'':' · 不知道去哪下載，要在那台的 ComfyUI 自己下載'}</small></div></div>`).join('')}
      ${hc.length?`<button class="pill acc" id="gmdlh" style="margin-top:6px">⬇ 叫 ${esc(r.mn)} 現在下載（約 ${fmtB(hg)}）</button>`:''}
      <div class="mu" style="margin-top:4px">${H.every(m=>m.known)?'不按也可以：按「開始」後幾秒會自己叫它下載，抓完自己開始做。':'有不知道去哪下載的：要先在那台放好才跑得了。'}${r.on?'':'<br><span style="color:var(--orange)">那台的下載小程式還沒開：到那台點兩下 run_dl_helper.bat。</span>'}</div></div>`;
    const hb=$('#gmdlh');if(hb)hb.onclick=async()=>{hb.disabled=true;const x=await api('/api/helpers',{a:'dl',url:ln,wf});toast(x.ok===false?(x.message||'失敗'):(x.queued?`排了 ${x.queued} 個。`+(x.on?'那台馬上開始抓':'那台的下載小程式打開就會開始抓'):'已經在排／下載中了'),6000);gModels()};
    if(hl)GMT=setTimeout(()=>{if(CUR==='gen')gModels()},5000);return}
  const M=r.items||[],miss=M.filter(m=>!m.ok),run=M.some(m=>m.dl&&(m.dl.state==='run'||m.dl.state==='wait'||m.dl.state==='retry'));
  if(!miss.length){box.innerHTML='';return}
  const can=miss.filter(m=>m.known&&!(m.dl&&(m.dl.state==='run'||m.dl.state==='wait'||m.dl.state==='retry'))),gb=can.reduce((a,m)=>a+(m.size||0),0);
  box.innerHTML=`<div class="bgsC"><div class="bgsCH"><b>⚠ 這個流程還缺 ${miss.length} 個模型</b></div>${miss.map(m=>{const d=m.dl||{};const p=d.size?Math.min(100,(d.got||0)/d.size*100):0;
    return `<div class="bgsI ${d.state==='run'?'run':''}"><i>${d.state==='done'?'✔':d.state==='run'?'⬇':d.state==='fail'?'✖':'·'}</i><div class="bgsT"><b>${esc(m.file)}</b><small>${esc(m.folder)}${m.size?' · '+fmtB(m.size):''}${d.msg?' · '+esc(d.msg):''}${m.known?'':' · 不知道去哪下載，請自己放進 ComfyUI'}</small>${d.state==='run'?`<u><s style="width:${p}%"></s></u>`:''}</div>${d.state==='run'?`<button data-mc="${esc(m.file)}">停</button>`:/同意授權/.test(d.msg||'')?`<button data-hfm="${esc(m.file)}">🔑 處理</button>`:''}</div>`}).join('')}
    ${can.length&&r.disk?`<div style="margin-top:6px;font-size:13px">💾 模型硬碟剩 <b>${fmtB(r.disk.free)}</b>，要下載約 <b>${fmtB(gb)}</b>${r.disk.free<gb+5e9?' <b style="color:var(--bad,#ff4d6d)">→ 空間不夠，先清一些再下載</b>':r.disk.free<gb+30e9?' <span style="color:var(--warn,#f0ad4e)">→ 下載完會剩不多</span>':' ✔ 夠用'}</div>`:''}
    ${can.length?`<button class="pill acc" id="gmdl" style="margin-top:6px">⬇ 下載缺的模型（約 ${fmtB(gb)}，下載到 ComfyUI 的模型資料夾）</button>`:''}<div class="mu" style="margin-top:4px">${miss.every(m=>m.known)?'不按也可以：按「開始」後幾秒會自己下載，抓完自己開始做。<br>':''}下載在電腦上跑，手機可以關掉；中斷了再按會接著下載。進度也在「🖥 背景」。</div></div>`;
  const b=$('#gmdl');if(b)b.onclick=async()=>{const x=await api('/api/models',{a:'dl',files:can.map(m=>m.file),wf});toast(x.message||'失敗');gModels()};
  $$('[data-hfm]',box).forEach(x=>x.onclick=()=>hfOpen(x.dataset.hfm,async()=>{const r=await api('/api/models',{a:'dl',files:can.map(m=>m.file),wf});toast(r.message||'失敗');gModels()}));
  $$('[data-mc]',box).forEach(x=>x.onclick=async()=>{await api('/api/models',{a:'cancel',file:x.dataset.mc});gModels()});
  if(run)GMT=setTimeout(()=>{if(CUR==='gen')gModels()},3000)}
function gOne(name){GIMGS=name?[name]:[];GFILES=[];LS.set('gimgs',GIMGS)}
// ---- 好幾格照片（例如「兩張圖合併」：圖一＝場景、圖二＝人物）。第一格就是原本的照片格，其他格加在旁邊；每格都可以多選（每種組合各跑一次）
function gSlots(w){const box=$('#gpicks');if(!box)return;{const t=$('#gc1t');if(t)t.textContent=(w.kinds||[])[0]==='video'?'影片':(w.kinds||[]).includes('video')?'照片＋影片':'照片'}{const f=$('#gf');if(f)f.accept=(w.kinds||[])[0]==='video'?'video/*':'image/*'}
  if((w.kinds||[])[0]==='video'&&(w.n_img||0)<=1){const iv=f=>ISV(f.name||'')||/^video\//.test(f.type||''),n0=GIMGS.length+GFILES.length;GIMGS=GIMGS.filter(ISV);GFILES=GFILES.filter(iv);   // V0.4.37 選了影片流程：上一個流程留下的照片先收起來，格子直接變「🎬 點這裡選影片」
    if(GIMGS.length+GFILES.length!==n0){LS.set('gimgs',GIMGS);setTimeout(gPrev,0);toast('這個流程要放影片：上次的照片先收起來了（最近用過裡還找得到）',4000)}}const n=w.n_img||0,T=w.slots||[];$$('.drop.sx',box).forEach(x=>x.remove());box.classList.toggle('multi',n>1);
  const hv=(w.kinds||[]).includes('video');
  $('#gp').placeholder=hv?'描述主角長相＋背景（不要寫動作，動作照影片）。例如：Character appearance description: 一隻白色小型貴賓狗，捲毛、黑眼睛。Background description: 明亮的現代廚房':(w.cr||{}).placeholder||(n>1?'例如：讓圖1的人穿上圖2的衣服':'想怎麼改？例如：把衣服換成紅色連身裙');
  for(let i=1;i<n;i++){const d=document.createElement('div');d.className='drop sx';d.dataset.i=i;box.appendChild(d);const vk=(w.kinds||[])[i]==='video';
    const f=document.createElement('input');f.type='file';f.accept=vk?'video/*':'image/*';f.multiple=true;f.style.display='none';d.after(f);d.onclick=()=>vk?f.click():pickSrc(true,()=>f,r=>{GSF[i]=[];GSI[i]=r;LS.set('gslots',GSI);gPrevSlot(i)});
    f.onchange=()=>{const F=[...f.files];if(F.length){GSF[i]=F;gPrevSlot(i);gSlotUp(i)}};gPrevSlot(i)}gPrev()}
async function gSlotUp(i){const F=(GSF[i]||[]).slice();if(!F.length)return;const out=[];   // V0.4.26 其他格（例如跳舞影片）選了就先傳到電腦：重新整理、更新後還在
  for(const f of F){try{const b=ISV(f.name||'')||/^video\//.test(f.type)?f:await shrink(f);const r=await api('/api/gen_upload',await b.arrayBuffer(),true);if(!r||!r.ok)return;out.push(r.img)}catch(e){return}}
  if(GSF[i]&&GSF[i][0]===F[0]){GSF[i]=[];GSI[i]=out;LS.set('gslots',GSI);gPrevSlot(i)}}
const fileVid=(f,n)=>f?(ISV(f.name||'')||/^video\//.test(f.type||'')):ISV(n);   // V0.5.15 每一格照這個檔是不是影片來預覽，不照流程種類（影片換衣服：第一格影片、第二格衣服圖）
function gPrevSlot(i){const d=$(`#gpicks .drop.sx[data-i="${i}"]`);if(!d)return;const w=gWf(),t=(w.slots||[])[i]||('圖'+(i+1));const F=GSF[i]||[],I=GSI[i]||[];
  const src=F.length?F.map(f=>URL.createObjectURL(f)):I.map(n=>ISV(n)?IMGU('inputs/'+n):IMGT('inputs/'+n));const vk=F.length?fileVid(F[0]):I.length?fileVid(null,I[0]):(w.kinds||[])[i]==='video';
  d.innerHTML=`<div class="slt">${esc(t)}</div>`+(src.length?(vk?`<video src="${src[0]}#t=0.5" muted playsinline preload="metadata" style="max-width:100%;max-height:22vh;border-radius:8px;display:block;margin:0 auto"></video>`:`<img src="${src[0]}">`)+(src.length>1?`<div class="mu">共 ${src.length} 個</div>`:'<div class="mu">點一下換</div>')+(i===1&&src.length>1&&src.length<4&&/^兩張圖合併/.test(w.name)?`<div class="row" style="gap:4px;justify-content:center;flex-wrap:wrap;margin-top:6px"><button class="gpc ${LS.get('gang',false)?'':'on'}" data-ang="0">${src.length} 件，各做一次</button><button class="gpc ${LS.get('gang',false)?'on':''}" data-ang="1">👗 同一件，${src.length} 個角度</button></div>`:''):`<div style="padding:16px 0">${vk?'🎬 點這裡選影片':'📷 點這裡選'}${/首尾幀/.test(w.name)&&i===1?'<div class="mu" style="font-size:11.5px;margin-top:6px">不選也可以：按開始會先用改圖做出結束畫面</div>':''}${/合併/.test(w.name)?'<div class="mu" style="font-size:11.5px;margin-top:6px">可以一次選好幾張（例如好幾件衣服），每張各做一次</div>':''}</div>`);
  if(src.length&&!vk&&/合併/.test(w.name)){const b=document.createElement('div');b.className='row';b.style.cssText='gap:4px;justify-content:center;flex-wrap:wrap;margin-top:6px';b.innerHTML=`<button class="pill ${I.length&&I.every(isCov)?'acc':''}" data-crs="2">${I.length&&I.every(isCov)?'🙈 臉蓋掉了 ✔':'🙈 蓋掉臉（留帽子、頭飾）'}</button><button class="pill" data-crs="1">✂ 裁切，${hairOn()?'留頭髮和衣服':'只留衣服'}</button>${crWas(I)?'<button class="pill" data-crs="0">↩ 換回原本的</button>':''}`;d.appendChild(b);
    b.onclick=e=>{e.stopPropagation();const x=e.target.closest('[data-crs]');if(!x)return;if(x.dataset.crs==='1')return crSlot(i);if(x.dataset.crs==='2')return fcSlot(i);GSI[i]=crBack(GSI[i]);LS.set('gslots',GSI);gPrevSlot(i)}}
  $$('[data-ang]',d).forEach(b=>b.onclick=e=>{e.stopPropagation();LS.set('gang',b.dataset.ang==='1');gPrevSlot(i)});
  const v=d.querySelector('video');if(v)v.onloadedmetadata=()=>{const m=d.querySelector('.mu');if(m&&v.duration)m.textContent=`影片 ${Math.round(v.duration)} 秒 · 點一下換`;
    if(v.duration&&!d.querySelector('.vtrim')){const b=document.createElement('button');b.className='pill vtrim'+(v.duration>8?' acc':'');b.style.cssText='margin-top:6px';b.textContent=v.duration>8?`✂ 選片段（太長，建議先 5 秒）`:'✂ 選片段';b.onclick=e=>{e.stopPropagation();vTrim(i,v.duration)};d.appendChild(b)}}}
// V0.4.25 ✂ 影片剪片段：先上傳（還沒上傳的話）→ 電腦用 ffmpeg 剪 → 換成剪好的
async function vTrim(i,dur){   // V0.4.32 剪片段（參考 TikLive 剪輯器）：上面大畫面、下面縮圖時間軸、黃色把手拖開始／結束，拖的時候大畫面跟著跳到那一格；開始、結束各有一張小圖看得到姿勢
  const F=i===0?GFILES.find(f=>!f._name&&(ISV(f.name||'')||/^video\//.test(f.type||''))):(GSF[i]||[])[0],nm=i===0?(GFILES.find(f=>f._name)||{})._name||GIMGS.find(ISV):(GSI[i]||[])[0];if(!F&&!nm)return toast('先選影片',2000);const src=F?URL.createObjectURL(F):IMGU('inputs/'+nm);
  let ov=$('#vtOv');if(!ov){ov=document.createElement('div');ov.id='vtOv';ov.style.cssText='position:fixed;inset:0;z-index:10060;background:rgba(0,0,0,.88);display:flex;align-items:center;justify-content:center;padding:10px';document.body.appendChild(ov)}ov.style.display='flex';
  const fmt=t=>{t=Math.max(0,t);const m=Math.floor(t/60),x=(t-m*60).toFixed(1);return (m?m+':'+(x<10?'0':''):'')+x+' 秒'};
  ov.innerHTML=`<div style="background:var(--card,#151821);border-radius:16px;padding:12px;width:min(620px,100%);max-height:98vh;overflow:auto"><div class="row" style="align-items:center;gap:8px"><b style="font-size:17px;flex:1">✂ 選要用的片段</b><span id="vtClk" class="mu" style="font-variant-numeric:tabular-nums"></span></div>
    <video id="vtV" src="${src}" playsinline preload="auto" style="width:100%;max-height:42vh;background:#000;border-radius:10px;margin-top:8px;display:block"></video>
    <div class="row" style="gap:8px;margin-top:8px"><div class="vtEnd" data-h="a" style="flex:1;text-align:center;cursor:pointer"><canvas id="vtCa" style="width:100%;max-height:16vh;background:#000;border-radius:8px;border:2px solid #f5c518"></canvas><div class="mu" style="font-size:12px">開始畫面 <b id="vtAt" style="color:#f5c518"></b></div></div>
      <div class="vtEnd" data-h="b" style="flex:1;text-align:center;cursor:pointer"><canvas id="vtCb" style="width:100%;max-height:16vh;background:#000;border-radius:8px;border:2px solid #f5c518"></canvas><div class="mu" style="font-size:12px">結束畫面 <b id="vtBt" style="color:#f5c518"></b></div></div></div>
    <div id="vtTL" style="position:relative;margin-top:10px;touch-action:none;user-select:none"><canvas id="vtC" style="width:100%;height:64px;display:block;border-radius:8px;background:#0b0d12"></canvas></div>
    <div class="mu" style="font-size:12px;margin-top:4px">拖<b style="color:#f5c518">黃色把手</b>＝改開始／結束（大畫面會跳到那一格）；點時間軸＝跳到那裡看。</div>
    <div class="row" style="gap:6px;flex-wrap:wrap;margin-top:8px;align-items:center"><button class="pill" id="vtP">▶ 播放這段</button><button class="pill" id="vtSA" title="把開始設在大畫面現在這一格">⇤ 開始設在這</button><button class="pill" id="vtSB" title="把結束設在大畫面現在這一格">結束設在這 ⇥</button><button class="pill" id="vtM">−0.1 秒</button><button class="pill" id="vtN">+0.1 秒</button><button class="pill" id="vtAll">整段</button></div>
    <div id="vtInfo" class="mu" style="margin:8px 0;line-height:1.6"></div>
    <label class="row" style="gap:6px"><input type="checkbox" id="vt16" ${LS.get('vt16',true)?'checked':''}> 轉成 16 格／秒（模型本來就是 16 格，時間省一半，動作幾乎看不出差別）</label>
    <div class="row" style="gap:6px;margin-top:10px"><button class="pill" id="vtX">取消</button><button class="btn" id="vtGo" style="flex:1">✔ 用這段</button></div></div>`;
  const V=$('#vtV'),C=$('#vtC'),TL=$('#vtTL');let A=0,B=Math.min(dur,5),act='a',stopAt=null,thumbs=[],drag=null;
  const H2=src=>{const v=document.createElement('video');v.muted=true;v.playsInline=true;v.preload='auto';v.crossOrigin='anonymous';v.src=src;return v};
  const snap=(v,cv)=>{try{const w=v.videoWidth||16,h=v.videoHeight||9,s=Math.min(1,320/Math.max(w,h));cv.width=Math.round(w*s);cv.height=Math.round(h*s);cv.getContext('2d').drawImage(v,0,0,cv.width,cv.height)}catch(e){}};
  const seekTo=(v,t)=>new Promise(r=>{let done=false;const f=()=>{if(done)return;done=true;v.removeEventListener('seeked',f);r()};v.addEventListener('seeked',f);try{v.currentTime=Math.max(0,Math.min(dur-0.05,t))}catch(e){f()}setTimeout(f,3000)});
  const PA=H2(src),PB=H2(src);let qa=0,qb=0;   // 開始、結束兩張小圖各用一個看不見的影片抓畫面
  const endPic=async(which)=>{const v=which==='a'?PA:PB,t=which==='a'?A:B,my=which==='a'?++qa:++qb;await seekTo(v,t);if((which==='a'?qa:qb)!==my)return;snap(v,$(which==='a'?'#vtCa':'#vtCb'))};
  const X=t=>t/dur*C.width,T=x=>Math.max(0,Math.min(dur,x/C.width*dur));
  const draw=()=>{const r=TL.getBoundingClientRect(),dpr=window.devicePixelRatio||1,W=Math.round(r.width*dpr),H=Math.round(64*dpr);if(C.width!==W||C.height!==H){C.width=W;C.height=H}
    const g=C.getContext('2d');g.fillStyle='#0b0d12';g.fillRect(0,0,W,H);const n=thumbs.length;
    if(n)thumbs.forEach((im,k)=>{if(im)g.drawImage(im,k*W/n,0,W/n+1,H)});else{g.fillStyle='#222';g.fillRect(0,0,W,H)}
    g.fillStyle='rgba(0,0,0,.62)';g.fillRect(0,0,X(A),H);g.fillRect(X(B),0,W-X(B),H);
    g.strokeStyle='#f5c518';g.lineWidth=3*dpr;g.strokeRect(X(A),1.5*dpr,X(B)-X(A),H-3*dpr);
    for(const [t,on] of [[A,act==='a'],[B,act==='b']]){const x=X(t);g.fillStyle=on?'#ffd84a':'#f5c518';g.beginPath();g.roundRect?g.roundRect(x-7*dpr,0,14*dpr,H,4*dpr):g.rect(x-7*dpr,0,14*dpr,H);g.fill();g.fillStyle='#000';g.fillRect(x-1*dpr,H*.3,2*dpr,H*.4)}
    const px=X(V.currentTime||0);g.fillStyle='#ff3d5a';g.fillRect(px-1.5*dpr,0,3*dpr,H)};
  const info=()=>{const len=B-A,fr=Math.round(len*($('#vt16').checked?16:30)),seg=Math.max(1,1+Math.ceil(Math.max(0,fr-81)/76));$('#vtAt').textContent=fmt(A);$('#vtBt').textContent=fmt(B);
    $('#vtInfo').innerHTML=`選了 <b>${fmt(len)}</b>（約 ${fr} 格 → 分 <b>${seg}</b> 段做，每段都對照你的照片）${len>8?'<br>⚠ 第一次建議先選 5 秒左右試，成功再做長的':''}`;$$('.vtEnd',ov).forEach(e=>e.style.opacity=e.dataset.h===act?1:.75);draw()};
  const setH=(h,t,see)=>{t=Math.max(0,Math.min(dur,t));if(h==='a'){A=Math.min(t,B-0.5);if(A<0)A=0}else{B=Math.max(t,A+0.5);if(B>dur)B=dur}act=h;if(see!==false){V.pause();stopAt=null;$('#vtP').textContent='▶ 播放這段';try{V.currentTime=h==='a'?A:B}catch(e){}}endPic(h);info()};
  const pos=e=>{const r=C.getBoundingClientRect();return (e.clientX-r.left)*(C.width/r.width)};
  C.onpointerdown=e=>{C.setPointerCapture(e.pointerId);const x=pos(e),da=Math.abs(x-X(A)),db=Math.abs(x-X(B)),tol=22*(window.devicePixelRatio||1);
    drag=Math.min(da,db)<tol?(da<=db?'a':'b'):'seek';if(drag==='seek'){V.pause();try{V.currentTime=T(x)}catch(_){}draw()}else setH(drag,T(x))};
  C.onpointermove=e=>{if(!drag)return;const x=pos(e);if(drag==='seek'){try{V.currentTime=T(x)}catch(_){}draw()}else setH(drag,T(x))};
  C.onpointerup=C.onpointercancel=()=>{drag=null};
  $$('.vtEnd',ov).forEach(e=>e.onclick=()=>{act=e.dataset.h;V.pause();try{V.currentTime=act==='a'?A:B}catch(_){}info()});
  $('#vtSA').onclick=()=>setH('a',V.currentTime||0,false);$('#vtSB').onclick=()=>setH('b',V.currentTime||0,false);
  $('#vtM').onclick=()=>setH(act,(act==='a'?A:B)-0.1);$('#vtN').onclick=()=>setH(act,(act==='a'?A:B)+0.1);
  $('#vtAll').onclick=()=>{A=0;B=dur;endPic('a');endPic('b');V.currentTime=0;info()};
  $('#vt16').onchange=e=>{LS.set('vt16',e.target.checked);info()};
  V.ontimeupdate=()=>{if(stopAt!=null&&V.currentTime>=stopAt){V.currentTime=A}$('#vtClk').textContent=fmt(V.currentTime||0)+' / '+fmt(dur);draw()};
  $('#vtP').onclick=()=>{if(!V.paused&&stopAt!=null){V.pause();stopAt=null;$('#vtP').textContent='▶ 播放這段';return}V.currentTime=A;stopAt=B;V.play();$('#vtP').textContent='⏸ 停'};
  const close=()=>{V.pause();ov.style.display='none';PA.src='';PB.src='';thumbs=[];if(F)URL.revokeObjectURL(src)};
  $('#vtX').onclick=close;
  $('#vtGo').onclick=async()=>{V.pause();const a=A,b=B,f16=$('#vt16').checked;if(a<0.05&&b>dur-0.1&&!f16){close();return toast('整段不剪：照原本的影片跑',2500)}
    const g=$('#vtGo');g.disabled=true;let name=nm;if(F){g.textContent='上傳影片中…';const r=await api('/api/gen_upload',await F.arrayBuffer(),true);if(!r||!r.ok){g.disabled=false;g.textContent='✔ 用這段';return toast('✖ 上傳失敗：'+((r&&r.message)||''),4000)}name=r.img}
    g.textContent='電腦剪片中…';const r=await api('/api/vtrim',{img:name,s:a,d:b-a,f16});if(!r||!r.ok){g.disabled=false;g.textContent='✔ 用這段';return toast('✖ '+((r&&r.message)||'剪不出來'),5000)}
    close();if(i===0){GFILES.forEach(f=>f._taken=1);GFILES=[];GIMGS=[r.img];LS.set('gimgs',GIMGS);gPrev()}else{GSF[i]=[];GSI[i]=[r.img];LS.set('gslots',GSI);gPrevSlot(i)}toast(`✂ 好了：${fmt(r.s)}～${fmt(r.s+r.d)}${f16?'（16 格／秒）':''}`,4000)};
  try{new ResizeObserver(draw).observe(TL)}catch(e){}
  V.onloadedmetadata=()=>{V.currentTime=0;info()};info();endPic('a');endPic('b');
  (async()=>{const tv=H2(src),N=Math.max(6,Math.min(24,Math.round((TL.clientWidth||360)/48)));await new Promise(r=>{tv.onloadeddata=r;tv.onerror=r;setTimeout(r,8000)});   // 縮圖時間軸：一格一格抓
    thumbs=new Array(N).fill(null);for(let k=0;k<N;k++){if(ov.style.display==='none')break;await seekTo(tv,(k+.5)*dur/N);const c=document.createElement('canvas');snap(tv,c);thumbs[k]=c;draw()}tv.src=''})()}
// 已選照片：GIMGS＝已經上傳過的（之前選的、再跑一次帶回來的），GFILES＝這次新選、還沒上傳的；顯示時接在一起，新選的接在後面（不會換掉舊的），每張右上角 ✕ 拿掉
function gSrcList(){return GIMGS.map(n=>({u:IMGU('inputs/'+n),t:ISV(n)?'':IMGT('inputs/'+n),v:ISV(n),tag:(/_f(\d{4,})\.\w+$/.exec(n)||[])[1]})).concat(GFILES.map(f=>({u:f._u||(f._u=URL.createObjectURL(f)),v:ISV(f.name||'')||/^video\//.test(f.type||''),tag:f._tag&&f._tag.slice(1)})))}
// V0.2.22 選好照片就先在背景上傳到電腦（切去別的 App、頁面重新載入，選好的照片還在；按開始也比較快）
function gFlush(){let ch=false;while(GFILES.length&&GFILES[0]&&GFILES[0]._name){GIMGS.push(GFILES.shift()._name);ch=true}if(ch){LS.set('gimgs',GIMGS);try{gPrev()}catch(e){}}}   // V0.4.26 傳好的照片改成電腦上的檔：重新整理、更新後還在
function gBgUp(f){if(f._p||!f||!(f instanceof Blob))return;f._p=(async()=>{const blob=(ISV(f.name||'')||/^video\//.test(f.type||''))?f:await shrink(f);const r=await api(f._tag?U('/api/gen_upload',{tag:f._tag}):'/api/gen_upload',await blob.arrayBuffer(),true);if(!r.ok)throw new Error(r.message||'');f._name=r.img;setTimeout(gFlush,0);return r.img})();
  f._p.then(nm=>{if(f._taken)return;const i=GFILES.indexOf(f);if(i<0)return;GFILES.splice(i,1);GIMGS.push(nm);LS.set('gimgs',GIMGS);if(GMASK.has(f)){const b=GMASK.get(f);GMASK.delete(f);GMASK.set(nm,b);gMaskSave(nm,b)}if(CUR==='gen')gPrev()}).catch(()=>{f._p=null})}
function gAddFiles(F){if(!F.length)return;GFILES=GFILES.concat(F);F.forEach(gBgUp);gPrev();const n=GIMGS.length+GFILES.length;if(n>F.length)toast(`✔ 加了 ${F.length} 張，現在共 ${n} 張（✕ 可以拿掉）`,2500)}
function gDel(k){GMASK.delete(gKey(k));{const M=LS.get('gmask',{});delete M[gKey(k)];LS.set('gmask',M)}if(k<GIMGS.length){GIMGS.splice(k,1);LS.set('gimgs',GIMGS)}else GFILES.splice(k-GIMGS.length,1);gPrev()}
function gPrev(){const d=$('#gpick');if(!d)return;setTimeout(gMlInfo,0);const L=gSrcList(),n=L.length;
  const w=gWf();if((w.n_img||0)>1){const t=(w.slots||[])[0]||'圖一';const v0=n?!!L[0].v:(w.kinds||[])[0]==='video';d.innerHTML=`<div class="slt">${esc(t)}</div>`+(n?(v0?`<video src="${L[0].u}#t=0.5" muted playsinline preload="metadata" style="max-width:100%;max-height:22vh;border-radius:8px;display:block;margin:0 auto"></video>`:`<img src="${L[0].t||L[0].u}">`)+(n>1?`<div class="mu">共 ${n} ${v0?'支':'張'}</div>`:'<div class="mu">點一下換</div>')+(!v0&&/^兩張圖合併/.test(w.name)&&n===1?`<button class="pill ${GMASK.has(gKey(0))?'acc':''}" data-gmask="0" style="margin-top:6px">🖌 ${GMASK.has(gKey(0))?'局部 ✔':'只改圖一的哪裡'}</button>`:''):`<div style="padding:16px 0">${v0?'🎬 點這裡選影片':'📷 點這裡選'}</div>`);return}
  const cnt=$('#gcnt');if(cnt)cnt.textContent=n?`${n} 張`:'';
  const v0=(w.kinds||[])[0]==='video';   // V0.4.31 第一格就是影片的流程（例如 👗 影片換裝）：這格選影片
  if(!n){d.innerHTML=v0?`<div class="gempty" data-gadd="1"><div class="ic">🎬</div><b>點這裡選影片</b><span class="mu">這個流程要放一支影片（先用 5 秒左右；選好後可以按「✂ 選片段」剪）</span></div>`:`<div class="gempty" data-gadd="1"><div class="ic">📷</div><b>點這裡選照片</b><span class="mu">相簿或拍照，可以一次選很多張</span></div>`;return}
  d.innerHTML=`<div class="gtiles${n===1?' one':''}">${L.map((x,k)=>`<div class="gtile">${x.v?`<video src="${x.u}#t=0.5" muted playsinline preload="metadata" data-gvid="${k}" style="width:100%;height:100%;object-fit:cover;background:#000"></video><button class="gcr" data-gtrim="${k}" title="剪片段" style="left:6px;right:auto">✂ 選片段</button>`:`<img src="${x.t||x.u}" onerror="this.style.opacity=.3"><button class="gcr" data-gcrop="${k}" title="裁切／轉向">✂ 裁切</button>`}${n>1?`<span class="gi">${k+1}</span>`:''}${x.tag?`<span class="ftag">🎞 ${+x.tag}</span>`:''}<button class="gx" data-gdel="${k}" title="拿掉">✕</button><button class="gcr gmk ${GMASK.has(gKey(k))?'on':''}" ${x.v||/H3|影片/.test(($('#gw')||{}).value||'')?'style="display:none"':''} data-gmask="${k}" title="只改塗到的地方">🖌 ${GMASK.has(gKey(k))?'局部 ✔':'局部'}</button></div>`).join('')}<div class="gtile gadd" data-gadd="1">＋<small>${v0?'換影片':'加照片'}</small></div></div>
   <div class="gfoot">${n>1?`<span class="gbadge">📚 批量 ${n} 張</span><span class="mu">每張用同一段提示詞各跑一次</span>`:'<span class="mu">1 張照片</span>'}${n===1&&LS.get('gimg_prev','')&&LS.get('gimg_prev','')!==GIMGS[0]?`<button class="gclr" data-gback="1" style="border-color:var(--accent);color:var(--accent)">↩ 換回上一張</button>`:''}<button class="gclr" data-gclr="1">清空</button></div>`}
// V0.1.85 ✂ 裁切／轉向：上傳前先把照片裁成想要的範圍（只改這次要用的，不動原本的檔案）。拖框移動、拖右下角改大小，比例可選
let CR=null;
async function crOpen(k,ar){const L=gSrcList(),x=L[k];if(!x)return;const im=new Image();im.onload=()=>{CR={k,im,rot:0,ar:ar||0,r:null};crUI()};im.onerror=()=>toast('讀不到這張');im.src=x.u}
function crSrc(){const {im,rot}=CR,c=document.createElement('canvas'),sw=rot%180?im.naturalHeight:im.naturalWidth,sh=rot%180?im.naturalWidth:im.naturalHeight;c.width=sw;c.height=sh;const g=c.getContext('2d');g.translate(sw/2,sh/2);if(CR.flip)g.scale(-1,1);g.rotate(rot*Math.PI/180);g.drawImage(im,-im.naturalWidth/2,-im.naturalHeight/2);return c}
function crUI(){let o=$('#crp');if(!o){o=document.createElement('div');o.id='crp';document.body.appendChild(o)}
  const ARS=[[0,'自由'],[1,'1:1'],[3/4,'3:4'],[4/3,'4:3'],[9/16,'9:16'],[16/9,'16:9']];
  o.innerHTML=`<div class="crtop"><b>${CR.title||'✂ 裁切／轉向'}</b><span class="grow"></span><button class="pill" id="crx">取消</button><button class="pill acc" id="crok">✔ 用這個範圍</button></div>
   <div class="crwrap" id="crw"><canvas id="crc"></canvas><div id="crr"><i class="crh" data-c="br"></i><i class="crh tl" data-c="tl"></i><i class="crh tr" data-c="tr"></i><i class="crh bl" data-c="bl"></i></div></div>${CR.done?'<div class="mu" style="color:#ccc;text-align:center">把衣服框起來，臉不要框進去。拖框＝移動；拖四個角＝改大小</div>':''}
   <div class="crbar">${ARS.map(([v,n])=>`<button class="gpc ${CR.ar===v?'on':''}" data-ar="${v}">${n}</button>`).join('')}<button class="gpc" id="crrot">↻ 轉 90°</button><button class="gpc ${CR.flip?'on':''}" id="crflip">⇋ 左右翻</button><button class="gpc" id="crall">整張</button>${!CR.done&&CR.ar&&gSrcList().length>1?`<button class="gpc" id="crbat" style="border-color:var(--accent)">📐 全部 ${gSrcList().length} 張都裁成 ${({1:'1:1',0.75:'3:4',1.3333333333333333:'4:3',0.5625:'9:16',1.7777777777777777:'16:9'})[CR.ar]||'這個比例'}（置中）</button>`:''}</div>
   <div class="crbar" ${CR.done?'style="display:none"':''}><span class="mu" style="color:#ccc">↔ 擴圖（往外補畫面）</span>${[[1,'1:1'],[4/5,'4:5'],[9/16,'9:16'],[16/9,'16:9'],[1.5,'加寬 1.5 倍']].map(([v,n])=>`<button class="gpc" data-ox="${v}" data-on="${n}">${n}</button>`).join('')}<button class="gpc" id="cromany" style="border-color:var(--accent)">📐 社群三種一次做</button></div>`;
  CR.src=crSrc();const cv=$('#crc'),W=Math.min(innerWidth-24,900),H=innerHeight-170,k=Math.min(W/CR.src.width,H/CR.src.height);CR.k2=k;
  cv.width=Math.round(CR.src.width*k);cv.height=Math.round(CR.src.height*k);cv.getContext('2d').drawImage(CR.src,0,0,cv.width,cv.height);$('#crw').style.width=cv.width+'px';$('#crw').style.height=cv.height+'px';
  if(!CR.r)CR.r=CR.start&&!CR.ar&&!CR.full?{x:cv.width*CR.start[0],y:cv.height*CR.start[1],w:cv.width*CR.start[2],h:cv.height*CR.start[3]}:{x:0,y:0,w:cv.width,h:cv.height};crFit();crDraw();
  $('#crx').onclick=()=>{const n=CR&&CR.no;o.remove();CR=null;if(n)n()};$('#crok').onclick=crDone;
  const cb=$('#crbat');if(cb)cb.onclick=()=>crBatch(CR.ar);$('#crrot').onclick=()=>{CR.rot=(CR.rot+90)%360;CR.r=null;crUI()};$('#crflip').onclick=()=>{CR.flip=!CR.flip;crUI()};$('#crall').onclick=()=>{CR.ar=0;CR.full=true;CR.r=null;crUI()};
  $$('[data-ar]',o).forEach(b=>b.onclick=()=>{CR.ar=+b.dataset.ar;CR.r=null;crUI()});$$('[data-ox]',o).forEach(b=>b.onclick=()=>crOut(+b.dataset.ox,b.dataset.on));$('#cromany').onclick=crOutMany;
  const rr=$('#crr');let st=null;
  rr.onpointerdown=e=>{e.preventDefault();rr.setPointerCapture(e.pointerId);st={x:e.clientX,y:e.clientY,r:{...CR.r},h:e.target.dataset.c||''}};
  rr.onpointermove=e=>{if(!st)return;const dx=e.clientX-st.x,dy=e.clientY-st.y,cw=cv.width,ch=cv.height,r=CR.r;
    if(st.h){const L=st.h[1]==='l',T=st.h[0]==='t',q=st.r,fx=L?q.x+q.w:q.x,fy=T?q.y+q.h:q.y,mw=L?fx:cw-fx,mh=T?fy:ch-fy;   // V0.5.06 四個角都能拉：對角固定不動；有選比例就照比例
      let w=Math.max(40,Math.min(mw,q.w+(L?-dx:dx))),h=Math.max(40,Math.min(mh,q.h+(T?-dy:dy)));if(CR.ar){h=w/CR.ar;if(h>mh){h=mh;w=h*CR.ar}}r.w=w;r.h=h;r.x=L?fx-w:fx;r.y=T?fy-h:fy}
    else{r.x=Math.max(0,Math.min(cw-r.w,st.r.x+dx));r.y=Math.max(0,Math.min(ch-r.h,st.r.y+dy))}crDraw()};
  rr.onpointerup=rr.onpointercancel=()=>{st=null}}
function crFit(){const cv=$('#crc'),r=CR.r;if(!CR.ar)return;let w=cv.width,h=w/CR.ar;if(h>cv.height){h=cv.height;w=h*CR.ar}w*=.9;h*=.9;r.w=w;r.h=h;r.x=(cv.width-w)/2;r.y=(cv.height-h)/2}
function crDraw(){const r=CR.r,e=$('#crr');Object.assign(e.style,{left:r.x+'px',top:r.y+'px',width:r.w+'px',height:r.h+'px'});
  e.dataset.sz=`${Math.round(r.w/CR.k2)}×${Math.round(r.h/CR.k2)}`}
// V0.1.91 ↔ 擴圖：畫布放大到指定比例，原圖放中間，四周先用模糊的原圖墊底，再自動塗好「🖌 局部」＝新長出來的地方（原圖範圍保證不變）
// V0.3.09 批量照片一次裁成同一個比例（置中），合併／影片批量時大小一致
async function crBatch(ar){const L=gSrcList(),out=[];toast(`裁切 ${L.length} 張中…`,20000);
  for(const x of L){const im=await new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=no;i.src=x.u}).catch(()=>null);if(!im)continue;const w=im.naturalWidth,h=im.naturalHeight;let cw=w,ch=h;if(w/h>ar)cw=Math.round(h*ar);else ch=Math.round(w/ar);
    const c=document.createElement('canvas');c.width=cw;c.height=ch;c.getContext('2d').drawImage(im,(w-cw)/2,(h-ch)/2,cw,ch,0,0,cw,ch);const b=await new Promise(ok=>c.toBlob(ok,'image/jpeg',0.93));out.push(new File([b],'crop.jpg',{type:'image/jpeg'}))}
  GMASK.clear();GIMGS=[];LS.set('gimgs',[]);GFILES=out;out.forEach(gBgUp);$('#crp').remove();CR=null;gPrev();toast(`✔ ${out.length} 張都裁好了`,2500)}
// V0.2.83 📐 一次做社群三種比例（1:1、4:5、9:16）：同一張各擴一份，一起排
function crCanvas(S,ar){const w=S.width,h=S.height;let W=w,H=h;if(w/h<ar)W=Math.round(h*ar);else if(w/h>ar)H=Math.round(w/ar);else{W=Math.round(w*1.25);H=Math.round(h*1.25)}
  const c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d');g.filter='blur(40px)';g.drawImage(S,-W*.05,-H*.05,W*1.1,H*1.1);g.filter='none';const ox=Math.round((W-w)/2),oy=Math.round((H-h)/2);g.drawImage(S,ox,oy);
  const m=document.createElement('canvas');m.width=W;m.height=H;const q=m.getContext('2d');q.fillStyle='#fff';q.fillRect(0,0,W,H);const pad=Math.round(Math.min(w,h)*.02);q.fillStyle='#000';q.fillRect(ox+pad,oy+pad,w-2*pad,h-2*pad);
  return Promise.all([new Promise(ok=>c.toBlob(ok,'image/jpeg',0.93)),new Promise(ok=>m.toBlob(ok,'image/png'))])}
async function crOutMany(){const S=CR.src,i=CR.k,L=[[1,'1:1'],[4/5,'4:5'],[9/16,'9:16']];const F=[];
  for(const [ar,n] of L){const [b,mb]=await crCanvas(S,ar);const f=new File([b],`outpaint_${n.replace(':','x')}.jpg`,{type:'image/jpeg'});GMASK.set(f,mb);F.push(f)}
  GMASK.delete(gKey(i));if(i<GIMGS.length){GIMGS.splice(i,1);LS.set('gimgs',GIMGS)}else GFILES.splice(i-GIMGS.length,1);GFILES=GFILES.concat(F);F.forEach(gBgUp);
  $('#crp').remove();CR=null;gPrev();const t=$('#gp');if(t&&!t.value.trim()){t.value='把畫面往外延伸，四周補上自然連貫的背景和內容，光線和風格跟原圖一致';LS.set('gprompt',t.value)}
  toast('📐 做好三種比例（1:1、4:5、9:16），按開始三張一起補畫面',4000)}
function crOut(ar,name){const S=CR.src,w=S.width,h=S.height;let W=w,H=h;
  if(name.startsWith('加寬')){W=Math.round(w*1.5)}else if(w/h<ar)W=Math.round(h*ar);else if(w/h>ar)H=Math.round(w/ar);else{W=Math.round(w*1.25);H=Math.round(h*1.25)}
  const c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d');g.filter='blur(40px)';g.drawImage(S,-W*.05,-H*.05,W*1.1,H*1.1);g.filter='none';const ox=Math.round((W-w)/2),oy=Math.round((H-h)/2);g.drawImage(S,ox,oy);
  const m=document.createElement('canvas');m.width=W;m.height=H;const q=m.getContext('2d');q.fillStyle='#fff';q.fillRect(0,0,W,H);const pad=Math.round(Math.min(w,h)*.02);q.fillStyle='#000';q.fillRect(ox+pad,oy+pad,w-2*pad,h-2*pad);
  c.toBlob(b=>{const f=new File([b],'outpaint.jpg',{type:'image/jpeg'}),i=CR.k;GMASK.delete(gKey(i));if(i<GIMGS.length){GIMGS.splice(i,1);LS.set('gimgs',GIMGS);GFILES.unshift(f)}else GFILES[i-GIMGS.length]=f;
    m.toBlob(mb=>{GMASK.set(f,mb);$('#crp').remove();CR=null;gBgUp(f);gPrev();const t=$('#gp');if(t&&!t.value.trim()){t.value='把畫面往外延伸，四周補上自然連貫的背景和內容，光線和風格跟原圖一致';LS.set('gprompt',t.value)}
      toast(`✔ 擴成 ${W}×${H}：四周新的地方會自動補畫面，原圖不變（已自動「🖌 局部」）`,4000)},'image/png')},'image/jpeg',0.93)}
function crDone(){const r=CR.r,k=CR.k2,c=document.createElement('canvas');c.width=Math.round(r.w/k);c.height=Math.round(r.h/k);
  c.getContext('2d').drawImage(CR.src,r.x/k,r.y/k,c.width,c.height,0,0,c.width,c.height);
  if(CR.done){const f=CR.done;$('#crp').remove();CR=null;return c.toBlob(b=>f(b,c),'image/jpeg',.95)}
  GMASK.delete(gKey(CR.k));c.toBlob(b=>{const f=new File([b],'crop.jpg',{type:'image/jpeg'}),i=CR.k;if(i<GIMGS.length){GIMGS.splice(i,1);LS.set('gimgs',GIMGS);GFILES.unshift(f)}else GFILES[i-GIMGS.length]=f;
    $('#crp').remove();CR=null;gBgUp(f);gPrev();toast(`✔ 裁好了（${c.width}×${c.height}），按開始會用裁過的`,2500)},'image/jpeg',0.93)}
// V0.5.05 ✂ 圖二（衣服、商品、場景）也可以裁：只留衣服，那個人的臉就不會一起被換過去。裁過的另存一張，隨時換回原本的
function crOne(nm,title){return new Promise(r=>{const im=new Image();im.onerror=()=>{toast('讀不到這張');r(null)};im.onload=()=>{CR={im,rot:0,ar:0,r:null,title,start:hairAny()?[.03,.01,.94,.98]:[.06,.2,.88,.76],no:()=>r(null),done:async(b,c)=>{toast('裁切中…',20000);try{const j=await api('/api/gen_upload',await b.arrayBuffer(),true);if(!j.ok)throw new Error(j.message);const M=LS.get('crorig',{});M[j.img]=M[nm]||nm;const K=Object.keys(M);if(K.length>200)delete M[K[0]];LS.set('crorig',M);if(isCov(nm)){const F=LS.get('facecov',{});F[j.img]=1;LS.set('facecov',F)}toast(`✔ 裁好了（${c.width}×${c.height}）`,1800);r(j.img)}catch(e){toast('✖ 裁好的沒傳上去，再試一次',4000);r(null)}}};crUI()};im.src=IMGU('inputs/'+nm)})}
async function crSlot(i){if((GSF[i]||[]).length){toast('照片還在傳，等一下…',20000);await gSlotUp(i)}const L=(GSI[i]||[]).slice();if(!L.length)return;for(let k=0;k<L.length;k++){const n=await crOne(L[k],`✂ 只留衣服${L.length>1?`（${k+1}／${L.length}）`:''}`);if(!n)break;L[k]=n;GSI[i]=L.slice();LS.set('gslots',GSI);gPrevSlot(i)}}
// V0.5.05 🙈 蓋掉臉：找到臉（DWPose 的臉部關節），把眉毛到下巴塗成一片膚色，像沒有臉的假人；帽子、頭飾、頭髮不動。找不到就用手指塗
const isCov=n=>!!LS.get('facecov',{})[n];
function fcPolys(j){const w=j.w||1,h=j.h||1,O=[];(j.people&&j.people.length?j.people:[j]).forEach(p=>{const f=p.face||[],ok=i=>f[i]&&f[i][2]>0,P=[];for(let i=0;i<17;i++)if(ok(i))P.push([f[i][0]/w,f[i][1]/h]);const B=[];for(let i=26;i>=17;i--)if(ok(i))B.push([f[i][0]/w,f[i][1]/h]);
    if(P.length>8&&B.length>4){O.push({poly:P.concat(B)});return}const k=p.kps||[],v=i=>k[i]&&k[i][2]>0?k[i]:null,n=v(0),a=v(14),b=v(15);if(n&&(a||b)){const e=a&&b?Math.hypot(a[0]-b[0],a[1]-b[1]):Math.hypot(n[0]-(a||b)[0],n[1]-(a||b)[1])*1.6;O.push({el:[n[0]/w,(n[1]+e*.25)/h,e*1.05/w,e*1.35/h]})}});return O}
async function fcAuto(nm){try{const j=await api(U('/api/posedet',{img:nm,m:gLaneV()}));if(!j||!j.ok)return {why:(j&&j.message)||'沒有回應'};const P=fcPolys(j);return P.length?{P}:{why:'照片裡看不到臉'}}catch(e){return {why:'連不到電腦'}}}
function fcPaint(g,W,H,P){g.fillStyle='#fff';g.strokeStyle='#fff';g.lineJoin='round';P.forEach(p=>{g.beginPath();if(p.poly){p.poly.forEach(([x,y],i)=>i?g.lineTo(x*W,y*H):g.moveTo(x*W,y*H));g.closePath();const xs=p.poly.map(q=>q[0]*W);g.lineWidth=Math.max(2,(Math.max(...xs)-Math.min(...xs))*.06);g.fill();g.stroke()}else{const [x,y,a,b]=p.el;g.ellipse(x*W,y*H,a*W,b*H,0,0,7);g.fill()}})}
function fcSkin(im,mk){const s=Math.min(1,400/Math.max(im.naturalWidth,im.naturalHeight)),w=Math.max(1,Math.round(im.naturalWidth*s)),h=Math.max(1,Math.round(im.naturalHeight*s)),d=c=>{const x=document.createElement('canvas');x.width=w;x.height=h;const g=x.getContext('2d');g.drawImage(c,0,0,w,h);return g.getImageData(0,0,w,h).data},A=d(im),M=d(mk),R=[[],[],[]];for(let i=0;i<M.length;i+=4)if(M[i+3]>200)for(let k=0;k<3;k++)R[k].push(A[i+k]);if(!R[0].length)return 'rgb(205,175,155)';return `rgb(${R.map(a=>{a.sort((x,y)=>x-y);return a[Math.floor(a.length*.6)]}).join()})`}
async function fcSave(im,mk,nm){const W=im.naturalWidth,H=im.naturalHeight,L=document.createElement('canvas');L.width=W;L.height=H;let g=L.getContext('2d');g.filter=`blur(${Math.max(1,Math.round(Math.max(W,H)/500))}px)`;g.drawImage(mk,0,0,W,H);g.filter='none';g.globalCompositeOperation='source-in';g.fillStyle=fcSkin(im,mk);g.fillRect(0,0,W,H);
  const c=document.createElement('canvas');c.width=W;c.height=H;g=c.getContext('2d');g.drawImage(im,0,0);g.drawImage(L,0,0);const b=await new Promise(r=>c.toBlob(r,'image/jpeg',.95)),j=await api('/api/gen_upload',await b.arrayBuffer(),true);if(!j.ok)throw new Error(j.message);
  const M=LS.get('crorig',{});M[j.img]=M[nm]||nm;let K=Object.keys(M);if(K.length>200)delete M[K[0]];LS.set('crorig',M);const F=LS.get('facecov',{});F[j.img]=1;K=Object.keys(F);if(K.length>300)delete F[K[0]];LS.set('facecov',F);return j.img}
const fcImg=nm=>new Promise((r,x)=>{const i=new Image();i.onload=()=>r(i);i.onerror=()=>x(new Error('讀不到這張'));i.src=IMGU('inputs/'+nm)});
const fcMask=im=>{const m=document.createElement('canvas'),s=Math.min(1,1400/Math.max(im.naturalWidth,im.naturalHeight));m.width=Math.round(im.naturalWidth*s);m.height=Math.round(im.naturalHeight*s);return m};
async function fcOne(nm,title,rest){let im;try{im=await fcImg(nm)}catch(e){toast(e.message,3000);return null}const mk=fcMask(im),mg=mk.getContext('2d');return new Promise(done=>{const old=$('#fcOv');if(old)old.remove();const o=document.createElement('div');o.id='fcOv';document.body.appendChild(o);let er=false,last=null;const sz=()=>+$('#fcZ').value;
    o.innerHTML=`<div class="row" style="width:100%"><b style="flex:1;font-size:17px">🙈 蓋掉臉${title}</b><button class="pill" data-fc="x">取消</button><button class="pill acc" data-fc="ok">✔ 用這張</button></div><div id="fcM" style="font-size:13px;color:#ccc;text-align:center">🔍 找臉中…（帽子、頭飾、頭髮會留著）</div><canvas id="fcC"></canvas><div class="row"><button class="pill acc" data-fc="p">🖌 塗掉</button><button class="pill" data-fc="e">🧽 擦回來</button><button class="pill" data-fc="c">全部重來</button><input type="range" id="fcZ" min="8" max="90" value="34" style="width:120px"></div>${rest?`<button class="pill" data-fc="all">⚡ 剩下 ${rest} 張全部自動做</button>`:''}`;
    const c=$('#fcC'),k=Math.min((innerWidth-24)/im.naturalWidth,(innerHeight-250)/im.naturalHeight);c.width=Math.max(40,Math.round(im.naturalWidth*k));c.height=Math.max(40,Math.round(im.naturalHeight*k));const cg=c.getContext('2d');
    const draw=()=>{const t=document.createElement('canvas');t.width=c.width;t.height=c.height;const g=t.getContext('2d');g.drawImage(mk,0,0,c.width,c.height);g.globalCompositeOperation='source-in';g.fillStyle=col;g.fillRect(0,0,c.width,c.height);cg.drawImage(im,0,0,c.width,c.height);cg.drawImage(t,0,0)};let col='rgb(205,175,155)';draw();
    const auto=async()=>{const r=await fcAuto(nm);if(!o.isConnected)return;if(r.P){fcPaint(mg,mk.width,mk.height,r.P);col=fcSkin(im,mk);draw();$('#fcM').textContent=`找到 ${r.P.length} 張臉，塗好了。沒蓋到的用手指補，蓋太多就擦回來`}else $('#fcM').textContent=`自動找不到（${r.why}）：用手指把臉塗掉就好`};auto();
    const pt=e=>{const b=c.getBoundingClientRect();return [(e.clientX-b.left)/b.width*mk.width,(e.clientY-b.top)/b.height*mk.height]};
    const ln=(a,b)=>{mg.globalCompositeOperation=er?'destination-out':'source-over';mg.strokeStyle='#fff';mg.lineCap='round';mg.lineWidth=sz()/c.width*mk.width;mg.beginPath();mg.moveTo(...a);mg.lineTo(b[0]+.01,b[1]);mg.stroke();mg.globalCompositeOperation='source-over';draw()};
    c.onpointerdown=e=>{e.preventDefault();try{c.setPointerCapture(e.pointerId)}catch(_){}last=pt(e);ln(last,last)};c.onpointermove=e=>{if(!last)return;const p=pt(e);ln(last,p);last=p};c.onpointerup=c.onpointercancel=()=>{last=null};
    const fin=r=>{o.remove();done(r)};o._no=()=>fin(null);
    o.onclick=async e=>{const b=e.target.closest('[data-fc]');if(!b)return;const a=b.dataset.fc;if(a==='x')return fin(null);if(a==='p'||a==='e'){er=a==='e';$$('[data-fc="p"],[data-fc="e"]',o).forEach(x=>x.classList.toggle('acc',x===b));return}if(a==='c'){mg.clearRect(0,0,mk.width,mk.height);draw();return}
      if(a==='ok'||a==='all'){const A=mg.getImageData(0,0,mk.width,mk.height).data;let n=0;for(let i=3;i<A.length;i+=16)if(A[i]>20)n++;if(!n)return toast('還沒有塗到臉',2500);b.disabled=true;toast('處理中…',20000);try{const r=await fcSave(im,mk,nm);toast('✔ 臉蓋掉了',1500);fin(a==='all'?{img:r,all:true}:r)}catch(x){b.disabled=false;toast('✖ 沒傳上去，再按一次',4000)}}}})}
async function fcSlot(i){if((GSF[i]||[]).length){toast('照片還在傳，等一下…',20000);await gSlotUp(i)}const L=(GSI[i]||[]).slice();let all=false,bad=0;for(let k=0;k<L.length;k++){if(isCov(L[k])&&L.length>1)continue;let n=null;
    if(all){toast(`🙈 蓋掉臉 ${k+1}／${L.length}…`,60000);try{const r=await fcAuto(L[k]);if(r.P){const im=await fcImg(L[k]),mk=fcMask(im);fcPaint(mk.getContext('2d'),mk.width,mk.height,r.P);n=await fcSave(im,mk,L[k])}else bad++}catch(e){bad++}if(!n)continue}
    else{n=await fcOne(L[k],L.length>1?`（${k+1}／${L.length}）`:'',L.length-k-1);if(!n)break;if(n.all){all=true;n=n.img}}
    L[k]=n;GSI[i]=L.slice();LS.set('gslots',GSI);gPrevSlot(i)}if(all)toast(bad?`做好了，${bad} 張找不到臉（可能本來就沒有臉），照原本的用`:'✔ 全部蓋好了',5000)}
const crWas=L=>{const M=LS.get('crorig',{});return (L||[]).some(n=>M[n])},crBack=L=>{const M=LS.get('crorig',{});return (L||[]).map(n=>M[n]||n)};
// V0.1.90 🖌 只改塗到的地方：在照片上塗要改的範圍（紅色），模型照樣改整張，但最後只把塗到的地方貼回原圖，其他地方一個像素都不動
const GMASK=new Map();{const _d=GMASK.delete.bind(GMASK);GMASK.delete=k=>{if(typeof k==='string'){const M=LS.get('gmask',{});if(k in M){delete M[k];LS.set('gmask',M)}}return _d(k)}}
// V0.2.21 手機切到別的 App 再回來，瀏覽器常常會重新載入頁面：已上傳過的照片的遮罩先存到電腦上，回來還在
async function gMaskSave(key,b){if(typeof key!=='string')return;try{const r=await api('/api/gen_upload',await b.arrayBuffer(),true);if(r.ok){b._srv=r.img;const M=LS.get('gmask',{});M[key]=[r.img,!!b._inv];LS.set('gmask',M)}}catch(e){}}
function gMaskLoad(){const M=LS.get('gmask',{}),keep={};Object.entries(M).forEach(([k,[srv,inv]])=>{if(!GIMGS.includes(k))return;keep[k]=[srv,inv];if(GMASK.has(k))return;
  fetch(IMGU('inputs/'+srv)).then(r=>r.ok?r.blob():null).then(b=>{if(!b)return;b._srv=srv;b._inv=inv;GMASK.set(k,b);gPrev()}).catch(()=>{})});LS.set('gmask',keep)}const gKey=k=>k<GIMGS.length?GIMGS[k]:GFILES[k-GIMGS.length];let MK=null;
async function mkOpen(k){const x=gSrcList()[k];if(!x)return;const im=new Image();im.onload=async()=>{MK={k,im,sz:LS.get('mk_sz',40),er:false,hist:[]};
    const old=GMASK.get(gKey(k));MK.inv=!!(old&&old._inv);if(old)try{const bm=await createImageBitmap(old),c=document.createElement('canvas');c.width=bm.width;c.height=bm.height;const g=c.getContext('2d');g.drawImage(bm,0,0);const d=g.getImageData(0,0,c.width,c.height),a=d.data;
      for(let i=0;i<a.length;i+=4){const v=MK.inv?255-a[i]:a[i];a[i]=255;a[i+1]=45;a[i+2]=85;a[i+3]=v}g.putImageData(d,0,0);MK.prev=c}catch(e){}
    mkUI()};im.onerror=()=>toast('讀不到這張');im.src=x.u}
function mkUI(){let o=$('#crp');if(!o){o=document.createElement('div');o.id='crp';document.body.appendChild(o)}
  o.innerHTML=`<div class="crtop"><b id="mkt">${MK.inv?'🖌 塗要保留的地方':'🖌 塗要改的地方'}</b><span class="grow"></span><button class="pill" id="mkx">取消</button><button class="pill acc" id="mkok">✔ 好了</button></div>
   <div class="crsc" id="crsc"><div class="crwrap" id="crw"><canvas id="crc" style="width:100%;height:100%"></canvas><canvas id="mkc" style="position:absolute;left:0;top:0;width:100%;height:100%;opacity:.55;touch-action:none"></canvas></div></div>
   <div class="crbar"><button class="gpc" id="mkz" title="放大看細節（再按換倍數）">🔍 ${MK.z||1}×</button><button class="gpc ${MK.pan?'on':''}" id="mkpan" title="放大後用手指移動畫面（這時候不會塗）">✋ 移動</button><span class="mu" style="color:#ccc">筆刷</span><input type="range" id="mksz" min="8" max="140" value="${MK.sz}" style="width:110px"><span class="mu" style="color:#ccc">邊緣柔和</span><input type="range" id="mkft" min="0" max="40" value="${LS.get('mk_ft',8)}" style="width:80px" title="越大邊緣越自然、越看不出接縫"><button class="gpc ${MK.rect?'on':''}" id="mkrc">▭ 拉框</button><button class="gpc" id="mker">🧽 橡皮擦</button><button class="gpc" id="mkun">↶ 復原</button><button class="gpc" id="mkcl">清掉</button><button class="gpc ${MK.inv?'on':''}" id="mkinv">🔁 反過來：塗的保留</button>${GMASK.has(gKey(MK.k))?'<button class="gpc" id="mkoff">✕ 不用局部</button>':''}</div>
   <div class="mu" style="color:#bbb;text-align:center;max-width:560px">塗要改的範圍（多塗一點邊沒關係）。提示詞照常寫「換成紅色洋裝」這樣就好；塗到以外的地方會保持原圖。</div>`;
  const im=MK.im,cv=$('#crc'),mc=$('#mkc'),W=Math.min(innerWidth-24,900),H=innerHeight-200,k=Math.min(W/im.naturalWidth,H/im.naturalHeight);MK.k2=k;
  cv.width=mc.width=Math.round(im.naturalWidth*k);cv.height=mc.height=Math.round(im.naturalHeight*k);cv.getContext('2d').drawImage(im,0,0,cv.width,cv.height);$('#crw').style.width=cv.width+'px';$('#crw').style.height=cv.height+'px';
  const g=mc.getContext('2d');if(MK.prev)g.drawImage(MK.prev,0,0,mc.width,mc.height);
  const snap=()=>{MK.hist.push(g.getImageData(0,0,mc.width,mc.height));if(MK.hist.length>20)MK.hist.shift()};
  let last=null;const pos=e=>{const r=mc.getBoundingClientRect();return [(e.clientX-r.left)*mc.width/r.width,(e.clientY-r.top)*mc.height/r.height]};   // V0.2.76 放大後座標要換算
  const zf=()=>{const z=MK.z||1;$('#crw').style.width=cv.width*z+'px';$('#crw').style.height=cv.height*z+'px';mc.style.touchAction=MK.pan?'auto':'none';$('#crw').style.touchAction=MK.pan?'auto':'none'};zf();
  $('#mkz').onclick=()=>{MK.z=({1:2,2:3,3:1})[MK.z||1];$('#mkz').textContent=`🔍 ${MK.z}×`;zf();if(MK.z>1&&!MK.pan)toast('放大了：按「✋ 移動」可以拖動畫面，再按一次回到塗抹',3000)};
  $('#mkpan').onclick=()=>{MK.pan=!MK.pan;$('#mkpan').classList.toggle('on',MK.pan);zf()};
  const line=(a,b)=>{g.globalCompositeOperation=MK.er?'destination-out':'source-over';g.strokeStyle='#ff2d55';g.lineWidth=MK.sz;g.lineCap=g.lineJoin='round';g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1]);g.stroke()};
  let r0=null,base=null;   // V0.2.19 ▭ 拉框：拖一個方框＝整塊塗滿（大範圍一下就好）
  mc.onpointerdown=e=>{if(MK.pan)return;e.preventDefault();mc.setPointerCapture(e.pointerId);snap();last=pos(e);if(MK.rect){r0=last;base=g.getImageData(0,0,mc.width,mc.height)}else line(last,last)};
  mc.onpointermove=e=>{if(!last)return;const p=pos(e);if(MK.rect&&r0){g.putImageData(base,0,0);g.globalCompositeOperation=MK.er?'destination-out':'source-over';g.fillStyle='#ff2d55';g.fillRect(Math.min(r0[0],p[0]),Math.min(r0[1],p[1]),Math.abs(p[0]-r0[0]),Math.abs(p[1]-r0[1]));return}line(last,p);last=p};
  mc.onpointerup=mc.onpointercancel=()=>{last=null;r0=null;base=null};
  $('#mkrc').onclick=()=>{MK.rect=!MK.rect;$('#mkrc').classList.toggle('on',MK.rect);toast(MK.rect?'▭ 拉框：拖一個方框整塊塗滿':'🖌 回到筆刷',1500)};
  $('#mksz').oninput=e=>{MK.sz=+e.target.value;LS.set('mk_sz',MK.sz);let d=$('#mkdot');if(!d){d=document.createElement('div');d.id='mkdot';$('#crw').appendChild(d)}
    Object.assign(d.style,{width:MK.sz+'px',height:MK.sz+'px',left:(mc.width-MK.sz)/2+'px',top:(mc.height-MK.sz)/2+'px'});clearTimeout(MK.dt);MK.dt=setTimeout(()=>d.remove(),700)};   // 拉筆刷大小時中間顯示一個圓（實際大小）
  $('#mker').onclick=()=>{MK.er=!MK.er;$('#mker').classList.toggle('on',MK.er)};
  $('#mkun').onclick=()=>{const d=MK.hist.pop();if(d)g.putImageData(d,0,0)};$('#mkcl').onclick=()=>{snap();g.clearRect(0,0,mc.width,mc.height)};
  const off=$('#mkoff');if(off)off.onclick=()=>{GMASK.delete(gKey(MK.k));o.remove();MK=null;gPrev();toast('不用局部了：整張照常改')};
  $('#mkx').onclick=()=>{o.remove();MK=null};
  $('#mkinv').onclick=()=>{MK.inv=!MK.inv;$('#mkinv').classList.toggle('on',MK.inv);$('#mkt').textContent=MK.inv?'🖌 塗要保留的地方':'🖌 塗要改的地方';toast(MK.inv?'塗到的地方保持原樣，其他地方照提示詞改（例如塗人物、換背景）':'塗到的地方照提示詞改，其他保持原樣',3000)};
  $('#mkok').onclick=()=>{const a=g.getImageData(0,0,mc.width,mc.height).data;let n=0;for(let i=3;i<a.length;i+=4)if(a[i]>20)n++;
    if(!n){GMASK.delete(gKey(MK.k));o.remove();MK=null;gPrev();return toast('沒有塗：整張照常改')}
    const out=document.createElement('canvas');out.width=im.naturalWidth;out.height=im.naturalHeight;const x=out.getContext('2d');x.fillStyle='#000';x.fillRect(0,0,out.width,out.height);
    const tmp=document.createElement('canvas');tmp.width=mc.width;tmp.height=mc.height;const t=tmp.getContext('2d');t.drawImage(mc,0,0);t.globalCompositeOperation='source-in';t.fillStyle='#fff';t.fillRect(0,0,tmp.width,tmp.height);
    const ft=+($('#mkft')||{}).value||0;LS.set('mk_ft',ft);if(ft)x.filter=`blur(${Math.round(ft/MK.k2)}px)`;x.drawImage(tmp,0,0,out.width,out.height);x.filter='none';if(MK.inv){x.globalCompositeOperation='difference';x.fillStyle='#fff';x.fillRect(0,0,out.width,out.height)}const key=gKey(MK.k);
    const inv=!!MK.inv;out.toBlob(b=>{b._inv=inv;GMASK.set(key,b);gMaskSave(key,b);o.remove();MK=null;gPrev();toast(`✔ 塗了 ${Math.round(n/(mc.width*mc.height)*100)}% 的範圍：只改這裡`,2500)},'image/png')}}
// ---- 常用提示詞：⭐ 存起來的＋最近常用的，點一下填進去
// V0.1.80 🪄 常用改法：分類點開，點一句就填進去（框裡已經有字就接在後面）；「🔒 保持臉不變」勾了會自動加在句尾
const GTPL=[['👗 衣服',['把衣服換成黑色西裝外套','換成白色連身裙','換成牛仔外套和白T恤','換成和服','換成運動服']],
 ['🏞 背景',['把背景換成海邊夕陽','背景換成東京街頭夜景','背景換成純白攝影棚','背景換成咖啡廳','把背景模糊（淺景深）']],
 ['💇 髮型妝容',['頭髮換成金色長捲髮','換成短髮','加上淡妝','換成紅色口紅']],
 ['💡 光線',['改成黃金時段的溫暖光線','改成柔和的攝影棚打光','改成電影感冷色調','改成晚上，有霓虹燈光']],
 ['🧹 修圖',['去掉背景裡的路人','去掉照片上的文字和浮水印','修復老照片：去掉刮痕、補上顏色','讓照片更清楚、細節更多','皮膚自然一點，去掉痘痘']],
 ['🎨 風格',['變成吉卜力動畫風格','變成3D皮克斯風格','變成水彩畫','變成鉛筆素描','變成寫實電影劇照']],
 ['🧍 姿勢表情',['讓她微笑','讓他雙手交叉站著','改成側身看鏡頭','改成坐在椅子上']],
 ['🎥 換角度',['鏡頭往左轉 45 度，從側前方拍','改成從正上方往下俯拍','改成低角度仰拍','鏡頭拉遠，拍到全身','鏡頭拉近，只拍上半身特寫']],
 ['📎 參考圖',['把衣服換成參考圖裡的衣服','把參考圖裡的商品放到她手上','背景換成參考圖裡的地方','照參考圖的畫風重畫','髮型換成參考圖裡的髮型']],
 ['🛍 商品',['把商品放在白色背景上，乾淨的電商主圖','商品放在木桌上，旁邊有植物，自然光','加上柔和的倒影和陰影','換成黑色款']]];
const GKEEP='，保持人物的臉、五官和身材完全不變';
function gTpl(){const box=$('#gtpl');if(!box)return;const open=LS.get('gtpl_o','');const keep=LS.get('gkeep',false);
  box.innerHTML=`<div class="gtcat"><span class="mu">🪄 常用改法</span>${GTPL.map(([c])=>`<button class="gpc ${open===c?'on':''}" data-tc="${esc(c)}">${c}</button>`).join('')}<label class="gpc kp ${keep?'on':''}"><input type="checkbox" id="gkeep" ${keep?'checked':''}>🔒 保持臉不變</label></div>`
   +(open?`<div class="gtlist">${(GTPL.find(x=>x[0]===open)||[0,[]])[1].map(t=>`<button class="gpc" data-tt="${esc(t)}">${esc(t)}</button>`).join('')}<button class="gpc add" data-tall="1">📚 這類全部各做一張</button></div>`:'');
  $('#gkeep').onchange=()=>{LS.set('gkeep',$('#gkeep').checked);gTpl();toast($('#gkeep').checked?'🔒 開始時會在提示詞後面加「保持臉不變」':'不加了',2000)};
  box.onclick=e=>{const c=e.target.closest('[data-tc]');if(c){LS.set('gtpl_o',open===c.dataset.tc?'':c.dataset.tc);gTpl();return}
    if(e.target.closest('[data-tall]')){const L=(GTPL.find(x=>x[0]===open)||[0,[]])[1],g=$('#gp');if(g.value.trim()&&!confirm(`換成「${open}」的 ${L.length} 句、每句各做一張？（現在框裡的字會被換掉）`))return;
      g.value=L.join('\n\n');g.rows=Math.min(12,L.length*2);LS.set('gprompt',g.value);$('#gml').checked=true;gMlInfo();LS.set('gml',true);toast(`📚 ${L.length} 句各做一張（「每一行當一個提示詞」已勾）：按開始`,3500);return}
    const t=e.target.closest('[data-tt]');if(!t)return;if(/參考圖/.test(t.dataset.tt)&&!GREF)setTimeout(()=>toast('記得按上面「📎 加參考圖」選那張圖',3500),1300);const g=$('#gp'),v=g.value.trim();g.value=v?v.replace(/[，。,.\s]+$/,'')+'，'+t.dataset.tt:t.dataset.tt;LS.set('gprompt',g.value);
    if(open==='🏞 背景'&&!GMASK.size&&!LS.get('tip_bgmask',false)){LS.set('tip_bgmask',true);toast('小技巧：想讓人物完全不變 → 照片右下角「🖌 局部」塗人物，再按「🔁 反過來：塗的保留」，就只換背景',7000)}else toast(v?'接在後面了':'已填入（可以再改）',1200)}}
// V0.2.12 開始按鈕上直接寫「會排幾張、大概多久」：照片數 × 張數 × 提示詞行數 × 流程數，時間用你實測的平均
function gGoLbl(){const b=$('#ggo');if(!b||b.disabled||!GWFS.length)return;const w=gWf();if(!w.name)return;const p=($('#gp')||{}).value||'';
  const np=w.need_img?Math.max(1,GIMGS.length+GFILES.length):1,nc=+($('#gc')||{}).value||1,nl=Math.max(1,/H3|minimax/i.test(w.name||'')?1:gFinal().length);
  const WL=gBoth()?gBigOn().map(x=>x[0]):[w.name];let n=0,sec=0;const PAIR=LS.get('gorder','txt')==='pair'&&np>1&&nl>1;WL.forEach(x=>{const k=(PAIR?Math.max(np,nl):np*nl)*nc;n+=k;sec+=k*(GSPD[x]||(BIG.find(y=>y[0]===x)||[])[3]||(/H3|影片/.test(x)?300:/合併/.test(x)?50:60))});
  const md=gModeOf(w.name),vb={edit:'改圖',merge:'合併',vid:'做影片',fl:'做影片'}[md]||'開始',un=md==='vid'||md==='fl'?'支':'張';const fl0=md==='fl'&&!(GSF[1]||[]).length&&!(GSI[1]||[]).length;
  const t=fl0?'▶ 先做結束畫面＋影片':(n>1||sec>=60?`▶ ${vb} · ${n} ${un} · 約 ${sec<90?Math.round(sec)+' 秒':Math.round(sec/60)+' 分'}`:`▶ ${vb}`);if(b.textContent!==t)b.textContent=t}
setInterval(()=>{if(CUR!=='gen'||document.hidden)return;gGoLbl();const f=$('#gpfix');if(f)f.style.display=/H3|影片/.test(($('#gw')||{}).value||'')?'none':''},800);   // 影片不用「補完整」
// V0.2.44 提示詞框跟著字數長高（最多 10 行），長的提示詞不用在小框裡捲
setInterval(()=>{const g=$('#gp');if(g&&CUR==='gen'&&!document.hidden&&document.activeElement!==g)gFit()},1500);   // 程式改了字（範本、積木…）也跟著變高
// V0.1.97 電腦瀏覽器：Ctrl＋V 直接貼上截圖／複製的圖當照片；Ctrl＋Enter 開始（在生圖頁）
document.addEventListener('paste',e=>{if(CUR!=='gen'||!$('#gpick'))return;const F=[...(e.clipboardData||{}).items||[]].filter(x=>x.kind==='file'&&/^image\//.test(x.type)).map(x=>x.getAsFile()).filter(Boolean);
  if(!F.length)return;e.preventDefault();F.forEach((f,i)=>{if(!f.name||f.name==='image.png'){try{Object.defineProperty(f,'name',{value:`貼上_${Date.now()}_${i}.png`})}catch(x){}}});gAddFiles(F);toast(`📋 貼上 ${F.length} 張`,1500)});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('#crp')){$('#crp').remove();CR=null;MK=null}});   // Esc 關掉裁切、局部
document.addEventListener('keydown',e=>{if(CUR==='gen'&&(e.ctrlKey||e.metaKey)&&e.key==='Enter'&&$('#ggo')&&!$('#ggo').disabled){e.preventDefault();gGo()}});
// V0.1.81 兩個定案流程互換：Qwen 做的覺得不夠好 → 一鍵「🏆 用 GROK 做一次」（同照片、同提示詞、GROK 自己的設定）；反過來也可以
function gOther(wf){const i=BIG.findIndex(b=>b[0]===wf);if(i>=0){const o=BIG[1-i];return [o[0],o[1]]}const M=[['兩張圖合併（INT8 快）','🏆'],['兩張圖合併（Qwen 快）','⚡']],j=M.findIndex(m=>m[0]===wf);if(j<0||!GWFS.some(x=>x.name===M[1-j][0]))return null;return M[1-j]}   // V0.2.85 合併也能互換
function gLow(wf){const L=['兩張圖合併（Qwen 2.1 省顯存）','兩張圖合併（FLUX 3 最小）'];return /^兩張圖合併/.test(wf||'')&&wf!==L[1]&&GWFS.some(x=>x.name===L[wf===L[0]?1:0])?L[wf===L[0]?1:0]:''}
async function gOtherGo(id,wf){const r=await api('/api/gen_act',{a:'other',id,wf,params:LS.get('gpar:'+wf,{})});toast(r.ok?r.message:(r.message||'失敗'),3500);if(r.ok){if(CUR==='gen')gJobs();else hLoad(true)}}
// V0.2.08 📎 參考圖：第二張圖（衣服、商品、地點、畫風…），提示詞寫「參考圖」指它（例如：把衣服換成參考圖裡的衣服）；GROK、Qwen 2.1 都能用
let GREF=LS.get('gref','')||null;
function gRef(){const box=$('#gref');if(!box)return;const u=GREF?(GREF instanceof File?(GREF._u||(GREF._u=URL.createObjectURL(GREF))):IMGT('inputs/'+GREF)):'';
  box.innerHTML=GREF?`<div class="grefc"><img src="${u}"><div class="grow"><b>📎 參考圖</b><div class="mu">提示詞寫「參考圖」指它，例如：把衣服換成參考圖裡的衣服${/Qwen 2\.1/.test(($('#gw')||{}).value||'')?'<br><span style="color:var(--orange)">⚡ Qwen 帶參考圖比較弱，衣服／商品要像的話用 🏆 GROK</span>':''}</div></div><button class="pill" id="grefc">換</button><button class="pill er" id="grefx">✕</button></div>`:`<button class="gpc add" id="grefb">📎 加參考圖（衣服、商品、地點、畫風…）</button>${LS.get('gref_hist',[]).length?`<span class="grefh"><span class="mu">最近用過：</span>${LS.get('gref_hist',[]).map(n=>`<img src="${IMGT('inputs/'+n)}" data-rh="${esc(n)}" onerror="this.remove()">`).join('')}</span>`:''}`;
  $$('[data-rh]',box).forEach(i=>i.onclick=()=>{GREF=i.dataset.rh;LS.set('gref',GREF);gRef();if(!/參考圖/.test($('#gp').value)){LS.set('gtpl_o','📎 參考圖');gTpl()}toast('📎 用這張當參考圖',1500)});
  const b=$('#grefb')||$('#grefc');if(b)b.onclick=()=>$('#grf').click();const x=$('#grefx');if(x)x.onclick=()=>{GREF=null;LS.set('gref','');gRef()};
  $('#grf').onchange=()=>{const f=$('#grf').files[0];$('#grf').value='';if(!f)return;GREF=f;gRef();
    (async()=>{try{const bl=await shrink(f),r=await api('/api/gen_upload',await bl.arrayBuffer(),true);if(r.ok&&GREF===f){GREF=r.img;LS.set('gref',GREF);LS.set('gref_hist',[GREF].concat(LS.get('gref_hist',[]).filter(x=>x!==GREF)).slice(0,8));gRef()}}catch(e){}})();const g=$('#gp');if(!/參考圖/.test(g.value)){LS.set('gtpl_o','📎 參考圖');gTpl()}toast('📎 好了：提示詞裡寫「參考圖」指這張（下面有現成的句子）',3500)}}
// V0.1.98 📌 我的配方：最上面一排，點一下＝流程、提示詞、畫質等設定、保持臉不變一次套好（只差選照片）；長按（或右邊 ✕）刪掉
function gRcp(R){const box=$('#grcp');if(!box)return;if(!R.length){box.innerHTML='';return}
  box.innerHTML=`<span class="mu">📌 我的配方</span>${R.map((r,i)=>`<span class="gpc rc" data-ri="${i}" title="${esc(r.wf)}${r.both?'＋兩個都跑':''}：${esc(r.prompt)}">${r.ref?'📎 ':''}${esc(r.name)}<i data-rdel="${i}">✕</i></span>`).join('')}`;
  box.onclick=async e=>{const d=e.target.closest('[data-rdel]');if(d){e.stopPropagation();const r=R[+d.dataset.rdel];if(confirm(`刪掉配方「${r.name}」？`)){await api('/api/prompts',{a:'rdel',r});gPl()}return}
    const c=e.target.closest('[data-ri]');if(!c)return;const r=R[+c.dataset.ri];if(!GWFS.some(w=>w.name===r.wf))return toast('這個配方的流程不見了：'+r.wf,4000);
    Object.entries(r.params||{}).forEach(([w,o])=>LS.set('gpar:'+w,o));LS.set('gkeep',!!r.keep);LS.set('gboth',!!r.both);$('#gw').value=r.wf;$('#gp').value=r.prompt;LS.set('gprompt',r.prompt);if(r.ref){GREF=r.ref;LS.set('gref',GREF)}gRef();gWfInfo();gTpl();
    toast(`📌 套用「${r.name}」：選照片按開始就好`,2500);const pk=$('#gcard1');if(pk)pk.scrollIntoView({behavior:'smooth'})}}
async function gPl(){const box=$('#gpls');if(!box)return;const r=await api('/api/prompts');if(!r.ok||!$('#gpls'))return;const all=LS.get('gpl_all',false);
  const S=r.saved||[],R=r.recent||[],cut=t=>t.length>22?t.slice(0,22)+'…':t;
  const chips=S.map(t=>`<span class="gpc sv" data-pt="${esc(t)}" title="${esc(t)}">★ ${esc(cut(t))}<i data-pdel="${esc(t)}">✕</i></span>`).concat(R.map(t=>`<span class="gpc" data-pt="${esc(t)}" title="${esc(t)}">🕘 ${esc(cut(t))}</span>`));
  gRcp(r.recipes||[]);
  box.innerHTML=`<button class="gpc add" id="gpsave">⭐ 存這句</button><button class="gpc add" id="grsave">📌 存成配方</button>${chips.slice(0,all?99:6).join('')}${chips.length>6?`<button class="gpc more" id="gpmore">${all?'收起':'更多 '+(chips.length-6)}</button>`:''}`;
  $('#grsave').onclick=async()=>{const p=$('#gp').value.trim(),wf=$('#gw').value;if(!wf)return toast('先選流程');const nm=prompt('配方名稱（例如：換西裝、證件照、穿公司制服）\n會記住：流程'+(gBoth()?'（兩個都跑）':'')+'、提示詞、畫質和其他設定、保持臉不變'+(typeof GREF==='string'&&/參考圖/.test(p)?'、📎 參考圖':''),p.slice(0,12));if(!nm||!nm.trim())return;
    const W=gBoth()?gBigOn().map(b=>b[0]):[wf],params={};W.forEach(w=>params[w]=LS.get('gpar:'+w,{}));
    await api('/api/prompts',{a:'rsave',r:{name:nm.trim(),wf,both:gBoth(),prompt:p,params,keep:LS.get('gkeep',false),ref:typeof GREF==='string'&&/參考圖/.test(p)?GREF:''}});toast('📌 存好了：生圖頁最上面點一下就套用',3000);gPl()};
  $('#gpsave').onclick=async()=>{const t=$('#gp').value.trim();if(!t)return toast('先打提示詞');await api('/api/prompts',{a:'save',p:t});toast('⭐ 存起來了');gPl()};
  const m=$('#gpmore');if(m)m.onclick=()=>{LS.set('gpl_all',!all);gPl()};
  box.onclick=async e=>{const d=e.target.closest('[data-pdel]');if(d){e.stopPropagation();if(confirm('不要這句了？'))await api('/api/prompts',{a:'del',p:d.dataset.pdel});gPl();return}
    const c=e.target.closest('[data-pt]');if(c){$('#gp').value=c.dataset.pt;LS.set('gprompt',c.dataset.pt);toast('已填入（可以再改）',1200)}}}
// ================= V0.4.85 🖼 圖片／🎬 影片 分成兩塊（影片那邊原封不動，只是搬過去）。圖片這邊「要加什麼」用勾的：擺姿勢、換衣服、拿商品、換場景，可以一起勾
const gIsVid=w=>!!w&&(!!w.video_out||(w.kinds||[]).includes('video')||/影片|H3/.test(w.name||''));
const GMK={edit:'img',merge:'img',vid:'vid',fl:'vid'};
let GKIND=LS.get('gkind','img')==='vid'?'vid':'img',GKF={};
{const o=LS.get('glane',null);if(o!==null&&LS.get('glane:vid',null)===null)LS.set('glane:vid',o)}   // 以前「用哪台算」只記一個：留給影片那邊；圖片從「自動」開始（幫手那台不一定有改圖的模型）
const gLaneCur=()=>LS.get('glane:'+GKIND,'');
const gKindOf=n=>gIsVid(GWFS.find(x=>x.name===n))?'vid':'img';
function gKindPaint(){const box=$('#gkind');if(!box)return;
  box.innerHTML=[['img','🖼','圖片','改圖、合併、擺姿勢、換衣服'],['vid','🎬','影片','照片變影片、首尾幀、影片換人']].map(([k,ic,n,t])=>`<button class="gkb ${k===GKIND?'on':''}" data-gk="${k}"><span>${ic}</span><b>${n}</b><small>${t}</small></button>`).join('');
  box.onclick=e=>{const b=e.target.closest('[data-gk]');if(b)gKindSet(b.dataset.gk)};
  $$('#gw optgroup').forEach(g=>{const fv=g.label.includes('⭐'),gk=g.label.includes('Grok'),side=wfSide();const off=side==='fav'?!fv:side==='grok'?!gk:fv||gk||(GKIND==='vid')!==g.label.startsWith('🎬');g.hidden=off;g.disabled=off});   // 選單只列這一邊的流程（另一邊的還在，別的功能切得過去）
  const sh=(q,on)=>{const x=$(q);if(x)x.style.display=on?'':'none'},mx=mxShow();
  sh('#gposeb',GKIND==='img'&&!mx&&!mpShow());sh('#goutb',GKIND==='img'&&!mx);sh('#gdanb',GKIND==='vid');sh('#gvedb',GKIND==='vid')}
function gKindSync(){const w=gWf();if(w.name){const s=w.fav?'fav':w.grok?'grok':'claude';if(s!==wfSide())sideSet(s,true)}if(w.name){const k=gIsVid(w)?'vid':'img';LS.set('gkind_wf:'+k,w.name);if(k!==GKIND){GKIND=k;LS.set('gkind',k)}}gKindPaint()}   // 分頁跟著流程走：從歷史、配方、其他按鈕切到另一邊的流程，分頁自己跳過去
function gKindSet(k){if(k===GKIND)return;const side=wfSide(),L=GWFS.filter(w=>(gIsVid(w)?'vid':'img')===k&&!w.err&&(side==='fav'?w.fav:side==='grok'?w.grok:!w.fav&&!w.grok));if(!L.length)return toast(k==='vid'?'還沒有影片的流程':'還沒有圖片的流程',3000);
  const last=LS.get('gkind_wf:'+k,''),D=k==='img'?['GROK 改圖（INT8 快）','Qwen 2.1 Turbo 改圖']:['H3 照片動起來','H3 照片動起來（臉穩定）'];
  const pick=L.find(w=>w.name===last)||L.find(w=>D.includes(w.name))||L[0],g=$('#gp');
  if(g){LS.set('gprompt:k:'+GKIND,g.value);g.value=LS.get('gprompt:k:'+k,'');LS.set('gprompt',g.value)}   // 圖片、影片各記自己的提示詞
  gFlush();LS.set('gimgs:k:'+GKIND,GIMGS);LS.set('gslots:k:'+GKIND,GSI);GKF[GKIND]=[GFILES,GSF];   // 選好的照片／影片也各記各的：切過去看一下再切回來，原本選的還在（以前切到要放影片的流程，照片會被收掉）
  GIMGS=LS.get('gimgs:k:'+k,[]).filter(x=>typeof x==='string');GSI=LS.get('gslots:k:'+k,[]);[GFILES,GSF]=GKF[k]||[[],[]];LS.set('gimgs',GIMGS);LS.set('gslots',GSI);
  GKIND=k;LS.set('gkind',k);LS.set('gboth',false);$('#gw').value=pick.name;gWfInfo();gPrev();scrollTo({top:0,behavior:'smooth'})}
// ---- 圖片：「要加什麼」。圖1＝要改的那個人；勾一個就多一張參考圖。固定順序：姿勢 → 衣服 → 商品 → 場景
const MXF=[['pose','🦴','擺姿勢','照骨架、或照另一張照片的動作'],['cloth','👗','換衣服','穿上另一張圖的衣服'],['prod','🛍','拿商品','手上拿著另一張圖的東西'],['scene','🏞','換場景','站到另一張圖的地方']];
/*MXPURE-BEGIN 下面這幾個只管「怎麼配」，不碰畫面（tools/check.py 會單獨拿出來跑）*/
const MX_PARTS=[['整套','衣服'],['上衣','上衣'],['褲子／裙子','下身（褲子或裙子）'],['外套','外套'],['鞋子','鞋子'],['包包／配件','包包和配件'],['帽子','帽子']];
const MX_WHERE=[['不指定',''],['中間','站在畫面中間'],['左邊','站在畫面左邊三分之一處'],['右邊','站在畫面右邊三分之一處'],['坐著','自然地坐在場景裡適合坐的地方'],['遠一點','站在比較遠的地方，人小一點、看得到整個場景'],['近一點','靠近鏡頭，拍到上半身']];
const MX_HAND=[['不指定',''],['右手','用右手'],['左手','用左手'],['雙手','用雙手']];
const MX_ORDER=['pose','cloth','prod','scene'],MX_NAME={pose:'姿勢',cloth:'衣服',prod:'商品',scene:'場景'};
function mxSay(K){   // V0.5.03 看骨架是站、坐還是躺，用文字再講一次：圖一坐著、要站起來的時候，只給骨架圖常常不照做
  const v=i=>K[i]&&K[i][2]>0?K[i]:null,avg=(a,b)=>a&&b?[(a[0]+b[0])/2,(a[1]+b[1])/2]:a||b,nk=v(1),hp=avg(v(8),v(11));if(!nk||!hp)return '';
  const dx=Math.abs(hp[0]-nk[0]),dy=hp[1]-nk[1],T=Math.hypot(dx,dy);if(T<1)return '';if(dx>Math.abs(dy)*1.6)return '人是躺著的，圖1的人也要躺下來';if(dy<=0)return '';
  const L=[[8,9,10],[11,12,13]].filter(q=>q.every(v)).map(q=>[(v(q[1])[1]-v(q[0])[1])/T,(v(q[2])[1]-v(q[0])[1])/T]);if(!L.length)return '';
  if(L.some(l=>l[0]>.55&&l[1]>1.2))return '人是站著的，腿伸直、腳踩在地上撐住全身；圖1的人原本是坐著或躺著的話，要站起來，不要留著原本的坐姿，被擋住的腿和腳補完整';
  if(L.length===2&&L.every(l=>l[0]<.45&&l[1]>.3))return '人是坐著的，膝蓋彎著；圖1的人原本是站著的話，要坐下來';return ''}
function mxClause(k,o,n){o=o||{};const P='圖'+n;
  if(k==='pose')return (o.kind==='photo'?`讓圖1的人做出跟${P}裡的人一模一樣的姿勢和動作，頭、手、腳和身體的角度都一樣；${P}只拿來看姿勢，不要畫進${P}的人、衣服和背景`:`讓圖1的人擺出${P}骨架圖的姿勢，頭、手、腳和身體的角度都照骨架；${P}只是姿勢參考，不要把骨架的線條和圓點畫出來`)+(o.back?'；人是背對鏡頭的':'')+(o.say?'；'+o.say:'');
  if(k==='cloth'&&o.cov){const c=mxClause(k,Object.assign({},o,{cov:false}),n);return c+covTxt(n,o.hair)}
  if(k==='cloth'&&o.hair)return mxClause(k,Object.assign({},o,{hair:false}),n).replace('只穿這一件','只穿這一套')+'；'+hairTxt(n,o.ang||(!o.names&&(o.part||'衣服')==='衣服'));
  if(k==='cloth'&&o.ang)return `讓圖1的人穿上${P}的衣服，款式、顏色、圖案和材質都跟${P}一樣，自然合身；${P}裡並排的是同一件衣服的不同角度，圖1的人朝哪個方向就照那個角度畫，只穿這一件、不要畫出並排的樣子`;
  if(k==='cloth'){const pt=o.part||'衣服';return o.names?`讓圖1的人穿上${P}裡的這幾件衣服（${o.names}），款式、顏色、圖案和材質都跟${P}一樣，自然合身`:pt==='衣服'?`讓圖1的人穿上${P}的衣服，款式、顏色、圖案和材質都跟${P}一樣，自然合身`:`讓圖1的人換上${P}的${pt}，款式、顏色、圖案和材質都跟${P}一樣，自然合身，身上其他的衣物不變`}
  if(k==='prod')return `讓圖1的人${o.hand||''}自然地拿著${P}的商品，手勢自然、握法合理；商品的外型、顏色、文字和標誌都跟${P}一模一樣，大小比例正確`;
  if(k==='scene')return `把圖1的人放進${P}的場景裡${o.where?'，'+o.where:''}；場景照${P}，光線、色調和陰影跟場景一致，人的大小比例自然，像真的在那裡拍的`;
  return ''}
function mxKeep(F,S){const K=['臉','五官','髮型','身材'];   // 這一步沒有要改的，全部寫明「不變」：勾越多越要講清楚，才不會顧了這個、壞了那個
  if(!F.includes('cloth'))K.push('衣服');else if((S.cloth||{}).hair)K.splice(2,1);
  if(!F.includes('pose')&&!(F.includes('scene')&&/坐/.test((S.scene||{}).where||'')))K.push(F.includes('prod')?'姿勢（除了拿商品的那隻手）':'姿勢');
  if(!F.includes('scene'))K.push('背景');
  return '圖1人物的'+K.join('、')+'完全不變'}
function mxPrompt(F,S,extra){const C=F.map((k,i)=>mxClause(k,S[k],i+2)),ex=String(extra||'').trim().replace(/[，。,.\s]+$/,'');
  const body=F.length>1?`同時做到下面 ${F.length} 件事，每一件一樣重要、都要做到：`+C.map((c,i)=>`${'①②③'[i]}【${MX_NAME[F[i]]}】${c}`).join('。')+'。'+mxKeep(F,S)+'；最後要像同一次拍出來的一張自然的照片':C[0]+'。'+mxKeep(F,S);
  return body+(ex?'。另外：'+ex:'')}
function mxPlan(S,extra,has3,split){const A=MX_ORDER.filter(k=>S[k]&&S[k].on&&S[k].img);if(!A.length)return [];   // 一次最多帶兩張參考圖（模型吃三張圖）：勾三個以上就分兩步，第二步接著第一步的結果
  const per=has3&&!(split&&A.length===2)?2:1,G=[];for(let i=0;i<A.length;i+=per)G.push(A.slice(i,i+per));   // split＝勾兩個時也分兩步做（一次只顧一樣，比較穩；時間兩倍）
  return G.slice(0,2).map((F,i)=>({feats:F,refs:F.map(k=>S[k].img),prompt:mxPrompt(F,S,i===0?extra:'')}))}
// V0.5.18 💇 髮型也照圖二（整套 cosplay）：原本「髮型不變」那幾個字要拿掉，不然跟後面打架；圖二是公仔、動漫角色也畫成真人
const HAIR_RE=/髮型也換成圖/,CLOTH0='讓圖1的人穿上圖2的衣服，款式、顏色、圖案和材質都跟圖2一樣，自然合身；圖1人物的臉、五官、髮型、身材、姿勢和背景完全不變';
const hairFree=q=>String(q||'').split(/(?<=[，；。,\n])/).map(x=>/不變|保持|保留/.test(x)?x.replace(/、(?:髮型|頭髮)(?=[、和，；。]|完全|不變|$)/g,'').replace(/(?:髮型|頭髮)、/g,'').replace(/和(?:髮型|頭髮)(?=完全|不變|都)/g,''):x).join('');
const hairTxt=(n,full)=>`圖1的人髮型也換成圖${n}的髮型：髮色、長短、瀏海、分線、捲度和綁法都照圖${n}，原本的頭髮不要留著`+(full?`；圖${n}身上有的髮箍、頭飾、帽子、脖圍、圍巾、手套、褲子、襪子、鞋子，整套都要穿戴上，不要漏掉，圖${n}沒有的不要多加`:'')+`；圖${n}就算是公仔、模型或動漫角色，也要畫成真人 cosplay 的樣子，真的頭髮、真的布料，圖1的人還是原本的真人`;
const HAIR_KIT=n=>`圖${n}身上有的脖圍、圍巾、手套、腰帶、褲子或裙子、襪子、鞋子也一起換上`;
function hairPrompt(q){   // V0.5.20 一次做完：衣服和頭髮並排講、一樣重。0.5.18 是衣服講一句、頭髮講一長串，模型常常只換頭髮
  q=String(q||'').trim()||CLOTH0;if(HAIR_RE.test(q)||!/圖2/.test(q)||!/衣|穿|裙|褲|帽|換上/.test(q))return q;
  const m=/^讓圖1的人穿上圖2的衣服[，。][^；]{0,50}自然合身；圖1人物的臉、五官、髮型、身材、姿勢和背景完全不變/.exec(q);
  if(m){const wr=WEAR_RE.exec(q),wt=wr?wr[0].replace(/^。|。$/g,''):'',ex=(wr?q.replace(WEAR_RE,'。'):q).slice(m[0].length).replace(/^[，；。,.\s]+|[，；。,.\s]+$/g,'');return '同時做到兩件事，一樣重要、都要做到：①【衣服】把圖1的人身上原本的衣服整套換掉，穿上圖2的整套服裝，款式、顏色、圖案、材質都跟圖2一樣，自然合身；'+(wt?wt+'；':'')+HAIR_KIT(2)+'。②【頭髮】圖1的人髮型也換成圖2的髮型和頭飾，髮色、長短、瀏海、綁法都照圖2。衣服一定要換，不能只換頭髮。圖2是公仔或動漫角色的話，衣服和頭髮畫成真實的布料和髮絲。圖1人物的臉、五官、身材、姿勢和背景完全不變'+(ex?'。另外：'+ex:'')}
  return hairFree(q).replace(/[，；。,.\s]+$/,'')+'。同時，'+hairTxt(2,false)+'；衣服也一定要照前面說的換，不能只換頭髮'}
const WEAR_RE=/。?衣服的樣子：[^。]*。?/;
function wearPut(q,t,def){q=String(q||'').trim();if(!q&&def)q=CLOTH0;t='衣服的樣子：'+String(t||'').replace(/。/g,'，').trim();if(WEAR_RE.test(q)){const r=q.replace(WEAR_RE,m=>(m[0]==='。'?'。':'')+t+(m.slice(-1)==='。'&&m.length>1?'。':''));return r}return (q?q.replace(/[，；。,.\s]+$/,'')+'。':'')+t}   // V0.5.21 補穿著
const hairCan=q=>{q=String(q||'').trim()||CLOTH0;return !HAIR_RE.test(q)&&hairPrompt(q)!==q};
const hairStep=()=>'圖1的人髮型也換成圖2的髮型：髮色、長短、瀏海、分線、捲度和綁法都照圖2，圖2頭上的髮箍、頭飾、帽子也一起戴上，原本的頭髮不要留著。圖2是公仔或動漫角色的話，頭髮畫成真實的髮絲。圖1的人身上的衣服已經換好了，衣服、鞋子、臉、五官、身材、姿勢和背景完全不變';   // V0.5.20 分兩步的第二步：只換頭髮
const covTxt=(n,hr)=>`；圖${n}那個人的臉已經塗掉，只拿來看衣服${hr?'、髮型':''}和頭飾，圖1的人保留自己的臉、五官清楚完整`;
function facePrompt(q,cov){q=String(q||'').replace(/[，；。,.\s]+$/,'');if(!/圖2/.test(q)||!/衣|穿|裙|褲|帽|頭飾/.test(q))return q;return q+(cov?covTxt(2,HAIR_RE.test(q)):/圖2.{0,8}臉/.test(q)?'':'；臉一律照圖1，不要用圖2那個人的臉')}   // V0.5.05 換衣服時臉被圖二帶過來：每次都講清楚
function angPrompt(q,two){return String(q||'').replace(/[，；。,.\s]+$/,'')+(two?'。圖2和圖3是同一件衣服的不同角度':'。圖2裡並排的是同一件衣服的不同角度')+'，用來看清楚正面、側面和背面的樣子；圖1的人朝哪個方向，就照那個角度畫這件衣服。只有圖1這一個人、只穿這一'+(HAIR_RE.test(q)?'套':'件')+'，不要畫出並排的樣子'}   // V0.5.04
function mpPrompt(q,o){   // V0.5.02 兩張圖合併＋姿勢：原本那句寫「姿勢不變」的拿掉（不然跟骨架打架），鏡頭角度也照骨架；背景留同一個地方
  let t=String(q||'').trim()||'讓圖1的人穿上圖2的衣服，款式、顏色、圖案和材質都跟圖2一樣，自然合身；圖1人物的臉、五官、髮型、身材、姿勢和背景完全不變';
  t=t.replace(/、姿勢(?=[和、])/g,'').replace(/[和、]姿勢(?=(完全)?不變)/g,'').replace(/和背景(?=(完全)?不變)/g,'').replace(/[，；。,.\s]+$/,'');
  return t+'。同時，'+mxClause('pose',o,3)+'；鏡頭的角度、遠近，還有人在畫面裡的大小和位置也照圖3。背景跟圖1是同一個地方，角度跟著鏡頭調整'}
function moodPrompt(q,m){   // V0.5.19 🌅 畫面氣氛：背景的地方不變，但光線要准它改，不然「背景完全不變」會打架
  m=String(m||'').trim().replace(/[，；。,.\s]+$/,'');q=String(q||'').trim();if(!m)return q;const t='整張畫面的光線和氣氛：'+m;
  if(!q)return '圖中的人物、衣服、姿勢，還有房間和擺設都不變，只改光線和氣氛。'+t;if(q.includes(m))return q;
  let hit=false;q=q.split(/(?<=[，；。\n])/).map(x=>{if(!/不變/.test(x)||!/背景/.test(x))return x;hit=true;return x.replace(/[、和]背景(?=完全|不變|都)/g,'').replace(/背景[、和]/g,'')}).join('');
  return q.replace(/[，；。,.\s]+$/,'')+(hit?'。背景是同一個地方，格局和擺設不變，光線可以改':'')+'。'+t}
/*MXPURE-END*/
let MX=(()=>{const o=LS.get('gmx',null)||{};MXF.forEach(([k])=>{o[k]=Object.assign({on:false,img:''},o[k]||{})});o.mpose=Object.assign({on:false,img:''},o.mpose||{});return o})();
const mxSave=()=>LS.set('gmx',MX);
function mxShow(){const w=gWf();return GKIND==='img'&&!!w.name&&!!w.need_img&&(w.n_img||0)<=1&&!w.err&&!/去背/.test(w.name)}
// V0.5.02 兩張圖合併也可以勾「擺姿勢」：圖一人物、圖二衣服、圖三骨架，一次做完（跟「改一張圖」的勾分開記）
function mpShow(){const w=gWf();return GKIND==='img'&&/^兩張圖合併/.test(w.name||'')&&w.name!==MPW&&(w.n_img||0)===2&&GWFS.some(x=>x.name===MPW&&!x.err)}
const mpOn=()=>mpShow()&&MX.mpose.on;
function mpDraw(box){const o=MX.mpose,H=LS.get('gmx_h:mpose',[]).filter(x=>x!==o.img).slice(0,6);
  box.innerHTML=`<div class="mxrow"><button class="mxt ${o.on?'on':''}" data-mpt="1"><i>${o.on?'☑':'☐'}</i><span>🦴</span><b>擺姿勢</b><small>動作和鏡頭角度照骨架</small></button></div>${o.on?`<div class="mxc ${o.img?'':'need'}"><div class="mxth">${o.img?`<img src="${IMGT('inputs/'+o.img)}">`:'還沒選'}</div><div class="mxb"><div class="row" style="align-items:center"><b>🦴 擺姿勢</b>${o.img?'<span class="gt">圖3</span>':''}<span class="mu" style="font-size:12px">${!o.img?'<span style="color:var(--orange)">還沒選圖</span>':o.kind==='photo'?'照這張照片裡的人的動作':'骨架圖'+(o.back?'（背面）':'')}</span></div>
    <div class="row"><button class="pill acc" data-mpp="1">🦴 擺一個（3D 人偶、骨架庫）</button><button class="pill" data-mpf="1">📷 用照片裡的動作</button></div>${pzBits(o,'mpose')}${H.length?`<div class="mxh"><span class="mu">最近用過：</span>${H.map(x=>`<img src="${IMGT('inputs/'+x)}" data-mph="${esc(x)}" loading="lazy" onerror="this.remove()">`).join('')}</div>`:''}</div></div>`:''}<div class="mxsum">${!o.on?'不勾：圖一的人穿圖二的衣服，姿勢不變。':!o.img?'<span style="color:var(--orange)">還沒選姿勢</span>':'圖一的人＋圖二的衣服＋這個姿勢，一次做完。固定用 🏆 Qwen 2.1。'}</div>${o.on&&o.img?`<details class="mxd"><summary class="mu">看實際會送出的提示詞</summary><pre>${esc(mpPrompt((hairTwo()?x=>x:hairQ)(($('#gp')||{}).value),o))}</pre></details>`:''}`;
  box.onclick=e=>{const h=e.target.closest('[data-mph]');if(h){mxSet('mpose',Object.assign({img:h.dataset.mph,ph:'',say:'',sk:'',pmsg:''},LS.get('gmx_m',{})[h.dataset.mph]||{}));return}
    if(e.target.closest('[data-mpt]')){o.on=!o.on;mxSave();gMx();return}if(e.target.closest('[data-mpp]'))return psOpen();if(e.target.closest('[data-mpf]'))mxPick('mpose')};
  const fi=$('#mxf');if(fi)fi.onchange=()=>{const F=[...fi.files],k=fi.dataset.k;fi.value='';if(F.length&&k)mxFiles(F,k)}}
const mxOn=()=>mxShow()?MX_ORDER.filter(k=>MX[k].on):[];
const mxWf2=()=>xWf(['兩張圖合併（INT8 快）','兩張圖合併（Qwen 快）'],/^兩張圖合併/),mxWf3=()=>xWf([],/^三張圖合併/);
const mxAuto=t=>!t||/^讓(人物擺出參考圖姿勢|圖一人物嚴格遵循圖二姿態圖動作改變)(，背對鏡頭)?$/.test(t)||/^讓人物換上參考圖裡的這幾件衣服/.test(t)||OF_MODES.some(m=>t===m[2])||GMRG.some(m=>t===m[2]);   // 以前自動填的那幾句（講的是「參考圖」）：現在用勾的，不用再帶
function mxSet(k,o){MX[k]=Object.assign({},MX[k],o,{on:true});if(k==='cloth'&&o.img)MX[k].cov=isCov(o.img);if(o.img){const K='gmx_h:'+k;LS.set(K,[o.img].concat(LS.get(K,[]).filter(x=>x!==o.img)).slice(0,8));
    const M=LS.get('gmx_m',{});M[o.img]={kind:MX[k].kind||'',back:!!MX[k].back,names:MX[k].names||'',ang:!!MX[k].ang,ph:MX[k].ph||'',say:MX[k].say||'',sk:'',pmsg:''};const ks=Object.keys(M);if(ks.length>60)delete M[ks[0]];LS.set('gmx_m',M)}mxSave();gMx()}   // 每張圖記著它是骨架還是照片、是不是拼起來的衣服：從「最近用過」挑回來才不會配錯句子
async function mxFile(k,f){toast('上傳中…',20000);let bl;try{bl=await shrink(f)}catch(e){return toast('這張讀不到'+(/heic|heif/i.test(f.name||'')?'（HEIC 格式請先存成 JPG）':''),5000)}
  const r=await api('/api/gen_upload',await bl.arrayBuffer(),true);if(!r.ok)return toast('✖ 上傳失敗：'+(r.message||''),4000);
  toast('✔ 放好了',1200);mxGot(k,r.img)}
function mxGot(k,img){if(/pose$/.test(k))return pzFrom(k,img);mxSet(k,Object.assign({img},k==='cloth'?{names:'',ang:false}:{}))}
function mxPick(k){const c=k==='cloth';pickSrc(false,()=>{const i=$('#mxf');i.dataset.k=k;i.multiple=c;return i},r=>c&&r.length>1?mxAng(r):mxGot(k,r[0]),c)}
async function mxFiles(F,k){if(k!=='cloth'||F.length<2)return mxFile(k,F[0]);const N=[];for(const f of F.slice(0,3)){toast('上傳中…',20000);try{const r=await api('/api/gen_upload',await (await shrink(f)).arrayBuffer(),true);if(r.ok)N.push(r.img)}catch(e){}}if(!N.length)return toast('✖ 上傳失敗',4000);N.length>1?mxAng(N):mxGot(k,N[0])}
async function mxAng(N){const L=N.slice(0,3);if(N.length>3)toast('同一件衣服最多用 3 個角度，先用前 3 張',4000);const im=await angJoin(L);if(!im)return toast('✖ 拼圖沒成功，再試一次',4000);mxSet('cloth',{img:im,part:'衣服',names:'',ang:true});toast(`👗 同一件的 ${L.length} 個角度放好了`,3000)}
// 同一件衣服的不同角度：左右排、同高，拼成一張（每一面盡量大）
async function angJoin(N){try{const I=await Promise.all(N.map(n=>new Promise((r,x)=>{const i=new Image();i.onload=()=>r(i);i.onerror=x;i.src=IMGU('inputs/'+n)})));const H=1280,g0=24,W=I.map(i=>Math.round(i.naturalWidth*H/i.naturalHeight)),c=document.createElement('canvas');c.width=W.reduce((a,b)=>a+b,0)+g0*(I.length-1);c.height=H;const g=c.getContext('2d');g.fillStyle='#fff';g.fillRect(0,0,c.width,H);let x=0;I.forEach((i,k)=>{g.drawImage(i,x,0,W[k],H);x+=W[k]+g0});const b=await new Promise(r=>c.toBlob(r,'image/jpeg',.94)),r=await api('/api/gen_upload',await b.arrayBuffer(),true);return r.ok?r.img:null}catch(e){return null}}
const angOn=()=>{const n=((GSF[1]||[]).length||(GSI[1]||[]).length);return n>1&&n<4&&/^兩張圖合併/.test(gWf().name||'')&&LS.get('gang',false)}
function mxQual(){let it=null;GDEF.forEach(g=>g.items.forEach(x=>{if(!it&&/\.scale_to_length$/.test(x.id)&&(x.type==='int'||x.type==='float'))it=x}));if(!it)return {};const O=LS.get(PK(),{});return it.id in O?{'15.scale_to_length':+O[it.id]}:{}}   // 上面選的畫質（快／標準／精細）也套到這裡
async function mxClean(wn,saved){   // 之前說好「只用乾淨的模型、不用成人向的」：流程裡掛的 LoRA 名字是 snofs／nsfw 這類的，這條路把它的強度設 0（等於不掛）。舊的流程照你原本的，不動
  try{const r=await api(U('/api/gen_params',{wf:wn})),I=(r.groups||[]).flatMap(g=>g.items||[]),O={};
    I.forEach(it=>{const m=/^(.+)\.lora_name$/.exec(it.id);if(!m||!/snofs|nsfw/i.test(String(it.id in saved?saved[it.id]:it.value)))return;[m[1]+'.strength_model',m[1]+'.strength_clip'].forEach(k=>{if(I.some(x=>x.id===k))O[k]=0})});return O}catch(e){return {}}}
function gMx(){const sec=$('#gmxc'),box=$('#gmx');if(!sec||!box)return;if(mpShow()){sec.style.display='';gKindPaint();return mpDraw(box)}const show=mxShow();sec.style.display=show?'':'none';gKindPaint();if(!show)return;
  const A=mxOn(),h3=!!mxWf3(),sp=!!LS.get('gmx_split',false),P=mxPlan(MX,'',h3,sp),num={},nm=k=>MXF.find(m=>m[0]===k)[2];
  P.forEach((ps,pi)=>ps.feats.forEach((k,i)=>num[k]=(P.length>1?`第 ${pi+1} 步的`:'')+'圖'+(i+2)));
  const chips=(L,cur,attr)=>L.map(([n,v])=>`<button class="gpc ${v===(cur||L[0][1])?'on':''}" data-${attr}="${esc(v)}">${n}</button>`).join('');
  const card=k=>{const o=MX[k],[,ic,n]=MXF.find(m=>m[0]===k),H=LS.get('gmx_h:'+k,[]).filter(x=>x!==o.img).slice(0,6);
    const btn=k==='pose'?`<button class="pill acc" data-mxps="1">🦴 擺一個（3D 人偶、骨架庫）</button><button class="pill" data-mxf="pose">📷 用照片裡的動作</button>`:k==='cloth'?`<button class="pill acc" data-mxof="1">👗 衣服庫</button><button class="pill" data-mxf="cloth">📷 選衣服照片</button>`:`<button class="pill acc" data-mxf="${k}">📷 選${k==='prod'?'商品':'場景'}照片</button>`;
    const sub=k==='cloth'&&!o.names?`<div class="row"><span class="mu">只換：</span>${chips(MX_PARTS,o.part,'mxp')}</div>`:k==='scene'?`<div class="row"><span class="mu">人放哪：</span>${chips(MX_WHERE,o.where,'mxw')}</div>`:k==='prod'?`<div class="row"><span class="mu">哪隻手：</span>${chips(MX_HAND,o.hand,'mxhd')}</div>`:'';
    const info=!o.img?'<span style="color:var(--orange)">還沒選圖</span>':k==='pose'?(o.kind==='photo'?'照這張照片裡的人的動作':'骨架圖'+(o.back?'（背面）':'')):k==='cloth'&&o.names?esc(o.names):'';
    return `<div class="mxc ${o.img?'':'need'}" data-mxc="${k}"><div class="mxth">${o.img?`<img src="${IMGT('inputs/'+o.img)}">`:'還沒選'}</div><div class="mxb"><div class="row" style="align-items:center"><b>${ic} ${n}</b>${o.img&&num[k]?`<span class="gt">${num[k]}</span>`:''}<span class="mu" style="font-size:12px">${info}</span></div>
      <div class="row">${btn}</div>${k==='pose'?pzBits(o,k):o.img?`<div class="row">${k==='cloth'?`<button class="pill ${o.cov?'acc':''}" data-mxcr="2">${o.cov?'🙈 臉蓋掉了 ✔':'🙈 蓋掉臉（留帽子、頭飾）'}</button>`:''}<button class="pill" data-mxcr="1">✂ 裁切${k==='cloth'?(o.hair?'，留頭髮和衣服':'，只留衣服'):''}</button>${crWas([o.img])?'<button class="pill" data-mxcr="0">↩ 換回原本的</button>':''}</div>`:''}${sub}${k==='cloth'?hairBox(!!o.hair,'data-mxhr="1"'):''}${H.length?`<div class="mxh"><span class="mu">最近用過：</span>${H.map(x=>`<img src="${IMGT('inputs/'+x)}" data-mxh="${esc(x)}" loading="lazy" onerror="this.remove()">`).join('')}</div>`:''}</div></div>`};
  const miss=A.filter(k=>!MX[k].img);let sum;
  if(!A.length)sum='都沒勾：只照下面那句話改這張圖。';
  else if(miss.length)sum=`<span style="color:var(--orange)">還沒選圖：${miss.map(nm).join('、')}</span>`;
  else if(P.length===1)sum=`會一次做完：<b>${P[0].feats.map(nm).join('＋')}</b>${P[0].feats.length>1?'，兩樣一起顧到':''}。圖1 是上面那張照片。`;
  else sum=`${A.length>2?`勾了 ${A.length} 個，`:''}會分兩步做（第二步接著第一步的結果，時間大約兩倍）：<br>① <b>${P[0].feats.map(nm).join('＋')}</b>　→　② <b>${P[1].feats.map(nm).join('＋')}</b>`;
  if(A.length===2&&h3&&!miss.length)sum+=`<div class="row" style="gap:6px;margin-top:6px;flex-wrap:wrap"><button class="gpc ${sp?'':'on'}" data-mxs="0">⚡ 一次做完</button><button class="gpc ${sp?'on':''}" data-mxs="1">🪜 分兩步（一次只顧一樣，比較穩）</button></div>`;
  if(A.length&&!h3)sum+='<br><span class="mu">這台沒有「三張圖合併」的流程，所以一次只帶一張參考圖。</span>';
  box.innerHTML=`<div class="mxrow">${MXF.map(([k,ic,n,t])=>`<button class="mxt ${MX[k].on?'on':''}" data-mxt="${k}"><i>${MX[k].on?'☑':'☐'}</i><span>${ic}</span><b>${n}</b><small>${t}</small></button>`).join('')}</div>${A.map(card).join('')}<div class="mxsum">${sum}</div>${A.length&&!miss.length?`<details class="mxd"><summary class="mu">看實際會送出的提示詞</summary>${P.map((ps,i)=>`<pre>${P.length>1?`【第 ${i+1} 步】`:''}${esc(ps.prompt)}</pre>`).join('')}<div class="mu" style="font-size:12px">下面「想怎麼改」再寫的字，會接在${P.length>1?'第 1 步的':''}後面。有勾的時候固定用 🏆 GROK（帶參考圖最準），而且不掛流程裡名字是 snofs 的那個 LoRA。</div></details>`:''}`;
  wearShow();const g=$('#gp');if(g&&A.length)g.placeholder='還想補一句嗎？可以不寫（例如：微笑看鏡頭、頭髮綁起來）';
  const rf=$('#gref');if(rf)rf.style.display=A.length?'none':'';
  box.onclick=e=>{const sx=e.target.closest('[data-mxs]');if(sx){LS.set('gmx_split',sx.dataset.mxs==='1');gMx();return}const t=e.target.closest('[data-mxt]');if(t){const k=t.dataset.mxt;if(!MX[k].on&&!h3&&A.length>=2)return toast('這台一次最多勾 2 個（沒有「三張圖合併」的流程）',4000);MX[k].on=!MX[k].on;mxSave();gMx();return}
    const c=e.target.closest('[data-mxc]'),k=c&&c.dataset.mxc;if(!k)return;
    if(e.target.matches('[data-mxhr]')){MX.cloth.hair=e.target.checked;mxSave();gMx();return}
    if(e.target.closest('[data-mxps]'))return psOpen();if(e.target.closest('[data-mxof]'))return ofOpen();
    const cr=e.target.closest('[data-mxcr]');if(cr){const o0=MX[k].img;if(cr.dataset.mxcr==='0')mxSet(k,{img:crBack([o0])[0]});else (cr.dataset.mxcr==='2'?fcOne(o0,'',0):crOne(o0,k==='cloth'?(MX.cloth.hair?'✂ 留頭髮和衣服':'✂ 只留衣服'):'✂ 裁切')).then(n=>{if(n&&MX[k].img===o0)mxSet(k,{img:n})});return}
    const f=e.target.closest('[data-mxf]');if(f)return mxPick(k);
    const h=e.target.closest('[data-mxh]');if(h){mxSet(k,Object.assign({img:h.dataset.mxh,ph:'',say:'',sk:'',pmsg:''},LS.get('gmx_m',{})[h.dataset.mxh]||{}));return}
    const p=e.target.closest('[data-mxp]');if(p){MX.cloth.part=p.dataset.mxp;mxSave();gMx();return}
    const w=e.target.closest('[data-mxw]');if(w){MX.scene.where=w.dataset.mxw;mxSave();gMx();return}
    const hd=e.target.closest('[data-mxhd]');if(hd){MX.prod.hand=hd.dataset.mxhd;mxSave();gMx();return}};
  const fi=$('#mxf');if(fi)fi.onchange=()=>{const F=[...fi.files],k=fi.dataset.k;fi.value='';if(F.length&&k)mxFiles(F,k)}}
async function mxGo(){const A=mxOn(),miss=A.filter(k=>!MX[k].img),nm=k=>MXF.find(m=>m[0]===k)[2];
  if(!GFILES.length&&!GIMGS.length)return toast('先選照片（要改的那個人）');
  if(miss.length){const c=$(`[data-mxc="${miss[0]}"]`);if(c)c.scrollIntoView({block:'center',behavior:'smooth'});return toast('還沒選圖：'+miss.map(nm).join('、')+'（不用的話把勾拿掉）',4500)}
  const W2=mxWf2(),W3=mxWf3();if(!W2)return toast('找不到「兩張圖合併」的流程（到 ⚙ 設定 → ComfyUI 看流程）',6000);
  let ex=pkJoin($('#gp').value.trim());if(mxAuto(ex))ex='';
  const P=mxPlan(MX,ex,!!W3,!!LS.get('gmx_split',false));if(!P.length)return;P[P.length-1].prompt=moodQ(P[P.length-1].prompt);if(P.reduce((a,p)=>a+p.feats.length,0)<A.length)return toast('這台一次最多勾 2 個（沒有「三張圖合併」的流程）',5000);
  const many=GFILES.length+GIMGS.length,cnt=+$('#gc').value||1;
  if(many>1&&!GNOASK&&!confirm(`批量：${many} 張照片 × ${cnt} 張 = ${many*cnt} 個工作${P.length>1?'（每個分兩步）':''}，都加一樣的東西？`))return;
  const b=$('#ggo');b.disabled=true;try{
    if(GFILES.length){const FS=GFILES.slice(),N=[];FS.forEach(f=>f._taken=true);for(let i=0;i<FS.length;i++){toast(`照片上傳中… ${i+1}／${FS.length}`,60000);let n1=null;if(FS[i]._p)try{n1=await FS[i]._p}catch(e){}
        if(!n1){let blob;try{blob=await shrink(FS[i])}catch(e){return toast(`第 ${i+1} 張讀不到${/heic|heif/i.test(FS[i].name||'')?'（HEIC 格式請先存成 JPG）':''}`,6000)}const r=await api('/api/gen_upload',await blob.arrayBuffer(),true);if(!r.ok)return toast(`第 ${i+1} 張上傳失敗：${r.message||''}`,6000);n1=r.img}N.push(n1)}
      GIMGS=GIMGS.concat(N);GFILES=GFILES.filter(f=>!FS.includes(f));LS.set('gimgs',GIMGS);gPrev()}
    const wfOf=ps=>ps.refs.length>1?W3:W2,par=async wn=>{const sv=LS.get('gpar:'+wn,{});return Object.assign({},sv,mxQual(),await mxClean(wn,sv))};
    const body={wf:wfOf(P[0]),prompt:P[0].prompt,neg:'',n:cnt,params:await par(wfOf(P[0])),lane:gLaneCur(),masks:{},slots:[GIMGS.slice()].concat(P[0].refs.map(x=>[x]))};
    if(P[1])body.chain={kind:'mix2',wf:wfOf(P[1]),prompt:P[1].prompt,imgs:P[1].refs,params:await par(wfOf(P[1]))};
    {const UPV=gUpVal(),HV=handVal();if(UPV)body.up=UPV;if(HV)body.hand=HV}
    const r=await api('/api/gen_run',body);
    toast(r.ok?`✔ ${r.message}（${A.map(nm).join('＋')}）${P[1]?'；第一步做完會自動接第二步':''}，電腦開始跑`:(r.message||'失敗'),r.ok?4000:6000);
    if(r.ok){LS.set('gprompt',$('#gp').value);gSoon();gPl()}
  }catch(e){toast('失敗：'+e.message,5000)}finally{b.disabled=false}}
// 早安提示：有比較做完了還沒看 → 上面一條橫幅，點了直接去打分數
async function gNews(){const r=await api(U('/api/cmp',{a:'runs'}));const b=$('#gnews');if(!r.ok||!b)return;const seen=LS.get('cmp_seen',0);
  const R=(r.runs||[]).find(x=>x.id>seen&&!((x.counts||{}).wait||(x.counts||{}).run));if(!R){b.innerHTML='';return}
  const c=R.counts||{};b.innerHTML=`<div class="gnews"><b>🧪 比較 #${R.id} 做完了</b><span>${(c.done||0)} 張完成${c.fail?` · ✖ ${c.fail} 張失敗`:''} · ${R.imgs.length} 張照片 × ${R.wfs.length} 欄</span><button class="pill acc" id="gnewsgo">去看結果、打星星 →</button><button class="pill" id="gnewsx">✕</button></div>`;
  $('#gnewsgo').onclick=()=>{LS.set('cmp_seen',R.id);CRUN=R.id;LS.set('cmp_run',R.id);LS.set('cmp_view','one');LS.set('cmp_pi',0);CUR='cmp';LS.set('tab','cmp');tabs();show();setTimeout(()=>{const m=$('#cmx');if(m)m.scrollIntoView()},900)};
  $('#gnewsx').onclick=()=>{LS.set('cmp_seen',R.id);b.innerHTML=''}}
let GNOASK=false;   // IG 分享自動開始：批量不再跳確認
async function gGo(){if(mxOn().length)return mxGo();const w=gWf();if(!w.name)return toast('先選流程');const p0=$('#gp').value.trim(),PKX=pkSuffix(),p=pkJoin(p0);   // V0.3.41 🏷 積木加在後面
  const MPO=mpOn()?MX.mpose:null;if(MPO&&!MPO.img){$('#gmxc').scrollIntoView({block:'center',behavior:'smooth'});return toast('還沒選姿勢（不用的話把「擺姿勢」的勾拿掉）',4500)}
  if(w.need_img&&!GFILES.length&&!GIMGS.length)return toast(((w.kinds||[])[0]==='video'?'先選影片':'先選照片')+((w.n_img||0)>1?'：'+(w.slots||[])[0]:''));
  if((w.kinds||[])[0]==='video'&&gSrcList().some(x=>!x.v))return toast('這個流程第一格要放影片：把照片 ✕ 拿掉，點上面選一支影片',5000);   // V0.4.31
  const NS=w.n_img||0;
  if(/首尾幀/.test(w.name)&&!(GSF[1]||[]).length&&!(GSI[1]||[]).length&&(GIMGS.length||GFILES.length))return gChainFL(w,p);   // V0.2.54 沒有尾幀：先用改圖做
  for(let i=1;i<NS;i++)if(!(GSF[i]||[]).length&&!(GSI[i]||[]).length)return toast('還沒選：'+((w.slots||[])[i]||'圖'+(i+1)));
  if(/首尾幀/.test(w.name)){const src=k=>k===0?(GFILES[0]?URL.createObjectURL(GFILES[0]):GIMGS[0]&&IMGU('inputs/'+GIMGS[0])):((GSF[1]||[])[0]?URL.createObjectURL(GSF[1][0]):(GSI[1]||[])[0]&&IMGU('inputs/'+GSI[1][0]));   // V0.2.51 首尾兩張比例差太多：影片會被拉歪或裁掉
    const dim=u=>new Promise(ok=>{if(!u)return ok(0);const im=new Image();im.onload=()=>ok(im.naturalWidth/im.naturalHeight);im.onerror=()=>ok(0);im.src=u});const [a1,a2]=await Promise.all([dim(src(0)),dim(src(1))]);
    if(a1&&a2&&Math.abs(Math.log(a1/a2))>0.15&&!confirm(`首幀和尾幀的比例差很多（${a1>1?'橫':'直'}的 vs ${a2>1?'橫':'直'}的），影片會照首幀的比例，尾幀可能被裁掉或拉歪。\n建議兩張用一樣比例的照片（例如尾幀用改圖從首幀做出來，比例就一定一樣）。還是要開始？`))return}
  let many=w.need_img?(GFILES.length+GIMGS.length):1;for(let i=1;i<NS;i++)many*=i===1&&angOn()?1:((GSF[i]||[]).length||(GSI[i]||[]).length);if(many>5000)return toast(`這樣是 ${many} 張，一次最多 5000 張，先少選一點`,6000);const GP=k=>k>500?`\n\n很多，會分成 ${Math.ceil(k/500)} 組（500 張一組），照順序做。`:'';
  const NT=/H3|minimax/i.test(w.name)?1:Math.max(1,gFinal().length);   // V0.3.38 多篇文字
  if(many>1&&NT>1&&LS.get('gorder','txt')==='pair'){if(!GNOASK&&!confirm(`一對一：${many} 張照片配 ${NT} 篇文字（第 1 張配第 1 篇…，少的那邊從頭輪）＝ ${Math.max(many,NT)*+$('#gc').value} 個工作`))return}else if(many>1&&!GNOASK&&!confirm(NT>1?`批量：${many} 張照片 × ${NT} 篇文字 × ${$('#gc').value} 張 = ${many*NT*+$('#gc').value} 個工作。\n順序：${LS.get('gorder','txt')==='img'?'一張圖先跑完全部文字':'一篇文字先跑完全部圖'}（可以按「🔀 順序」切換）`:`批量：${many} 張照片 × ${$('#gc').value} 張 = ${many*+$('#gc').value} 個工作，都用同一段提示詞？${GP(many*+$('#gc').value)}`))return;
  const b=$('#ggo');b.disabled=true;try{
    if(GFILES.length&&w.need_img){const FS=GFILES.slice(),N=[];FS.forEach(f=>f._taken=true);for(let i=0;i<FS.length;i++){toast(`照片上傳中… ${i+1}／${FS.length}`,60000);let nm=null;
        if(FS[i]._p)try{nm=await FS[i]._p}catch(e){}
        if(!nm){let blob;if(ISV(FS[i].name||'')||/^video\//.test(FS[i].type||''))blob=FS[i];else try{blob=await shrink(FS[i])}catch(e){return toast(`第 ${i+1} 張讀不到${/heic|heif/i.test(FS[i].name)?'（HEIC 格式手機瀏覽器開不了，請先存成 JPG）':''}`,6000)}   // V0.5.15 第一格是影片就原樣上傳，不要當成照片縮小（縮小會讀不到，就算讀到也會變成一張圖）
          const r=await api(FS[i]._tag?U('/api/gen_upload',{tag:FS[i]._tag}):'/api/gen_upload',await blob.arrayBuffer(),true);if(!r.ok)return toast(`第 ${i+1} 張上傳失敗：${r.message||''}`,6000);nm=r.img}N.push(nm)}
      FS.forEach((f,i)=>{if(GMASK.has(f)){GMASK.set(N[i],GMASK.get(f));GMASK.delete(f)}});GIMGS=GIMGS.concat(N);GFILES=GFILES.filter(f=>!FS.includes(f));LS.set('gimgs',GIMGS)}
    for(let s=1;s<NS;s++){const F=GSF[s]||[];if(!F.length)continue;const N=[];for(let i=0;i<F.length;i++){toast(`${(w.slots||[])[s]||'圖'+(s+1)} 上傳中… ${i+1}／${F.length}${/^video/.test(F[i].type)?`（影片 ${fmtB(F[i].size)}，要等一下）`:''}`,600000);let blob;
        if(/^video\//.test(F[i].type)||(w.kinds||[])[s]==='video')blob=F[i];else try{blob=await shrink(F[i])}catch(e){return toast(`${(w.slots||[])[s]} 第 ${i+1} 張讀不到`,6000)}
        const r=await api('/api/gen_upload',await blob.arrayBuffer(),true);if(!r.ok)return toast(`上傳失敗：${r.message||''}`,6000);N.push(r.img)}GSI[s]=N;GSF[s]=[];LS.set('gslots',GSI)}
    const KP=(LS.get('gkeep',false)&&w.need_img&&!/H3|minimax/i.test(w.name)&&!/保持.{0,6}臉/.test(p)?GKEEP:'')+(LS.get('vmusic',false)&&/H3/.test(w.name)&&(w.cr||{}).simple?' #music':'');
    let REF='';if(GREF&&w.need_img&&NS<=1&&!/參考圖/.test(p))toast('📎 提示詞沒寫「參考圖」：這次不帶參考圖',3000);if(GREF&&w.need_img&&NS<=1&&/參考圖/.test(p)){if(GREF instanceof File){toast('參考圖上傳中…',30000);let bl;try{bl=await shrink(GREF)}catch(e){return toast('參考圖讀不到',5000)}const r=await api('/api/gen_upload',await bl.arrayBuffer(),true);if(!r.ok)return toast('參考圖上傳失敗：'+(r.message||''),5000);GREF=r.img;LS.set('gref',GREF);gRef()}REF=GREF;LS.set('gref_hist',[REF].concat(LS.get('gref_hist',[]).filter(x=>x!==REF)).slice(0,8))}
    const MKS={};if(w.need_img&&(NS<=1||/^兩張圖合併/.test(w.name)))for(const n of GIMGS){const b=GMASK.get(n);if(!b)continue;if(!b._srv){const r=await api('/api/gen_upload',await b.arrayBuffer(),true);if(!r.ok)return toast('遮罩上傳失敗：'+(r.message||''),5000);b._srv=r.img}MKS[n]=b._srv}
    const body={cue:GCUE&&Object.keys(MKS).length&&p.startsWith(GCUE.p)?GCUE.cue:'',ref:REF,masks:MKS,wf:w.name,prompt:p,neg:$('#gn').value,imgs:w.need_img?GIMGS:[],n:+$('#gc').value,params:LS.get(PK(),{}),lane:gLaneCur()};{const UPV=gUpVal(),HV=handVal();if(UPV)body.up=UPV;if(HV)body.hand=HV}if(NS>1)body.slots=[GIMGS].concat(Array.from({length:NS-1},(_,k)=>GSI[k+1]||[]));if(MPO){body.slots.push([MPO.img]);body.masks={}}
    let ANG=0;if(angOn()){const N=GSI[1],two=!MPO&&w.name==='兩張圖合併（Qwen 2.1 省顯存）'&&GWFS.some(x=>x.name===MPW&&!x.err);toast('準備衣服的角度…',20000);   // V0.5.04 沒擺姿勢又是 Qwen 2.1：第三格空著，正面單獨一張（細節最清楚），其他角度放圖三；不然就拼成一張
      if(two){const b=N.length>2?await angJoin(N.slice(1)):N[1];if(!b)return toast('✖ 拼圖沒成功，再試一次',4000);body.slots=[GIMGS,[N[0]],[b]];body.masks={};ANG=2}else{const b=await angJoin(N);if(!b)return toast('✖ 拼圖沒成功，再試一次',4000);body.slots[1]=[b];ANG=1}}
    LS.set('gwf_hist',[w.name].concat(LS.get('gwf_hist',[]).filter(n=>n!==w.name)).slice(0,8));
    const SEQ=LS.get('vseq',false)&&/H3/.test(w.name)&&!/首尾幀/.test(w.name)&&p.includes('\n')?p.split('\n').map(x=>x.trim()).filter(Boolean):null;
    if(SEQ&&SEQ.length>1){body.chain={kind:'seq',wf:w.name,prompts:SEQ.slice(1).map(x=>x+KP),params:LS.get(PK(),{})}}
    const PL0=SEQ?[SEQ[0]]:/H3|minimax/i.test(w.name)?[p]:gFinal();let PL=SEQ?PL0:PL0.length?PL0:[p];const H2=hairOn()&&hairTwo()&&!Object.keys(body.masks||{}).length&&PL.every(hairCan);if(!H2)PL=PL.map(hairQ);if(ANG)PL=PL.map(q=>angPrompt(q||'讓圖1的人穿上圖2的衣服，款式、顏色、圖案和材質都跟圖2一樣，自然合身；圖1人物的臉、五官、髮型、身材、姿勢和背景完全不變',ANG===2));if(MPO)PL=PL.map(q=>mpPrompt(q,MPO));if(/^兩張圖合併/.test(w.name))PL=PL.map(q=>facePrompt(q,(GSI[1]||[]).some(isCov)));if(!H2)PL=PL.map(moodQ);let r={ok:true},tot=0;if(PL.some(q=>q.includes('〔🎲'))){const n=Math.max(1,+$('#gc').value||1);PL=PL.flatMap(q=>Array.from({length:n},()=>pkRoll(q))).slice(0,100);body.n=1}   // 每一行一個提示詞：各排一次
    const MP2=['兩張圖合併（INT8 快）','兩張圖合併（Qwen 快）'];const WL=MPO||ANG===2?[MPW]:gBoth()?gBigOn().map(b=>b[0]):LS.get('gall_m',false)&&mAll().includes(w.name)&&mAll().length>1?mAll():LS.get('gboth_m',false)&&MP2.includes(w.name)&&MP2.every(n=>GWFS.some(x=>x.name===n))?MP2.slice():[w.name];   // 🔁 兩個都跑：快的先排，先看到結果
    WL.sort((a,b)=>(GSPD[a]||99)-(GSPD[b]||99));
    const FS=PL.length>1?Math.floor(Math.random()*2147483000)+1:0;   // V0.2.70 好幾種寫法一起試：用同一個種子，比較公平（差別只來自提示詞）
    let J0=0;for(const wn of WL){body.wf=wn;body.params=LS.get('gpar:'+(MPO||ANG===2?'兩張圖合併（Qwen 2.1 省顯存）':wn),{});if(H2)body.chain={kind:'mix2',two:1,wf:wn===MPW?'兩張圖合併（Qwen 2.1 省顯存）':wn,prompt:moodQ(facePrompt(hairStep(),(GSI[1]||[]).some(isCov))),imgs:['@2'],params:Object.assign({},body.params)};if(FS&&wn===$('#gw').value){const sid=(GDEF.flatMap(g=>g.items).find(it=>it.type==='seed')||{}).id;if(sid&&!(sid in body.params))body.params=Object.assign({},body.params,{[sid]:FS})}const PR=LS.get('gorder','txt')==='pair'&&PL.length>1&&NS<=1&&body.imgs.length>1;if(PR){const IM0=body.imgs,MK0=body.masks,N=Math.max(IM0.length,PL.length);for(let i=0;i<N;i++){const im=IM0[i%IM0.length];body.imgs=[im];body.masks=MK0[im]?{[im]:MK0[im]}:{};body.prompt=PL[i%PL.length]+KP;if(J0)body.join=J0;r=await api('/api/gen_run',body);if(!r.ok)break;tot+=(r.ids||[]).length;if(!J0)J0=(r.ids||[])[0]||0}body.imgs=IM0;body.masks=MK0;if(!r.ok)break;continue}   // V0.3.57 一對一
      const IMO=LS.get('gorder','txt')==='img'&&PL.length>1&&NS<=1&&body.imgs.length>1;   // V0.3.38 🔀 一張圖先跑完全部文字
      const IG=IMO?body.imgs.map(x=>[x]):[body.imgs],IM0=body.imgs,MK0=body.masks;
      for(const ig of IG){for(const q of PL){body.prompt=q+(hairOn()&&!H2?hairFree(KP):KP);body.imgs=ig;if(IMO){body.masks={};for(const n of ig)if(MK0[n])body.masks[n]=MK0[n]}const MANY=WL.length>1||PL.length>1;if(MANY&&J0)body.join=J0;r=await api('/api/gen_run',body);if(!r.ok)break;tot+=(r.ids||[]).length;if(MANY&&!J0)J0=(r.ids||[])[0]||0}if(!r.ok)break}body.imgs=IM0;body.masks=MK0;if(!r.ok)break}
    if(r.ok&&WL.length>1)r.message=`${WL.length===2?'兩':WL.length} 個流程都排了，共 ${tot} 張（快的先跑）`;
    if(r.ok&&H2)r.message=(r.message||'已排好')+'；衣服換好會自動接著換頭髮';toast(r.ok?(PL.length>1?`✔ ${PL.length} 篇文字 × 照片，共排了 ${tot} 個工作。${r.message||''}`:'✔ '+(r.message||'已排好')):(r.message||'失敗'),r.ok?4500:6000);if(r.ok){LS.set('gprompt',p);gSoon();gPl()}}catch(e){toast('失敗：'+e.message,5000)}finally{b.disabled=false}}
/* V0.3.38 多篇文字：有空行 → 用空行分篇（一篇可以有好幾行）；沒有空行 → 跟以前一樣每一行一篇。最多 50 篇 */
function gSplit(p){p=String(p||'').replace(/\r/g,'');const B=/\n[ \t]*\n/.test(p)?p.split(/\n[ \t]*\n+/):p.split('\n');return B.map(x=>x.trim()).filter(Boolean)}
function gMlInfo(){gFit();const e=$('#gmln');if(!e)return;const on=$('#gml')&&$('#gml').checked,n=on?gSplit($('#gp').value).length:0,ni=GIMGS.length+GFILES.length;
  e.textContent=on?(n?`共 ${n} 篇`+(ni>1?(LS.get('gorder','txt')==='pair'?`、${ni} 張圖一對一 ＝ ${Math.max(n,ni)} 次`:` × ${ni} 張圖 ＝ ${n*ni} 次`):''):'（還沒有文字）'):'';const o=$('#gord');if(o){o.hidden=!(on&&n>1&&ni>1);const go=LS.get('gorder','txt');o.textContent=go==='img'?'🔀 一張圖先跑完全部文字':go==='pair'?`🔀 一對一：第 1 張圖配第 1 篇…（${Math.max(n,ni)} 個）`:'🔀 一篇文字先跑完全部圖'}}
/* V0.3.39 ⏹ 批量取消：整批（同一次送出的）或全部，一次在電腦上取消（幾百個也是一下子） */
let GQS={n:0,b:{}},GBSEEN=new Set(),GEXP=new Set();
async function gCancelMany(batch){const n=batch?(GQS.b[String(batch)]||0):GQS.n,run=GJ.filter(x=>x.state==='run'&&(!batch||(x.batch||x.id)===batch));
  if(!n&&!run.length)return toast('沒有在排隊的');
  if(n&&!confirm(batch?`取消這一批還在排隊的 ${n} 個？`:`取消全部排隊中的 ${n} 個？`))return;
  const stop=run.length>0&&confirm(n?`正在跑的那 ${run.length} 張也要中斷嗎？\n（按「取消」＝讓它做完）`:`中斷正在跑的 ${run.length} 張？`);if(!n&&!stop)return;
  const r=await api('/api/gen_act',{a:'cancel_many',batch:batch||0,run:stop});toast(r.message||'已取消',3000);gJobs();if($('#sysPop')&&$('#sysPop').dataset.t==='q')qLoad($('#sysPop .sysPopB')||$('#sysPop'))}
async function gStat(){const r=await api('/api/wf_lab',{a:'stat',names:MALL}).catch(()=>null),e=$('#gstat');if(!e||!r||!r.ok||!r.items.length)return;const S0=Math.min(...r.items.map(x=>x.sec)),HP=r.items.some(x=>x.h);
  e.innerHTML='<b style="color:var(--strong)">實測（不含載模型）</b>'+r.items.map(x=>`<div>${x.sec===S0?'⚡ ':''}${HP?(x.h?'幫手 ':'這台 '):''}${esc(x.wf.replace(/^兩張圖合併（|）$/g,''))}：${x.sec} 秒${x.vram?` · 顯存 ${fmtB(x.vram)}`:''}${x.ram?` · 記憶體 ${fmtB(x.ram)}`:''} · ${x.n} 張</div>`).join('')}
const jGpu=j=>j&&j.gpu?`（${esc(j.gpu)}）`:'';
function gTimes(j){if(j.state==='run')return j.t_start?`<span class="mu" data-ts="${j.t_start}" data-est="${j.est&&j.est.sec?j.est.sec:''}">⏱</span>${j.nseg?` · 第 ${j.seg||1}／${j.nseg} 段`:''}`:'';
  if(j.state==='wait')return j.est&&j.est.sec?`<span class="mu">預估運算 ${fmtT(j.est.sec)}${j.eta?` · 大約 ${fmtT(j.eta)} 後開始`:''}</span>`:'<span class="mu">第一次跑這個設定，還沒有時間資料</span>';
  if(j.state==='done'&&j.run_s)return `<span class="mu">⏱ ${j.mach?(j.mach==='local'?'這台':'幫手')+'算 · ':''}運算 ${fmtT(j.run_s)}（全部 ${fmtT(j.dur)}）${j.cold===1?' · 有載入模型':''}${j.out_w?` · ${j.out_w}×${j.out_h}`:''}${j.vram?` · 顯存最高 ${fmtB(j.vram)}`:''}${j.ram?` · 電腦記憶體最高 ${fmtB(j.ram)}`:''}</span>`;return ''}
// ================= V0.5.03 📁 共用資料夾：照片放在 3060，手機、平板、電腦看到同一份。最多三層；挑照片時也從這裡拿
// 瀑布流：box 裡每一格的高度變了（照片讀好、轉向、改大小）就重新算它佔幾列
const MAS=new ResizeObserver(L=>L.forEach(x=>{const h=x.target.offsetHeight;if(h)x.target.style.gridRowEnd='span '+Math.max(1,Math.ceil((h+8)/4))}));
function mas(b){if(!b)return;b.classList.add('mas');[...b.children].forEach(c=>MAS.observe(c))}
// 其他排成格子的照片（最近用過、剛做好、選好的好幾張…）：放進畫面就自己變瀑布流
let MASQ=0;new MutationObserver(()=>{if(MASQ)return;MASQ=requestAnimationFrame(()=>{MASQ=0;$$('.crec,.gds,.gtiles:not(.one),.shw .shg').forEach(b=>{if(b.children.length>1&&b._mn!==b.lastElementChild){b._mn=b.lastElementChild;mas(b)}})})}).observe(document.documentElement,{childList:true,subtree:true});
// 長按一張、往下拉：一路選下去（跟手機相簿一樣）；拉到最下面會自己捲。從選過的開始拉＝取消選
let SHD=0;
function shDrag(G){if(!G)return;let t=0,D=null,sx=0,sy=0,raf=0;const E=()=>[...G.children],sc=SH.pick?$('#shOv'):null;
  const at=(x,y)=>{const e=document.elementFromPoint(x,y),c=e&&e.closest('[data-shi]');if(c&&G.contains(c))return +c.dataset.shi;let k=0;E().forEach((c,i)=>{if(c.getBoundingClientRect().top<=y)k=i});return k};
  const put=()=>{const L=SH.d.files,j=at(D.x,D.y);if(j===D.j)return;D.j=j;const a=Math.min(D.i,j),b=Math.max(D.i,j);E().forEach((c,k)=>{const p=L[k].p,v=k>=a&&k<=b?D.on:D.base.has(p);v?SH.sel.add(p):SH.sel.delete(p);c.classList.toggle('on',v)});const n=$('.shb b,.shb .btn',shBox());if(n)n.textContent=SH.pick?`✔ 用這 ${SH.sel.size} 張`:`${SH.sel.size} 張`};
  const tick=()=>{if(!D)return;const H=innerHeight,d=D.y>H-130?Math.min(22,(D.y-H+130)/5):D.y<120?-Math.min(22,(120-D.y)/5):0;if(d){sc?sc.scrollBy(0,d):scrollBy(0,d);put()}raf=requestAnimationFrame(tick)};
  const go=(i,x,y)=>{if(!SH.sel)SH.sel=new Set();const p=SH.d.files[i].p;D={i,j:-1,x,y,on:!SH.sel.has(p),base:new Set(SH.sel)};G.classList.add('drag');try{navigator.vibrate&&navigator.vibrate(25)}catch(e){}const b=$('#shSel');if(b)b.classList.add('acc');put();shBar();tick()};
  const end=()=>{clearTimeout(t);t=0;if(!D)return;D=null;cancelAnimationFrame(raf);G.classList.remove('drag');SHD=Date.now();shBar()};
  const idx=e=>{const c=e.target.closest&&e.target.closest('[data-shi]');return c?+c.dataset.shi:-1};
  G.addEventListener('touchstart',e=>{if(e.touches.length>1)return end();const i=idx(e),q=e.touches[0];if(i<0)return;sx=q.clientX;sy=q.clientY;clearTimeout(t);t=setTimeout(()=>{t=0;go(i,sx,sy)},380)},{passive:true});
  G.addEventListener('touchmove',e=>{const q=e.touches[0];if(D){e.preventDefault();D.x=q.clientX;D.y=q.clientY;put()}else if(t&&Math.hypot(q.clientX-sx,q.clientY-sy)>10){clearTimeout(t);t=0}},{passive:false});
  G.addEventListener('touchend',e=>{if(D)e.preventDefault();end()});G.addEventListener('touchcancel',end);G.addEventListener('contextmenu',e=>{if(D||t||'ontouchstart' in window)e.preventDefault()});
  G.addEventListener('pointerdown',e=>{if(e.pointerType!=='mouse'||e.button)return;const i=idx(e);if(i<0)return;sx=e.clientX;sy=e.clientY;   // 電腦：按住往下拖就開始選
    const mv=v=>{if(D){D.x=v.clientX;D.y=v.clientY;put()}else if(Math.hypot(v.clientX-sx,v.clientY-sy)>8)go(i,v.clientX,v.clientY)},up=()=>{removeEventListener('pointermove',mv);removeEventListener('pointerup',up);end()};addEventListener('pointermove',mv);addEventListener('pointerup',up)})}
let SH={p:'',q:'',sel:null,pick:null,d:null,trash:false};
const SH_SORT=[['new','新的在前'],['old','舊的在前'],['name','照檔名'],['big','大的在前'],['small','小的在前']];
const shBox=()=>SH.pick?$('#shOv .shin'):CUR==='sh'?$('#v'):null;
let SHR=0;async function rSh(again){if(SH.pick)return;if(!again){SH.sel=null;SHR=Date.now();return shLoad(true)}   // 分頁每 2 秒會叫一次：選取中、打字、看大圖都不動；平常 20 秒問一次，別台有放新照片才重畫
  if(SH.sel||SH.trash||SH.up||!SH.d||$('#svOv')||$('#pkOv')||document.activeElement===$('#shQ')||Date.now()-SHR<20000)return;SHR=Date.now();const p=SH.p,j=await api(U('/api/shared',{p,s:LS.get('shsort','new'),q:SH.q})).catch(()=>null);
  if(j&&j.ok&&CUR==='sh'&&p===SH.p&&!SH.sel&&!SH.pick&&!SH.trash&&!$('#svOv')&&JSON.stringify(j)!==JSON.stringify(SH.d)){SH.d=j;shPaint()}}
async function shLoad(first){const B=shBox();if(!B)return;if(first&&!SH.d)B.innerHTML='<div class="mu" style="padding:14px">讀取共用資料夾…</div>';let j;
  try{j=SH.trash?await api(U('/api/shared',{a:'trash'})):await api(U('/api/shared',{p:SH.p,s:LS.get('shsort','new'),q:SH.q}))}catch(e){j=null}
  if(shBox()!==B)return;if(!j||!j.ok){if(SH.p){SH.p='';SH.q='';toast((j&&j.message)||'連不到電腦',3000);if(j)return shLoad()}B.innerHTML=`<div class="gcard">✖ ${esc((j&&j.message)||'連不到電腦')} <button class="pill" id="shRe">再試一次</button></div>`;$('#shRe').onclick=()=>shLoad();return}
  SH.d=j;shPaint()}
function shGo(p){SH.p=p;SH.q='';SH.sel=SH.pick&&SH.pick.multi?new Set():null;SH.trash=false;shLoad()}
function shPaint(){const B=shBox(),d=SH.d;if(!B||!d)return;if(SH.trash)return shTrash(B,d);const P=SH.p?SH.p.split('/'):[],pk=SH.pick,lib=!!d.lib,sel=SH.sel;
  const crumb=[`<button class="pill ${P.length?'':'acc'}" data-shp="">📁 共用</button>`].concat(P.map((x,i)=>`<span class="mu">›</span><button class="pill ${i===P.length-1?'acc':''}" data-shp="${esc(P.slice(0,i+1).join('/'))}">${esc(x.replace(/^@/,''))}</button>`)).join('');
  B.innerHTML=`<div class="shw">${pk?`<div class="row" style="align-items:center;gap:8px;margin-bottom:8px"><b style="flex:1;font-size:17px">📁 從共用資料夾選${pk.multi?'（可以選好幾張）':''}</b><button class="pill" id="shX">✕ 關閉</button></div>`:''}
   <div class="row shc">${P.length?'<button class="pill" id="shBk">‹ 上一層</button>':''}${crumb}</div>
   <div class="row" style="gap:6px;flex-wrap:wrap;margin:8px 0">${lib?'<span class="mu" style="font-size:12.5px">這是原本的庫，這裡只能看和拿來用</span>':`<button class="btn" id="shUp" style="width:auto;padding:0 16px;height:40px">⬆ 上傳照片</button>${d.sub?'<button class="pill" id="shMk">＋ 新資料夾</button>':''}${pk?'':`<button class="pill ${sel?'acc':''}" id="shSel">☑ 選取</button><button class="pill" id="shTr">🗑 回收桶${d.trash?' '+d.trash:''}</button><button class="pill" id="shDp">🔎 找重複的</button>`}${P.length&&!pk?'<button class="pill" id="shRn">✎ 改資料夾名字</button><button class="pill er" id="shDd">🗑 刪這個資料夾</button>':''}`}</div>
   <div class="row" style="gap:6px;margin-bottom:8px"><input id="shQ" class="gsel" style="flex:1;min-width:0" placeholder="🔎 找檔名" value="${esc(SH.q)}"><select id="shS" class="gsel" style="width:auto">${SH_SORT.map(([k,n])=>`<option value="${k}" ${LS.get('shsort','new')===k?'selected':''}>${n}</option>`).join('')}</select></div>
   ${d.dirs.length?`<div class="shd">${d.dirs.map(x=>`<button class="shf" data-shp="${esc(x.p)}">${x.cover?`<img src="${IMGT(x.cover)}" loading="lazy" onerror="this.style.visibility='hidden'">`:'<i>📁</i>'}<b>${esc(x.name)}</b><small>${x.n} 張</small></button>`).join('')}</div>`:''}
   <div class="shg">${d.files.map((x,i)=>`<div class="shi ${sel&&sel.has(x.p)?'on':''}" data-shi="${i}"><img src="${IMGT(x.f)}" loading="lazy" decoding="async"><small>${esc(x.name)}<br>${fmtB(x.size)} · ${new Date(x.t*1000).toLocaleDateString('zh-TW',{month:'numeric',day:'numeric'})}</small></div>`).join('')}</div>
   ${d.files.length||d.dirs.length?'':`<div class="mu" style="padding:26px 0;text-align:center">${SH.q?'找不到這個名字':'這裡還沒有東西。按「⬆ 上傳照片」放進來，每支手機、平板都看得到。'}</div>`}${d.files.length>1&&(!pk||pk.multi)?'<div class="mu" style="font-size:12px;margin-top:6px">長按一張再往下拉，可以一次選很多張。</div>':''}${d.total>d.files.length?`<div class="mu">共 ${d.total} 張，先顯示 ${d.files.length} 張，用上面找檔名</div>`:''}
   <input type="file" id="shF" accept="image/*" multiple style="display:none"><div id="shM"></div></div>`;
  const on=(id,f)=>{const e=$(id,B);if(e)e.onclick=f};
  $$('[data-shp]',B).forEach(b=>b.onclick=()=>shGo(b.dataset.shp));on('#shX',shClose);on('#shBk',()=>shGo(P.slice(0,-1).join('/')));on('#shUp',()=>pickUp($('#shF',B)));
  if($('#shF',B))$('#shF',B).onchange=e=>{const F=[...e.target.files],R=e.target._rel;e.target.value='';e.target._rel=null;shUp(F,R)};
  on('#shMk',async()=>{const n=prompt('新資料夾叫什麼？（例如：風景、上衣）');if(!n||!n.trim())return;const r=await api('/api/shared',{a:'mkdir',p:SH.p,name:n.trim()});toast(r.message||'',2500);if(r.ok)shLoad()});
  on('#shRn',async()=>{const n=prompt('資料夾改成什麼名字？',P[P.length-1]);if(!n||!n.trim()||n.trim()===P[P.length-1])return;const r=await api('/api/shared',{a:'ren',p:SH.p,name:n.trim()});toast(r.message||'',2500);if(r.ok)shGo(r.p)});
  on('#shDd',async()=>{if(!confirm(`把「${P[P.length-1]}」整個資料夾放進回收桶？（30 天內可以還原）`))return;const r=await api('/api/shared',{a:'del',items:[SH.p]});toast(r.message||'',3500);if(r.ok)shGo(P.slice(0,-1).join('/'))});
  on('#shDp',shDups);on('#shTr',()=>{SH.trash=true;SH.d=null;shLoad(true)});on('#shSel',()=>{SH.sel=SH.sel?null:new Set();shPaint()});
  $('#shS',B).onchange=e=>{LS.set('shsort',e.target.value);shLoad()};let tm=0;$('#shQ',B).oninput=e=>{clearTimeout(tm);tm=setTimeout(async()=>{SH.q=e.target.value.trim();await shLoad();const q=$('#shQ');if(q){q.focus();q.setSelectionRange(q.value.length,q.value.length)}},450)};
  {const g=$('.shg',B);mas(g);if(!SH.pick||SH.pick.multi)shDrag(g)}$$('[data-shi]',B).forEach(el=>el.onclick=()=>{if(Date.now()-SHD<400)return;const x=d.files[+el.dataset.shi];if(SH.sel){SH.sel.has(x.p)?SH.sel.delete(x.p):SH.sel.add(x.p);el.classList.toggle('on',SH.sel.has(x.p));shBar();return}if(SH.pick)return shTake([x.p]);shView(+el.dataset.shi)});shBar()}
function shBar(){const M=$('#shM',shBox()||document);if(!M)return;const S=SH.sel?[...SH.sel]:[];if(!SH.sel||(SH.pick&&!S.length)){M.innerHTML='';return}
  M.innerHTML=`<div class="shb">${SH.pick?`<button class="btn" data-shb="use">✔ 用這 ${S.length} 張</button>`:`<b>${S.length} 張</b><button class="pill" data-shb="all">全選</button>${S.length?`<button class="pill acc" data-shb="gen">🎨 拿去改圖</button>${SH.d.lib?'':`<button class="pill" data-shb="mv">📂 搬到…</button>${S.length===1?'<button class="pill" data-shb="ren">✎ 改名</button>':''}<button class="pill er" data-shb="del">🗑 刪掉</button>`}`:''}<button class="pill" data-shb="no">取消</button>`}</div>`;
  $$('[data-shb]',M).forEach(b=>b.onclick=()=>shAct(b.dataset.shb,S))}
async function shAct(a,S){if(a==='use')return shTake(S);if(a==='no'){SH.sel=null;return shPaint()}if(a==='all'){SH.sel=new Set(SH.d.files.map(x=>x.p));return shPaint()}
  if(a==='gen'){const r=await shUse(S);if(!r)return;GIMGS=r;GFILES=[];LS.set('gimgs',GIMGS);CUR='gen';LS.set('tab','gen');tabs();show();scrollTo(0,0);return toast(`🎨 ${r.length} 張放好了`,2500)}
  let r;if(a==='mv')return shTree('搬到哪個資料夾？',async to=>{r=await api('/api/shared',{a:'mv',items:S,to});toast(r.message||'',3000);SH.sel=null;shLoad()});
  if(a==='ren'){const o=S[0].split('/').pop(),n=prompt('改成什麼名字？',o);if(!n||!n.trim()||n.trim()===o)return;r=await api('/api/shared',{a:'ren',p:S[0],name:n.trim()})}
  if(a==='del'){if(S.length>1&&!confirm(`${S.length} 張放進回收桶？（30 天內可以還原）`))return;r=await api('/api/shared',{a:'del',items:S})}
  if(r){toast(r.message||'',3000);SH.sel=null;shLoad()}}
async function shUse(S){toast('拿照片中…',20000);let r;try{r=await api('/api/shared',{a:'use',items:S,mp:+GMP||0})}catch(e){r=null}if(!r||!r.ok){toast('✖ '+((r&&r.message)||'連不到電腦'),4000);return null}toast('✔ 放好了',1200);return r.imgs}
async function shTake(S){const pk=SH.pick;if(!pk)return;const r=await shUse(S);if(!r)return;shClose();pk.cb(r)}
function shClose(){const o=$('#shOv');if(o)o.remove();if(SH.pick){SH.pick=null;SH.sel=null;SH.d=null}}
function shOpen(multi,cb){shClose();const o=document.createElement('div');o.id='shOv';o.innerHTML='<div class="shin"></div>';document.body.appendChild(o);SH={p:LS.get('shlast',''),q:'',sel:multi?new Set():null,pick:{multi,cb},d:null,trash:false};
  const cb0=SH.pick.cb;SH.pick.cb=r=>{LS.set('shlast',SH.p);cb0(r)};shLoad(true)}
async function shUp(F,R){if(!F.length)return;const to=SH.p;let ok=0,bad=[],dup=[];const H=await api('/api/shared',{a:'have',files:F.map(f=>({n:f.name||'',s:f.size}))}).catch(()=>null),HV=(H&&H.have)||{};   // V0.5.04 檔名、大小都一樣的先跳過，不用再傳一次
  for(let i=0;i<F.length;i++){const f=F[i],rl=R&&R.get(i);if(HV[i]){dup.push(HV[i]);continue}toast(`⬆ 上傳 ${i+1}／${F.length}…`,60000);
    try{const b=/jpe?g|png|webp|gif|bmp/i.test(f.type||f.name)?f:await shrink(f),u=U('/api/shared',Object.assign({a:'up',p:rl?(to?to+'/':'')+rl:to,n:f.name||''},rl?{mk:1}:{})),d=await b.arrayBuffer();let r=await api(u,d,true).catch(()=>null);if(!r)r=await api(u,d,true);if(!r.ok)throw new Error(r.message);r.dup?dup.push(r.dup):ok++}catch(e){bad.push(`${f.name||'照片'}：${e.message||'傳不上去'}`)}}
  toast(`${bad.length?'':'✔ '}傳好 ${ok} 張${dup.length?`，跳過 ${dup.length} 張已經有的（例如在 ${dup[0]}）`:''}${bad.length?`，${bad.length} 張沒成功：${bad[0]}`:''}`,bad.length||dup.length?7000:2500);if(SH.p===to)shLoad()}
async function shDups(){toast('比對中…',60000);const j=await api(U('/api/shared',{a:'dups'})).catch(()=>null);if(!j||!j.ok)return toast('✖ '+((j&&j.message)||'連不到電腦'),4000);const G=j.groups,X=G.flatMap(g=>g.slice(1).map(x=>x.p));if(!X.length)return toast('✔ 沒有重複的照片',3000);toast(`找到 ${X.length} 張重複的`,1500);
  const o=document.createElement('div');o.id='pkOv';o.className='shp';o.innerHTML=`<div class="shpi" style="width:min(560px,100%)"><b style="font-size:17px">🔎 重複的照片：${G.length} 組，多了 ${X.length} 張</b><span class="mu">內容一模一樣才算，檔名不同也找得到。每一組留最早放的那張。</span>${G.slice(0,60).map(g=>`<div class="row" style="gap:8px;align-items:center"><img src="${IMGT(g[0].f)}" loading="lazy" style="width:56px;height:56px;object-fit:cover;border-radius:8px"><span style="font-size:12.5px;flex:1;overflow-wrap:anywhere">✔ 留 ${esc(g[0].p)}${g.slice(1).map(x=>`<br><span class="mu">🗑 ${esc(x.p)}</span>`).join('')}</span></div>`).join('')}${G.length>60?`<span class="mu">還有 ${G.length-60} 組沒列出來</span>`:''}<button class="btn" data-dd="1">把多的 ${X.length} 張放進回收桶</button><button class="pill" data-dd="0">先不要</button></div>`;document.body.appendChild(o);
  o.onclick=async e=>{const b=e.target.closest('[data-dd]');if(!b&&e.target!==o)return;o.remove();if(!b||b.dataset.dd!=='1')return;const r=await api('/api/shared',{a:'del',items:X});toast(r.message||'',4000);shLoad()}}
function shTrash(B,d){const L=d.items||[];B.innerHTML=`<div class="shw"><div class="row" style="align-items:center;gap:8px"><button class="pill" id="shBk">‹ 回共用資料夾</button><b style="flex:1">🗑 回收桶</b></div><div class="mu" style="margin:8px 0">刪掉的放這裡 ${d.days} 天，之後才真的清掉。</div><div class="shg">${L.map(x=>`<div class="shi">${x.f&&!x.dir?`<img src="${IMGT(x.f)}" loading="lazy">`:'<div style="aspect-ratio:1;display:flex;align-items:center;justify-content:center;font-size:40px">📁</div>'}<small>${esc(x.name)}${x.dir?`（${x.n} 張）`:''}</small><div class="row" style="gap:4px;padding:4px"><button class="pill acc" data-shr="${x.id}">還原</button><button class="pill er" data-shz="${x.id}">永久刪</button></div></div>`).join('')}</div>${L.length?'':'<div class="mu" style="padding:20px 0;text-align:center">回收桶是空的</div>'}</div>`;
  $('#shBk',B).onclick=()=>shGo(SH.p);const go=async(a,id)=>{const r=await api('/api/shared',{a,items:[id]});toast(r.message||'',2500);shLoad()};
  $$('[data-shr]',B).forEach(b=>b.onclick=()=>go('back',b.dataset.shr));$$('[data-shz]',B).forEach(b=>b.onclick=()=>{if(confirm('永久刪掉？這個救不回來。'))go('purge',b.dataset.shz)})}
function shView(i){const x=SH.d&&SH.d.files[i];let o=$('#svOv');if(!x){if(o)o.remove();return}if(!o){o=document.createElement('div');o.id='svOv';document.body.appendChild(o)}const n=SH.d.files.length,lib=SH.d.lib;
  o.innerHTML=`<div class="row" style="width:100%;align-items:center"><span class="mu" style="flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(x.name)}　${i+1}／${n}</span><button class="pill" data-sv="x">✕ 關閉</button></div><img src="${IMGU(x.f)}"><div class="row" style="gap:8px;width:100%"><button class="btn" data-sv="p" ${i?'':'disabled'} style="flex:1">‹ 上一張</button><button class="btn" data-sv="n" ${i<n-1?'':'disabled'} style="flex:1">下一張 ›</button></div><div class="row" style="gap:6px;flex-wrap:wrap;justify-content:center"><button class="pill acc" data-sv="gen">🎨 拿去改圖</button><a class="pill" href="${U('/api/img',{f:x.f,dl:1})}" download>⬇ 存到這台</a>${lib?'':'<button class="pill" data-sv="ren">✎ 改名</button><button class="pill" data-sv="mv">📂 搬到…</button><button class="pill er" data-sv="del">🗑 刪掉</button>'}</div>`;
  $$('[data-sv]',o).forEach(b=>b.onclick=()=>{const a=b.dataset.sv;if(a==='p'||a==='n')return shView(i+(a==='p'?-1:1));o.remove();if(a!=='x')shAct(a,[x.p])})}
async function shTree(title,cb){const j=await api(U('/api/shared',{a:'tree'})).catch(()=>null);if(!j||!j.ok)return toast('連不到電腦',3000);const old=$('#pkOv');if(old)old.remove();const o=document.createElement('div');o.id='pkOv';o.className='shp';
  o.innerHTML=`<div class="shpi"><b style="font-size:17px">${esc(title)}</b>${j.dirs.map(d=>`<button class="pill" data-to="${esc(d.p)}" style="margin-left:${d.lv?(d.lv-1)*22:0}px;text-align:left">📁 ${esc(d.name)}</button>`).join('')}<button class="pill" data-new="1">＋ 新資料夾</button><button class="pill" data-no="1">取消</button></div>`;document.body.appendChild(o);
  o.onclick=async e=>{if(e.target===o||e.target.closest('[data-no]'))return o.remove();const b=e.target.closest('[data-to]');if(b){o.remove();return cb(b.dataset.to)}
    if(e.target.closest('[data-new]')){const n=prompt('新資料夾叫什麼？');if(!n||!n.trim())return;const r=await api('/api/shared',{a:'mkdir',p:'',name:n.trim()});if(!r.ok)return toast(r.message||'',3000);o.remove();cb(r.p)}}}
// 做好的圖存一份到共用資料夾：第一次選資料夾，之後按一下就存到同一個
async function shKeep(L,to){if(to===undefined)to=LS.get('shkeep',null);if(to===null)return shTree('存到哪個資料夾？（之後按一下就存到這裡）',t=>{LS.set('shkeep',t);shKeep(L,t)});
  const r=await api('/api/shared',{a:'keep',items:L,p:to}).catch(()=>({message:'連不到電腦'}));if(!r.ok){LS.set('shkeep',null);return toast('✖ '+(r.message||'')+'。再按一次重新選資料夾',5000)}
  let o=$('#shkB');if(o)o.remove();o=document.createElement('div');o.id='shkB';o.innerHTML=`<span>${esc(r.message)}</span><button class="pill">換別的資料夾</button>`;document.body.appendChild(o);const t=setTimeout(()=>o.remove(),6000);
  $('button',o).onclick=()=>{clearTimeout(t);o.remove();shTree('改存到哪個資料夾？',async t2=>{LS.set('shkeep',t2);const m=await api('/api/shared',{a:'mv',items:r.items,to:t2});toast(m.message||'',2500)})}}
// 選照片：手機裡的檔案／共用資料夾
// V0.5.04 新版 Android 的「相簿」只列相機、截圖、下載；不限檔案類型就會打開完整的檔案畫面，每個資料夾都進得去（選到不是照片的自己略過）
const ANDR=/Android/i.test(navigator.userAgent);
function fileGo(i,all){if(!i)return;i.webkitdirectory=all==='d';if(i.dataset.acc===undefined)i.dataset.acc=i.accept||'';if(all){i.dataset.any='1';i.removeAttribute('accept')}else{delete i.dataset.any;i.accept=i.dataset.acc}i.click()}
document.addEventListener('change',e=>{const i=e.target;if(!i||i.type!=='file'||!i.dataset.any||!i.files.length)return;const A=[...i.files],F=A.filter(f=>!/(^|\/)\./.test(f.webkitRelativePath||'')&&(/^image\//.test(f.type)||/\.(jpe?g|png|webp|heic|heif|bmp|gif)$/i.test(f.name)));i._rel=new Map(F.map((f,k)=>[k,(f.webkitRelativePath||'').split('/').slice(0,-1).join('/')]));if(F.length===A.length)return;
  toast(F.length?`略過 ${A.length-F.length} 個不是照片的檔案`:'選到的不是照片',3000);const d=new DataTransfer();F.forEach(f=>d.items.add(f));i.files=d.files;if(!F.length)e.stopImmediatePropagation()},true);
const PSB=(k,t,c)=>`<button class="${c?'pill':'btn'}" data-ps="${k}" ${k==='s'?'style="background:#2563eb"':''}>${t}</button>`;
function pickBox(H,go){const old=$('#pkOv');if(old)old.remove();const o=document.createElement('div');o.id='pkOv';o.className='shp';o.innerHTML=`<div class="shpi"><b style="font-size:17px">照片從哪裡拿？</b>${H}${PSB('x','取消',1)}</div>`;document.body.appendChild(o);
  o.onclick=e=>{const b=e.target.closest('[data-ps]');if(!b&&e.target!==o)return;o.remove();if(b&&b.dataset.ps!=='x')go(b.dataset.ps)}}
const PSD=()=>'webkitdirectory' in HTMLInputElement.prototype?PSB('d','📂 整包資料夾（裡面的照片全部）'):'';
const PSF=()=>ANDR?PSB('f','📱 手機裡的檔案（全部資料夾）')+PSB('g','🖼 手機相簿（最近的照片）'):PSB('g','📱 手機裡的檔案');
function pickSrc(multi,inp,cb,few){pickBox(PSF()+(multi?PSD():'')+PSB('s','📁 共用資料夾'),k=>k==='s'?shOpen(multi||few,cb):fileGo(inp(),k==='d'?'d':k==='f'))}
function pickUp(inp){pickBox(PSF()+PSD(),k=>fileGo(inp,k==='d'?'d':k==='f'))}   // 上傳、存進庫：只有手機這一邊
document.addEventListener('click',e=>{const k=e.target.closest&&e.target.closest('[data-shk]');if(k){e.preventDefault();e.stopPropagation();return shKeep(k.dataset.shk.split('|'))}
  const z=e.target.closest&&e.target.closest('[data-pz]');if(z){e.preventDefault();e.stopPropagation();pzAct(z.dataset.pz,z.dataset.k)}},true);
// ---- V0.5.03 🦴 照片裡的動作：先抓骨架。骨架圖存起來，歷史紀錄看得到（不算一張圖），按一下存進骨架庫
function pzBlob(j){const W0=j.w||1,H0=j.h||1,s=1024/Math.max(W0,H0),W=Math.round(W0*s),H=Math.round(H0*s),c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d');g.fillStyle='#000';g.fillRect(0,0,W,H);const Q=j.kps.map(q=>q[2]>0?[q[0]*s,q[1]*s]:null),sw=Math.max(3,Math.min(W,H)/130);   // 只畫照片裡看得到的關節，看不到的不猜
  PS_LIMB.forEach(([a,b],i)=>{const A=Q[a],B=Q[b];if(!A||!B)return;g.globalAlpha=.6;g.fillStyle=`rgb(${PS_COL[i].join()})`;g.beginPath();g.ellipse((A[0]+B[0])/2,(A[1]+B[1])/2,Math.hypot(A[0]-B[0],A[1]-B[1])/2,sw,Math.atan2(A[1]-B[1],A[0]-B[0]),0,7);g.fill()});g.globalAlpha=1;
  Q.forEach((q,i)=>{if(!q)return;g.fillStyle=`rgb(${PS_COL[i].join()})`;g.beginPath();g.arc(q[0],q[1],sw,0,7);g.fill()});
  ['rh','lh'].forEach(k=>{const h=(j[k]||[]).map(q=>q[2]>0?[q[0]*s,q[1]*s]:null);if(!h.length)return;g.lineWidth=Math.max(1,sw*.5);PS_HE.forEach(([x,y],i)=>{if(!h[x]||!h[y])return;g.strokeStyle=`hsl(${i/PS_HE.length*360},100%,50%)`;g.beginPath();g.moveTo(...h[x]);g.lineTo(...h[y]);g.stroke()});g.fillStyle='#00f';h.forEach(q=>{if(q){g.beginPath();g.arc(q[0],q[1],Math.max(1,sw*.45),0,7);g.fill()}})});
  g.fillStyle='#fff';(j.face||[]).forEach(q=>{if(q[2]>0){g.beginPath();g.arc(q[0]*s,q[1]*s,Math.max(1,sw*.35),0,7);g.fill()}});return new Promise(r=>c.toBlob(r,'image/png'))}
async function pzFrom(k,nm){mxSet(k,{img:nm,kind:'photo',back:false,ph:'',sk:'',say:'',pmsg:'🔍 正在抓骨架…'});const cur=()=>MX[k].img===nm,no=(m,need)=>{if(cur()){MX[k].pmsg='抓不到骨架：'+m+'。先照原照片做也可以';MX[k].need=need||'';mxSave();gMx()}};let j;
  try{j=await api(U('/api/posedet',{img:nm,m:gLaneV()}))}catch(e){return no('連不到電腦')}if(!j||!j.ok)return no((j&&j.message)||'沒有回應',j&&j.need&&(j.m||'local'));if(!cur())return;const by0=j.by;
  if(j.people&&j.people.length>1){const a=prompt(`照片裡有 ${j.people.length} 個人（照大小排，1＝最大的那個），要第幾個的動作？`,'1'),x=j.people[Math.max(0,Math.min(j.people.length-1,(parseInt(a)||1)-1))];if(x&&x.ok)j=x}
  if(!j.by)j.by=by0;
  try{const b=await pzBlob(j),r=await api('/api/gen_upload',await b.arrayBuffer(),true);if(!r.ok)return no(r.message||'上傳失敗');const F=psFromKps(j);await api('/api/posemark',{img:r.img,src:nm,P:F.P,cw:F.cw,ch:F.ch,X:F.X||{}});if(!cur())return;
    const q=j.kps,bk=!(q[0][2]>0)&&(q[16][2]>0||q[17][2]>0);mxSet(k,{img:r.img,kind:'sk',back:bk,ph:nm,sk:'',say:mxSay(q),pmsg:'',need:false});toast(`🦴 抓到骨架了（${j.by||'3060'} 抓的）：動作會照這個骨架`,3000)}catch(e){no(e.message||'沒成功')}}
function pzBits(o,k){if(!o.img)return '';const B=(a,t,c)=>`<button class="pill ${c||''}" data-pz="${a}" data-k="${k}">${t}</button>`;
  if(o.kind==='sk'&&o.ph)return `<div class="row" style="align-items:center;gap:6px;flex-wrap:wrap"><img src="${IMGT('inputs/'+o.ph)}" style="height:54px;border-radius:8px" onerror="this.remove()"><span class="mu" style="font-size:12px">← 從這張抓的</span>${B('save','💾 存進骨架庫')}${B('photo','改成照原照片做')}</div>`;
  if(o.kind==='photo')return `<div class="row" style="align-items:center;gap:6px;flex-wrap:wrap">${o.pmsg?`<span class="mu" style="font-size:12px">${esc(o.pmsg)}</span>`:''}${/正在/.test(o.pmsg||'')?'':o.sk?B('sk','🦴 照骨架做','acc'):B('again','🦴 抓骨架','acc')}${o.need?B('node',o.need==='local'||o.need===true?'🧩 去安裝':'🧩 幫 4080 安裝'):''}</div>`;return ''}
async function pzSave(img){const m=await api(U('/api/posemark',{img})).catch(()=>null);if(!m||!m.ok)return toast('✖ '+((m&&m.message)||'連不到電腦'),4000);const n=prompt('這個姿勢叫什麼名字？','姿勢');if(n===null)return;const c=psCatPick();if(c===null)return;const r=await psSave(m.P,m.cw,m.ch,n.trim()||'姿勢',c,m.src,m.X);toast(r&&r.ok?r.message:'✖ 沒存到',3000)}
function pzAct(a,k){if(a==='hist')return pzSave(k);const o=MX[k];if(!o)return;if(a==='save')return pzSave(o.img);if(a==='again')return pzFrom(k,o.img);
  if(a==='photo')return mxSet(k,{img:o.ph,kind:'photo',back:false,ph:'',sk:o.img,skb:o.back,pmsg:'照原照片的動作'});if(a==='sk')return mxSet(k,{img:o.sk,kind:'sk',back:!!o.skb,ph:o.img,sk:'',pmsg:''});
  if(a==='node'&&o.need&&o.need!=='local'&&o.need!==true){if(!confirm('在 4080 安裝抓骨架的節點？要下載幾百 MB，過幾分鐘好。裝好以後 4080 的 ComfyUI 要關掉再打開一次。'))return;return api('/api/helpers',{a:'ctl',op:'cnaux'}).then(r=>toast(r.ok?'4080 開始裝了，進度看「兩台GPU」的 4080 卡片':(r.message||'沒成功'),6000)).catch(()=>toast('連不到電腦',3000))}
  if(a==='node'){S.stab='set';S.scat='nodes';LS.set('stab','set');LS.set('scat','nodes');CUR='set';LS.set('tab','set');tabs();show()}}

function gCard(j,hist){const [nm,col]=GST[j.state]||[j.state,'var(--sub)'];let st=nm;
  if(j.state==='wait')st+=j.qpos?` 第 ${j.qpos} 個`:'';if(j.state==='wait'&&j.msg)st+=' · '+esc(j.msg);if(j.state==='run')st=`▶ ${esc(j.msg||'生成中')}`;
  const tm=new Date(j.t*1000).toLocaleString('zh-TW',{month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'});const busy=j.state==='wait'||j.state==='run';
  return `<div class="job${j.state==='wait'&&!hist?' jw':''}" data-jid="${j.id}"><div class="row">${hist&&HSEL?`<input type="checkbox" class="hck" data-ck="${j.id}" ${HSEL.has(j.id)?'checked':''}>`:''}<b>#${j.id}${jGpu(j)}</b><span style="color:${col};font-weight:800">${st}</span><span class="grow"></span><span class="mu">${esc(j.src)} ${tm}</span></div>
  <div class="mu clamp">${esc(j.prompt||'（沒有提示詞）')}</div><div class="mu hx" style="font-size:11.5px">${FTAG(j.img)}${j.mask?'🖌 局部 · ':''}${j.ref?'📎 參考圖 · ':''}${esc(j.wf)}${j.brief?' · '+esc(j.brief):''}${hist&&j.seed>=0?' · 種子 '+j.seed:''}</div>
  ${j.state==='run'?gBar(j)+`<img class="gpv" data-pv="${j.id}" onerror="this.style.display='none'" ${GPVU[j.id]?`src="${GPVU[j.id]}"`:''} style="${GPVU[j.id]?'':'display:none;'}max-height:180px;max-width:100%;border-radius:10px;margin-top:6px">`:''}<div class="hx">${gTimes(j)}</div>${j.diag&&!busy?`<div class="mu hx" style="font-size:11.5px;margin-top:2px">🩺 ${esc(j.diag)}</div>`:''}${j.pbrief?`<div class="mu hx" style="font-size:11.5px">⏱ ${esc(j.pbrief)}</div>`:''}${j.state==='fail'?`<div style="color:var(--red);font-size:12.5px">${esc(j.msg)}</div><button class="pill" data-g="fcopy" data-t="${esc(`#${j.id}｜${j.wf}｜${j.mach&&j.mach!=='local'?'幫手':'這台'}｜${String(j.msg).slice(0,400)}`)}" style="margin:4px 0">📋 複製錯誤給 Claude</button>${/〔E01〕/.test(j.msg)&&gLow(j.wf)?` <button class="pill acc" data-g="low" data-id="${j.id}" style="margin:4px 0">🪶 換省顯存那套重跑</button>`:''}${/〔E03〕/.test(j.msg)?` <button class="pill acc" data-g="fixm" data-id="${j.id}" style="margin:4px 0">🔧 處理缺的模型</button>`:''}${gFailTip(j.msg)}`:''}
  ${j.state==='done'&&/⚠/.test(j.msg||'')?`<div style="color:var(--yellow,#e6b450);font-size:12.5px">${esc(j.msg.slice(j.msg.indexOf('⚠')))}</div>`:''}
  <div class="th">${(j.imgs&&j.imgs.length?j.imgs:[j.img]).filter(Boolean).map(x=>{const f=(j.tins&&j.tins['inputs/'+x])||('inputs/'+x);const sk=j.sk&&j.sk[x];if(sk!==undefined)return `${sk?`<img class="src" src="${IMGT('inputs/'+sk)}" data-big="inputs/${esc(sk)}" loading="lazy" onerror="this.remove()">`:''}<span class="pzt"><img class="src" src="${IMGT(f)}" data-big="${esc(f)}" loading="lazy"><small class="mu">🦴 抓到的骨架</small>${hist==='trash'?'':`<button class="pill" data-pz="hist" data-k="${esc(x)}" style="font-size:11.5px">💾 存進骨架庫</button>`}</span>`;return ISV(x)?`<video class="src" src="${IMGU(f)}#t=0.5" muted playsinline preload="metadata"></video>`:`<img class="src" src="${IMGT(f)}" data-big="${esc(f)}" loading="lazy">`}).join('')}${j.img&&j.outs.length?'<span class="mu">→</span>':''}${j.outs.map((o,i)=>ISV(o)?`<div class="vo"><video src="${IMGU(o)}" controls playsinline preload="metadata"></video><div class="row"><a class="pill" href="${U('/api/img',{f:o,dl:1})}" download>⬇ 存影片</a><button class="pill" data-g="vnext" data-id="${j.id}" data-v="${esc(o)}" title="用這支影片的最後一格當新照片，接著做下一段">⏭ 接下一段</button><button class="pill" data-g="vlast" data-id="${j.id}" data-v="${esc(o)}" title="最後一格存成照片（可以拿去改圖）">🖼 最後一格</button><button class="pill" data-g="vgif" data-id="${j.id}" data-v="${esc(o)}" title="轉成 GIF（LINE、聊天軟體直接會動）">🎞 存 GIF</button></div></div>`:`<img src="${IMGT(o)}" data-big="${esc(o)}" data-id="${j.id}" data-i="${i}" loading="lazy">`).join('')}</div>
  <div class="row hx">${hist==='trash'?'':busy?`${j.stall?`<button class="pill" data-g="restart" data-id="${j.id}" title="ComfyUI 很久沒進度：中斷、清掉記憶體、放回排隊重來">🔄 中斷重來</button>`:''}${j.state==='wait'?`<button class="pill" data-g="top" data-id="${j.id}">⏫ 先做這個</button>`:''}<button class="pill er" data-g="cancel" data-id="${j.id}">⏹ 取消</button>${(()=>{const bk=j.batch||j.id,m=GQS.b[String(bk)]||0;if(hist||m<2||GBSEEN.has(bk))return '';GBSEEN.add(bk);return `<button class="pill er" data-g="cancelb" data-id="${bk}">⏹ 取消這一批（${m} 個）</button>`})()}`:`<button class="pill" data-g="rerun" data-id="${j.id}">↻ 再跑一次</button>`}
  ${busy||hist==='trash'?'':`<button class="pill" data-g="fill" data-id="${j.id}">✎ 用這組設定</button><button class="pill" data-g="xp" data-id="${j.id}" title="把這一次的設定做成 ZIP，可以給別人">📤 輸出工作流</button>`}${hist==='trash'?'':`<button class="pill" data-g="jlog" data-id="${j.id}" title="這個工作的紀錄：設定、過程、每 5 秒的 CPU／記憶體／顯示卡。卡住或很慢時傳給 Claude">📋 紀錄</button>`}${!busy&&j.state==='done'&&j.outs&&j.outs.length&&ISV(j.outs[0])&&vcSrc(j)?`<button class="pill acc" data-g="vcmp" data-id="${j.id}">⇆ 跟原影片比</button>`:''}${!busy&&j.state==='done'&&!j.cmp&&gOther(j.wf)?`<button class="pill acc" data-g="other" data-id="${j.id}">${gOther(j.wf)[1]} 換 ${/GROK|INT8/.test(gOther(j.wf)[0])?'GROK':'Qwen'}</button>`:''}${!busy&&!hist?`<button class="pill" data-g="hide" data-id="${j.id}">收起</button>`:''}${hist&&hist!=='trash'&&!busy&&j.img&&!ISV(j.img)&&!j.cmp?`<button class="pill" data-g="tocmp" data-id="${j.id}">🧪 拿去比較</button>`:''}${hist&&!busy?hBtns(hist):''}</div></div>`}
/* V0.3.45 連不到 ComfyUI／卡住：最上面一條提醒（等了多久、可能原因、再試一次、暫停） */
function gWaitBan(j){const e=$('#gwaitb');if(!e)return;const st=(j.jobs||[]).filter(x=>x.state==='run'&&x.stall);
  const dn=!j.wait&&!st.length&&j.cdown;   // V0.3.87 沒排隊也看得到「ComfyUI 沒開」＋🚀 打開
  if(dn){e.innerHTML=`<div class="gfin" style="border-color:var(--orange);margin-bottom:10px"><div class="h"><b>⚠ ComfyUI 沒開（電腦開著，ComfyRemote 也在，只是連不到 ComfyUI）</b></div><div class="row" style="gap:8px;margin-top:8px;flex-wrap:wrap">${j.cexe?'<button class="pill acc" id="gwL">🚀 打開 ComfyUI</button>':'<span class="mu">找不到 ComfyUI 程式：到「設定 → 🚀 開關 ComfyUI」填位置</span>'}<button class="pill" id="gwR">🔄 再連一次</button></div></div>`}
  else if(!j.wait&&!st.length){e.innerHTML='';return}const m=j.wait&&j.wait_t?Math.max(1,Math.round((j.now-j.wait_t)/60)):0;
  if(!dn)
  e.innerHTML=`<div class="gfin" style="border-color:var(--orange);margin-bottom:10px"><div class="h"><b>⚠ ${j.wait?`連不到 ComfyUI${m?' 已 '+m+' 分鐘':''}：排隊 ${(j.qsum||{}).n||0} 張在等`:`ComfyUI 卡住沒進度（#${st.map(x=>x.id).join('、#')}）`}</b></div>
  <div class="mu" style="font-size:13px;margin-top:4px">${j.wait?'可能是：①電腦上的 ComfyUI 沒開／正在更新或重開 ②開著但記憶體不夠，在用硬碟當記憶體，慢到回不了話（工作管理員看「記憶體」和「專用 GPU 記憶體」）。連上後會自動接著做；等的時候不會跟 SortCut／GoPro 要效能。':'多半是顯示卡記憶體或 RAM 不夠：已請 SortCut／GoPro 先放掉顯示卡；可以按卡片上的「🔄 中斷重來」，20 分鐘會自動重來一次。'}</div>
  <div class="row" style="gap:8px;margin-top:8px;flex-wrap:wrap">${j.wait?'<button class="pill" id="gwR">🔄 再連一次</button>':''}${j.wait&&j.cexe?'<button class="pill acc" id="gwL">🚀 打開 ComfyUI</button>':''}${j.cexe?'<button class="pill acc" id="gwX">🔄 重開 ComfyUI</button>':''}${j.wait&&j.cexe?`<label class="mu" style="font-size:12.5px;display:flex;gap:4px;align-items:center"><input type="checkbox" id="gwA" ${j.cauto?'checked':''}> 連不到就自動打開／重開</label>`:''}${j.wait&&!j.cexe?`<div style="flex-basis:100%;display:flex;gap:6px"><input id="gwE" class="gsel" style="flex:1;min-width:0" placeholder="找不到 ComfyUI 程式：貼上 Comfy Desktop.exe 或 .bat 的完整路徑"><button class="pill acc" id="gwES">儲存</button></div>`:''}<button class="pill" id="gwP">⏸ 先暫停生圖</button></div></div>`;
  if($('#gwL'))$('#gwL').onclick=async()=>{const r=await api('/api/gen_act',{a:'launch',id:0});toast(r.message||'',5000)};if($('#gwA'))$('#gwA').onchange=async ev=>{const r=await api('/api/gen_act',{a:'autostart',id:0,on:ev.target.checked});toast(r.message||'',3000)};
  if($('#gwX'))$('#gwX').onclick=()=>gCRestart();
  if($('#gwES'))$('#gwES').onclick=async()=>{const v=$('#gwE').value.trim().replace(/^"|"$/g,'');if(!v)return;await setVal('comfy_exe',v);const r=await api('/api/gen_act',{a:'launch',id:0});toast(r.message||'',5000);gJobs()};   // V0.3.73
  if($('#gwR'))$('#gwR').onclick=async()=>{const r=await api('/api/gen_act',{a:'recheck',id:0});toast(r.message||'',4000);gJobs()};
  if($('#gwP'))$('#gwP').onclick=async()=>{const r=await api('/api/bgctl',{a:'pause',k:'gen'}).catch(()=>null);toast(r&&r.ok!==false?'⏸ 生圖暫停了（上面「背景」可以繼續）':'到上面「背景」按暫停',4000);gJobs()}}
/* V0.4.89 ⬇ 排隊的工作還缺模型：這裡當場下載，不用繞去「兩台GPU」。幾秒沒動作就自己下載，抓完工作自己開始；同一個流程再排第二組只是排隊，不會重複下載 */
let GND={},GNDL='',GNDX=[];
function gNeedTick(){$$('[data-ncd]').forEach(el=>{const s=Math.min(5,Math.ceil(((GND[el.dataset.ncd]||0)-Date.now())/1000));el.textContent=s>0?s+' 秒後自己下載':'開始下載…'})}
const gSoon=()=>{gJobs();setTimeout(()=>{if(CUR==='gen')gJobs()},800);setTimeout(()=>{if(CUR==='gen')gJobs()},1700)};   // 剛排好工作：馬上多看兩次（缺模型的那張卡 1 秒內就出來，不用等下一輪）
setInterval(()=>{if(CUR==='gen'&&!document.hidden&&GNDL)gNeedTick()},500);
/* V0.5.08 放行／限速：選每秒幾 MB。關掉視窗＝不改 */
function askRate(now){return new Promise(ok=>{const o=kitBox(`<b style="font-size:17px">下載要多快？</b><span class="mu">選了就開始。之後隨時可以再改。</span><div class="row" style="gap:8px;flex-wrap:wrap">${[1,2,5,10].map(v=>`<button class="pill ${now===v?'acc':''}" data-rt="${v}">每秒 ${v} MB</button>`).join('')}<button class="pill ${now===0?'acc':''}" data-rt="0">不限速</button></div><div class="row" style="gap:6px"><input id="rtV" class="gsel" type="number" inputmode="decimal" min="0.1" max="80" step="0.1" placeholder="自己填（MB）" style="flex:1;min-width:0"><button class="pill" id="rtG">用這個</button></div><button class="pill" data-kx="1">先不要</button>`);
  let d=false;const end=v=>{if(d)return;d=true;clearInterval(t);o.remove();ok(v)},t=setInterval(()=>{if(!o.isConnected)end(null)},300);o.addEventListener('click',e=>{const b=e.target.closest('[data-rt]');if(b)end(+b.dataset.rt);else if(e.target.closest('#rtG')){const v=+$('#rtV').value;v>0&&v<=80?end(v):toast('填 0.1 到 80',2500)}})})}
async function dlGo(url,id,now){const rate=await askRate(now);if(rate===null)return;const r=await api('/api/helpers',{a:'dlgo',url,id,rate}).catch(()=>({message:'連不到電腦'}));toast(r.message||'失敗',4000);if(CUR==='gen')gJobs();else if(CUR==='gpu')rGpu(true)}
/* 你按「讓 4080 拿模型」的那些：沒有工作在等，也看得到進度；抓完說一聲 */
function gFeed(j){const e=$('#ghj');if(!e)return;const off=LS.get('hjoff',[]),L=(j.hjs||[]).filter(x=>!off.includes(x.id)),h=L.map(x=>{const k=esc(x.id),bt=[];let hd,bd='',c='var(--orange)';
    if(x.state==='done'){c='#45d483';hd='✔ 模型下載完了，可以執行';bt.push(`<button class="pill acc" data-hu="${k}">用這個流程</button>`,`<button class="pill" data-hx="${k}">知道了</button>`)}
    else if(x.away){hd=`🏢 下載已擱置（${fmtB(x.size)}）`;bd=`原因：4080 連到「${esc(x.net)}」，而且超過 ${x.gb} GB。離開這個網路會自己開始。`;bt.push(`<button class="pill acc" data-hg="${k}">✔ 放行</button>`)}
    else if(x.state==='fail'&&!x.retry){hd='✖ 模型下載失敗';bd=esc(x.err||'');bt.push(`<button class="pill" data-hx="${k}">知道了</button>`)}
    else{hd=`⬇ 4080 跟 3060 拿模型${x.state==='run'?' '+(x.pct||0)+'%':''}`;bd=x.held?'效能調度按了「先停」，放行後接著抓':x.on?esc(x.now||x.err||'馬上開始'):'4080 的下載小程式沒開，打開就會開始';bt.push(`<button class="pill" data-hg="${k}">🐢 限速（${x.rate?`每秒 ${x.rate} MB`:'不限速'}）</button>`)}
    if(!['done','fail'].includes(x.state)||x.retry)bt.push(`<button class="pill" data-ht="${k}">⏹ 停止</button>`);
    return `<div class="gfin" data-hjs="${x.away?'away':x.state}" style="border-color:${c};margin-bottom:10px"><div class="h"><b style="white-space:normal">${hd}</b></div><div class="mu" style="font-size:13px;margin-top:4px">${x.wf?`「${esc(x.wf)}」　`:''}${bd}</div>${x.state==='run'?`<div style="height:6px;border-radius:3px;background:rgba(127,127,127,.25);margin-top:6px;overflow:hidden"><div style="height:100%;width:${x.pct||0}%;background:#3fb6f2"></div></div>`:''}<div class="row" style="gap:8px;margin-top:8px;flex-wrap:wrap">${bt.join('')}</div></div>`}).join('');
  for(const x of L)if(x.state==='done'&&!LS.get('hjsaid',[]).includes(x.id)){LS.set('hjsaid',LS.get('hjsaid',[]).concat(x.id).slice(-30));toast(`✔ 4080 的模型下載完了：${x.wf}，可以執行`,7000)}
  if(e._h===h)return;e._h=h;e.innerHTML=h;const of=i=>L.find(x=>x.id===i),bye=i=>{LS.set('hjoff',off.concat(i).slice(-30));gFeed(j)};
  $$('[data-hg]',e).forEach(b=>b.onclick=()=>{const x=of(b.dataset.hg);dlGo(x.url,x.id,x.away?null:x.rate)});$$('[data-hx]',e).forEach(b=>b.onclick=()=>bye(b.dataset.hx));
  $$('[data-hu]',e).forEach(b=>b.onclick=()=>{const x=of(b.dataset.hu),w=GWFS.find(w=>w.name===x.wf);if(w){LS.set('gfav',!!w.fav);gwFill(w.name);gWfInfo();favTabs()}bye(x.id)});
  $$('[data-ht]',e).forEach(b=>b.onclick=async()=>{const x=of(b.dataset.ht);if(!confirm('停止下載？抓到一半的會留著。'))return;await api('/api/helpers',{a:'dlstop',url:x.url,id:x.id});gJobs()})}
/* V0.5.10 🔧 失敗那張卡直接處理缺的模型，不用再去設定找 */
async function fixOpen(id){const o=kitBox(`<b style="font-size:17px">🔧 #${id} 缺的模型</b><div id="fxB" class="mu">看看哪台有…</div><button class="pill" data-kx="1">關</button>`,560);
  const load=async()=>{const B=$('#fxB');if(!B)return;const r=await api('/api/gen_act',{a:'fix',id}).catch(()=>({message:'連不到電腦'}));if(!B.isConnected)return;if(!r.ok){B.innerHTML=`<span style="color:var(--orange)">${esc(r.message||'讀不到')}</span>`;return}
    const no=r.files.filter(f=>!f.have),need4=r.files.filter(f=>f.ok4===false),mk=v=>v===null?'❔ 不知道':v?'✔ 有':'✖ 沒有';
    B.innerHTML=`<div style="font-size:12.5px">「${esc(r.wf)}」，看的是這一次真的選的模型</div><div style="max-height:34vh;overflow:auto;margin-top:6px">${r.files.map(f=>`<div style="padding:7px 0;border-top:1px solid rgba(127,127,127,.18)"><b style="overflow-wrap:anywhere;color:var(--text)">${esc(f.name)}</b>${f.size?`　${fmtB(f.size)}`:''}<br>3060：${f.have?'<span style="color:#45d483">✔ 有</span>':'<span style="color:var(--red)">✖ 沒有</span>'}${r.h4?`　4080：<span style="color:${f.ok4===false?'var(--orange)':f.ok4?'#45d483':'inherit'}">${mk(f.ok4)}</span>`:''}</div>`).join('')}</div>
     ${no.length?`<div style="margin-top:10px"><b style="color:var(--orange)">有 ${no.length} 個 3060 沒找到</b><br>其實有、只是放在別的地方：貼上它在 3060 的位置（資料夾，或整個檔案的路徑）<div class="row" style="gap:6px;margin-top:6px"><input id="fxD" class="gsel" style="flex:1;min-width:0" placeholder="例如 D:\\AI\\models"><button class="pill acc" id="fxDG">找</button></div>${no.filter(f=>f.link).map(f=>`<button class="pill" data-fxg="${esc(f.file)}" style="margin-top:6px">⬇ 3060 從官方抓 ${esc(f.name.slice(0,28))}</button>`).join(' ')}<div style="margin-top:6px">都沒有的話：在 3060 的 ComfyUI 用管理器下載，再回來按。</div></div>`:''}
     ${r.h4?`<button class="btn" id="fx4" style="margin-top:12px">${need4.length&&!no.length?`🖥 4080 去跟 3060 拿 ${need4.length} 個，拿好自己跑`:'🖥 用 4080 跑'+(no.length?'（缺的等 3060 有了再自己拿）':'')}</button>${r.on?'':'<div style="color:var(--orange);margin-top:4px">4080 的下載小程式沒開，打開才會去拿</div>'}`:''}<button class="pill" id="fx3" style="margin-top:8px;width:100%">用 3060 重跑</button>`;
    const go=async a=>{const x=await api('/api/gen_act',{a,id}).catch(()=>({message:'連不到電腦'}));toast(x.message||'失敗',6000);if(x.ok){o.remove();if(CUR==='gen')gSoon()}};if($('#fx4'))$('#fx4').onclick=()=>go('rerun4');$('#fx3').onclick=()=>go('rerun3');
    if($('#fxDG'))$('#fxDG').onclick=async()=>{const x=await api('/api/gen_act',{a:'fixdir',id,path:$('#fxD').value}).catch(()=>({message:'連不到電腦'}));toast(x.message||'失敗',5000);if(x.ok)load()};
    $$('[data-fxg]',B).forEach(b=>b.onclick=async()=>{b.disabled=true;const x=await api('/api/gen_act',{a:'fixget',id,file:b.dataset.fxg});toast(x.message||'失敗',5000)})};load()}
async function m4Get(wf){if(!wf)return;toast('看 4080 缺什麼…',30000);const r=await api('/api/helpers',{a:'dl',url:'',wf,params:LS.get('gpar:'+wf,{})}).catch(()=>({message:'連不到電腦'}));toast(r.message||'失敗',r.ok?6000:9000);if(CUR==='gen')gJobs()}
/* V0.5.08 🧹 一鍵清理模型：很久沒用、刪了拿得回來的先幫你勾好 */
async function cleanOpen(m){const o=kitBox(`<b style="font-size:17px">🧹 清理模型檔</b><div id="clB" class="mu">看看有哪些…</div><button class="pill" data-kx="1">關</button>`,560);let days=LS.get('cldays',14);
  const load=async()=>{const B=$('#clB');if(!B)return;B.textContent='看看有哪些…';const r=await api('/api/mdl',{a:'cplan',m,days}).catch(()=>({message:'連不到電腦'}));if(!B.isConnected)return;if(!r.ok){B.innerHTML=`<span style="color:var(--orange)">${esc(r.message||'讀不到')}</span>`;return}
    const F=r.files,ago=t=>t?`${Math.max(0,Math.floor((Date.now()/1000-t)/86400))} 天前`:'沒有紀錄',sum=()=>{const S=$$('[data-cf]:checked',B);$('#clG').textContent=S.length?`🧹 刪掉勾的 ${S.length} 個，省下 ${fmtB(S.reduce((a,x)=>a+(F[+x.dataset.cf].size||0),0))}`:'沒有勾';$('#clG').disabled=!S.length};
    B.innerHTML=`<div class="row" style="gap:6px;flex-wrap:wrap;align-items:center"><b>${esc(r.name)}</b><span>一共 ${F.length} 個、${fmtB(F.reduce((a,f)=>a+f.size,0))}</span><select id="clD" class="gsel" style="width:auto">${[3,7,14,30,60].map(d=>`<option value="${d}" ${d===r.days?'selected':''}>${d} 天沒用</option>`).join('')}</select></div>
     <div style="font-size:12.5px;margin:6px 0">${m?'勾好的是很久沒用、而且要用時拿得回來的。':'這台是模型的來源，4080 也來這裡拿，所以不幫你勾，要刪自己勾。'}你在電腦版 ComfyUI 自己跑的，這裡看不出來。</div>
     <div style="max-height:46vh;overflow:auto">${F.map((f,i)=>`<label class="row" style="gap:8px;padding:6px 0;align-items:flex-start;flex-wrap:nowrap"><input type="checkbox" data-cf="${i}" ${f.tick?'checked':''} ${f.busy?'disabled':''}><span style="overflow-wrap:anywhere;min-width:0"><b>${esc(f.name)}</b>　${f.size?fmtB(f.size):'大小不明'}<br><small>${f.busy?'排隊的工作要用，不能刪':`上次用：${ago(f.t)}　${f.back?esc(f.back):'<span style="color:var(--orange)">刪了要自己找回來</span>'}`}</small></span></label>`).join('')||'沒有模型'}</div><button class="btn" id="clG" style="margin-top:8px"></button>`;
    $$('[data-cf]',B).forEach(x=>x.onchange=sum);sum();$('#clD').onchange=e=>{days=+e.target.value;LS.set('cldays',days);load()};
    $('#clG').onclick=async()=>{const S=$$('[data-cf]:checked',B).map(x=>F[+x.dataset.cf]),bad=S.filter(f=>!f.back);if(!confirm(`從 ${r.name} 刪掉 ${S.length} 個模型？${bad.length?`\n\n其中 ${bad.length} 個刪了要自己找回來。`:''}`))return;$('#clG').disabled=true;const x=await api('/api/mdl',{a:'cdo',m,files:S.map(({name,kind,path})=>({name,kind,path}))}).catch(()=>({message:'連不到電腦'}));toast(x.message||'失敗',7000);if(x.ok){o.remove();if(CUR==='gpu')rGpu(true)}}};load()}
function gNeed(j){const e=$('#gneed');if(!e)return;const L=j.need||[];GNDX=L;if(!L.length){if(GNDL){GNDL='';e.innerHTML=''}GND={};return}
  const key=x=>x.m+'|'+x.wf,now=Date.now(),K={};for(const x of L){if(x.state!=='count')continue;const k=key(x),t=now+x.left*1000;K[k]=GND[k]&&Math.abs(GND[k]-t)<1500?GND[k]:t}GND=K;
  const B=(i,op,t,c)=>`<button class="pill ${c||''}" data-nd="${i}" data-op="${op}">${t}</button>`,lim=x=>x.rate?`每秒 ${x.rate} MB`:'不限速';
  const h=L.map((x,i)=>{const who=esc(x.mn),n=x.files.length+x.unknown.length,sz=x.size?`（約 ${fmtB(x.size)}）`:'';let hd,bd,bt='';
    if(x.state==='count'){hd=`⬇ ${who} 還缺 ${n} 個模型${sz}`;bd=`<b data-ncd="${esc(key(x))}" style="color:var(--orange)"></b>，抓完會自己開始做。`;bt=B(i,'go','⬇ 現在下載','acc')+B(i,'hold','先不要')}
    else if(x.state==='dl'){hd=`⬇ ${who} 正在下載模型${x.pct!=null?' '+x.pct+'%':''}`;bd=(x.on?esc(x.now||'排隊中，馬上開始'):'<span style="color:var(--orange)">那台的下載小程式沒開：到那台點兩下 run_dl_helper.bat 就會開始抓。</span>')+'<br>抓完會自己開始做，手機可以關掉。';bt=(x.m?B(i,'rate','🐢 限速（'+lim(x)+'）'):'')+B(i,'stop','⏹ 停止下載')}
    else if(x.state==='hold'){hd=x.away?`🏢 下載已擱置：${who} 缺 ${n} 個模型${sz}`:`⏸ ${who} 還缺 ${n} 個模型${sz}，還沒下載`;bd=x.away?`原因：連到「${esc(x.net)}」，而且超過 ${x.gb} GB。要在這裡抓就按放行，可以選限速；不然離開這個網路會自己開始。`:'工作留在排隊。按下載，抓完會自己開始做。';bt=x.away?B(i,'allow','✔ 放行','acc'):B(i,'go','⬇ 下載','acc')}
    else if(x.state==='fail'){hd=`✖ ${who} 的模型下載失敗`;bd=`<span style="color:var(--red)">${esc(x.err)}</span>`;bt=(/同意授權/.test(x.err||'')?`<button class="pill acc" data-hfn="${i}">🔑 在手機上處理授權</button>`:'')+B(i,'go','⬇ 再下載',/同意授權/.test(x.err||'')?'':'acc')}
    else if(x.via){const v=x.via;hd=`⚠ ${who} 要的模型，3060 也沒有`;bd=v.live?`3060 正在抓 ${v.pct}%，抓好 ${who} 會自己來拿。`:`${who} 只跟 3060 拿。先在 3060 的 ComfyUI 用管理器下載，放好後 ${who} 會自己來拿。`+(v.n?`${v.n===v.all?'這些':`其中 ${v.n} 個`} 3060 知道官方網址，也可以按下面直接抓。`:'');bt=v.n&&!v.live?B(i,'via','⬇ 先抓到 3060','acc'):''}
    else{hd=`⚠ ${who} 還缺模型，不知道去哪下載`;bd=x.m?'要在那台的 ComfyUI 自己下載（範本頁按「全部下載」）。放好後工作會自己開始。':'要自己放進 ComfyUI 的模型資料夾。'}
    return `<div class="gfin gnd" data-ns="${x.state}" style="border-color:var(--orange);margin-bottom:10px"><div class="h"><b style="white-space:normal">${hd}</b></div><div class="mu" style="font-size:13px;margin-top:4px">「${esc(x.wf)}」要用。${bd}</div>
      ${x.state==='dl'&&x.pct!=null?`<div style="height:6px;border-radius:3px;background:rgba(127,127,127,.25);margin-top:6px;overflow:hidden"><div style="height:100%;width:${x.pct}%;background:#3fb6f2"></div></div>`:''}
      <div class="mu" style="font-size:12px;word-break:break-all;margin-top:4px">${x.files.map(f=>esc(f.name)+(f.size?'　'+fmtB(f.size):'')).concat(x.unknown.map(u=>esc(u)+(x.only?'（3060 沒有）':'（不知道去哪下載）'))).join('<br>')}</div>
      ${bt?`<div class="row" style="gap:8px;margin-top:8px;flex-wrap:wrap">${bt}</div>`:''}</div>`}).join('');
  if(h!==GNDL){GNDL=h;e.innerHTML=h;$$('[data-nd]',e).forEach(b=>b.onclick=async()=>{const x=GNDX[+b.dataset.nd];if(!x)return;let op=b.dataset.op,rate=0;if(op==='allow'||op==='rate'){rate=await askRate(x.rate);if(rate===null)return;if(op==='allow')op='go'}b.disabled=true;const r=await api('/api/models',{a:'need',m:x.m,wf:x.wf,op,rate});toast(r.message||(r.ok?'好了':'失敗'),r.ok?3500:7000);GNDL='';gJobs()})}
  $$('[data-hfn]',e).forEach(b=>b.onclick=()=>{const x=GNDX[+b.dataset.hfn];if(!x)return;const f=(x.files.find(f=>/flux-?3|black-forest/i.test(f.name))||x.files[0]||{}).name;if(f)hfOpen(f,async()=>{const r=await api('/api/models',{a:'need',m:x.m,wf:x.wf,op:'go'});toast(r.message||(r.ok?'開始下載':'失敗'),4000);GNDL='';gJobs()})});
  gNeedTick()}
async function gCRestart(){if(!confirm('重開電腦上的 ComfyUI？\n（先關掉、再打開，大約 1～2 分鐘；正在做的會放回排隊，好了自動接著做。只重開，不更新）'))return;const r=await api('/api/gen_act',{a:'crestart',id:0});toast(r.message||'',6000);gJobs()}   // V0.3.72
async function gJobs(){const fs=LS.get('feedid',null);const j=await api(U('/api/gen',{fs:fs==null?1:fs}));if(j.ok)fbSet(j);if(j.ok&&j.upm&&(!!j.upm.rtx!==!!GUPM.rtx||j.upm.side!==GUPM.side)){GUPM=j.upm;if($('#gup'))gUp()}if(j.ok&&j.feed){if(fs!=null&&j.feed.items.length){const n0=GIMGS.length;for(const x of j.feed.items)if(!GIMGS.includes(x))GIMGS.push(x);const add=GIMGS.length-n0;if(add){LS.set('gimgs',GIMGS);if(CUR==='gen')gPrev();toast(`📥 下載好 ${add} 張照片，加進生圖了（共 ${GIMGS.length} 張）`,5000)}}LS.set('feedid',j.feed.last)}if(!j.ok||!$('#gj'))return;{const b=$('#gcrs');if(b){b.style.display=j.cexe&&((j.jobs||[]).some(x=>x.state==='run'||x.state==='wait')||j.wait)?'':'none';b.disabled=!!j.crs;b.textContent=j.crs?'🔄 重開中…':'🔄 重開 ComfyUI';b.onclick=gCRestart}}GJ=j.jobs||[];GQS=j.qsum||{n:0,b:{}};GBSEEN=new Set();gWaitBan(j);gNeed(j);gFeed(j);GOFF=(j.now||Date.now()/1000)-Date.now()/1000;const c=j.comfy||{};
  const gpu=String(c.gpu||'').replace(/^cuda:\d+\s*/,'').replace(/\s*:\s*cuda\w*$/i,'').replace(/^NVIDIA\s+/,'').replace(/^GeForce\s+/,'');
  $('#gst').innerHTML=c.ok?`<span class="ok"><i></i>ComfyUI ${esc(c.ver||'')}</span>${gpu?`<span title="${esc(c.gpu)}">🎮 ${esc(gpu)}</span>`:''}${c.vram&&c.vram[1]?`<span>VRAM 剩 ${fmtB(c.vram[0])}</span>`:''}`:`<span class="bad"><i></i>連不到 ComfyUI</span>`;
  $('#gerr').innerHTML=(c.ok?'':`<div class="mu" style="color:var(--orange)">電腦上的 ComfyUI 要開著；工作會先排隊，ComfyUI 一開就自動接著跑</div>`)+(j.paused?'<div class="row" style="gap:10px;align-items:center;flex-wrap:wrap"><span style="color:var(--orange)">⏸ 生圖被暫停了'+(j.pby?'<br><small>'+esc(j.pby)+'</small>':'')+'</span><button class="pill acc" id="gresume">▶ 繼續</button></div>':'');
  $('#gerr').onclick=async e=>{const b=e.target.closest('#gresume');if(!b)return;b.disabled=true;const r=await api('/api/bgctl',{a:'resume',k:'gen'}).catch(()=>null);toast(r&&r.ok?'▶ 繼續了，排隊的會接著做':((r&&r.message)||'失敗，再按一次'),3500);gJobs()};   // V0.4.91 不用繞去「背景」
  const act=GJ.filter(x=>x.state==='run'||x.state==='wait').sort((a,b)=>(a.state!=='run')-(b.state!=='run')||(a.qpos||0)-(b.qpos||0));   // 正在跑的放最上面，排隊照順序                // 這一頁只放製作中的；做好的到「歷史紀錄」
  const was=GACT;GACT=new Set(act.map(x=>x.id));if(was){const fin=GJ.filter(x=>was.has(x.id)&&!GACT.has(x.id));
    const ok=fin.filter(x=>x.state==='done').length,bad=fin.filter(x=>x.state==='fail').length;if(ok||bad){toast((ok?`✔ 做好 ${ok} 個`:'')+(bad?` ✖ ${bad} 張失敗`:'')+' → 在「歷史紀錄」',4500);gNotify(ok,bad,!act.length)}}
  LS.set('gpend',act.length>0);{const ca=$('#gcanall');if(ca){ca.style.display=GQS.n>0?'':'none';ca.textContent=`⏹ 全部取消（${GQS.p==null?GQS.n:GQS.p||GQS.n}）`;ca.onclick=()=>gCancelMany(0)}}const ge=$('#geta');if(ge){const e=gEta(act);ge.textContent=e||'做好的在「歷史紀錄」'}
  const nd=GJ.filter(x=>x.state==='done').length;
  const hb=[],seenW=new Set();for(const x of act){const bk=x.batch||x.id;if(x.state==='wait'&&seenW.has(bk)&&!GEXP.has(bk))continue;if(x.state==='wait'){seenW.add(bk);const m=((GQS.bp||GQS.b)[String(bk)]||0)-(x.up?0:1);hb.push(gCard(x));if(m>0&&!GEXP.has(bk))hb.push(`<div class="gfin gfold" data-gexp="${bk}" style="cursor:pointer;margin-top:-4px"><div class="h"><b style="flex:1 1 auto">📚 同一批還有 ${m} 張在排隊</b><span class="mu">點一下展開</span><button class="pill er" data-g="cancelb" data-id="${bk}">⏹ 取消這一批</button></div></div>`);continue}hb.push(gCard(x))}   // V0.3.61 批量的排隊卡片收成一張
  const h=hb.join('')||`<div class="empty2"><b>☕ 現在沒有在做的</b><span>選照片、打提示詞，按「開始」${nd?` · 最近做好 ${nd} 張在「歷史紀錄」`:''}</span></div>`;if(h!==GLAST){GLAST=h;$('#gj').innerHTML=h}
  // 剛做好的（最近 1 小時）：直接在這裡看，不用切到歷史紀錄
  const now=Date.now()/1000+GOFF,D=GJ.filter(x=>x.state==='done'&&x.outs&&x.outs.length&&now-(x.t1||x.t)<3600&&!x.cmp),DN=D.length;D.splice(12);
  const dh=D.length?`<div class="gdh"><b>✨ 剛做好</b><span class="mu" style="flex:1 1 auto">最近 1 小時 ${DN} 個 · 點圖放大（左右換）</span><button class="pill" data-g="gohist">📚 看全部</button></div><div class="gds">${D.map(x=>x.outs.slice(0,1).map(o=>ISV(o)?`<span class="gdi"><video src="${IMGU(o)}#t=0.5" muted playsinline preload="metadata" controls></video><button class="gdv" data-g="vnext" data-id="${x.id}" data-v="${esc(o)}">⏭ 接下一段</button></span>`:`<span class="gdi"><img src="${IMGT(o)}" data-big="${esc(o)}" data-id="${x.id}" data-i="0" loading="lazy">${(BIG.find(b=>b[0]===x.wf)||[])[1]?`<i>${BIG.find(b=>b[0]===x.wf)[1]}</i>`:''}${x.mask?'<i class="m">🖌</i>':''}${x.vote?`<i class="v">★${x.vote}</i>`:''}${x.outs.length>1?`<i class="n">+${x.outs.length-1}</i>`:''}</span>`).join('')).join('')}</div>`:'';
  const gd=$('#gdone');if(gd&&gd.dataset.h!==dh){gd.dataset.h=dh;gd.innerHTML=dh}}
// V0.1.82 做好通知＋全部做完的時間：手機震一下＋叮一聲（設定可關）；切到別的 App 時分頁標題會變「✅ 做好了」，回來看到就恢復
const TITLE0=document.title;let GAUD=null;
function gBeep(){if(!LS.get('nt_snd',true))return;try{GAUD=GAUD||new (window.AudioContext||window.webkitAudioContext)();const t=GAUD.currentTime;[880,1320].forEach((f,i)=>{const o=GAUD.createOscillator(),g=GAUD.createGain();o.frequency.value=f;o.connect(g);g.connect(GAUD.destination);g.gain.setValueAtTime(.0001,t+i*.16);g.gain.exponentialRampToValueAtTime(.25,t+i*.16+.02);g.gain.exponentialRampToValueAtTime(.0001,t+i*.16+.28);o.start(t+i*.16);o.stop(t+i*.16+.3)})}catch(e){}}
function gNotify(ok,bad,all){if(LS.get('nt_vib',true)&&navigator.vibrate)try{navigator.vibrate(bad&&!ok?[80,60,80,60,80]:[120,80,120])}catch(e){}
  if(all||document.hidden)gBeep();if(document.hidden)document.title=(ok?`✅ 做好 ${ok} 張`:`✖ ${bad} 張失敗`)+' · '+TITLE0}
document.addEventListener('pointerdown',()=>{if(!GAUD&&LS.get('nt_snd',true))try{GAUD=new (window.AudioContext||window.webkitAudioContext)()}catch(e){}},{once:true});   // 手機要先點過一下才能出聲
document.addEventListener('visibilitychange',()=>{if(!document.hidden)document.title=TITLE0});
// 分頁在背景：一般更新會停（省電），這裡每 15 秒輕輕問一次「做完了沒」，做完就改標題
let GBGW=null;setInterval(async()=>{if(!document.hidden||!LS.get('gpend',false)||!TOK)return;try{const j=await api('/api/gen');if(!j.ok)return;const A=new Set((j.jobs||[]).filter(x=>x.state==='run'||x.state==='wait').map(x=>x.id));
  if(GBGW){const fin=(j.jobs||[]).filter(x=>GBGW.has(x.id)&&!A.has(x.id));const ok=fin.filter(x=>x.state==='done').length,bad=fin.filter(x=>x.state==='fail').length;if(ok||bad)gNotify(ok,bad,!A.size)}GBGW=A;if(!A.size)LS.set('gpend',false)}catch(e){}},15000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)GBGW=null});
function gCntT(act){const r=act.filter(x=>x.state==='run'),p=(GQS.p||0)+r.filter(x=>!x.up).length,u=(GQS.u||0)+r.filter(x=>x.up).length;return GQS.p==null?act.length+' 張':`${p} 張`+(u?`（另外 ${u} 張在等放大到 4K）`:'')}   // V0.5.01 照照片算
function gEta(act){if(!act.length)return '';const now=SNOW();let s=0;act.forEach(x=>{const e=(x.est&&x.est.sec)||GSPD[x.wf]||(/H3|影片/.test(x.wf)?300:60);s+=x.state==='run'&&x.t_start?Math.max(3,e-(now-x.t_start)):e});if(GQS.sec)s=GQS.sec;
  const d=new Date(Date.now()+s*1000);return `${gCntT(act)} · 約 ${s<90?Math.round(s)+' 秒':Math.round(s/60)+' 分'}後全部做完（${d.toLocaleTimeString('zh-TW',{hour:'2-digit',minute:'2-digit',hour12:false})}）`}
// V0.5.02 使用者比過：兩張圖合併的預設換成 Qwen 2.1。每支手機／平板只幫你換一次，之後你自己選哪套就記哪套
function gDef21(){const N='兩張圖合併（Qwen 2.1 省顯存）',O='兩張圖合併（INT8 快）';if(LS.get('mdef21',false)||!GWFS.some(w=>w.name===N))return;LS.set('mdef21',true);LS.set('gall_m',false);if([O,''].includes(LS.get('gmode_wf:merge','')))LS.set('gmode_wf:merge',N);if(LS.get('gwf','')===O)LS.set('gwf',N)}
// ================= V0.5.06 📤 輸出工作流、⭐ 我的最愛（自己匯入、自己管）
// 輸出：把現在選的（或歷史那一筆）整套設定交給 3060 打包成 ZIP，存在 3060 的 Document，再自己下載
async function xpItems(){const w=gWf();if(!w.name)return null;const sv=n=>LS.get('gpar:'+n,{}),I=[];
  if(mxShow()&&mxOn().length){const W2=mxWf2(),W3=mxWf3();if(!W2)return null;let ex=pkJoin($('#gp').value.trim());if(mxAuto(ex))ex='';const P=mxPlan(MX,ex,!!W3,!!LS.get('gmx_split',false));if(P.length)P[P.length-1].prompt=moodQ(P[P.length-1].prompt);const wf=ps=>ps.refs.length>1?W3:W2;
    for(let i=0;i<P.length;i++){const n=wf(P[i]);I.push({wf:n,prompt:P[i].prompt,params:Object.assign({},sv(n),mxQual(),await mxClean(n,sv(n)))})}}
  else{const MPO=mpOn()&&MX.mpose.img?MX.mpose:null,two=!MPO&&angOn()&&w.name==='兩張圖合併（Qwen 2.1 省顯存）'&&GWFS.some(x=>x.name===MPW&&!x.err),ang=angOn(),n=MPO||two?MPW:w.name;
    let q=(/H3|minimax/i.test(w.name)?null:gFinal()[0])||pkJoin($('#gp').value.trim());const H2=hairOn()&&hairTwo()&&hairCan(q);if(!H2)q=hairQ(q);if(ang)q=angPrompt(q||'讓圖1的人穿上圖2的衣服，款式、顏色、圖案和材質都跟圖2一樣，自然合身；圖1人物的臉、五官、髮型、身材、姿勢和背景完全不變',two);if(MPO)q=mpPrompt(q,MPO);if(/^兩張圖合併/.test(w.name))q=facePrompt(q,(GSI[1]||[]).some(isCov));if(!H2)q=moodQ(q);
    if(LS.get('gkeep',false)&&w.need_img&&!/H3|minimax/i.test(w.name)&&!/保持.{0,6}臉/.test(q))q+=hairOn()&&!H2?hairFree(GKEEP):GKEEP;if(LS.get('vmusic',false)&&/H3/.test(w.name)&&(w.cr||{}).simple)q+=' #music';
    I.push({wf:n,prompt:q,neg:($('#gn')||{}).value||'',params:sv(n===MPW?'兩張圖合併（Qwen 2.1 省顯存）':n)});if(H2){const n2=n===MPW?'兩張圖合併（Qwen 2.1 省顯存）':n;I.push({wf:n2,prompt:moodQ(facePrompt(hairStep(),(GSI[1]||[]).some(isCov))),params:sv(n2)})}}
  if(gUpVal())I.push({up:true});return I}
function kitBox(h,w){const old=$('#pkOv');if(old)old.remove();const o=document.createElement('div');o.id='pkOv';o.className='shp';o.innerHTML=`<div class="shpi" style="width:min(${w||460}px,100%)">${h}</div>`;document.body.appendChild(o);o.addEventListener('click',e=>{if(e.target===o||e.target.closest('[data-kx]'))o.remove()});return o}
async function xpOpen(job){let I=null;if(!job){try{I=await xpItems()}catch(e){}if(!I)return toast('先選一個工作流',3000)}
  const nm=job?`歷史 #${job} 那一次的設定`:I.filter(x=>x.wf).map(x=>x.wf).join(' → ')+(I.some(x=>x.up)?' → 放大到 4K':'');
  const o=kitBox(`<b style="font-size:17px">📤 輸出工作流</b><div>${esc(nm)}</div><div class="mu">你選的畫質、步數、LoRA 都會先設定好。<b>不會放你的照片</b>。會附「要哪些模型」的清單和下載檔。</div><label class="row" style="gap:8px"><input type="checkbox" id="xpT" ${LS.get('xptext',true)?'checked':''}> 提示詞也一起給</label><button class="btn" id="xpG">📤 打包，存到 3060 的 Document</button><div class="row" style="gap:8px"><button class="pill" id="xpD">📁 看以前輸出的</button><button class="pill" data-kx="1">取消</button></div>`);
  $('#xpD').onclick=()=>docOpen();$('#xpG').onclick=async()=>{const t=$('#xpT').checked;LS.set('xptext',t);$('#xpG').disabled=true;$('#xpG').textContent='打包中…';const r=await api('/api/wf_export',job?{job,text:t}:{items:I,text:t}).catch(()=>({message:'連不到電腦'}));
    if(!r.ok){toast('✖ '+(r.message||'沒成功'),7000);$('#xpG').disabled=false;$('#xpG').textContent='📤 再試一次';return}docOpen(r.name,r.notes)}}
const docUrl=n=>U('/api/docget',{name:n});
async function docOpen(hi,notes){const j=await api('/api/document').catch(()=>null);if(!j||!j.ok)return toast((j&&j.message)||'連不到電腦',3000);const L=j.items||[];
  const o=kitBox(`<div class="row" style="align-items:center"><b style="flex:1;font-size:17px">📁 Document（輸出過的工作流）</b><button class="pill" data-kx="1">✕</button></div>${hi?`<div style="color:#45d483">✔ 存好了，按「⬇ 下載」存到手機，再用 LINE 的「檔案」傳</div>`:''}${(notes||[]).map(x=>`<div class="ubad" style="font-size:12.5px">${esc(x)}</div>`).join('')}<div class="mu" style="font-size:12px">放在 3060 的 ${esc(j.dir)}，不會自動刪</div>${L.map(x=>`<div class="docr ${x.name===hi?'on':''}"><b>${esc(x.name.replace(/\.zip$/i,''))}</b><small class="mu">${new Date(x.t*1000).toLocaleString('zh-TW',{dateStyle:'medium',timeStyle:'short'})} · ${fmtB(x.size)}</small><div class="row" style="gap:6px"><a class="pill acc" href="${docUrl(x.name)}" download="${esc(x.name)}">⬇ 下載</a><button class="pill" data-dl="${esc(x.name)}">👁 看內容</button><button class="pill" data-di="${esc(x.name)}">⭐ 放進我的最愛</button></div></div>`).join('')||'<div class="mu">還沒有輸出過。</div>'}`,560);
  o.addEventListener('click',async e=>{const a=e.target.closest('[data-dl]'),b=e.target.closest('[data-di]');if(a){const r=await api(U('/api/document',{look:a.dataset.dl}));if(!r.ok)return toast(r.message||'',4000);kitBox(`<b>${esc(a.dataset.dl)}</b><div class="mu">${r.files.map(esc).join('<br>')}</div><pre style="white-space:pre-wrap;font-size:12.5px;max-height:50vh;overflow:auto">${esc(r.text)}</pre><button class="btn" id="dlB">‹ 回清單</button>`,560);$('#dlB').onclick=()=>docOpen()}
    if(b){const r=await api('/api/wf_pack',{doc:b.dataset.di});r.ok?favPick([r]):toast(r.message||'',4000)}})}
// ⭐ 我的最愛／Claude 研發／Grok 研發。gfav 舊鍵還在：true＝我的最愛；gside 才分 Claude／Grok
const wfSide=()=>{const s=LS.get('gside','');if(s==='claude'||s==='grok'||s==='fav')return s;return LS.get('gfav',false)?'fav':'claude'};
const favOn=()=>wfSide()==='fav';
const grokOn=()=>wfSide()==='grok';
function favTabs(){const b=$('#gfavb'),v=$('#genv');if(!b||!v)return;const L=GWFS.filter(w=>w.fav),G=GWFS.filter(w=>w.grok),side=wfSide();v.classList.toggle('favm',side==='fav');b.innerHTML=`<button class="gkb ${side==='claude'?'on':''}" data-fv="0"><span>🤝</span><b>Claude 研發</b></button><button class="gkb ${side==='grok'?'on':''}" data-fv="g"><span>🧪</span><b>Grok 研發${G.length?` ${G.length}`:''}</b></button><button class="gkb ${side==='fav'?'on':''}" data-fv="1"><span>⭐</span><b>我的最愛${L.length?` ${L.length}`:''}</b></button>`;
  b.onclick=e=>{const x=e.target.closest('[data-fv]');if(!x)return;sideSet(x.dataset.fv==='1'?'fav':x.dataset.fv==='g'?'grok':'claude')};favPaint()}
function sideSet(side,quiet){if(side===wfSide()&&!quiet)return;const cur=gWf().name,prev=wfSide();if(cur)LS.set('gwf_side:'+prev,cur);LS.set('gside',side);LS.set('gfav',side==='fav');const L=GWFS.filter(w=>!w.err&&(side==='fav'?w.fav:side==='grok'?w.grok:!w.fav&&!w.grok)),last=LS.get('gwf_side:'+side,'')||LS.get('gwf_side:'+(side==='fav'?1:0),''),n=(L.find(w=>w.name===last)||L.find(w=>w.name==='兩張圖合併（Qwen 2.1 省顯存）')||L[0]||{}).name;if(n&&$('#gw')){$('#gw').value=n;gWfInfo()}favTabs();gKindPaint()}
function favSet(on){sideSet(on?'fav':'claude')}
let FVQ='',FVC='';
function favPaint(){const p=$('#gfavp');if(!p)return;if(grokOn()){const L=GWFS.filter(w=>w.grok),cur=($('#gw')||{}).value;p.innerHTML=`<section class="gcard"><div class="row" style="gap:6px;flex-wrap:wrap"><button class="btn" id="grkI" style="width:auto;padding:0 16px;height:40px">📥 從手機匯入</button><button class="btn" id="grkP" style="width:auto;padding:0 16px;height:40px">🖥 從 3060 匯入</button></div><div class="favl">${L.map(w=>`<div class="fvrow ${w.name===cur?'on':''}" data-gn="${esc(w.name)}"><span>${w.err?'✖':gIsVid(w)?'🎬':w.need_img?'🎨':'✏'}</span><div><b>${esc(w.name)}</b><small class="mu">${w.err?'讀不懂：'+esc(w.err):(w.need_img?`要 ${w.n_img||1} 張`:'不用照片')}</small></div><button class="pill" data-gm="${esc(w.name)}">⋯</button></div>`).join('')||'<div class="mu" style="padding:14px 0;line-height:1.7">這裡是 Grok 研發的工作流，跟 Claude 研發、我的最愛分開。選「👗 影片換衣服（照衣服圖）」：第一格放影片、第二格放衣服圖，按開始。也可以按「📥 從手機匯入」或「🖥 從 3060 匯入」。</div>'}</div></section><input type="file" id="grkF" multiple style="display:none">`;
  $('#grkI').onclick=()=>$('#grkF').click();$('#grkP').onclick=()=>pcPick(pcGrok);$('#grkF').onchange=e=>{const F=[...e.target.files];e.target.value='';grokUp(F)};
  p.onclick=e=>{const m=e.target.closest('[data-gm]');if(m)return grokMenu(m.dataset.gm);const x=e.target.closest('[data-gn]');if(x){$('#gw').value=x.dataset.gn;gWfInfo();favPaint();toast('用這個：'+x.dataset.gn,1500)}};return}
  if(!favOn()){p.innerHTML='';return}const L=GWFS.filter(w=>w.fav),C=[...new Set(L.map(w=>w.cat||'').filter(Boolean))].sort(),st=LS.get('favst',{}),cur=($('#gw')||{}).value,q=FVQ.toLowerCase();if(FVC&&!C.includes(FVC))FVC='';
  const V=L.filter(w=>(!FVC||w.cat===FVC)&&(!q||w.name.toLowerCase().includes(q))).sort((a,b)=>LS.get('favsort','new')==='name'?a.name.localeCompare(b.name,'zh-Hant',{numeric:true}):(b.ft||0)-(a.ft||0));
  p.innerHTML=`<section class="gcard"><div class="row" style="gap:6px;flex-wrap:wrap"><button class="btn" id="favI" style="width:auto;padding:0 16px;height:40px">📥 從手機匯入</button><button class="btn" id="favP" style="width:auto;padding:0 16px;height:40px">🖥 從 3060 匯入</button>${L.length?'<button class="pill" id="favK">🔍 全部檢查能不能跑</button>':''}<button class="pill" id="favD">📁 Document</button></div>
   ${L.length?`<div class="row" style="gap:6px;margin-top:8px"><input id="favQ" class="gsel" style="flex:1;min-width:0" placeholder="🔎 找名字" value="${esc(FVQ)}"><select id="favO" class="gsel" style="width:auto"><option value="new">新的在前</option><option value="name" ${LS.get('favsort','new')==='name'?'selected':''}>照名字</option></select></div>${C.length?`<div class="row" style="gap:5px;flex-wrap:wrap;margin-top:6px">${['',...C].map(c=>`<button class="gpc ${c===FVC?'on':''}" data-fc="${esc(c)}">${esc(c||'全部')}</button>`).join('')}</div>`:''}`:''}
   <div class="favl">${V.map(w=>`<div class="fvrow ${w.name===cur?'on':''}" data-fn="${esc(w.name)}"><span>${w.err?'✖':gIsVid(w)?'🎬':w.need_img?'🎨':'✏'}</span><div><b>${esc(w.name)}</b><small class="mu">${w.err?'讀不懂：'+esc(w.err):`${w.cat?esc(w.cat)+' · ':''}${w.need_img?`要 ${w.n_img||1} 張`:'不用照片'}${st[w.name]?' · '+esc(st[w.name]):''}`}</small></div><button class="pill" data-fm="${esc(w.name)}">⋯</button></div>`).join('')||`<div class="mu" style="padding:14px 0;line-height:1.7">${L.length?'找不到這個名字':'這裡放你自己收集的工作流，跟我們一起做的分開。按「📥 從手機匯入」選 ZIP（不用先解壓縮）、JSON，或 ComfyUI 存的原圖；已經在 3060 上的按「🖥 從 3060 匯入」。更新 App 不會動到這裡。'}</div>`}</div></section><input type="file" id="favF" multiple style="display:none">`;
  $('#favI').onclick=()=>$('#favF').click();$('#favP').onclick=()=>pcPick(pcFav);$('#favF').onchange=e=>{const F=[...e.target.files];e.target.value='';favUp(F)};$('#favD').onclick=()=>docOpen();if($('#favK'))$('#favK').onclick=favCheck;

  if($('#favQ'))$('#favQ').oninput=e=>{FVQ=e.target.value;favPaint();const x=$('#favQ');x.focus();x.setSelectionRange(x.value.length,x.value.length)};if($('#favO'))$('#favO').onchange=e=>{LS.set('favsort',e.target.value);favPaint()};
  p.onclick=e=>{const m=e.target.closest('[data-fm]');if(m)return favMenu(m.dataset.fm);const c=e.target.closest('[data-fc]');if(c){FVC=c.dataset.fc;return favPaint()}const x=e.target.closest('[data-fn]');if(x){$('#gw').value=x.dataset.fn;gWfInfo();favPaint();toast('用這個：'+x.dataset.fn,1500)}}}
async function favReload(name){const j=await api('/api/gen?full=1').catch(()=>null);if(!j||!j.ok)return;GWFS=(j.wfs||[]).filter(w=>!w.hide);gwFill(name||($('#gw')||{}).value);if(GWFS.length)gWfInfo();favTabs()}
async function grokUp(F){const R=[];for(const f of F){toast(`讀 ${f.name}…`,60000);const r=await api(U('/api/wf_pack',{name:f.name}),await f.arrayBuffer(),true).catch(()=>({message:'傳不上去'}));if(r.ok)R.push(r);else toast(`✖ ${f.name}：${r.message||''}`,6000)}if(R.length)grokPick(R)}
async function pcGrok(L){const R=[];for(const x of L){toast(`讀 ${x.name}…`,60000);const r=await api('/api/wf_pack',{pc:x.id}).catch(()=>({message:'連不到電腦'}));if(r.ok)R.push(r);else toast(`✖ ${x.name}：${r.message||''}`,6000)}if(R.length){toast('',1);grokPick(R)}}
function grokPick(R){const A=R.flatMap((r,k)=>r.items.map(x=>Object.assign({k},x))),ok=A.filter(x=>!x.err);
  const o=kitBox(`<b style="font-size:17px">📥 找到 ${ok.length} 個工作流</b><span class="mu">勾要的，放進「Grok 研發」。同名的會自己加 (2)，不會蓋掉原本的。</span><div class="row" style="gap:6px"><button class="pill" data-fa="1">全選</button><button class="pill" data-fa="0">全不選</button></div>
   <div style="max-height:46vh;overflow:auto">${A.map((x,i)=>x.err?`<div class="mu" style="padding:6px 0">✖ ${esc(x.name)}：${esc(x.err)}</div>`:`<label class="row" style="gap:8px;padding:6px 0;align-items:flex-start"><input type="checkbox" data-fi="${i}" ${x.same?'':'checked'}><span style="overflow-wrap:anywhere">${esc(x.name)}<br><small class="mu">${x.nodes} 個節點${x.same?' · 已經有一模一樣的':x.exists?' · 同名，會加 (2)':''}</small></span></label>`).join('')}</div>
   <button class="btn" id="gkG">放進 Grok 研發</button><button class="pill" data-kx="1">取消</button>`,520);
  o.addEventListener('click',e=>{const b=e.target.closest('[data-fa]');if(b)$$('[data-fi]',o).forEach(x=>x.checked=b.dataset.fa==='1')});
  $('#gkG').onclick=async()=>{const S=$$('[data-fi]',o).filter(x=>x.checked).map(x=>A[+x.dataset.fi]);if(!S.length)return toast('沒有勾',2000);$('#gkG').disabled=true;toast('放進去…',60000);let N=[],bad='';
    for(let k=0;k<R.length;k++){const P=S.filter(x=>x.k===k).map(x=>x.i);if(!P.length)continue;const r=await api('/api/wf_grok',{a:'add',id:R[k].id,pick:P}).catch(()=>({message:'連不到電腦'}));if(r.ok)N=N.concat(r.names);else bad=r.message}
    o.remove();toast(bad?'✖ '+bad:`放進去 ${N.length} 個`,4000);LS.set('gside','grok');LS.set('gfav',false);if(CUR==='gen')favReload(N[0]);else{if(N[0])LS.set('gwf',N[0]);CUR='gen';LS.set('tab','gen');tabs();show()}}}
function grokMenu(n){const o=kitBox(`<b style="overflow-wrap:anywhere">${esc(n)}</b><button class="btn" data-m="use">✔ 用這個</button><button class="pill" data-m="ren">✎ 改名</button><button class="pill er" data-m="del">🗑 拿掉</button><button class="pill" data-kx="1">取消</button>`);
  o.addEventListener('click',async e=>{const b=e.target.closest('[data-m]');if(!b)return;const a=b.dataset.m;o.remove();let r;if(a==='use'){$('#gw').value=n;gWfInfo();return favPaint()}
    if(a==='ren'){const x=prompt('改成什麼名字？',n);if(!x||!x.trim()||x.trim()===n)return;r=await api('/api/wf_grok',{a:'ren',wf:n,name:x.trim()})}
    if(a==='del'){if(!confirm(`拿掉「${n}」？（搬到 3060 的 Data\\workflows\\_old，找得回來）`))return;r=await api('/api/wf_grok',{a:'del',wf:n})}
    toast((r&&r.message)||'',3000);if(r&&r.ok)favReload(r.name)})}
async function favUp(F){const R=[];for(const f of F){toast(`讀 ${f.name}…`,60000);const r=await api(U('/api/wf_pack',{name:f.name}),await f.arrayBuffer(),true).catch(()=>({message:'傳不上去'}));if(r.ok)R.push(r);else toast(`✖ ${f.name}：${r.message||''}`,6000)}if(R.length)favPick(R)}
/* V0.5.09 🖥 選 3060 電腦上的工作流。one＝點一個就用；不然可以勾好幾個 */
async function pcFav(L){const R=[];for(const x of L){toast(`讀 ${x.name}…`,60000);const r=await api('/api/wf_pack',{pc:x.id}).catch(()=>({message:'連不到電腦'}));if(r.ok)R.push(r);else toast(`✖ ${x.name}：${r.message||''}`,6000)}if(R.length){toast('',1);favPick(R)}}
async function pcPick(cb,one){const o=kitBox(`<div class="row" style="align-items:center"><b style="flex:1;font-size:17px">🖥 3060 電腦上的工作流</b><button class="pill" data-kx="1">✕</button></div><div id="pcB" class="mu">找一下…</div>`,560),B=$('#pcB'),N={comfy:'ComfyUI 存的',dl:'下載',desk:'桌面',my:'我的資料夾'};let r,src='',q='';const SEL=new Set();
  const load=async()=>{B.textContent='找一下…';r=await api('/api/pc_wf').catch(()=>null);if(!B.isConnected)return;if(!r||!r.ok){B.textContent=(r&&r.message)||'連不到電腦';return}SEL.clear();if(src&&!r.items.some(x=>x.src===src))src='';
    B.innerHTML=`<div class="row" style="gap:5px;flex-wrap:wrap" id="pcS"></div><input id="pcQ" class="gsel" style="width:100%;margin-top:8px" placeholder="🔎 找名字" value="${esc(q)}">${r.note.map(x=>`<div style="color:var(--orange);font-size:12.5px;margin-top:6px">${esc(x)}</div>`).join('')}<div id="pcL" style="max-height:44vh;overflow:auto;margin-top:6px"></div>${one?'':'<button class="btn" id="pcG" style="margin-top:8px"></button>'}
     <details style="margin-top:8px;font-size:12.5px"><summary>找不到？多看一個資料夾</summary><div class="row" style="gap:6px;margin-top:6px"><input id="pcD" class="gsel" style="flex:1;min-width:0" placeholder="3060 上的資料夾位置，例如 D:\\工作流" value="${esc(r.dir)}"><button class="pill" id="pcDG">儲存</button></div>只看「下載」「桌面」和這個資料夾，只列 ComfyUI 的工作流。</details>`;
    $('#pcQ').oninput=e=>{q=e.target.value;list()};$('#pcDG').onclick=async()=>{const x=await api('/api/pc_wf',{dir:$('#pcD').value}).catch(()=>({message:'連不到電腦'}));toast(x.message||'失敗',4000);if(x.ok)load()};if(!one)$('#pcG').onclick=()=>{const L=r.items.filter(x=>SEL.has(x.id));if(L.length){o.remove();cb(L)}};list()};
  const list=()=>{const K=Object.keys(N).filter(k=>r.items.some(x=>x.src===k)),V=r.items.filter(x=>(!src||x.src===src)&&(!q||(x.sub+'/'+x.name).toLowerCase().includes(q.toLowerCase())));
    $('#pcS').innerHTML=['',...K].map(k=>`<button class="gpc ${k===src?'on':''}" data-ps="${k}">${k?N[k]:'全部'} ${k?r.items.filter(x=>x.src===k).length:r.items.length}</button>`).join('');
    $('#pcL').innerHTML=V.slice(0,200).map(x=>`<label class="row" data-pi="${x.id}" style="gap:8px;padding:8px 0;align-items:flex-start;flex-wrap:nowrap;border-top:1px solid rgba(127,127,127,.18);cursor:pointer">${one?'':`<input type="checkbox" data-pc="${x.id}" ${SEL.has(x.id)?'checked':''}>`}<span style="min-width:0;overflow-wrap:anywhere"><b>${/\.zip$/i.test(x.name)?'🗜':'📄'} ${esc(x.name)}</b><br><small>${N[x.src]}${x.sub?'／'+esc(x.sub):''}${x.t?' · '+new Date(x.t*1000).toLocaleString('zh-TW',{dateStyle:'medium',timeStyle:'short'}):''}</small></span></label>`).join('')||'<div style="padding:14px 0">沒有找到工作流</div>';if(V.length>200)$('#pcL').insertAdjacentHTML('beforeend','<div style="padding:8px 0">還有更多，打名字找</div>');cnt()};
  const cnt=()=>{const b=$('#pcG');if(b){b.textContent=SEL.size?`✔ 用勾的 ${SEL.size} 個`:'先勾要的';b.disabled=!SEL.size}};
  B.addEventListener('change',e=>{const c=e.target.closest('[data-pc]');if(c){c.checked?SEL.add(c.dataset.pc):SEL.delete(c.dataset.pc);cnt()}});
  B.addEventListener('click',e=>{const s=e.target.closest('[data-ps]'),p=one&&e.target.closest('[data-pi]');if(s){src=s.dataset.ps;return list()}if(p){const x=r.items.find(y=>y.id===p.dataset.pi);o.remove();cb([x])}});load()}
function favPick(R){const A=R.flatMap((r,k)=>r.items.map(x=>Object.assign({k},x))),ok=A.filter(x=>!x.err),C=[...new Set(GWFS.filter(w=>w.fav&&w.cat).map(w=>w.cat))];
  const o=kitBox(`<b style="font-size:17px">📥 找到 ${ok.length} 個工作流</b><span class="mu">勾要的，放進「我的最愛」。同名的會自己加 (2)，不會蓋掉原本的。模型不會自動下載。</span><div class="row" style="gap:6px"><button class="pill" data-fa="1">全選</button><button class="pill" data-fa="0">全不選</button></div>
   <div style="max-height:46vh;overflow:auto">${A.map((x,i)=>x.err?`<div class="mu" style="padding:6px 0">✖ ${esc(x.name)}：${esc(x.err)}</div>`:`<label class="row" style="gap:8px;padding:6px 0;align-items:flex-start"><input type="checkbox" data-fi="${i}" ${x.same?'':'checked'}><span style="overflow-wrap:anywhere">${esc(x.name)}<br><small class="mu">${x.nodes} 個節點${x.same?' · 已經有一模一樣的':x.exists?' · 同名，會加 (2)':''}</small></span></label>`).join('')}</div>
   <input id="fvCat" class="gsel" list="fvCL" placeholder="分類（可以不填，例如：朋友給的）" value=""><datalist id="fvCL">${C.map(c=>`<option value="${esc(c)}">`).join('')}</datalist><button class="btn" id="fvG">⭐ 加進我的最愛</button><button class="pill" data-kx="1">取消</button>`,520);
  o.addEventListener('click',e=>{const b=e.target.closest('[data-fa]');if(b)$$('[data-fi]',o).forEach(x=>x.checked=b.dataset.fa==='1')});
  $('#fvG').onclick=async()=>{const S=$$('[data-fi]',o).filter(x=>x.checked).map(x=>A[+x.dataset.fi]);if(!S.length)return toast('沒有勾',2000);const cat=$('#fvCat').value.trim();$('#fvG').disabled=true;toast('放進去…',60000);let N=[],bad='';
    for(let k=0;k<R.length;k++){const P=S.filter(x=>x.k===k).map(x=>x.i);if(!P.length)continue;const r=await api('/api/wf_fav',{a:'add',id:R[k].id,pick:P,cat}).catch(()=>({message:'連不到電腦'}));if(r.ok)N=N.concat(r.names);else bad=r.message}
    o.remove();toast(bad?'✖ '+bad:`⭐ 放進去 ${N.length} 個`,4000);if(N.length&&N.length<=3)m4Ask(N);LS.set('gfav',true);if(CUR==='gen')favReload(N[0]);else{if(N[0])LS.set('gwf',N[0]);CUR='gen';LS.set('tab','gen');tabs();show()}}}
async function m4Ask(N){const h=await api('/api/helpers').catch(()=>null);if(!h||!(h.helpers||[]).length)return;const o=kitBox(`<b style="font-size:17px">要讓 4080 準備好模型嗎？</b><span class="mu">4080 會跟 3060 拿它缺的，拿完會跟你說。</span><button class="btn" data-m4="1">⬇ 現在去拿${N.length>1?`（${N.length} 個流程）`:''}</button><button class="pill" data-kx="1">先不用</button>`);
  o.addEventListener('click',async e=>{if(!e.target.closest('[data-m4]'))return;o.remove();for(const n of N)await m4Get(n)})}
const favTxt=r=>{if(!r||!r.ok)return '✖ '+((r&&r.message)||'檢查不了');const M=r.mach||r.machines||r.m||[],T=M.map(m=>{const n=m.name==='這台'?'3060':m.name;return !m.on?`${n} 沒開`:m.err?`${n} 檢查不了`:!m.nodes.length&&!m.miss.length?`✔ ${n} 可以跑`:`${n} 缺${m.nodes.length?` ${m.nodes.length} 個節點`:''}${m.miss.length?` ${m.miss.length} 個模型`:''}`});return T.join('；')};
async function favCheck(){const L=GWFS.filter(w=>w.fav&&!w.err),st=LS.get('favst',{});for(let i=0;i<L.length;i++){toast(`檢查 ${i+1}／${L.length}…`,60000);st[L[i].name]=favTxt(await api('/api/wf_lab',{wf:L[i].name}).catch(()=>null));LS.set('favst',st)}toast('✔ 檢查完了',2000);favPaint()}
function favMenu(n){const w=GWFS.find(x=>x.name===n)||{},o=kitBox(`<b style="overflow-wrap:anywhere">${esc(n)}</b><button class="btn" data-m="use">✔ 用這個</button><button class="pill" data-m="chk">🔍 檢查能不能跑（缺什麼）</button><button class="pill" data-m="m4">⬇ 讓 4080 跟 3060 拿模型</button><button class="pill" data-m="wg">🗺 看流程圖和模型</button><button class="pill" data-m="ren">✎ 改名</button><button class="pill" data-m="cat">📂 分類${w.cat?'：'+esc(w.cat):''}</button><button class="pill" data-m="off">🤝 移到「Claude 研發」</button><button class="pill er" data-m="del">🗑 拿掉</button><button class="pill" data-kx="1">取消</button>`);
  o.addEventListener('click',async e=>{const b=e.target.closest('[data-m]');if(!b)return;const a=b.dataset.m;o.remove();let r;if(a==='use'){$('#gw').value=n;gWfInfo();return favPaint()}if(a==='wg')return wgOpen(n);if(a==='m4')return m4Get(n);
    if(a==='chk'){toast('檢查中…',60000);const j=await api('/api/wf_lab',{wf:n}).catch(()=>null),st=LS.get('favst',{});st[n]=favTxt(j);LS.set('favst',st);favPaint();toast('',1);const M=(j&&(j.mach||j.machines||j.m))||[];kitBox(`<b>${esc(n)}</b>${M.map(m=>`<div><b>${m.name==='這台'?'3060':esc(m.name)}</b>：${!m.on?'ComfyUI 沒開':m.err?esc(m.err):!m.nodes.length&&!m.miss.length?'✔ 可以跑':''}${m.nodes.length?`<br>缺節點：${m.nodes.map(x=>esc(x.n)).join('、')}`:''}${m.miss.length?`<br>缺模型：${m.miss.map(x=>esc(x.file)+(x.size?`（${fmtB(x.size)}）`:'')+(x.src?'':'（不知道去哪下載）')).join('、')}`:''}</div>`).join('')}<div class="mu">缺的節點、模型要處理，到 設定 → 實驗工作區。</div><button class="btn" data-kx="1">好</button>`,520);return}
    if(a==='ren'){const x=prompt('改成什麼名字？',n);if(!x||!x.trim()||x.trim()===n)return;r=await api('/api/wf_fav',{a:'ren',wf:n,name:x.trim()})}
    if(a==='cat'){const x=prompt('放到哪一類？（空白＝不分類）',w.cat||'');if(x===null)return;r=await api('/api/wf_fav',{a:'cat',wf:n,cat:x.trim()})}
    if(a==='off')r=await api('/api/wf_fav',{a:'off',wf:n});
    if(a==='del'){if(!confirm(`拿掉「${n}」？（搬到 3060 的 Data\\workflows\\_old，找得回來）`))return;r=await api('/api/wf_fav',{a:'del',wf:n})}
    toast(r.message||'',3000);if(r.ok)favReload(r.name)})}

async function rGen(again){if(again)return gJobs();
  $('#v').innerHTML=`<div id="genv"><div class="gstat" id="gst"></div><div class="gkind gfavb" id="gfavb"></div><div class="gkind" id="gkind"></div><div id="gfavp"></div><div id="gwaitb"></div><div id="gerr"></div><div id="gnews"></div><div id="gtour"></div><div class="gmode" id="gmode"></div><div class="grcp" id="grcp"></div>
  <section class="gcard"><div class="ghd"><span class="gnum">1</span><b>流程與設定</b><span class="grow"></span><span class="mu" style="font-size:12px">先選要做什麼，下面才會跟著變</span></div>
  <div class="gbig" id="gbig"></div><div class="gvar" id="gvar"></div><div class="gwrow"><select id="gw" class="gsel"></select><select id="gc">${[1,2,3,4,6,8].map(x=>`<option value="${x}">${x} 張</option>`).join('')}</select></div>${fold('wfb','🔍 流程圖、輸出、檔案','4080 拿模型、Document',`<button class="pill" id="gwg" style="margin-top:6px" onclick="wgOpen($('#gw').value)">🔍 看流程圖和模型</button> <button class="pill" id="gxp" style="margin-top:6px" onclick="xpOpen()">📤 輸出工作流</button> <button class="pill" style="margin-top:6px" onclick="m4Get($('#gw').value)">⬇ 讓 4080 拿模型</button> <button class="pill" style="margin-top:6px" onclick="docOpen()">📁 Document</button>`)}
  <div class="gqual" id="gqual"></div><div class="gqual" id="ghand"></div><div class="gqual" id="gup"></div><div class="gqual" id="gh3q"></div><div class="gqual" id="glanebar"></div><div class="gqual" id="gdur"></div><div class="gqual" id="gtst"></div><div class="gqual" id="gden"></div><div class="gwq" id="gwq"></div><div id="gwi"></div><div id="gmod"></div><details id="gadv" class="gadv"><summary>⚙ 進階設定 <span class="mu">一般不用動</span></summary><div id="gpar"></div></details></section>
  <section class="gcard" id="gcard1"><div class="ghd"><span class="gnum">2</span><b id="gc1t">照片</b><span class="grow"></span><span class="mu" id="gcnt"></span></div>
  <div id="gpicks" class="gpicks"><div id="gpick" class="drop"></div></div><input type="file" id="gf" accept="image/*" multiple style="display:none"><input type="file" id="gf2" multiple style="display:none">
  <div class="gsrc" id="gfolder"><button class="gchip" id="gf2b">📁 從資料夾選</button><button class="gchip" id="gfvb">🎞 從影片挑格</button><button class="gchip" id="grcb">🕘 最近用過</button></div><div class="crec" id="grec"></div><div id="gmrec"></div><input type="file" id="gfv" accept="video/*" style="display:none"></section>
  <section class="gcard" id="gmxc" style="display:none"><div class="ghd"><span class="gnum">＋</span><b>要加什麼？</b><span class="grow"></span><span class="mu" style="font-size:12px">可以一起勾；不用就不要勾</span></div><div id="gmx"></div><input type="file" id="mxf" accept="image/*" style="display:none"></section>
  <section class="gcard"><div class="ghd"><span class="gnum">3</span><b>想怎麼改</b><span class="grow"></span><button class="gclr" id="gpwear" onclick="wearGo()" title="AI 看圖二，把衣服寫成文字，挑一個加進提示詞" style="display:none;margin-right:6px;border-color:var(--accent);color:var(--accent)">👗 補穿著</button><button class="gclr" id="gpfix" title="依你寫的內容，自動補上「哪些地方要保持不變」" style="margin-right:6px;border-color:var(--accent);color:var(--accent)">🪄 補完整</button><button class="gclr" id="gpclr" title="清掉提示詞（可以復原）">清掉</button></div>
  <div class="gmrg" id="gmrg"></div><textarea id="gp" rows="3" placeholder="想怎麼改？例如：把衣服換成紅色連身裙（電腦：Ctrl＋Enter 直接開始）"></textarea>
  <div id="gpkx"></div>
  <div id="gmood"></div>
  ${fold('tools','🧰 更多工具','多篇文字、積木、範本、常用改法',`  <label class="gmlb"><input type="checkbox" id="gml" ${LS.get('gml',false)?'checked':''}><span>多篇文字：用<b>空行</b>隔開，每篇做一次　<span class="mu" id="gmln"></span></span></label><button class="pill" id="gord" hidden title="多張圖＋多篇文字時，排隊的順序"></button>
  <div class="gtabs" id="gtabs"><button data-gt="pk">🏷 積木</button><button data-gt="pl">📚 範本</button><button data-gt="tool">🧰 工具箱</button><button data-gt="fav">⭐ 常用</button></div>
  <div class="gtp" data-gp="tool"><div class="gtool" id="gtool"></div></div><div class="gtp" data-gp="pk"><div id="gpk"></div></div><div class="gtp" data-gp="pl"><div id="gpl"></div></div><div class="gtp" data-gp="fav"><div class="gpls" id="gpls"></div></div>
<div class="gppl" id="gppl"></div><div class="gtpl" id="gtpl"></div>`)}
  <div class="gtcat" id="gvact"></div><div class="gref" id="gref"></div><div id="gpose" style="margin:6px 0"><button class="pill" id="gposeb">🦴 擺姿勢（照骨架改動作）</button> <button class="pill" id="goutb">👗 衣服庫（換衣服）</button> <button class="pill" id="gdanb">🕺 影片換角色</button> <button class="pill" id="gvedb">👗 影片換裝</button></div><input type="file" id="grf" accept="image/*" style="display:none">
  <div class="mu" id="gh3" style="display:none"><a href="javascript:void(0)" id="gh3b">📝 插入 H3 提示詞格式</a>　分鏡＋對白＋聲音寫在一起；英文描述效果最好，對白可以用中文</div>
  <details id="gnd"><summary class="mu">＋ 負面提示詞</summary><textarea id="gn" rows="2"></textarea></details></section>
  <div class="ggobar"><button class="ggo" id="ggo">▶ 開始</button></div>
  <section class="gcard" id="gjsec"><div class="ghd"><b style="white-space:nowrap">⏳ 製作中</b><span class="grow"></span><button class="gclr" id="gcrs" style="display:none;white-space:nowrap;margin-right:6px" title="ComfyUI 卡住（例如跳出更新視窗）時：關掉再打開，正在做的會放回排隊、好了自動接著做">🔄 重開 ComfyUI</button><button class="gclr" id="gcanall" style="display:none;white-space:nowrap">⏹ 全取消</button></div><div class="mu" id="geta" style="margin:-4px 0 8px">做好的在「歷史紀錄」</div><div id="gneed"></div><div id="ghj"></div><div id="gj"></div><div id="gdone"></div></section><div style="text-align:center;margin:4px 0 18px"><button class="gclr" id="greset" title="照片、提示詞、局部、參考圖、兩個都跑、保持臉不變都清掉（流程和畫質留著）">🧹 全部重來</button></div></div>`;
  GLAST='';$('#gp').value=LS.get('gprompt','');$('#gp').oninput=()=>{LS.set('gprompt',$('#gp').value);gMlInfo();pkPrev()};$('#gml').onchange=()=>{LS.set('gml',$('#gml').checked);gMlInfo();pkPrev()};$('#gord').onclick=()=>{const c=LS.get('gorder','txt');LS.set('gorder',c==='txt'?'img':c==='img'?'pair':'txt');gMlInfo();gGoLbl&&gGoLbl();toast($('#gord').textContent,2500)};setTimeout(gMlInfo,50);if(PKL){pkDraw();pdDraw();pkPrev()}else pkLoad();setTimeout(gTabs,60);gPl();gTpl();gRef();gMaskLoad();gTour();
  $('#greset').onclick=()=>{if(!confirm('全部重來？照片、提示詞、局部、參考圖、兩個都跑、保持臉不變都清掉（流程和畫質留著）'))return;
    GIMGS=[];GFILES=[];LS.set('gimgs',[]);GMASK.clear();LS.set('gmask',{});GREF=null;LS.set('gref','');LS.set('gboth',false);LS.set('gkeep',false);LS.set('gmood','');LS.set('gml',false);MXF.forEach(([k])=>{MX[k]={on:false,img:''}});mxSave();
    const g=$('#gp');g.value='';g.rows=3;LS.set('gprompt','');$('#gml').checked=false;gPrev();gRef();gTpl();gWfInfo();scrollTo(0,0);toast('🧹 清乾淨了，選新照片吧',2000)};
  $('#gpfix').onclick=()=>{const g=$('#gp'),v=g.value.trim();if(!v)return toast('先打一句想怎麼改',2000);if(/H3|影片/.test($('#gw').value))return toast('影片的提示詞會自動包成完整格式，不用補',2500);   // V0.2.68 規則式補完整（不多跑模型）
    const R=[[/衣|穿|裙|褲|外套|西裝|制服/,'衣服自然合身，保持人物的臉、五官、髮型和身材不變'],[/背景|場景|地方|街|海邊|房間/,'人物完全不變，光線和色調跟新背景一致，邊緣自然'],[/髮/,'臉和五官不變，髮絲自然'],
      [/光|燈|夕陽|夜/,'人物和內容不變，陰影和反光自然'],[/風格|畫風|動漫|卡通|水彩|素描|插畫/,'保留人物的特徵和構圖'],[/去掉|移除|刪/,'補上自然連貫的背景，看不出來曾經有東西'],[/字|文字|標題/,'字清楚、字型和風格跟畫面搭配']];
    let add=R.filter(([re])=>re.test(v)).map(x=>x[1]).filter(x=>!v.includes(x.slice(0,6)));if(!add.length&&!/不變/.test(v))add=['其他地方保持不變'];if(!add.length)return toast('已經很完整了',1500);
    g.value=v.replace(/[，。,.\s]+$/,'')+'，'+add.join('，');LS.set('gprompt',g.value);toast('🪄 補上了：'+add.join('、'),3000)};
  $('#gpclr').onclick=()=>{const g=$('#gp');if(g.dataset.undo!==undefined&&!g.value){g.value=g.dataset.undo;delete g.dataset.undo;$('#gpclr').textContent='清掉';LS.set('gprompt',g.value);return}if(!g.value)return;g.dataset.undo=g.value;g.value='';LS.set('gprompt','');$('#gpclr').textContent='↶ 復原';g.focus()};
  {const g=$('#gp'),fit=gFit;g.addEventListener('input',fit);g.addEventListener('focus',fit);setTimeout(fit,50);   // V0.3.66 提示詞框跟著字變高（最高半個螢幕多）
    g.addEventListener('keydown',e=>{if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();const b=$('#ggo');if(b&&!b.disabled)b.click()}})}   // Ctrl／⌘＋Enter＝開始
  $('#gp').addEventListener('input',()=>{const g=$('#gp');if(g.value&&g.dataset.undo!==undefined){delete g.dataset.undo;$('#gpclr').textContent='清掉'}});
  $('#gpick').addEventListener('click',e=>{if(!e.target.closest('[data-gback]'))return;e.stopPropagation();const p=LS.get('gimg_prev','');if(!p)return;LS.set('gimg_prev',GIMGS[0]||'');GIMGS=[p];GFILES=[];LS.set('gimgs',GIMGS);gPrev();toast('↩ 換回上一張了',1500)},true);   // V0.2.75
  $('#gpick').onclick=e=>{const tx=e.target.closest('[data-gtrim]');if(tx){e.stopPropagation();const v=$('#gpick video');if(!v||!v.duration)return toast('影片還在讀，等一下再按',2000);vTrim(0,v.duration);return}const cx=e.target.closest('[data-gcrop]');if(cx){e.stopPropagation();crOpen(+cx.dataset.gcrop);return}const mx=e.target.closest('[data-gmask]');if(mx){e.stopPropagation();mkOpen(+mx.dataset.gmask);return}const x=e.target.closest('[data-gdel]');if(x){e.stopPropagation();gDel(+x.dataset.gdel);return}
    if(e.target.closest('[data-gclr]')){e.stopPropagation();if(confirm('清空已選的照片？')){GIMGS=[];GFILES=[];LS.set('gimgs',GIMGS);gPrev()}return}
    if((gWf().n_img||0)<=1&&!e.target.closest('[data-gadd]'))return;    // 點縮圖不做事（用 ✕ 拿掉、＋ 加照片）
    if((gWf().kinds||[])[0]==='video')return $('#gf').click();
    pickSrc(true,()=>$('#gf'),r=>{if((gWf().n_img||0)>1){GFILES=[];GIMGS=r}else GIMGS=GIMGS.concat(r);LS.set('gimgs',GIMGS);gPrev()})};   // V0.5.03 手機裡的／共用資料夾
  $('#gf').onchange=()=>{const F=[...$('#gf').files];$('#gf').value='';if(F.length){if((gWf().n_img||0)>1){GFILES=F;GIMGS=[];F.forEach(gBgUp);gPrev()}else{if((gWf().kinds||[])[0]==='video'){GIMGS=[];GFILES=[];F.splice(1)}gAddFiles(F)}}};   // V0.5.15 好幾格的第一格也先上傳：影片不能走照片縮小   // V0.4.31 影片流程：換成新選的那一支
  // Android 新版相片選擇器的「相簿」只列相機／截圖／下載幾個；不限檔案類型就會打開「檔案」，可以進任何資料夾（只收圖片）
  $('#gf2b').onclick=()=>$('#gf2').click();$('#gf2').onchange=()=>{const all=[...$('#gf2').files],F=all.filter(f=>/^image\//.test(f.type)||/\.(jpe?g|png|webp|heic|heif|bmp)$/i.test(f.name));$('#gf2').value='';
    if(all.length&&!F.length)return toast('選到的不是圖片');if(all.length>F.length)toast(`略過 ${all.length-F.length} 個不是圖片的檔案`);if(F.length)gAddFiles(F)};
  $('#gh3b').onclick=()=>{const t=$('#gp');if(t.value.trim()&&!confirm('換成 H3 提示詞格式？（現在的字會被蓋掉）'))return;t.value=H3SK;t.rows=8;t.focus()};
  api('/api/people').then(r=>{const L=((r&&r.people)||[]).filter(x=>x.photos.length);if(!L.length)return;$('#gppl').innerHTML=L.map(x=>`<button data-pc="${x.code}">👤 ${x.code}${x.name?' '+esc(x.name):''}</button>`).join('')+'<span class="mu">點一下插入；寫編號會自動帶他的照片</span>';
    $('#gppl').onclick=e=>{const a=e.target.closest('[data-pc]');if(!a)return;const t=$('#gp'),i=t.selectionStart??t.value.length;t.value=t.value.slice(0,i)+a.dataset.pc+t.value.slice(i);t.focus()}});
  $('#grcb').onclick=async()=>{const b=$('#grec');if(b.innerHTML){b.innerHTML='';return}const r=await api(U('/api/cmp',{a:'recent'}));const L=r.imgs||[];
    b.innerHTML=L.length?L.map(n=>`<img src="${IMGT('inputs/'+n)}" data-rec="${esc(n)}" class="${GIMGS.includes(n)?'on':''}" loading="lazy">`).join(''):'<span class="mu">還沒有用過的照片</span>';
    const pr=await api('/api/people');const PP=((pr&&pr.people)||[]).filter(x=>x.photos.length).flatMap(x=>x.photos.slice(0,3).map(f=>[x.code,f]));   // V0.2.94 人物庫也列出來
    if(PP.length)b.innerHTML+=`<div class="mu" style="flex-basis:100%;margin:6px 0 2px">👤 人物庫</div>`+PP.map(([c,f])=>`<img src="${IMGT('people/'+c+'/'+f)}" data-pp="${esc(c+'/'+f)}" title="${esc(c)}" loading="lazy">`).join('');
    b.onclick=async e=>{const q=e.target.closest('[data-pp]');if(q){const bl=await (await fetch(IMGU('people/'+q.dataset.pp),{headers:{'x-app-token':TOK}})).blob();const r=await api('/api/gen_upload',await bl.arrayBuffer(),true);if(r.ok){GIMGS.push(r.img);LS.set('gimgs',GIMGS);gPrev();toast('✔ 加進照片',1200)}return}
      const x=e.target.closest('[data-rec]');if(!x)return;const n=x.dataset.rec;if(GIMGS.includes(n)){GIMGS=GIMGS.filter(y=>y!==n);x.classList.remove('on')}else{GIMGS.push(n);x.classList.add('on')}LS.set('gimgs',GIMGS);gPrev()}};
  $('#gfvb').onclick=()=>$('#gfv').click();$('#gfv').onchange=()=>{const f=$('#gfv').files[0];$('#gfv').value='';if(f)fpOpen(f)};
  $('#ggo').onclick=gGo;$('#gj').onclick=gClick;$('#gdone').onclick=gClick;gPrev();gNews();
  const j=await api('/api/gen?full=1');if(!j.ok)return;GWFS=(j.wfs||[]).filter(w=>!w.hide);if(j.upm)GUPM=j.upm;GMP=j.mp;gDef21();const want=LS.get('gwf','')||j.wf;
  GLINE=j.lineup||{};const SPD=j.spd||{};GSPD=SPD;GSTAR=j.stars||{};gwFill(want);
  $('#gw').onchange=gWfInfo;if(GWFS.length)gWfInfo();favTabs();gJobs()}
function gwFill(want){const SPD=GSPD,opt=w=>`<option value="${esc(w.name)}" ${w.name===want?'selected':''}>${esc(w.name)}${SPD[w.name]?` · 約 ${SPD[w.name]} 秒`:''}</option>`;
  // 分組：改圖／文字生圖／影片／其他（流程多了比較好找）
  const grp=w=>{if(gIsVid(w))return '🎬 影片';if(!w.need_img)return '✏ 文字生圖（不用照片）';if((w.n_img||0)>1)return '🧩 好幾張圖';if(/去背/.test(w.name))return '✂ 去背';return '🎨 改圖'};
  const G={};GWFS.forEach(w=>{const g=w.fav?((gIsVid(w)?'🎬 影片（⭐ 我的最愛）':'⭐ 我的最愛')):w.grok?(gIsVid(w)?'🎬 影片（Grok 研發）':'Grok 研發'):grp(w);(G[g]=G[g]||[]).push(w)});const ORD=['🎨 改圖','✏ 文字生圖（不用照片）','🧩 好幾張圖','✂ 去背','🎬 影片','Grok 研發','🎬 影片（Grok 研發）','⭐ 我的最愛','🎬 影片（⭐ 我的最愛）'];
  $('#gw').innerHTML=ORD.filter(g=>G[g]).map(g=>`<optgroup label="${g}">${G[g].map(opt).join('')}</optgroup>`).join('')||'<option value="">（沒有流程：到 ⚙ 設定 匯入）</option>'}
// V0.1.79 兩個定案流程做成大按鈕（單手點），「🔁 兩個都跑」同一張照片兩個都排，直接比
const BIG=[['GROK 改圖（INT8 快）','🏆','效果最好',40],['Qwen 2.1 Turbo 改圖','⚡','速度最快',24]];let GSPD={},GSTAR={};
const gBigOn=()=>BIG.filter(b=>GWFS.some(w=>w.name===b[0]));
const gBoth=()=>LS.get('gboth',false)&&gBigOn().length===2&&BIG.some(b=>b[0]===$('#gw').value);
function gBig(){const box=$('#gbig');if(!box)return;const L=gBigOn(),cur=$('#gw').value;if(!L.length){box.innerHTML='';return}const both=gBoth();
  box.innerHTML=L.map(b=>`<button class="gbb ${(b[0]===cur||both)?'on':''}" data-gbig="${esc(b[0])}"><span class="ic">${b[1]}</span><b>${esc(b[0].replace(' 改圖',''))}</b><small>${b[2]} · 約 ${Math.round(GSPD[b[0]]||b[3])} 秒${GSTAR[b[0]]?` · <span style="color:#ffc53d">★ ${GSTAR[b[0]][0]}</span>（${GSTAR[b[0]][1]}）`:''}</small></button>`).join('')
   +(L.length===2?`<button class="gbb both ${both?'on':''}" data-gbig="*"><span class="ic">🔁</span><b>兩個都跑</b><small>同一張各做一次</small></button>`:'');
  box.onclick=e=>{const x=e.target.closest('[data-gbig]');if(!x)return;const n=x.dataset.gbig;
    if(n==='*'){const v=!LS.get('gboth',false);LS.set('gboth',v);if(v&&!BIG.some(b=>b[0]===$('#gw').value))$('#gw').value=L[0][0];gWfInfo();toast(v?'🔁 按開始會兩個流程都排':'只跑選的那個',1600);return}
    LS.set('gboth',false);$('#gw').value=n;gWfInfo()}}
// ================= 🧪 比較：同一批照片 × 好幾種流程（每一列一種流程，預設收起來，點開可以調參數）。照流程排：同一個模型的照片連著跑，模型只載入一次
let CI=LS.get('cmp_imgs',[]),CF=[],CROWS=[],CSEL=new Set(LS.get('cmp_wfs',['Qwen 2.1 Turbo 改圖','GROK 改圖（INT8 快）'])),CRUN=LS.get('cmp_run',0),CRT=0,CMX=null,CJ=[],CLAST='',CRLAST='';
const cSrc=()=>CI.map(n=>({u:IMGT('inputs/'+n),tag:(/_f(\d{4,})\.\w+$/.exec(n)||[])[1]})).concat(CF.map(f=>({u:f._u||(f._u=URL.createObjectURL(f)),tag:f._tag&&f._tag.slice(1)})));
function cPrev(){const d=$('#cpick');if(!d)return;const L=cSrc(),n=L.length;$('#ccnt').textContent=n?`${n} 張`:'';
  if(!n){d.innerHTML=`<div class="gempty" data-cadd="1"><div class="ic">📷</div><b>選要比較的照片</b><span class="mu">可以一次選很多張（例如 9 張）</span></div>`;cSum();return}
  d.innerHTML=`<div class="gtiles${n===1?' one':''}">${L.map((x,k)=>`<div class="gtile"><img src="${x.u}" onerror="this.style.opacity=.3"><span class="gi">${k+1}</span>${x.tag?`<span class="ftag">🎞 ${+x.tag}</span>`:''}<button class="gx" data-cdel="${k}">✕</button></div>`).join('')}<div class="gtile gadd" data-cadd="1">＋<small>加照片</small></div></div>
   <div class="gfoot"><span class="mu">每個流程都會把這 ${n} 張各改一次</span><button class="gclr" data-cclr="1">清空</button></div>`;cSum()}
const cMB=r=>r.miss.reduce((a,m)=>a+(m.size||0),0);
const cLic=l=>/Apache|MIT/.test(l)?'ok':/不能商用|非商用|NC|研究/.test(l)?'er':'wa';
function cRowHead(r){const on=CSEL.has(r.key);let st;
  if(!r.ready)st=`<span class="cbadge wa">${r.err?'✖ 流程有問題':'⏳ 還沒做好（ComfyUI 開著會自動做）'}</span>`;
  else if(r.miss.length){const dl=r.miss.filter(m=>m.state==='run'||m.state==='wait'),run=r.miss.find(m=>m.state==='run');
    st=dl.length?`<span class="cbadge bl">⬇ 下載中 ${run&&run.size?Math.round((run.got||0)/run.size*100)+'%':''} · 剩 ${r.miss.length} 個</span>`:`<span class="cbadge er">缺 ${r.miss.length} 個模型${cMB(r)?' · '+fmtB(cMB(r)):''}</span>`}
  else st='<span class="cbadge ok">✔ 模型齊了</span>';
  return `<label class="cck" onclick="event.stopPropagation()"><input type="checkbox" data-cw="${esc(r.key)}" ${on?'checked':''}></label><div class="cnm"><b>${r.var?'<span class="cvar">↳</span> ':''}${esc(r.key)}</b>
    <div class="cbs">${r.t2i?'<span class="cbadge bl">✏ 不用照片</span>':''}${r.steps?`<span class="cbadge">${r.steps} 步</span>`:''}${r.avg?`<span class="cbadge">⏱ 約 ${Math.round(r.avg)} 秒／張</span>`:''}${r.score?`<span class="cbadge" style="color:#ffc53d">★ ${r.score}（${r.nv}）</span>`:''}${st}</div></div>`}
function cRows(){const box=$('#crows');if(!box)return;const open=new Set($$('#crows details[open]').map(d=>d.dataset.w));
  const h=CROWS.map(r=>`<details class="crow ${CSEL.has(r.key)?'on':''} ${r.var?'isvar':''}" data-w="${esc(r.key)}" data-wf="${esc(r.wf)}" ${open.has(r.key)?'open':''}><summary>${cRowHead(r)}</summary><div class="cbody">
    ${r.var?`<div class="cnote">跟「${esc(r.wf)}」同一個模型，這一欄固定改：${Object.entries(r.var).map(([k,v])=>esc(k.replace(/^\d*\./,''))+' = '+esc(v)).join('、')}（其他設定一樣）</div>`:''}
    ${r.note?`<div class="cnote">${esc(r.note)}</div>`:''}${r.license?`<div class="cnote">授權：<span class="cbadge ${cLic(r.license)}">${esc(r.license)}</span></div>`:''}
    ${r.miss.length?`<div class="cmiss">${r.miss.map(m=>`<div>${m.state==='done'?'✔':m.state==='run'?'⬇':m.state==='fail'?'✖':'·'} ${esc(m.file)} <span class="mu">${m.size?fmtB(m.size):''}${m.msg?' · '+lnk(m.msg):''}${m.known?'':' · 不知道去哪下載'}</span></div>`).join('')}</div>`:''}
    ${r.var?(r.custom?`<button class="pill er" data-cxd="${esc(r.key)}">✕ 刪掉這個自訂欄</button>`:''):`<div class="cpar" data-cp="${esc(r.key)}" data-cpw="${esc(r.wf)}"><div class="mu">點開讀參數…</div></div><button class="pill" data-cxs="${esc(r.wf)}" style="margin-top:8px">＋ 用現在的參數另存成一欄（同模型不同設定一起比）</button>`}</div></details>`).join('');
  if(h!==CRLAST){CRLAST=h;box.innerHTML=h;$$('#crows details').forEach(d=>{d.ontoggle=()=>{if(d.open)cPar(d.dataset.w,d.dataset.wf)};if(d.open)cPar(d.dataset.w,d.dataset.wf)})}cSum()}
// 參數：跟「生圖」頁同一份（同一個流程在兩頁的設定一樣），只顯示常用＋模型
async function cPar(key,wf){wf=wf||key;const box=$(`#crows .cpar[data-cp="${CSS.escape(key)}"]`);if(!box||box.dataset.ok)return;const r=await api(U('/api/gen_params',{wf}));if(!r.ok){box.innerHTML=`<div class="mu">${esc(r.message||'讀不到參數（流程還沒做好？）')}</div>`;return}
  const K='gpar:'+wf,O=LS.get(K,{});box.dataset.ok=1;
  const G=(r.groups||[]).filter(g=>g.g==='常用'||g.g==='模型／LoRA');
  const inp=it=>pInp(it,O,'data-cpp');
  const short=t=>String(t).replace(/（[^）]*）/g,'').replace(/\([^)]*\)/g,'').trim()||t;
  box.innerHTML=G.map(g=>`<div class="mu" style="font-weight:700;margin:6px 0 2px">${esc(g.g)}</div><div class="pgrid">${g.items.filter(it=>it.type!=='seed').map(it=>it.type==='bool'?`<label class="pc b">${inp(it)}<span>${esc(short(it.label))}</span></label>`:`<div class="pc${(it.type==='choice'&&Math.max(...it.choices.map(c=>String(c).length))>22)?' wf':''}"><label>${esc(short(it.label))}</label>${inp(it)}</div>`).join('')}</div>`).join('')
    +`<div class="row" style="margin-top:6px"><span class="grow mu">${Object.keys(O).length?`改了 ${Object.keys(O).length} 項（跟生圖頁共用）`:'流程本來的設定（跟生圖頁共用）'}</span><button class="pill" data-cpr="${esc(wf)}">↺ 還原</button></div>`;
  const D={};(r.groups||[]).forEach(g=>g.items.forEach(it=>D[it.id]=it));
  $$('[data-cpp]',box).forEach(x=>x.onchange=()=>{const O=LS.get(K,{}),it=D[x.dataset.cpp];const v=gParVal(x);if(v===null||String(v)===String(it.value))delete O[x.dataset.cpp];else O[x.dataset.cpp]=v;LS.set(K,O);toast('✔ 記住了（生圖頁也一樣）',1200)});
  box.querySelector('[data-cpr]').onclick=()=>{LS.set(K,{});box.dataset.ok='';cPar(key,wf);toast('已還原')}}
function cEst(){const n=CI.length+CF.length;let s=0,unk=0;CROWS.filter(r=>CSEL.has(r.key)).forEach(r=>{const k=r.t2i?1:n;if(r.avg)s+=r.avg*k;else{unk++;s+=(r.steps>=20?240:60)*k}});return {s,unk}}
const cCount=()=>{const n=CI.length+CF.length;return CROWS.filter(r=>CSEL.has(r.key)&&r.ready).reduce((a,r)=>a+(r.t2i?1:n),0)};
function cSum(){const b=$('#cgo'),d=$('#cdlb');if(!b)return;const n=CI.length+CF.length,m=CROWS.filter(r=>CSEL.has(r.key)&&r.ready).length,E=cEst();
  const tot=cCount();b.innerHTML=`▶ 開始比較<small>${n} 張照片 × ${m} 欄 = ${tot*(+$('#cn').value||1)} 張${tot?` · 約 ${fmtT(E.s*(+$('#cn').value||1))}${E.unk?'（沒跑過的先用估的）':''}`:''}</small>`;b.disabled=!tot;
  const miss=CROWS.filter(r=>CSEL.has(r.key)&&r.miss.some(x=>x.known&&!x.state)),U={};miss.forEach(r=>r.miss.forEach(m=>{if(!m.state)U[m.file]=m.size||0}));const gb=Object.values(U).reduce((a,b)=>a+b,0);   // 同一個檔（共用的文字編碼器）只算一次
  d.style.display=miss.length?'':'none';d.innerHTML=`⬇ 下載勾選流程缺的模型（${miss.length} 個流程${gb?' · 約 '+fmtB(gb):''}）${CDISK?`<small style="display:block;font-weight:400;font-size:12px;margin-top:2px;color:${gb&&CDISK.free<gb+5e9?'var(--red)':'var(--sub)'}">模型硬碟剩 ${fmtB(CDISK.free)}${gb&&CDISK.free<gb+5e9?'，不夠放！先少勾幾個':''}</small>`:''}`}
let CDISK=null;async function cLoadRows(){const r=await api(U('/api/cmp',{a:'rows'}));if(!r.ok||CUR!=='cmp')return;CROWS=cMix(r.rows||[]);CDISK=r.disk||null;cRows()}
// 你自己存的變化欄（這支手機記著）：接在原本那個流程下面
function cMix(R){const C=LS.get('cmp_custom',[]),out=[];R.forEach(r=>{out.push(r);if(!r.var)C.filter(c=>c.wf===r.key).forEach(c=>out.push(Object.assign({},r,{key:c.key,name:c.key,var:c.params,custom:1,note:'你存的設定',avg:null,n:0})))});return out}
async function cUpload(){const N=[];for(let i=0;i<CF.length;i++){toast(`照片上傳中… ${i+1}／${CF.length}`,60000);const blob=await shrink(CF[i]);
    const r=await api(CF[i]._tag?U('/api/gen_upload',{tag:CF[i]._tag}):'/api/gen_upload',await blob.arrayBuffer(),true);if(!r.ok)throw new Error(`第 ${i+1} 張上傳失敗：${r.message||''}`);N.push(r.img)}
  CI=CI.concat(N);CF=[];LS.set('cmp_imgs',CI)}
async function cGo(){const cols=CROWS.filter(r=>CSEL.has(r.key)&&r.ready).map(r=>r.custom?{key:r.key,wf:r.wf,params:r.var}:{key:r.key,wf:r.wf}),wfs=[...new Set(cols.map(c=>c.wf))],n=CI.length+CF.length;if(!cols.length||!cCount())return;
  const p=$('#cp').value.trim();
  const miss=CROWS.filter(r=>!r.var&&wfs.includes(r.wf)&&r.miss.length);
  if(!confirm(`🧪 ${n} 張照片 × ${cols.length} 欄 = ${cCount()*(+$('#cn').value||1)} 張？\n${miss.length?`其中 ${miss.length} 個流程還缺模型：會先自動排下載，下載好才跑那些（其他的先跑）。\n`:''}同一個流程的照片會連著跑（模型只載入一次）。`))return;
  const b=$('#cgo');b.disabled=true;try{await cUpload();
    if(miss.length){const d=await api('/api/cmp',{a:'dl',wfs:miss.map(r=>r.name)});if(d.ok&&d.n)toast(d.message,3000)}
    const params={};wfs.forEach(w=>params[w]=LS.get('gpar:'+w,{}));
    const r=await api('/api/cmp',{a:'start',imgs:CI,prompt:p,neg:'',cols,n:+$('#cn').value||1,same_seed:$('#css').checked,params});
    toast(r.ok?'✔ '+r.message:(r.message||'失敗'),r.ok?4000:7000);if(r.ok){CRUN=r.id;LS.set('cmp_run',CRUN);LS.set('cmp_prompt',p);cRuns()}}catch(e){toast('失敗：'+e.message,6000)}finally{b.disabled=false;cPrev()}}
// ---- 結果：每次比較一張表（列＝照片、欄＝流程），點圖放大（左右換），點星星打分數；最上面一列是每個流程的平均秒數和平均分數
async function cRuns(){const r=await api(U('/api/cmp',{a:'runs'}));if(!r.ok||CUR!=='cmp')return;const R=r.runs||[];const box=$('#cruns');
  if(!R.length){box.innerHTML='<div class="mu">還沒有比較過。選照片、勾流程，按「開始比較」。</div>';$('#cmx').innerHTML='';return}
  if(!R.find(x=>x.id===CRUN))CRUN=R[0].id;
  box.innerHTML=R.map(x=>{const c=x.counts||{},bz=(c.wait||0)+(c.run||0);return `<button class="pill ${x.id===CRUN?'on':''}" data-crun="${x.id}">#${x.id} ${new Date(x.t*1000).toLocaleString('zh-TW',{month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'})} · ${x.imgs.length}×${x.wfs.length}${bz?` · ⏳ ${bz}${x.eta?` · 約 ${new Date(Date.now()+x.eta*1000).toLocaleTimeString('zh-TW',{hour:'2-digit',minute:'2-digit'})} 好`:''}`:' ✔'}</button>`}).join('');cRun()}
async function cRun(){if(!CRUN)return;const r=await api(U('/api/cmp',{a:'run',id:CRUN}));if(!r.ok||CUR!=='cmp')return;CMX=r;
  CJ=[];Object.entries(r.cells||{}).forEach(([img,W])=>Object.entries(W).forEach(([wf,L])=>L.forEach(c=>CJ.push({id:c.id,img,wf,vote:c.vote||0,run_s:c.run_s,cmp:1,state:c.state}))));
  const S={};(r.summary||[]).forEach(s=>S[s.wf]=s);const best=Math.min(...(r.summary||[]).filter(s=>s.avg).map(s=>s.avg));const top=Math.max(...(r.summary||[]).filter(s=>s.score).map(s=>s.score));
  const star=(c)=>`<span class="cstar">${[1,2,3,4,5].map(k=>`<i data-cv="${c.id}" data-k="${k}" class="${(c.vote||0)>=k?'on':''}">★</i>`).join('')}</span>`;
  const cell=c=>{if(!c)return '<td class="cx none">—</td>';if(c.state==='done'&&c.outs&&c.outs.length)return `<td class="cx"><img src="${IMGT(c.outs[0])}" data-big="${esc(c.outs[0])}" data-id="${c.id}" data-i="0" loading="lazy"><div class="ct">${c.run_s?Math.round(c.run_s)+' 秒'+(c.cold===1?'（載模型）':''):''}</div>${star(c)}</td>`;
    if(c.state==='fail')return `<td class="cx fail" title="${esc(c.msg||'')}">✖ 失敗<div class="ct">${esc((c.msg||'').slice(0,40))}</div></td>`;
    if(c.state==='run')return '<td class="cx run">▶ 生成中</td>';if(c.state==='stop')return '<td class="cx none">⏹</td>';return `<td class="cx wait">⏳${c.msg?'<div class="ct">'+esc(c.msg)+'</div>':''}</td>`};
  const SU=r.summary||[],dn=SU.reduce((a,x)=>a+x.done+x.fail,0),tt=SU.reduce((a,x)=>a+x.done+x.fail+x.wait,0);let runc='';
  Object.entries(r.cells||{}).forEach(([im,W])=>Object.entries(W).forEach(([w,L])=>L.forEach(c=>{if(c.state==='run')runc=`現在跑：${w} · 照片 ${r.imgs.indexOf(im)+1}`})));
  const prog=tt&&dn<tt?`<div class="cprog"><div class="row"><b>進度 ${dn}／${tt}</b><span class="grow"></span><span class="mu">${esc(runc||'排隊中（等模型下載或前面的工作）')}</span></div><div class="pg" style="margin-top:6px"><i style="width:${Math.round(dn/tt*100)}%"></i></div></div>`:'';
  const view=LS.get('cmp_view','one'),pi=Math.min(Math.max(0,LS.get('cmp_pi',0)),Math.max(0,r.imgs.length-1)),tg=`<div class="seg" style="display:inline-flex;margin-bottom:8px"><button data-cvw="one" class="${view==='one'?'on':''}">📱 逐張看</button><button data-cvw="tbl" class="${view==='tbl'?'on':''}">▦ 表格</button></div>`;
  const one=()=>{const im=r.imgs[pi];return `<div class="cone"><div class="row"><button class="pill" data-cpi="${pi-1}" ${pi?'':'disabled'}>‹ 上一張</button><span class="grow" style="text-align:center"><b>${im?'照片 '+(pi+1):'文字生圖'}／${r.imgs.length}</b></span><button class="pill" data-cpi="${pi+1}" ${pi<r.imgs.length-1?'':'disabled'}>下一張 ›</button></div>
    ${im?'':'<div class="cone0"><b>✏ 文字生圖（不用照片）</b></div>'}
    <div class="cgrid" style="--ar:${LS.get('car:'+im,'3/4')}">${im?`<div class="cgc corig"><div class="cgh"><b>📷 原圖</b></div><img src="${IMGT('inputs/'+im)}" data-big="inputs/${esc(im)}" onload="cAr(this,'${esc(im)}')"></div>`:''}${r.wfs.map(w=>{const c=((r.cells[im]||{})[w]||[])[0],s=S[w]||{};return `<div class="cgc"><div class="cgh"><b>${esc(w)}</b><span class="mu">${c&&c.run_s?Math.round(c.run_s)+' 秒':''}</span></div>${c&&c.state==='done'&&c.outs&&c.outs.length?`<img src="${IMGT(c.outs[0])}" data-big="${esc(c.outs[0])}" data-id="${c.id}" data-i="0" loading="lazy">${star(c)}`:`<div class="cgx">${!c?'—':c.state==='fail'?`<div>✖ 失敗<div class="ct" style="padding:0 8px">${esc((c.msg||'').replace(/（生圖頁.*$/,'').slice(0,60))}</div></div>`:c.state==='run'?'▶ 生成中':`<div>⏳ 排隊${c.msg?`<div class="ct">${esc(c.msg)}</div>`:''}</div>`}</div>`}</div>`}).join('')}</div></div>`};
  const h=prog+tg+(view==='one'?one():`<div class="cmxw"><table class="cmxt"><thead><tr><th class="c0">照片</th>${r.wfs.map(w=>{const s=S[w]||{};return `<th><b>${esc(w)}</b><div class="ct">${s.avg?`<span class="${s.avg===best?'cbest':''}">⏱ ${s.avg} 秒</span>`:''}${s.score?` ${s.avg?'· ':''}<span class="${s.score===top?'cbest':''}">★ ${s.score}</span>`:''}</div><div class="ct">${s.done||0}／${(s.done||0)+(s.fail||0)+(s.wait||0)}${s.fail?` · ✖ ${s.fail}`:''}</div></th>`}).join('')}</tr></thead>
    <tbody>${r.imgs.map((im,i)=>`<tr><td class="c0">${im?`<img src="${IMGT('inputs/'+im)}" data-big="inputs/${esc(im)}" loading="lazy"><div class="ct">${i+1}</div>`:'<div class="ct" style="padding-top:30px">✏ 文字生圖</div>'}</td>${r.wfs.map(w=>cell(((r.cells[im]||{})[w]||[])[0])).join('')}</tr>`).join('')}</tbody></table></div>`)+`
    ${cRank(r)}<div class="row" style="margin-top:8px"><button class="pill" id="cexp">🖼 存成一張比較圖</button><button class="pill" id="ccsv">📄 分數表（Excel）</button><button class="pill" id="cagain">↻ 用這組再比一次</button>${top&&r.colwf&&Object.values(r.colwf).some(w=>/影片換人|影片換角色|照著影片跳|Wan Animate/.test(w))?'<button class="pill acc" id="cchamp" title="分數最高那一欄設成換人的預設流程">🏆 冠軍設成換人預設</button>':''}${(r.summary||[]).some(x=>x.fail)?'<button class="pill er" id="cretry">↻ 失敗的重跑</button>':''}<span class="grow"></span>${(r.summary||[]).some(x=>x.wait)?'<button class="pill" id="cstop">⏹ 停掉剩下的</button>':''}<button class="pill er" id="cdel">🗑 刪掉這次</button></div>
    <div class="mu" style="margin-top:6px">「${esc(r.prompt||'（沒有提示詞）')}」 · ${r.seed>0?'同一個種子 '+r.seed:'每張隨機種子'} · 點圖放大（左右換）· 點星星打分數，最上面會算平均（最快／最高分會亮）</div>`;
  if(h!==CLAST){CLAST=h;const y=scrollY,sx=($('.cmxw')||{}).scrollLeft||0;$('#cmx').innerHTML=h;const w=$('.cmxw');if(w)w.scrollLeft=sx;scrollTo(0,y);
    $('#cexp').onclick=()=>cExport(r);$('#ccsv').onclick=()=>cCsv(r);const cs=$('#cstop');if(cs)cs.onclick=async()=>{if(!confirm('還沒跑的全部取消？做好的會留著'))return;const x=await api('/api/cmp',{a:'stop',id:r.id});toast(x.message||'失敗',3500);CLAST='';cRun()};$('#cdel').onclick=async()=>{if(!confirm(`刪掉比較 #${r.id}？\n還在排隊的會取消，結果放進回收桶（30 天內可以在歷史紀錄還原）`))return;const x=await api('/api/cmp',{a:'del',id:r.id});toast(x.message||'失敗',4000);CRUN=0;CLAST='';cRuns()};const rt=$('#cretry');if(rt)rt.onclick=async()=>{if(!confirm('失敗的那幾張重跑？（缺模型的先到上面按下載，或設定填 Hugging Face 金鑰）'))return;const x=await api('/api/cmp',{a:'retry',id:r.id});toast(x.message||'失敗',5000);CLAST='';cRun()};$('#cagain').onclick=()=>{CI=r.imgs.slice();CF=[];LS.set('cmp_imgs',CI);CSEL=new Set(r.wfs);LS.set('cmp_wfs',r.wfs);$('#cp').value=r.prompt||'';LS.set('cmp_prompt',r.prompt||'');CRLAST='';cRows();cPrev();scrollTo(0,0);toast('已填回照片、提示詞、流程，按「開始比較」')};const ch=$('#cchamp');if(ch)ch.onclick=async()=>{try{const x=await api('/api/cmp',{a:'setdef',id:r.id});toast(x.ok?('🏆 '+x.message):(x.message||'失敗'),4500)}catch(e){toast('失敗：'+e.message,5000)}}}}
// 橫的、直的照片都完整看到：格子比例跟原圖一樣（記起來，下次一打開就對），圖用 contain 不裁切
function cAr(img,im){const w=img.naturalWidth,h=img.naturalHeight;if(!w||!h)return;const ar=`${w}/${h}`;if(LS.get('car:'+im)!==ar){LS.set('car:'+im,ar)}const g=img.closest('.cgrid');if(g)g.style.setProperty('--ar',ar);
  if(w>h*1.15&&g)g.classList.add('wide');}
// 排名：有打分數的照分數，沒打的照速度；「甜蜜點」＝分數夠高（≥ 最高分 −0.5）裡面最快的
function cRank(r){const S=(r.summary||[]).filter(s=>s.done);if(S.length<2)return '';const top=Math.max(0,...S.map(s=>s.score||0));
  const L=S.slice().sort((a,b)=>(b.score||0)-(a.score||0)||(a.avg||1e9)-(b.avg||1e9));
  const sweet=top?S.filter(s=>(s.score||0)>=top-0.5&&s.avg).sort((a,b)=>a.avg-b.avg)[0]:null;
  return `<div class="crank">${sweet?`<div class="csweet">🎯 甜蜜點：<b>${esc(sweet.wf)}</b> · ★ ${sweet.score} · 一張約 ${sweet.avg} 秒</div>`:'<div class="mu">打幾張星星，這裡會幫你挑「夠好又最快」的甜蜜點</div>'}
    ${L.map((s,i)=>`<div class="crk"><span class="cn">${i+1}</span><b>${esc(s.wf)}</b><span class="grow"></span>${s.score?`<span>★ ${s.score}<small>（${s.nv}）</small></span>`:''}<span>${s.avg?`⏱ ${s.avg}s`:'—'}</span></div>`).join('')}</div>`}
// 存成一張圖：表頭（流程名、平均秒數、分數）＋每列（原圖＋各流程結果＋星星）
// 分數表：每個模型一列（平均秒數、平均分數、完成／失敗），下面每格明細；Excel 直接開（UTF-8 BOM）
function cCsv(r){const q=v=>'"'+String(v==null?'':v).replace(/"/g,'""')+'"',L=[['模型','平均秒數','平均分數','評分張數','完成','失敗'].map(q).join(',')];
  (r.summary||[]).forEach(s=>L.push([s.wf,s.avg,s.score,s.nv,s.done,s.fail].map(q).join(',')));L.push('');L.push(['照片','模型','狀態','秒數','分數'].map(q).join(','));
  r.imgs.forEach((im,i)=>r.wfs.forEach(w=>{const c=((r.cells[im]||{})[w]||[])[0];if(c)L.push([im?'照片 '+(i+1):'文字生圖',w,c.state,c.run_s?Math.round(c.run_s):'',c.vote||''].map(q).join(','))}));
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+L.join('\r\n')],{type:'text/csv'}));a.download=`比較_${r.id}.csv`;document.body.appendChild(a);a.click();a.remove();toast('✔ 存好了（用 Excel 打開）')}
async function cExport(r){toast('做圖中…',20000);const load=u=>new Promise(ok=>{const i=new Image();i.onload=()=>ok(i);i.onerror=()=>ok(null);i.src=u});
  const W=260,H=340,HD=70,LW=150,pad=8,cols=r.wfs.length,rows=r.imgs.length;const c=document.createElement('canvas');c.width=LW+cols*(W+pad)+pad;c.height=HD+rows*(H+40+pad)+60;
  const g=c.getContext('2d');g.fillStyle='#0e1116';g.fillRect(0,0,c.width,c.height);g.textBaseline='top';const S={};(r.summary||[]).forEach(s=>S[s.wf]=s);
  const fit=(im,x,y,w,h)=>{if(!im)return;const k=Math.max(w/im.width,h/im.height),sw=w/k,sh=h/k;g.drawImage(im,(im.width-sw)/2,(im.height-sh)/2,sw,sh,x,y,w,h)};
  g.font='bold 20px sans-serif';g.fillStyle='#fff';g.fillText('🧪 比較 #'+r.id+'　'+(r.prompt||'').slice(0,60),pad,c.height-44);
  r.wfs.forEach((w,j)=>{const x=LW+pad+j*(W+pad),s=S[w]||{};g.fillStyle='#fff';g.font='bold 18px sans-serif';g.fillText(w.slice(0,16),x,10);g.font='15px sans-serif';g.fillStyle='#8994a4';g.fillText((s.avg?'⏱ '+s.avg+' 秒':'')+(s.score?'　★ '+s.score:''),x,38)});
  for(let i=0;i<rows;i++){const im=r.imgs[i],y=HD+i*(H+40+pad);fit(await load(IMGU('inputs/'+im)),pad,y,LW-pad,(LW-pad)*1.3);
    for(let j=0;j<cols;j++){const x=LW+pad+j*(W+pad),cl=((r.cells[im]||{})[r.wfs[j]]||[])[0];g.fillStyle='#151a21';g.fillRect(x,y,W,H);
      if(cl&&cl.outs&&cl.outs.length)fit(await load(IMGU(cl.outs[0])),x,y,W,H);
      g.font='15px sans-serif';g.fillStyle='#ffc53d';g.fillText(cl&&cl.vote?'★'.repeat(cl.vote):'',x,y+H+6);g.fillStyle='#8994a4';if(cl&&cl.run_s)g.fillText(Math.round(cl.run_s)+' 秒',x+W-60,y+H+6)}}
  c.toBlob(b=>{const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=`比較_${r.id}.jpg`;document.body.appendChild(a);a.click();a.remove();toast('✔ 存好了')},'image/jpeg',0.9)}
async function rCmp(again){
  if(again){CRT++;if(CRT%3===0&&CROWS.some(r=>r.miss.some(m=>m.state==='run'||m.state==='wait')))cLoadRows();
    const busy=CMX&&Object.values(CMX.cells||{}).some(W=>Object.values(W).some(L=>L.some(c=>c.state==='wait'||c.state==='run')));if(busy&&$('#ov').style.display!=='flex'){cRun();if(CRT%15===0)cRuns()}return}
  CLAST='';CRLAST='';
  $('#v').innerHTML=`<div id="genv"><div class="gcard chero"><b>🧪 比較</b><div class="mu">一批照片 × 勾的流程各做一次，做完打星星比哪個好（可以排一整晚）。</div></div>
  <section class="gcard"><div class="ghd"><span class="gnum">1</span><b>照片</b><span class="grow"></span><span class="mu" id="ccnt"></span></div><div id="cpick"></div>
   <div class="gsrc"><button class="gchip" id="cfb">📁 從資料夾選</button><button class="gchip" id="cvb">🎞 從影片挑格</button><button class="gchip" id="cgb">🎨 生圖頁的</button></div><button class="gpc" id="crcb" style="margin-top:8px">🕘 從最近用過的照片挑</button><div class="crec" id="crec2"></div>
   <input type="file" id="cf" accept="image/*" multiple style="display:none"><input type="file" id="cf2" multiple style="display:none"><input type="file" id="cfv" accept="video/*" style="display:none"></section>
  <section class="gcard"><div class="ghd"><span class="gnum">2</span><b>想怎麼改</b><span class="grow"></span><span class="mu">每個流程都用這一句</span></div><textarea id="cp" rows="3" placeholder="例如：改成粉色絲質睡衣連身裙"></textarea>
   <div class="row" style="margin-top:10px"><label class="row" style="gap:6px"><input type="checkbox" id="css" ${LS.get('cmp_same',true)?'checked':''} style="width:20px;height:20px"> 同一個種子（比較比較公平）</label><span class="grow"></span><span class="mu">每格</span><select id="cn" style="height:38px">${[1,2,3].map(x=>`<option value="${x}">${x} 張</option>`).join('')}</select></div></section>
  <section class="gcard"><div class="ghd"><span class="gnum">3</span><b>要比的流程</b></div><div class="row" style="flex-wrap:wrap;gap:6px;margin:-4px 0 8px"><button class="pill acc" id="crec">⭐ 定案的兩個</button><button class="pill" id="cfast">只選快的</button><button class="pill" id="call">全選</button><button class="pill" id="cnone">全不選</button></div>
   <div class="mu" style="margin:-4px 0 8px">點一列打開看說明、調參數（跟生圖頁共用）。上面幾個比較快，越下面越慢。</div><div id="crows"><div class="mu">讀取中…</div></div>
   <button class="btn s" id="cdlb" style="display:none;margin-top:10px"></button></section>
  <div class="ggobar"><button class="ggo" id="cgo" disabled>▶ 開始比較</button></div>
  <section class="gcard"><div class="ghd"><b>📊 比較結果</b><span class="grow"></span><span class="mu">一列一張照片、一欄一個流程</span></div><div class="row" id="cruns" style="margin-bottom:8px"></div><div id="cmx"></div></section></div>`;
  $('#cp').value=LS.get('cmp_prompt',LS.get('gprompt',''));$('#cp').oninput=()=>LS.set('cmp_prompt',$('#cp').value);$('#css').onchange=()=>LS.set('cmp_same',$('#css').checked);$('#cn').onchange=cSum;
  $('#cpick').onclick=e=>{const x=e.target.closest('[data-cdel]');if(x){const k=+x.dataset.cdel;if(k<CI.length){CI.splice(k,1);LS.set('cmp_imgs',CI)}else CF.splice(k-CI.length,1);cPrev();return}
    if(e.target.closest('[data-cclr]')){if(confirm('清空照片？')){CI=[];CF=[];LS.set('cmp_imgs',CI);cPrev()}return}if(e.target.closest('[data-cadd]'))$('#cf').click()};
  $('#cf').onchange=()=>{const F=[...$('#cf').files];$('#cf').value='';CF=CF.concat(F);cPrev()};
  $('#cfb').onclick=()=>$('#cf2').click();$('#cf2').onchange=()=>{const F=[...$('#cf2').files].filter(f=>/^image\//.test(f.type)||/\.(jpe?g|png|webp|bmp)$/i.test(f.name));$('#cf2').value='';CF=CF.concat(F);cPrev()};
  $('#cvb').onclick=()=>$('#cfv').click();$('#cfv').onchange=()=>{const f=$('#cfv').files[0];$('#cfv').value='';if(f)fpOpen(f)};
  $('#crcb').onclick=async()=>{const b=$('#crec2');if(b.innerHTML){b.innerHTML='';return}const r=await api(U('/api/cmp',{a:'recent'}));const L=(r.imgs||[]);
    b.innerHTML=L.length?L.map(n=>`<img src="${IMGT('inputs/'+n)}" data-rec="${esc(n)}" class="${CI.includes(n)?'on':''}" loading="lazy">`).join(''):'<span class="mu">還沒有用過的照片</span>';
    b.onclick=e=>{const x=e.target.closest('[data-rec]');if(!x)return;const n=x.dataset.rec;if(CI.includes(n)){CI=CI.filter(y=>y!==n);x.classList.remove('on')}else{CI.push(n);x.classList.add('on')}LS.set('cmp_imgs',CI);cPrev()}};
  $('#cgb').onclick=()=>{if(!GIMGS.length&&!GFILES.length)return toast('生圖頁還沒選照片');CI=CI.concat(GIMGS.filter(x=>!CI.includes(x)));CF=CF.concat(GFILES);LS.set('cmp_imgs',CI);cPrev();toast('✔ 加進來了')};
  $('#crows').onclick=e=>{const sv=e.target.closest('[data-cxs]');if(sv){const wf=sv.dataset.cxs,P=LS.get('gpar:'+wf,{});if(!Object.keys(P).length)return toast('先在上面改幾個參數（例如步數、照片大小），再另存');
      const nm=prompt('這一欄叫什麼？',`${wf}（${Object.entries(P).map(([k,v])=>k.split('.').pop()+'='+v).join('、').slice(0,30)}）`);if(!nm)return;
      const C=LS.get('cmp_custom',[]).filter(c=>c.key!==nm);C.push({key:nm,wf,params:P});LS.set('cmp_custom',C);LS.set('gpar:'+wf,{});CSEL.add(nm);LS.set('cmp_wfs',[...CSEL]);toast('✔ 多了一欄「'+nm+'」，原本那列的參數還原了');CRLAST='';cLoadRows();return}
    const dx=e.target.closest('[data-cxd]');if(dx){if(!confirm('刪掉這個自訂欄？'))return;LS.set('cmp_custom',LS.get('cmp_custom',[]).filter(c=>c.key!==dx.dataset.cxd));CSEL.delete(dx.dataset.cxd);CRLAST='';cLoadRows()}};
  $('#crows').onchange=e=>{const c=e.target.closest('[data-cw]');if(!c)return;c.checked?CSEL.add(c.dataset.cw):CSEL.delete(c.dataset.cw);LS.set('cmp_wfs',[...CSEL]);c.closest('details').classList.toggle('on',c.checked);cSum()};
  $('#call').onclick=()=>{CROWS.forEach(r=>CSEL.add(r.key));LS.set('cmp_wfs',[...CSEL]);CRLAST='';cRows()};$('#cnone').onclick=()=>{CSEL.clear();LS.set('cmp_wfs',[]);CRLAST='';cRows()};
  $('#cfast').onclick=()=>{CSEL.clear();CROWS.forEach(r=>{if(!r.var&&((r.avg&&r.avg<60)||(!r.avg&&r.steps&&r.steps<=16)))CSEL.add(r.key)});LS.set('cmp_wfs',[...CSEL]);CRLAST='';cRows()};
  $('#crec').onclick=()=>{CSEL=new Set(['Qwen 2.1 Turbo 改圖','GROK 改圖（INT8 快）'].filter(k=>CROWS.some(r=>r.key===k)));LS.set('cmp_wfs',[...CSEL]);CRLAST='';cRows();toast('選了你定案的 '+CSEL.size+' 個：GROK 改圖（INT8 快）＋Qwen 2.1 Turbo',3500)};
  $('#cdlb').onclick=async()=>{const w=[...new Set(CROWS.filter(r=>CSEL.has(r.key)&&r.miss.length).map(r=>r.wf))];const r=await api('/api/cmp',{a:'dl',wfs:w});toast(r.message||'失敗',4000);cLoadRows()};
  $('#cgo').onclick=cGo;
  $('#cruns').onclick=e=>{const b=e.target.closest('[data-crun]');if(!b)return;CRUN=+b.dataset.crun;LS.set('cmp_run',CRUN);CLAST='';$$('#cruns .pill').forEach(x=>x.classList.toggle('on',x===b));cRun()};
  $('#cmx').onclick=async e=>{const vw=e.target.closest('[data-cvw]');if(vw){LS.set('cmp_view',vw.dataset.cvw);CLAST='';cRun();return}
    const pp=e.target.closest('[data-cpi]');if(pp){LS.set('cmp_pi',+pp.dataset.cpi);CLAST='';cRun();return}
    const s=e.target.closest('[data-cv]');if(s){const k=+s.dataset.k,id=+s.dataset.cv;const cur=$$(`[data-cv="${id}"].on`).length;const v=cur===k?0:k;
      await api('/api/cmp',{a:'vote',id,v});$$(`[data-cv="${id}"]`).forEach(x=>x.classList.toggle('on',+x.dataset.k<=v));CLAST='';setTimeout(cRun,300);return}
    const im=e.target.closest('img[data-big]');if(im)ovOpen(im)};
  cPrev();cLoadRows();cRuns()}

// ---- 電腦瀏覽器：照片可以直接拖進來，或 Ctrl+V 貼上（截圖、複製的圖片）
function imgFilesOf(dt){return [...((dt&&dt.files)||[])].filter(f=>/^image\//.test(f.type))}
function dropAdd(F){if(!F.length)return;if(CUR==='cmp'){CF=CF.concat(F);cPrev()}else if(CUR==='sh')return shUp(F);else if(CUR==='gen'){if((gWf().n_img||0)>1){GFILES=F;GIMGS=[];F.forEach(gBgUp);gPrev()}else gAddFiles(F)}else return;toast(`✔ 加了 ${F.length} 張`)}
addEventListener('dragover',e=>{if(CUR==='gen'||CUR==='cmp'||CUR==='sh'){e.preventDefault();document.body.classList.add('dragon')}});
addEventListener('dragleave',e=>{if(!e.relatedTarget)document.body.classList.remove('dragon')});
addEventListener('drop',e=>{document.body.classList.remove('dragon');if(CUR!=='gen'&&CUR!=='cmp'&&CUR!=='sh')return;e.preventDefault();dropAdd(imgFilesOf(e.dataTransfer))});
addEventListener('paste',e=>{if(/INPUT|TEXTAREA/.test((e.target.tagName||''))&&!imgFilesOf(e.clipboardData).length)return;const F=imgFilesOf(e.clipboardData).map((f,i)=>new File([f],`貼上_${Date.now()}_${i}.png`,{type:f.type}));if(F.length){e.preventDefault();dropAdd(F)}});
// 比較「逐張看」：左右滑或鍵盤 ← → 換照片（大圖沒打開時）
addEventListener('keydown',e=>{if(CUR!=='cmp'||$('#ov').style.display==='flex'||/INPUT|TEXTAREA|SELECT/.test(e.target.tagName||'')||LS.get('cmp_view','one')!=='one'||!CMX)return;
  if(e.key!=='ArrowLeft'&&e.key!=='ArrowRight')return;const pi=LS.get('cmp_pi',0)+(e.key==='ArrowRight'?1:-1);if(pi<0||pi>=CMX.imgs.length)return;e.preventDefault();LS.set('cmp_pi',pi);CLAST='';cRun()});
{let sx=0,sy=0;addEventListener('touchstart',e=>{const t=e.touches[0];sx=t.clientX;sy=t.clientY},{passive:true});
 addEventListener('touchend',e=>{if(CUR!=='cmp'||!e.target.closest||!e.target.closest('.cone')||$('#ov').style.display==='flex'||!CMX)return;const t=e.changedTouches[0],dx=t.clientX-sx,dy=t.clientY-sy;
   if(Math.abs(dx)<70||Math.abs(dy)>Math.abs(dx)*0.6)return;const pi=LS.get('cmp_pi',0)+(dx<0?1:-1);if(pi<0||pi>=CMX.imgs.length)return;LS.set('cmp_pi',pi);CLAST='';cRun()},{passive:true})}
function gFill(J){LS.set('gprompt',J.prompt||'');if(J.img)gOne(J.img);if(J.imgs&&J.imgs.length>1){GSI=[];J.imgs.forEach((x,i)=>{if(i)GSI[i]=[x]});GSF=[];LS.set('gslots',GSI)}LS.set('gwf',J.wf);
  const P={};const sk=new Set(['_seed']);Object.entries(J.params||{}).forEach(([k,v])=>{if(!sk.has(k))P[k]=v});LS.set('gpar:'+J.wf,P);
  CUR='gen';LS.set('tab','gen');tabs();show();scrollTo(0,0);toast('已填回：照片、提示詞、流程和參數')}
/* V0.5.08 ℹ 詳細資料：平常只看照片，按了才出來 */
async function gInfo(id,f){toast('讀取…',20000);const r=await api(U('/api/gen_info',{id,f})).catch(()=>null);toast('',1);if(!r||!r.ok)return toast((r&&r.message)||'讀不到',4000);
  const S=r.set||{},j=x=>(x||[]).map(v=>typeof v==='number'?+v.toFixed(3):v).join('、'),row=(k,v)=>v?`<div style="display:flex;gap:10px;padding:5px 0;border-top:1px solid rgba(127,127,127,.18)"><b style="flex:none;width:5.2em;color:var(--muted,#9aa4b5);font-weight:600">${k}</b><span style="min-width:0;overflow-wrap:anywhere;flex:1">${v}</span></div>`:'',mm=k=>r.models.filter(m=>m.kind===k).map(m=>esc(m.file)+(m.str!=null?`　強度 ${+m.str.toFixed(2)}`:'')).join('<br>');
  const c1=(S.cfg||[]).length&&S.cfg.every(x=>+x===1),o=kitBox(`<b style="font-size:17px">ℹ #${r.id} 詳細資料</b><div style="max-height:58vh;overflow:auto;font-size:13.5px;line-height:1.55" id="ginB">
   ${row('流程',esc(r.wf))}${row('尺寸',r.w?`${r.w} × ${r.h}${r.sec?`　${Math.round(r.sec)} 秒`:''}${r.in_w?`<br><small class="mu">原圖 ${r.in_w} × ${r.in_h}</small>`:''}`:'')}${row('主模型',mm('主模型'))}${row('LoRA',mm('LoRA'))}
   ${row('步數',S.steps?j(S.steps)+' 步':'')}${row('CFG',S.cfg?j(S.cfg)+(c1?'<br><small class="mu">CFG 是 1：負面提示詞幾乎沒作用</small>':''):'')}${row('取樣',[j(S.sampler),j(S.sched)].filter(Boolean).map(esc).join('／'))}${row('種子',esc(j(S.seed)))}
   ${row('提示詞',r.prompt?esc(r.prompt).replace(/\n/g,'<br>'):'（沒有打字）')}${row('負面',esc(r.neg||''))}${row('文字模型',mm('文字模型'))}${row('VAE',mm('VAE'))}${row('其他模型',r.models.filter(m=>!['主模型','LoRA','文字模型','VAE'].includes(m.kind)).map(m=>esc(m.file)).join('<br>'))}
   ${row('哪台算',esc(r.mach)+(r.run_s?`　${Math.round(r.run_s)} 秒`:''))}${r.real?'':'<small class="mu">這張檔案裡沒有存當時的設定，模型和步數是照紀錄重組的；流程後來改過的話會不一樣。</small>'}</div>
   <button class="btn" id="ginN">🗺 看每個節點（${r.n} 個）</button><div class="row" style="gap:8px"><button class="pill" id="ginC" style="flex:1">📋 複製提示詞</button><button class="pill" data-kx="1" style="flex:1">關</button></div>`,560);o.style.zIndex=2147482300;
  $('#ginC').onclick=async()=>{try{await navigator.clipboard.writeText(r.prompt||'');toast('複製好了')}catch(e){toast('複製不了，請長按選取')}};$('#ginN').onclick=async()=>{const g=await api(U('/api/gen_info',{id,f,nodes:1})).catch(()=>null);if(!g||!g.ok||!g.nodes.length)return toast('讀不到節點',3000);
    wgShow({name:`#${r.id} ${r.wf}`,nodes:g.nodes,steps:0,models:g.models.map(m=>Object.assign({unknown:true},m))})}}
function ovList(){const box=CUR==='hist'?$('#hl'):CUR==='cmp'?$('#cmx'):$('#genv');return box?$$('img[data-big][data-id]',box).filter(x=>!x.closest('details:not([open])')&&!x.closest('.mg')):[]}
let OVCUR=null,CMPP=50;
async function ovStep(k){let L=ovList(),i=OVCUR?L.findIndex(x=>x.dataset.big===OVCUR.dataset.big&&x.dataset.id===OVCUR.dataset.id):-1;
  if(i+k>=L.length&&CUR==='hist'&&HOFF<HTOT){toast('載入更多…');await hLoad(false);L=ovList();i=L.findIndex(x=>x.dataset.big===OVCUR.dataset.big&&x.dataset.id===OVCUR.dataset.id)}
  const n=L[i+k];if(!n)return toast(k>0?'已經是最後一張':'已經是第一張',1500);ovOpen(n,true)}
function ovOpen(im,keep){OVCUR=im;$('#ovi').classList.remove('ovz');$('#cmp').classList.remove('ovz');const L=ovList(),i=L.indexOf(im);$('#ovn').textContent=i>=0&&L.length>1?`${i+1} ／ ${L.length}${CUR==='hist'&&HOFF<HTOT?'+':''}　#${im.dataset.id}`:'';
  $('#ovn2').textContent=i>=0&&L.length>1?`${i+1} ／ ${L.length}${CUR==='hist'&&HOFF<HTOT?'+':''}`:'';$('.ovbot').style.display=L.length>1?'':'none';$('#ovp2').disabled=i<=0;$('#ovnx2').disabled=i<0||(i>=L.length-1&&!(CUR==='hist'&&HOFF<HTOT));
  $('#ovp').style.visibility=$('#ovnx').style.visibility=im.dataset.id&&L.length>1?'visible':'hidden';{
  $('#ovi').src=IMGU(im.dataset.big);$('#ovd').href=U('/api/img',{f:im.dataset.big,dl:1});const r=$('#ovr');r.style.display=im.dataset.id?'':'none';
    const J=(CUR==='cmp'?CJ:GJ.concat(HJ)).find(x=>x.id===+im.dataset.id);const old=J&&J.img&&im.dataset.id?'inputs/'+J.img:'';$('#ovc').style.display=old?'':'none';
    // V0.1.86 🆚 兩個流程對比：同一張照片、同一句提示詞，另一個流程也做好了 → 拉桿左右比 GROK 和 Qwen
    const SB=J&&J.state==='done'&&gOther(J.wf)?GJ.concat(HJ).filter(x=>x.state==='done'&&x.outs&&x.outs.length&&x.wf===gOther(J.wf)[0]&&x.img===J.img&&(x.prompt||'')===(J.prompt||'')).sort((a,b)=>Math.abs(a.id-J.id)-Math.abs(b.id-J.id))[0]:null;
    const ab=$('#ovab'),AB=!!SB&&LS.get('ovab',false);ab.style.display=SB?'':'none';const nm=w=>/^GROK|合併（INT8/.test(w)?'GROK':/^Qwen|合併（Qwen/.test(w)?'Qwen':w.replace(/ 改圖.*/,'').replace(/（.*/,'');
    if(SB)ab.textContent=AB?'↩ 比原圖':`🆚 比 ${nm(SB.wf)}`;
    if(old||AB){$('#cmpa').src=IMGU(AB?SB.outs[0]:old);$('#cmpbi').src=IMGU(im.dataset.big)}$('#cmp .cl').textContent=AB?nm(SB.wf):'舊';$('#cmp .cr').textContent=AB?nm(J.wf):'新';
    ab.onclick=()=>{LS.set('ovab',!AB);if(!AB)LS.set('cmp',true);ovOpen(im,true)};
    {const of=$('#ovof');of.style.display=/\.(png|jpe?g|webp)$/i.test(im.dataset.big||'')?'':'none';of.onclick=()=>ofSaveFile('out',im.dataset.big);const sh=$('#ovsh');sh.style.display=of.style.display==='none'||!/^outputs\//.test(im.dataset.big||'')?'none':'';sh.dataset.shk=im.dataset.big}   // V0.4.19、V0.5.03
    {const sk=$('#ovsk'),si=$('#cmpsk'),has=!!(J&&J.ref&&old);sk.style.display=has?'':'none';const on=has&&LS.get('ovsk',false);   // V0.4.10 比較拉桿：在新圖上疊參考骨架
     if(has)si.src=IMGU('inputs/'+J.ref);si.style.display=on?'block':'none';sk.classList.toggle('acc',on);sk.textContent=on?'🦴 藏起骨骼':'🦴 顯示參考骨骼';
     sk.onclick=()=>{const v=!LS.get('ovsk',false);LS.set('ovsk',v);if(v){LS.set('cmp',true);cmpShow(true,true)}si.style.display=v?'block':'none';sk.classList.toggle('acc',v);sk.textContent=v?'🦴 藏起骨骼':'🦴 顯示參考骨骼'}}
    const dl=$('#ovdel');dl.style.display=J&&J.id&&J.state==='done'&&CUR!=='cmp'?'':'none';dl.onclick=async()=>{   // V0.2.18 看大圖時直接刪（放回收桶），自動跳下一張
      const L=ovList(),i=L.indexOf(im),nx=L[i+1]||L[i-1];const x=await api('/api/hist_act',{a:'del',ids:[J.id]});if(!x.ok)return toast(x.message||'失敗');
      toast('🗑 放進回收桶了（30 天內可以還原）',1800);[GJ,HJ].forEach(A=>{const k=A.findIndex(y=>y.id===J.id);if(k>=0)A.splice(k,1)});
      $$(`img[data-id="${J.id}"]`).forEach(e=>{const c=e.closest('.gdi')||e;c.remove()});if(nx&&nx!==im&&nx.isConnected)ovOpen(nx);else $('#ovx').click();if(CUR==='hist')hLoad(true);else{GLAST='';gJobs()}};
    // V0.2.39 🎞 改好的圖當「尾幀」：原圖＝開始、這張＝結束，直接帶去首尾幀影片（例如 站著→用 GROK 改成坐著→做成坐下的影片）
    const fl=$('#ovfl'),FLW=GWFS.find(w=>w.name==='H3 首尾幀生影片');fl.style.display=FLW&&old&&J&&J.state==='done'&&!ISV(im.dataset.big)?'':'none';
    fl.onclick=async()=>{const x=await api('/api/gen_act',{a:'reuse',id:J.id,idx:+im.dataset.i||0});if(!x.ok)return toast(x.message||'失敗');
      GIMGS=[J.img];GFILES=[];LS.set('gimgs',GIMGS);GSI=[];GSI[1]=[x.img];GSF=[];LS.set('gslots',GSI);LS.set('gwf','H3 首尾幀生影片');$('#ov').style.display='none';
      if(CUR!=='gen'){CUR='gen';LS.set('tab','gen');tabs();show()}else{$('#gw').value='H3 首尾幀生影片';gWfInfo();gPrev()}scrollTo(0,0);toast('🎞 原圖＝開始、這張＝結束：打一句中間的動作就可以開始',4000)};
    const an=$('#ovan'),VW=GMODES[2][3].find(n=>GWFS.some(w=>w.name===n));an.style.display=VW&&J&&J.state==='done'&&!ISV(im.dataset.big)?'':'none';   // V0.2.42 這張直接動起來
    an.onclick=async()=>{const x=await api('/api/gen_act',{a:'reuse',id:J.id,idx:+im.dataset.i||0});if(!x.ok)return toast(x.message||'失敗');
      GIMGS=[x.img];GFILES=[];LS.set('gimgs',GIMGS);const wn=LS.get('gmode_wf:vid','');LS.set('gwf',GWFS.some(w=>w.name===wn)?wn:VW);$('#ov').style.display='none';
      if(CUR!=='gen'){CUR='gen';LS.set('tab','gen');tabs();show()}else{$('#gw').value=LS.get('gwf');gWfInfo();gPrev()}scrollTo(0,0);toast('🎬 這張放好了：選一個常用動作或打一句，按開始',3500)};
    const sh=$('#ovshr');sh.style.display=navigator.share&&navigator.canShare?'':'none';sh.onclick=async()=>{try{const b=await (await fetch(IMGU(im.dataset.big))).blob(),f=new File([b],(im.dataset.big.split('/').pop()||'image.png'),{type:b.type||'image/png'});
      if(navigator.canShare({files:[f]}))await navigator.share({files:[f]});else toast('這個瀏覽器不能直接分享圖片，用「⬇ 存」',3000)}catch(e){if(e.name!=='AbortError')toast('分享失敗：'+e.message,3000)}};   // V0.2.58 手機直接分享到 LINE 等（https 連線才有）
    const pg=$('#ovpng');pg.style.display=J&&/#00FF00/i.test(J.prompt||'')&&!ISV(im.dataset.big)?'':'none';pg.onclick=()=>gKeyOut(IMGU(im.dataset.big),J.id);   // V0.2.62 去背工具的結果：綠幕去掉存透明 PNG
    {const tb=$('#ovtpl');tb.style.display=J&&J.prompt?'':'none';tb.onclick=async()=>{if(!PKL)await pkLoad();const p=String(J.prompt||'').trim();   // V0.3.53 大圖：提示詞存起來
      const r=await pkAsk('這張的提示詞',p,[['📚 存成範本','g'],['🏷 加進積木的分類'],['取消']],true);if(r.i<0||r.i>1||!r.v.trim())return;const t=r.v.trim();
      if(r.i===0){const r2=await pkAsk('範本的標題',t.slice(0,16),[['💾 存','g'],['取消']]);if(r2.i!==0)return;PKT.docs.unshift({id:pkId(),title:r2.v.trim()||t.slice(0,16),text:t,t:Date.now()/1000});await pkSave();toast('📚 存成範本了',2500);return}
      if(!PKT.cats.length)return toast('還沒有積木分類：先到生圖頁「🏷 積木」按「＋ 新分類」',4000);
      const r3=await pkAsk('加到哪個分類？',null,PKT.cats.map(c=>[c.name]).concat([['取消']]));if(r3.i<0||r3.i>=PKT.cats.length)return;PKT.cats[r3.i].opts.push({id:pkId(),t});await pkSave();toast(`🏷 加進「${PKT.cats[r3.i].name}」了`,2500)}}
    const m3=$('#ovm3');m3.style.display=J&&J.id&&J.state==='done'&&!J.cmp?'':'none';m3.onclick=async()=>{const x=await api('/api/gen_act',{a:'rerun',id:J.id,n:3});toast(x.ok?'🎲 '+x.message:(x.message||'失敗'),3000);if(x.ok&&CUR==='gen')gJobs()};   // V0.2.57
    const pb=$('#ovpair');pb.style.display=(old||AB)?'':'none';pb.onclick=()=>{let X=null;try{const I=JSON.parse(JSON.stringify(J.imgs||[]));if(!AB&&I.length>1)X=I.slice(1).map((n,k)=>[IMGU('inputs/'+n),['圖二','圖三'][k]||'圖'])}catch(e){}ovPair(IMGU(AB?SB.outs[0]:old),IMGU(im.dataset.big),AB?nm(SB.wf):(X?'圖一':'原圖'),AB?nm(J.wf):(X?'結果':'改好'),J.id,X)};
    cmpShow((!!old&&LS.get('cmp',true))||AB,keep);ovStars(J);
    {const nf=$('#ovinf');nf.style.display=im.dataset.id&&+im.dataset.id>0?'':'none';nf.onclick=()=>gInfo(+im.dataset.id,im.dataset.big)}
    const o=$('#ovo'),OT=J&&J.state==='done'&&!J.cmp?gOther(J.wf):null;o.style.display=OT?'':'none';
    if(OT){o.textContent=OT[1]+' 換 '+(/GROK|INT8/.test(OT[0])?'GROK':'Qwen')+' 做';o.onclick=()=>gOtherGo(J.id,OT[0])}
    $('#ovu').style.display='none';
    r.onclick=async()=>{const x=await api('/api/gen_act',{a:'reuse',id:+im.dataset.id,idx:+im.dataset.i});if(x.ok){if(GIMGS[0])LS.set('gimg_prev',GIMGS[0]);gOne(x.img);$('#ov').style.display='none';
      if(x.mask)try{const b=await (await fetch(IMGU('inputs/'+x.mask))).blob();b._srv=x.mask;GMASK.set(x.img,b);setTimeout(()=>toast('🖌 帶著同一個局部範圍：可以直接改，或點「🖌 局部 ✔」調整／取消',4000),1600)}catch(e){}
      if(CUR!=='gen'){CUR='gen';LS.set('tab','gen');tabs();show()}else gPrev();scrollTo(0,0);toast('✔ 換成這張了，打新的提示詞再按開始')}else toast(x.message||'失敗')};
    $('#ov').style.display='flex'}}
// 比較頁看大圖：下面顯示是哪個流程、幾秒，直接點星星（或鍵盤 1～5、0 清掉）打分數，左右滑下一張接著打
// V0.1.94 🖼 存前後對比圖：左右兩張一樣高拼成一張（下面寫標籤），存到手機可以直接傳給別人
async function ovPair(a,b,la,lb,id,extra){toast('拼圖中…',8000);const ld=u=>new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=no;i.src=u});   // V0.2.55 可以拼三張（合併：人物＋衣服＝結果）
  try{const P=[[a,la]].concat(extra||[]).concat([[b,lb]]);const I=await Promise.all(P.map(x=>ld(x[0])));const H=Math.min(1600,Math.max(...I.map(x=>x.naturalHeight))),W=I.map(x=>Math.round(x.naturalWidth*H/x.naturalHeight)),gap=Math.round(H*.015),lab=Math.round(H*.07);
    const c=document.createElement('canvas');c.width=W.reduce((s,x)=>s+x,0)+gap*(I.length+1);c.height=H+gap*2+lab;const g=c.getContext('2d');g.fillStyle='#111';g.fillRect(0,0,c.width,c.height);
    g.font=`bold ${Math.round(lab*.5)}px system-ui,sans-serif`;g.textAlign='center';g.textBaseline='middle';let x=gap;
    I.forEach((im,k)=>{g.drawImage(im,x,gap,W[k],H);g.fillStyle='#fff';g.fillText(P[k][1],x+W[k]/2,gap+H+lab/2);if(k<I.length-1&&I.length>2){g.fillStyle='#aaa';g.fillText(k===I.length-2?'＝':'＋',x+W[k]+gap/2,gap+H/2)}x+=W[k]+gap});
    c.toBlob(bl=>{const u=URL.createObjectURL(bl),y=document.createElement('a');y.href=u;y.download=`前後對比_${id||''}.jpg`;document.body.appendChild(y);y.click();y.remove();setTimeout(()=>URL.revokeObjectURL(u),30000);toast('✔ 存好了（在下載資料夾）',3000)},'image/jpeg',0.9)}
  catch(e){toast('拼不起來：'+e,4000)}}
function ovStars(J){const b=$('#ovs');if(!b)return;if(!J||!J.id||(J.state&&J.state!=='done')){b.innerHTML='';return}
  b.innerHTML=(J.prompt?`<div class="ovpt" data-ovpt="1" title="點一下：填進提示詞">${J.mask?'🖌 ':''}${J.ref?'📎 ':''}${esc(J.prompt)}</div>`:'')+`<div class="ovsb"><b>${esc(J.cmp_col||J.wf)}</b>${J.run_s?` · ${Math.round(J.run_s)} 秒`:''}<span class="cstar">${[1,2,3,4,5].map(k=>`<i data-ok="${k}" class="${J.vote>=k?'on':''}">★</i>`).join('')}</span></div>`;
  b.onclick=e=>{if(e.target.closest('[data-ovpt]')){LS.set('gprompt',J.prompt);const g=$('#gp');if(g)g.value=J.prompt;try{navigator.clipboard&&navigator.clipboard.writeText(J.prompt)}catch(_){}toast('✔ 這句填進提示詞了（也複製了）',2000);return}   // V0.3.01
    const x=e.target.closest('[data-ok]');if(x)ovVote(J,+x.dataset.ok===J.vote?0:+x.dataset.ok)}}
async function ovVote(J,v){await api('/api/cmp',{a:'vote',id:J.id,v});J.vote=v;ovStars(J);CLAST='';toast(v?'★'.repeat(v):'清掉分數',900)}
addEventListener('keydown',e=>{if($('#ov').style.display!=='flex'||!OVCUR||/INPUT|TEXTAREA|SELECT/.test(e.target.tagName||''))return;if(!/^[0-5]$/.test(e.key))return;
  const J=(CUR==='cmp'?CJ:GJ.concat(HJ)).find(x=>x.id===+OVCUR.dataset.id);if(J){e.preventDefault();ovVote(J,+e.key)}});
// V0.4.50 ⇆ 影片前後比：原影片和結果疊在一起（拉桿往右到底＝只看原本、往左到底＝只看新的），或並排兩支；一起播、一起停、一起拉進度
const vcSrc=j=>(j.imgs&&j.imgs.length?j.imgs:[j.img]).find(x=>ISV(x))||'';
function vcOpen(ua,ub,id){let ov=$('#vcOv');if(!ov){ov=document.createElement('div');ov.id='vcOv';ov.style.cssText='position:fixed;inset:0;z-index:10060;background:#000;display:flex;flex-direction:column;color:#fff';document.body.appendChild(ov)}ov.style.display='flex';
  let M=LS.get('vcm','ov'),P=50,snd=LS.get('vcsnd','b'),raf=0;
  ov.innerHTML=`<div class="row" style="padding:8px;gap:6px;align-items:center;flex-wrap:wrap"><b style="flex:1">⇆ 影片前後比 #${id||''}</b><button class="pill" data-vm="ov">⇆ 疊在一起</button><button class="pill" data-vm="sb">▥ 並排</button><button class="pill" id="vcS"></button><button class="pill" id="vcX">✕</button></div>
  <div id="vcSt" style="flex:1;min-height:0;display:flex;align-items:center;justify-content:center;position:relative;overflow:hidden"></div>
  <div style="padding:8px 10px calc(10px + env(safe-area-inset-bottom))"><div id="vcQ" class="row" style="gap:6px;justify-content:center;margin-bottom:6px"><button class="pill" data-vp="100">只看原本</button><button class="pill" data-vp="50">各一半</button><button class="pill" data-vp="0">只看新的</button></div>
    <div class="row" style="gap:8px;align-items:center"><button class="pill" id="vcP" style="min-width:52px">▶</button><input type="range" id="vcT" min="0" max="1000" value="0" style="flex:1"><span id="vcTm" class="mu" style="font-size:12px;min-width:74px;text-align:right">0.0 / 0.0</span><button class="pill" id="vcR">1×</button></div></div>`;
  const st=$('#vcSt'),va=document.createElement('video'),vb=document.createElement('video');
  [va,vb].forEach(v=>{v.playsInline=true;v.loop=false;v.preload='auto';v.setAttribute('playsinline','')});va.src=ua;vb.src=ub;
  const lab=(t,side)=>`<span style="position:absolute;top:8px;${side}:8px;background:rgba(0,0,0,.55);padding:2px 8px;border-radius:8px;font-size:12px;pointer-events:none">${t}</span>`;
  const mute=()=>{va.muted=snd!=='a';vb.muted=snd!=='b';$('#vcS').textContent=snd==='a'?'🔊 原本的聲音':snd==='b'?'🔊 新的聲音':'🔇 靜音'};
  const lay=()=>{cancelAnimationFrame(raf);st.innerHTML='';$$('[data-vm]',ov).forEach(b=>b.classList.toggle('acc',b.dataset.vm===M));$('#vcQ').style.visibility=M==='ov'?'':'hidden';
    if(M==='ov'){const box=document.createElement('div');box.style.cssText='position:relative;touch-action:none;max-width:100%;max-height:100%';
      const fit=()=>{const w=vb.videoWidth||9,h=vb.videoHeight||16,k=Math.min(st.clientWidth/w,st.clientHeight/h);box.style.width=Math.floor(w*k)+'px';box.style.height=Math.floor(h*k)+'px'};
      vb.style.cssText='position:absolute;inset:0;width:100%;height:100%;object-fit:fill';va.style.cssText='position:absolute;inset:0;width:100%;height:100%;object-fit:fill';
      const ln=document.createElement('div');ln.style.cssText='position:absolute;top:0;bottom:0;width:3px;margin-left:-1px;background:#fff;box-shadow:0 0 6px #000;pointer-events:none';
      const kn=document.createElement('div');kn.style.cssText='position:absolute;top:50%;width:34px;height:34px;margin:-17px 0 0 -17px;border-radius:50%;background:#fff;color:#000;display:flex;align-items:center;justify-content:center;font-weight:900;pointer-events:none';kn.textContent='⇆';
      box.append(vb,va,ln,kn);box.insertAdjacentHTML('beforeend',lab('原本','left')+lab('新的','right'));st.append(box);
      const set=p=>{P=Math.max(0,Math.min(100,p));va.style.clipPath=`inset(0 ${100-P}% 0 0)`;ln.style.left=kn.style.left=P+'%'};set(P);VC_SET=set;
      let dr=false;const at=e=>{const r=box.getBoundingClientRect();set((e.clientX-r.left)/r.width*100)};
      box.onpointerdown=e=>{dr=true;box.setPointerCapture(e.pointerId);at(e)};box.onpointermove=e=>{if(dr)at(e)};box.onpointerup=box.onpointercancel=()=>dr=false;
      if(vb.readyState>=1)fit();vb.onloadedmetadata=fit;addEventListener('resize',fit)}
    else{const land=(vb.videoWidth||9)>(vb.videoHeight||16)&&innerWidth<innerHeight;st.style.flexDirection=land?'column':'row';
      [[va,'原本'],[vb,'新的']].forEach(([v,t])=>{const c=document.createElement('div');c.style.cssText='position:relative;flex:1;min-width:0;min-height:0;height:100%;display:flex;align-items:center;justify-content:center';
        v.style.cssText='max-width:100%;max-height:100%;width:100%;height:100%;object-fit:contain;clip-path:none';c.append(v);c.insertAdjacentHTML('beforeend',lab(t,'left'));st.append(c)})}
    tick()};
  let VC_SET=null;const fmt=x=>(x||0).toFixed(1);
  const tick=()=>{const d=vb.duration||0;if(d){if(!$('#vcT').dataset.drag)$('#vcT').value=Math.round(vb.currentTime/d*1000);$('#vcTm').textContent=`${fmt(vb.currentTime)} / ${fmt(d)}`}
    const ta=Math.min(vb.currentTime,(va.duration||1e9)-0.05);if(va.readyState>=2&&Math.abs(va.currentTime-ta)>(vb.paused?0.03:0.12))va.currentTime=Math.max(0,ta);   // 新的當主：原本的跟著它的時間
    if(!vb.paused&&va.paused&&vb.currentTime<(va.duration||0))va.play().catch(()=>{});raf=requestAnimationFrame(tick)};
  const play=()=>{if(vb.paused){if(vb.ended||vb.currentTime>=(vb.duration||0)-0.05)vb.currentTime=0;vb.play().catch(()=>{});va.play().catch(()=>{})}else{vb.pause();va.pause()}};
  vb.onplay=()=>$('#vcP').textContent='⏸';vb.onpause=()=>{$('#vcP').textContent='▶';va.pause()};vb.onended=()=>{va.pause();$('#vcP').textContent='▶'};
  $('#vcP').onclick=play;$('#vcT').oninput=e=>{e.target.dataset.drag=1;const d=vb.duration||0;vb.currentTime=d*e.target.value/1000;va.currentTime=Math.min(vb.currentTime,(va.duration||1e9)-0.05)};$('#vcT').onchange=e=>delete e.target.dataset.drag;
  $('#vcR').onclick=()=>{const r=vb.playbackRate===1?0.5:vb.playbackRate===0.5?0.25:1;vb.playbackRate=va.playbackRate=r;$('#vcR').textContent=r+'×'};
  $('#vcS').onclick=()=>{snd=snd==='b'?'a':snd==='a'?'':'b';LS.set('vcsnd',snd);mute()};mute();
  $$('[data-vm]',ov).forEach(b=>b.onclick=()=>{M=b.dataset.vm;LS.set('vcm',M);lay()});$$('[data-vp]',ov).forEach(b=>b.onclick=()=>VC_SET&&VC_SET(+b.dataset.vp));
  $('#vcX').onclick=()=>{cancelAnimationFrame(raf);va.pause();vb.pause();va.removeAttribute('src');vb.removeAttribute('src');va.load();vb.load();ov.style.display='none';ov.innerHTML=''};
  vb.addEventListener('loadedmetadata',()=>{if(M==='sb')lay()},{once:true});lay()}
async function gClick(e){{const fx=e.target.closest('[data-gexp]');if(fx&&!e.target.closest('button')){GEXP.add(+fx.dataset.gexp);GLAST='';gJobs();return}}const im=e.target.closest('img[data-big]');
  if(im){ovOpen(im);return}
  const b=e.target.closest('[data-g]');if(!b)return;const a=b.dataset.g,id=+b.dataset.id;
  if(a==='vcmp'){const J=GJ.concat(HJ).find(x=>x.id===id);if(J)vcOpen(IMGU('inputs/'+vcSrc(J)),IMGU(J.outs[0]),J.id);return}   // V0.4.50
  if(a==='fcopy'){const t=(e.target.closest('[data-t]')||{dataset:{}}).dataset.t+'｜V'+$('#ver').textContent.replace(/^V/,'');try{await navigator.clipboard.writeText(t);toast('複製好了，貼給 Claude 就可以',2500)}catch(_){prompt('長按全選複製',t)}return}
  if(a==='xp')return xpOpen(+id);
  if(a==='jlog'){const r=await fetch(U('/api/joblog',{id}),{headers:{'x-app-token':TOK}});if(!r.ok||/json/.test(r.headers.get('content-type')||'')){let m='沒有紀錄';try{m=(await r.json()).message||m}catch(_){}return toast(m,4000)}   // V0.4.33
    const b=await r.blob(),f=new File([b],`job_${id}.txt`,{type:'text/plain'});let cp=false;try{await navigator.clipboard.writeText(await b.text());cp=true}catch(_){}   // V0.4.54 先把文字複製起來：在聊天框直接貼上就有內容（分享框的「複製」只複製檔案，貼不出字）
    if(cp&&!confirm(`✔ #${id} 紀錄的文字已經複製好了，到聊天框直接貼上就可以。\n\n還要另外存成檔案／分享嗎？`))return;
    try{if(navigator.canShare&&navigator.canShare({files:[f]})){await navigator.share({files:[f],title:`#${id} 紀錄`});return}}catch(_){}
    const u=URL.createObjectURL(b),A=document.createElement('a');A.href=u;A.download=`job_${id}.txt`;document.body.appendChild(A);A.click();A.remove();setTimeout(()=>URL.revokeObjectURL(u),5000);return}
  if(a==='fill'){const J=GJ.concat(HJ).find(x=>x.id===id);if(J)gFill(J);return}
  if(a==='gohist'){CUR='hist';LS.set('tab','hist');tabs();show();scrollTo(0,0);return}   // V0.3.65 ✨剛做好 → 看全部
  if(a==='bench'){if(!confirm('用這張圖和提示詞，排一組速度測試？\n（GROK 改圖（INT8 快）、Qwen 2.1 Turbo 各跑一張比速度和畫質；同一個種子，每個模型先暖機一張；大約 5～10 分鐘）'))return;const r=await api(U('/api/bench',{id}),{});toast(r.message||'失敗',7000);return}
  if(a==='tocmp'){const J=GJ.concat(HJ).find(x=>x.id===id);if(!J)return;CI=[J.img];CF=[];LS.set('cmp_imgs',CI);LS.set('cmp_prompt',J.prompt||'');CUR='cmp';LS.set('tab','cmp');tabs();show();scrollTo(0,0);toast('已經把照片和提示詞帶過去了：勾想比的模型，按「開始比較」',3500);return}
  if(a==='vgif'){toast('轉 GIF 中（電腦上用 ffmpeg，幾秒鐘）…',30000);const x=await api('/api/gen_act',{a:'gif',id,f:b.dataset.v});if(!x.ok)return toast(x.message||'失敗',5000);
    const l=document.createElement('a');l.href=U('/api/img',{f:x.file,dl:1});l.download='';document.body.appendChild(l);l.click();l.remove();toast('✔ GIF 好了（在下載資料夾）',3000);return}   // V0.2.92
  if(a==='vnext'||a==='vlast'){toast('取最後一格中…',8000);try{const blob=await vLastFrame(IMGU(b.dataset.v));const r=await api('/api/gen_upload',await blob.arrayBuffer(),true);if(!r.ok)return toast(r.message||'失敗');
      GIMGS=[r.img];GFILES=[];LS.set('gimgs',GIMGS);
      if(a==='vnext'){const J=GJ.concat(HJ).find(x=>x.id===id),wn=J&&gModeOf(J.wf)==='vid'?J.wf:(GMODES[2][3].find(n=>GWFS.some(w=>w.name===n))||'');if(wn){LS.set('gwf',wn)}toast('⏭ 最後一格當開始畫面了：打下一段的動作，按開始',4000)}
      else{const ed=GMODES[0][3].find(n=>GWFS.some(w=>w.name===n));if(ed)LS.set('gwf',ed);toast('🖼 最後一格放進照片了，可以拿去改圖',3000)}
      if(CUR!=='gen'){CUR='gen';LS.set('tab','gen');tabs();show()}else{$('#gw').value=LS.get('gwf','');gWfInfo();gPrev()}scrollTo(0,0)}catch(e){toast('取不到最後一格：'+e,5000)}return}
  if(a==='fixm')return fixOpen(id);
  if(a==='low'){const J=GJ.concat(HJ).find(x=>x.id===id),w=J&&gLow(J.wf);if(w)gOtherGo(id,w);return}
  if(a==='other'){const J=GJ.concat(HJ).find(x=>x.id===id),OT=J&&gOther(J.wf);if(OT)gOtherGo(id,OT[0]);return}
  if(a==='interp'){const x=await api('/api/gen_act',{a:'interp',id,idx:+b.dataset.i||0});toast(x.ok?x.message:(x.message||'失敗'),4000);return}
  if(a==='cancelb'){gCancelMany(id);return}
  if(a==='restart'){const r=await api('/api/gen_act',{a:'restart',id});toast(r.message||'',4000);setTimeout(gJobs,1500);return}
  if(a==='cancel'&&!confirm('取消 #'+id+'？'))return;const r=await api('/api/gen_act',{a,id});toast(r.ok?'好了':(r.message||'失敗'));if(CUR==='gen')gJobs();else hLoad(true)}
// ---- ⇆ 對比：舊的（左）和新的（右）疊在一起，中間拉桿左右拉
function cmpShow(on,keep){$('#cmp').style.display=on?'block':'none';$('#ovi').style.display=on?'none':'';$('#ovc').textContent=on?'👁 看單張':'⇆ 對比';if(on){cmpFit();cmpSet(keep?CMPP:50)}}
function cmpFit(){const i=$('#cmpbi'),c=$('#cmp');const go=()=>{const w=i.naturalWidth||1,h=i.naturalHeight||1,mw=innerWidth*0.8,mh=innerHeight*0.78,k=Math.min(mw/w,mh/h);c.style.width=Math.round(w*k)+'px';c.style.height=Math.round(h*k)+'px'};
  if(i.complete&&i.naturalWidth)go();else i.onload=go}
function cmpSet(p){p=Math.max(0,Math.min(100,p));CMPP=p;$('#cmpb').style.clipPath=`inset(0 0 0 ${p}%)`;$('#cmpl').style.left=p+'%'}
(()=>{const c=$('#cmp');let drag=false;const at=e=>{const r=c.getBoundingClientRect();cmpSet((e.clientX-r.left)/r.width*100)};
  c.addEventListener('pointerdown',e=>{drag=true;c.setPointerCapture(e.pointerId);at(e)});c.addEventListener('pointermove',e=>{if(drag)at(e)});
  c.addEventListener('pointerup',()=>drag=false);c.addEventListener('pointercancel',()=>drag=false)})();
$('#ovc').onclick=()=>{const on=$('#cmp').style.display!=='block';LS.set('cmp',on);cmpShow(on)};
addEventListener('resize',()=>{if($('#cmp').style.display==='block')cmpFit()});
$('#ovx').onclick=()=>{$('#ov').style.display='none';if(CUR==='cmp')cRun()};
$('#ovp').onclick=e=>{e.stopPropagation();ovStep(-1)};$('#ovnx').onclick=e=>{e.stopPropagation();ovStep(1)};
$('#ovp2').onclick=e=>{e.stopPropagation();ovStep(-1)};$('#ovnx2').onclick=e=>{e.stopPropagation();ovStep(1)};
addEventListener('keydown',e=>{if($('#ov').style.display!=='flex'||/INPUT|TEXTAREA|SELECT/.test((e.target.tagName||'')))return;
  if(e.key==='ArrowLeft'){e.preventDefault();ovStep(-1)}else if(e.key==='ArrowRight'){e.preventDefault();ovStep(1)}else if(e.key==='Escape')$('#ov').style.display='none'});
(()=>{let x0=null,y0=0;const ov=$('#ov');ov.addEventListener('touchstart',e=>{if(e.target.closest('#cmp,button,a'))return x0=null;x0=e.touches[0].clientX;y0=e.touches[0].clientY},{passive:true});
  ov.addEventListener('touchend',e=>{if(x0===null)return;const dx=e.changedTouches[0].clientX-x0,dy=e.changedTouches[0].clientY-y0;x0=null;if(Math.abs(dx)>60&&Math.abs(dx)>Math.abs(dy)*1.5)ovStep(dx<0?1:-1);else if(dy>110&&Math.abs(dy)>Math.abs(dx)*1.5)$('#ovx').click()},{passive:true})})();   // V0.2.11 往下滑＝關掉（單手）
// V0.2.28 看大圖時點兩下：在點的地方放大 2.5 倍看細節（臉、手指、文字），再點兩下還原
(()=>{let lt=0;const zt=(el,x,y)=>{const r=el.getBoundingClientRect();if(el.classList.toggle('ovz')){el.style.transformOrigin=`${((x-r.left)/r.width*100).toFixed(1)}% ${((y-r.top)/r.height*100).toFixed(1)}%`}};
  ['#ovi','#cmp'].forEach(q=>{const el=$(q);if(!el)return;el.addEventListener('dblclick',e=>zt(el,e.clientX,e.clientY));
    el.addEventListener('touchend',e=>{const n=Date.now();if(n-lt<300&&e.changedTouches[0]){e.preventDefault();zt(el,e.changedTouches[0].clientX,e.changedTouches[0].clientY);lt=0}else lt=n},{passive:false})})})();

// ================= ▦ 合併（照 TikLive「截圖全覽」）：列×欄（剛好排滿的組合，也可以 1×N、N×1）、⇄ 對調、下面拉桿上下拖＝改每格比例（不是固定 9:16／16:9）、
// ▲▼ 每格裁切位置、⚙ 版面（每格下面顯示、間距可以負數重疊、誰疊誰）、⬇ 照畫面上的排版用原圖大小合成一張。每一組各自記住（這台手機）
const MGD={fy:0,gap:2,lab:'n',zh:'r',zv:'d',h:0,lay:null,opt:0};
function mgSt(b){return Object.assign({},MGD,LS.get('mg:'+b,{}))}
function mgSave(b,S){const o=Object.assign({},S);delete o.opt;LS.set('mg:'+b,o)}
function mgPairs(N){const P=[];for(let c=1;c<=N;c++){const r=Math.ceil(N/c);if(r*c===N)P.push([r,c])}
  if(P.length<=2&&N>3)for(let c=2;c<N;c++){const r=Math.ceil(N/c);if(r*c!==N&&r*c-N<c&&!P.some(p=>p[0]===r&&p[1]===c))P.push([r,c])}return P.sort((a,b)=>a[0]-b[0])}
function mgDefLay(N){const P=mgPairs(N),c0=Math.ceil(Math.sqrt(N));return P.reduce((a,x)=>Math.abs(x[1]-c0)<Math.abs(a[1]-c0)?x:a,P[0])}
function mgItems(b){return HJ.filter(x=>x.batch===b).sort((a,c)=>a.id-c.id).flatMap(x=>(x.outs||[]).filter(o=>!ISV(o)).map((o,i)=>({o,id:x.id,i,img:x.img})))}
function mgZ(S,c,r){return 1+(S.zv==='d'?r:500-r)*200+(S.zh==='r'?c:199-c)}
function mgVis(S,c,r,C,R,cw,th,gp){const x=c*(cw+gp),y=r*(th+gp);let vx=x,vw=cw,vy=y,vh=th;
  if(gp<0){if(S.zh==='r'){if(c<C-1)vw=cw+gp}else if(c>0){vx=x-gp;vw=cw+gp}if(S.zv==='d'){if(r<R-1)vh=th+gp}else if(r>0){vy=y-gp;vh=th+gp}}return {x:vx,y:vy,w:Math.max(8,vw),h:Math.max(8,vh)}}
function mgLabTxt(S,it,k){if(S.lab==='x')return '';if(S.lab==='f'){const m=/_f(\d{4,})\.\w+$/.exec(it.img||'');return m?'第 '+(+m[1])+' 格':'#'+it.id}return String(k+1)}
// V0.5.20 哪張顯卡做的：右下角圓圈數字，跟 App 圖示同一套（3060 橘 3、4080 紫 4）。舊紀錄不知道是哪台的不標
const GMARK={'1060':['1','#45d483'],'3060':['3','#ff8a3d'],'4080':['4','#b48cff']},gMark=g=>{const m=GMARK[g];return m?`<i class="g" style="background:${m[1]}" title="${g}">${m[0]}</i>`:''};
/* V0.5.01 🧱 瀑布流：整批照每張原本的長寬排，直的就直的、橫的就橫的，不裁切。放大到 4K 的不另外佔一格，點下去看 4K 那張 */
function wfItems(b){const L=HJ.filter(x=>x.batch===b).sort((a,c)=>a.id-c.id),B=L.some(x=>!x.up&&!isMid(x))?L.filter(x=>!x.up&&!isMid(x)):L.some(x=>!x.up)?L.filter(x=>!x.up):L,K={};L.filter(x=>x.up&&x.state==='done'&&(x.outs||[]).length).forEach(x=>{try{const c=JSON.parse(x.chain||'{}');if(c.of)K[c.of+':'+(c.i||0)]=x.outs[0]}catch(e){}});
  return B.flatMap(x=>(x.outs||[]).filter(o=>!ISV(o)).map((o,i)=>({o,id:x.id,k4:K[x.id+':'+i]||'',r:x.out_w>0&&x.out_h>0?x.out_h/x.out_w:0,v:x.vote||0,g:x.gpu||''})))}
function wfMount(box){const b=+box.dataset.b,I=wfItems(b);box._W=I;
  box.innerHTML=`<div class="mgH"><b>🧱 瀑布流</b><span class="mu">${I.length} 張${I.some(x=>x.k4)?` · 4K ${I.filter(x=>x.k4).length} 張`:''}</span><span class="grow"></span><button class="pill" data-wf="-">欄 −</button><button class="pill" data-wf="+">欄 ＋</button><button class="pill" data-wf="mg">▦ 合併成一張</button></div><div class="wfB"></div>`;
  box.onclick=e=>{e.stopPropagation();const t=e.target.closest('[data-wf]'),g=e.target.closest('.wfI');
    if(t){if(t.dataset.wf==='mg'){LS.set('wfall',false);mgMount(box);return}const n=Math.max(1,Math.min(8,wfCols(box)+(t.dataset.wf==='+'?1:-1)));LS.set('wfcol',n);wfDraw(box,true);return}
    if(g){const it=box._W[+g.dataset.k],gd=box.closest('details.hgrp'),A=gd?[...gd.querySelectorAll('.job img[data-big]')]:[],im=(it.k4&&A.find(y=>y.dataset.big===it.k4))||A.find(y=>y.dataset.big===it.o);if(im)ovOpen(im)}};
  box._wc=0;wfDraw(box,true);try{box._ro&&box._ro.disconnect();box._ro=new ResizeObserver(()=>wfDraw(box));box._ro.observe(box)}catch(e){}}
function wfCols(box){const n=+LS.get('wfcol',0);return n>0?n:Math.max(2,Math.min(8,Math.round((box.clientWidth||340)/190)))}
function wfDraw(box,force){const h=box.querySelector('.wfB');if(!h)return;const C=wfCols(box);if(!force&&box._wc===C)return;box._wc=C;const H=Array(C).fill(0),L=Array.from({length:C},()=>[]);
  box._W.forEach((x,k)=>{const c=H.indexOf(Math.min(...H)),r=x.r||1.33;H[c]+=r+.03;L[c].push(`<div class="wfI" data-k="${k}"><img src="${IMGT(x.o)}" loading="lazy" ${x.r?`style="aspect-ratio:${(1/x.r).toFixed(4)}"`:''}><i>${k+1}</i>${gMark(x.g)}${x.k4?'<i class="k">4K</i>':''}${x.v?`<i class="v">★${x.v}</i>`:''}</div>`)});
  h.innerHTML=L.map(c=>`<div>${c.join('')}</div>`).join('')}
function mgMount(box){if(!box)return;if(LS.get('wfall',true)&&wfItems(+box.dataset.b).length>1)return wfMount(box);const b=+box.dataset.b,I=mgItems(b),N=I.length;if(N<2){box.remove();return}const S=mgSt(b);if(!S.lay||!mgPairs(N).some(p=>p[0]===S.lay[0]&&p[1]===S.lay[1]))S.lay=mgDefLay(N);
  if(S.lab==='n'&&!LS.get('mg:'+b,null)&&I.some(x=>/_f\d{4,}\./.test(x.img||'')))S.lab='f';box._S=S;box._I=I;
  box.innerHTML=`<div class="mgH"><b>▦ 合併</b><span class="mu mgInf"></span><span class="grow"></span><button class="pill" data-m="wf">🧱 瀑布流</button></div><div class="mgPg"><div class="mgGrid">${I.map((x,k)=>`<div class="mgG" data-k="${k}"><img src="${IMGU(x.o)}" loading="lazy"></div>`).join('')}</div></div>
   <div class="mgGrip" title="上下拖：改每格的比例（點兩下恢復原圖比例）"><i></i></div>
   <div class="mgTool"><span class="mgFy" title="每一格的裁切位置一起往上／往下（▲▼ 一次 5、▴▾ 一次 1）"><button data-m="up">▲</button><button data-m="up1">▴</button><em class="mgFyV"></em><button data-m="dn1">▾</button><button data-m="dn">▼</button></span>
   <button class="pill" data-m="swap" title="欄列對調">⇄</button><button class="pill" data-m="opt">⚙ 版面</button><span class="grow"></span><button class="pill acc" data-m="dl">⬇ 下載合併圖</button></div>
   <div class="mgLy"></div><div class="mgOpt" hidden></div>`;
  box.onclick=e=>mgClick(box,e);mgGrip(box);mgDraw(box);
  const im=box.querySelector('.mgG img');if(im&&!im.complete)im.addEventListener('load',()=>mgFit(box),{once:true});
  try{box._ro&&box._ro.disconnect();box._ro=new ResizeObserver(()=>mgFit(box));box._ro.observe(box.querySelector('.mgPg'))}catch(e){}}
function mgDraw(box){const S=box._S,N=box._I.length;
  box.querySelector('.mgLy').innerHTML='<span class="mu" style="align-self:center">排列（列×欄）</span>'+mgPairs(N).map(([r,c])=>`<button class="pill ${S.lay[0]===r&&S.lay[1]===c?'on':''}" data-ly="${r}x${c}">${r}×${c}${r*c>N?`（空 ${r*c-N}）`:''}</button>`).join('');
  const sg=(k,L)=>`<span class="seg2">${L.map(([v,t])=>`<button class="pill ${String(S[k])===String(v)?'on':''}" data-k="${k}" data-v="${v}">${t}</button>`).join('')}</span>`,hasF=box._I.some(x=>/_f\d{4,}\./.test(x.img||''));
  const o=box.querySelector('.mgOpt');o.hidden=!S.opt;o.innerHTML=`<div class="r"><b>每格下面</b>${sg('lab',[['n','編號'],...(hasF?[['f','第幾格']]:[]),['x','不顯示']])}</div>
   <div class="r"><b>間距</b><button class="pill" data-g="-5">−5</button><button class="pill" data-g="-1">−1</button><em style="font-style:normal;min-width:26px;text-align:center">${S.gap}</em><button class="pill" data-g="1">＋1</button><button class="pill" data-g="5">＋5</button><button class="pill" data-g="0r">預設</button><span class="mu">負數＝圖跟圖疊在一起</span></div>
   <div class="r"><b>左右疊</b>${sg('zh',[['r','右搭左'],['l','左搭右']])}</div><div class="r"><b>上下疊</b>${sg('zv',[['d','下搭上'],['u','上搭下']])}</div>`;
  box.querySelector('.mgFyV').textContent=(S.fy>0?'+':'')+S.fy;mgFit(box)}
// 排位置（照 TK snFit）：寬度填滿；高度＝拉桿拉的（每格比例跟著變），沒拉過＝原圖比例
function mgFit(box){const S=box._S,I=box._I,N=I.length,pg=box.querySelector('.mgPg'),g=box.querySelector('.mgGrid');if(!pg||!g)return;
  const C=Math.max(1,S.lay[1]),R=Math.max(1,Math.ceil(N/C)),gp=+S.gap||0,W=pg.clientWidth||300,cw=Math.max(8,(W-(C-1)*gp)/C);
  const im=box.querySelector('.mgG img'),nr=im&&im.naturalWidth?im.naturalHeight/im.naturalWidth:1;let th=cw*nr;
  if(S.h>0)th=Math.max(12,(S.h*W-(R-1)*gp)/R);box._cw=cw;box._th=th;
  const T=g.querySelectorAll('.mgG');T.forEach((el,i)=>{const c=i%C,r=Math.floor(i/C);el.style.left=c*(cw+gp)+'px';el.style.top=r*(th+gp)+'px';el.style.width=cw+'px';el.style.height=th+'px';el.style.zIndex=mgZ(S,c,r)});
  g.querySelectorAll('.mgLb').forEach(x=>x.remove());if(S.lab!=='x')I.forEach((it,i)=>{const c=i%C,r=Math.floor(i/C),v=mgVis(S,c,r,C,R,cw,th,gp),l=document.createElement('b');l.className='mgLb';l.textContent=mgLabTxt(S,it,i);l.style.left=(v.x+3)+'px';l.style.top=(v.y+v.h-3)+'px';g.appendChild(l)});
  const H=R*th+(R-1)*gp;g.style.width=W+'px';g.style.height=Math.max(0,H)+'px';pg.style.height=Math.max(0,H)+'px';g.style.setProperty('--mgfy',(50-S.fy)+'%');
  box.querySelector('.mgInf').textContent=`${N} 張 · ${R}×${C} · 每格 ${(cw/th>=1?(cw/th).toFixed(2)+'：1':'1：'+(th/cw).toFixed(2))}${S.h>0?'（拉過）':'（原圖比例）'}`}
function mgGrip(box){const gr=box.querySelector('.mgGrip'),pg=box.querySelector('.mgPg');let d=null;
  gr.onpointerdown=e=>{gr.setPointerCapture(e.pointerId);d={y:e.clientY,h:pg.getBoundingClientRect().height};gr.classList.add('on');e.preventDefault();e.stopPropagation()};
  gr.onpointermove=e=>{if(!d)return;const W=pg.clientWidth||300,h=Math.max(40,Math.min(W*6,d.h+e.clientY-d.y));box._S.h=h/W;mgFit(box)};
  gr.onpointerup=gr.onpointercancel=()=>{gr.classList.remove('on');if(d)mgSave(+box.dataset.b,box._S);d=null};
  gr.ondblclick=()=>{box._S.h=0;mgSave(+box.dataset.b,box._S);mgFit(box)}}
function mgClick(box,e){e.stopPropagation();const S=box._S,b=+box.dataset.b,x=e.target.closest('button,[data-k].mgG,.mgG');if(!x)return;
  if(x.classList.contains('mgG')){const it=box._I[+x.dataset.k],gd=box.closest('details.hgrp');const im=gd&&[...gd.querySelectorAll('.job img[data-big]')].find(y=>y.dataset.big===it.o);if(im)ovOpen(im);return}
  const m=x.dataset.m;if(m){if(m==='dl')return mgMerge(box);if(m==='wf'){LS.set('wfall',true);box.style.height='';return mgMount(box)}if(m==='swap')S.lay=[S.lay[1],S.lay[0]];else if(m==='opt')S.opt=!S.opt;else S.fy=Math.max(-50,Math.min(50,S.fy+({up:5,dn:-5,up1:1,dn1:-1})[m]));
    if(m==='swap'&&!mgPairs(box._I.length).some(p=>p[0]===S.lay[0]&&p[1]===S.lay[1]))S.lay=[S.lay[1],S.lay[0]];mgSave(b,S);mgDraw(box);return}
  if(x.dataset.ly){S.lay=x.dataset.ly.split('x').map(Number);mgSave(b,S);mgDraw(box);return}
  if(x.dataset.g){S.gap=x.dataset.g==='0r'?2:Math.max(-80,Math.min(40,S.gap+ +x.dataset.g));mgSave(b,S);mgDraw(box);return}
  if(x.dataset.k){S[x.dataset.k]=x.dataset.v;mgSave(b,S);mgDraw(box)}}
// ⬇ 合成一張（照 TK snMerge）：原圖大小、跟畫面上一樣的比例、間距、誰疊誰、▲▼、編號
async function mgMerge(box){const S=box._S,I=box._I,N=I.length,C=Math.max(1,S.lay[1]),R=Math.ceil(N/C),ratio=(box._th||1)/(box._cw||1);toast('合成中…',20000);
  const imgs=await Promise.all(I.map(x=>new Promise(res=>{const im=new Image();im.onload=()=>res(im);im.onerror=()=>res(null);im.src=IMGU(x.o)})));
  const nat=imgs.find(Boolean);if(!nat)return toast('✖ 讀不到圖');let tw=nat.naturalWidth||1024,k=tw/(box._cw||1),gs=(+S.gap||0)*k,th=Math.round(tw*ratio);
  let CW=C*tw+(C-1)*gs,CH=R*th+(R-1)*gs;const f=Math.min(1,16000/Math.max(CW,CH),Math.sqrt(120e6/(CW*CH)));if(f<1){tw*=f;th*=f;gs*=f;CW*=f;CH*=f}
  const cv=document.createElement('canvas');cv.width=Math.max(1,Math.round(CW));cv.height=Math.max(1,Math.round(CH));const g=cv.getContext('2d');g.fillStyle='#000';g.fillRect(0,0,cv.width,cv.height);
  imgs.map((im,i)=>({im,i,c:i%C,r:Math.floor(i/C)})).sort((a,b)=>mgZ(S,a.c,a.r)-mgZ(S,b.c,b.r)).forEach(({im,c,r})=>{if(!im)return;const x=c*(tw+gs),y=r*(th+gs),s=Math.max(tw/im.naturalWidth,th/im.naturalHeight),dw=im.naturalWidth*s,dh=im.naturalHeight*s;
    g.save();g.beginPath();g.rect(x,y,tw,th);g.clip();g.drawImage(im,x+(tw-dw)/2,y+(th-dh)*(50-S.fy)/100,dw,dh);g.restore()});
  if(S.lab!=='x')I.forEach((it,i)=>{const c=i%C,r=Math.floor(i/C),v=mgVis(S,c,r,C,R,tw,th,gs),tx=mgLabTxt(S,it,i),fs=Math.max(14,Math.round(Math.min(tw,th)*0.06));g.font=`700 ${fs}px system-ui,sans-serif`;
    const mw=g.measureText(tx).width+fs*0.8,bx=v.x+fs*0.3,by=v.y+v.h-fs*1.6;g.fillStyle='rgba(0,0,0,.55)';g.fillRect(bx,by,mw,fs*1.3);g.fillStyle='#fff';g.textBaseline='middle';g.fillText(tx,bx+fs*0.4,by+fs*0.65)});
  cv.toBlob(bl=>{if(!bl)return toast('✖ 合成失敗（圖太大）');const a=document.createElement('a');a.href=URL.createObjectURL(bl);a.download=`批量_${I[0].id}_${R}x${C}.jpg`;document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},4000);toast(`✔ 已合成 ${R}×${C}（${cv.width}×${cv.height}）`,3500)},'image/jpeg',0.92)}

// ================= 🎞 從影片挑格：在手機上直接播（不用先上傳整支影片），拉時間軸／±1 ±10 找格，選好的格子截成 JPG 加到照片
let FP=null;
function fpOpen(file){const v=$('#fpv');if(FP&&FP.url)URL.revokeObjectURL(FP.url);FP={file,url:URL.createObjectURL(file),fps:30,n:0,N:1,sel:[],busy:null,auto:false};
  $('#fpi').textContent=`${file.name} · ${fmtB(file.size)} · 讀取中…`;$('#fpsel').innerHTML='';fpOkBtn();$('#fpk').style.display='flex';v.src=FP.url;
  v.onloadedmetadata=async()=>{FP.fps=await fpDetect(v);FP.auto=FP.fps>0;if(!FP.fps)FP.fps=30;fpFpsSel();fpRange();fpGo(0)};
  v.onerror=()=>toast('這支影片手機瀏覽器播不了（可能是格式不支援），可以改在電腦版挑格',6000)}
// 每秒幾格：瀏覽器不直接說，播一小段看相鄰兩格差多少秒（requestVideoFrameCallback）
function fpDetect(v){return new Promise(res=>{if(!('requestVideoFrameCallback' in HTMLVideoElement.prototype))return res(0);const T=[];let done=false;
  const fin=()=>{if(done)return;done=true;v.pause();const D=[];for(let i=1;i<T.length;i++){const d=T[i]-T[i-1];if(d>0.001&&d<0.2)D.push(d)}if(!D.length)return res(0);D.sort((a,b)=>a-b);const f=1/D[0];
    const C=[23.976,24,25,29.97,30,48,50,59.94,60,90,120];res(C.reduce((a,b)=>Math.abs(b-f)<Math.abs(a-f)?b:a))};
  const cb=(_n,m)=>{T.push(m.mediaTime);if(T.length>=14)fin();else v.requestVideoFrameCallback(cb)};v.requestVideoFrameCallback(cb);v.muted=true;v.play().catch(()=>fin());setTimeout(fin,2500)})}
function fpFpsSel(){const C=[23.976,24,25,29.97,30,50,59.94,60,120];if(!C.includes(FP.fps))C.push(FP.fps);
  $('#fpfps').innerHTML=C.map(x=>`<option value="${x}" ${x===FP.fps?'selected':''}>${x}</option>`).join('');$('#fpfn').textContent=FP.auto?'（自動偵測）':'（偵測不到，先當 30；不對可以改）';
  $('#fpfps').onchange=()=>{const t=(FP.n+0.5)/FP.fps;FP.fps=+$('#fpfps').value;FP.auto=false;$('#fpfn').textContent='（手動）';fpRange();fpGo(Math.floor(t*FP.fps))}}
function fpRange(){const v=$('#fpv');FP.N=Math.max(1,Math.round((v.duration||0)*FP.fps));$('#fpr').max=FP.N-1;
  $('#fpi').textContent=`${FP.file.name} · ${fmtB(FP.file.size)} · 共 ${FP.N} 格 · ${(v.duration||0).toFixed(1)} 秒 · ${v.videoWidth}×${v.videoHeight}`}
// 跳到第 n 格：拖很快時只跳最後一個位置（等上一個跳完再跳）
function fpGo(n){n=Math.max(0,Math.min(FP.N-1,Math.round(n)));FP.n=n;$('#fpr').value=n;$('#fpn').textContent=n;const t=(n+0.5)/FP.fps;
  $('#fpt').textContent=`${Math.floor(t/60)}:${(t%60).toFixed(2).padStart(5,'0')} ／ 共 ${FP.N} 格`;$$('#fpsel .fc').forEach(x=>x.classList.toggle('cur',+x.dataset.n===n));
  const v=$('#fpv');FP.want=n;if(FP.busy)return FP.busy;
  return FP.busy=new Promise(res=>{const step=()=>{const w=FP.want;v.onseeked=()=>{if(FP.want!==w)step();else{FP.busy=null;res(w)}};v.pause();v.currentTime=(w+0.5)/FP.fps};step()})}
async function fpAdd(){if(FP.busy)await FP.busy;const n=FP.n;if(FP.sel.some(x=>x.n===n))return toast(`第 ${n} 格已經選了`);
  const v=$('#fpv'),c=document.createElement('canvas');c.width=v.videoWidth;c.height=v.videoHeight;c.getContext('2d').drawImage(v,0,0,c.width,c.height);
  const blob=await new Promise(r=>c.toBlob(r,'image/jpeg',0.93));if(!blob)return toast('這一格截不到');
  FP.sel.push({n,blob,u:URL.createObjectURL(blob)});FP.sel.sort((a,b)=>a.n-b.n);fpSelDraw();toast(`✔ 選了第 ${n} 格（共 ${FP.sel.length} 格）`,1200)}
function fpSelDraw(){$('#fpsel').innerHTML=FP.sel.map(x=>`<div class="fc ${x.n===FP.n?'cur':''}" data-n="${x.n}"><img src="${x.u}"><i data-x="${x.n}">✕</i>${x.n}</div>`).join('')||'<span class="mu">還沒選</span>';fpOkBtn()}
function fpOkBtn(){const n=FP?FP.sel.length:0;const b=$('#fpok');b.disabled=!n;b.textContent=n?`✔ 加到照片（${n} 張）`:'✔ 加到照片'}
function fpClose(){$('#fpk').style.display='none';const v=$('#fpv');v.pause();v.removeAttribute('src');v.load();if(FP&&FP.url)URL.revokeObjectURL(FP.url)}
$('#fpr').oninput=()=>fpGo(+$('#fpr').value);
$('#fpk').querySelector('.fpb').onclick=e=>{const b=e.target.closest('[data-d]');if(b&&FP)fpGo(FP.n+ +b.dataset.d)};
$('#fpadd').onclick=fpAdd;$('#fpx').onclick=()=>{if(FP&&FP.sel.length&&!confirm('已選的格子不要了？'))return;fpClose()};
$('#fpsel').onclick=e=>{const x=e.target.closest('[data-x]');if(x){FP.sel=FP.sel.filter(s=>s.n!==+x.dataset.x);fpSelDraw();return}const c=e.target.closest('[data-n]');if(c)fpGo(+c.dataset.n)};
$('#fpok').onclick=()=>{if(!FP||!FP.sel.length)return;const base=FP.file.name.replace(/\.[^.]+$/,'');
  const F=FP.sel.map(x=>{const f=new File([x.blob],`${base}_f${String(x.n).padStart(4,'0')}.jpg`,{type:'image/jpeg'});f._tag='f'+String(x.n).padStart(4,'0');return f});
  if(CUR==='cmp'){CF=CF.concat(F);const k=F.length;fpClose();cPrev();return toast(`✔ 加了 ${k} 張`)}
  GFILES=GFILES.concat(F);const k=F.length;fpClose();gPrev();toast(`✔ 加了 ${k} 張（第 ${FP.sel.map(x=>x.n).join('、')} 格），現在共 ${GIMGS.length+GFILES.length} 張`,3500)};
addEventListener('keydown',e=>{if(!FP||$('#fpk').style.display!=='flex'||/INPUT|TEXTAREA|SELECT/.test(e.target.tagName||'')&&e.target.id!=='fpr')return;
  if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();fpGo(FP.n+(e.key==='ArrowLeft'?-1:1)*(e.shiftKey?10:1))}else if(e.key==='Enter'){e.preventDefault();fpAdd()}});$('#ov').onclick=e=>{if(e.target.id==='ov')$('#ov').style.display='none'};

// ================= 📜 歷史：全部跑過的（搜尋、篩選、照日期收摺、精簡模式、隱藏、刪除到回收桶、一次選很多筆）
let HJ=[],HOFF=0,HTOT=0,HVIEW=LS.get('hview',''),HSEL=null;
const hBtns=v=>v==='trash'?'<button class="pill" data-h="restore">↩ 還原</button><button class="pill er" data-h="purge">永久刪除</button>'
  :(v==='hidden'?'<button class="pill" data-h="unhide">👁 取消隱藏</button>':'<button class="pill" data-h="hide">🙈 隱藏</button>')+'<button class="pill er" data-h="del">🗑 刪除</button>';
const HACT={hide:'隱藏',unhide:'取消隱藏',del:'刪除（放進回收桶，30 天內可以還原）',restore:'還原',purge:'永久刪除（檔案真的刪掉，不能還原）'};
const hDay=t=>{const d=new Date(t*1000);return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')};
function hRender(){const shut=LS.get('hshut',{}),G=[];HJ.forEach(x=>{const k=hDay(x.t);let g=G.find(y=>y.k===k);if(!g)G.push(g={k,L:[]});g.L.push(x)});
  const today=hDay(Date.now()/1000),wk=['日','一','二','三','四','五','六'];
  $('#hl').innerHTML=G.map(g=>{const d=new Date(g.k+'T00:00:00');const nm=g.k===today?'今天':`${d.getMonth()+1}/${d.getDate()}（${wk[d.getDay()]}）`;
    return `<details class="hday" data-day="${g.k}" ${shut[g.k]?'':'open'}><summary><b>${nm}</b> <span class="mu">${hUnits(g.L).length} 筆</span></summary><div class="hdg">${hUnits(g.L).map(u=>u.length>1?hGroup(u):gCard(u[0],HVIEW||true)).join('')}</div></details>`}).join('')
    ||`<div class="gempty" style="padding:26px 0"><div style="font-size:30px">${HVIEW==='trash'?'🗑':HVIEW==='hidden'?'🙈':'🔍'}</div><b>${HVIEW==='trash'?'回收桶是空的':HVIEW==='hidden'?'沒有隱藏的紀錄':($('#hq')&&$('#hq').value||$('#hs')&&$('#hs').value||$('#hw')&&$('#hw').value)?'沒有符合的紀錄':'還沒有紀錄'}</b>${HVIEW?'':`<div class="mu">${($('#hq')&&$('#hq').value)?'換個關鍵字，或按「✕ 清除」':'到「🎨 生圖」做第一張，做好會出現在這裡'}</div>`}</div>`;
  $$('#hl details.hday').forEach(d=>d.ontoggle=()=>{const o=LS.get('hshut',{});if(d.open)delete o[d.dataset.day];else o[d.dataset.day]=1;LS.set('hshut',o)});
  $$('#hl details.hgrp').forEach(d=>{d.ontoggle=()=>{const o=LS.get('hgopen',{});if(d.open){o[d.dataset.b]=1;mgMount(d.querySelector('.mg'))}else delete o[d.dataset.b];LS.set('hgopen',o)};if(d.open)mgMount(d.querySelector('.mg'))});hSelBar()}
// 同一批（一次送出的批量照片、影片挑的好幾格）→ 一組：預設收起來；點開第一個是「合併」（照 TikLive 截圖全覽），下面是每一張
function hUnits(L){const U=[],M={};L.forEach(x=>{if(x.batch>0&&HVIEW!=='star'){if(M[x.batch])return M[x.batch].push(x);M[x.batch]=[x];U.push(M[x.batch])}else U.push([x])});
  U.forEach(u=>u.sort((a,b)=>a.id-b.id));return U}
const isMid=x=>x.state==='done'&&/"two": ?1\b/.test(x.chain||'');   // V0.5.20 分兩步的第一步（只換好衣服的那張）：做完就由第二步那張算
function hGroup(u){const b=u[0].batch,open=LS.get('hgopen',{})[b],P=u.some(x=>!x.up&&!isMid(x))?u.filter(x=>!x.up&&!isMid(x)):u.some(x=>!x.up)?u.filter(x=>!x.up):u,K4=P===u?[]:u.filter(x=>x.up),GN=Object.keys(GMARK).map(g=>[g,P.filter(x=>x.state==='done'&&x.gpu===g).length]).filter(x=>x[1]),ok=P.filter(x=>x.state==='done').length,bad=u.filter(x=>x.state==='fail').length,run=P.filter(x=>x.state==='run'||x.state==='wait').length,k4=K4.filter(x=>x.state==='done').length;   // V0.5.01 照照片算：放大到 4K 是同一張的第二步，不另外算
  const O=u.flatMap(x=>(x.outs||[]).filter(o=>!ISV(o))),ids=u.map(x=>x.id).join(','),sel=HSEL&&u.every(x=>HSEL.has(x.id));
  const tm=new Date(u[0].t*1000).toLocaleString('zh-TW',{month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'});
  return `<details class="hgrp" data-b="${b}" ${open?'open':''}><summary><div class="gT">${HSEL?`<input type="checkbox" class="hck" data-gck="${ids}" ${sel?'checked':''}>`:''}<b>${new Set(P.map(x=>x.wf)).size>1&&P.every(x=>BIG.some(b=>b[0]===x.wf))?`🔁 兩個流程 ${P.length} 張`:P.every(x=>ISV((x.outs||[])[0]||''))&&new Set(P.map(x=>x.img)).size>1&&new Set(P.map(x=>x.prompt)).size>1&&new Set(P.map(x=>x.wf)).size===1?`🎞 長片 ${P.length} 段`:new Set(P.map(x=>x.prompt)).size>1&&new Set(P.map(x=>x.img)).size===1?`📝 ${new Set(P.map(x=>x.prompt)).size} 種寫法 ${P.length} 張`:`📚 批量 ${P.length} 張`}</b>
   <span style="color:var(--green);font-weight:800">${ok?'✔ '+ok:''}</span>${GN.length?`<span class="gcntg">（${GN.map(([g,n])=>`${gMark(g)} ${n} 張`).join('、')}）</span>`:''}${bad?`<span style="color:var(--red);font-weight:800">✖ ${bad}</span>`:''}${run?`<span style="color:var(--orange);font-weight:800">⏳ ${run}</span>`:''}${K4.length?`<span class="mu" style="font-weight:700">4K ✔ ${k4}</span>`:''}<span class="grow"></span><span class="mu">#${u[0].id}～#${u[u.length-1].id} · ${tm}</span></div>
   <div class="mu clamp">${esc(u[0].prompt||'（沒有提示詞）')}</div><div class="gS">${O.slice(0,10).map(o=>`<img src="${IMGT(o)}" loading="lazy">`).join('')}${O.length>10?`<span class="mu">+${O.length-10}</span>`:''}</div></summary>
   <div class="gB">${HVIEW==='trash'?'':`<div class="row" style="margin:0 0 4px"><span class="mu">整批：</span>${hBtns(HVIEW).replace(/data-h=/g,'data-hg="'+ids+'" data-h2=')}${u.filter(x=>x.state==='done').length>1?`<a class="pill" href="${U('/api/zip',{ids:u.filter(x=>x.state==='done').map(x=>x.id).join(',')})}" download>⬇ 整組 zip</a>`:''}${O.length?`<button class="pill" data-shk="${esc(O.join('|'))}">📁 整批存到共用</button>`:''}${u.some(x=>/#00FF00/i.test(x.prompt||'')&&x.state==='done')?`<button class="pill" data-hkey="${u.filter(x=>/#00FF00/i.test(x.prompt||'')&&x.state==='done').map(x=>x.id).join(',')}">⬇ 全部存透明 PNG</button>`:''}${HVIEW!=='trash'&&u.some(x=>x.vote>0)&&u.some(x=>!x.vote&&x.state==='done')?`<button class="pill" data-hg="${u.filter(x=>!x.vote&&x.state!=='run'&&x.state!=='wait').map(x=>x.id).join(',')}" data-h2="del" title="沒打星星的放進回收桶（30 天內可以還原）">🧹 只留有打星的（刪 ${u.filter(x=>!x.vote&&x.state!=='run'&&x.state!=='wait').length} 張）</button>`:''}</div>`}
   ${u.some(x=>/^🔬/.test(x.src||''))?benchTable(u):''}${u[0].cmp?`<button class="pill acc" data-gocmp="${u[0].cmp}" style="margin:2px 0 8px">🧪 到比較頁看結果表（比較 #${u[0].cmp}）</button>`:O.length>1?`<div class="mg" data-b="${b}"></div>`:''}${u.map(x=>gCard(x,HVIEW||true)).join('')}</div></details>`}
function benchTable(u){const R=u.filter(x=>x.state==='done'&&x.run_s>0&&!/暖機/.test(x.src)).sort((a,b)=>a.run_s-b.run_s);
  return `<div class="mg" style="padding:8px"><b>🔬 測速結果</b>（暖機那張不算；同一個種子，可以點下面每張比畫質）<table style="width:100%;margin-top:6px;font-size:13px;border-collapse:collapse">${R.map((x,i)=>`<tr style="border-top:1px solid var(--tabline)"><td style="padding:4px 0">${i?'':'🏆 '}${esc(x.src.replace('🔬 ',''))}</td><td style="text-align:right;font-weight:800">${x.run_s.toFixed(0)} 秒</td><td class="mu" style="padding-left:8px">${esc(x.pbrief||'')}</td></tr>`).join('')||'<tr><td class="mu">還在跑…</td></tr>'}</table></div>`}
async function hLoad(reset){if(reset){HOFF=0;HJ=[]}hModeBar();const hm=LS.get('hmode','');const q={q:$('#hq').value.trim(),state:$('#hs').value,wf:hm?(GMODES.find(m=>m[0]===hm)||[0,0,0,[]])[3].join('|'):$('#hw').value,offset:HOFF,limit:30,view:HVIEW};{const n=[q.q,q.state,q.wf].filter(Boolean).length,f=$('#hfn'),cb=$('#hclr');if(cb)cb.style.display=n?'':'none';if(f)f.textContent=n?`（用了 ${n} 個條件）`:'';}
  const r=await api(U('/api/gen_hist',q));if(!r.ok)return toast(r.message||'讀不到');GOFF=(r.now||Date.now()/1000)-Date.now()/1000;
  HJ=HJ.concat(r.rows||[]);HOFF+=(r.units!=null?r.units:(r.rows||[]).length);HTOT=r.total;const c=r.counts||{};
  if(reset){const cur=$('#hw').value;$('#hw').innerHTML='<option value="">全部流程</option>'+(r.wfs||[]).map(w=>`<option ${w===cur?'selected':''}>${esc(w)}</option>`).join('')}
  $('#hvw').innerHTML=[['','全部'],['star',`⭐ 高分 ${c.star||0}`],['hidden',`🙈 已隱藏 ${c.hidden||0}`],['trash',`🗑 回收桶 ${c.trash||0}`]].map(([k,n])=>`<button data-v="${k}" class="${k===HVIEW?'on':''}">${n}</button>`).join('');
  $('#hn').textContent=`共 ${HTOT} 筆`;$('#hm').style.display=HOFF<HTOT?'':'none';
  $('#htip').textContent=HVIEW==='star'?'你打 4～5 星的結果（點圖放大可以打分數，電腦按 1～5）':HVIEW==='trash'?`放在回收桶 ${30} 天後會自動永久刪除；還原會把檔案搬回去`:HVIEW==='hidden'?'隱藏的紀錄不會出現在「全部」，檔案和時間統計都還在':'';hRender()}
function hSelBar(){let b=$('#hsb');document.body.classList.toggle('hsel',!!HSEL);if(!HSEL){if(b)b.remove();return}if(!b){b=document.createElement('div');b.id='hsb';document.body.appendChild(b)}
  b.innerHTML=`<span><b>已選 ${HSEL.size} 筆</b></span><button class="pill" data-s="all">全選</button>${HSEL.size===2?'<button class="pill acc" data-s="vs">🆚 比這兩張</button>':''}${HVIEW==='trash'?'':'<button class="pill" data-s="dl">⬇ 下載</button>'}${HVIEW==='trash'?'':'<button class="pill" data-s="tpl" title="把勾的這幾筆的提示詞存成一篇「📚 整篇範本」（每筆一段）">📚 存成範本</button>'}${hBtns(HVIEW).replace(/data-h=/g,'data-hs=')}<button class="pill" data-s="off">✕ 結束選取</button>`;
  b.onclick=async e=>{const x=e.target.closest('button');if(!x)return;if(x.dataset.s==='off'){HSEL=null;hRender();$('#hsel').classList.remove('on');return}
    if(x.dataset.s==='vs'){const [a,b2]=HJ.filter(j=>HSEL.has(j.id)).sort((p,q)=>p.id-q.id);const oa=(a.outs||[]).find(o=>!ISV(o)),ob=(b2.outs||[]).find(o=>!ISV(o));if(!oa||!ob)return toast('兩筆都要有圖片結果');
      const im=document.querySelector(`#hl img[data-big="${CSS.escape(ob)}"]`);if(!im)return toast('先把那一組展開');ovOpen(im);$('#cmpa').src=IMGU(oa);$('#cmp .cl').textContent='#'+a.id;$('#cmp .cr').textContent='#'+b2.id;cmpShow(true);return}
    if(x.dataset.s==='all'){HJ.forEach(j=>{if(j.state!=='run'&&j.state!=='wait')HSEL.add(j.id)});hRender();return}
    if(x.dataset.s==='tpl'){const P=[...new Set(HJ.filter(j=>HSEL.has(j.id)).sort((p,q)=>p.id-q.id).map(j=>(j.prompt||'').trim()).filter(Boolean))];if(!P.length)return toast('勾的紀錄沒有提示詞');   // V0.3.49 好的提示詞存起來下次用
      if(!PKL)await pkLoad();const r=await pkAsk(`把 ${P.length} 段提示詞存成範本：標題`,P[0].slice(0,16),[['💾 存','g'],['取消']]);if(r.i!==0)return;
      PKT.docs.unshift({id:pkId(),title:r.v.trim()||P[0].slice(0,16),text:P.join('\n\n'),t:Date.now()/1000});await pkSave();toast(`📚 存好了（${P.length} 段）：生圖頁「📚 範本」點一下就帶回來`,4000);return}
    if(x.dataset.s==='dl'){const O=HJ.filter(j=>HSEL.has(j.id)).flatMap(j=>j.outs||[]);if(!O.length)return toast('勾的紀錄沒有結果檔');
      if(O.length>2){const a=document.createElement('a');a.href=U('/api/zip',{ids:HJ.filter(j=>HSEL.has(j.id)).map(j=>j.id).join(',')});a.download='';document.body.appendChild(a);a.click();a.remove();toast(`⬇ ${O.length} 個打包成一個 zip 下載`,3000);return}
      if(O.length>1&&!confirm(`下載 ${O.length} 個檔案？（瀏覽器第一次可能會問「允許下載多個檔案」，按允許）`))return;
      for(let i=0;i<O.length;i++){const a=document.createElement('a');a.href=U('/api/img',{f:O[i],dl:1});a.download='';document.body.appendChild(a);a.click();a.remove();toast(`⬇ 下載 ${i+1}／${O.length}`);await new Promise(r=>setTimeout(r,700))}return}
    const a=x.dataset.hs;if(!a)return;if(!HSEL.size)return toast('先勾要處理的紀錄');await hAct(a,[...HSEL])}}
async function hAct(a,ids){if((a==='del'||a==='purge')&&!confirm(`${HACT[a]}：${ids.length} 筆？`))return;
  const r=await api('/api/hist_act',{a,ids});toast(r.ok?`✔ ${HACT[a].replace(/（.*/,'')} ${r.n} 筆`+(a==='del'&&r.n<ids.length?`（${ids.length-r.n} 筆還在跑／排隊，先取消）`:''):(r.message||'失敗'),3500);if(HSEL)HSEL.clear();hLoad(true)}
async function hClick(e){const gc=e.target.closest('[data-gocmp]');if(gc){CRUN=+gc.dataset.gocmp;LS.set('cmp_run',CRUN);CUR='cmp';LS.set('tab','cmp');tabs();show();setTimeout(()=>{const m=$('#cmx');if(m)m.scrollIntoView()},800);return}
const ck=e.target.closest('[data-ck]');if(ck){const id=+ck.dataset.ck;ck.checked?HSEL.add(id):HSEL.delete(id);hSelBar();return}
  const gk=e.target.closest('[data-gck]');if(gk){gk.dataset.gck.split(',').forEach(i=>gk.checked?HSEL.add(+i):HSEL.delete(+i));hRender();return}
  const hk=e.target.closest('[data-hkey]');if(hk){const ids=hk.dataset.hkey.split(',').map(Number);for(const id of ids){const J=HJ.find(x=>x.id===id);if(J&&J.outs&&J.outs[0]){await gKeyOut(IMGU(J.outs[0]),id);await new Promise(r=>setTimeout(r,400))}}return}   // V0.2.98 貼圖組一次全部去背
  const hg=e.target.closest('[data-hg]');if(hg){hAct(hg.dataset.h2,hg.dataset.hg.split(',').map(Number));return}
  if(e.target.closest('.mg'))return;
  const h=e.target.closest('[data-h]');if(h){const c=h.closest('[data-jid]');if(c)hAct(h.dataset.h,[+c.dataset.jid]);return}
  if($('#hl').classList.contains('compact')&&!e.target.closest('button,a,img,video,input,summary')){const c=e.target.closest('.job');if(c){c.classList.toggle('open');return}}
  gClick(e)}
async function hStats(){const r=await api('/api/gen_stats');const S=r.stats||[];
  $('#hst').innerHTML=S.length?S.map(s=>`<div class="it"><div class="row"><b class="grow">${esc(s.wf)}</b><span class="mu">${s.n} 次</span></div><div class="mu" style="font-size:12px">${esc(s.brief||'')}${s.size?' · '+esc(s.size):''}</div>
    <div class="row"><span>熱：<b>${s.warm!=null?fmtT(s.warm):'—'}</b><span class="mu">（${s.warm_n} 次）</span></span><span>載入模型：<b>${s.cold!=null?fmtT(s.cold):'—'}</b><span class="mu">（${s.cold_n} 次）</span></span></div></div>`).join(''):'<div class="mu">還沒有跑完的紀錄</div>'}
// ---- 掛在歷史紀錄頁也會自己更新：每 2 秒問一次電腦，有工作做好／失敗／新增 → 重讀目前看得到的那幾頁（不用切頁、不用重新整理）
let HSIG='',HPEND=false,HBUSY=false;
const hSig=L=>L.map(j=>`${j.id}:${j.state}:${(j.outs||[]).length}`).join(',');
async function hPoll(){if(HBUSY||!$('#hl'))return;HBUSY=true;try{
  const r=await api(U('/api/gen',{n:60}));if(!r.ok||CUR!=='hist')return;const J=r.jobs||[],have=new Map(HJ.map(j=>[j.id,j]));
  const maxId=HJ.reduce((m,j)=>Math.max(m,j.id),0);
  // 進度條、狀態文字：直接改，不整個重畫
  J.forEach(j=>{if(j.state!=='run')return;const c=$(`#hl .job[data-jid="${j.id}"]`);if(!c)return;const b=c.querySelector('.gpb i'),t=c.querySelector('.gpp');
    if(b&&!b.parentElement.dataset.pest){b.style.width=(j.prog||0)+'%';if(t)t.textContent=j.t_start?Math.round(j.prog||0)+'%':'準備中'}});
  const changed=J.some(j=>{const h=have.get(j.id);return h?(h.state!==j.state||(h.outs||[]).length!==(j.outs||[]).length):(!HVIEW&&j.id>maxId)});
  if(changed)HPEND=true;if(!HPEND)return;
  // 正在看大圖、播影片、打字、拖合併格子的時候先不重畫，等你停下來再更新
  const ov=$('#ov');if(ov&&ov.style.display==='flex')return;if($$('#hl video').some(v=>!v.paused))return;
  const ae=document.activeElement;if(ae&&ae.closest&&ae.closest('#hl')&&/INPUT|SELECT|TEXTAREA/.test(ae.tagName))return;if(document.querySelector('.mgGrip.on'))return;
  await hRefresh();HPEND=false}finally{HBUSY=false}}
async function hRefresh(){const hm=LS.get('hmode','');const q={q:$('#hq').value.trim(),state:$('#hs').value,wf:hm?(GMODES.find(m=>m[0]===hm)||[0,0,0,[]])[3].join('|'):$('#hw').value,offset:0,limit:Math.max(30,HOFF),view:HVIEW};
  const r=await api(U('/api/gen_hist',q));if(!r.ok||CUR!=='hist')return;const fresh=new Set(HJ.map(j=>j.id));
  const open=new Set($$('#hl .job.open').map(x=>+x.dataset.jid)),y=scrollY;
  HJ=r.rows||[];HOFF=r.units!=null?r.units:HJ.length;HTOT=r.total;$('#hn').textContent=`共 ${HTOT} 筆`;$('#hm').style.display=HOFF<HTOT?'':'none';
  hRender();open.forEach(id=>{const c=$(`#hl .job[data-jid="${id}"]`);if(c)c.classList.add('open')});scrollTo(0,y);
  const nw=HJ.filter(j=>!fresh.has(j.id)).length;if(nw&&!HVIEW)toast(`🆕 多了 ${nw} 筆`,1800)}
// V0.2.73 歷史紀錄最上面四個模式快篩：只看改圖／合併／影片／首尾幀
function hModeBar(){const b=$('#hmode');if(!b)return;const cur=LS.get('hmode','');b.innerHTML=[['','全部']].concat(GMODES.map(m=>[m[0],m[1]+' '+m[2]])).map(([k,n])=>`<button class="gpc ${k===cur?'on':''}" data-hm="${k}">${n}</button>`).join('');
  b.onclick=e=>{const x=e.target.closest('[data-hm]');if(!x)return;LS.set('hmode',x.dataset.hm);if(x.dataset.hm)$('#hw').value='';hLoad(true)}}
async function rHist(again){if(again)return hPoll();
  $('#v').innerHTML=`<div class="panel"><h3>📜 歷史紀錄　<span class="mu" id="hn"></span></h3>
  <div class="seg" id="hvw" style="margin-bottom:6px"></div><div class="mu" id="htip" style="margin:-2px 0 6px"></div>
  <div class="row" id="hmode" style="gap:6px;margin:8px 0 2px"></div>
  <details class="gadv hflt" id="hflt"><summary>🔍 搜尋／篩選 <span class="mu" id="hfn"></span></summary>
  <div class="row"><input id="hq" class="gsel" placeholder="搜尋提示詞或 #編號"><button class="pill" id="hgo">🔍</button><button class="pill" id="hclr" title="清除所有篩選">✕ 清除</button></div><div class="gtcat" id="hpk" style="margin-top:6px"></div>
  <div class="row" style="margin-top:6px"><select id="hs"><option value="">全部狀態</option><option value="done">✔ 完成</option><option value="fail">✖ 失敗</option><option value="stop">⏹ 取消</option><option value="wait">⏳ 排隊</option></select><select id="hw" class="gsel"><option value="">全部流程</option></select></div>
  <details id="hsd" style="margin-top:8px"><summary><b>📊 時間統計</b> <span class="mu">每種設定平均跑多久（拿來預估時間）</span></summary><div id="hst" class="mu">讀取中…</div></details></details></div>
  <div class="row" style="margin:0 0 8px"><button class="pill" id="hsel">☑ 選取</button><button class="pill" id="hcmp">▤ 精簡</button><span class="grow"></span><button class="pill" id="hfold" title="全部收起">⊟</button><button class="pill" id="hopen" title="全部展開">⊞</button></div>
  <div class="panel"><div id="hl"></div><button class="pill big" id="hm" style="display:none">載入更多</button></div>`;
  const cm=LS.get('hcompact',false);$('#hl').classList.toggle('compact',cm);$('#hcmp').classList.toggle('on',cm);
  $('#hcmp').onclick=()=>{const v=!$('#hl').classList.contains('compact');$('#hl').classList.toggle('compact',v);$('#hcmp').classList.toggle('on',v);LS.set('hcompact',v)};
  $('#hsel').onclick=()=>{HSEL=HSEL?null:new Set();$('#hsel').classList.toggle('on',!!HSEL);hRender()};
  $('#hfold').onclick=()=>{const o=LS.get('hshut',{});$$('#hl details.hday').forEach(d=>{d.open=false;o[d.dataset.day]=1});LS.set('hshut',o)};
  $('#hopen').onclick=()=>{LS.set('hshut',{});$$('#hl details.hday').forEach(d=>d.open=true)};
  $('#hvw').onclick=e=>{const b=e.target.closest('[data-v]');if(!b)return;HVIEW=b.dataset.v;LS.set('hview',HVIEW);if(HSEL)HSEL.clear();hLoad(true)};
  {const hk=async()=>{if(!PKL)await pkLoad();const e=$('#hpk');if(!e)return;const O=PKT.cats.flatMap(c=>c.opts.map(o=>o.t)).filter(t=>t.length<=20).slice(0,30);   // V0.3.56 用積木的字快速搜尋歷史
    e.innerHTML=O.length?'<span class="mu" style="font-size:12px;margin-right:4px">🏷 快速找：</span>'+O.map(t=>`<button class="gpc" data-hk="${esc(t)}">${esc(t)}</button>`).join(''):'';e.onclick=ev=>{const b=ev.target.closest('[data-hk]');if(!b)return;$('#hq').value=$('#hq').value===b.dataset.hk?'':b.dataset.hk;hLoad(true)}};hk()}
  $('#hgo').onclick=()=>hLoad(true);{let tq=0;$('#hq').onkeydown=e=>{if(e.key==='Enter'){clearTimeout(tq);hLoad(true)}};$('#hq').oninput=()=>{clearTimeout(tq);tq=setTimeout(()=>hLoad(true),450)}}$('#hclr').onclick=()=>{$('#hq').value='';$('#hs').value='';$('#hw').value='';LS.set('hmode','');hLoad(true)};   // V0.3.68 打字就搜尋、一鍵清除
  $('#hs').onchange=$('#hw').onchange=()=>hLoad(true);
  $('#hm').onclick=()=>hLoad(false);$('#hl').onclick=hClick;$('#hsd').ontoggle=()=>{if($('#hsd').open)hStats()};hLoad(true)}


// ================= 上面正中間「📊 效能／🖥 背景／🎨 排隊」浮動按鈕 → 浮動視窗（照 TikLive：一次開一個，按另一顆切換、再按同一顆關；點旁邊關；下面拉桿調高度）
const SYSPOP_T={pf:'📊 電腦效能',bg:'🖥 後台狀態',q:'🎨 生圖排隊'};
function sysFabInit(){if($('#sysFab'))return;const b=document.createElement('div');b.id='sysFab';
  b.innerHTML='<button type="button" data-t="pf" title="電腦效能（浮動視窗，原本的頁面不會停）">📊 效能</button><button type="button" data-t="bg" title="後台狀態（浮動視窗）">🖥 背景</button><button type="button" data-t="q" title="正在跑、排隊中的生圖（浮動視窗）">🎨 排隊<em id="fbN" hidden></em></button>';
  b.onclick=e=>{const x=e.target.closest('[data-t]');if(!x)return;e.stopPropagation();const w=$('#sysPop');if(!w)sysPopOpen(x.dataset.t);else if(w.dataset.t===x.dataset.t)sysPopClose();else w._tab(x.dataset.t)};
  document.body.appendChild(b);fbPoll();setInterval(()=>{if(!document.hidden)fbPoll()},8000)}
let FBT=0;   // 生圖頁已經每 2 秒問過狀態：右上角數字直接用那份，不另外再問
function fbSet(j){FBT=Date.now();const n=(j.jobs||[]).filter(x=>x.state==='run'||x.state==='wait').length;const e=$('#fbN');if(e){e.hidden=!n;e.textContent=n}const t=$('#nrun');if(t){t.hidden=!n;t.textContent=n}}
async function fbPoll(){if(Date.now()-FBT<7000)return;try{const j=await api('/api/gen?n=30');if(j.ok)fbSet(j)}catch(e){}}
let PFX=null;
function sysPopOpen(t0){if($('#sysPop'))return;const w=document.createElement('div');w.id='sysPop';
  w.innerHTML=`<div class="sysPopW"><div class="sysPopH"><b class="sysPopTt"></b><span class="sysPopN">點旁邊回到原本的頁面</span><button type="button" class="sysPopX" title="關閉">✕</button></div><div class="sysPopB"><div class="empty">讀取中…</div></div><div class="sysPopR" title="上下拖：調整視窗高度（點兩下恢復 50%）"><i></i></div></div>`;
  document.body.appendChild(w);const body=w.querySelector('.sysPopB'),W=w.querySelector('.sysPopW');
  const setH=f=>{f=Math.max(.25,Math.min(.9,+f||.5));W.style.height=(f*100)+'%';return f};let hf=setH(LS.get('pop_h',.5));
  const gr=w.querySelector('.sysPopR');let dg=null;
  gr.onpointerdown=e=>{gr.setPointerCapture(e.pointerId);dg={y:e.clientY,h:W.getBoundingClientRect().height};gr.classList.add('on');e.preventDefault();e.stopPropagation()};
  gr.onpointermove=e=>{if(!dg)return;hf=setH((dg.h+e.clientY-dg.y)/w.getBoundingClientRect().height)};
  gr.onpointerup=gr.onpointercancel=()=>{if(!dg)return;dg=null;gr.classList.remove('on');LS.set('pop_h',+hf.toFixed(3));if(w.dataset.t==='pf'&&PF.d)pfRender(body)};
  gr.ondblclick=()=>{hf=setH(.5);LS.set('pop_h',.5)};
  const tick=()=>{if(!body.isConnected){clearInterval(PFX);PFX=null;return}if(document.hidden)return;const t=w.dataset.t;
    if(t==='pf')pfLoad(body);else if(t==='bg')bgsLoad(body);else if(t==='q')qLoad(body)};
  const tab=t=>{w.dataset.t=t;w.querySelector('.sysPopTt').textContent=SYSPOP_T[t]||'';$$('#sysFab [data-t]').forEach(b=>b.classList.toggle('on',b.dataset.t===t));
    body.innerHTML='<div class="empty">讀取中…</div>';body.scrollTop=0;tick()};
  w._tab=tab;tab(SYSPOP_T[t0]?t0:'pf');clearInterval(PFX);PFX=setInterval(tick,2000);
  w.addEventListener('click',e=>{if(e.target===w)sysPopClose()});w.querySelector('.sysPopX').onclick=()=>sysPopClose();
  body.addEventListener('click',e=>{if(w.dataset.t==='q'&&e.target.closest('[data-qall]')){e.stopPropagation();gCancelMany(0);return}if(w.dataset.t==='q'){const im=e.target.closest('img[data-big]');if(im){gClick(e);return}const c=e.target.closest('[data-goto]');
      if(c&&!e.target.closest('button')){sysPopClose();if(CUR!=='gen'){CUR='gen';LS.set('tab','gen');tabs();show()}setTimeout(()=>{const x=$(`#gj [data-jid="${c.dataset.goto}"]`);if(x)x.scrollIntoView({block:'center'})},500);return}}
    bgsClick(e)})}
function sysPopClose(){const w=$('#sysPop');if(!w)return;w.remove();clearInterval(PFX);PFX=null;$$('#sysFab [data-t]').forEach(b=>b.classList.remove('on'))}

// ================= 📊 電腦效能（照 TikLive：上面一張大圖、下面小格子，點小格子換大圖）
const PF={d:null,sel:LS.get('pf_sel','cpu')};
async function pfLoad(host){try{PF.d=await api('/api/perf')}catch(e){if(!PF.d){host.innerHTML='<div class="empty">連不到電腦</div>';}return}pfRender(host)}
function pfSeries(P,k){const H=P.hist||{},g=P.gpu||{};return({cpu:{v:H.cpu,c:'#4dc9ff',max:100},ram:{v:H.ram,c:'#b48cff',max:100},gpu:{v:H.gpu,c:'#45d483',max:100},vram:{v:H.vram,c:'#f0ad4e',max:100},
  enc:{v:H.enc,c:'#ff9f43',max:100},dec:{v:H.dec,c:'#ff6577',max:100}})[k]||{v:[],c:'#888',max:100}}
function pfTiles(P){const g=P.gpu||{},T=[];const pct=x=>x==null?'—':Math.round(x)+'%';
  T.push({k:'cpu',t:'CPU',v:pct(P.cpu),sub:''});T.push({k:'ram',t:'記憶體',v:pct(P.ram),sub:P.ram_total?fmtB(P.ram_used)+' / '+fmtB(P.ram_total):''});
  if(g.name){T.push({k:'gpu',t:'GPU（NVIDIA）',v:pct(g.util),sub:(g.temp!=null?Math.round(g.temp)+'°C · ':'')+esc(g.name)});
    if(g.mem_t)T.push({k:'vram',t:'顯示卡記憶體',v:pct(100*g.mem/g.mem_t),sub:fmtB(g.mem*1048576)+' / '+fmtB(g.mem_t*1048576)});
    T.push({k:'enc',t:'影片編碼',v:pct(g.enc),sub:'NVENC'});T.push({k:'dec',t:'影片解碼',v:pct(g.dec),sub:'NVDEC'})}
  return T}
function pfDetail(P,k){const row=(a,b)=>`<div><span>${a}</span><b>${b}</b></div>`,g=P.gpu||{},pct=x=>x==null?'—':Math.round(x)+'%';
  if(k==='cpu')return row('使用率',pct(P.cpu));if(k==='ram')return row('使用率',pct(P.ram))+row('用掉',fmtB(P.ram_used))+row('總共',fmtB(P.ram_total));
  if(k==='gpu')return row('使用率',pct(g.util))+row('溫度',g.temp!=null?Math.round(g.temp)+'°C':'—')+row('型號',esc(g.name||'—'))+row('驅動程式',esc(g.drv||'—'));
  if(k==='vram')return row('使用率',g.mem_t?pct(100*g.mem/g.mem_t):'—')+row('用掉',fmtB((g.mem||0)*1048576))+row('總共',fmtB((g.mem_t||0)*1048576))+row('誰在用','ComfyUI 跑圖時模型放在這裡');
  return row('使用率',pct(k==='enc'?g.enc:g.dec))}
function pfDraw(cv,s,big){if(!cv)return;const r=cv.getBoundingClientRect(),dpr=window.devicePixelRatio||1,W=r.width,H=r.height;if(!W)return;
  cv.width=Math.round(W*dpr);cv.height=Math.round(H*dpr);const g=cv.getContext('2d');g.setTransform(dpr,0,0,dpr,0,0);g.clearRect(0,0,W,H);
  if(big){g.strokeStyle='rgba(128,128,128,.18)';g.lineWidth=1;for(let i=1;i<10;i++){const x=Math.round(W*i/10)+.5;g.beginPath();g.moveTo(x,0);g.lineTo(x,H);g.stroke()}
    for(let i=1;i<5;i++){const y=Math.round(H*i/5)+.5;g.beginPath();g.moveTo(0,y);g.lineTo(W,y);g.stroke()}}
  const N=180,v=s.v||[];if(v.length){g.beginPath();let st=false;const x0=W-(v.length-1)/(N-1)*W;
    v.forEach((y,i)=>{if(y==null)return;const X=x0+i/(N-1)*W,Y=H-Math.min(1,y/s.max)*(H-2)-1;st?g.lineTo(X,Y):(g.moveTo(X,Y),st=true)});
    if(st){g.strokeStyle=s.c;g.lineWidth=big?1.6:1.2;g.stroke();g.lineTo(W,H);g.lineTo(x0,H);g.closePath();g.globalAlpha=.18;g.fillStyle=s.c;g.fill();g.globalAlpha=1}}
  g.strokeStyle=s.c;g.globalAlpha=.55;g.lineWidth=1;g.strokeRect(.5,.5,W-1,H-1);g.globalAlpha=1}
// V0.4.53 💾 ComfyUI 模型佔硬碟：只看模型資料夾的檔案大小（10 分鐘更新一次），用肉眼看有沒有越下載越多
function pfDiskH(){const D=PF.disk;if(!D||!D.total)return `<h3>💾 ComfyUI 模型佔硬碟</h3><div class="snote" style="margin:0 2px 10px">${D&&D.busy?'計算中…（第一次要掃一下模型資料夾）':'ComfyUI 開著才算得出來'}</div>`;
  const pc=x=>(100*x/D.total),m=pc(D.models),o=Math.max(0,pc(D.used-D.models)),f=pc(D.free),warn=f<10?'var(--bad,#ff4d6d)':f<20?'var(--warn,#f0ad4e)':'var(--green,#45d483)';
  const K={diffusion_models:'影片／圖片主模型',unet:'主模型（unet）',checkpoints:'checkpoints',text_encoders:'文字編碼器',clip:'clip',vae:'VAE',loras:'LoRA',model_patches:'model_patches',controlnet:'controlnet',upscale_models:'放大模型',clip_vision:'clip_vision',audio_encoders:'聲音編碼器',latent_upscale_models:'latent 放大'};
  return `<h3>💾 ComfyUI 模型佔 ${esc(D.drive||'')} 槽 <small style="font-weight:600;color:var(--sub)">${esc(D.at||'')}${D.busy?' · 更新中…':''}</small></h3>
  <div style="display:flex;height:22px;border-radius:8px;overflow:hidden;background:rgba(128,128,128,.15);margin:6px 2px"><div style="width:${m}%;background:#b48cff" title="ComfyUI 模型"></div><div style="width:${o}%;background:#6b7280" title="其他檔案"></div><div style="width:${f}%;background:${warn};opacity:.55" title="剩下"></div></div>
  <div class="pfdt"><div><span>🟣 ComfyUI 模型</span><b>${fmtB(D.models)}（${m.toFixed(1)}%）</b></div><div><span>⚫ 其他檔案</span><b>${fmtB(Math.max(0,D.used-D.models))}（${o.toFixed(1)}%）</b></div>
  <div><span>剩下</span><b style="color:${warn}">${fmtB(D.free)}（${f.toFixed(1)}%）</b></div><div><span>整顆</span><b>${fmtB(D.total)}</b></div></div>
  <details style="margin:4px 2px"><summary class="mu" style="cursor:pointer;font-size:12.5px">哪一種佔最多（${D.files} 個檔）</summary><div class="pfdt">${Object.entries(D.kinds||{}).map(([k,v])=>`<div><span>${esc(K[k]||k)}</span><b>${fmtB(v)}</b></div>`).join('')}</div></details>
  <div class="snote" style="margin:0 2px 10px">只看 ComfyUI 模型資料夾裡的檔案大小（不打開檔案、不看其他資料夾），10 分鐘更新一次。要刪沒用到的：設定 → 💾 模型檔。<button class="pill" id="pfDiskR" style="margin-left:6px">↻ 現在重算</button></div>`}
async function pfDiskLoad(force){try{const r=await api(U('/api/cdisk',force?{force:1}:{}));if(r.ok){PF.disk=r;const e=$('#pfDisk');if(e){e.innerHTML=pfDiskH();pfDiskBind()}}if(r.busy)setTimeout(()=>pfDiskLoad(),4000)}catch(e){}}
function pfDiskBind(){const b=$('#pfDiskR');if(b)b.onclick=()=>{PF.disk=Object.assign({},PF.disk,{busy:true});pfDiskLoad(true)}}
function pfRender(host){if(!PF.diskT||Date.now()-PF.diskT>60000){PF.diskT=Date.now();pfDiskLoad()}const P=PF.d;if(!P||!host||!host.isConnected)return;const tiles=pfTiles(P);if(!tiles.find(t=>t.k===PF.sel))PF.sel='cpu';const sel=tiles.find(t=>t.k===PF.sel);
  const keep=host.scrollTop,g=P.gpu||{};
  host.innerHTML=`<h2 class="stt">📊 電腦效能 <small style="font-size:12px;color:var(--sub);font-weight:600">${esc(P.time)} · 每 2 秒</small></h2>
<section class="ssec pfbig"><div class="pfhd"><b style="color:${pfSeries(P,sel.k).c}">${esc(sel.t)}</b><span>${sel.v}</span></div><canvas class="pfcv"></canvas>
<div class="pfax"><span>3 分鐘</span><span>0–100%</span><span>現在</span></div><div class="pfdt">${pfDetail(P,sel.k)}</div></section>
<div class="pft">${tiles.map(t=>`<button class="pftl${t.k===PF.sel?' on':''}" data-pk="${t.k}"><canvas></canvas><div><b>${esc(t.t)}</b><span>${t.v}</span><small>${t.sub||''}</small></div></button>`).join('')}</div>
<section class="ssec"><h3>🌡 溫度</h3><div class="pftemp"><div><span>GPU</span><b class="${g.temp>=80?'hot':g.temp>=65?'warm':''}">${g.temp!=null?Math.round(g.temp)+'°C':'—'}</b></div></div>
<div class="snote" style="margin:0 2px 10px">${g.name?'顯示卡溫度直接問顯示卡驅動。CPU 溫度 Windows 沒有直接提供。':'沒有偵測到 NVIDIA 顯示卡（nvidia-smi）。'}</div></section>
<section class="ssec" id="pfDisk">${pfDiskH()}</section>`;
  pfDraw(host.querySelector('.pfcv'),pfSeries(P,sel.k),true);$$('.pftl',host).forEach(b=>{pfDraw(b.querySelector('canvas'),pfSeries(P,b.dataset.pk),false);
    b.onclick=()=>{PF.sel=b.dataset.pk;LS.set('pf_sel',PF.sel);pfRender(host)}});pfDiskBind();host.scrollTop=keep}

// ================= 🖥 後台狀態（照 TikLive）：電腦現在在背景做什麼、排隊什麼；可以暫停／繼續／取消
const BCST={run:['▶ 進行中','#45d483'],idle:['— 沒事','var(--sub)'],pause:['⏸ 暫停中','#ff4d6d'],hold:['⚖ 讓路中','#f0ad4e']};
async function bgsLoad(host){let j,g;try{[j,g]=await Promise.all([api('/api/state'),api('/api/gen?n=40')])}catch(e){return}if(!j.ok||!host.isConnected)return;
  const c=j.ctl,G=(g.jobs||[]).filter(x=>x.state==='run'||x.state==='wait').sort((a,b)=>(a.state!=='run')-(b.state!=='run')||(a.qpos||0)-(b.qpos||0));
  const nrun=c.kinds.reduce((a,k)=>a+(k.running||0),0),nwait=G.filter(x=>x.state==='wait').length;const keep=host.scrollTop;
  const items=k=>k.k!=='gen'?(k.last?`<div class="bgsI ${k.running?'run':'wait'}"><i>${k.running?'▶':'·'}</i><div class="bgsT"><b>${esc(k.last)}</b>${k.pct!=null?`<small>${k.done}／${k.total}</small><u><s style="width:${k.pct}%"></s></u>`:''}</div></div>`:'')
    :G.map(x=>`<div class="bgsI ${x.state}"><i>${x.state==='run'?'▶':'⏳'}</i><div class="bgsT"><b>#${x.id}${jGpu(x)} ${esc(x.prompt||'（沒有提示詞）')}</b><small>${x.state==='run'?esc(x.msg||'生成中'):(x.msg?esc(x.msg):'排隊第 '+(x.qpos||'?')+' 個')}${x.est&&x.est.sec?' · 預估 '+fmtT(x.est.sec):''}</small>${x.state==='run'?`<u><s style="width:${x.prog||0}%"></s></u>`:''}</div><button data-bc="${x.id}">取消</button></div>`).join('');
  host.innerHTML=`<div class="bgs"><div class="bgsHd"><b>🖥 後台狀態</b><span class="bgsSum">${nrun||nwait?`▶ ${nrun} 個在跑 · ⏳ ${nwait} 個排隊`:'現在沒有背景工作 ✔'}</span></div>
<div class="bgsNote">電腦現在在背景做的事。▶ 正在跑、⏳ 排隊中；可以直接暫停、取消。誰先用這台電腦由 🚦 效能調度決定。</div>
${c.kinds.map(k=>{const [nm,col]=BCST[k.state]||[k.state,'var(--sub)'];const its=items(k);return `<div class="bgsC${!k.running&&!its&&k.state==='idle'?' idle':''}"><div class="bgsCH"><b>${k.prio}. ${k.icon} ${esc(k.name)}</b><span style="color:${col};font-weight:800">${nm}</span>
 ${k.state==='pause'?`<button class="bgsB g" data-a="resume" data-k="${k.k}">▶ 繼續</button>`:`<button class="bgsB n" data-a="pause" data-k="${k.k}">⏸ 暫停</button>`}${k.running?`<button class="bgsB" data-a="stop" data-k="${k.k}">⏹ 立刻停</button>`:''}</div>
 ${k.by||k.held?`<div class="bgsCN bgsGuard">${esc(k.by||k.held)}</div>`:''}${its?`<div class="bgsLst">${its}</div>`:''}</div>`}).join('')}
<div class="bgsC"><div class="bgsCH"><b>最近的工作</b></div>${(j.tasks||[]).slice(0,8).map(t=>`<div class="bgsI"><i>${({done:'✔',fail:'✖',stop:'⏹',run:'▶'})[t.state]||'·'}</i><div class="bgsT"><b>${esc(t.title)}</b><small>${esc(t.msg||'')}</small></div></div>`).join('')||'<div class="bgsCN">還沒有</div>'}</div></div>`;
  host.scrollTop=keep}
async function bgsClick(e){const b=e.target.closest('[data-a],[data-bc]');if(!b)return;const host=b.closest('.sysPopB,#sbody');
  if(b.dataset.bc){if(!confirm('取消 #'+b.dataset.bc+'？'))return;const r=await api('/api/gen_act',{a:'cancel',id:+b.dataset.bc});toast(r.ok?'已取消':(r.message||'失敗'))}
  else{const a=b.dataset.a;if(a==='stop'&&!confirm('立刻停：正在做的也停掉、放回排隊？'))return;let body={a,k:b.dataset.k};
    const r=await api('/api/bgctl',body);toast(r.ok?'好了':(r.message||'失敗'))}
  if(host)bgsLoad(host)}

// ================= 🎨 生圖排隊（浮動視窗）：正在跑、排隊中的；最近做好的幾張。點一筆回到「生圖」那一筆
async function qLoad(host){let j;try{j=await api('/api/gen?n=30')}catch(e){return}if(!j.ok||!host.isConnected)return;GOFF=(j.now||Date.now()/1000)-Date.now()/1000;
  const L=j.jobs||[];GJ=L;GQS=j.qsum||{n:0,b:{}};const A=L.filter(x=>x.state==='run'||x.state==='wait').sort((a,b)=>(a.state!=='run')-(b.state!=='run')||(a.qpos||0)-(b.qpos||0)),D=L.filter(x=>x.state==='done').slice(0,6);
  const c=j.comfy||{};const keep=host.scrollTop;
  host.innerHTML=`${GQS.n>0||A.some(x=>x.state==='run')?`<div style="display:flex;gap:8px;align-items:center;margin-bottom:8px"><b style="flex:1">還有 ${gCntT(A)}${A.length<GQS.n?`<small class="mu">　下面只列前 ${A.length} 個</small>`:''}</b><button class="pill er" data-qall="1">⏹ 全部取消</button></div>`:''}<div class="mu" style="margin-bottom:6px">${c.ok?`<span style="color:var(--green)">● ComfyUI ${esc(c.ver||'')}</span>${c.gpu?' · '+esc(c.gpu):''}`:'<span style="color:var(--red)">● 連不到 ComfyUI（工作會先排隊）</span>'}</div>
  ${A.length?A.map(x=>`<div class="bgsC" data-goto="${x.id}" style="margin-bottom:6px;cursor:pointer;${x.state==='run'?'border-color:#1f8ef1':''}"><div class="bgsCH"><b>#${x.id}${jGpu(x)} ${x.state==='run'?'▶ '+esc(x.msg||'生成中'):'⏳ 排隊第 '+(x.qpos||'?')+' 個'}</b><span>${esc(x.src)}</span></div>
   <div class="bgsCN" style="opacity:.9">${esc(x.prompt||'（沒有提示詞）')}</div><div class="bgsCN">${esc(x.wf)}${x.brief?' · '+esc(x.brief):''}</div>
   ${x.state==='run'?gBar(x):''}<div>${gTimes(x)}</div></div>`).join(''):'<div class="empty" style="padding:16px 0">現在沒有在跑、也沒有排隊的 ✔</div>'}
  ${D.length?`<div class="mu" style="margin:8px 0 4px;font-weight:700">最近做好的</div><div class="th">${D.map(x=>x.outs.slice(0,1).map(o=>`<img src="${IMGT(o)}" data-big="${esc(o)}" data-id="${x.id}" data-i="0" loading="lazy" style="height:90px">`).join('')).join('')}</div>`:''}`;
  host.scrollTop=keep}

// ================= ⚙ 設定（照 TikLive）：上面「設定／流程／更新包」；設定裡左邊分類（可搜尋）、右邊內容
const CATS=[['電腦',[['diag','🩺','診斷','一頁看完哪裡要處理','診斷 檢查 問題 健康 金鑰 硬碟 下載'],['perf','📊','電腦效能','CPU、記憶體、顯示卡、溫度','效能 cpu gpu vram 溫度 記憶體 顯示卡'],['dsp','🚦','效能調度','接上 1060 的調度中心','調度 dispatch 中央 金鑰 效能 1060 tiklive 紅綠燈 顯示卡 優先'],['cloud','☁','雲端更新','檢查新版、自動更新','雲端 更新 github 版本 自動'],['comfy','🎨','ComfyUI','網址、開關、重開、照片大小、逾時','comfyui 網址 埠 照片 縮小 像素 逾時 超時 失敗 重開 直接啟動 金鑰 hugging'],['nodes','🧩','裝節點','一鍵安裝 ComfyUI 節點（3D 人偶等）','節點 安裝 裝節點 promptchain dwpose 姿勢 人偶 custom nodes'],['dl','⬇','下載與 IG 登入','分享進來、IG 登入、cookies','下載 ig instagram cookie sessionid yt-dlp youtube tiktok 分享 登入'],['tik','🔗','TikLive 連動','喚醒 3060、互相守護、交辦','交辦 tiklive 喚醒 1060 3060 守護 重開 handoff'],['mdl','💾','模型','封存不要的、看佔多少空間','模型 硬碟 空間 刪除 封存 還原 下載 safetensors 4080 3060'],
  ['bg','🖥','後台狀態','暫停、取消','後台 背景 暫停 繼續 取消 讓路 cpu 排隊'],['log','📜','LOG','程式紀錄、錯誤','log 紀錄 錯誤 error']]],
 ['這支手機（只影響這個瀏覽器）',[['look','🎨','外觀與通知','深色／淺色、做好時震動／叮一聲','外觀 深色 淺色 主題 網頁版 手機版 通知 震動 聲音'],['login','🔒','登入','登出這支手機','登入 登出 pin 密碼']]],
 ['其他',[['bak','🗂','備份與還原','設定、骨架庫、配方存成一個檔','備份 還原 匯出 匯入 搬家 換手機 backup'],['lab','🧪','實驗工作區','還在試的功能','實驗 lab'],['help','📖','使用說明','怎麼改圖、兩個流程怎麼選、比較','說明 教學 怎麼用 比較 模型 改圖 裁切 畫質 通知'],['about','ℹ','關於','版本、更新紀錄','關於 版本 更新紀錄 changelog']]]];
const CATK=CATS.flatMap(([_g,L])=>L);
/* TKD-BEGIN（TikLive TK_V1.0.83） */
const TKD={d:null,root:null,q:"",u:"",o:"new",L:[],i:-1,rate:1,src:"ig",ty:"",per:"",sel:null};   /* TK_V1.0.82 src tk／ig、ty 影片／照片、per 期間、sel 多選 */
try{TKD.o=localStorage.getItem("tkdO")||"dl";TKD.rate=+(localStorage.getItem("tkdR")||1)||1;}catch(e){}
const tkdB=()=>"";
const tkdE=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const tkdT=s=>{s=Math.max(0,Math.floor(+s||0));return Math.floor(s/60)+":"+String(s%60).padStart(2,"0");};
const tkdDl=x=>x.dl||x.t;   /* TK_V1.0.83 下載時間 */
const tkdD=t=>{const d=new Date(t*1000),p=n=>String(n).padStart(2,"0");return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;};
const tkdF=(f,dl)=>U("/api/igfile",dl?{f,dl:1}:{f});
function tkdMount(root,src){TKD.root=root;src=src==="ig"?"ig":"tk";if(src!==TKD.src){TKD.u="";TKD.q="";}TKD.src=src;TKD.sel=null;TKD.d=null;root.innerHTML='<div class="tkdEmpty">讀取中…</div>';tkdLoad();}
async function tkdLoad(){let d=null;const s0=TKD.src;try{d=await api("/api/iglist");}catch(e){}if(s0!==TKD.src)return;
  if(!TKD.root||!TKD.root.isConnected)return;if(!d||!d.ok){TKD.root.innerHTML='<div class="tkdEmpty">讀取失敗</div>';return;}TKD.d=d;tkdDraw();}
function tkdRows(){const d=TKD.d;if(!d)return [];const q=TKD.q.trim().toLowerCase(),now=Date.now()/1000,P={d1:86400,d7:7*86400,d30:30*86400}[TKD.per]||0,day0=new Date(new Date().toDateString()).getTime()/1000;
  let L=d.items.filter(x=>(!TKD.u||x.u===TKD.u)&&(!TKD.ty||(x.k||"v")===TKD.ty)&&(!TKD.per||(TKD.per==="d0"?tkdDl(x)>=day0:tkdDl(x)>=now-P))&&(!q||x.f.toLowerCase().includes(q)||x.u.toLowerCase().includes(q)));
  const o=TKD.o;L.sort(o==="dl"?(a,b)=>tkdDl(b)-tkdDl(a)||a.f.localeCompare(b.f):o==="dlo"?(a,b)=>tkdDl(a)-tkdDl(b)||a.f.localeCompare(b.f):o==="old"?(a,b)=>a.t-b.t||a.f.localeCompare(b.f):o==="big"?(a,b)=>b.mb-a.mb:o==="small"?(a,b)=>a.mb-b.mb:o==="long"?(a,b)=>b.d-a.d:o==="user"?(a,b)=>a.u.localeCompare(b.u)||b.t-a.t:(a,b)=>b.t-a.t||a.f.localeCompare(b.f));return L;}
/* TK_V1.0.82 存到手機：一個一個觸發下載（間隔 0.8 秒，Chrome 第一次會問「允許下載多個檔案」） */
async function tkdSave(list){let n=0;for(const [f,src] of list){const a=document.createElement("a");a.href=tkdF(f,true,src);a.download=f;a.rel="noopener";a.style.display="none";document.body.appendChild(a);a.click();a.remove();n++;tkdGotAdd(src+"/"+f);await new Promise(r=>setTimeout(r,800));}return n;}
function tkdGot(){try{return JSON.parse(localStorage.getItem("tkd_got")||"[]");}catch(e){return [];}}
function tkdGotAdd(k){try{const g=tkdGot().filter(x=>x!==k);g.push(k);localStorage.setItem("tkd_got",JSON.stringify(g.slice(-600)));}catch(e){}}
function tkdDraw(){const d=TKD.d,R=TKD.root;if(!d||!R)return;const us={};d.items.forEach(x=>us[x.u]=(us[x.u]||0)+1);
  const ig=TKD.src==="ig",nv=d.items.filter(x=>(x.k||"v")==="v").length,got=new Set(tkdGot());
  R.innerHTML=`<div class="tkdTop"><input id="tkdQ" placeholder="🔍 搜尋帳號／檔名" value="${tkdE(TKD.q)}"><select id="tkdU"><option value="">全部帳號（${d.items.length}）</option>${Object.keys(us).sort().map(u=>`<option value="${tkdE(u)}"${u===TKD.u?" selected":""}>@${tkdE(u)}（${us[u]}）</option>`).join("")}</select>
<select id="tkdO">${[["dl","⬇ 下載日期 新→舊"],["dlo","⬇ 下載日期 舊→新"],["new",ig?"📅 發文日期 新→舊":"📅 影片日期 新→舊"],["old",ig?"📅 發文日期 舊→新":"📅 影片日期 舊→新"],["big","檔案大→小"],["small","檔案小→大"],["long","長→短"],["user","依帳號"]].map(([v,t])=>`<option value="${v}"${v===TKD.o?" selected":""}>${t}</option>`).join("")}</select>
<select id="tkdP">${[["","全部時間"],["d0","今天下載"],["d7","7 天內下載"],["d30","30 天內下載"]].map(([v,t])=>`<option value="${v}"${v===TKD.per?" selected":""}>${t}</option>`).join("")}</select>${ig?`<select id="tkdTy">${[["","照片＋影片"],["i",`🖼 照片（${d.items.length-nv}）`],["v",`🎬 影片（${nv}）`]].map(([v,t])=>`<option value="${v}"${v===TKD.ty?" selected":""}>${t}</option>`).join("")}</select>`:""}<button class="pill" id="tkdRe" title="重新讀取">↻</button></div>
<div class="tkdBar"><span id="tkdCnt"></span><button id="tkdSelB">☑ 選取</button><button id="tkdAllB">⬇ 這些全存到手機</button></div>
<div class="tkdG" id="tkdG"></div><div class="tkdSelBar" id="tkdSelBar" hidden><span id="tkdSelN"></span><button id="tkdSelAll">全選</button><button id="tkdSelSave">⬇ 存到手機</button><button id="tkdSelX">取消</button></div>`;
  const selPaint=()=>{const b=R.querySelector("#tkdSelBar");if(!b)return;b.hidden=!TKD.sel;R.classList.toggle("tkdSelOn",!!TKD.sel);if(TKD.sel){const mb=TKD.L.filter(x=>TKD.sel.has(x.f)).reduce((s,x)=>s+x.mb,0);R.querySelector("#tkdSelN").textContent=`已選 ${TKD.sel.size} 個 · ${mb.toFixed(1)} MB`;}};
  const draw=()=>{TKD.L=tkdRows();const g=R.querySelector("#tkdG");const mb=TKD.L.reduce((s,x)=>s+x.mb,0);R.querySelector("#tkdCnt").textContent=`${TKD.L.length} 個 · ${mb>=1000?(mb/1000).toFixed(1)+" GB":mb.toFixed(1)+" MB"}`;
    g.innerHTML=TKD.L.length?TKD.L.map((x,i)=>`<div class="tkdC${TKD.sel&&TKD.sel.has(x.f)?" on":""}" data-i="${i}"><div class="tkdIm"><img loading="lazy" alt="" src="${U("/api/igthumb",{f:x.f})}" onerror="this.style.visibility='hidden'"><em>${(x.k||"v")==="i"?"🖼":x.d?"▶ "+tkdT(x.d):"▶"}</em>${got.has(TKD.src+"/"+x.f)?'<i class="tkdGot" title="這支手機存過了">📲</i>':""}<s class="tkdCk">✓</s></div><b>@${tkdE(x.u)}</b><small>${TKD.o==="dl"||TKD.o==="dlo"?"⬇ "+tkdD(tkdDl(x)):tkdD(x.t)} · ${x.mb} MB</small></div>`).join(""):`<div class="tkdEmpty">沒有符合的${ig?"照片／影片":"影片"}</div>`;selPaint();};
  draw();R.querySelector("#tkdQ").oninput=e=>{TKD.q=e.target.value;draw();};R.querySelector("#tkdU").onchange=e=>{TKD.u=e.target.value;draw();};
  R.querySelector("#tkdP").onchange=e=>{TKD.per=e.target.value;draw();};const ty=R.querySelector("#tkdTy");if(ty)ty.onchange=e=>{TKD.ty=e.target.value;draw();};
  R.querySelector("#tkdSelB").onclick=()=>{TKD.sel=TKD.sel?null:new Set();draw();};R.querySelector("#tkdSelX").onclick=()=>{TKD.sel=null;draw();};
  R.querySelector("#tkdSelAll").onclick=()=>{if(!TKD.sel)return;const all=TKD.L.every(x=>TKD.sel.has(x.f));TKD.sel=all?new Set():new Set(TKD.L.map(x=>x.f));draw();};
  const saveL=async L=>{if(!L.length){if(typeof toast==="function")toast("沒有選到檔案");return;}const mb=L.reduce((s,x)=>s+x.mb,0);if(L.length>1&&!confirm(`存 ${L.length} 個檔（${mb.toFixed(1)} MB）到這支手機？\n第一次 Chrome 可能會問「允許下載多個檔案」，請按允許。`))return;
    const n=await tkdSave(L.map(x=>[x.f,TKD.src]));if(typeof toast==="function")toast(`⬇ 已開始存 ${n} 個到手機（下載資料夾）`);TKD.sel=null;tkdDraw();};
  R.querySelector("#tkdSelSave").onclick=()=>saveL(TKD.L.filter(x=>TKD.sel&&TKD.sel.has(x.f)));R.querySelector("#tkdAllB").onclick=()=>saveL(TKD.L.slice());
  R.querySelector("#tkdO").onchange=e=>{TKD.o=e.target.value;try{localStorage.setItem("tkdO",TKD.o);}catch(x){}draw();};R.querySelector("#tkdRe").onclick=tkdLoad;
  R.querySelector("#tkdG").onclick=e=>{const c=e.target.closest(".tkdC");if(!c)return;const x=TKD.L[+c.dataset.i];if(TKD.sel&&x){if(TKD.sel.has(x.f))TKD.sel.delete(x.f);else TKD.sel.add(x.f);c.classList.toggle("on",TKD.sel.has(x.f));selPaint();return;}tkdPlay(+c.dataset.i);};}
function tkdPlay(i){let ov=document.getElementById("tkdOv");if(!ov){ov=document.createElement("div");ov.id="tkdOv";ov.className="tkdOv";
    ov.innerHTML=`<div class="tkdPh"><button data-k="x">✕</button><div class="tkdNm"></div><a class="tkdDl" data-k="dl">⬇ 存到手機</a><a class="tkdDl tkdOf" style="margin-left:6px">👗 衣服庫</a><a class="tkdDl tkdDn" style="margin-left:6px">🕺 當跳舞影片</a></div>
<div class="tkdSt"><video class="tkdV" playsinline autoplay></video><img class="tkdI" alt="" hidden><video class="tkdN" playsinline muted preload="auto"></video><div class="tkdSw"><b></b><small></small><i><u></u></i></div></div>
<input type="range" class="tkdSk" min="0" max="1000" value="0"><div class="tkdCt"><button data-k="pp">⏯</button><button data-k="prev">⏮</button><button data-k="next">⏭</button><select class="tkdRt">${[0.5,1,1.5,2,3].map(x=>`<option value="${x}"${x===TKD.rate?" selected":""}>${x}×</option>`).join("")}</select><span class="tkdTm">0:00 / 0:00</span></div>
<div class="tkdTip">畫面上左右拖＝快轉／倒退（拖得快、拖得長＝跳得遠，慢慢拖＝細調）；上下滑＝換下一部／上一部</div>`;
    document.body.appendChild(ov);tkdBind(ov);try{if(typeof vgBackPush==="function")vgBackPush(fb=>{if(fb===true&&ov.isConnected)ov.remove();});}catch(e){}}
  TKD.i=i;const x=TKD.L[i];if(!x)return;const v=ov.querySelector(".tkdV"),im=ov.querySelector(".tkdI"),isI=(x.k||"v")==="i";TKD.img=isI;ov.classList.toggle("tkdImg",isI);
  if(isI){v.pause();v.removeAttribute("src");v.load();v.hidden=true;im.hidden=false;im.src=tkdF(x.f);}else{im.hidden=true;im.removeAttribute("src");v.hidden=false;v.src=tkdF(x.f);v.playbackRate=TKD.rate;const pk='tkdpos:'+x.f;v.onloadedmetadata=()=>{const p=+LS.get(pk,0);if(p>5&&p<v.duration-5){v.currentTime=p;if(typeof toast==='function')toast('▶ 從上次看到的地方繼續',1500)}};let lt=0;v.ontimeupdate=()=>{if(Date.now()-lt<3000)return;lt=Date.now();LS.set(pk,v.duration&&v.currentTime>v.duration-5?0:Math.floor(v.currentTime))};v.play().catch(()=>{});}   /* V0.4.15 記住看到哪 */
  ov.querySelector(".tkdNm").innerHTML=`<b>@${tkdE(x.u)}</b><small>${i+1}／${TKD.L.length} · 📅 ${tkdD(x.t)} · ⬇ ${tkdD(tkdDl(x))} · ${x.mb} MB</small>`;
  const a=ov.querySelector(".tkdDl");a.href=tkdF(x.f,true);a.setAttribute("download",x.f);{const o=ov.querySelector(".tkdOf");o.style.display=isI?"":"none";o.onclick=e=>{e.preventDefault();ofSaveFile("dl",x.f)};const dn=ov.querySelector(".tkdDn");dn.style.display=isI?"none":"";dn.onclick=async e=>{e.preventDefault();const r=await api("/api/dl2gen",{f:x.f});if(!r||!r.ok)return toast("✖ "+((r&&r.message)||"失敗"),3000);GSI=GSI||[];GSI[1]=[r.img];LS.set("gslots",GSI);try{gPrev()}catch(_){}ov.style.display="none";const t=document.getElementById("tkdOv");if(t)t.remove();CUR="gen";LS.set("tab","gen");tabs();show();setTimeout(dnOpen,400);toast("🕺 影片放進第二格了：第一格放要換上去的人的照片",5000)}}   /* V0.4.19 */
  const n=TKD.L[i+1],nv=ov.querySelector(".tkdN");if(n&&(n.k||"v")==="v"){nv.src=tkdF(n.f);nv.load();}else{nv.removeAttribute("src");if(n){const p=new Image();p.src=tkdF(n.f);}}}   /* 下一部先載好 */
function tkdBind(ov){const v=ov.querySelector(".tkdV"),sk=ov.querySelector(".tkdSk"),tm=ov.querySelector(".tkdTm"),st=ov.querySelector(".tkdSt"),box=ov.querySelector(".tkdSw");
  const close=()=>{v.pause();v.removeAttribute("src");v.load();ov.remove();};
  v.ontimeupdate=()=>{if(!v.duration)return;if(!sk._drag)sk.value=Math.round(v.currentTime/v.duration*1000);tm.textContent=tkdT(v.currentTime)+" / "+tkdT(v.duration);};
  v.onended=()=>{if(TKD.i+1<TKD.L.length)tkdPlay(TKD.i+1);};v.onratechange=()=>{};
  sk.oninput=()=>{sk._drag=true;if(v.duration)v.currentTime=sk.value/1000*v.duration;};sk.onchange=()=>{sk._drag=false;};
  ov.querySelector(".tkdRt").onchange=e=>{TKD.rate=+e.target.value;v.playbackRate=TKD.rate;try{localStorage.setItem("tkdR",TKD.rate);}catch(x){}};
  ov.onclick=e=>{const b=e.target.closest("[data-k]");if(!b)return;const k=b.dataset.k;if(k==="dl")return;e.preventDefault();
    if(k==="x")close();else if(k==="pp")v.paused?v.play():v.pause();else if(k==="next"&&TKD.i+1<TKD.L.length)tkdPlay(TKD.i+1);else if(k==="prev"&&TKD.i>0)tkdPlay(TKD.i-1);};
  let g=null;   /* 跟影片快速瀏覽同一套：左右拖快轉（越快越遠，一次最多 10 分鐘或整部長度）、上下滑換部、點一下暫停 */
  st.addEventListener("pointerdown",e=>{if(TKD.img&&e.button===0){g={id:e.pointerId,x0:e.clientX,y0:e.clientY,t0:performance.now(),img:true};return;}if(!v.duration||e.button>0)return;g={id:e.pointerId,x0:e.clientX,y0:e.clientY,x:e.clientX,t:performance.now(),t0:performance.now(),base:v.currentTime,acc:0,on:false,max:Math.min(600,v.duration)};});
  st.addEventListener("pointermove",e=>{if(!g||e.pointerId!==g.id||g.img)return;const dx=e.clientX-g.x0,dy=e.clientY-g.y0;
    if(!g.on){if(Math.abs(dy)>14&&Math.abs(dy)>Math.abs(dx)){g.vert=true;return;}if(Math.abs(dx)<14||Math.abs(dx)<Math.abs(dy)*1.3)return;g.on=true;try{st.setPointerCapture(e.pointerId);}catch(x){}g.x=e.clientX;g.t=performance.now();box.style.display="block";}
    const now=performance.now(),ddx=e.clientX-g.x,dt=Math.max(8,now-g.t);g.x=e.clientX;g.t=now;const W=Math.max(200,st.getBoundingClientRect().width),sp=Math.abs(ddx)/dt,kk=Math.min(1,Math.max(0.12,(sp-0.05)/1.3));
    g.acc=Math.max(-g.max,Math.min(g.max,g.acc+ddx/W*g.max*1.6*kk));const tgt=Math.max(0,Math.min(v.duration-0.3,g.base+g.acc)),d=tgt-g.base,a=Math.abs(Math.round(d));
    box.querySelector("b").textContent=(d<0?"⏪ −":"⏩ +")+(a>=60?Math.floor(a/60)+":"+String(a%60).padStart(2,"0"):a+" 秒");box.querySelector("small").textContent=tkdT(tgt)+" / "+tkdT(v.duration);
    box.querySelector("u").style.width=Math.round(Math.abs(g.acc)/g.max*100)+"%";e.preventDefault();});
  st.addEventListener("pointerup",e=>{if(!g||e.pointerId!==g.id)return;const w=g;g=null;
    if(w.img){const dx=e.clientX-w.x0,dy=e.clientY-w.y0,ax=Math.abs(dx),ay=Math.abs(dy);if(Math.max(ax,ay)>50){const nx=(ax>ay?dx<0:dy<0);if(nx&&TKD.i+1<TKD.L.length)tkdPlay(TKD.i+1);else if(!nx&&TKD.i>0)tkdPlay(TKD.i-1);}return;}   /* 照片：左右或上下滑換張 */
    if(w.on){box.style.display="none";if(Math.abs(w.acc)>=0.5)v.currentTime=Math.max(0,Math.min(v.duration-0.3,w.base+w.acc));return;}
    const dy=e.clientY-w.y0;if(Math.abs(dy)>50&&performance.now()-w.t0<900){if(dy<0&&TKD.i+1<TKD.L.length)tkdPlay(TKD.i+1);else if(dy>0&&TKD.i>0)tkdPlay(TKD.i-1);return;}
    if(Math.abs(e.clientX-w.x0)<10&&Math.abs(dy)<10)v.paused?v.play():v.pause();});
  st.addEventListener("pointercancel",()=>{if(g&&g.on)box.style.display="none";g=null;});}

/* V0.3.35 📸 IG：貼 IG 貼文／Reels 網址 → 電腦下載（照片 JPG、影片 MP4）；下面是 IG 資料夾（從 TikLive 搬過來，功能一樣） */
function tkdSyncOn(){try{return localStorage.getItem("tkd_sync")!=="0";}catch(e){return true;}}
function tkdPend(){try{return JSON.parse(localStorage.getItem("tkd_pend")||"[]");}catch(e){return [];}}
function tkdPendSet(L){try{localStorage.setItem("tkd_pend",JSON.stringify(L));}catch(e){}}
let tkdPendBusy=false;
async function tkdPendTick(d){if(tkdPendBusy)return;let P=tkdPend();if(!P.length)return;const now=Date.now()/1000;P=P.filter(p=>now-p.t0<6*3600);
  if(!d){try{d=await api("/api/iginfo");}catch(e){return;}}if(!d)return;tkdPendBusy=true;
  try{const got=new Set(tkdGot()),todo=[];for(const r of (d.done||[]))for(const p of P)if(r.ok&&r.t>=p.t0&&p.txt.includes(r.url))for(const f of (r.files||(r.file?[r.file]:[]))){const k=(r.src||"ig")+"/"+f;if(!got.has(k)&&!todo.some(x=>x[0]===f)){todo.push([f,r.src||"ig"]);}}
    if(todo.length){const n=await tkdSave(todo);toast(`📲 已存 ${n} 個到這支手機（下載資料夾）`,5000);if(CUR==="ig")tkdLoad();}
    const busy=d.run||(d.q||[]).length;if(!busy)P=P.filter(p=>now-p.t0<120&&!(d.done||[]).some(r=>r.t>=p.t0&&p.txt.includes(r.url)));tkdPendSet(P);}finally{tkdPendBusy=false;}}
if(!window.__tkdPendIv){window.__tkdPendIv=setInterval(()=>{if(document.hidden||!tkdPend().length)return;tkdPendTick();},15000);document.addEventListener("visibilitychange",()=>{if(!document.hidden&&tkdPend().length)setTimeout(()=>tkdPendTick(),1500);});}
async function igckPaint(n){const e=$("#igckS");if(!e)return;let j=null;try{j=await api("/api/igck");}catch(x){}   // V0.4.17 照搬 YT Download：三個值、保護狀態
  const mm=x=>x<0?'直到重貼':x>=3600?`${Math.round(x/360)/10} 小時`:`${Math.max(1,Math.round(x/60))} 分鐘`;
  e.textContent=!j||!j.set?"（沒存）":j.miss&&j.miss.length?"（⚠ 少了 "+j.miss.join('、')+"）":j.block?"（⏸ 暫停中）":j.user?`（✔ @${j.user}）`:j.who_err?"（⚠ 已存，問不到帳號）":"（✔ 已存，問帳號中…）";
  const w=$("#igckW");if(w){w.style.display=j&&j.set?"":"none";w.innerHTML=j&&j.set?((j.miss&&j.miss.length?`<div style="color:var(--red)">⚠ 還少了：${j.miss.join('、')}（舊版只存了 sessionid）→ 下面三格重貼一次</div>`:'')+(j.user?`目前用的 IG 小號：<b>@${esc(j.user)}</b>`:j.asking?'問 IG 這是哪個帳號…（會排在保護間隔後面，最多等 20 秒）':j.who_err?`<span style="color:var(--red)">⚠ 問不到是哪個帳號：${esc(j.who_err)}</span>`:j.full?'問 IG 這是哪個帳號…':'')
    +(j.block?`<div style="color:var(--red);margin-top:4px">⏸ 用登入的 IG 暫停 ${mm(j.block)}：${esc(j.why||'')}</div>`:'')+(j.pub_block?`<div style="color:var(--red);margin-top:4px">⏸ IG 暫時擋這台電腦的網路：不登入的也停 ${mm(j.pub_block)}（跟帳號無關）</div>`:'')
    +`<div class="mu" style="margin-top:4px;font-size:12px">這一小時用登入問了 ${j.hits_h}／30 次、今天 ${j.hits_d}／150 次；不登入 ${j.pub_h}／60 次</div>`+' <button class="pill" id="igckR" style="height:28px">🔄 問帳號</button>'):"";
    const r=$("#igckR");if(r)r.onclick=async()=>{r.disabled=true;r.textContent="排隊問 IG…";await api("/api/igck",{recheck:1}).catch(()=>{});setTimeout(igckPaint,25000)}}
  if(j&&j.set&&j.full&&!j.user&&!j.who_err&&(n||0)<12)setTimeout(()=>igckPaint((n||0)+1),5000)}   // V0.4.24 問完一定顯示帳號或原因
// ---- V0.4.29 ⚡ Stable 分頁：stable-diffusion.cpp（C++／CUDA 引擎，跟 ComfyUI 分開；模型跟 ComfyUI 共用）
let SDI=null,SDK=LS.get('sdk','fastwan'),SDR='',SDLOG=false;
const sdP=()=>(SDI&&SDI.presets||[]).find(p=>p.key===SDK)||(SDI&&SDI.presets||[])[0];
// ================= 🎤 AI 唱歌實驗室（V0.4.61）：一支影片、好幾種方法一起跑，比哪一種真的找得到「主播自己在唱」
let GPU_T=null;
function gpuCard(m){const on=m.online,v=m.vram,r=m.ram;
  const vbar=v&&v[1]?`<div class="mu" style="font-size:12px;margin-top:4px">顯存剩 ${fmtB(v[0])}／${fmtB(v[1])}<div style="height:6px;border-radius:4px;background:#2a2f3a;margin-top:3px;overflow:hidden"><div style="height:100%;width:${Math.max(2,Math.round((1-(v[0]||0)/v[1])*100))}%;background:${on?'var(--accent)':'#555'}"></div></div></div>`:'';
  const ram=r&&r[1]?`<div class="mu" style="font-size:12px">記憶體剩 ${fmtB(r[0])}／${fmtB(r[1])}</div>`:'';
  const tag=m.me?'<span class="pcm" style="background:#2a2f3a;padding:1px 6px;border-radius:6px;font-size:11px">本機</span>':'<span class="pcm" style="background:#3a2f4a;padding:1px 6px;border-radius:6px;font-size:11px">幫手</span>';
  const st=on?(m.busy?'<b style="color:#ffb454">● 正在算圖'+(m.job?' #'+m.job:'')+'</b>'+(m.pend?`（還排 ${m.pend}）`:''):'<b style="color:#45d483">● 在線、有空</b>'):'<b style="color:#ff6b6b">● 連不到</b>';
  return `<section class="gcard"><div class="row" style="justify-content:space-between;align-items:center;gap:8px">
    <div><b style="color:var(--strong);font-size:15px">${esc(m.name||'')}</b> ${tag}${m.pc?` <span class="mu" style="font-size:12px">${esc(m.pc)}</span>`:''}</div>
    ${m.me?'':`<button class="pill" data-hdel="${esc(m.url)}" style="font-size:12px">移除</button>`}</div>
    <div style="margin:4px 0 2px;font-size:13px">${st}</div>
    ${on?`<div class="mu" style="font-size:12.5px">${esc(m.gpu||'')}${m.ver?'　ComfyUI '+esc(m.ver):''}</div>${vbar}${ram}`:`<div class="mu" style="font-size:12px">${esc(m.why||m.err||m.url||'')}</div>`}
    ${on?`<div class="mu" style="font-size:12px;margin-top:4px"><button class="pill" data-mclr="${esc(m.me?'':m.url)}" style="font-size:12px">🧹 清記憶體</button> ${m.mem?`${new Date(m.mem.t*1000).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'})} 清過，記憶體剩 ${fmtB(m.mem.before.ram||0)} → ${fmtB(m.mem.after.ram||0)}`:'做完 1 分鐘會自己清'}</div>`:''}
    <div style="margin-top:6px"><button class="pill" onclick="cleanOpen(this.dataset.u)" data-u="${esc(m.me?'':m.url)}" style="font-size:13px">🗑 清理模型檔</button></div>
    ${hjDl(m)}${hjLine(m)}
  </section>`}
// V0.4.83 幫手那張卡：4080 上的下載小程式連上了沒、是不是舊版；下載進度（排隊／下載中／失敗會不會自動再試／停了）＋停止鈕
function hjDl(m){const h=m.dlh;if(m.me||!h)return '';
  const t=h.on?`<b style="color:#45d483">● 已連上</b>${h.ver?'（'+esc(h.ver)+'）':''}${h.old?' <b style="color:#ffb454">是舊版，請換成新的 helper.py（這頁最下面可以下載）</b>':''}`
    :(h.age==null?'還沒開（要從這邊叫它下載模型才需要，做法在這頁最下面）':'<b style="color:#ffb454">○ 沒連上</b>（到那台點兩下 run_dl_helper.bat）');
  const c=h.ctl,B=(op,x,k)=>`<button class="pill ${k||''}" data-hctl="${op}" style="font-size:12.5px">${x}</button>`;
  return `<div class="mu" style="font-size:12px;margin-top:4px">⬇ 下載小程式：${t}</div>`+(h.on?`<div class="row" style="gap:6px;flex-wrap:wrap;margin-top:6px">${m.online?'':B('open','▶ 打開 4080 的 ComfyUI','acc')}${h.au==='1'?B('auto_off','✔ 開機自己啟動（按一下取消）'):B('auto_on','🔌 設成開機自己啟動')}${B('cnaux','🦴 裝抓骨架的節點')}${h.net?`<button class="pill ${h.corp?'acc':''}" data-hcorp="${h.corp?0:1}" style="font-size:12.5px">${h.corp?'✔ 這裡是公司（按一下取消）':'🏢 這裡是公司'}</button>`:''}</div>${h.net?`<div class="mu" style="font-size:12.5px;margin-top:4px">📶 4080 現在連到：<b>${esc(h.nn||'（問不到名稱）')}</b></div>`:''}${h.corp?'<div class="mu" style="font-size:12px;margin-top:4px">🏢 公司網路：大的模型先擱置，等你放行。換到家裡或手機熱點就自動接著抓。</div>':''}`:(h.age==null||!h.on?`<div class="mu" style="font-size:12.5px;margin-top:4px">要從這邊打開 4080，下載小程式必須先開著。到 4080 點兩下 <code>run_dl_helper.bat</code>；開了以後按「設成開機自己啟動」，下次開機登入就會自己開。</div>`:''))
    +(h.cl&&(h.cl.left||h.cl.n)?`<div class="mu" style="font-size:12px;margin-top:4px">🧹 算完就刪：${h.cl.left?`還有 ${h.cl.left} 個檔${h.on?'等著刪':'，等下載小程式打開就會刪'}`:'4080 那邊都清乾淨了'}${h.cl.n?`（一共刪過 ${h.cl.n} 個）`:''}${h.cl.err?`　<span style="color:#ffb454">${esc(h.cl.err)}</span>`:''}</div>`:'')
    +(c?`<div style="font-size:12.5px;margin-top:4px;color:${c.st==='fail'?'#ff6b6b':'#45d483'}">🖥 ${esc(c.msg||'')}</div>`:!m.online&&h.cu==='1'?(h.ls==='0'?'<div class="mu" style="font-size:12.5px;margin-top:4px;color:#ffb454">4080 的 ComfyUI 可能沒加 --listen，請用 run_helper.bat 開</div>':'<div class="mu" style="font-size:12.5px;margin-top:4px">ComfyUI 開了，還在準備，等它在線</div>'):'')}
async function hCtl(b,op){if(op==='cnaux'&&!confirm('在 4080 安裝抓骨架的節點？已經裝過就不用再按。要下載幾百 MB，過幾分鐘好；裝好以後 4080 的 ComfyUI 要關掉再打開一次。'))return;b.disabled=true;const r=await api('/api/helpers',{a:'ctl',op}).catch(()=>({message:'連不到電腦'}));toast(r.message||(r.ok?'好了':'失敗'),r.ok?3500:8000);if(r.ok&&op==='open'){for(let i=0;i<16;i++){await new Promise(x=>setTimeout(x,1500));let h=null;try{h=await api('/api/helpers')}catch(e){}const c=h&&h.dlh&&h.dlh.ctl,on=h&&(h.helpers||[]).some(x=>x.online);if(c&&c.msg)toast(c.msg,c.st==='fail'?8000:2500);if(on){toast('4080 已在線',3500);break}if(c&&c.st==='fail')break;if(i===15)toast((h&&h.helpers&&h.helpers[0]&&(h.helpers[0].why||h.helpers[0].err))||'等了一陣子還沒在線。請看 4080 有沒有跳出黑色視窗；沒有的話用 run_helper.bat 開',8000)}}b.disabled=false;GLT=0}
function hjLine(m){const j=(m.jobs||[]).slice(-1)[0];if(!j)return '';const S='class="mu" style="font-size:12px;margin-top:4px"',n=`${j.done||0}/${j.total||0}`;
  const stop=`<button class="pill" data-hstop="${esc(m.url)}" data-hid="${esc(j.id)}" style="font-size:11px;height:24px;margin-left:6px">停止</button>`;
  const bar=`<div style="height:6px;border-radius:4px;background:#2a2f3a;margin-top:3px;overflow:hidden"><div style="height:100%;width:${j.pct||0}%;background:#45d483"></div></div>`;
  if(j.kind==='delete')return `<div ${S}>🗑 刪模型：${j.state==='done'?'做完了，'+esc(j.now||''):j.state==='fail'?`<b style="color:#ff6b6b">${esc(j.err||'失敗')}</b>${j.retry?'（會自動再試）':''}`:j.state==='stop'?'取消了':m.dlh&&!m.dlh.on?'<b style="color:#ffb454">等它的小程式打開（到那台點兩下 run_dl_helper.bat）</b>':'等那台處理…'}</div>`;
  if(j.state==='done')return `<div class="mu" style="font-size:12px;margin-top:4px;color:#45d483">⬇ 模型下載完成 ${j.total}/${j.total}</div>`;
  if(j.state==='stop')return `<div ${S}>⬇ 下載停了（${n}）。再按一次「叫它下載」會從斷的地方接著抓。</div>`;
  if(j.state==='fail')return `<div ${S}>⬇ 下載模型 ${n}　<b style="color:#ff6b6b">${esc(j.err||'失敗')}</b><br>${j.retry?'小程式會自動再試，從斷的地方接著抓。'+stop:'這個要先處理好，再按一次「叫它下載」。'}</div>`;
  if(j.away)return `<div ${S}><b style="color:#ffb454">🏢 下載已擱置（${fmtB(j.size)}）</b>：連到「${esc(j.net)}」，而且超過 ${j.gb} GB。 <button class="pill acc" data-hgo="${esc(m.url)}" data-hid="${esc(j.id)}" style="font-size:12px">✔ 放行</button>${stop}</div>`;
  if(j.held)return `<div ${S}>🚦 效能調度按了「先停」：下載模型先停著（${n}），放行後自己接著抓${stop}</div>`;
  if(j.state==='wait')return `<div ${S}>⬇ 排好了，等那台的小程式來拿${m.dlh&&m.dlh.on&&m.dlh.old?'。<b style="color:#ffb454">那台的小程式是舊版，要先換成新的 helper.py 才會開始</b>（這頁最下面可以下載；舊版斷線時會把沒抓完的檔當成完成）':m.dlh&&!m.dlh.on?'。<b style="color:#ffb454">它還沒連上</b>：到那台點兩下 run_dl_helper.bat 就會開始':'…'}${stop}</div>`;
  return `<div ${S}>⬇ 下載模型 ${n}${j.now?'　'+esc(j.now):''}${j.quiet>90?`　<b style="color:#ffb454">${j.quiet} 秒沒消息（小程式關了？再打開它會接著抓）</b>`:''} <button class="pill" data-hgo="${esc(m.url)}" data-hid="${esc(j.id)}" data-rt0="${j.rate||0}" style="font-size:11px;height:24px">🐢 ${j.rate?`每秒 ${j.rate} MB`:'不限速'}</button>${stop}${bar}</div>`}
async function rGpu(again){
  const typing=document.activeElement&&['hUrl','hName','sWf','sDir'].includes(document.activeElement.id);
  if(again&&typing){clearTimeout(GPU_T);GPU_T=setTimeout(()=>rGpu(true),6000);return}   // 正在打字就先不刷新，不然輸入框會被洗掉
  let d;try{d=await api('/api/helpers')}catch(e){if(!again)$('#v').innerHTML='<div class="gcard">連不到電腦</div>';return}
  if(CUR!=='gpu')return;if(!d||!d.ok)return;
  const cards=[gpuCard(d.me)].concat((d.helpers||[]).map(h=>gpuCard(Object.assign(h,{dlh:d.dlh})))).join('');
  const bindDel=()=>{$$('[data-mclr]').forEach(b=>b.onclick=async()=>{b.disabled=true;b.textContent='清理中…';const r=await api('/api/helpers',{a:'memclear',url:b.dataset.mclr});toast(r.ok?'🧹 '+r.message:(r.message||'失敗'),6000);rGpu(true)});$$('[data-hctl]').forEach(b=>b.onclick=async()=>{await hCtl(b,b.dataset.hctl);setTimeout(()=>CUR==='gpu'&&rGpu(true),1500)});$$('[data-hcorp]').forEach(b=>b.onclick=async()=>{b.disabled=true;const r=await api('/api/helpers',{a:'corp',on:b.dataset.hcorp==='1'}).catch(()=>({message:'連不到電腦'}));toast(r.message||'',6000);rGpu(true)});$$('[data-hdel]').forEach(b=>b.onclick=async()=>{if(!confirm('移除這台幫手？'))return;await api('/api/helpers',{a:'del',url:b.dataset.hdel});rGpu(true)});
    $$('[data-hgo]').forEach(b=>b.onclick=()=>dlGo(b.dataset.hgo,b.dataset.hid,b.dataset.rt0==null?null:+b.dataset.rt0));$$('[data-hstop]').forEach(b=>b.onclick=async()=>{if(!confirm('停止下載？抓到一半的會留著，之後再按下載會接著抓。'))return;await api('/api/helpers',{a:'dlstop',url:b.dataset.hstop,id:b.dataset.hid});rGpu(true)})};
  const lo=/^(localhost$|127\.|\[::1\])/.test(location.hostname),crurl=lo?'<把這裡換成手機連這個App的網址>':location.origin;
  if(again&&$('#gpuCards')){$('#gpuCards').innerHTML=cards;bindDel();const hd=$('#hDisp');if(hd&&document.activeElement!==hd)hd.checked=d.dispatch==='test';clearTimeout(GPU_T);GPU_T=setTimeout(()=>rGpu(true),6000);return}
  const disp=d.dispatch==='test';
  $('#v').innerHTML=`<div id="gpuRoot" style="display:grid;gap:12px">
    <p class="mu" style="font-size:13px;margin:0">兩台顯示卡的現況。4080 當幫手，這頁從 3060（或手機）就看得到，不用開兩套。</p>
    <div id="gpuCards" style="display:grid;gap:12px">${cards}</div>
    <section class="gcard"><b style="color:var(--strong);font-size:14px">➕ 加一台幫手（4080 上的 ComfyUI）</b>
      <p class="mu" style="font-size:12.5px;margin:6px 0">在 4080 開好 ComfyUI（開機指令要加 <code>--listen</code>），填它的網址。同一個 Tailscale 網路就用 4080 的 Tailscale 位址，例如 <code>http://100.x.x.x:8188</code>。</p>
      <div class="row" style="gap:6px;flex-wrap:wrap"><input id="hUrl" placeholder="http://100.x.x.x:8188" autocomplete="off" style="flex:1;min-width:170px">
      <input id="hName" placeholder="名稱（例如 4080 幫手）" autocomplete="off" style="flex:1;min-width:120px"><button class="pill acc" id="hAdd">加入</button></div></section>
    <section class="gcard"><b style="color:var(--strong);font-size:14px">📥 4080 的模型從哪裡拿</b>
      <label class="row" style="gap:8px;font-size:13.5px;flex-wrap:nowrap;margin:8px 0"><input type="checkbox" id="sOnly" ${d.src.only?'checked':''}><span>只跟 3060 拿，不上網抓</span></label>
      <div class="mu" style="font-size:12.5px;overflow-wrap:anywhere">3060 的模型資料夾：${d.src.dirs.length?d.src.dirs.map(esc).join('、'):'還不知道（打開 3060 的 ComfyUI 就會自己找到）'}</div>
      <div class="row" style="gap:6px;margin-top:6px"><input id="sDir" class="gsel" style="flex:1;min-width:0" placeholder="還放在別的地方才要填，好幾個用 ; 隔開" value="${esc(d.src.extra)}"><button class="pill" id="sDirG">儲存</button></div>
      <div style="font-size:13.5px;margin-top:12px"><b>🏢 在公司的時候</b>　加起來 <select id="sGb" class="gsel" style="width:auto">${[...new Set([0,1,2,3,5,10,d.src.gb])].sort((a,b)=>a-b).map(v=>`<option value="${v}" ${v===d.src.gb?'selected':''}>${v} GB</option>`).join('')}</select> 以下自動下載，超過的先擱置</div>
      <div class="mu" style="font-size:12.5px;margin-top:6px">公司的 Wi-Fi：${d.src.wifi.length?d.src.wifi.map(w=>`<button class="pill" data-wfx="${esc(w)}" style="font-size:12px">${esc(w)} ✕</button>`).join(' '):'還沒有。到公司按上面 4080 卡片的「🏢 這裡是公司」就好，或先在這裡打名稱'}</div>
      <div class="row" style="gap:6px;margin-top:6px"><input id="sWf" class="gsel" style="flex:1;min-width:0" placeholder="公司 Wi-Fi 名稱"><button class="pill" id="sWfG">加入</button></div></section>
    <section class="gcard"><label class="row" style="gap:8px;font-size:13.5px;align-items:flex-start;flex-wrap:nowrap"><input type="checkbox" id="hDisp" ${disp?'checked':''} style="margin-top:3px">
      <span style="flex:1;min-width:0"><b>排隊的工作，兩台分著跑</b><br><span class="mu" style="font-size:12px">打開後：排隊有兩個以上，這台在算第一個時，第二個會交給有空的幫手（它要有那個流程的模型）。照片、影片從這台傳過去，成品抓回這台，歷史紀錄都在這台。同一支影片還是一台算。幫手的顯示卡被別的程式用掉一大半時不會去搶。<br>生圖頁「用哪台算」直接選了幫手的工作不看這個開關：一定交給那台（這台再忙也交；那台沒開就等它）。</span></span></label></section>
    <section class="gcard"><b style="color:var(--strong);font-size:14px">🔎 幫手跑得了哪個流程？</b>
      <p class="mu" style="font-size:12.5px;margin:6px 0">幫手那台要自己有模型才能幫忙。選一個流程，看它還缺什麼。</p>
      <div class="row" style="gap:6px;flex-wrap:wrap"><select id="hWf" style="flex:1;min-width:180px">${(d.wfs||[]).map(n=>`<option ${n===LS.get('hwf','🧑 影片換人（換成照片裡的人）')?'selected':''}>${esc(n)}</option>`).join('')}</select><button class="pill" id="hCan">檢查</button></div>
      <div id="hCanR" style="font-size:12.5px;margin-top:8px"></div></section>
    <section class="gcard"><b style="color:var(--strong);font-size:14px">⬇ 遠端下載小程式（讓 3060／手機叫 4080 自己下載模型）</b>
      <ol class="mu" style="font-size:12.5px;margin:6px 0;padding-left:18px;line-height:1.7">
      <li>在 4080 用瀏覽器打開這一頁（跟手機同一個網址），按 <a class="pill" href="/api/helpers?gethelper=1" download="helper.py" style="font-size:12px;text-decoration:none">⬇ 下載 helper.py</a>，放進 4080 的 ComfyUI 資料夾（有 run_nvidia_gpu.bat 的那一層）。</li>
      <li>同一層存一個 <code>run_dl_helper.bat</code>，內容如下（網址、密語都填好了，整段複製就行）。</li>
      <li>點兩下打開它，視窗開著就好。上面那張幫手卡會寫「下載小程式 ● 已連上」。</li></ol>
      <pre id="hDlBat" style="white-space:pre-wrap;word-break:break-all;font-size:11.5px;background:#0b0e13;border:1px solid #2a2f3a;border-radius:8px;padding:8px;margin:0">@echo off
cd /d "%~dp0"
.\\python_embeded\\python.exe -s helper.py --cr ${esc(crurl)} --key ${d.key||''}
pause</pre>
      <button class="pill" id="hDlC" style="margin-top:6px">📋 複製</button>
      ${lo?'<p class="mu" style="font-size:12px;margin:8px 0 0;color:#ffb454">你現在是在 3060 本機開這頁，網址我填不出來。用手機（或在 4080 上）開這頁再複製，網址就會自動填好。</p>':''}
      <p class="mu" style="font-size:12px;margin:8px 0 0">這支會下載模型，也會在圖做好、3060 收好之後，把這台的照片和成品刪掉（照片／影片不經過它傳）。斷線會自己從斷的地方接著抓，下載時不讓電腦自動睡著（蓋上螢幕還是會睡）。之後它會跟著這邊自己更新，不用再換檔。</p></section>
    <section class="gcard"><b style="color:var(--strong);font-size:14px">幫手那台的啟動檔（算圖用）</b>
      <p class="mu" style="font-size:12.5px;margin:6px 0">在幫手那台的 ComfyUI 資料夾（有 run_nvidia_gpu.bat 的那層）新增一個 <code>run_helper.bat</code>，內容如下，之後都點它開：</p>
      <pre id="hBat" style="white-space:pre-wrap;word-break:break-all;font-size:11.5px;background:#0b0e13;border:1px solid #2a2f3a;border-radius:8px;padding:8px;margin:0">@echo off
cd /d "%~dp0"
if exist "_work" rmdir /s /q "_work"
mkdir "_work\\in" "_work\\out"
.\\python_embeded\\python.exe -s ComfyUI\\main.py --windows-standalone-build --listen --disable-auto-launch --input-directory "%~dp0_work\\in" --output-directory "%~dp0_work\\out" --temp-directory "%~dp0_work"
pause</pre>
      <button class="pill" id="hBatC" style="margin-top:6px">📋 複製</button>
      <ul class="mu" style="font-size:12.5px;margin:8px 0 0;padding-left:18px;line-height:1.7">
      <li>不會自己跳出瀏覽器；黑色視窗可以縮小，關掉它＝關掉幫手。</li>
      <li>傳過去的照片、影片和算好的成品只放在 <code>_work</code> 這個工作夾，每次啟動會先清空。成品算完就抓回這台，歷史紀錄只在這台。</li>
      <li>幫手那台長期留著的只有模型檔，和 ComfyUI 自己的運作紀錄（沒有圖，也沒有提示詞內容）。</li></ul></section>
  </div>`;
  const sSet=async(b,f)=>{const r=await api('/api/helpers',b).catch(()=>({message:'連不到電腦'}));toast(r.message||'失敗',r.ok?4000:8000);if(r.ok&&f!==0)rGpu()};
  $('#sOnly').onchange=e=>sSet({a:'srconly',on:e.target.checked},0);$('#sGb').onchange=e=>sSet({a:'corpgb',gb:+e.target.value},0);$('#sDirG').onclick=()=>sSet({a:'srcdir',path:$('#sDir').value});$('#sWfG').onclick=()=>sSet({a:'wifi',name:$('#sWf').value,on:true});$$('[data-wfx]').forEach(b=>b.onclick=()=>{if(confirm(`「${b.dataset.wfx}」不算公司的網路？`))sSet({a:'wifi',name:b.dataset.wfx,on:false})});
  $('#hAdd').onclick=async()=>{const u=$('#hUrl').value.trim();if(!u)return toast('請先填網址');const r=await api('/api/helpers',{a:'add',url:u,name:$('#hName').value.trim()});toast(r.ok===false?(r.message||'失敗'):'加好了',3500);rGpu(true)};
  bindDel();
  $('#hCan').onclick=async()=>{const wf=$('#hWf').value,R=$('#hCanR');LS.set('hwf',wf);R.innerHTML='<span class="mu">檢查中…（要問幫手幾秒）</span>';let r;try{r=await api(U('/api/helpers',{can:wf}))}catch(e){R.textContent='✖ 問不到';return}
    if(!r.can||!r.can.length){R.innerHTML='<span class="mu">還沒有加幫手</span>';return}
    R.innerHTML=r.can.map(c=>{if(c.ok)return `<div><b style="color:#45d483">✔ ${esc(c.name||'幫手')}：都有了，可以幫忙跑這個流程</b></div>`;
      if(c.err)return `<div><b style="color:#ff6b6b">✖ ${esc(c.name||'幫手')}：${esc(c.err)}</b></div>`;
      const tot=(c.miss||[]).reduce((a,m)=>a+(+m.size||0),0);
      return `<div><b style="color:#ffb454">${esc(c.name||'幫手')} 還缺：</b>${(c.nodes||[]).length?`<div class="mu">節點（ComfyUI 太舊或沒裝擴充）：${c.nodes.map(esc).join('、')}</div>`:''}
        ${(c.miss||[]).length?`<ul class="mu" style="margin:4px 0;padding-left:18px;line-height:1.6">${c.miss.map(m=>`<li>${esc(m.file)} <span style="opacity:.7">→ models/${esc(m.folder||'')}${m.size?'　'+fmtB(m.size):''}</span></li>`).join('')}</ul><div class="mu">共 ${c.miss.length} 個${tot?'、約 '+fmtB(tot):''}。</div>
        ${c.hasurl?`<button class="pill acc" data-hdl="${esc(c.url)}" style="margin-top:6px;font-size:12px">⬇ 叫 ${esc(c.name||'幫手')} 自己下載這些（要先在下面開好「遠端下載小程式」）</button>`:`<div class="mu" style="font-size:12px">CR 不知道這些的網址，請在 4080 的 ComfyUI 範本頁按「全部下載」。</div>`}`:''}</div>`}).join('');
    $$('[data-hdl]').forEach(b=>b.onclick=async()=>{b.disabled=true;const r=await api('/api/helpers',{a:'dl',url:b.dataset.hdl,wf});b.disabled=false;
      toast(r.ok===false?(r.message||'失敗'):(r.queued?`排了 ${r.queued} 個。`+(r.old?'那台的小程式是舊版：先換成新的 helper.py（這頁最下面可以下載）才會開始':r.on?'那台馬上會開始抓，進度在上面那張卡':'那台的小程式還沒連上：到那台點兩下 run_dl_helper.bat 就會開始'):'這些已經在排／下載中了，進度在上面那張卡'),9000);rGpu(true)})};
  $('#hBatC').onclick=async()=>{try{await navigator.clipboard.writeText($('#hBat').textContent);toast('複製好了')}catch(e){toast('複製不了，請長按選取')}};
  $('#hDlC').onclick=async()=>{try{await navigator.clipboard.writeText($('#hDlBat').textContent);toast('複製好了')}catch(e){toast('複製不了，請長按選取')}};
  $('#hDisp').onchange=async e=>{const r=await api('/api/helpers',{a:'dispatch',mode:e.target.checked?'test':'off'});toast(r.dispatch==='test'?'排隊的工作會分給有空的幫手':'只用本機')};
  clearTimeout(GPU_T);GPU_T=setTimeout(()=>rGpu(true),6000);
}
async function rSd(again){let r;try{r=await api('/api/sd')}catch(e){if(!again)$('#v').innerHTML='<div class="gcard">連不到電腦</div>';return}
  if(CUR!=='sd')return;SDI=r;if(!again||!$('#sdRoot')){sdBuild();return}sdSt();sdMod();sdRes()}
function sdBuild(){const P=sdP();if(P)SDK=P.key;
  $('#v').innerHTML=`<div id="sdRoot" style="display:grid;gap:12px">
<section class="gcard" style="border-color:var(--accent)"><b style="color:var(--strong);font-size:16px">🎤 產品介紹影片（測試中）</b>
<p class="mu" style="font-size:13px;margin:6px 0">兩張照片（主講人＋產品）→ 約 10 秒、會講話有聲音的影片。用你電腦上的 ComfyUI 跑：先合成「主講人在台上拿著產品」，再把台詞切成 5 秒一段、每段對嘴講話，最後接成一支。台詞寫兩句左右＝約 10 秒。</p>
<button class="btn" id="sdStg" style="width:100%">🎤 開始做產品介紹影片</button></section>
<section class="gcard"><b style="color:var(--strong);font-size:16px">📹 實拍影片＋產品放手上（測試中）</b>
<p class="mu" style="font-size:13px;margin:6px 0">你自己拍一段（手攤開或拿著東西，3～5 秒）＋產品 render 圖 → 先把產品放進影片第一格的手上，再用「影片換角色」把整支影片換成手上有產品的樣子。動作、會議室都是你實拍的，最穩。</p>
<button class="btn" id="sdVp" style="width:100%">📹 開始</button></section>
<section class="gcard"><b style="color:var(--strong);font-size:16px">🔄 產品在手上展開／折疊（測試中）</b>
<p class="mu" style="font-size:13px;margin:6px 0">你的照片＋產品「收起來」和「展開」兩張 render → 做出兩張「拿著產品」的圖（收起來、展開），再用首尾幀讓產品在手上變形。</p>
<button class="btn" id="sdMf" style="width:100%">🔄 開始</button></section>
<section class="gcard"><b style="color:var(--strong);font-size:16px">⚡ FastH3 快速影片（測試中）</b>
<p class="mu" style="font-size:13px;margin:6px 0">ComfyUI 官方新範本：MiniMax H3 蒸餾成 8 步＋稀疏注意力，一樣有聲音、會講話，<b>應該比現在的 H3 快很多</b>。要多下載一個 20.6GB 的模型（文字編碼器、VAE 跟現在的 H3 共用）。做好後生圖頁會多兩個流程：「⚡ FastH3 照片動起來」「⚡ FastH3 首尾幀」，產品介紹影片也可以選它。</p>
<button class="btn" id="sdFh" style="width:100%">⚡ 準備 FastH3（做流程＋下載模型）</button><div id="sdFhS" class="mu" style="font-size:12.5px;margin-top:6px"></div></section>
<section class="gcard"><b style="color:var(--strong);font-size:16px">👗 Lucy 只換衣服（測試中）</b>
<p class="mu" style="font-size:13px;margin:6px 0">不用遮罩：放一支影片＋一句話（例如「換成粉色絲綢旗袍，立領、短袖、刺繡」），只換衣服，人、臉、手、動作、背景都照原本的（Lucy Edit 1.1，Wan2.2 5B）。要先在 ComfyUI 裝好 <b>Lucy-Edit-ComfyUI</b> 擴充；模型約 10GB，按下面就會排下載。</p>
<div class="psbar"><span class="mu">畫質</span><button class="pill" data-lus="832">832（快）</button><button class="pill" data-lus="1024">1024</button><button class="pill" data-lus="1280">1280（最清楚、最慢）</button></div>
<label class="row" style="gap:6px;font-size:13px;margin:4px 0 8px"><input type="checkbox" id="sdLuUp"> 做完自動用 SeedVR2 放大到 1080p（照著做好的影片補細節，不會改長相；第一次要下載模型）</label>
<div class="mu" style="font-size:12px;margin-bottom:8px">超過 3.4 秒的影片會自動分段（最多約 13 秒），每段接著上一段做，最後接成一支、放回原本的聲音。</div>
<button class="btn" id="sdLu" style="width:100%">👗 開始（打開生圖頁、選好流程）</button><div id="sdLuS" class="mu" style="font-size:12.5px;margin-top:6px"></div></section>
<section class="gcard"><b style="color:var(--strong);font-size:16px">🗣 照稿對嘴（發音最準，測試中）</b>
<p class="mu" style="font-size:13px;margin:6px 0">AI 自己講如果發音不準，用這個：<b>先把稿念成聲音</b>（電腦內建語音念，或上傳一段聲音檔：同事念的、翻譯 App 念的都可以），再讓照片裡的人<b>照這段聲音對嘴</b>（LTX-2.3 官方範本）。字一定念對，嘴型照聲音；日文、韓文也一樣。</p>
<button class="btn" id="sdIa" style="width:100%">🗣 開始</button></section>
<details class="gcard" id="sdOld" ${LS.get('sdold',false)?'open':''}><summary style="cursor:pointer"><b>🧪 以前測過的（sd.cpp：Z-Image、FastWan、Wan 5B、H3）</b> <span class="mu" style="font-size:12px">效果不好，先收起來；模型都還在</span></summary><div style="display:grid;gap:12px;margin-top:10px">
<section class="gcard"><b style="color:var(--strong)">⚡ Stable（stable-diffusion.cpp）</b>
<p class="mu" style="font-size:13px;margin:6px 0 0">用 C++ 直接叫顯示卡（CUDA）跑，不經過 Python，比較省記憶體。<b>跟「🎨 Comfy」完全分開</b>：這裡出錯不會影響 Comfy 生圖；模型跟 ComfyUI 共用，同一個檔不會下載兩次。這裡跑的時候 Comfy 生圖會先等。</p>
<div id="sdSt" style="margin-top:8px"></div></section>
<section class="gcard"><div class="ghd"><span class="gnum">1</span><b>選要測的</b></div>
<div class="row" style="gap:6px;flex-wrap:wrap;margin-top:6px" id="sdPk">${SDI.presets.map(p=>`<button class="pill ${p.key===SDK?'acc':''}" data-k="${p.key}">${esc(p.name)}</button>`).join('')}</div>
<div class="mu" style="font-size:12.5px;margin-top:6px" id="sdDesc"></div><div id="sdMod" style="margin-top:6px"></div></section>
<section class="gcard" id="sdImgC"><div class="ghd"><span class="gnum">2</span><b>照片（可以不選）</b></div>
<label class="drop" style="display:block;margin-top:6px;text-align:center;cursor:pointer" id="sdDrop"><input type="file" accept="image/*" id="sdF" hidden><div id="sdImgV"></div></label>
<div class="mu" style="font-size:12px;margin-top:4px">選了就當影片的第一格；不選＝只照文字做。<a href="#" id="sdImgX">清掉照片</a></div></section>
<section class="gcard"><div class="ghd"><span class="gnum">3</span><b>提示詞</b></div>
<textarea id="sdT" style="width:100%;box-sizing:border-box;min-height:90px;margin-top:6px" placeholder="例如：a young woman in a pink dress dancing in a sunny park, smooth motion">${esc(LS.get('sdp',''))}</textarea>
<div class="row" style="gap:6px;flex-wrap:wrap;margin-top:8px;align-items:center" id="sdSz"></div>
<div class="row" style="gap:6px;flex-wrap:wrap;margin-top:6px;align-items:center" id="sdFr"></div>
<div class="row" style="gap:6px;margin-top:6px;align-items:center"><span class="mu">種子</span><input id="sdSeed" class="gsel" inputmode="numeric" placeholder="空白＝隨機（要跟 Comfy 比就填同一個數字）" value="${esc(LS.get('sdseed',''))}"></div>
<div class="row" style="gap:8px"><button class="btn" id="sdGo" style="flex:2">▶ 開始</button><button class="btn" id="sdStop" style="flex:1;background:var(--btn);color:var(--text)">■ 停</button></div>
<div id="sdJob" style="margin-top:8px"></div></section>
<section class="gcard"><div class="ghd"><b>結果（用了幾秒）</b><span class="grow"></span><span class="mu" style="font-size:12px">秒數＝從開始載入模型到做完</span></div><div id="sdRes" style="display:grid;gap:10px;margin-top:8px"></div></section></div></details></div>`;
  $('#sdStg').onclick=()=>stOpen();$('#sdFh').onclick=()=>fhPrep($('#sdFhS'));$('#sdIa').onclick=()=>iaOpen();
  (async()=>{try{const c=(await api('/api/settings')).cfg||{};const sd=+c.lucy_side||1280;$$('[data-lus]').forEach(b=>{b.classList.toggle('acc',+b.dataset.lus===sd);b.onclick=async()=>{await api('/api/settings',{lucy_side:+b.dataset.lus});$$('[data-lus]').forEach(x=>x.classList.toggle('acc',x===b));toast('Lucy 畫質：'+b.dataset.lus)}});
    const u=$('#sdLuUp');if(u){u.checked=c.lucy_up!==false;u.onchange=async()=>{await api('/api/settings',{lucy_up:u.checked});toast(u.checked?'做完會自動放大':'不自動放大')}}}catch(e){}})();   // V0.4.57
  $('#sdLu').onclick=async()=>{const nm='👗 Lucy 只換衣服（測試）',st=$('#sdLuS');try{const j=await api('/api/gen?full=1');if(j.ok&&j.wfs)GWFS=j.wfs.filter(w=>!w.hide);if(j.ok&&j.upm)GUPM=j.upm}catch(e){}   // V0.4.52
    if(!GWFS.some(w=>w.name===nm))return st.textContent='還沒有這個流程：電腦上的 ComfyRemote 按 ☁ 更新後重開一次';
    const m=await api(U('/api/models',{wf:nm}));const miss=(m.items||[]).filter(x=>!x.ok&&x.known);
    if(miss.length){const gb=miss.reduce((a,x)=>a+(x.size||0),0)/1e9;if(confirm(`還缺 ${miss.length} 個模型（約 ${gb.toFixed(1)} GB）：\n${miss.map(x=>x.file).join('\n')}\n\n現在開始下載？`)){const d=await api('/api/models',{a:'dl',files:miss.map(x=>x.file)});st.textContent=(d.message||'開始下載')+'：到「⬇ 下載」看進度，下載好再按一次'}return}
    LS.set('gwf',nm);CUR='gen';LS.set('tab','gen');tabs();show();scrollTo(0,0);toast('選好「👗 Lucy 只換衣服」了：放影片、寫要換成什麼衣服，按開始',5000)};$('#sdVp').onclick=()=>vpOpen();$('#sdMf').onclick=()=>mfOpen();$('#sdOld').ontoggle=e=>LS.set('sdold',e.target.open);   // V0.4.43 🎤 放在 Stable（測試用）；舊的 sd.cpp 測試收起來
  $('#sdPk').onclick=e=>{const b=e.target.closest('[data-k]');if(!b)return;SDK=b.dataset.k;LS.set('sdk',SDK);$$('#sdPk .pill').forEach(x=>x.classList.toggle('acc',x===b));sdForm();sdMod()};
  $('#sdT').oninput=e=>LS.set('sdp',e.target.value);$('#sdSeed').oninput=e=>LS.set('sdseed',e.target.value.replace(/[^0-9]/g,''));
  $('#sdF').onchange=async e=>{const f=e.target.files[0];if(!f)return;$('#sdImgV').innerHTML='上傳中…';try{const b=await shrink(f);const r=await api('/api/gen_upload',await b.arrayBuffer(),true);if(r&&r.ok){LS.set('sdimg',r.img)}else toast((r&&r.message)||'上傳失敗')}catch(x){toast('上傳失敗')}sdImg()};
  $('#sdImgX').onclick=e=>{e.preventDefault();LS.set('sdimg','');sdImg()};
  $('#sdGo').onclick=async()=>{const P=sdP();const d={a:'run',preset:SDK,prompt:$('#sdT').value.trim(),size:LS.get('sdsz_'+SDK,P.size),frames:+LS.get('sdfr_'+SDK,0)||(P.frames||[49])[0],img:P.photo?LS.get('sdimg',''):'',seed:$('#sdSeed').value.trim()||-1};
    if(!d.prompt){toast('先打提示詞');return}const r=await api('/api/sd',d);toast(r.message||'失敗',3000);rSd(true)};
  $('#sdStop').onclick=async()=>{const r=await api('/api/sd',{a:'stop'});toast(r.message||'');rSd(true)};
  $('#sdSt').onclick=async e=>{const b=e.target.closest('[data-sa]');if(!b)return;const a=b.dataset.sa;
    if(a==='uninstall'&&!confirm('移除 sd.cpp 程式？（模型不會刪）'))return;const r=await api('/api/sd',{a});toast(r.message||'',3000);rSd(true)};
  $('#sdMod').onclick=async e=>{const b=e.target.closest('#sdDl');if(!b)return;const r=await api('/api/sd',{a:'dl',preset:SDK});toast(r.message||'',3000);rSd(true)};
  $('#sdRes').onclick=async e=>{const b=e.target.closest('[data-sdel]');if(!b)return;if(!confirm('刪掉這個結果？'))return;await api('/api/sd',{a:'del',id:b.dataset.sdel});SDR='';rSd(true)};
  sdForm();sdSt();sdMod();sdRes()}
function sdForm(){const P=sdP();if(!P)return;$('#sdDesc').textContent=P.desc;$('#sdImgC').style.display=P.photo?'':'none';sdImg();
  const SZ={sq:'⬜ 方形',por:'📱 直的',lan:'🖥 橫的'},cs=LS.get('sdsz_'+SDK,P.size);
  $('#sdSz').innerHTML='<span class="mu">尺寸</span>'+P.sizes.map(k=>`<button class="pill ${k===cs?'acc':''}" data-z="${k}">${SZ[k]||k}</button>`).join('');
  $('#sdSz').onclick=e=>{const b=e.target.closest('[data-z]');if(!b)return;LS.set('sdsz_'+SDK,b.dataset.z);sdForm()};
  const FR=P.frames||SDI.frames,fp=P.fps||16;let cf=+LS.get('sdfr_'+SDK,0);if(!FR.includes(cf))cf=FR[0];$('#sdFr').style.display=P.kind==='vid'?'':'none';
  $('#sdFr').innerHTML='<span class="mu">長度</span>'+FR.map(f=>`<button class="pill ${f===cf?'acc':''}" data-f="${f}">${(f/fp).toFixed(1).replace(/\.0$/,'')} 秒（${f} 格）</button>`).join('');
  $('#sdFr').onclick=e=>{const b=e.target.closest('[data-f]');if(!b)return;LS.set('sdfr_'+SDK,+b.dataset.f);sdForm()}}
function sdImg(){const n=LS.get('sdimg','');$('#sdImgV').innerHTML=n?`<img src="${IMGT('inputs/'+n)}" style="max-width:100%;max-height:22vh;border-radius:8px">`:'<div style="padding:14px 0">📷 點這裡選照片</div>'}
function sdSt(){const I=SDI.install||{};let h='';
  if(I.state==='run'){const p=I.size?Math.min(100,I.got/I.size*100):0;h=`<div>⬇ ${esc(I.msg)} ${I.size?fmtB(I.got)+'／'+fmtB(I.size):''}</div><div style="height:6px;background:var(--line);border-radius:3px;margin:6px 0"><div style="height:6px;width:${p}%;background:var(--accent);border-radius:3px"></div></div><button class="pill" data-sa="cancel_install">取消</button>`}
  else if(!SDI.installed)h=`${I.state==='fail'?`<div class="err" style="display:block;margin-bottom:6px">${esc(I.msg)}</div>`:''}<button class="pill acc" data-sa="install" style="padding:8px 14px">⬇ 安裝 sd.cpp（從 GitHub 官方抓 Windows CUDA 版，約 0.5～1 GB）</button><div class="mu" style="font-size:12px;margin-top:4px">只放在 ComfyRemote 的 Data 資料夾，不改系統、不用管理員權限。要 NVIDIA 驅動支援 CUDA 12（一般新的驅動都可以）。</div>`;
  else h=`<div>✔ 已安裝 <b>${esc(SDI.tag||'')}</b>${SDI.when?' · '+new Date(SDI.when*1000).toLocaleDateString():''}</div><div class="row" style="gap:6px;margin-top:6px"><button class="pill" data-sa="install">⟳ 更新到最新版</button><button class="pill" data-sa="uninstall">🗑 移除</button></div>${I.state==='done'?`<div class="mu" style="font-size:12px;margin-top:4px">${esc(I.msg)}</div>`:''}`;
  $('#sdSt').innerHTML=h;
  const J=SDI.job;let j='';
  if(J){const p=J.pct||0;j=`<div class="bgsC"><b>${J.state==='run'?'⏳':J.state==='done'?'✔':J.state==='fail'?'✖':'·'} ${esc(J.name)}</b> <span class="mu">${J.t0?Math.round(Date.now()/1000-J.t0)+' 秒':''}</span><div>${esc(J.msg||'')}</div>${J.state==='run'?`<div style="height:6px;background:var(--line);border-radius:3px;margin:6px 0"><div style="height:6px;width:${p}%;background:var(--accent);border-radius:3px"></div></div>`:''}${SDI.q?`<div class="mu">後面還排了 ${SDI.q} 個</div>`:''}<details id="sdLogD" style="margin-top:4px" ${SDLOG?'open':''}><summary class="mu">看 sd.cpp 的訊息</summary><pre id="sdLogP" style="white-space:pre-wrap;font-size:11px;max-height:30vh;overflow:auto">${esc((SDI.log||[]).join('\n'))}</pre></details></div>`}
  const lp=$('#sdLogP'),keep=lp&&SDLOG?lp.scrollTop:null,atEnd=lp&&lp.scrollTop+lp.clientHeight>=lp.scrollHeight-4;   // V0.4.30 每 2 秒更新時不要把打開的訊息收起來
  $('#sdJob').innerHTML=j;const d=$('#sdLogD');if(d){d.ontoggle=()=>{SDLOG=d.open};const p=$('#sdLogP');if(p&&keep!==null)p.scrollTop=atEnd?p.scrollHeight:keep}}
function sdMod(){const P=sdP();if(!P)return;const M=P.models,miss=M.filter(m=>!m.ok),dling=miss.some(m=>m.dl&&(m.dl.state==='run'||m.dl.state==='wait'||m.dl.state==='retry'));
  $('#sdMod').innerHTML=M.map(m=>{const d=m.dl||{},pc=d.size?Math.min(100,(d.got||0)/d.size*100):0;return `<div style="font-size:12.5px">${m.ok?'✔':d.state==='run'?'⬇':'⚠'} ${esc(m.file)} <span class="mu">${esc(m.folder)}${!m.ok&&m.size?' · '+fmtB(m.size):''}${!m.ok&&d.msg?' · '+esc(d.msg):''}</span>${d.state==='run'?`<div style="height:4px;background:var(--line);border-radius:2px"><div style="height:4px;width:${pc}%;background:var(--accent)"></div></div>`:''}</div>`}).join('')
    +(miss.length&&!dling?`<button class="pill acc" id="sdDl" style="margin-top:6px">⬇ 下載缺的模型（約 ${fmtB(miss.reduce((a,m)=>a+(m.size||0),0))}，放進 ComfyUI 的模型資料夾）</button>`:'')
    +(miss.length?'':'<div class="mu" style="font-size:12px">模型都齊了 ✔</div>')}
function sdRes(){const R=SDI.results||[],k=R.length+':'+(R[0]?R[0].id:'');if(k===SDR)return;SDR=k;
  $('#sdRes').innerHTML=R.length?R.map(r=>r.fail?`<div class="bgsC"><b>✖ ${esc(r.name)}</b> <span class="mu">${new Date(r.t*1000).toLocaleString()}</span><div class="err" style="display:block">${esc(r.fail)}</div><div class="mu" style="font-size:12px">${esc(r.prompt||'').slice(0,120)}</div><details><summary class="mu">訊息</summary><pre style="white-space:pre-wrap;font-size:11px">${esc((r.log||[]).join('\n'))}</pre></details><button class="pill" data-sdel="${r.id}">刪掉</button></div>`
    :`<div class="bgsC">${ISV(r.file)?`<video src="${IMGU(r.file)}" controls playsinline loop preload="metadata" style="width:100%;max-height:60vh;border-radius:8px;background:#000"></video>`:`<a href="${IMGU(r.file)}" target="_blank"><img src="${IMGT(r.file)}" style="width:100%;border-radius:8px"></a>`}
<div style="margin-top:6px"><b>${esc(r.name)}</b> <span class="mu">${new Date(r.t*1000).toLocaleString()}</span></div>
<div style="font-size:13.5px">⏱ <b>${r.secs} 秒</b>（載入 ${r.load} 秒${r.speed?' · 每步 '+esc(r.speed):''}${r.steps?' · '+r.steps+' 步':''}）· ${r.w}×${r.h}${r.frames>1?' · '+r.frames+' 格':''} · 種子 ${r.seed}</div>
<div class="mu" style="font-size:12px">${esc(r.prompt||'').slice(0,200)}${r.img?' · 有照片':''}${r.tag?' · '+esc(r.tag):''}</div>
<div class="row" style="gap:6px;margin-top:4px"><a class="pill" href="${U('/api/img',{f:r.file,dl:1})}">⬇ 存下來</a><button class="pill" data-sdel="${r.id}">刪掉</button></div></div>`).join(''):'<div class="mu">還沒有結果</div>'}
async function rIg(again){if(again)return;
  $('#v').innerHTML=`<div class="gcard igdA"><b style="color:var(--strong)">⬇ 下載</b><p class="mu" style="font-size:13px;margin:6px 0 10px">貼任何網址（IG、YouTube、TikTok、FB、X、Threads、小紅書、B 站、Telegram 公開頻道…，可以一次貼很多個），電腦會自己判斷用什麼抓；<b>沒有網址就當成搜尋</b>。<b>照片會自動加進「🎨 生圖」的照片</b>（累加，不洗掉）；影片存在下面的資料夾。也可以在 App 裡按「分享」直接選 ComfyRemote。登入、cookies 在「設定 → ⬇ 下載與 IG 登入」。</p>
<textarea id="igt" placeholder="貼網址：https://www.instagram.com/p/…、https://youtu.be/…、https://t.me/頻道/123…
或打字搜尋（例如：lofi 讀書音樂）"></textarea>
<details class="gadv" id="dlo" style="margin:6px 0"><summary>⚙ 下載選項 <small class="mu" id="dloS"></small></summary><div style="padding:6px 2px;display:grid;gap:8px">
<div class="row" style="gap:6px;flex-wrap:wrap" id="dlM">${[['best','🎬 最佳畫質'],['1080','1080p'],['720','720p'],['480','480p'],['mp3','🎵 只要聲音 MP3'],['thumb','🖼 只抓封面']].map(([k,n])=>`<button class="pill" data-m="${k}">${n}</button>`).join('')}</div>
<div class="row" style="gap:6px;align-items:center"><span class="mu" style="white-space:nowrap">✂ 只下載一段</span><input id="dlSec" class="gsel" style="flex:1" placeholder="例如 1:20-2:45（空白＝整支）"></div>
<label class="row" style="gap:6px"><input type="checkbox" id="dlChap"> 📑 依章節切成好幾個檔（YouTube 有章節的）</label>
<label class="row" style="gap:6px"><input type="checkbox" id="dlSb"> ⏭ 跳過贊助、業配片段（YouTube）</label>
<label class="row" style="gap:6px"><input type="checkbox" id="dlPl"> 📃 整個播放清單／整個頻道都抓（小心很多）</label>
<div class="row" style="gap:6px;align-items:center"><span class="mu">🔍 搜尋哪裡</span>${segH('_dlw',LS.get('dlw','yt'),[['yt','YouTube'],['bili','B 站'],['sc','SoundCloud']])}</div>
<small class="mu">限速、代理、自訂參數、下載核心（穩定版／測試版）在「設定 → ⬇ 下載與 IG 登入」</small></div></details>
<div id="dlR"></div><button class="btn" id="igb">送出</button><button class="btn s" id="igp">📋 從剪貼簿貼上並送出</button><div id="igm"></div>
<label class="tkdSyncL"><input type="checkbox" id="tkdSync"> 📲 電腦下載好，也自動存一份到這支手機（下載資料夾）</label>

<div class="igdDir">📁 <span id="igdD"></span><button id="igdC">改資料夾</button></div></div><div class="gcard" id="igd" style="margin-top:10px"></div>`;
  api("/api/igdir").then(j=>{const e=$("#igdD");if(e&&j)e.textContent=j.dir||""}).catch(()=>{});
  $("#igdC").onclick=async()=>{const cur=$("#igdD").textContent;const v=prompt("IG 下載到電腦的哪個資料夾？（完整路徑，例如 E:\\IGDownloader；清空＝預設）",cur);if(v===null)return;const j=await api("/api/igdir",{dir:v});toast((j&&j.message)||"",4000);if(j&&j.ok){$("#igdD").textContent=j.dir;tkdLoad();}};
  const sy=$("#tkdSync");sy.checked=tkdSyncOn();sy.onchange=()=>{try{localStorage.setItem("tkd_sync",sy.checked?"1":"0");}catch(e){}};
  {const O=LS.get('dlopt',{});const P=()=>{const o=LS.get('dlopt',{});$$('#dlM .pill').forEach(b=>b.classList.toggle('acc',b.dataset.m===(o.mode||'best')));const L=[];if(o.mode&&o.mode!=='best')L.push($(`#dlM [data-m="${o.mode}"]`).textContent);if(o.sec)L.push('✂ '+o.sec);if(o.chap)L.push('📑 章節');if(o.sb)L.push('⏭ 跳贊助');if(o.pl)L.push('📃 清單');$('#dloS').textContent=L.length?'（'+L.join('、')+'）':'（最佳畫質）'};
   const W=(k,v)=>{const o=LS.get('dlopt',{});o[k]=v;LS.set('dlopt',o);P()};$$('#dlM .pill').forEach(b=>b.onclick=()=>W('mode',b.dataset.m));
   $('#dlSec').value=O.sec||'';$('#dlSec').onchange=e=>W('sec',e.target.value.trim());[['dlChap','chap'],['dlSb','sb'],['dlPl','pl']].forEach(([i,k])=>{$('#'+i).checked=!!O[k];$('#'+i).onchange=e=>W(k,e.target.checked)});
   $('#dlo').onclick=e=>{const b=e.target.closest('.seg[data-sk="_dlw"] button');if(!b)return;$$('button',b.parentNode).forEach(x=>x.classList.toggle('on',x===b));LS.set('dlw',b.dataset.v)};P()}   // V0.4.04 YT Download 的選項搬過來
  const dlSearch=async q=>{const R=$('#dlR');R.innerHTML='<div class="mu" style="padding:8px">🔍 搜尋中…</div>';let j=null;try{j=await api(U('/api/dlsearch',{q,w:LS.get('dlw','yt')}))}catch(e){}
    if(!j||!j.ok){R.innerHTML=`<div class="err" style="display:block">✖ ${esc((j&&j.message)||'搜尋失敗')}</div>`;return}
    R.innerHTML=`<div class="mu" style="margin:6px 0">點一個就下載（可以點很多個）：</div>`+j.items.map((x,i)=>`<div class="row dlr" data-i="${i}" style="gap:8px;align-items:center;padding:6px 0;border-bottom:1px solid var(--line,#222);cursor:pointer">${x.th?`<img src="${esc(x.th)}" referrerpolicy="no-referrer" style="width:96px;height:54px;object-fit:cover;border-radius:6px;flex:none">`:''}<div style="min-width:0;flex:1"><div style="font-weight:700;overflow:hidden;text-overflow:ellipsis;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical">${esc(x.title)}</div><small class="mu">${esc(x.by)}${x.dur?' · '+fmtT(x.dur):''}</small></div><b class="mu">⬇</b></div>`).join('')||'<div class="mu">找不到</div>';
    R.querySelectorAll('.dlr').forEach(el=>el.onclick=()=>{const x=j.items[+el.dataset.i];el.style.opacity=.45;el.querySelector('b').textContent='✔';send(x.url)})};
  const show=(ok,t)=>{const m=$("#igm");if(!m)return;m.style.display="block";m.style.whiteSpace="pre-line";m.className=ok?"ok":"err";m.textContent=t;};
  const send=async v=>{if(!v.trim())return show(false,"請先貼上網址，或打字搜尋");if(!/https?:\/\//i.test(v))return dlSearch(v.trim());show(true,"送出中…");let j=null;try{j=await api("/api/igadd",JSON.stringify({text:v,opt:LS.get('dlopt',{})}),true);}catch(e){return show(false,"✖ 連不到電腦");}
    show(!!(j&&j.ok),((j&&j.ok)?"✔ ":"✖ ")+((j&&j.message)||""));if(!j||!j.ok)return;$("#igt").value="";
    const t0=Date.now()/1000-5,base=j.message;if(tkdSyncOn()){const P=tkdPend();P.push({t0,txt:v});tkdPendSet(P.slice(-20));}
    for(let k=0;k<600;k++){await new Promise(r=>setTimeout(r,2000));let d=null;try{d=await api("/api/iginfo");}catch(e){}if(!d)continue;if(tkdSyncOn())await tkdPendTick(d);
      const D=(d.done||[]).filter(x=>x.t>=t0);show(!D.some(x=>!x.ok),base+(D.length?"\n"+D.map(x=>x.message).join("\n"):"")+(d.run?"\n⏳ 下載中…":""));if(!d.run&&D.length){if(CUR==="ig")tkdLoad();const F=D.filter(x=>!x.ok&&x.url).map(x=>x.url);if(F.length&&$("#igm")){const b=document.createElement("button");b.className="btn s";b.style.marginTop="8px";b.textContent=`🔁 重試失敗的 ${F.length} 個`;b.onclick=()=>{b.remove();send(F.join("\n"))};$("#igm").after(b)}break;}}};   // V0.3.56 失敗的一鍵重試
  $("#igb").onclick=()=>send($("#igt").value);$("#igp").onclick=async()=>{try{const v=await navigator.clipboard.readText();$("#igt").value=v;send(v);}catch(e){show(false,"瀏覽器不允許讀剪貼簿，請長按格子手動貼上");}};
  tkdMount($("#igd"),"ig");}
/* TKD-END */
async function rSet(again){if(again){if(S.stab==='set'&&(S.scat==='perf'||S.scat==='bg'||S.scat==='dsp')&&$('#sbody'))drawSetCat(true);return}
  $('#v').innerHTML=`<div class="stabs"><button data-p="set">設定</button><button data-p="wf">流程</button><button data-p="ppl">人物庫</button><button data-p="upd">更新包</button></div><div id="spane"></div>`;
  $$('.stabs button').forEach(b=>{b.classList.toggle('on',b.dataset.p===S.stab);b.onclick=()=>{S.stab=b.dataset.p;LS.set('stab',S.stab);rSet()}});
  if(S.stab==='wf')return wfPane();if(S.stab==='upd')return updPane();if(S.stab==='ppl')return pplPane();
  $('#spane').innerHTML=`<div class="s2"><div class="scat" id="scat"></div><div id="sbody"></div></div>`;drawScat();drawSetCat()}
function drawScat(){const q=S.setQ.trim().toLowerCase();const vis=([k,ic,n,d,kw])=>!q||(n+d+kw).toLowerCase().includes(q);
  $('#scat').innerHTML=`<input class="ssearch" id="ssq" placeholder="🔍 搜尋設定" value="${esc(S.setQ)}">`+CATS.map(([g,L])=>{const V=L.filter(vis);return V.length?`<div class="sch">${esc(g)}</div>`+V.map(([k,ic,n,d])=>`<button data-c="${k}" class="${k===S.scat?'on':''}">${ic} ${esc(n)}<small>${esc(d)}</small></button>`).join(''):''}).join('')||'<div class="mu" style="padding:6px">找不到</div>';
  const i=$('#ssq');i.oninput=()=>{S.setQ=i.value;const V=CATK.filter(vis);if(V.length&&!V.find(x=>x[0]===S.scat)){S.scat=V[0][0];drawSetCat()}drawScat();const n=$('#ssq');n.focus();n.setSelectionRange(n.value.length,n.value.length)};
  $$('#scat [data-c]').forEach(b=>b.onclick=()=>{S.scat=b.dataset.c;LS.set('scat',S.scat);drawScat();drawSetCat();scrollTo(0,0)})}
const segH=(k,cur,opts)=>`<div class="seg" data-sk="${k}">${opts.map(([v,n])=>`<button data-v="${esc(v)}" class="${String(cur)===String(v)?'on':''}">${esc(n)}</button>`).join('')}</div>`;
async function setVal(k,v){const r=await api('/api/settings',{[k]:v});toast(r.ok&&(r.changed||[]).includes(k)?'✔ 已儲存':'沒存到')}
async function drawSetCat(again){const sb=$('#sbody');if(!sb)return;const c=S.scat;sb.onclick=null;
  if(c==='perf'){await pfLoad(sb);return}
  if(c==='hs'){S.scat='dsp';LS.set('scat','dsp');return drawSetCat()}   // V0.4.88 舊的 Lv 拿掉了：記住的是那一頁就改開 🚦
  if(c==='dsp'){if(!again)await dspDraw(sb);else{const I=await api('/api/dispatch'),t=$('#dsT');if(t&&I&&I.tip){t.textContent=I.tip;const d=t.previousElementSibling;if(d)d.style.background=I.dot}}return}   // V0.4.87 🚦 效能調度（公版 v3）：定時只更新最上面那一行狀態（不要把正在打的字洗掉）
  if(c==='cloud'){S.scat='diag';LS.set('scat','diag');S.stab='upd';LS.set('stab','upd');rSet();return}   // V0.4.00 修：記住的分類是「雲端更新」時，按「設定」會一直被丟回「更新包」
  if(c==='bg'){if(!again)sb.innerHTML='<div class="empty">讀取中…</div>';sb.onclick=bgsClick;await bgsLoad(sb);return}
  if(again)return;
  if(c==='help'){sb.innerHTML=`<h2 class="stt">📖 使用說明</h2>
    <section class="ssec"><h3>🎯 圖片／影片兩塊（Comfy 頁最上面）</h3><div class="srow"><small style="font-size:13.5px;line-height:1.7;color:var(--text)">
    最上面先選 <b>🖼 圖片</b> 或 <b>🎬 影片</b>，下面只會出現那一邊的流程和按鈕。兩邊各記各的：選的照片、提示詞、「用哪台算」都分開。<br>
    <b>🎨 改一張圖</b>：GROK（效果最好）或 Qwen（最快），下面有詳細說明。照片下面有一張「<b>要加什麼？</b>」：🦴 擺姿勢、👗 換衣服、🛍 拿商品、🏞 換場景，要用才勾、可以一起勾。勾一個就多放一張圖（姿勢可以用 3D 人偶擺、衣服可以從衣服庫挑）。勾一到兩個一次做完；勾三個以上會自動分兩步（第二步接著第一步的結果）。都不勾＝跟以前一樣，只照那句話改。<br>
    <b>🧩 兩張圖合併</b>：圖一放人物，圖二放衣服／場景／姿勢／另一個人，點「👗 換衣服／🏞 換場景／🧍 照動作／👫 兩人合照／🛍 拿著商品／🎨 照畫風」就填好提示詞。圖一可以選好幾個人、圖二可以選好幾件衣服，每種組合各做一張。<br>
    <b>🎬 照片變影片</b>：一張照片＋點一個「常用動作」（或自己打），選長度（先用 3～4 秒）和畫質（先用 ⚡ 快）。要更像本人用「臉穩定」版。<br>
    <b>🎞 首尾幀影片</b>：🎬 首幀＝開始畫面、🏁 尾幀＝結束畫面，打一句中間發生什麼。最簡單：只選開始畫面就按開始，會先用 GROK 照那句話改出結束畫面，再自動做影片（🪄 一鍵首尾幀）。<br>
    <b>接龍做長片</b>：影片做好按「⏭ 接下一段」，最後一格當下一段的開始。</small></div></section>
    <section class="ssec"><h3>🕺 影片換角色・👗 衣服庫・🦴 擺姿勢</h3><div class="srow"><small style="font-size:13.5px;line-height:1.7;color:var(--text)">
    <b>🕺 影片換角色</b>（生圖頁「🦴 擺姿勢」那一排）：放一支跳舞影片（先用 5 秒左右）＋一張要換上去的人的照片（清楚、正面、全身最好），選「換掉影片裡的人」（背景、鏡頭、動作不變，SCAIL-2）或「讓照片裡的人照著跳」（背景照提示詞，Wan Animate 2，狗也可以試）。第一次要下載十幾 GB 的模型，ComfyUI 要更新到最新版。「⬇ 下載」的影片可以按「🕺 當跳舞影片」直接送過來。<br>
    <b>👗 衣服庫</b>：衣服照片分類存起來（網拍圖、平拍、別人穿的都可以），點一下就當參考圖幫照片裡的人換上。上面選「換：整套／只換上衣／只換褲裙／只換鞋子／加配件」；「☑ 多選拼一張」可以上衣＋褲子一起換。「⬇ 下載」的照片、歷史紀錄看大圖時都有「👗 存進衣服庫」。<br>
    <b>🦴 擺姿勢</b>：📱 手機 3D 人偶拖關節、轉身（手機雙指捏＝縮放、扭轉＝轉身），有現成動作、手勢（握拳、YA、讚）、轉頭、鏡像、復原。「🔍 偵測原圖姿勢」從照片抓動作（要先在「🧩 裝節點」裝 ControlNet 前處理），「🎞 從影片抽一格」抓影片某一秒的動作。📚 骨架庫：用照片建、匯入 OpenPoses 等網站的 .json／.zip、加內建動作，分類、搜尋、一排 4 個。轉到背面會自動加「背對鏡頭」。</small></div></section>
    <section class="ssec"><h3>🧰 圖生圖工具箱（改一張圖模式）</h3><div class="srow"><small style="font-size:13.5px;line-height:1.7;color:var(--text)">
    <b>🕘 最近</b>：你最近用過的工具。<br>
    <b>🧑 人像</b>：證件照（選底色、自動框 3:4）、自然美顏（自動輕輕修）、換表情、🤸 換姿勢、💇 換髮型、💄 換妝容、年齡變化、身材微調、頭像／貼圖、三視圖、📸 寫真組圖（6 場景）、😆 LINE 貼圖組（8 張，綠幕可一鍵存透明 PNG）。<br>
    <b>🧹 修圖</b>：🧽 消除（塗掉不要的，模型會看到灰色那塊補背景）、📦 放進東西（參考圖＋塗位置）、🔍 變清楚、🖼 老照片修復、✂ 去背（存透明 PNG）、🎞 濾鏡調色。<br>
    <b>🔤 文字</b>：改字（可以寫「舊字→新字」只改那段）、加標題。<b>🎨 場景風格</b>：重新打光、換天空、換季節天氣、室內換風格、換色／材質、線稿上色、畫變照片、寵物、🛍 商品組圖。<br>
    <b>小幫手</b>：「🪄 補完整」幫短句補上要保持不變的地方；「改動幅度」🪶 輕輕修＝保留比較多原圖；看大圖「🎲 再 3 張」換種子多做幾張挑；改壞了照片下面「↩ 換回上一張」。<br>
    <b>變化寫法</b>：提示詞寫「穿{紅色|藍色|白色}洋裝」會展開成 3 張各做一次（可以疊好幾組，最多 24 張）。<br>
    <b>局部塗抹</b>：可以拉框、放大 2×／3× 塗細節、調邊緣柔和、反過來（塗的保留）。</small></div></section>
    <section class="ssec"><h3>🧩 合併與 🎬 影片的進階</h3><div class="srow"><small style="font-size:13.5px;line-height:1.7;color:var(--text)">
    合併有 🏆 GROK 合併（效果好）和 ⚡ Qwen 合併（快），可以「🔁 兩個都跑」。✋「手指、腳趾修真實」：勾了會在圖做好後多做一張，只重畫手和腳。「👗 補穿著」：AI 看圖二，把衣服寫成文字，三種挑一個放進提示詞，衣服比較不會沒換到。🌅「光線和氣氛」：打一句話，AI 寫 5 或 10 種中英文讓你挑。換衣服可以「只換：上衣／褲子／鞋子…」，勾「💇 髮型也照圖二」就連頭髮、髮箍、圍巾整套照圖二（臉還是圖一），換場景可以選「放哪裡」。「三張圖合併」＝人物＋衣服＋場景一次換好。合併的圖一可以「🖌 只改圖一的哪裡」保護臉和背景。圖二可以一次選好幾件衣服；「🕘 從最近用過的挑」也列出 👤 人物庫。<br>
    影片：「🔁 無縫循環」做可以一直重播的影片；步數 ⚡ 4 步快一倍；🎵 配樂；🗣 加一句台詞；🎞 首尾幀只給開始畫面會自動先用 GROK 做結束畫面（🪄 一鍵首尾幀）。做好的影片可以「⏭ 接下一段」「🖼 最後一格」「🎞 存 GIF」。<br>
    排隊：「⏫ 先做這個」插隊；「⏹ 取消這一批」一次取消同一次送出的全部、「⏹ 全部取消」取消所有排隊的（上面「🎨 排隊」浮動視窗也有），會再問正在跑的那張要不要一起停。做的時候卡片會出現即時預覽（ComfyUI 要開預覽，🩺 診斷會提醒）。失敗的會寫「💡 怎麼辦」。</small></div></section>
    <section class="ssec"><h3>🎨 改一張照片（最常用）</h3><div class="srow"><small style="font-size:13.5px;line-height:1.7;color:var(--text)">
    ① 選照片；要裁切或轉正按照片左下角「✂ 裁切」；只想改一小塊（衣服、背景某處）按右下角「🖌 局部」塗那一塊，其他地方保證跟原圖一模一樣。<br>② 打想怎麼改，或點「🪄 常用改法」挑一句（可以疊好幾句）；換衣服、換背景時打開「🔒 保持臉不變」。<br>
    ③ 點大按鈕選流程：🏆 GROK（效果最好）或 ⚡ Qwen（最快）；拿不定主意就按「🔁 兩個都跑」。「畫質」選 ⚡快／標準／🔍精細。勾「✨ 做完放大到 4K」：圖做好自動接著放大（NVIDIA RTX 幾秒，或 SeedVR2 會補細節），想省時間就畫質選 ⚡快 再放大。<br>
    ④ 按開始。「⏳ 製作中」旁邊會寫幾點做完；做好手機會震一下、叮一聲，可以先去做別的事。<br>
    ⑤ 點結果放大：拉桿跟原圖比；兩個流程都做了就按「🆚 跟另一個比」。不滿意按「🏆 用 GROK 做一次」或「✏ 拿這張再改」接著改。</small></div></section>
    <section class="ssec"><h3>🧰 進階改法</h3><div class="srow"><small style="font-size:13.5px;line-height:1.7;color:var(--text)">
    <b>🖌 局部</b>：照片右下角，塗要改的那一塊，塗以外的地方一個像素都不動。按「🔁 反過來」＝塗的保留（塗人物 → 只換背景，最穩）。<br>
    <b>↔ 擴圖</b>：「✂ 裁切」裡選 16:9、9:16…，把畫面往外補（直的變橫的、做桌布）。<br>
    <b>📎 參考圖</b>：再給一張衣服／商品／地點／畫風的圖，提示詞寫「參考圖」指它，例如「把衣服換成參考圖裡的衣服」。<br>
    <b>📌 配方</b>：常做的改法（流程＋提示詞＋畫質＋保持臉）存起來，生圖頁最上面點一下套好。<br>
    <b>📚 一次試很多種</b>：常用改法任一類按「📚 這類全部各做一張」，或勾「多篇文字」（每篇用空行隔開，各做一次；多張圖時可以切換順序）；歷史紀錄會收成一組方便比。<br>
    <b>🖼 存前後對比圖</b>：看大圖時按，原圖和結果拼成一張存到手機。</small></div></section>
    <section class="ssec"><h3>🧪 比較模型（整晚跑、早上看）</h3><div class="srow"><small style="font-size:13.5px;line-height:1.7;color:var(--text)">
    ① 「🧪 比較」選好幾張照片、打一句提示詞。<br>② 勾想比的模型（或按「⭐ 推薦」）。點開一列可以看說明、授權、缺哪些模型、調參數；虛線框是「同模型不同設定」，也可以自己「＋ 另存成一欄」。<br>
    ③ 按「▶ 開始比較」：缺的模型自動下載，下載好就接著跑；同一個模型的照片連著跑。按完就可以去睡。<br>④ 早上生圖頁最上面會提示「比較做完了」，點進去「📱 逐張看」左右滑、點星星打分數；「🎯 甜蜜點」幫你挑夠好又最快的。<br>
    ⑤ 「🖼 存成一張比較圖」「📄 分數表」可以傳給別人；「↻ 失敗的重跑」補好模型後重跑。</small></div></section>
    <section class="ssec"><h3>⚡ GROK 再快一點（進階，要動電腦上的 ComfyUI）</h3><div class="srow"><small style="font-size:13.5px;line-height:1.7;color:var(--text)">
    GROK 是 20GB 的 Qwen-Image-Edit 2511，3060 的 12GB 放不下，每一步都要從記憶體搬，所以一張要 40 秒。三個方法，由簡單到難：<br>
    ① 「🩺 診斷」看「ComfyUI 啟動參數」有沒有黃色：拿掉 --lowvram／--reserve-vram 太大這類設定。<br>
    ② Sage Attention：ComfyUI 的 Python 環境裝 sageattention，啟動參數加 --use-sage-attention，網路實測快 10～14%；出現全黑的圖就拿掉。<br>
    ③ Nunchaku 4-bit：裝 ComfyUI-nunchaku 自訂節點，下載 nunchaku_qwen_image_edit_2511_balance_int4（RTX 30 系列要 int4 版，約 12GB），一樣的模型縮成 4-bit；網路上在高階顯卡測是快好幾倍，3060 還沒有公開數字，要試了才知道。裝好後「🩺 診斷」會顯示「已裝」，再叫 AI 幫你做成流程。</small></div></section>
    <section class="ssec"><h3>用哪個流程（你實測後選的）</h3><div class="srow"><small style="font-size:13.5px;line-height:1.7;color:var(--text)">
    🏆 效果最好：GROK 改圖（INT8 快），一張約 40 秒。⚡ 速度最快、效果可以：Qwen 2.1 Turbo 改圖，一張約 24 秒。<br>
    以前試過的其他模型可以在「設定 → 🧩 模型檔 → 🧹 精簡」一次收掉、刪掉模型省空間。</small></div></section>
    <section class="ssec"><h3>其他好用的</h3><div class="srow"><small style="font-size:13.5px;line-height:1.7;color:var(--text)">
    <b>提示詞</b>：打字框寫這次臨時想要的；下面四個分頁——🏷 積木（自己建分類和選項，點選就加在後面；長按改；「📚 選了幾個就各做一張」）、📚 範本（整篇很多段存起來，點一下帶上來）、🧰 工具箱、⭐ 常用（存這句、最近用過）；送出前看「📝 會送出 N 個提示詞」。勾「多篇文字」，每篇用空行隔開，各做一次。看大圖「📌 存提示詞」可以把好的那句存成範本或積木。<br>排隊：卡片上「⏹ 取消這一批」、上面「⏹ 全部取消」。右上角「Lv」：跟 SortCut、GoPro 分電腦效能。👤 人物庫：提示詞寫 a01 自動帶他的照片。<br>
    任何結果點開都能打 1～5 星，歷史紀錄「⭐ 高分」只看好的。臨時送的單張會插在比較那一大批前面先跑。</small></div></section>`;$$('.ssec',sb).forEach((x,i)=>{const h=x.querySelector('h3');if(!h)return;h.style.cursor='pointer';const set=o=>{x.querySelectorAll('.srow').forEach(r=>r.style.display=o?'':'none');h.dataset.o=o?'1':'';h.textContent=h.textContent.replace(/^[▸▾] /,'');h.textContent=(o?'▾ ':'▸ ')+h.textContent};set(i<2);h.onclick=()=>set(!h.dataset.o)});return}
  if(c==='diag'){sb.innerHTML='<h2 class="stt">🩺 診斷</h2><div class="empty">檢查中…</div>';const r=await api('/api/diag');if(S.scat!=='diag')return;
    const I={ok:'✔',warn:'⚠',bad:'✖'},C={ok:'var(--green)',warn:'var(--orange)',bad:'var(--red)'};
    sb.innerHTML=`<h2 class="stt">🩺 診斷</h2><section class="ssec">${(r.items||[]).map(x=>`<div class="srow"><div class="row"><b style="margin:0;color:${C[x.st]}">${I[x.st]} ${esc(x.title)}</b></div><div style="margin-top:4px;word-break:break-all">${lnk(x.val)}</div>${x.tip?`<small>👉 ${esc(x.tip)}</small>`:''}</div>`).join('')||'<div class="empty">'+esc(r.message||'讀不到')+'</div>'}</section><button class="btn s" id="dgr">↻ 再檢查一次</button>`;
    $('#dgr').onclick=()=>drawSetCat();return}
  if(c==='mdl'){sb.innerHTML='<h2 class="stt">💾 模型</h2><div class="empty">讀取中…（ComfyUI 要開著）</div>';const r=await api('/api/mdl');if(S.scat!=='mdl')return;
    if(!r.ok){sb.innerHTML=`<h2 class="stt">💾 模型</h2><div class="empty">${esc(r.message||'讀不到')}</div>`;return}
    /* V0.4.88 📦 封存：3060、4080 同一種方式。勾流程 → 看會刪什麼 → 封存；下面「封存的」可以還原 */
    const F=r.files||[],MS=r.ms||[],HS=r.hs||[],W=r.wfs||[],un=F.filter(f=>!f.used.length),FL=F.filter(f=>(f.on||['']).includes('')),nm=id=>(MS.find(m=>m.id===id)||{}).name||'幫手',dn=id=>{const n=nm(id);return /^[\w ]+$/.test(n)?' '+n+' 的':n+'的'};let flt=LS.get('mdl_flt','all'),SEL=[],OP='',CURL=[],MK=LS.get('mdl_kind',GKIND)==='vid'?'vid':'img';
    const act=W.filter(w=>!w.hide),old=W.filter(w=>w.arch.length),where=w=>w.arch.length&&!w.hide?`<small style="color:var(--orange)">（${w.arch.map(nm).map(esc).join('、')} 的已經刪了）</small>`:'';
    /* V0.4.90 封存清單分成圖片／影片兩半（分法跟 Comfy 主頁同一個 gIsVid）；兩邊勾的都算數，按鈕下面會寫另一邊還勾了幾個 */
    const isV=w=>gIsVid(w),nK=k=>act.filter(w=>isV(w)===(k==='vid')),selN=()=>{const v=nK('vid').filter(w=>SEL.includes(w.name)).length,n=SEL.length-v;$('#arGo').textContent=SEL.length?`📦 封存選的（${SEL.length} 個）`:'📦 封存選的';$('#arN').textContent=SEL.length?`已經勾了：圖片 ${n} 個、影片 ${v} 個`:''};
    const CU=r.custom||[],FD=r.folders||[];
    const draw=()=>{const L=CURL=flt==='un'?un:F;sb.innerHTML=`<h2 class="stt">💾 模型</h2>
      <section class="ssec"><h3>➕ 自己加的模型</h3><div class="srow"><small>空的開始，沒有內建預設。加一筆之後可以自動下載（程式已經知道網址的），或自己貼 Hugging Face 連結。下載跟平常一樣：會限速、可停、可接著抓；公司網路大檔先擱置；4080 只跟 3060 拿。</small>
      <div class="row" style="gap:6px;flex-wrap:wrap;margin-top:8px"><input id="mcF" class="gsel" style="flex:1;min-width:120px" placeholder="檔名，例如 xxx.safetensors"><select id="mcD" class="gsel" style="width:auto">${FD.map(x=>`<option>${esc(x)}</option>`).join('')}</select></div>
      <div class="row" style="gap:6px;flex-wrap:wrap;margin-top:6px"><label><input type="radio" name="mcA" value="1" checked> 自動下載</label><label><input type="radio" name="mcA" value="0"> 自己貼連結</label></div>
      <input id="mcU" class="gsel" style="width:100%;margin-top:6px" placeholder="Hugging Face 連結（選自己貼才要填）"><button class="btn s" id="mcG" style="margin-top:8px">加上這個模型</button></div>
      ${CU.map(x=>`<div class="srow row" style="gap:8px;flex-wrap:wrap"><span class="grow"><b>${esc(x.file)}</b><br><small>${esc(x.folder||'')} · ${x.auto?'自動下載':'自己貼的連結'}</small></span><button class="pill acc" data-mcd="${esc(x.file)}">⬇ 下載</button><button class="pill" data-mc4="${esc(x.file)}">⬇ 叫 4080 拿</button><button class="pill er" data-mcx="${esc(x.file)}">拿掉</button></div>`).join('')||'<div class="mu">還沒有自己加的模型。</div>'}</section>
      <section class="ssec"><h3>📦 封存不要的</h3><div class="srow row" style="gap:8px;flex-wrap:wrap"><b>🧹 很久沒用的一次清掉：</b>${MS.map(m=>`<button class="pill acc" onclick="cleanOpen(this.dataset.u)" data-u="${esc(m.id)}">清理 ${esc(m.name)}</button>`).join('')}</div><div class="srow"><small>勾不要用的流程，按「封存」。主頁就不會看到它，只有它在用的模型會刪掉；別的流程也要用的先留著，等那個也封存才刪。${MS.length>1?'3060 和 4080 都一樣用這裡。':''}</small></div>
      <div class="gkind" style="margin:8px 0">${[['img','🖼','圖片'],['vid','🎬','影片']].map(([k,i,t])=>`<button class="gkb ${k===MK?'on':''}" data-mk="${k}"><span>${i}</span><b>${t}</b><small>${nK(k).length} 個流程</small></button>`).join('')}</div>
      ${nK(MK).map(w=>`<label class="srow row" style="gap:8px;cursor:pointer"><input type="checkbox" data-aw="${esc(w.name)}" ${SEL.includes(w.name)?'checked':''}><span class="grow">${esc(w.name)} ${where(w)}</span></label>`).join('')||'<div class="empty">這一邊沒有流程</div>'}
      <div class="srow"><button class="btn s" id="arGo">📦 封存選的</button><small id="arN"></small><div id="arP"></div></div></section>
      ${old.length?`<section class="ssec"><h3>🗄 封存的</h3>${old.map(w=>`<div class="srow row" style="gap:8px"><span class="grow">${isV(w)?'🎬':'🖼'} ${esc(w.name)}<br><small>${w.arch.map(nm).map(esc).join('、')}</small></span><button class="pill" data-ab="${esc(w.name)}">還原</button></div>`).join('')}<div class="srow" id="arB" style="display:none"></div></section>`:''}
      <section class="ssec"><h3>🗑 模型檔${MS.length>1?'（'+MS.map(m=>esc(m.name)).join('、')+' 都列在這裡）':''}</h3><div class="srow">${MS.length>1?`<small>每個檔後面：哪一台有，就有那一台的刪除鈕；沒有的那台不會出現。</small>`:''}${r.lok===false?`<small style="color:var(--orange)">這台的 ComfyUI 沒開，看不到這台的模型（打開 ComfyUI 再進來這頁）</small>`:''}<b>${MS.length>1?esc(nm(''))+'：':'總共 '}${FL.length} 個、${fmtB(r.total)}</b><small>${Object.entries(r.free||{}).map(([d,f])=>`${esc(d)} 剩 ${fmtB(f)}`).join('　')}　·　沒有任何流程用到的：${un.length} 個、${fmtB(un.reduce((a,f)=>a+f.size,0))}</small>
      ${HS.map(h=>h.online?`<b style="margin-top:6px">${esc(h.name)}：${h.n} 個</b>`:`<small style="color:var(--orange);margin-top:6px">${esc(h.name)} 現在連不到，看不到它有哪些模型（打開它的 ComfyUI 再進來這頁）</small>`).join('')}
      <div class="seg" style="margin-top:8px;display:inline-flex"><button data-mf="all" class="${flt==='all'?'on':''}">全部</button><button data-mf="un" class="${flt==='un'?'on':''}">沒用到的</button></div></div>
      ${L.map((f,i)=>`<div class="srow mdlr"><div class="row"><b class="grow" style="margin:0;word-break:break-all">${esc(f.name)}</b><span style="font-weight:800">${f.size?fmtB(f.size):'大小不明'}</span></div>
        <small>${esc(f.kind)} · ${f.used.length?'用在：'+f.used.map(esc).join('、'):'<span style="color:var(--orange)">沒有流程用到</span>'}</small>
        <div class="row" style="margin-top:6px;gap:8px;flex-wrap:wrap"><span class="grow"></span>${MS.filter(m=>(f.on||['']).includes(m.id)).map(m=>(f.pend||[]).includes(m.id)?`<span class="mu" style="font-size:12.5px">🕒 ${esc(m.name)}：排好要刪了</span>`:`<button class="pill er" data-mdm="${esc(m.id)}" data-mi="${i}">🗑 刪${MS.length>1?esc(dn(m.id)):''}</button>`).join('')}</div>
        ${(f.stuck||[]).map(id=>`<small style="color:var(--orange)">⚠ ${esc(nm(id))} 的小程式刪過了，可是它的 ComfyUI 還列著這個檔：多半放在別的資料夾，要到那台自己刪。</small>`).join('')}</div>`).join('')||'<div class="empty">沒有</div>'}</section>
      <div class="snote">刪了不會進資源回收筒。排隊中、正在做的工作要用的不給刪。刪掉的模型之後又用到：知道去哪下載的，主頁會自己重新下載。</div>`;
      $$('[data-aw]',sb).forEach(c=>c.onchange=()=>{SEL=SEL.filter(n=>n!==c.dataset.aw);if(c.checked)SEL.push(c.dataset.aw);$('#arP').innerHTML='';selN()});selN()};   // 改了勾選：上次算好的「會刪什麼」作廢，要重按
    draw();
    const tick=(ms,dflt)=>ms.map(m=>`<label style="margin-right:14px"><input type="checkbox" data-am="${esc(m.id)}" ${dflt(m)?'checked':''}> ${esc(m.name)}</label>`).join('');
    const plan=async()=>{const box=$('#arP');if(!SEL.length)return toast('先勾要封存的流程',2500);box.innerHTML='<div class="mu">計算中…</div>';const P=await api('/api/mdl',{a:'arch_plan',names:SEL});if(!P.ok){box.innerHTML='';return toast(P.message||'失敗',6000)}
      box.innerHTML=`<div class="slim" style="margin-top:8px"><b>要封存：</b><div class="mu" style="margin:2px 0 8px">${SEL.map(esc).join('、')}</div><b>從哪幾台刪？</b><div style="margin:6px 0">${tick(P.machines,()=>true)}</div>${P.machines.map(m=>`<div style="margin-top:8px"><b>${esc(m.name)}：刪 ${m.files.length} 個，約 ${fmtB(m.total)}</b>${m.online?'':'<br><small style="color:var(--orange)">現在連不到它，會先記著，它打開小程式就刪</small>'}
        <div class="mu" style="font-size:12px;word-break:break-all">${m.files.map(f=>esc(f.name)+' '+fmtB(f.size)+(f.known?'':'（不知道下載網址，刪了要自己放回去）')).join('<br>')}</div>
        ${m.keep.length?`<div class="mu" style="font-size:12px;margin-top:4px;word-break:break-all">先留著（別的還要用）：<br>${m.keep.map(f=>esc(f.name)+'　← '+esc(f.by[0])+(f.by.length>1?` 等 ${f.by.length} 個`:'')).join('<br>')}</div>`:''}</div>`).join('')}
        <div class="row" style="margin-top:10px;gap:8px"><button class="btn s" id="arOk">確定封存</button><button class="pill" id="arNo">先不要</button></div><small>全部都勾：主頁也收起來。只勾一台：只刪那台的，主頁還看得到。</small></div>`;
      $('#arNo').onclick=()=>{box.innerHTML=''};$('#arOk').onclick=async()=>{const ms=$$('[data-am]:checked',box).map(x=>x.dataset.am);if(!ms.length)return toast('沒有勾是哪一台',2500);
        if(!confirm('確定？模型檔會直接刪掉。'))return;$('#arOk').disabled=true;toast('封存中…',20000);const x=await api('/api/mdl',{a:'arch',names:SEL,ms});toast(x.message||'失敗',9000);drawSetCat()}};
    const back=n=>{const w=W.find(x=>x.name===n),box=$('#arB');box.style.display='';box.innerHTML=`<b>還原「${esc(n)}」</b><div style="margin:6px 0">把模型下載回：${tick(MS.filter(m=>w.arch.includes(m.id)),()=>true)}</div><div class="row" style="gap:8px"><button class="btn s" id="abOk">還原</button><button class="pill" id="abNo">先不要</button></div>`;box.scrollIntoView({block:'center'});
      $('#abNo').onclick=()=>{box.style.display='none'};$('#abOk').onclick=async()=>{$('#abOk').disabled=true;const x=await api('/api/mdl',{a:'back',names:[n],ms:$$('[data-am]:checked',box).map(x=>x.dataset.am)});toast(x.message||'失敗',9000);drawSetCat()}};
    sb.onclick=async e=>{const t=e.target,mf=t.closest('[data-mf]'),ab=t.closest('[data-ab]'),b=t.closest('[data-mdm]'),mk=t.closest('[data-mk]');if(t.closest('#mcG')){const auto=($('input[name=mcA]:checked')||{}).value!=='0';const x=await api('/api/mdl',{a:'cadd',file:$('#mcF').value,folder:$('#mcD').value,url:$('#mcU').value,auto}).catch(()=>({message:'連不到電腦'}));toast(x.message||'失敗',5000);if(x.ok)drawSetCat();return}const cd=t.closest('[data-mcd]'),c4=t.closest('[data-mc4]'),cx=t.closest('[data-mcx]');if(cd){const x=await api('/api/mdl',{a:'cdl',file:cd.dataset.mcd}).catch(()=>({message:'連不到電腦'}));toast(x.message||'失敗',5000);return}if(c4){const h=((await api('/api/helpers').catch(()=>null)||{}).helpers||[])[0];if(!h)return toast('還沒有 4080',3000);const x=await api('/api/mdl',{a:'cdl',file:c4.dataset.mc4,m:h.url}).catch(()=>({message:'連不到電腦'}));toast(x.message||'失敗',5000);return}if(cx){const x=await api('/api/mdl',{a:'cdel',file:cx.dataset.mcx}).catch(()=>({message:'連不到電腦'}));toast(x.message||'失敗',4000);if(x.ok)drawSetCat();return}if(mk){MK=mk.dataset.mk;LS.set('mdl_kind',MK);return draw()}if(mf){flt=mf.dataset.mf;LS.set('mdl_flt',flt);return draw()}
      if(t.closest('#arGo'))return plan();if(ab)return back(ab.dataset.ab);if(!b)return;
      /* V0.4.89 🗑 每一台各一顆刪除：別的流程還在用也可以刪（之後用到會自己重新下載），排隊中／正在做的工作要用的後端不給刪 */
      const f=CURL[+b.dataset.mi],m=b.dataset.mdm;if(!f)return;
      if(!confirm((f.used.length?`這些流程會用到它：\n${f.used.join('、')}\n\n`+(f.known?'刪了以後，要用的時候會自己重新下載。':'注意：不知道去哪下載它，刪了以後要自己放回去。')+'\n\n':'')+`確定刪掉${MS.length>1?dn(m):''}「${f.name}」？${f.size?'（'+fmtB(f.size)+'）':''}`))return;
      b.disabled=true;const x=await api('/api/mdl',{a:'del',m,name:f.name,kind:f.kind,path:f.path});toast(x.message||'失敗',7000);if(x.ok)drawSetCat();else b.disabled=false};return}
  if(c==='comfy'||c==='dl'||c==='nodes'||c==='tik'){const [s,g]=await Promise.all([api('/api/settings'),api('/api/gen')]);const C=s.cfg||{},k=g.comfy||{};
    sb.innerHTML=`<h2 class="stt">🎨 ComfyUI</h2><section class="ssec"><div class="srow" data-g="cn"><b>連線</b>${k.ok?`<span style="color:var(--green);font-weight:800">● 已連上</span> ${esc(k.url)}<small>ComfyUI ${esc(k.ver)} · ${esc(k.gpu)}${k.vram&&k.vram[1]?' · VRAM 剩 '+fmtB(k.vram[0])+'／'+fmtB(k.vram[1]):''}</small>`:`<span style="color:var(--red);font-weight:800">● 連不到</span><small>${esc(k.err||'')}</small>`}</div>
     <div class="srow"><b>ComfyUI 網址</b><div class="row"><input id="cu" class="gsel" value="${esc(C.comfy_url||'')}" placeholder="自動（Desktop 8000、免安裝版 8188）"><button class="pill acc" id="cus">儲存</button></div><small>空白＝自動找。ComfyUI 跟這個程式在同一台電腦，用 http://127.0.0.1:埠號。</small></div>
     <div class="srow" data-g="dl"><b>📥 IG 分享進來自動開始</b><label style="display:flex;gap:6px;align-items:center"><input type="checkbox" id="sigauto" ${LS.get('igauto',false)?'checked':''}> 照片加好後倒數 3 秒，用上面的提示詞開始（預設關：照片加進去就停，自己按開始）</label><small>IG 貼文按 ✈ 分享 → 選「__NAME__」。這支手機才有效；要先把 App 從主畫面移除再重新「加到主畫面」一次，分享選單才會出現</small></div>
     <div class="srow" data-g="tk"><b>⏰ 喚醒 3060（透過 1060）</b><input id="sw6u" class="gsel" style="width:100%" placeholder="1060 的網址：https://xxx.tailxxxx.ts.net:8765" value="${esc(W60().u)}"><input id="sw6p" class="gsel" type="password" style="width:100%;margin-top:6px" placeholder="1060 的網頁密碼" value="${esc(W60().pw)}"><small>3060 睡著、這頁連不到時，會出現「⏰ 喚醒 3060」按鈕，請 1060 的 TikLive 叫醒它。只有按按鈕才會叫，不會自己叫。網址密碼只存在這支手機</small></div>
     <div class="srow" data-g="tk"><b>🤝 跟 TikLive 互相守護</b>${segH('buddy_on',C.buddy_on===false?0:1,[[1,'開'],[0,'關']])}<small>同一台電腦上，ComfyRemote 和 TikLive 誰沒在跑（而且不是你自己按結束的），另一個就幫它打開。只看本機檔案、2 分鐘看一次。TikLive 那邊也要支援才會反過來幫 ComfyRemote</small></div>
     <div class="srow" data-g="dl" style="padding-bottom:0"><b style="color:var(--accent)">⬇ 下載</b></div>
     <div class="srow" data-g="dl"><b>下載好的照片自動加進生圖</b>${segH('dl_to_gen',C.dl_to_gen===false?0:1,[[1,'開'],[0,'關']])}<small>「⬇ 下載」頁或「分享」進來的照片，加在生圖照片的後面（不洗掉原本的），累積好再一起按開始</small></div>
     <div class="srow" data-g="dl"><div id="igckW" class="mu" style="display:none;margin-bottom:6px"></div><details class="igck" id="igck" style="width:100%"><summary>🔐 IG 登入（選用）：IG 擋沒登入的下載時用 <small id="igckS"></small></summary>
<div class="igckB"><p>下載 IG 時會<b>先不登入</b>抓（公開貼文多半這樣就夠）；抓不到、或是限時動態，才用這裡的登入。為了不讓帳號被鎖，用登入時會<b>慢慢問</b>（每次隔 10～20 秒、一小時最多 30 次），IG 一說太頻繁就整個停下來，時間到自己繼續。<b>請用小號，不要用主帳號</b>；小號也不要加進主帳號的「帳號管理中心」。</p>
<ol><li>在<b>電腦的 Chrome</b> 打開 instagram.com，登入<b>小號</b></li><li>按 <b>F12</b> → 上面選「<b>Application</b>（應用程式）」→ 左邊 <b>Cookies → https://www.instagram.com</b></li><li>找到下面三列，各複製「Value」貼進對應的格子（三個都要）</li><li>按「儲存」。<b>電腦上那個 IG 不要按登出</b>，直接關分頁就好（按登出這組就失效了）</li></ol>
<input id="ckSid" class="gsel" style="width:100%;margin-top:6px" autocomplete="off" placeholder="sessionid（登入身分；第一格也可以貼整串「a=b; c=d」）">
<input id="ckCsrf" class="gsel" style="width:100%;margin-top:6px" autocomplete="off" placeholder="csrftoken（防偽驗證）">
<input id="ckUid" class="gsel" style="width:100%;margin-top:6px" autocomplete="off" inputmode="numeric" placeholder="ds_user_id（帳號編號，一串數字）"><div class="igckR"><button class="btn" id="igckSave">儲存</button><button class="btn s" id="igckDel">刪掉</button></div></div></details></div>
     <div class="srow" data-g="dl"><b>✈ Telegram 登入（私人頻道、大影片）</b><div id="tgW" style="width:100%"><span class="mu">讀取中…</span></div></div>
     <div class="srow" data-g="dl"><b>下載核心 yt-dlp</b>${segH('ytdlp_ch',C.ytdlp_ch==='nightly'?'nightly':'stable',[['stable','穩定版'],['nightly','測試版']])}<button class="pill" id="ytupd" style="width:max-content;margin-top:6px">🔄 馬上更新下載核心</button><small>網站一改版常常抓不到：先按「馬上更新」；還是不行換「測試版」（修得最快）。平常 7 天自動更新一次</small></div>
     <div class="srow" data-g="dl"><b>限速</b><input id="sdlr" class="gsel" style="width:100%" placeholder="空白＝不限；例如 5M＝每秒 5MB" value="${esc(C.dl_rate||'')}"></div>
     <div class="srow" data-g="dl"><b>代理伺服器</b><input id="sdlp" class="gsel" style="width:100%" placeholder="空白＝不用；例如 socks5://127.0.0.1:1080" value="${esc(C.dl_proxy||'')}"></div>
     <div class="srow" data-g="dl"><b>自訂 yt-dlp 參數（進階）</b><input id="sdla" class="gsel" style="width:100%" placeholder="例如 --embed-subs --sub-langs zh-Hant" value="${esc(C.dl_args||'')}"><small>每次下載都會加上</small></div>
     <div class="srow" data-g="dl"><details class="igck" style="width:100%"><summary>🍪 其他網站登入（cookies.txt，選用）<small id="ytckS"></small></summary><div class="igckB"><p>YouTube、TikTok、FB…私人、要登入或年齡限制的才需要。在電腦 Chrome 裝「Get cookies.txt LOCALLY」擴充功能，到那個網站登入後匯出，整份貼到下面。只存在這台電腦。<b>建議用小號。</b></p><textarea id="ytckV" placeholder="# Netscape HTTP Cookie File …" style="min-height:90px"></textarea><div class="igckR"><button class="btn" id="ytckSave">儲存</button><button class="btn s" id="ytckDel">刪掉</button></div></div></details></div>
     <div class="srow" data-g="tk"><b>📨 交辦給 TikLive 的事</b><div id="hoL" class="mu" style="width:100%;line-height:1.7">讀取中…</div><small>ComfyRemote 需要 TikLive 配合的事，會放在這台電腦的 AppHandshake\handoff\TikLive。TikLive 上傳 log 時帶上去，你叫 TikLive 的 Claude 讀 log 就會照做（TikLive 要先照「00_handoff」做一次，之後就自動）</small></div>
     <div class="srow" data-g="nd" style="padding-bottom:0"><b style="color:var(--accent)">🧩 裝節點（一鍵全自動）</b></div>
     <div class="srow" data-g="nd"><div id="ndL" style="width:100%">讀取中…</div><small>按「安裝」：下載 → 安裝 → 重開 ComfyUI → 確認，全部自動。原本有的會先備份。只裝信得過的節點（會把程式下載到電腦上跑）</small></div>
     <div class="srow" style="padding-bottom:0"><b style="color:var(--accent)">🚀 開關 ComfyUI</b></div>
     <div class="srow"><b>ComfyUI 程式位置</b><input id="scexe" class="gsel" style="width:100%" placeholder="空的＝自動找 Comfy Desktop；免安裝版填 run_nvidia_gpu.bat 的完整路徑" value="${esc(C.comfy_exe||'')}"><small>${C._cexe?'目前用：'+esc(C._cexe):'⚠ 還沒找到 ComfyUI 程式：填 Comfy Desktop.exe 或 run_nvidia_gpu.bat 的完整路徑'}</small></div>
     <div class="srow"><b>🚀 直接啟動 ComfyUI</b>${segH('comfy_direct',C.comfy_direct===false?0:1,[[1,'開'],[0,'關']])}<small>${C.comfy_cmd&&C.comfy_cmd.cmd?`已學到啟動指令：打開／重開時直接開 ComfyUI 本體，不會停在 Comfy Desktop 首頁要你再點「打開 ComfyUI」。<br><code style="font-size:11px;word-break:break-all">${esc(C.comfy_cmd.cmd.slice(0,260))}</code> <button class="pill" id="sccx">清掉重學</button>`:'還沒學到：ComfyUI 開著時（自己點一次「打開 ComfyUI」）這邊會自動記下它怎麼啟動的，之後就能直接開'}</small></div>
     <div class="srow"><b>打開的 ComfyUI 縮到工作列</b>${segH('comfy_min',C.comfy_min===false?0:1,[[1,'開'],[0,'關']])}<small>ComfyRemote 幫你打開 Comfy Desktop 時，視窗一出來就縮到下面的工作列，不擋在桌面上（直接啟動的黑色視窗本來就是縮著的）</small></div>
     <div class="srow"><b>連不到就自動打開 ComfyUI</b>${segH('comfy_autostart',C.comfy_autostart===false?0:1,[[1,'開'],[0,'關']])}<small>有工作在等、連不到 1 分半：沒在跑就打開、卡住就重開；之後 5～10 分鐘再試</small></div>
     <div class="srow"><b>🔄 定時重開 ComfyUI</b>${segH('comfy_restart_h',C.comfy_restart_h==null?24:C.comfy_restart_h,[[0,'不要'],[12,'12 小時'],[24,'24 小時'],[48,'48 小時']])}<small>開了這麼久，又剛好空閒（沒排隊、沒在做，閒 10 分鐘以上）就關掉再打開一次。只重開，不更新</small></div>
     <div class="srow"><b>卡住第二次先重開 ComfyUI</b>${segH('comfy_restart_stall',C.comfy_restart_stall===false?0:1,[[1,'開'],[0,'關']])}<small>清記憶體重來後又卡住：多半是 ComfyUI 的視窗卡住（例如跳出更新），先重開它再試</small></div>
     <div class="srow"><b>照片上傳前縮小到</b>${segH('gen_mp',+C.gen_mp,[[0.5,'50 萬'],[1,'100 萬'],[2,'200 萬'],[4,'400 萬'],[0,'原圖']])}<small>像素數。縮小上傳比較快；流程裡本來就會再縮放（你的 GROK 流程縮到長邊 960）。</small></div>
     <div class="srow"><b>生圖時不讓電腦睡眠</b>${segH('keep_awake',C.keep_awake===false?0:1,[[1,'開'],[0,'關']])}<small>跑圖、跑影片、下載模型時叫 Windows 先不要睡眠（螢幕還是會照設定關）。顯示卡在跑的時候電腦去睡，可能會藍畫面（DRIVER_POWER_STATE_FAILURE）。</small></div>
     <div class="srow"><b>Hugging Face 金鑰（token）</b><div class="row"><input id="hft" class="gsel" type="password" autocomplete="off" placeholder="${C.hf_token?esc(C.hf_token)+'（已設定，要換再貼）':'hf_ 開頭的那串'}"><button class="pill acc" id="hfs">儲存</button></div><small>有些模型（例如 FLUX 3 Klein、FLUX Klein 9B）要先在 Hugging Face 網頁登入、到模型頁按同意授權，才能下載。到 huggingface.co → Settings → Access Tokens 建一個「Read」金鑰貼這裡。只存在你的電腦。</small></div>
     <div class="srow"><b>全部做完後清 ComfyUI 記憶體</b>${segH('gen_free_idle',C.gen_free_idle===false?0:1,[[1,'開'],[0,'關']])}<small>排隊的都做完 1 分鐘，叫 ComfyUI 把模型從顯示卡和記憶體清掉（整晚跑完電腦比較輕）。你同時在 ComfyUI 自己玩的話可以關。</small></div>
     <div class="srow"><b>記憶體不夠失敗時自動再試一次</b>${segH('gen_auto_retry',C.gen_auto_retry===false?0:1,[[1,'開'],[0,'關']])}<small>清乾淨記憶體再跑一次，整晚排隊不會因為偶爾一次就少一張。</small></div>
     <div class="srow"><b>一張超過幾分鐘算失敗</b>${segH('gen_timeout_min',+C.gen_timeout_min,[[10,'10'],[30,'30'],[60,'60'],[120,'120'],[240,'240']])}</div></section>`;
    {const want={comfy:'',dl:'dl',nodes:'nd',tik:'tk'}[c];sb.querySelectorAll('.ssec>.srow').forEach(r=>{const g=r.dataset.g||'';if(!(g===want||(g==='cn'&&want!=='dl')))r.remove()});   // V0.4.03 拆成 ComfyUI／⬇ 下載／🧩 裝節點／🤝 TikLive 四個分類
     const T={comfy:'🎨 ComfyUI',dl:'⬇ 下載與 IG 登入',nodes:'🧩 裝節點',tik:'🔗 TikLive 連動（喚醒、守護、交辦）'}[c];sb.querySelector('.stt').textContent=T;if(c==='dl'){const h=sb.querySelector('[data-g="dl"] b[style*="accent"]');if(h)h.closest('.srow').remove()}if(c==='nodes'){const h=sb.querySelector('[data-g="nd"] b[style*="accent"]');if(h)h.closest('.srow').remove()}}
    if($('#cus'))$('#cus').onclick=()=>setVal('comfy_url',$('#cu').value.trim());{const x=$('#scexe');if(x)x.onchange=()=>setVal('comfy_exe',x.value.trim())}{const f=()=>{LS.set('w1060',{u:$('#sw6u').value.trim(),pw:$('#sw6p').value});toast('1060 設定存好了')};if($('#sw6u')){$('#sw6u').onchange=f;$('#sw6p').onchange=f}}{if($('#igckSave')){igckPaint();$("#igckSave").onclick=async()=>{const d={sessionid:$("#ckSid").value.trim(),csrftoken:$("#ckCsrf").value.trim(),ds_user_id:$("#ckUid").value.trim()};if(!d.sessionid){toast("先貼 sessionid");return;}
    if(!/;/.test(d.sessionid)){const miss=[['csrftoken','csrftoken'],['ds_user_id','ds_user_id']].filter(([k])=>!d[k]).map(x=>x[1]);if(miss.length){toast('還少了：'+miss.join('、')+'（三個都要貼）',4000);return}}
    const j=await api("/api/igck",d);toast((j&&j.ok?"":"✖ ")+((j&&j.message)||""),5000);if(j&&j.ok){["#ckSid","#ckCsrf","#ckUid"].forEach(q=>$(q).value="");igckPaint();}};
  $("#igckDel").onclick=async()=>{if(!confirm("刪掉存在電腦裡的 IG 登入？（IG 的次數紀錄、暫停也一起清掉，其他平台不動）"))return;const j=await api("/api/igck",{v:""});toast((j&&j.message)||"已刪掉");igckPaint();}}
  const yp=()=>api('/api/ytck').then(j=>{const e=$('#ytckS');if(e)e.textContent=j&&j.has?'（'+j.msg+'）':''}).catch(()=>{});if($('#ytckSave')){yp();$('#ytckSave').onclick=async()=>{const v=$('#ytckV').value;if(!v.trim())return toast('先貼上 cookies.txt 的內容');const j=await api('/api/ytck',{v});toast((j.ok?'':'✖ ')+(j.message||''),4000);if(j.ok){$('#ytckV').value='';yp()}};$('#ytckDel').onclick=async()=>{if(!confirm('刪掉存在電腦裡的 cookies.txt？'))return;const j=await api('/api/ytck',{v:''});toast(j.message||'');yp()}}}if($('#ndL'))ndPaint();if($('#tgW'))tgPaint();[['sdlr','dl_rate'],['sdlp','dl_proxy'],['sdla','dl_args']].forEach(([i,k])=>{const x=$('#'+i);if(x)x.onchange=()=>setVal(k,x.value.trim())});if($('#ytupd'))$('#ytupd').onclick=async()=>{const j=await api('/api/ytupd',{});toast(j.message||'',4000)};if($('#hoL'))api('/api/handoff').then(j=>{const e=$('#hoL');if(!e)return;const L=(j&&j.items)||[];e.innerHTML=L.length?L.map(x=>`${{none:'⚪ 還沒收到',logged:'🟡 已進 TikLive 的 log',old:'🟠 收到舊版、新版還沒收到',done:'✅ 做好了'}[x.state]||x.state}　${esc(x.id)}${x.ver?'（TikLive V'+esc(x.ver)+'）':''}`).join('<br>'):'（電腦上還沒有交辦單：電腦版 ComfyRemote 開過一次就會放）'}).catch(()=>{});{const x=$('#sigauto');if(x)x.onchange=()=>{LS.set('igauto',x.checked);toast(x.checked?'IG 分享進來會自動開始':'IG 分享進來只放照片，不自動開始')}}{const x=$('#sccx');if(x)x.onclick=async()=>{await setVal('comfy_cmd',{});x.closest('small').textContent='清掉了：下次 ComfyUI 開著時會重新學'}}if($('#hfs'))$('#hfs').onclick=()=>{const v=$('#hft').value.trim();if(!v)return toast('先貼上金鑰');setVal('hf_token',v);$('#hft').value=''};}
  else if(c==='look'){sb.innerHTML=`<h2 class="stt">🎨 外觀與通知</h2><section class="ssec"><div class="srow"><b>深色／淺色</b>${segH('_mode',LS.get('mode','dark'),[['dark','🌙 深色'],['light','☀ 淺色']])}</div>
     <div class="srow"><b>版面</b>${segH('_view',document.body.classList.contains('pc')?'pc':'m',[['m','📱 手機版'],['pc','🖥 網頁版（大螢幕）']])}<small>只影響這支手機／這個瀏覽器。</small></div></section>
     <section class="ssec"><h3>做好通知</h3><div class="srow"><label class="row"><input type="checkbox" id="ntv" ${LS.get('nt_vib',true)?'checked':''}> <b>📳 震動</b></label><small>做好一張震一下（iPhone 的瀏覽器不支援震動）</small></div>
     <div class="srow"><label class="row"><input type="checkbox" id="nts" ${LS.get('nt_snd',true)?'checked':''}> <b>🔔 叮一聲</b></label><small>全部做完、或你切到別的 App 時才響；開著頁面時分頁標題也會變「✅ 做好了」</small><button class="pill" id="ntt" style="width:max-content">試聽</button></div></section>`;
    $('#ntv').onchange=()=>LS.set('nt_vib',$('#ntv').checked);$('#nts').onchange=()=>LS.set('nt_snd',$('#nts').checked);$('#ntt').onclick=()=>{gBeep();if(navigator.vibrate&&LS.get('nt_vib',true))navigator.vibrate([120,80,120])}}
  else if(c==='login'){sb.innerHTML=`<h2 class="stt">🔒 登入</h2><section class="ssec"><div class="srow"><b>登出這支手機</b><small>下次打開要重新輸入 PIN。PIN 在電腦上「⚙ 設定 → 📱 手機網頁」改。</small><button class="btn s" id="out">登出</button></div></section>`;
    $('#out').onclick=async()=>{await api('/api/logout',{});TOK='';LS.set('tok','');showLogin()}}
  else if(c==='log'){sb.innerHTML=`<h2 class="stt">📜 LOG</h2><section class="ssec"><div class="srow"><div class="row"><select id="lf" class="gsel"><option>app_log.txt</option><option>error_log.txt</option><option>ui_freeze_log.txt</option><option>update_log.txt</option></select><button class="pill acc" id="lg">讀取</button></div><small>出問題時：電腦上「📜 LOG → 📦 匯出最近 7 天」，把 zip 傳給 AI。</small></div><pre id="lt" style="display:none"></pre></section>`;
    $('#lg').onclick=async()=>{const r=await api(U('/api/log',{f:$('#lf').value}));const p=$('#lt');p.style.display='';p.textContent=r.text||'（空的）';p.scrollTop=p.scrollHeight}}
  else if(c==='lab'){const j=await api('/api/settings');const L=j.lab||{};
    sb.innerHTML=`<h2 class="stt">🧪 實驗工作區</h2>${(j.labs||[]).length?`<section class="ssec">${(j.labs||[]).map(([k,n,d])=>`<div class="srow"><b>${esc(n)}</b>${segH('lab:'+k,L[k]?1:0,[[1,'開'],[0,'關']])}<small>${esc(d||'')}</small></div>`).join('')}</section>`:''}<section class="ssec"><div class="srow"><b>📥 匯入朋友的工作流（JSON）</b><small>電腦版 ComfyUI 存的 .json，或 ComfyUI 做出來的原圖（PNG）直接丟進來。會幫你看每一台缺什麼，能自己抓的會自己抓，然後就可以在手機上跑。</small>
      <label class="btn s ufile" style="margin-top:8px">📱 從手機選（JSON、PNG）<input type="file" id="wlF" accept=".json,application/json,image/png"></label><button class="btn s" id="wlPc" style="margin-top:8px">🖥 從 3060 電腦選</button></div><div id="wlR"></div><details class="srow" id="wlC"><summary><b>📖 錯誤代碼：怎麼辦</b></summary><div class="mu">讀取中…</div></details></section>`;wlInit();$('#wlC').ontoggle=async e=>{if(!e.target.open)return;const q=await api('/api/wf_lab',{a:'codes'});if(q.ok)e.target.lastElementChild.innerHTML=q.items.map(x=>`<div style="padding:4px 0"><b>${x.c}</b>${x.n?`（近 7 天 ${x.n} 次）`:''} ${esc(x.fix)}</div>`).join('')}}
  else if(c==='bak'){sb.innerHTML=`<h2 class="stt">🗂 備份與還原</h2><section class="ssec"><div class="srow"><b>💾 匯出備份</b><small>電腦的設定、📚 骨架庫、👗 衣服庫、這支手機的配方和偏好，存成一個 .json 檔（IG／Telegram 登入、密碼<b>不會</b>放進去）</small><button class="btn" id="bkE" style="margin-top:6px">⬇ 下載備份檔</button></div>
    <div class="srow"><b>📂 從備份還原</b><small>選之前下載的備份檔：設定蓋回去、骨架庫加回沒有的、這支手機的配方和偏好蓋回去</small><button class="btn" id="bkI" style="margin-top:6px">選備份檔…</button><input type="file" id="bkF" accept=".json,application/json" style="display:none"><div id="bkM" class="mu" style="margin-top:6px"></div></div></section>`;   // V0.4.15 從 YT Download 搬過來的匯出還原
    $('#bkE').onclick=async()=>{const [st,po,of]=await Promise.all([api('/api/settings'),api('/api/poses'),api('/api/outfits')]);const cfg={...(st.cfg||{})};delete cfg.hf_token;delete cfg._cexe;
      const ls={};for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k&&k.startsWith('app_')&&!/tok|pin|pw|cookie|sess|1060/i.test(k))ls[k]=localStorage.getItem(k)}
      const b=new Blob([JSON.stringify({app:'ComfyRemote',ver:$('#ver').textContent,t:new Date().toISOString(),cfg,poses:po.items||[],outfits:(of&&of.items)||[],ls},null,1)],{type:'application/json'});
      const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=`ComfyRemote_備份_${new Date().toISOString().slice(0,10)}.json`;document.body.appendChild(a);a.click();a.remove();toast('⬇ 備份檔下載了',3000)};
    $('#bkI').onclick=()=>$('#bkF').click();$('#bkF').onchange=async()=>{const f=$('#bkF').files[0];if(!f)return;let d=null;try{d=JSON.parse(await f.text())}catch(e){}
      if(!d||d.app!=='ComfyRemote')return $('#bkM').textContent='✖ 這不是 ComfyRemote 的備份檔';if(!confirm(`用 ${d.t?d.t.slice(0,10):''} 的備份還原？（現在的設定會被蓋掉）`))return;
      const M=[];if(d.cfg){const r=await api('/api/settings',d.cfg);M.push(`設定 ${(r.changed||[]).length} 項`)}if(d.poses&&d.poses.length){const r=await api('/api/poses',{op:'merge',items:d.poses});M.push(r.message||'')}if(d.outfits&&d.outfits.length){const r=await api('/api/outfits',{op:'merge',items:d.outfits});M.push(r.message||'')}
      if(d.ls){let n=0;Object.entries(d.ls).forEach(([k,v])=>{if(k.startsWith('app_')&&!/tok|pin|pw|cookie|sess|1060/i.test(k)){try{localStorage.setItem(k,v);n++}catch(e){}}});M.push(`這支手機 ${n} 項`)}
      $('#bkM').textContent='✔ 還原好了：'+M.join('、')+'。重新整理頁面就會套用';toast('✔ 還原好了，重新整理一次',4000)}}
  else if(c==='about'){const cl=await api('/api/changelog');sb.innerHTML=`<h2 class="stt">ℹ 關於</h2><section class="ssec"><div class="srow"><b>__TITLE__</b>目前 V${esc($('#ver').textContent.replace(/^V/,''))}<small>更新：上面「更新包」分頁。</small></div>
     ${(cl.log||[]).slice(0,10).map(x=>`<div class="srow"><b>V${esc(x.version)} <span class="mu">${esc(x.date||'')}</span></b><ul style="margin:0;padding-left:18px;font-size:13px;line-height:1.55">${(x.items||[]).map(i=>`<li>${esc(i)}</li>`).join('')}</ul></div>`).join('')}</section>`}
  sb.onclick=sb.onclick||(async e=>{const b=e.target.closest('.seg[data-sk] button');if(!b)return;const k=b.closest('.seg').dataset.sk,v=b.dataset.v;
    $$('button',b.parentNode).forEach(x=>x.classList.toggle('on',x===b));
    if(k==='_mode')return setMode(v);if(k==='_view')return setView(v);
    if(k.startsWith('lab:')){const r=await api('/api/lab',{k:k.slice(4),on:v==='1'});return toast(r.ok?'✔ 已儲存':(r.message||'沒存到'))}
    if(k==='ytdlp_ch'){await setVal(k,v);api('/api/ytupd',{});return toast(v==='nightly'?'換測試版：背景下載中':'換回穩定版：背景下載中',3500)}
    setVal(k,k==='keep_awake'?v==='1':+v)})}

// ---- 流程：電腦上 Data\workflows 裡的 ComfyUI 流程；可以從手機匯入
async function wfPane(){const p=$('#spane');p.innerHTML='<div class="empty">讀取中…</div>';const j=await api('/api/gen?full=1');if(!j.ok)return;
  p.innerHTML=`<details class="gadv" style="margin-bottom:10px"><summary>➕ 匯入流程／從官方範本做 <span class="mu">偶爾才用</span></summary><section class="ssec"><div class="srow"><b>➕ 匯入 ComfyUI 流程</b><small style="margin:0 0 8px">ComfyUI 裡「另存」的一般 .json 或「Export (API)」都可以。同名的會換掉（舊的自動備份到 workflows\\_old）。</small>
   <label class="btn s ufile">📂 選擇流程檔（.json）<input type="file" id="wff" accept=".json,application/json"></label></div>
   <div class="srow"><b>📥 從 ComfyUI 官方範本做流程</b><small style="margin:0 0 8px">直接拿你 ComfyUI 裡內建的範本（ComfyUI 要開著）。子圖會自動展開。</small>
   <div class="row"><button class="btn s" data-tpl="video_minimax_h3_t2v" data-nm="H3 文字生影片">🎬 H3 文字生影片</button><button class="btn s" data-tpl="video_minimax_h3_i2v" data-nm="H3 圖生影片">🖼 H3 圖生影片</button></div>
   <div class="row" style="margin-top:6px"><input id="tpln" placeholder="其他範本名稱，例如 video_minimax_h3_r2v" style="flex:1"><button class="btn s" id="tplgo">做成流程</button></div></div></section></details>
   ${(j.wfs||[]).map(w=>`<div class="upk"><div class="uh"><b style="color:var(--strong);font-size:16px">${esc(w.name)}</b>${w.name===j.wf?'<span class="utag">目前用的</span>':''}<small>${esc(w.fmt||'')}格式 · ${w.nodes||0} 個節點</small></div>
   ${w.err?`<div class="ubad">✖ ${esc(w.err)}</div>`:`<div class="mu" style="margin-top:6px;line-height:1.6">${w.need_img?'📷 照片 → '+esc(w.img_node):'不用照片'}<br>✏ 提示詞 → ${esc(w.pos||'找不到')}${w.neg?'<br>✏ 負面 → '+esc(w.neg):''}<br>🖼 輸出 → ${esc((w.outputs||[]).join('、')||'沒有 SaveImage')}</div>`}</div>`).join('')||'<div class="empty">還沒有流程</div>'}`;
  const tpl=async(t,nm)=>{const ex=(j.wfs||[]).some(w=>w.name===(nm||t));if(ex&&!confirm(`已經有「${nm||t}」，重新抓範本換掉？（舊的會備份）`))return;toast('抓範本中…',8000);
    const r=await api(U('/api/gen_tpl',{tpl:t,name:nm||'',force:ex?1:''}),{});toast(r.message||'失敗',8000);if(r.ok)wfPane()};
  $$('[data-tpl]',p).forEach(b=>b.onclick=()=>tpl(b.dataset.tpl,b.dataset.nm));$('#tplgo').onclick=()=>{const t=$('#tpln').value.trim();if(t)tpl(t,'')};
  $('#wff').onchange=async()=>{const f=$('#wff').files[0];if(!f)return;const r=await api(U('/api/gen_wf',{name:f.name}),await f.arrayBuffer(),true);toast(r.message||'失敗',5000);if(r.ok)wfPane()}}

// ================= V0.4.94 🧪 實驗區：丟電腦版的 JSON 進來 → 檢查 → 直接在手機上跑
function wlInit(){const last=LS.get('wl_last','');$('#wlF').onchange=()=>{const f=$('#wlF').files[0];$('#wlF').value='';if(f)go(f)};if($('#wlPc'))$('#wlPc').onclick=()=>pcPick(async L=>{const x=L[0];if(/\.zip$/i.test(x.name))return pcFav(L);
    const b=await fetch(U('/api/pc_wf',{id:x.id}),{headers:{'x-app-token':TOK}}).catch(()=>null);if(!b||!b.ok||/json/.test(b.headers.get('content-type')||'')){const e=b?await b.json().catch(()=>({})):{};return toast(e.message||'讀不到這個檔',4000)}go(new File([await b.blob()],x.name))},true);
  const go=async f=>{
    const nm=f.name.replace(/\.(json|png)$/i,'').replace(/[\\/:*?"<>|]/g,' ').trim()||'匯入的流程';$('#wlR').innerHTML='<div class="mu">檢查中…</div>';
    try{const g=await api('/api/gen?full=1');if((g.wfs||[]).some(w=>w.name===nm)&&!confirm(`已經有「${nm}」，換成這一份？（舊的會備份）`))return $('#wlR').innerHTML='';
      const r=await api(U('/api/gen_wf',{name:nm}),await f.arrayBuffer(),true);if(!r.ok){$('#wlR').innerHTML=`<div class="ubad">✖〔L1〕讀不進去：${esc(r.message||'')}</div>`;return}LS.set('wl_last',r.name);wlShow(await api('/api/wf_lab',{wf:r.name}))}
    catch(e){$('#wlR').innerHTML=`<div class="ubad">✖ ${esc(e.message)}</div>`}};
  if(last)api('/api/wf_lab',{wf:last}).then(r=>{if($('#wlR')&&r.ok)wlShow(r)}).catch(()=>{})}
function wlShow(r){const box=$('#wlR');if(!box)return;if(!r.ok){box.innerHTML=`<div class="ubad">✖ ${esc(r.message||'檢查失敗')}</div>`;return}
  const vid=r.kinds.filter(k=>k==='video').length,img=r.n_img-vid,nm=m=>m.m?gLaneNm({gpu:m.gpu,name:m.name,url:m.m}):`🖥 ${gGpuS(m.gpu)||''}（這台）`;
  const mc=m=>{let h='',go=false;if(!m.on)h='<div class="ubad">✖〔L2〕這台的 ComfyUI 沒開，打開後按「再檢查」</div>';else if(m.err)h=`<div class="ubad">✖〔L7〕${esc(m.err)}</div>`;else{const un=m.miss.filter(x=>!x.src),ok=m.miss.filter(x=>x.src);go=!m.nodes.length&&!un.length;
      if(m.nodes.length)h+=`<div class="ubad">✖〔L3〕缺 ${m.nodes.length} 個節點，要先裝擴充：<br>${m.nodes.map(x=>'・'+esc(x.n)+(x.pk==='comfy-core'?'（內建的 → 更新 ComfyUI 就有）':x.pk?`（<a href="${/\//.test(x.pk)?'https://github.com/'+esc(x.pk):'https://registry.comfy.org/nodes/'+esc(x.pk)}" target="_blank" rel="noopener" style="color:var(--accent);text-decoration:underline">${esc(x.pk)}</a>）`:'')).join('<br>')}<br>${m.m?'到那台的 ComfyUI 裝；裝不了就用另一台跑':'在 ComfyUI 的管理器搜尋'+(m.nodes.some(x=>x.pk)?'括號裡的名字':'這些名字')+'，裝好重開。如果都是很基本的節點，先更新 ComfyUI'}</div>`;
      if(ok.length)h+=`<div class="mu">⬇ 還缺 ${ok.length} 個模型${ok.some(x=>x.size)?'（約 '+fmtB(ok.reduce((a,x)=>a+(x.size||0),0))+'）':''}，按開始會自己抓：<br>${ok.map(x=>'・'+esc(x.file)+(x.src==='copy'?'（跟這台拿）':'')).join('<br>')}</div>`;
      un.forEach(x=>h+=`<div class="ubad">✖〔L4〕不知道去哪下載：${esc(x.file)}<br><input class="wlU" data-f="${esc(x.file)}" data-d="${esc(x.folder)}" placeholder="貼 Hugging Face 連結（檔案的，或整個模型頁）" style="width:100%;margin-top:4px"></div>`);
      if(un.length&&m.m)h+='<div class="mu">或者先在 3060 的管理器下載好，再按「再檢查」，4080 會自己跟 3060 拿。</div>';if(!h)h='<div class="mu">✔ 都有，可以跑</div>'}
    return `<div class="srow"><b>${esc(nm(m))}</b>${h}${go&&r.outs.length&&!r.err?`<button class="btn s" data-wlgo="${esc(m.m||'local')}" style="margin-top:6px">▶ 用這台跑</button>`:''}</div>`};
  box.innerHTML=`<div class="srow"><b>${esc(r.name)}</b>${r.err?`<div class="ubad">✖ ${esc(r.err)}</div>`:`<div class="mu">${[img?`📷 ${img} 張照片`:'',vid?`🎬 ${vid} 支影片`:'',r.pos?'✏ 有提示詞':'⚠〔L6〕找不到打字的框，會照檔案裡原本的字跑',r.outs.length?'':'✖〔L5〕沒有存檔的節點，跑完拿不到結果'].filter(Boolean).join(' · ')}</div>`}${(r.warn||[]).map(x=>`<div class="ubad">⚠〔L8〕${esc(x)}</div>`).join('')}${(r.boxes||[]).length>1?`<div style="margin:8px 0 4px"><b>✏ 哪一個是提示詞？</b>${r.boxes.map((x,i)=>`<label style="display:block;padding:5px 0"><input type="radio" name="wlP" data-i="${i}" ${x.on?'checked':''}> ${esc(x.title)}<span class="mu"> ${esc(x.s||'（空的）')}</span></label>`).join('')}</div>`:''}${(r.slots||[]).length>1?`<div style="margin:8px 0 4px"><b>🏷 照片格子的名字</b><span class="mu">（點一下改）</span><div class="row" style="flex-wrap:wrap;gap:6px;margin-top:4px">${r.slots.map((x,i)=>`<button class="pill" data-wls="${i}">${i+1}. ${esc(x)}</button>`).join('')}</div></div>`:''}<button class="pill" id="wlA" style="margin-top:6px">🔄 再檢查</button> <button class="pill" id="wlG">🔍 看流程圖</button> <button class="pill er" id="wlD">🗑 拿掉這個流程</button></div>${r.mach.map(mc).join('')}`;
  const re=async b=>{toast('檢查中…',3000);wlShow(await api('/api/wf_lab',Object.assign({wf:r.name},b||{})))};$('#wlA').onclick=()=>re();$('#wlG').onclick=()=>wgOpen(r.name);$$('[data-wls]',box).forEach(e=>e.onclick=()=>{const t=prompt('這一格叫什麼？（例如：人物、衣服）',r.slots[+e.dataset.wls]);if(t&&t.trim())re({a:'slot',i:+e.dataset.wls,title:t})});$$('[name=wlP]',box).forEach(e=>e.onchange=()=>{const x=r.boxes[+e.dataset.i];re({a:'pos',n:x.n,t:x.t})});$('#wlD').onclick=async()=>{if(!confirm(`拿掉「${r.name}」？（模型不會刪，流程檔搬到 _old）`))return;const q=await api('/api/wf_lab',{a:'del',wf:r.name});toast(q.message||'失敗',3000);if(q.ok){LS.set('wl_last','');box.innerHTML=''}};
  $$('.wlU',box).forEach(e=>e.onchange=async()=>{const q=await api('/api/wf_lab',{a:'link',wf:r.name,file:e.dataset.f,folder:e.dataset.d,url:e.value});if(!q.ok)return toast(q.message||'失敗',6000);toast('✔ 連結記好了',2000);wlShow(q)});
  $$('[data-wlgo]',box).forEach(b=>b.onclick=async()=>{const g=await api('/api/gen?full=1');if(g.ok&&g.wfs)GWFS=g.wfs.filter(w=>!w.hide);const w=GWFS.find(x=>x.name===r.name);if(!w)return toast('找不到這個流程，再匯入一次',4000);
    LS.set('glane:'+(gIsVid(w)?'vid':'img'),b.dataset.wlgo);LS.set('gwf',w.name);LS.set('gprompt','');CUR='gen';LS.set('tab','gen');tabs();show();scrollTo(0,0);toast('放好照片、打字，按開始',4000)})}
// ---- 👤 人物庫：很多張某人的照片存成編號 a01…；提示詞寫 a01 → 自動帶他的照片當參考
async function pplPane(){const p=$('#spane');p.innerHTML='<div class="empty">讀取中…</div>';const r=await api('/api/people');if(!r.ok)return p.innerHTML=`<div class="ubad">${esc(r.message||'讀不到')}</div>`;
  const L=r.people||[];
  p.innerHTML=`<section class="ssec"><div class="srow"><b>👤 人物庫</b><small style="margin:0 0 8px">把某個人的照片存成一個編號（a01、a02…）。之後提示詞寫到編號，例如「圖一女生與 a01 喝著咖啡」，就會自動把他的照片當參考圖帶進去。<br>
   能用的流程：<b>GROK 改圖</b>（帶 1 張，a01 變成「圖二中的人」）、<b>H3 照片動起來（臉穩定）／參考生影片</b>（每人帶 3 張）。<br>照片建議 5～10 張：臉清楚、只有他一個人、不同角度和表情；第一張（代表）放最清楚的正臉。</small>
   <button class="btn s" id="pnew">＋ 新增人物</button></div></section>
   ${L.map(x=>`<div class="upk" data-c="${x.code}"><div class="uh"><b style="color:var(--strong);font-size:18px">${x.code}</b><input class="pnm" value="${esc(x.name)}" placeholder="名字（可不填）" style="flex:1;margin-left:8px"><small>${x.photos.length} 張</small></div>
     <div style="display:flex;flex-wrap:wrap;gap:6px;margin:8px 0">${x.photos.map((f,i)=>`<div style="position:relative"><img src="${IMGU('people/'+x.code+'/'+f)}" data-cv="${esc(f)}" style="height:84px;border-radius:6px;${i?'':'outline:2px solid var(--accent)'}" title="點一下設成代表照"><i data-dp="${esc(f)}" style="position:absolute;top:-5px;right:-5px;width:20px;height:20px;border-radius:50%;background:var(--red);color:#fff;font-style:normal;font-size:12px;line-height:20px;text-align:center">✕</i>${i?'':'<span class="ftag" style="position:absolute;left:2px;bottom:4px">代表</span>'}</div>`).join('')||'<span class="mu">還沒有照片</span>'}</div>
     <div class="row"><label class="btn s ufile">📷 加照片（可多選）<input type="file" accept="image/*" multiple data-up="1"></label><span class="grow"></span><button class="btn s" data-pdel="1" style="color:var(--red)">🗑 刪除這個人</button></div></div>`).join('')||'<div class="empty">還沒有人物：按「＋ 新增人物」</div>'}`;
  $('#pnew').onclick=async()=>{const nm=prompt('名字（可不填，例如：小美）','');if(nm===null)return;const r=await api(U('/api/people',{a:'new',name:nm}),{});toast(r.message||'失敗');pplPane()};
  $$('.upk[data-c]',p).forEach(c=>{const code=c.dataset.c;
    c.querySelector('.pnm').onchange=e=>api(U('/api/people',{a:'name',code,name:e.target.value}),{}).then(()=>toast('✔ 存好'));
    c.querySelector('[data-up]').onchange=async e=>{const F=[...e.target.files];e.target.value='';for(let i=0;i<F.length;i++){toast(`上傳 ${i+1}／${F.length}…`,60000);let b;try{b=await shrink(F[i])}catch(x){toast(`第 ${i+1} 張讀不到`,4000);continue}
      const r=await api(U('/api/people',{a:'add',code}),await b.arrayBuffer(),true);if(!r.ok){toast(r.message||'失敗',5000);break}}toast(`✔ ${code} 加了照片`);pplPane()};
    c.onclick=async e=>{const d=e.target.closest('[data-dp]');if(d){if(!confirm('刪掉這張照片？'))return;await api(U('/api/people',{a:'del',code,f:d.dataset.dp}),{});return pplPane()}
      const cv=e.target.closest('[data-cv]');if(cv){await api(U('/api/people',{a:'cover',code,f:cv.dataset.cv}),{});toast('✔ 設成代表照');return pplPane()}
      if(e.target.closest('[data-pdel]')){if(!confirm(`刪除 ${code} 和他所有照片？（會搬到 people\\_old，可以救回）`))return;const r=await api(U('/api/people',{a:'del',code}),{});toast(r.message||'');pplPane()}}})}

// ---- 📦 更新包（照 TikLive）：選檔 → 上傳 → 先看這版改了什麼 → 按「確定更新」才更新；⏪ 退回前面的版本
async function updPane(){const p=$('#spane');const cur=$('#ver').textContent.replace(/^V/,'');
  p.innerHTML=`<div class="cup" id="cup">☁ 雲端更新：讀取中…</div><section class="ssec"><div class="srow" style="border-bottom:0"><b>📦 更新包（手動）</b><div class="snote" style="margin:0 0 8px">目前 V${esc(cur)}。選手機裡的 __PREFIX___V版本.zip，上傳後會先顯示更新內容，按「確定更新」才會開始。更新時程式不用關，正在跑的生圖不會中斷。</div>
   <label class="btn ufile">📦 選擇更新包（.zip）<input type="file" id="updF" accept=".zip,application/zip,application/x-zip-compressed,application/octet-stream"></label><div id="updR"></div></div>
   <div class="srow" style="border-bottom:0;margin-top:4px"><b>⏪ 退回前面的版本</b><div class="snote" style="margin:0 0 8px">更新後如果出問題，可以退回更新前的版本（用每次更新前自動做的備份，一樣不用關程式）。</div><div id="rbList">讀取中…</div></div></section>`;
  $('#updF').onchange=e=>{const f=e.target.files&&e.target.files[0];e.target.value='';if(f)updUpload(f)};rbLoad();cuDraw()}
/* V0.3.41 🏷 提示詞積木：自己建分類和選項（單選或可複選、不選就不加），選了的會加在上面那段後面；📚 整篇範本：存好的整篇文字。存在電腦上，每支手機都一樣 */
let PKT={cats:[],docs:[]},PKS=LS.get('pksel',{}),PKL=0,PKQ='';
const pkId=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,6);
async function pkLoad(){try{const r=await api('/api/pkit');if(r&&r.ok){PKT={cats:r.cats||[],docs:r.docs||[]};PKL=1}}catch(e){}pkDraw();pdDraw();pkPrev()}
async function pkSave(){try{const r=await api('/api/pkit',{cats:PKT.cats,docs:PKT.docs});if(!r.ok)toast('✖ '+(r.message||'存不進去'),4000)}catch(e){toast('✖ 連不到電腦，沒存到',4000)}}
function pkCombos(){let C=[[]];for(const c of PKT.cats){const S=PKS[c.id]||[];const sel=c.opts.filter(o=>S.includes(o.id)).map(o=>o.t.trim());if(c.rand&&c.opts.length){C=C.map(cb=>[...cb,`〔🎲${c.name}〕`]);continue}if(!sel.length)continue;   // V0.3.47「各做一張」的分類：選了幾個就做幾種
  C=c.each&&c.multi&&sel.length>1?C.flatMap(cb=>sel.map(t=>[...cb,t])):C.map(cb=>[...cb,...sel])}return C.map(x=>x.join('，'))}
function pkSuffix(){return pkCombos()[0]||''}
function pkRoll(q){return String(q).replace(/〔🎲([^〕]+)〕/g,(m,n)=>{const c=PKT.cats.find(x=>x.name===n);if(!c||!c.opts.length)return '';const S=PKS[c.id]||[];const L=S.length?c.opts.filter(o=>S.includes(o.id)):c.opts;return L[Math.floor(Math.random()*L.length)].t.trim()})}   // V0.3.54 🎲 每張隨機一個
function pkJoinX(t,x){t=String(t||'').trim();if(!x)return t;if(!t)return x;return t.replace(/[，,。.、\s]+$/,'')+'，'+x}
function pkJoin(t){return pkJoinX(t,pkSuffix())}
function pkAll(t){return pkCombos().map(x=>pkJoinX(t,x))}
function pkLP(root,sel,fn){root.querySelectorAll(sel).forEach(el=>{let tm=0,x0=0,y0=0;const c=()=>clearTimeout(tm);
  el.addEventListener('pointerdown',e=>{x0=e.clientX;y0=e.clientY;el._lp=0;tm=setTimeout(()=>{el._lp=1;try{navigator.vibrate&&navigator.vibrate(25)}catch(_){}fn(el)},550)});
  el.addEventListener('pointerup',c);el.addEventListener('pointercancel',c);el.addEventListener('pointerleave',c);el.addEventListener('pointermove',e=>{if(Math.abs(e.clientX-x0)+Math.abs(e.clientY-y0)>12)c()});
  el.addEventListener('contextmenu',e=>e.preventDefault());el.addEventListener('click',e=>{if(el._lp){el._lp=0;e.stopImmediatePropagation();e.preventDefault()}},true)})}
function pkAsk(title,val,btns,multi){return new Promise(ok=>{const o=document.createElement('div');o.id='pkOv';
  o.innerHTML=`<div class="pkW"><b style="color:var(--strong)">${esc(title)}</b>${val==null?'':multi?'<textarea id="pkV"></textarea>':'<input id="pkV" autocomplete="off">'}<div class="pkB">${btns.map((b,i)=>`<button class="btn ${b[1]||'s'}" data-i="${i}">${esc(b[0])}</button>`).join('')}</div></div>`;
  document.body.appendChild(o);const v=o.querySelector('#pkV');if(v){v.value=val;setTimeout(()=>{v.focus();try{v.setSelectionRange(v.value.length,v.value.length)}catch(_){}},50)}
  o.onclick=e=>{const b=e.target.closest('[data-i]');if(e.target===o){o.remove();ok({i:-1})}else if(b){const r={i:+b.dataset.i,v:v?v.value:''};o.remove();ok(r)}}})}
function pkDraw(){const box=$('#gpk');if(!box)return;const op=LS.get('gpk_o',true);
  box.innerHTML=`<details class="gadv" id="gpkd" ${op?'open':''}><summary>🏷 提示詞積木 <span class="mu">點選項＝加在上面那段後面；不選就不加</span></summary>
  ${PKT.cats.length?'':'<div class="mu" style="font-size:13px;padding:4px 2px 8px">還沒有分類：按「＋ 新分類」建一個（例如：場景），再按它的「＋」加選項。</div>'}
  ${PKT.cats.reduce((a,c)=>a+c.opts.length,0)>20?`<input id="pkQ" class="gsel" placeholder="🔍 找選項（例如：教室）" value="${esc(PKQ)}" style="margin:4px 0 6px;width:100%">`:''}
  ${PKT.cats.map(c=>{const fold=(LS.get('pkfold',{}))[c.id],ns=(PKS[c.id]||[]).length,sn=c.opts.filter(o=>(PKS[c.id]||[]).includes(o.id)).map(o=>o.t).join('、');return `<div class="pkC"><div class="pkCn" data-cn="${c.id}">${fold?'▸':'▾'} ${esc(c.name)} <small>${c.rand?'🎲 每張隨機':c.each?'📚 選幾個做幾種':c.multi?'可複選':'單選'}・${c.opts.length} 個${ns?'・選了 '+ns:''}・長按改</small>${fold&&sn?`<div class="mu" style="font-weight:400;font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(sn)}</div>`:''}</div>${fold?'':`<div class="pkOs">${c.opts.filter(o=>!PKQ||o.t.includes(PKQ)||(PKS[c.id]||[]).includes(o.id)).map(o=>`<button class="pkO${(PKS[c.id]||[]).includes(o.id)?' on':''}" data-c="${c.id}" data-o="${o.id}">${esc(o.t)}</button>`).join('')}<button class="pkAdd" data-add="${c.id}">＋</button></div>`}</div>`}).join('')}
  <div class="row" style="gap:8px;margin-top:6px;align-items:center;flex-wrap:wrap"><button class="pill" id="pkNew">＋ 新分類</button><button class="pill" id="pkExp" title="積木和範本存成一個檔（備份、搬到別台電腦）">⬇ 匯出</button><button class="pill" id="pkImp">⬆ 匯入</button><input type="file" id="pkImpF" accept=".json,application/json" style="display:none"><span class="mu" style="font-size:12px">點分類名稱收合；長按分類名稱或選項：改名、編輯、刪除</span></div></details>`;
  $('#gpkd').ontoggle=()=>LS.set('gpk_o',$('#gpkd').open);
  {const q=$('#pkQ');if(q)q.oninput=()=>{PKQ=q.value.trim();pkDraw();const n=$('#pkQ');n.focus();n.setSelectionRange(n.value.length,n.value.length)}}   // V0.3.63 選項多時可以搜尋
  box.querySelectorAll('[data-o]').forEach(b=>b.onclick=()=>{const c=PKT.cats.find(x=>x.id===b.dataset.c);if(!c)return;let S=PKS[c.id]||[];const id=b.dataset.o;
    S=S.includes(id)?S.filter(x=>x!==id):(c.multi?[...S,id]:[id]);PKS[c.id]=S;LS.set('pksel',PKS);pkDraw();pkPrev()});
  box.querySelectorAll('[data-cn]').forEach(b=>b.onclick=()=>{const F=LS.get('pkfold',{});F[b.dataset.cn]=!F[b.dataset.cn];LS.set('pkfold',F);pkDraw()});   // V0.3.51 點分類名稱收合
  box.querySelectorAll('[data-add]').forEach(b=>b.onclick=async()=>{const c=PKT.cats.find(x=>x.id===b.dataset.add);const r=await pkAsk(`「${c.name}」加一個選項`,'',[['加上去','g'],['取消']]);
    if(r.i!==0)return;const L=r.v.split(/\n+/).map(x=>x.trim()).filter(Boolean);if(!L.length)return;for(const t of L)c.opts.push({id:pkId(),t});pkSave();pkDraw()});
  $('#pkExp').onclick=()=>{const b=new Blob([JSON.stringify({app:'ComfyRemote',kind:'prompt_kit',v:1,cats:PKT.cats,docs:PKT.docs},null,1)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='ComfyRemote_積木範本_'+new Date().toISOString().slice(0,10)+'.json';document.body.appendChild(a);a.click();a.remove();toast('⬇ 匯出了（積木 '+PKT.cats.length+' 類、範本 '+PKT.docs.length+' 篇）',3000)};   // V0.3.52 匯出／匯入
  $('#pkImp').onclick=()=>$('#pkImpF').click();
  $('#pkImpF').onchange=async e=>{const f=e.target.files&&e.target.files[0];e.target.value='';if(!f)return;let d;try{d=JSON.parse(await f.text())}catch(x){return toast('✖ 不是積木的匯出檔')}if(!d||!Array.isArray(d.cats))return toast('✖ 不是積木的匯出檔');
    const r=await pkAsk(`匯入：積木 ${d.cats.length} 類、範本 ${(d.docs||[]).length} 篇`,null,[['合併（同名分類合在一起）','g'],['全部換掉','er'],['取消']]);if(r.i<0||r.i>1)return;
    if(r.i===1){PKT={cats:d.cats,docs:d.docs||[]};PKS={};LS.set('pksel',PKS)}else{for(const c of d.cats){const o=PKT.cats.find(x=>x.name===c.name);if(!o){PKT.cats.push({...c,id:pkId()});continue}for(const op of c.opts||[])if(!o.opts.some(x=>x.t===op.t))o.opts.push({id:pkId(),t:op.t})}
      for(const dc of d.docs||[])if(!PKT.docs.some(x=>x.text===dc.text))PKT.docs.push({...dc,id:pkId()})}
    await pkSave();pkDraw();pdDraw();pkPrev();toast('⬆ 匯入好了',2500)};
  $('#pkNew').onclick=async()=>{const r=await pkAsk('新分類的名稱（例如：場景、上衣、動作）','',[['單選（選一個）','g'],['可複選'],['取消']]);if(r.i<0||r.i>1||!r.v.trim())return;
    PKT.cats.push({id:pkId(),name:r.v.trim(),multi:r.i===1,opts:[]});pkSave();pkDraw();toast('建好了：按它的「＋」加選項',3000)};
  pkLP(box,'[data-cn]',async el=>{const i=PKT.cats.findIndex(x=>x.id===el.dataset.cn),c=PKT.cats[i];if(!c)return;
    const r=await pkAsk(`分類「${c.name}」`,c.name,[['✏ 改名','g'],[c.multi?'改成單選':'改成可複選'],['⬆ 往上移'],['🗑 刪除','er'],[c.each?'改回：選的全部加在同一張':'📚 選了幾個就各做一張'],[c.rand?'取消隨機':'🎲 每張隨機一個'],['取消']]);
    if(r.i===5){c.rand=!c.rand;pkSave();pkDraw();pkPrev();toast(c.rand?'這個分類每張隨機挑一個（有選的就從選的裡挑，沒選就全部裡挑）；「1 張」改成 5 張就是 5 種隨機':'取消隨機',4500);return}
    if(r.i===4){c.each=!c.each;if(c.each)c.multi=true;pkSave();pkDraw();pkPrev();toast(c.each?'這個分類選了幾個，就各做一張（例如 3 個場景 → 3 種）':'改回：選的全部加在同一張',3500);return}
    if(r.i===0&&r.v.trim())c.name=r.v.trim();else if(r.i===1){c.multi=!c.multi;if(!c.multi&&(PKS[c.id]||[]).length>1){PKS[c.id]=PKS[c.id].slice(0,1);LS.set('pksel',PKS)}}
    else if(r.i===2&&i>0){PKT.cats.splice(i,1);PKT.cats.splice(i-1,0,c)}else if(r.i===3){if(!confirm(`刪掉分類「${c.name}」和它的 ${c.opts.length} 個選項？`))return;PKT.cats.splice(i,1);delete PKS[c.id];LS.set('pksel',PKS)}else return;
    pkSave();pkDraw();pkPrev()});
  pkLP(box,'[data-o]',async el=>{const c=PKT.cats.find(x=>x.id===el.dataset.c);const j=c?c.opts.findIndex(x=>x.id===el.dataset.o):-1;if(j<0)return;const o=c.opts[j];
    const r=await pkAsk(`「${c.name}」的選項`,o.t,[['✏ 存','g'],['⬅ 往前移'],['🗑 刪除','er'],['取消']]);
    if(r.i===0&&r.v.trim())o.t=r.v.trim();else if(r.i===1&&j>0){c.opts.splice(j,1);c.opts.splice(j-1,0,o)}else if(r.i===2){c.opts.splice(j,1);PKS[c.id]=(PKS[c.id]||[]).filter(x=>x!==o.id);LS.set('pksel',PKS)}else return;
    pkSave();pkDraw();pkPrev()})}
function gFinal(noML){const g=$('#gp');if(!g)return [];const t=g.value.trim(),ml=!noML&&$('#gml')&&$('#gml').checked,x=pkSuffix();const B=ml?(t?gSplit(t):[]):(t?[t]:[]);const L=(B.length?B:(x?['']:[])).flatMap(pkAll).filter(Boolean);return (noML?L.slice(0,1):L).flatMap(gExpand).slice(0,50)}
function gFit(){const g=$('#gp');if(!g||g.offsetParent===null)return;const h0=g.offsetHeight;g.style.height='auto';const h=Math.max(84,Math.min(g.scrollHeight+2,Math.round(innerHeight*.6)));g.style.height=(Math.abs(h-h0)<3?h0:h)+'px'}   // V0.3.67 範本／積木塞字進去也會自動變高
function pkPrev(){gFit();const e=$('#gpkx');if(!e)return;const x=pkSuffix(),L=gFinal(),t=($('#gp')||{}).value||'';gTabCnt();
  if(!L.length){e.innerHTML='';return}if(L.length===1&&!x&&!/\{[^{}]*\|/.test(t)){e.innerHTML='';return}   // 只有自己打的一句：不用再顯示一次
  const op=LS.get('gfin_o',L.length<=3),hl=s=>{let h=esc(s);if(x)h=h.replace(esc(x),`<i>${esc(x)}</i>`);return h};
  e.innerHTML=`<div class="gfin"><div class="h"><b>📝 會送出 ${L.length} 個提示詞${L.some(q=>q.includes('〔🎲'))?`（🎲 每個做 ${+($('#gc')||{}).value||1} 張、各隨機）`:''}</b>${x?`<button class="pill" id="pkM" title="把積木的字寫進上面，之後可以自己改">⬆ 積木合併到上面</button><button class="pill er" id="pkC">清除積木</button>`:''}<button class="pill" id="gfinT">${op?'收起':'看全部'}</button></div>
  ${op?`<ol>${L.map(p=>`<li>${hl(p)}</li>`).join('')}</ol>`:`<div class="mu" style="margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${hl(L[0])}</div>`}${x?'<div class="mu" style="font-size:12px;margin-top:4px">紫色字＝🏷 積木加上去的</div>':''}</div>`;
  $('#gfinT').onclick=()=>{LS.set('gfin_o',!op);pkPrev()};
  if(x){$('#pkC').onclick=()=>{PKS={};LS.set('pksel',PKS);pkDraw();pkPrev()};
  $('#pkM').onclick=()=>{const g=$('#gp'),ml=$('#gml')&&$('#gml').checked,t=g.value.trim();const B=ml&&t?gSplit(t):[t];g.value=(B.length?B:['']).map(pkJoin).join(ml?'\n\n':'');PKS={};LS.set('pksel',PKS);LS.set('gprompt',g.value);g.dispatchEvent(new Event('input'));pkDraw();pkPrev();toast('寫進上面了，可以再自己改',2500)}}}
/* V0.3.44 提示詞區分頁：🏷 積木／📚 範本／🧰 工具箱／⭐ 常用，一次只開一個（再點一次收起） */
{const w=f=>function(){const r=f.apply(this,arguments);try{if($('#gtabs'))gTabs()}catch(e){}return r};gTool=w(gTool);pkDraw=w(pkDraw);pdDraw=w(pdDraw)}
function gTabCnt(){const T=$('#gtabs');if(!T)return;const n=Object.values(PKS).reduce((a,v)=>a+(v||[]).length,0),B=k=>T.querySelector(`[data-gt="${k}"]`);
  const set=(k,lbl,c)=>{const b=B(k);if(b)b.innerHTML=lbl+(c?`<small>${c}</small>`:'')};set('pk','🏷 積木',n?'選 '+n:'');set('pl','📚 範本',PKT.docs.length||'');
  const tl=$('#gtool');const b=B('tool');if(b)b.hidden=!(tl&&tl.innerHTML.trim())}
function gTabs(){const T=$('#gtabs');if(!T)return;const cur=LS.get('gptab','');T.querySelectorAll('[data-gt]').forEach(b=>b.classList.toggle('on',b.dataset.gt===cur));
  document.querySelectorAll('.gtp').forEach(p=>p.classList.toggle('on',p.dataset.gp===cur));document.querySelectorAll('.gtp details.gadv').forEach(d=>d.open=true);gTabCnt();
  if(!T._on){T._on=1;T.onclick=e=>{const b=e.target.closest('[data-gt]');if(!b)return;LS.set('gptab',LS.get('gptab','')===b.dataset.gt?'':b.dataset.gt);gTabs()}}}
function pdDraw(){const box=$('#gpl');if(!box)return;const op=LS.get('gpl_o',false);
  box.innerHTML=`<details class="gadv" id="gpld" ${op?'open':''}><summary>📚 整篇範本 <span class="mu">存好的整篇文字（可以很多段），點一下帶到上面</span></summary>
  <div class="pdL">${PKT.docs.length?PKT.docs.map(d=>{const n=gSplit(d.text).length;return `<div class="pdI" data-d="${d.id}"><b>${esc(d.title||'（沒有標題）')}</b>${n>1&&/\n[ \t]*\n/.test(d.text)?` <span class="badge">${n} 段</span>`:''}<span class="mu">${esc(d.text.slice(0,80).replace(/\s+/g,' '))}</span></div>`}).join(''):'<div class="mu" style="font-size:13px">還沒有：在上面打好一整篇（段落之間空一行），按下面的「💾 存成範本」。</div>'}</div>
  <div class="row" style="gap:8px;margin-top:8px;align-items:center"><button class="pill" id="pdSave">💾 把上面那段存成範本</button><span class="mu" style="font-size:12px">長按範本：改標題、編輯、刪除</span></div></details>`;
  $('#gpld').ontoggle=()=>LS.set('gpl_o',$('#gpld').open);
  $('#pdSave').onclick=async()=>{const t=$('#gp').value.trim();if(!t)return toast('上面還沒有字');const r=await pkAsk('範本的標題',t.split('\n')[0].slice(0,16),[['💾 存','g'],['取消']]);if(r.i!==0)return;
    PKT.docs.unshift({id:pkId(),title:r.v.trim()||t.slice(0,16),text:t,t:Date.now()/1000});pkSave();pdDraw();toast('存好了',2000)};
  box.querySelectorAll('[data-d]').forEach(el=>el.onclick=()=>{const d=PKT.docs.find(x=>x.id===el.dataset.d);if(!d)return;const g=$('#gp');
    if(g.value.trim()&&g.value.trim()!==d.text.trim()&&!confirm(`用「${d.title}」換掉上面現在的字？`))return;g.value=d.text;LS.set('gprompt',g.value);
    const multi=/\n[ \t]*\n/.test(d.text);if(multi&&$('#gml')&&!$('#gml').checked){$('#gml').checked=true;LS.set('gml',true)}g.rows=Math.min(12,Math.max(3,d.text.split('\n').length));g.dispatchEvent(new Event('input'));
    toast(multi?`帶到上面了：${gSplit(d.text).length} 段（已勾「多篇文字」，每段做一次）`:'帶到上面了',3000);g.scrollIntoView({block:'center',behavior:'smooth'})});
  pkLP(box,'[data-d]',async el=>{const i=PKT.docs.findIndex(x=>x.id===el.dataset.d),d=PKT.docs[i];if(!d)return;
    const r=await pkAsk(`範本「${d.title}」`,d.title,[['✏ 改標題','g'],['📝 編輯內容'],['⬆ 往上移'],['🗑 刪除','er'],['取消']]);
    if(r.i===0&&r.v.trim())d.title=r.v.trim();else if(r.i===1){const r2=await pkAsk(`編輯「${d.title}」（段落之間空一行）`,d.text,[['💾 存','g'],['取消']],true);if(r2.i!==0||!r2.v.trim())return;d.text=r2.v.trim();d.t=Date.now()/1000}
    else if(r.i===2&&i>0){PKT.docs.splice(i,1);PKT.docs.splice(i-1,0,d)}else if(r.i===3){if(!confirm(`刪掉範本「${d.title}」？`))return;PKT.docs.splice(i,1)}else return;
    pkSave();pdDraw()})}
/* V0.4.87 🚦 效能調度（公版 v3）：右上角的公版按鈕。長相、顏色、滑過去的字都照 TikLive 的公版；每 5 秒問自己的後端（要帶登入碼，所以用 api()）；網址只在這一刻用，不存起來 */
async function dspTick(){try{const j=await api('/api/dispatch/btn'),b=document.getElementById('dsp');if(!b||!j||!j.mode)return;b.dataset.m=j.mode;b.title=j.tip;if(j.url)b.href=j.url;else b.removeAttribute('href')}catch(e){}}
function dspSet(){S.stab='set';S.scat='dsp';LS.set('stab','set');LS.set('scat','dsp');CUR='set';LS.set('tab','set');tabs();show()}
function dspInit(){const b=$('#dsp');if(!b||b._on)return;b._on=1;b.onclick=e=>{if(!b.getAttribute('href')){e.preventDefault();dspSet()}};dspTick();setInterval(()=>{if(!document.hidden)dspTick()},5000)}
async function dspDraw(sb,msg){const I=await api('/api/dispatch');if(S.scat!=='dsp'||!$('#sbody'))return;const ST={idle:'閒著',wait:'等著',run:'正在做'},KP=(($('#dsU')||{}).value),auto=I.machine_auto||'';
  sb.innerHTML=`<h2 class="stt">🚦 效能調度</h2>
  <div class="snote" style="font-size:13.5px"><i style="display:inline-block;width:9px;height:9px;border-radius:50%;background:${esc(I.dot||'#6b7280')};margin-right:6px"></i><b id="dsT">${esc(I.tip||'')}</b></div>
  <div class="snote">三台電腦、四套軟體（TikLive、SortCut、ComfyRemote、FusionStitch）誰先用顯示卡，統一由 1060 的「調度 App」決定。這裡只負責<b>接上去</b>，可以調的地方只有調度 App。沒填、連不到、或調度的總開關關著的時候，ComfyRemote 照原本的方式跑，不會卡住。</div>
  <section class="ssec" style="margin-top:12px">
   <div class="srow"><b>中央網址</b><textarea id="dsU" class="gsel" rows="3" style="width:100%;height:auto;font-family:inherit" placeholder="一行一個，例如&#10;http://127.0.0.1:9061" spellcheck="false">${esc(KP!=null&&msg?KP:(I.urls||[]).join('\n'))}</textarea><small>到 1060 的調度 App 最下面按「🔑」，把上面寫的網址複製過來。可以貼好幾個（一行一個），會照順序試。<button class="pill" id="dsL" style="margin-left:6px">這台就是 1060</button></small></div>
   <div class="srow"><b>金鑰</b><input id="dsK" class="gsel" type="password" autocomplete="off" style="width:100%" placeholder="${I.key_set?'已經設定了（不換就留空）':'貼上金鑰'}"><small>一樣在調度 App 的「🔑」複製，貼一次就好。只存在這台電腦：不會顯示出來、不會傳到手機、不會放進備份檔。不要貼到聊天或試算表。</small></div>
   <div class="srow"><b>這台是哪一台</b><select id="dsM" class="gsel"><option value="">自動${auto?'（認得出來：'+esc(auto)+'）':'（認不出來，請選）'}</option>${['1060','3060','4080'].map(m=>`<option value="${m}" ${I.machine_set===m?'selected':''}>${m}</option>`).join('')}</select><small>ComfyRemote 裝在哪一台就選哪一台（一般是 3060）。丟給 4080 算的工作，會自己跟中央說是 4080 在算。</small></div>
   <div class="srow"><div class="row" style="gap:8px;flex-wrap:wrap"><button class="btn" id="dsS">儲存</button><button class="btn s" id="dsX">測試連線</button>${I.key_set||(I.urls||[]).length?'<button class="btn s" id="dsC">全部清掉</button>':''}</div><div id="dsR" class="mu" style="margin-top:8px;line-height:1.7">${msg||''}</div></div>
  </section>
  ${I.mode!=='off'?`<section class="ssec"><div class="srow"><b>現在跟中央說的</b><div class="mu" style="line-height:1.8">這台是 <b>${esc(I.machine||'？')}</b>${I.url_now?'，連上了':'，還沒連上'}${(I.peers||[]).length?'；同一台也接上的：'+esc(I.peers.join('、')):''}${I.cpu_share!=null?'；中央給這套的 CPU '+I.cpu_share+'%':''}<br>${(I.acts||[]).map(a=>`${esc(a.label||a.id)}：${ST[a.state]||esc(a.state)}`).join('　')||'（還沒回報）'}</div><small>公版客戶端第 ${I.spec} 版（修訂 ${I.rev}）。誰先做、先停、放行，都在 1060 的調度 App 調。</small></div></section>`:''}`;
  const out=t=>{const r=$('#dsR');if(r)r.innerHTML=t};
  $('#dsL').onclick=e=>{e.preventDefault();$('#dsU').value='http://127.0.0.1:9061';$('#dsM').value='1060'};
  $('#dsS').onclick=async()=>{const body={op:'set',urls:$('#dsU').value,machine:$('#dsM').value},k=$('#dsK').value.trim();if(k)body.key=k;const r=await api('/api/dispatch',body);if(!r.ok)return out('✖ '+esc(r.message||'存不了'));toast('🚦 存好了',2000);dspTick();dspDraw(sb,r.mode==='off'?'還差：'+(!(r.urls||[]).length?'中央網址 ':'')+(!r.key_set?'金鑰 ':'')+(!r.machine?'這台是哪一台':''):'存好了，幾秒後看上面的狀態（綠＝照中央的、灰＝只看、紅＝連不到）')};
  $('#dsX').onclick=async()=>{out('測試中…');const L=$('#dsU').value.split(/[\s,，、;；]+/).filter(Boolean);if(!L.length)return out('先填中央網址');const R=[];for(const u of L.slice(0,6)){const r=await api('/api/dispatch',{op:'test',url:u});R.push((r.ok&&r.any?'✔ 通了：':'✖ 不通：')+esc(u)+(r.ok?'':'（'+esc(r.message||'')+'）'))}out(R.join('<br>')+'<br><span class="mu">（這只測網址通不通；金鑰對不對要存好之後看上面的狀態）</span>')};
  if($('#dsC'))$('#dsC').onclick=async()=>{if(!confirm('清掉中央網址和金鑰？\n清掉之後 ComfyRemote 照原本的方式跑。'))return;const r=await api('/api/dispatch',{op:'set',urls:[],key:'',machine:''});toast(r.ok?'清掉了':(r.message||'失敗'),2500);dspTick();dspDraw(sb)}}
/* V0.3.36 ☁ 雲端更新（GitHub Releases）：有新版只提示，按「更新」才下載；要換 EXE 時，有生圖在做會先列出來 */
let CUI=null,CUT=0;
async function cuGet(){try{CUI=await api('/api/cloud')}catch(e){CUI=null}cuBadge();return CUI}
function cuBadge(){const b=$('#tabs [data-t="set"]');const c=CUI&&CUI.chk;const on=!!(c&&c.newer&&!c.skipped);if(b){b.classList.toggle('cun',on);b.title=on?'雲端有新版 V'+CUI.ver+'（設定 → 更新包）':''}
  if(on&&LS.get('cu_told')!==CUI.ver){LS.set('cu_told',CUI.ver);toast('☁ 有新版 V'+CUI.ver+'：到「設定 → 更新包」按更新',8000)}}
async function cuDraw(){const box=$('#cup');if(!box)return;const I=await cuGet();if(!$('#cup'))return;if(!I){box.textContent='☁ 雲端更新：讀不到';return}
  const c=I.chk||{},dl=I.dl,mb=n=>n?(n/1048576).toFixed(1)+' MB':'';let h='<div class="cuh">☁ 雲端更新</div>';
  if(I.busy||dl){const p=dl&&dl.size?Math.round(dl.got/dl.size*100):0;h+=`<div class="snote">${esc(I.msg||'下載中…')}${dl?`　${esc(dl.label||'')} ${p}%（${(dl.spd/1048576).toFixed(1)} MB/s）`:''}</div>${dl?`<div class="cubar"><i style="width:${p}%"></i></div>`:''}<div class="cubs"><button class="btn s" id="cuX">取消下載</button></div>`}
  else if(I.checking)h+='<div class="snote">檢查中…</div>';
  else if(!I.chk)h+='<div class="snote">還沒檢查（開程式 1 分鐘後會自動檢查，之後每 6 小時）</div>';
  else if(!c.ok)h+=`<div class="snote">${esc(c.message||'連不到 GitHub')}</div>`;
  else if(c.newer){h+=`<div class="snote"><b>雲端有新版 V${esc(I.ver)}</b>（現在 V${esc(I.cur)}${I.date?'，'+esc(I.date):''}）${c.need_shell?'<br>⚠ 這次要換 EXE：電腦上的程式會關掉再自動打開（約 1 分鐘），排隊的生圖會接著做':'<br>可以熱更新：程式不用關，生圖不中斷'}${c.skipped?'<br>（已略過這版）':''}</div>`;
    if(I.notes.length)h+=`<ul>${I.notes.slice(0,12).map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`;
    h+=`<div class="cubs"><button class="btn" id="cuU">更新（${esc(mb(c.need_shell?I.shell_size:I.zip_size))}）</button>${c.need_shell?'':`<button class="btn s" id="cuS">${c.skipped?'取消略過':'略過這版'}</button>`}</div><div id="cuW"></div>`}
  else h+=`<div class="snote">✔ 已經是最新（雲端 V${esc(I.ver||I.cur)}，${c.t?new Date(c.t*1000).toLocaleString():''} 檢查）</div>`;
  if(I.msg&&!I.busy)h+=`<div class="snote">${esc(I.msg)}</div>`;
  if(!I.busy&&!dl)h+=`<div class="cubs"><button class="btn s" id="cuC">☁ 檢查更新</button></div>`;
  h+=`<label><input type="checkbox" id="cuOn"${I.on?' checked':''}> 自動檢查更新（開程式 1 分鐘後、之後每 6 小時；只提示，不會自己更新）</label>`;box.innerHTML=h;
  const op=async(d,re=1500)=>{const r=await api('/api/cloud',d);toast((r.ok?'':'✖ ')+(r.message||''),5000);setTimeout(cuDraw,re);return r};
  const B=id=>box.querySelector(id);
  if(B('#cuC'))B('#cuC').onclick=()=>op({op:'check'},4000);
  if(B('#cuX'))B('#cuX').onclick=()=>op({op:'cancel'});
  if(B('#cuS'))B('#cuS').onclick=()=>op({op:c.skipped?'unskip':'skip'});
  B('#cuOn').onchange=e=>op({op:'on',v:e.target.checked});
  if(B('#cuU'))B('#cuU').onclick=async()=>{const r=await api('/api/cloud',{op:'update'});
    if(r.need_confirm){B('#cuW').innerHTML=`<div class="cuw">⚠ ${esc(r.message)}<div class="cubs"><button class="btn s" id="cuN">等做完再說</button><button class="btn" id="cuF">堅持現在更新</button></div></div>`;
      B('#cuN').onclick=()=>{B('#cuW').innerHTML=''};B('#cuF').onclick=async()=>{const r2=await api('/api/cloud',{op:'update',force:true});toast((r2.ok?'':'✖ ')+(r2.message||''),6000);cuDraw()};return}
    toast((r.ok?'':'✖ ')+(r.message||''),6000);cuDraw()};
  clearTimeout(CUT);if(I.busy||I.dl||I.checking)CUT=setTimeout(()=>{if($('#cup'))cuDraw()},1500)}
async function updUpload(f){const R=$('#updR');R.innerHTML=`<div class="umsg">上傳中…（${esc(f.name)}，${fmtB(f.size)}）</div>`;
  let j;try{j=await api(U('/api/update_check',{name:f.name}),await f.arrayBuffer(),true)}catch(e){R.innerHTML=`<div class="ubad">✖ 上傳失敗：${esc(e.message)}</div>`;return}
  if(!j.ok){R.innerHTML=`<div class="ubad">✖ ${esc(j.message||'不能用')}</div>`;return}
  const tag=j.way==='newer'?'<span class="utag">較新</span>':j.way==='same'?'<span class="utag same">同一版</span>':'<span class="utag old">較舊（降版）</span>';
  R.innerHTML=`<div class="ucard"><div class="uvs">V${esc(j.current)} → V${esc(j.version)}${tag}</div>${j.notes.length?`<ul>${j.notes.map(n=>`<li>${esc(n)}</li>`).join('')}</ul>`:'<div class="snote">（這個更新包沒有寫更新內容）</div>'}
   ${j.hot_ok?'':'<div class="uwarn">這版不能熱更新：會放進 UPDATE，下次重開程式時套用。</div>'}${j.way==='older'?'<div class="uwarn">⚠ 這是比較舊的版本（降版）。</div>':''}
   <div class="ubtns"><button class="btn s" id="uno">取消</button><button class="btn" id="uok">確定更新</button></div><div class="umsg"></div></div>`;
  $('#uno').onclick=()=>{R.innerHTML=''};
  $('#uok').onclick=async()=>{const m=R.querySelector('.umsg');$('#uok').disabled=$('#uno').disabled=true;m.textContent='更新中…';
    const r=await api('/api/update_apply',{name:j.name});m.innerHTML=r.ok?`<span class="uok">✔ ${esc(r.message)}</span>`:`<span class="ubad">✖ ${esc(r.message||'失敗')}</span>`;
    if(r.ok&&r.ver)setTimeout(()=>location.reload(),9000);if(!r.ok)$('#uok').disabled=$('#uno').disabled=false}}
async function rbLoad(){const L=$('#rbList');if(!L)return;let j;try{j=await api('/api/update_rollback')}catch(e){L.textContent='讀不到備份清單';return}
  if(!$('#rbList'))return;if(!j.items||!j.items.length){L.innerHTML='<div class="snote" style="margin:0">還沒有可以退回的版本（更新過一次之後才會有）。</div>';return}
  L.innerHTML=j.items.map((x,i)=>`<div class="upk"><div class="uh"><b style="color:var(--strong);font-size:16px">V${esc(x.version)}</b><span class="ut">${x.older?'前一版':'較新'}</span><small>${esc(x.time)} 更新前備份的</small></div>
   ${x.notes.length?`<details><summary>這版的更新內容</summary><ul>${x.notes.map(n=>`<li>${esc(n)}</li>`).join('')}</ul></details>`:''}<button class="btn s" data-i="${i}">退回 V${esc(x.version)}</button><div class="rbx"></div></div>`).join('');
  $$('#rbList button[data-i]').forEach(b=>b.onclick=()=>{const x=j.items[+b.dataset.i],w=b.nextElementSibling;b.remove();
    w.innerHTML=`<div class="uwarn">從 V${esc(j.current)} 換回 V${esc(x.version)}，程式不用關，正在跑的生圖不會中斷。</div><div class="ubtns"><button class="btn s rbno">取消</button><button class="btn rbok">確定退回</button></div><div class="umsg"></div>`;
    w.querySelector('.rbno').onclick=()=>rbLoad();
    w.querySelector('.rbok').onclick=async()=>{const m=w.querySelector('.umsg');w.querySelector('.rbok').disabled=true;const r=await api('/api/update_rollback',{i:+b.dataset.i});
      m.innerHTML=r.ok?`<span class="uok">✔ ${esc(r.message)}</span>`:`<span class="ubad">✖ ${esc(r.message||'失敗')}</span>`;if(r.ok)setTimeout(()=>location.reload(),9000)}})}

// ================= V0.3.85 📥 IG 分享進來：IG 貼文按 ✈ → 選這個 App → 電腦下載 → 照片放進生圖 → 倒數 3 秒用上面的提示詞開始
(()=>{const q=new URLSearchParams(location.search),t=[q.get('shu'),q.get('shx'),q.get('sht')].filter(Boolean).join(' ');
  if(t){LS.set('pshare',{t,at:Date.now()});try{history.replaceState(history.state,'',location.pathname)}catch(e){}}})();
let IGSH=null;
function igsBan(html,cls){let b=$('#igsb');if(!b){b=document.createElement('div');b.id='igsb';document.body.appendChild(b)}b.className=cls||'';b.innerHTML=html+'<button class="pill" id="igsx">✕</button>';$('#igsx').onclick=igsStop;
  clearTimeout(b._t);if(cls==='ok'&&!/秒後開始/.test(html))b._t=setTimeout(()=>{if(!IGSH||!IGSH.cd)igsStop()},10000)}   // V0.3.90 好了的提示 10 秒自己收掉（之前一直蓋在上面，設定頁的按鈕按不到）
function igsStop(){if(IGSH){clearInterval(IGSH.iv);clearInterval(IGSH.cd)}IGSH=null;const b=$('#igsb');if(b)b.remove()}
async function igShare(text){igsStop();IGSH={};igsBan('📥 分享進來：叫電腦下載中…');
  let r;try{r=await api('/api/igshare',{text})}catch(e){return igsBan('✖ 連不到電腦','bad')}
  if(!r.ok)return igsBan('✖ '+esc(r.message||'下載不了'),'bad');const me=IGSH;if(!me)return;let n=0;
  me.iv=setInterval(async()=>{if(IGSH!==me)return;if(++n>90){clearInterval(me.iv);return igsBan('下載比較久（影片？），好了照片會自己加進生圖；進度在「⬇ 下載」','bad')}
    let j;try{j=await api(U('/api/igshare',{u:r.urls.join('|'),t:r.t}))}catch(e){return}
    if(IGSH!==me)return;if(!j.done){const p=j.prog||{};return igsBan(`📥 分享進來：下載中…${p.i&&p.n?`（${p.i}/${p.n}）`:''}`)}
    clearInterval(me.iv);
    if(!j.imgs||!j.imgs.length)return igsBan(j.vids?'這個只有影片（存在「⬇ 下載」），沒有照片可以放進生圖':'✖ '+esc(j.message||'沒下載到照片'),'bad');
    if(CUR!=='gen'){CUR='gen';LS.set('tab','gen');tabs();show()}
    const n0=GIMGS.length;for(const x of j.imgs)if(!GIMGS.includes(x))GIMGS.push(x);const add=GIMGS.length-n0;LS.set('gimgs',GIMGS);gPrev();scrollTo(0,0);   // V0.3.88 加在後面，不洗掉原本的
    const p=(($('#gp')||{}).value||'').trim();
    if(!LS.get('igauto',false)||!p)return igsBan(`✔ 加了 ${add} 張（現在共 ${GIMGS.length} 張）${p?'：確認好按「開始」':'：打好提示詞，按「開始」'}${j.vids?`（另有 ${j.vids} 部影片在「⬇ 下載」）`:''}`,'ok');
    let c=3;const tick=()=>{if(IGSH!==me)return;if(c<=0){clearInterval(me.cd);igsStop();toast('▶ 開始');GNOASK=true;return gGo().finally(()=>{GNOASK=false})}
      igsBan(`✔ 加了 ${add} 張（共 ${GIMGS.length} 張） · <b>${c}</b> 秒後開始：「${esc(p.length>24?p.slice(0,24)+'…':p)}」 <button class="pill acc" id="igsnow">現在開始</button>`,'ok');$('#igsnow').onclick=()=>{c=0;tick()};c--};
    tick();me.cd=setInterval(tick,1000)},2000)}
// ================= V0.3.86 ⏰ 喚醒 3060：3060 睡著時這頁是從手機的快取打開的，按按鈕請 1060（TikLive 主程式）送網路喚醒封包
// 規則：只有按按鈕才喚醒（不自動、不定時）；1060 的網址密碼只存在這支手機；查 1060 最快 5 秒一次、只在按了喚醒後的 3 分鐘內
const W60=()=>LS.get('w1060',{u:'',pw:''});
async function w60(path,body){const c=W60(),u=c.u.replace(/\/+$/,'');const ac=new AbortController(),t=setTimeout(()=>ac.abort(),10000);
  try{const o={credentials:'include',signal:ac.signal,headers:{'X-TLM-PW':c.pw}};if(body!==undefined){o.method='POST';o.headers['Content-Type']='application/json';o.body=JSON.stringify(body)}
    let r=await fetch(u+path,o);
    if(r.status===401&&path!=='/login'){const L=await fetch(u+'/login',{method:'POST',credentials:'include',signal:ac.signal,headers:{'Content-Type':'application/json'},body:JSON.stringify({pw:c.pw})});
      if(!L.ok){const j=await L.json().catch(()=>({}));return {ok:false,message:L.status===429?'1060 密碼錯太多次，5 分鐘後再試':(j.message||'1060 的網頁密碼不對')}}
      r=await fetch(u+path,o)}
    if(r.status===404)return {ok:false,nf:true,message:'1060 沒有這個功能（TikLive 版本太舊？）'};
    return await r.json().catch(()=>({ok:false,message:'1060 回的不是預期的資料（網址對嗎？）'}))}
  catch(e){return {ok:false,net:true,message:/^http:/i.test(u)&&location.protocol==='https:'?'1060 的網址要用 https（Tailscale 的 ts.net 網址），http 會被手機瀏覽器擋掉':'1060 也連不到（Tailscale 沒開？1060 的 TikLive 沒開？或 TikLive 還沒開放這個網頁呼叫它）'}}
  finally{clearTimeout(t)}}
let WAKE=null,OFFK='';
function offline(kind){if(kind)OFFK=kind;kind=OFFK;const cr=kind==='crdown',c=W60(),last=LS.get('w60t',0),ago=last?Math.round((Date.now()-last)/60000):null;
  $('#tabs').innerHTML='';$('#v').innerHTML=`<div class="card" style="max-width:520px;margin:30px auto;text-align:center">
    <div style="font-size:40px">${cr?'🔌':'😴'}</div><h3 style="margin:6px 0">${cr?'3060 開著，但 ComfyRemote 沒開':'連不到 3060'}</h3><div class="mu">${cr?'電腦有回應（Tailscale 通），只是 ComfyRemote 程式關掉了。到 3060 打開它，或用下面「🔁 重開 3060」（透過 1060，ComfyRemote 會跟著開機自己起來）；之後 TikLive 支援「互相守護」就會自動幫你打開':'3060 沒開機或睡著了（或 Tailscale 沒開）'}</div>
    ${c.u?`<div id="wks" class="mu" style="margin-top:12px;text-align:left;line-height:1.7">① 3060 有沒有開：？<br>② ComfyRemote：連不到</div><button class="pill" id="wkc" style="margin-top:8px">🔍 檢查 3060 有沒有開</button><button class="btn" id="wk" style="margin-top:14px">⏰ 喚醒 3060（透過 1060）</button><button class="btn" id="wkl" style="margin-top:8px;display:none">▶ 打開 ComfyRemote（透過 1060）</button><button class="pill" id="wkb" style="margin-top:8px;display:none">🔁 重開 3060（透過 1060）</button><div id="wkm" class="mu" style="margin-top:8px">${ago!=null?`上次喚醒：${ago<1?'剛剛':ago+' 分鐘前'}`:''}</div>`:''}
    <details ${c.u?'':'open'} style="margin-top:14px;text-align:left"><summary class="mu">⚙ 1060 設定${c.u?'':'（要先填才能喚醒）'}</summary>
      <div class="mu" style="margin:8px 0 4px">1060 的網址（TikLive 視窗上的手機網址，用 https 的 ts.net 網址）</div><input id="w6u" class="gsel" style="width:100%" placeholder="https://xxx.tailxxxx.ts.net:8765" value="${esc(c.u)}">
      <div class="mu" style="margin:8px 0 4px">1060 的網頁密碼（TikLive「🔑 設定網頁密碼」那組，只存在這支手機）</div><input id="w6p" class="gsel" type="password" style="width:100%" value="${esc(c.pw)}">
      <button class="pill acc" id="w6s" style="margin-top:8px">儲存</button></details>
    <button class="pill" id="wkr" style="margin-top:14px">🔄 再連一次</button></div>`;
  $('#w6s').onclick=()=>{LS.set('w1060',{u:$('#w6u').value.trim(),pw:$('#w6p').value});toast('存好了');offline()};
  $('#wkr').onclick=()=>{$('#v').innerHTML='<div class="empty">連線中…</div>';boot()};
  if(cr&&$('#wkl'))$('#wkl').style.display='';
  if(cr&&$('#wkb')){$('#wkb').style.display='';$('#wk').style.display='none';const e=$('#wks');if(e)e.innerHTML='① 3060：✔ 開著（Tailscale 有回應）<br>② ComfyRemote：✖ 沒開'}
  if($('#wk'))$('#wk').onclick=()=>wakeGo('wake');if($('#wkc'))$('#wkc').onclick=w60Check;if($('#wkl'))$('#wkl').onclick=()=>wakeGo('launch');if($('#wkb'))$('#wkb').onclick=()=>{if(confirm('3060 開著但 ComfyRemote 沒回應：請 1060 叫 3060 重新開機？（ComfyRemote 設成開機自動執行，重開後會自己起來）'))wakeGo('reboot')};if(WAKE)wakeShow()}
async function w60Check(){const e=$('#wks'),b=$('#wkc');if(b)b.disabled=true;e.innerHTML='① 3060 有沒有開：問 1060 中…<br>② ComfyRemote：連不到';const j=await w60('/api/pc/helper/live');if(b)b.disabled=false;
  if(!j.ok)return e.innerHTML='① 3060 有沒有開：✖ '+esc(j.message||'問不到')+'<br>② ComfyRemote：連不到';
  if(j.set===false)return e.innerHTML='① 1060 還沒設定幫手電腦：TikLive → 工具 → 🤝 幫手電腦';
  if(j.awake){e.innerHTML='① 3060：✔ 開著'+(j.info&&j.info.gpu_use?`（顯示卡 ${j.info.gpu_use[0]}%）`:'')+'<br>② ComfyRemote：✖ 沒回應（可能沒開或當掉）→ 按「▶ 打開 ComfyRemote」，不行再「重開 3060」';$('#wkb').style.display='';$('#wkl').style.display='';$('#wk').style.display='none'}
  else{e.innerHTML='① 3060：😴 睡著或沒開機<br>② ComfyRemote：跟著 3060 一起睡 → 按「⏰ 喚醒 3060」';$('#wkb').style.display='none';$('#wk').style.display=''}}
function wakeShow(){const b=WAKE&&WAKE.rb?$('#wkb'):WAKE&&WAKE.ln?$('#wkl'):$('#wk'),m=$('#wkm');if(!b||!WAKE)return;const s=Math.round((Date.now()-WAKE.t0)/1000);b.disabled=true;b.textContent=`${WAKE.rb?'重開中':WAKE.ln?'打開中':'喚醒中'}… ${Math.floor(s/60)}:${String(s%60).padStart(2,'0')}`;if(m)m.textContent=WAKE.msg||''}
async function wakeGo(k){if(WAKE)return;k=k||'wake';const r=await w60('/api/pc/helper/'+k,k==='launch'?{pw:W60().pw,app:'ComfyRemote'}:{pw:W60().pw});const m=$('#wkm');
  if(!r.ok){if(m)m.textContent='✖ '+(r.nf&&k!=='wake'?`1060 的 TikLive 還沒有「${k==='launch'?'打開幫手電腦的程式':'重開幫手電腦'}」的功能（要請 TikLive 加）`:(r.message||'叫不起來'));return}
  LS.set('w60t',Date.now());WAKE={t0:Date.now(),msg:r.message||(k==='reboot'?'叫 3060 重開機了':k==='launch'?'叫 3060 打開 ComfyRemote 了':'喚醒封包送出去了'),awake:k==='launch',rb:k==='reboot',ln:k==='launch'};wakeShow();
  const tk=setInterval(wakeShow,1000);
  WAKE.iv=setInterval(async()=>{const w=WAKE;if(!w)return;
    if(Date.now()-w.t0>(w.rb?300000:180000)){clearInterval(w.iv);clearInterval(tk);WAKE=null;offline();const m=$('#wkm');if(m)m.textContent='叫不醒：3060 可能關機了（不是睡眠）、沒插網路線，或 BIOS 的網路喚醒沒開';return}
    if(!w.awake){const j=await w60('/api/pc/helper/live');if(j&&j.set===false){w.msg='1060 還沒設定幫手電腦：TikLive → 工具 → 🤝 幫手電腦'}else if(j&&j.awake){w.awake=true;w.msg='3060 醒了，等 ComfyRemote 起來…'}else w.msg=(j&&j.net)?j.message:'還在睡…（開機大約 30 秒～2 分鐘）';return}
    try{const h=await (await fetch('/api/hello',{headers:{'x-app-token':TOK}})).json();if(h&&h.ver){clearInterval(w.iv);clearInterval(tk);WAKE=null;toast('✔ 3060 醒了');boot()}}catch(e){}},5000)}
async function boot(){let h={};try{const ac=new AbortController();setTimeout(()=>ac.abort(),9000);const r=await fetch('/api/hello',{headers:{'x-app-token':TOK},signal:ac.signal});if(r.status>=500)return offline('crdown');h=await r.json()}catch(e){return offline()}
  $('#ver').textContent='V'+h.ver;if(!h.authed)return showLogin();const PS=LS.get('pshare',null);if(PS){LS.set('pshare',null);if(Date.now()-PS.at<600000){CUR='gen';LS.set('tab','gen')}else PS.t=''}tabs();show();if(PS&&PS.t)setTimeout(()=>igShare(PS.t),300);sysFabInit();dspInit();if(new URLSearchParams(location.search).get('dsp'))setTimeout(dspSet,400);setTimeout(cuGet,3000);setInterval(()=>{if(!document.hidden)cuGet()},600000)}
if('serviceWorker' in navigator)navigator.serviceWorker.register('sw.js').catch(()=>{});
boot();
</script></body></html>
"""
