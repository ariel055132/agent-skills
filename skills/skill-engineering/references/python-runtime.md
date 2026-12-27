# 腳本執行指引

`scripts/` 的兩支腳本都只用 Python 標準函式庫，只讀取檔案，不產生或修改任何內容，相同輸入可以重跑。版本需求以腳本開頭的 `# /// script` 區塊為準。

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

- 檢查 frontmatter 限制、Phase 與步驟編號、動詞、分支與跳轉、能否走到結束、規則與樣板是否由 READ 載入、樣板是否成對、腳本宣告與引用的檔案是否存在。
- 只檢查結構，不判斷規則內容、流程設計或觸發效果是否正確。
- 相鄰 Skill 要是實際資料夾。副本中若用連結代替，會檢查到連結指向的正式版，漏掉副本裡的錯誤。

## 結果

| 結束碼 | 意義 | 處理 |
|---|---|---|
| 0 | 完成；檢查腳本表示沒有結構問題 | 使用 stdout 的結果 |
| 1 | 檢查腳本發現結構問題 | 逐項處理 stdout 列出的位置 |
| 2 | 參數錯誤，或檔案無法讀取 | 依 stderr 修正輸入後重跑 |

Python 無法啟動、未預期的 traceback 或其他結束碼都視為沒有取得結果，不能當成檢查通過。
