# 檢查候選套件

使用 Python 3.9 以上，僅用標準函式庫。先確認版本，將 `inspector` 設為管理套件中已審查的 `scripts/inspect_delivery.py` 絕對路徑。`candidate` 是獨立的實體套件目錄，`private_dir` 是倉庫及候選目錄以外、僅自己可讀的新空目錄。純審查直接接收標準輸出，勿寫檔。以下快照僅用於獲准的交付工作。

```sh
python3 -I -B "$inspector" --help
python3 -I -B "$inspector" scan --source "$candidate" > "$private_dir/review.json"
python3 -I -B "$inspector" compare --source "$candidate" --baseline "$private_dir/review.json"
```

- 每套各用一份獨立快照。只信任本次親自產生並核對過的 scan 結果。不要載入候選自行提供的報告。從命令結束碼和 JSON 一起判斷。
- `0` 表示未命中檢查項目，若為 compare 也表示與快照一致。`1` 表示有發現或差異。`2` 表示輸入、快照或讀取失敗。結果不完整或結束碼不明都要停止。
- `entries` 記錄相對路徑、種類、檔案 SHA-256 及執行位元。`findings` 僅含分類、路徑和可用的行號。`changes` 分列新增、移除、改動。檔名仍可能敏感。報告留在私人目錄。
- 工具不解壓、不執行候選內容。對連結、特殊檔案、隱藏檔、部分封存及私人檔名、二進位、單行超過 16,384 字元或超過 4 MiB 的檔案提出警示。模式比對無法判別所有憑證、私人語意、授權或功能。逐檔人工核對後才可建立交付基準。若有警示，先在隔離副本排除或修正，再重驗和重新 scan，禁止刪除報告欄位來通過比較。
- 可從管理套件執行 `python3 -I -B -m unittest discover -s tests -v`。
