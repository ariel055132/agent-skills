# Java、資料存取與驗證

按變更選讀相關段落。不要為覆蓋清單而擴大審查範圍。

## Java 語義

- null／空集合／找不到資料：追蹤實際契約，避免把業務上的「不存在」變成不受控的例外或成功空結果。`Optional.get()` 需看前置保證；不強迫所有回傳值包裝成 `Optional`。
- `equals`／`hashCode` 與可變 key：確認在 set／map、entity identity、proxy 與尚未生成 ID 的情境仍符合用途；Lombok 產生的方法要檢查涵蓋欄位與關聯，而非禁止 Lombok。
- 金額／精度：依業務比較 decimal、整數最小貨幣單位或浮點是否合理，核對捨入、scale、除法與溢位。`BigDecimal.equals` 與數值比較的語義不同，必須以實際需求判斷。
- 日期時間：分辨 instant、使用者時區及純日期；檢查序列化、資料庫型別與 DST 邊界，不把所有 `LocalDateTime` 一律視為錯誤。
- 例外與資源：保留有用 cause，確認串流／connection／lock 的生命週期；不要關閉由框架管理的資源。捕捉 `InterruptedException` 時檢查是否合理傳遞或恢復中斷。
- 併發與集合：共享可變狀態、非原子 read-modify-write、非 thread-safe formatter、stream 中的副作用，需有實際並行路徑。`ConcurrentHashMap` 不自動使任意多步操作原子化。

## SQL、JPA 與 MyBatis

- 從輸入追到 SQL／JPQL，區分參數綁定與字串拼接。MyBatis `#{}` 用於值的綁定；`${}` 是否危險取決於來源與 allowlist。動態識別字／排序不能只換成值參數就當修好。
- 「先查不存在再 insert」、餘額／庫存更新、重複提交等情境，確認唯一約束、原子條件更新、lock 或版本檢查如何在競爭下守住不變條件。單純驗證或單 JVM 鎖不足以證明多實例安全。
- 樂觀鎖衝突／唯一約束失敗應符合 API 與重試契約；不要只吞掉例外。批次操作要檢查中途失敗、partial success 與 transaction boundary。
- N+1 需指出關聯存取及隨資料量增加的查詢路徑；lazy loading 需確認 session、OSIV、serialization 與交易範圍。不要把所有關聯改 EAGER 當通用修正。
- fetch join、entity graph、projection、batch fetching 與分頁要考慮查詢形狀、重複列及 provider 限制。索引建議應對應 where／join／order by 與 schema／query plan，不只憑欄位常出現就推論缺索引。
- 修改 query／bulk update 時，確認 transaction、必要 annotation、persistence context 可能陳舊及 affected rows 的用途；不要把所有 repository 方法都要求另加交易。
- entity 輸出或 Lombok 的 `toString`／`equals` 涉及雙向關聯時，查證循環、意外載入或敏感欄位暴露。一般 DTO 與 entity 的生命週期需求不同，不要求一律改 record。
- migration 與部署流程變更須檢查新舊程式相容性、約束對既有資料的影響及實際啟用 profile；不要在 review 過程對真實環境套用 migration。

## 選擇能證明問題的驗證

| 要證明的行為 | 合適的最小驗證方向 |
| --- | --- |
| 純 Java 規則、邊界值、例外轉換 | 使用專案現有的單元測試及有意義的輸入；不要只驗證 mock 呼叫次數。 |
| HTTP binding、validation、exception mapping | 相符版本的 MVC／WebFlux slice，涵蓋實際簽章、非法輸入與回應契約。 |
| authentication／authorization | 啟用相關 security 設定的測試，涵蓋匿名、權限不足及其他使用者／租戶；直接呼叫 controller 無法證明 filter 生效。 |
| proxy／transaction／rollback | 從容器中取得 bean，走實際代理入口，在隔離資料庫驗證失敗後狀態；直接 `new` 或 Mockito 無法證明 advice 生效。 |
| SQL／migration／資料庫約束 | 使用與目標語義相符的隔離資料庫及既有 integration setup；H2 通過不能自動證明 PostgreSQL／MySQL 相同行為。 |
| race／重複請求／冪等性 | 可控制交錯順序的並行測試，斷言最終不變條件；單次循序測試不足。 |

- 測試本身的 `@Transactional` 可能掩蓋應用層缺少交易；要驗證應用邊界時，避免讓測試先替程式開好交易。
- 真實 HTTP 的 `RANDOM_PORT`／`DEFINED_PORT` 測試中，client 與 server 交易分離，測試的 rollback 不會自動撤銷伺服器寫入；使用適當的隔離與清理方式。
- slice 能證明的範圍有限；確認有載入相關 advice／validator／security。需要證明整合行為時才擴大至整合測試，不要求每個小改動都啟動整個應用。
- review 可用靜態證據形成結論；若沒有執行測試，清楚說明並提供可行的驗證建議。不要為命名或排版變更新增只檢查文字的測試。
