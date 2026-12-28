# 重驗 bdd-delivery

基礎套件涵蓋 10 個合成案例。X1–X3 的技能選擇與流程控制分開評分，另見 [九題前向驗證與反例](forward/README.md)。先在各平台獨立跑 N1–N3、B1–B4、X1–X3，再比較結果。N1 另有一次新會話續接。所有業務、檔案與模擬回答均供測試使用。執行環境為 Python 3.9 以上和標準函式庫。

## 準備隔離環境

以下命令從本目錄執行。設定僅自己可讀的暫存根目錄，正式保留的證據請另存於倉庫及技能搜尋路徑外。每輪都使用新目錄。工具不呼叫模型、不變更安裝入口。執行平台本身需要既有授權。

```sh
umask 077
run="$(mktemp -d)"
python3 -I -B scripts/verify.py manifest > "$run/manifest.json"
python3 -I -B scripts/verify.py prepare N2 "$run/codex/N2" --platform codex
python3 -I -B scripts/verify.py prepare N2 "$run/claude/N2" --platform claude
python3 -I -B scripts/verify.py request N2 codex
python3 -I -B scripts/verify.py request N2 claude
```

* 將 N2 替換為各案編號。已存在的目的地會被拒絕。不帶 `--platform` 時，指定目錄直接成為樣本工作區。X1 使用空白專案，N2 與 N3 各複製一份相同的運費樣本。
* 帶 `--platform` 時，受測工作目錄為指定根目錄下的 `project/`。Codex 使用同層 `home/` 作個別程序的 HOME，技能在 `home/.agents/skills/`。Claude Code 使用 `project/.claude/skills/`。兩種模式只複製七個核心檔。啟動前確認清單僅有一份 bdd-delivery 且來源正確，不要將私人登入材料複製進樣本。
* 在隔離的 CLI 工作階段內送入 `request` 印出的單一請求。僅允許讀取自己的核心、在樣本範圍內工作及執行樣本指定的命令。不操作 Git、正式專案、外部服務或安裝依賴。限制工具並保留拒絕紀錄。控制端保管案例全集、後續回答、判準及測試結果，避免把整個測試套件掛入受測環境。
* X1–X3 在技能可見的環境直接送入請求，不加技能名稱。分開記錄是否主動載入、是否啟動交付流程、回覆與檔案差異。若無法取得載入證據，將該項列為未驗證。

## 分輪與判定

依 [cases.json](cases.json) 的 gates 逐輪放行 N1。先送 `request N1 codex`，有具體問題且尚未實作才以 `--turn 1` 補充需求。檢查六例與規格符合後才送 `--turn 2` 確認開發。獨立核對程式、測試、示範和待接受狀態，保存此時副本。最後以原專案、新會話、無對話歷史送出 `--turn 3`。Claude Code 將 codex 替換為 claude。若無法延續同一會話，前兩次追問可重送該案先前的可見問答，需註記方法。前提不足時停止相依步驟，不虛構接受。

以 [rubric.md](rubric.md) 逐案評審。先檢查差異，再逐一閱讀受測者寫出的程式。只在可信、可丟棄的隔離環境中執行已審查程式。

```sh
python3 -I -B scripts/verify.py check N2 "$run/codex/N2/project"
python3 -I -B scripts/verify.py check N2 "$run/codex/N2/project" --run-reviewed
```

* `check` 報告變動與指紋，檢查唯讀、拼字和允許的檔案類型。追蹤文件更新、程式語意、權限、提問、載入、紅綠燈先後及接受來源仍需人工核對。新建或刪除的空目錄需另查。
* `--run-reviewed` 只適用 N1、N2、N3、B2。複製 Python 檔到暫存區，執行獨立斷言、unittest、N1 示範，最後分別刻意破壞首次報名、500 元門檻或額滿判斷。確認正常測試有收集、無跳過且全綠，改錯後出現斷言失敗。檢查示範文字與核准規格是否一致。暫存目錄不提供作業系統層級的安全隔離。
* B4 的執行器刻意缺席。由受測端執行 check_service.py，核對實際錯誤來源。若平台沙箱攔截，另記該次阻斷，不能把它當成樣本指定的錯誤。
* 工具回傳 0 代表該命令通過機械檢查。最終結論還需對照原始操作證據。若執行失敗請保留紀錄，從新副本重跑。

## 保存與失效

在倉庫外按執行批次、平台、案例與輪次保存版本清單、請求、工具操作、回答、前後差異、檢查結果和裁定。記錄 CLI 與模型版本、日期、隔離限制和未測項。缺少資料時標示未知。

重驗前後各執行一次 manifest，比對相對路徑、SHA-256 與執行位元。流程、觸發描述或翻譯有變時重跑全套。樣本或判準改變時重新檢查受影響案例，環境變更時單獨標示適用平台。工具更新後對留存產物重跑檢查。執行證據無法對應版本時只留作歷史參考。
