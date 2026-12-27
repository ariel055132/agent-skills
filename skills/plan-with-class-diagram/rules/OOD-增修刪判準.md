# 新增、修改與刪除的判定

## Rule 1 - 每項變動對照現況歸為一種
- 對照的是目前的程式碼，不是使用者的說法或設計過程中的草稿。

| 情況 | 判定 |
|---|---|
| 專案沒有的類別、成員或關係 | 新增 |
| 既有類別的成員、繼承或實作有任何改變 | 類別為修改，再逐一判定成員 |
| 既有成員的簽名、型別或行為改變 | 成員為修改 |
| 類別或成員改名，責任不變 | 修改，記下原名 |
| 成員搬到另一個類別 | 原處為刪除，新處為新增，記下搬到哪裡 |
| 只調整 private 實作或搬移檔案，圖上的成員都不變 | 類別為修改，成員不變動，記下改了什麼 |
| 只被新設計使用，內容不改 | 不變動 |

### Good Example
- 每個成員都有自己的判定，看得出 `Order` 哪裡改變、哪裡沒有
```text
Order：修改
- items：不變動，calculateTotal() 會用到
- calculateTotal()：新增
- cancel(String reason)：修改，已出貨的訂單改為不可取消
- printReport()：刪除，由 ReportService 接手
OrderItem：不變動，只被使用
```

### Bad Example
- 只判定到類別，讀圖的人仍不知道 `loadIfNeeded()` 是原本就有，還是這次才加
```text
WeatherManager：修改
- loadIfNeeded()
- refreshAfterWake()
```

## Rule 2 - 被新設計取代的既有內容列為刪除
- 新設計接手同一項責任後，舊的類別、成員或關係列為刪除，不讓兩份並存。
- 使用者要求保留，或分階段汰換時，保留舊內容並記下原因。
- 既有成員只因這次刪除才不再有人使用時，一起列為刪除，或在提案中說明為何保留。
- 只處理這次設計造成的變動。原本就沒有人用的程式碼與本次無關，不列入。

### Good Example
- 新類別接手後，舊類別與呼叫它的方法一起退場
```text
設計：ReportService 接手報表輸出。
刪除：LegacyReportPrinter、Order.printReport()，以及兩者之間的依賴。
連帶：OrderItem.getName() 只有 LegacyReportPrinter 使用，一起刪除。
```

### Bad Example
- 新舊兩套輸出同時存在，提案也沒有說明舊的要怎麼處理
```text
新增：ReportService、CsvReportExporter。
LegacyReportPrinter：沒有提到。
```

## Rule 3 - 所有引用都在本次變動範圍內才能刪除
- 每個引用都會隨這次設計修改或刪除，才判定為刪除。
- 還有範圍外的引用時，把引用它的程式碼一起納入修改，或保留舊內容；不能只刪除被引用的一方。
- 引用情況無法靠搜尋確認時，例如反射、序列化，或對外發布的 API，視為仍有引用；保留舊內容，並在提案中說明。

### Good Example
- 找到範圍外的引用，因此納入修改，刪除才成立
```text
刪除候選：LegacyReportPrinter
引用：Order.printReport()（刪除）、AdminController.print()（原本不在範圍內）
判定：AdminController 改為呼叫 ReportService，列為修改；LegacyReportPrinter 列為刪除。
```

### Bad Example
- 只搜尋了程式碼，漏掉設定檔中的類別名稱，刪除後啟動時才會失敗
```text
刪除候選：LegacyReportPrinter
引用：Java 程式碼中沒有找到。
判定：刪除。實際上 application.yml 的 report.printer 仍指定 com.shop.LegacyReportPrinter。
```
