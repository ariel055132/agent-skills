# 第三方來源與授權

下列授權各自適用於所列來源。各套件的來源文件保留了查閱範圍、採用內容與改寫說明。

## BDD 專案領航

[bdd-delivery](skills/bdd-delivery/SKILL.md) 參考 Dan North、Gojko Adzic、Matt Wynne、Seb Rose、Ham Vocke 的文章及 Cucumber 官方文件。各篇作者、連結和採用主題見[研究依據](skills/bdd-delivery/references/research.md)。Cucumber 網站原始碼與文件可查閱[網站倉庫及其 MIT 授權](https://github.com/cucumber/website/blob/main/LICENSE)。

本套件以繁體中文整理協作、範例映射、規格表達與測試實務，自行設計 P0–P6、AI 協作判準與合成範例。關於自動化證據能否判斷需求選擇的討論，是本套件綜合測試限制所作的推論。套件未收錄原文圖表、教學程式或原作情境。

## Double Diamond

[double-diamond-principle](skills/double-diamond-principle/SKILL.md) 依 Design Council 的 [Framework for Innovation](https://www.designcouncil.org.uk/resources/framework-for-innovation/) 與 [The Double Diamond](https://www.designcouncil.org.uk/resources/the-double-diamond/) 整理。原作採 [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/) 授權。

本套件以繁體中文重新編排四階段流程、方法與適用條件，另撰驗證步驟和案例。倉庫未收錄原圖。詳見[來源與改寫範圍](skills/double-diamond-principle/references/sources.md)。

## Conventional Commits

[git-conventional-commit](skills/git-conventional-commit/SKILL.md) 依 Conventional Commits contributors 的 [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/) 整理。原作採 [Creative Commons Attribution 3.0 Unported](https://creativecommons.org/licenses/by/3.0/) 授權。

本套件將規範改寫為繁體中文決策表與操作步驟，另撰範例並補充工具和專案慣例。詳見[規範與延伸資料](skills/git-conventional-commit/references/sources.md)。

## Java 與 Spring Boot 審查

[java-spring-review](skills/java-spring-review/SKILL.md) 參考 Spring Boot、Spring Framework、Spring Data JPA 與 Spring Security 官方文件，整理程式審查時的檢查項目。各主題的文件連結與版本核對方式見[來源與版本使用方式](skills/java-spring-review/references/sources.md)。

## Trunk Based Development

[trunk-based-development](skills/trunk-based-development/SKILL.md) 參考 Paul Hammant 與其他貢獻者維護的 [Trunk Based Development](https://trunkbaseddevelopment.com/)，將小步整合、短期分支與發布維護等實務整理為判斷流程。詳見[章節與採用範圍](skills/trunk-based-development/references/sources.md)。

## 類別圖工具的執行相依性

[plan-with-class-diagram](skills/plan-with-class-diagram/SKILL.md) 的兩個腳本在執行時使用下列軟體。倉庫只包含呼叫程式及版本資訊，未隨附這些軟體。

- [產圖腳本](skills/plan-with-class-diagram/scripts/render_class_diagram.py) 從 jsDelivr 下載 [Mermaid](https://github.com/mermaid-js/mermaid) 11.17.2，核對 SHA-256 後交由本機瀏覽器繪圖。
- [Java 分析腳本](skills/plan-with-class-diagram/scripts/extract_java_class_graph.py) 使用 [tree-sitter](https://pypi.org/project/tree-sitter/0.25.2/) 0.25.2 和 [tree-sitter-java](https://pypi.org/project/tree-sitter-java/0.23.5/) 0.23.5。版本與檔案雜湊列於[鎖定檔](skills/plan-with-class-diagram/scripts/extract_java_class_graph.py.lock)。
