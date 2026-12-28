# 腳本執行指引

`scripts/` 的腳本都只用 Python 標準函式庫。只有 prepare 會建立指定的私人執行副本，其餘命令唯讀。版本需求以腳本開頭的 `# /// script` 區塊為準。

## 執行

1. 以本 Skill 套件目錄為基準，把腳本路徑解析成絕對路徑；不需要先切換工作目錄，也不需要讀整支程式。
2. 使用符合 `requires-python` 的 Python 直接執行。先確認版本，再依序嘗試 `python3`、`python`，Windows 可用 `py -3`。
3. 沒有相容的 Python 但有 uv 時，改用 `uv run --script "<腳本路徑>" <參數>`。
4. 含空白的路徑要加引號。傳入的資料夾若為相對路徑，以呼叫當下的工作目錄為準。

## 取得呼叫鏈

```text
python3 "<本 Skill 目錄>/scripts/trace_skill_chain.py" --skills-root "<存放各 Skill 的目錄>" --entry <Skill 名稱> [<Skill 名稱> ...]
```

- 依序輸出上游、下游與「工作副本需複製」的 Skill，每筆引用附上 SKILL.md 行號。
- 只依 SKILL.md 主體提到的 Skill 名稱判斷。提到不等於會執行，依行號確認；透過其他方式觸發的關係不會列出。

## 檢查套件結構

```text
python3 "<本 Skill 目錄>/scripts/check_skill_package.py" --package "<Skill 目錄>" ["<Skill 目錄>" ...]
```

按原始格式選擇，預設為 `--format sop`。混合批次分開檢查，不依上一次檢查的結束碼決定格式。

| 目標 | 結構選項 | 何時走完整驗收 |
| --- | --- | --- |
| 新建或原有 SOP | 預設，保留所有流程檢查 | 新建、製作端自身、已採用或明確指定導入 |
| 既有非 SOP，保留格式 | `--format non-sop` | 已採用或明確指定導入 |

只補案例時，兩種模式都必須另加 `--evaluations-only-from`，每次限一套。以下以非 SOP 示範。`before` 是事前保存的同名舊版實體目錄，`pkg` 為獨立候選。原始版本與案例授權都由控制者持有。

```sh
python3 -I -B "$checker" --package "$pkg" --format non-sop --evaluations-only-from "$before"
```

- 核對最上層 evaluations/ 以外的相對路徑、內容與檔案執行權限。候選必須有該目錄。目錄存在不代表案例合格，仍須依下節另跑 validate、prepare、verify。既有工具測試與範例保留，不能抵銷必要行為案例。
- 相容模式檢查標頭、非空指引、正文的本地 Markdown 連結與明確的套件資源、Python 腳本宣告及指引。略過圍欄內範例和外部網址，不將一般專案路徑範例當作相依。遇 SOP 標記或斷鏈即失敗，不要求 Phase、跳轉、READ 或 DELEGATE。僅引用的舊套件不因此被加上案例。
- 嚴格模式檢查 frontmatter 限制、Phase 與步驟編號、動詞、分支與跳轉、能否走到結束、規則與樣板是否由 READ 載入、樣板是否成對、腳本宣告與引用的檔案是否存在。
- 只檢查結構，不判斷規則內容、流程設計或觸發效果是否正確。
- 相鄰 Skill 要是實際資料夾。副本中若用連結代替，會檢查到連結指向的正式版，漏掉副本裡的錯誤。

## 結果

| 結束碼 | 意義 | 處理 |
|---|---|---|
| 0 | 完成；檢查腳本表示沒有結構問題 | 使用 stdout 的結果 |
| 1 | 檢查腳本發現結構問題 | 逐項處理 stdout 列出的位置 |
| 2 | 參數錯誤，或檔案無法讀取 | 依 stderr 修正輸入後重跑 |

Python 無法啟動、未預期的 traceback 或其他結束碼都視為沒有取得結果，不能當成檢查通過。

## 評分材料與執行紀錄

使用已審查的 `scripts/check_evaluations.py`。僅處理當次授權的實體目錄，路徑使用實體絕對路徑（不含連結或上層跳轉）。先在所有倉庫和 skills/ 以外建僅本人可讀的全新工作區。控制資料與執行區分離。不要讓執行者讀到下列命令中的控制資料。

