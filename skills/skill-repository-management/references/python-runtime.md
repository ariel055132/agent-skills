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

## 第一版受管交接

管理端先核對授權、必要案例與版本，再收集本階段證據。以下檔案以 UTF-8 JSON 存在各自的私人目錄，放在倉庫和候選目錄外。套件名稱只限本次逐一核准的目標與相依。相對路徑以目前工作目錄為準。

- `scope.json` 從製作方案核准時獨立保留的基準取得，含 `skill`、`approval_sha256`、`required`（必要製作端 ID）、`repeat`（須重跑的代表 ID）、`dependencies`（不含自身的同層相依名稱）與 `native`。後者為物件陣列，每項有 `id`、`platform`（`codex` 或 `claude-code`）和 `kind`（`trigger_yes` 或 `trigger_no`），每個列入的平台都要有正反兩案，未指定填空陣列。核對授權來源與適用性，不能從候選或交接摘要反推範圍。
- `handoff.json` 由製作端 verify 直接提供。包含 scope 中除 `dependencies` 以外的相同欄位及順序相同的陣列，另含 `schema_version` 為 1、`ready` 為 true、`results` 逐一對應必要 ID 到 `PASS`，以及 `packages` 對應目標與全部相依名稱到指紋。指紋使用各套 scan 的 `entries`，以 `json.dumps(entries, sort_keys=True, separators=(",", ":"), ensure_ascii=False)` 的 UTF-8 內容計算 SHA-256。
- `preflight.json` 和 `installed.json` 由管理端在各階段獨立記錄。`stage` 分別為 `preflight` 或 `installed`，`skill` 和 `packages` 對應當次實測版本，`check` 為安裝器檢查結果，`loaded` 分別記錄 `codex` 和 `claude-code` 的辨識結果，後三項皆用布林值。`native` 在隔離預演逐一列出必要原生觸發 ID 對應的判定，正式階段填空物件。只有取得並核對本階段實際證據才可填 true 或 `PASS`，原始紀錄留在私人目錄。
- 在核對過的隔離合併套件執行一次，下次改用正式家目錄和正式實體套件，重新收集該階段證據。`gate` 只讀取外部控制檔、目標與授權同層相依、兩端入口，核對快照與實際指紋。它不發送請求，也無法證明提供者可信或平台真的完成選用，這些由管理端另行確認。

```sh
python3 -I -B "$inspector" gate --source "$package" --home "$target_home" \
  --baseline "$private_dir/review.json" --scope "$private_dir/scope.json" \
  --handoff "$private_dir/handoff.json" --stage "$stage" --evidence "$private_dir/$stage.json"
```

`stage` 必須與本次操作相符。僅結束碼 0、`ready` 為 true、`findings` 為空且外部證據可核對才可繼續。結束碼 1 表示差異或缺項，2 表示輸入或查驗錯誤。無輸出時亦不得推定通過。
