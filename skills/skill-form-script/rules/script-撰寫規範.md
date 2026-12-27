# Python 腳本的實作要求

## Rule 1 - 提供可非互動呼叫的明確介面
- 透過 `argparse`、`--help` 與 `main()` 組織命令列入口；必要輸入使用明確參數，缺少時回報用法，不在執行中呼叫 `input()` 等待回答。
- 說清楚參數型別、必填性、預設值與產物。修改既有腳本時，維持已知呼叫者使用的參數及結果格式；必要的不相容變更須包含在處理方案內。

### Good Example
- 必要輸入由呼叫者一次提供，也能先查閱用法。

```text
normalize.py --input source.json --output result.json
normalize.py --help
缺少 --input 時結束並顯示參數錯誤，不等待鍵盤輸入。
```

### Bad Example
- 腳本執行到一半才詢問輸出位置，使原本可直接委派的步驟停住。

```python
output_path = input("請輸入輸出檔名：")
```

## Rule 2 - 讓結束狀態與實際結果一致
- stdout 放約定結果，stderr 放診斷；依呼叫契約選擇文字或結構化輸出，不強制所有腳本都回傳 JSON。
- 成功才回傳結束碼 0；參數、資料或執行失敗回傳約定的非零碼。預期錯誤提供可操作的訊息，未預期錯誤保留診斷，不吞掉例外後回報成功。

### Good Example
- 輸入格式不符時，呼叫者可根據狀態及訊息進入失敗分支。

```text
輸入：不是合法 JSON 的資料檔。
結果：stderr 說明檔案與解析錯誤，結束碼非零，不輸出成功產物路徑。
```

### Bad Example
- 捕捉所有例外後仍結束為成功，SOP 無法辨識失敗。

```python
try:
    convert()
except Exception:
    print("done")
```

## Rule 3 - 按約定的基準解析路徑
- 使用 `pathlib` 等 Python 路徑操作；套件內資源相對於 `__file__` 定位，使用者輸入或輸出則採呼叫契約指定的絕對路徑或工作目錄基準。
- 不依賴執行者恰好先切換到 Skill 目錄，不寫死作者家目錄或 `/tmp`；需要暫存位置時使用環境允許的目錄或 `tempfile`。

### Good Example
- 套件資源與任務產物使用不同且明確的基準。

```python
skill_root = Path(__file__).resolve().parent.parent
schema_path = skill_root / "assets" / "schema.json"
input_path = Path(args.input)  # 契約約定相對路徑以呼叫者工作目錄為準。
```

### Bad Example
- 腳本把工作目錄誤當成套件位置，從其他目錄呼叫就找不到資源。

```python
schema = Path("assets/schema.json").read_text()
```

## Rule 4 - 明確指定文字資料的編碼
- 文字檔預設以明確的 UTF-8 讀寫；既有格式另有指定時遵守其編碼。不要依賴作業系統的預設編碼。
- 約定為機器讀取的輸出須能可靠傳遞非 ASCII 資料，例如使用可還原字元的 JSON escaping，或明確約定並驗證 UTF-8 串流。

### Good Example
- 同一份中文資料不會因機器的預設編碼而改變讀寫結果。

```python
text = input_path.read_text(encoding="utf-8")
output_path.write_text(text, encoding="utf-8")
```

### Bad Example
- 在作者電腦成功便假定其他平台也使用相同文字編碼。

```python
with open(args.input) as stream:
    text = stream.read()
```

## Rule 5 - 以可移植的 Python 操作完成腳本職責
- 能用標準函式庫完成的檔案與程序操作，不轉交 `bash`、`cp`、`grep`、`os.system` 或 `shell=True`。
- 確實需要外部程式時，明示可執行檔與平台前提，檢查是否可用，再以參數陣列呼叫。第三方套件需要的原生函式庫也屬環境前提，不能僅因使用 Python 或 uv 就宣稱支援所有平台。

### Good Example
- 檔案複製直接使用 Python，來源含空白時也不需自行拼 shell 引號。

```python
shutil.copy2(source_path, destination_path)
```

### Bad Example
- Python 只是包住 POSIX 指令，Windows 仍無法完成原操作。

```python
os.system(f"cp {source_path} {destination_path}")
```

## Rule 6 - 只執行契約明定的副作用
- 依已確立的目的地與覆寫、追加、重跑行為實作；有副作用時，讓呼叫者知道重跑會得到什麼結果。
- 不因方便就修改來源檔、共用資源或額外資料。只在任務需要時加入 dry-run、備份或其他機制，不替小型唯讀腳本建立通用框架。

### Good Example
- 轉換契約清楚界定寫入位置與重跑行為。

```text
--input 保持不變；--output 是本次產物。
既有輸出預設拒絕覆寫，明確指定 --overwrite 才取代。
同樣參數重跑時遵守這個約定。
```

### Bad Example
- 為了省去輸出參數，腳本未經契約約定就覆蓋原始資料。

```text
需求是讀取 orders.json 並生成報表。
實作卻先在 orders.json 裡刪除無效資料，之後才生成報表。
```
