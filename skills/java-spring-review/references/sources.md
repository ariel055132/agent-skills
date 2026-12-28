# 來源與版本使用方式

## 官方查證入口

下列連結為建立時核對的官方參考入口，可能隨文件站預設版本更新。使用時以 repository 的確切依賴版本切換文件，必要時讀該版本 Javadoc／原始碼；不把網頁當前顯示版本當成專案版本。

| 主題 | 官方來源 | 核對重點 |
| --- | --- | --- |
| 專案結構 | [Spring Boot：Structuring Your Code](https://docs.spring.io/spring-boot/reference/using/structuring-your-code.html) | 掃描範圍、root package；沒有強制單一程式結構。 |
| 注入 | [Spring Boot：Spring Beans and Dependency Injection](https://docs.spring.io/spring-boot/reference/using/spring-beans-and-dependency-injection.html) | 建構子注入建議及 bean 掃描。 |
| 交易代理 | [Spring Framework：Using @Transactional](https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/annotations.html) | self-invocation、方法可見性、proxy／AspectJ、全域 rollback 設定。 |
| 回滾 | [Spring Framework：Rolling Back](https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/rolling-back.html) | 預設例外規則、有效 rollback 規則及版本差異。 |
| MVC validation | [Spring Framework：Validation](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-validation.html) | 參數／method validation、6.1 行為與對應例外。 |
| JPA transaction | [Spring Data JPA：Transactionality](https://docs.spring.io/spring-data/jpa/reference/jpa/transactions.html) | 工作單位、repository transaction 及 read-only 提示。 |
| 方法安全 | [Spring Security：Method Security](https://docs.spring.io/spring-security/reference/servlet/authorization/method-security.html) | 啟用方式、代理與授權語義。 |
| CSRF | [Spring Security：CSRF](https://docs.spring.io/spring-security/reference/servlet/exploits/csrf.html) | 依認證機制與請求環境評估防護。 |
| 非同步／排程 | [Spring Framework：Task Execution and Scheduling](https://docs.spring.io/spring-framework/reference/integration/scheduling.html) | executor、代理、排程與錯誤處理。 |
| Reactive | [Spring Framework：WebFlux Overview](https://docs.spring.io/spring-framework/reference/web/webflux/new-framework.html) | 執行模型與適用條件。 |
| 測試 | [Spring Boot：Testing Spring Boot Applications](https://docs.spring.io/spring-boot/reference/testing/spring-boot-applications.html) | slice、測試 context、真實 HTTP 與測試交易的差異。 |

若發現涉及 Java／JPA／MyBatis／資料庫的具體版本行為，查該元件官方文件，不以本清單代替規格。僅在需要支撐版本敏感或有爭議結論時引用具體頁面，無須在每個 review 重複列出整份書目。