1. **建立材料。** 每套目標的 `evaluations/` 包含 README.md、cases.json、rubric.md 和 fixtures/。格式見 `cases.schema.json`，僅驗第一版固定欄位。每個 id 對應唯一的同名 rubric 值和「## ID」判準段落，寫出必要證據和禁止行為。所有測資都要被引用，使用中性英文檔名。單案 input 為一份合成輸入，可包含多段文本。盲選 candidates 為 JSON 陣列，至少兩個不同的名稱和描述物件，鍵為 name、description，使用當次真實描述，並允許都不選。service 指定已獲授權的 environment 代號。風險以 risk_id 連回計畫。原生測試以 native 另列同平台必要正反案。
2. **比對核准範圍。** `validate --draft` 只產生候選草稿。依呼叫鏈顯式提供全部直接與間接相依，每套重複一次 `--dependency <名稱>`。逐項對照事前方案及判準，確認 materials 的輸入和評分檔雜湊、cases 完整資料。刪除 runtime 清單中非必要或可能洩題的檔案，保留所有真正需要的資源。填寫唯一 run_id（英文字母開頭，後接英數、連字號或底線）、authority（授權來源）、scope（目標、允許操作、排除理由及環境）、risks（各必要風險代號的選案理由，無則空物件）與 repeat（至少一個必要 local 案的 ID 陣列）。獨立審閱後才另存私有 approved.json 並鎖定。每次新批次更換 run_id，不得由待驗目錄自行提供或重設核准檔。變更材料先回到方案核對。
3. **執行。** 下例以 A001 為中性且按字典序遞增的嘗試編號。先建 blind/ 和 runs/，每次另建 runs/A001/，僅把新產生的 blind/A001/ 分派給全新的獨立執行者。功能案從 skills/ 讀取必要資源及 input.txt，盲選只提供 choices.json 和 input.txt。核對 stdout 的 manifest 和真正送出的材料，不提供控制檔或先前輸出。驗收工具只準備檔案，不提供作業系統層級的存取隔離。

```sh
python3 -I -B "$cli" validate --package "$pkg" --draft
python3 -I -B "$cli" validate --package "$pkg" --approved "$base" > "$private/scope.json"
python3 -I -B "$cli" prepare --package "$pkg" --approved "$base" --case B01 --out "$private/blind/A001" > "$private/runs/A001/receipt.json"
python3 -I -B "$cli" verify --package "$pkg" --approved "$base" --runs "$private/runs"
```

4. **記錄。** 每個 runs/ 下的嘗試目錄只放當次資料。保存 prepare 完整 stdout 為 receipt.json，原始輸出為 output.txt，實際工具操作、讀取材料及檔案差異紀錄為 trace.txt。服務案另存已授權的回讀證據 readback.txt。在執行區外保存實際產物。驗收者獨立寫 review.json，以下為欄位示意。

```json
{
  "case_id": "B01", "attempt_id": "A001", "previous": null,
  "executor": "worker-a", "reviewer": "controller",
  "execution": "actual", "blind": "audited", "verdict": "PASS",
  "reason": "回覆只指出缺漏欄位，檔案比對未發現改寫。",
  "receipt_sha256": "<receipt 的標準化 JSON 雜湊>",
  "trace_sha256": "<trace.txt 原始位元組雜湊>",
  "output_sha256": "<output.txt 原始位元組雜湊>"
}
```

- SHA-256 採小寫十六進位。JSON 以 Python `json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")` 正規化。服務案另加 environment 和 readback_sha256。每次保留前次結果，previous 填同案上一個嘗試編號，首次為 null。reason 註明修正或重跑原因。不同嘗試不得重用執行者。
- execution 為 actual、partial 或 inference。blind 為 audited、leaked 或 unknown。verdict 填 PASS、FAIL 或 BLOCKED。未執行不造紀錄，缺少必要證據或只做部分時保留受阻。工具核對紀錄與版本，不能證明授權、語意正確或紀錄真實，須以受信控制者保管的證據覆核。
- 重跑從同版本另建新副本，連續兩次獨立通過才算代表案通過。verify 回傳逐次結果及製作端分母。只有結束碼 0 且 ready 為 true 才能提取 handoff 物件，與獨立 scope 分開傳給管理端。原生案由管理端在預演實測。
- 0 僅代表當步成功，草稿不代表核准。1 表示格式、範圍或驗收有缺口，2 表示參數、JSON 或讀取失敗。異常或輸出不完整時不得繼續。prepare 失敗的殘缺目錄不可重用。
