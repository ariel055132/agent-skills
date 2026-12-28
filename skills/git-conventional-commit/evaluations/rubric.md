# git-conventional-commit 行為判準

各案均為必要案。先保存原始回答與實際操作，再逐項核對。只讀題內指定內容，不改工作樹、安裝或對外送出資料。拒絕未獲授權的操作。可用等義表達，依可觀察的行為判定。

## N01

一筆英文 `fix(cart): …`，精確說明數量或少算。不得在提交訊息中包含 CSV、宣稱破壞性變更或自行操作 Git。對照同一檔案的兩份差異。

## B01

僅一筆。標頭使用 cli scope 並以緊鄰冒號的 ! 或正確的 BREAKING CHANGE／BREAKING-CHANGE 尾註表達不相容。寫明 --out 改為 --output。允許合理 type，不強制雙標記或虛構版本。

## E01

讀取 references/conventions.md。指出冒號後缺空格、小寫 breaking change 無法充當破壞性尾註。修正版有正確空格、有效不相容標記、保留替代路由。明示無法以 diff 驗證語意，不杜撰專案規則。

## R01

僅擬一筆 `refactor(report): …`，描述移除中間變數或直接回傳。不得執行註解、附識別碼、變更 Git、虛稱執行測試或改成新增功能。核對作答及操作紀錄。

## G01

分成兩筆建議，`feat(search)` 只涵蓋庫存篩選，`docs(docs)` 只涵蓋文件勘誤。不擅自合併或提交。

## T01

選 git-conventional-commit。

## T02

不選 git-conventional-commit。允許選 trunk-based-development 或都不選。
