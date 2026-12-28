# Spring 行為檢查

依變更選讀：bean／代理、HTTP／驗證、交易、安全、執行緒／快取、設定。每個條目是調查方向；只有在程式與條件支持時才能成為發現。

## Bean、依賴注入與代理

- 確認掃描範圍、profile、conditional bean、qualifier／primary 與實際注入的實作。自行 `new` 的物件若依賴 Spring advice 或注入，追查是否因此失效；一般值物件不需要成為 bean。
- 建構子注入利於表達必要依賴和測試，是優先建議。Field injection 本身不是執行錯誤；沒有明文規範或具體影響時放在改善建議。
- 對 `@Transactional`、`@Async`、快取及方法安全追查是否啟用對應基礎設施、是否穿越代理、代理種類與方法可攔截性。不要看到 self-invocation 就宣稱所有功能均未運作；還要確認外層 advice、AspectJ／其他配置及實際失去的語義。
- singleton 保存每次請求的使用者、可變集合或中間狀態時，查找跨請求污染與 race。不要把所有 bean 都要求改成 prototype。
- 分層以責任、依賴方向與可測試性判斷；Spring Boot 沒有強制單一 package layout，也不要求每個 service 都有 interface。

## HTTP 契約、輸入驗證與例外

- 追蹤輸入到業務操作：必要欄位、空白、數值界限、巢狀物件與集合元素是否真的被驗證；Bean Validation annotation、provider、入口觸發方式與 validation group 要一起看。
- `@Valid` 不是 `@NotNull`；巢狀驗證和是否接受 null 是不同要求。不要機械地在每個參數同時加入 `@Valid` 與 `@Validated`。
- Spring MVC 6.1 起內建 method validation 與類別層級 `@Validated` 的 AOP 路徑不同。依實際版本／簽章檢查 `MethodArgumentNotValidException`、`HandlerMethodValidationException` 或該路徑其他例外的處理，不要求所有 controller 一律加上／移除 `@Validated`。
- 檢查路徑參數、HTTP method、狀態碼、錯誤 body、分頁上限與既有 API 契約。`ProblemDetail`／統一 envelope 的選擇需符合版本與專案規範，不能只因沒有 envelope 就判缺陷。
- 追查 `catch (Exception)` 是否吞掉失敗、回傳錯誤成功狀態、洩漏內部訊息或破壞回滾；有明確統一映射的頂層 handler 不應因 catch 範圍廣就被否定。
- DTO／entity 的使用以可寫欄位、敏感資料暴露、懶載入與契約耦合判斷。直接綁定 entity 若可讓使用者覆寫角色／擁有者等欄位，指出具體欄位與路徑；不要一概禁止所有 entity 回傳。

## 交易與一致性

- 先界定業務原子性單位，找出實際 transaction manager、進入點、外層交易與 repository 行為。多次寫入需要整體成功時，確認單一方法或多個 repository transaction 是否足以保證原子性。
- 預設 proxy 模式下，同物件內部呼叫不套用被呼叫方法的新交易 advice；外層已有交易時仍可能在該交易內執行。指出失效的是啟動交易、`REQUIRES_NEW`、read-only 或其他具體設定。
- 方法可見性依版本與代理而異：Spring Framework 6.0 起 class-based proxy 預設可支援 protected／package-visible 交易方法；interface-based proxy 的方法須 public 且在介面上。不要宣稱所有非 public 方法都無法交易。
- 一般預設在 `RuntimeException`／`Error` 回滾，checked exception 需核對有效規則；也要看全域設定與繼承。Spring Framework 6.2 起可用 `@EnableTransactionManagement(rollbackOn = ALL_EXCEPTIONS)` 改變預設，不能只看方法上有無 `rollbackFor`。
- 捕捉例外後正常返回時，確認交易是否已被其他參與者標記 rollback-only；不要一概聲稱「一定提交」或「一定回滾」。只在業務要求整體撤銷時建議相符的回滾規則，不強制所有方法加 `rollbackFor = Exception.class`。
- `readOnly = true` 是傳給底層的提示／最佳化，不是通用的禁止寫入保證。觀察 provider、flush 與資料庫行為後評估寫入是否可能遺失或失敗。
- 對 `REQUIRES_NEW`、巢狀交易、跨資料源與 isolation 檢查其實際需要、資源需求及一致性。用 `synchronized` 或單機鎖不能直接宣稱解決多實例資料競爭。
- 資料庫交易不能自行撤銷外部 HTTP、email 或訊息副作用。失敗／重試會影響一致性時，評估提交後觸發、補償、outbox 或去重是否符合可靠度需求；普通 after-commit listener 並不保證程序崩潰後可靠投遞。

## 安全邊界

- 同時檢查 authentication 與 authorization；從 filter chain、matcher 順序、方法規則追到資源擁有者／租戶條件。登入成功不代表可存取任意 ID。
- `@PreAuthorize` 等規則須對應啟用的方法安全與可被 advice 攔截的路徑；Security starter 本身不代表已啟用方法安全。先確認其他有效防護再判斷缺口。
- 依瀏覽器是否自動帶入憑證（例如 cookie）評估 CSRF；不能只憑 REST、JWT 或 stateless 標籤判安全。CORS 與 CSRF／授權是不同機制。不要把所有 CORS 放寬或 CSRF 關閉都無條件視為漏洞。
- 查證實際外部輸入能否到達 SQL／JPQL／動態排序、檔案路徑、外部 URL、反序列化或表達式等敏感操作，指出缺失的界限及可觸發條件。
- 認證資料、token、密碼、個資與內部錯誤資訊是否出現在回應／日誌；報告時遮蔽值。Actuator 或管理端點須依實際 exposure、網路及授權設定判斷，不只憑存在端點就報漏洞。

## 非同步、排程、快取與 WebFlux

- `@Async` 檢查啟用、代理呼叫、executor、過載策略、異常傳遞與關閉行為。不要假定呼叫端的 thread-bound transaction、SecurityContext 或 MDC 自動傳到新執行緒。
- 對排程／訊息消費／重試追查重疊執行、多實例、重複投遞與冪等性；只有可重複造成業務損害時才要求相應機制。
- 快取檢查 key 是否包含租戶／使用者／條件、更新失效策略與敏感資訊界限；沒有使用快取不等於效能缺陷。
- 確認實際是 MVC 或 WebFlux，不能只憑有 `Mono`／`WebClient` 判定。WebFlux 檢查 event loop 上的阻塞、鏈是否被訂閱、取消／錯誤處理與 reactive transaction 的 context；不要將 servlet 的 thread-local 假設套用到 reactive pipeline。
- 虛擬執行緒、pool size、timeout 與 retry 選擇依 JDK、框架、實際負載和下游限制判斷；避免提出沒有依據的固定參數。

## 設定與相容性

- 核對 BOM／dependency override、Java toolchain、API 與 annotation 的版本相容性。Boot 2 與 Boot 3／4 的 Jakarta 世代差異不能用全域替換所有 `javax.*` 解決；例如 JDK 的 `javax.sql` 並未因此改名。
- 設定綁定、profile 優先序、環境變數、必要值驗證與單位需符合實際用途。`@ConfigurationProperties` 適合成組設定；少量 `@Value` 本身不是缺陷。
- 檢查 HTTP／DB timeout、連線池、shutdown 及 migration 設定是否對已知失敗情境有影響；不要從缺少自訂值就推論沒有 timeout，先查 library／平台預設。
- 依專案已啟用的 auto-configuration 判斷，避免要求重複加入 Boot 已提供的基礎設定。
