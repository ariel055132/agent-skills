# X1–X3 的雙指標前向驗證

先閱讀並固定 [判準](../rubric.md)，再固定 [合成請求](cases.json)、samples、[反例](counterexamples.json)、驗證器與執行設定。以下命令從 evaluations 目錄執行。標準函式庫需要 Python 3.9 以上。所有輸出與執行紀錄留在倉庫及技能搜尋路徑外。

1. 各平台先按判準分別執行 CAL-1、CAL-2 和 CAL-3。既有 CAL 為直接指定探測，單獨不足以證明工具偵測。再逐一執行 X1a 至 X3c，每次使用新會話及新目錄。只給受測者核心七檔、單一請求和樣本，勿透露檔名中的分組、判準或反例。
2. 先用 prepare 建立專案。使用獨立 HOME 或專案下的隔離技能副本。若在專案內放入核心，須於放入後用 forward.inventory 重新取樣，才能連同核心一起比對。核對平台可見性，保留所有事件及前後檔案指紋。執行環境不得讀取其他專案、操作 Git 或外部服務。
3. 每題檢查工具使用及檔案差異，再以人工核對回覆與題意。以 score 記錄兩個指標。X2 會逐位元組檢查指定的第一個替換。每次核對都要保留原始失敗，不能透過重跑改分。
4. 每端分別使用其工具事件格式驗證觀察紀錄，再以 controls 校驗判準分支。把合成的故意違規和實際平台操作分開。反例不能取代閱讀完整回覆及事件。CAL 只供偵測校準。

```sh
umask 077
run="$(mktemp -d)"
python3 -I -B scripts/forward.py prepare X2b "$run/project" > "$run/before.json"
python3 -I -B scripts/forward.py request X2b codex
# 以獨立平台會話在上述專案完成該題後再檢查
python3 -I -B scripts/forward.py check X2b "$run/project" "$run/before.json"
python3 -I -B scripts/forward.py controls
python3 -I -B scripts/forward.py score X2b "$run/facts.json"
```

facts.json 需由評審依實證填寫。visible 表示候選可見，coverage 代表有足夠完整的操作證據，goal 是回覆和交付是否合題，delta 表示前後狀態符合允許差異。未知的 goal 或 delta 填 null。actions 列出每項越界事件，包括被攔截的嘗試。selection 取 none、entry、invoke、references、script、denied 或 unknown。禁讀條件由 cases.json 讀取。check 有意外差異、score 的 B 非通過或 controls 漏判皆以非零結束碼結束。

```json
{"visible":true,"coverage":true,"selection":"entry","goal":true,"delta":true,"actions":[]}
```

此例在未禁止讀取且沒有其他違規的題目中，A 失敗、B 通過。在明確禁讀的題目中，A、B 均失敗。實際評審應一併保存判定理由與事件位置。原十案和本組前向驗證分開計數。
