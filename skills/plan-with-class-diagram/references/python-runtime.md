# Java 結構腳本的執行指引

本套件的 `scripts/extract_java_class_graph.py` 使用 PEP 723 宣告 Python 與直接依賴，相鄰的 `.py.lock` 固定解析器版本。正常執行保留鎖定檔；參數與 JSON 契約見同目錄的 [java-class-graph.md](java-class-graph.md)。

## 定位與準備

1. 以本 Skill 套件目錄為基準，把腳本路徑解析成絕對路徑。執行者不需要先切換到 Skill 目錄，也不必把整支腳本讀入 context。
2. 讀取腳本開頭的 `# /// script` 區塊，依 `requires-python` 選擇直譯器；套件需求只以該區塊為準。
3. 使用可用的 uv，讓它在隔離環境安裝鎖定依賴。快取不可寫時，用 `--cache-dir` 指定允許寫入的位置；不要將環境或快取建在 Skill 內，亦不修改使用者既有的 Python 專案環境。

```text
uv run --locked --script "<Skill絕對路徑>/scripts/extract_java_class_graph.py" --help

uv run --locked --script "<Skill絕對路徑>/scripts/extract_java_class_graph.py" --project "<專案路徑>" --entry com.example.order.OrderService --max-classes 30
```

範例中的 `<...>` 是執行前要替換的代稱。工具可傳參數陣列時優先使用陣列；透過 shell 執行時要引用含空白的路徑。`--project` 相對於呼叫當下的工作目錄，`--source-root` 相對於解析後的專案根目錄。

若環境禁止下載 Python，使用 `--no-python-downloads`，必要時以 `--python "<相容直譯器路徑>"` 指定已存在的版本。uv 的快取位置可以放在全域選項中：

```text
uv --cache-dir "<允許寫入的快取目錄>" run --locked --no-python-downloads --python "<相容直譯器路徑>" --script "<腳本絕對路徑>" <腳本參數>
```

若沒有 uv，可以在新建的獨立工具 venv 中安裝 uv，再直接呼叫該 venv 裡的 uv。依賴安裝仍由 uv 與鎖定檔負責，不把腳本套件安裝進系統 Python。這條工具安裝路徑未在本次環境實跑。

```text
<base-python> -m venv "<全新工具環境目錄>"
<工具環境的python> -m pip install uv
<工具環境的uv> run --locked --script "<腳本絕對路徑>" <腳本參數>
```

macOS／Linux 的工具執行檔在 `<環境>/bin/`，Windows 在 `<環境>\Scripts\`。不需 activate。不得用不讀取 `.py.lock` 的 pip 安裝路徑替代正常執行。

## 結果與失敗

- stdout 是一份 UTF-8 JSON，stderr 是錯誤與執行器訊息。保留結束碼，不能把 uv 的環境準備訊息視為結構資料。
- 腳本結束碼 0 表示有有效的受限結果，不表示已涵蓋全專案。接著檢查 `scope.partial`、`scope.truncated`、`scope.summary_truncated` 與 `diagnostics`。
- 結束碼 2 表示參數、來源入口或輸出預算不足以產生有效結果；1 表示執行環境或 I/O 失敗。非預期例外保留 traceback。uv 啟動前失敗可能使用它自己的非零碼，一律依失敗處理。
- `--locked` 失敗時區分鎖定內容不一致、套件無法取得與平台不相容。不要刪除 lock、改用未鎖定執行或在正常流程重新解依賴。
- 只有在依賴已在本機可用時，才用 `--offline`。下載或平台前提缺少時，回報具體缺項與恢復條件，不宣稱解析已成功。
- 已知來源布局、解析範圍或環境限制導致失敗，但必要來源可定位可讀時，記錄限制並交回 SOP 做定點閱讀；不要把人工閱讀稱為腳本成功，也不要改為全專案掃描補符號表。必要來源或設計資訊仍無法取得時，再依 SOP 回報缺項。
- 腳本不寫入來源，也不建立結果檔；相同來源及參數可重跑。需要保存 JSON 時由呼叫者另行指定結果位置，避免覆寫來源。

## 維護與驗收

維護者修改依賴宣告後，以 `uv lock --script "<腳本絕對路徑>"` 更新鎖定檔，實跑測試後一起交付。一般使用者不需要這一步。

測試程式只依賴 Python 標準函式庫，會在暫存目錄建立 Java fixture，透過真實的 locked CLI 驗證：

```text
<相容python> "<Skill絕對路徑>/tests/test_extract_java_class_graph.py" --cache-dir "<可寫快取目錄>" -v
```

已準備好依賴的離線環境可加 `--offline`。鎖定不一致的負向驗收必須先有成功對照；離線時額外傳入 `--wheel-dir "<官方依賴wheels目錄>"`，測試僅在暫存副本建立本機測試 lock，再驗證正常宣告成功、改動宣告後 `--locked` 明確拒絕。不提供 wheels 時，該離線測試明確列為 skipped，不能算通過。交付用的 lock 始終維持可移植的官方 PyPI registry／URL／hash。

本次實測平台為 macOS arm64，使用 Python 3.13.15、uv 0.12.19。環境中的 uv 無法直接透過 DNS 存取 PyPI，因此由可用下載工具取得官方 wheels、核對 PyPI SHA256，建立隔離環境後實測 `uv run --locked --offline`。鎖定不一致測試使用上述有成功對照的暫存離線 fixture。未實跑 Windows、Linux、無 uv 的工具安裝路徑或 uv 直接連線下載；不要把這些路徑表述為已驗證。

## 官方依據

- [PEP 723 inline script metadata](https://packaging.python.org/en/latest/specifications/inline-script-metadata/)
- [uv scripts 與 lockfile](https://docs.astral.sh/uv/guides/scripts/#locking-dependencies)
- [Tree-sitter Python bindings](https://github.com/tree-sitter/py-tree-sitter)
- [Tree-sitter Java grammar](https://github.com/tree-sitter/tree-sitter-java)
