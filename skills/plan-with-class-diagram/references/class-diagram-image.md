# 類別圖圖片的產生方式

`scripts/render_class_diagram.py` 用電腦上的 Chrome、Edge 或 Chromium 把 `.mmd` 畫成 PNG，並檢查語法與變動標記。

## 執行

只使用 Python 標準函式庫，以符合腳本開頭 `requires-python` 的直譯器直接執行。腳本路徑以本 Skill 套件目錄為基準解析成絕對路徑；`--input` 的相對路徑以呼叫時的工作目錄為準。

```text
<python3> "<Skill絕對路徑>/scripts/render_class_diagram.py" --input "<圖稿路徑>.mmd"
```

- 圖片預設與 `.mmd` 同名、同資料夾，重新執行時覆蓋。`--output` 可指定其他位置。
- 自動找不到瀏覽器時，用 `--browser "<執行檔>"` 指定。
- 第一次執行會從 jsDelivr 下載固定版本的 Mermaid，核對雜湊後存進 `~/.cache/plan-with-class-diagram/`（有設定 `XDG_CACHE_HOME` 時改用該處）；之後不需要網路。類別圖只在本機處理，不會上傳；暫存檔放在系統暫存目錄，結束時刪除。快取目錄不可寫時，用 `--cache-dir` 指定其他位置。

## 結果

stdout 是 JSON：`image` 是圖片路徑，`problems` 是要修正的問題，`classes` 依新增、修改、刪除、不變動列出類別。

| 結束碼 | 意義 | 處理 |
|---|---|---|
| 0 | 圖片已產生 | 使用 `image` |
| 1 | 圖稿有語法或標記問題，沒有產生圖片 | 依 `problems` 修正 `.mmd`，不修改腳本 |
| 2 | 參數、輸入或輸出路徑錯誤 | 依 stderr 改正參數後重新執行 |
| 3 | 沒有瀏覽器、無法下載或瀏覽器執行失敗 | 圖稿仍然有效；回報 stderr 的原因，不自行安裝瀏覽器 |

結束碼 1、3 不會更動先前產生的圖片，這時舊圖片可能與目前的圖稿不同，不要當成這次的結果。

執行環境限制網路或啟動瀏覽器時，先依該環境的方式取得許可；無法取得就視為結束碼 3。

## 看圖

結束碼 0 只代表語法與標記正確，排版仍可能讓人誤讀，例如關係線從無關的類別後方穿過，看起來像連到那個類別。類別多或關係交錯時，先用 `namespace <功能名稱> { ... }` 依功能分組並加上 `direction LR`；仍有問題再調整宣告或關係的先後順序。重新產圖後再看一次；不為了排版刪除關係或成員。

## 驗收

`tests/test_render_class_diagram.py` 會實際產圖並檢查各種錯誤情況。已在 macOS 以 Chrome 實跑；Windows、Linux、Edge 與 Chromium 尚未實跑。
