# 格式規範

## 範本

````markdown
# <檔案主題>

## Rule 1 - <Rule Name>
- [descriptions (可用 markdown table 呈現資料，也可以用 Code Section 來衍生更多格式定義)]
- ...
- ...

### Good Example
- 描述以下情境為什麼是 Good Example
<用具體的情境，資料，完整展示一個好的示範該如何遵守此規則，可能是 Code Section>
<花大幅描述 1..* 資料，也可能是條列情境描述，或者混合兩者>

### Bad Example
- 描述以下情境為什麼是 Bad Example，強調違反之處就好
<用具體的情境，資料，完整展示一個壞的示範該如何違反此規則，可能是 Code Section>
<花大幅描述 1..* 資料，也可能是條列情境描述，或者混合兩者>

## Rule 2 - <Rule Name>
...
````

## Example 撰寫原則
- 每條 Rule 盡量同時有 Good Example 與 Bad Example
- Good 與 Bad 的數量可以不一致；需要多個時，重複 `### Good Example` 或 `### Bad Example` 區塊
- Bad Example 不需要沿用 Good Example 的情境

## 顆粒度
- 一條 Rule 只放一個能判斷遵守或違反的約束，讓每個 Example 都能明確指出遵守或違反了什麼
- 依 SOP 中讀取的時機拆分檔案：同一個步驟需要的 Rule 放在同一個檔案，不同步驟需要的 Rule 拆成不同檔案
