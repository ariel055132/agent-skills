# Commit Message 規範

## Rule 1 - Subject 使用祈使句、小寫開頭、不加句點
- 格式：
  ```
  <type>(<scope>): <subject>
  ```
- subject 須符合下表：

| 項目 | 要求 |
|---|---|
| 語氣 | 祈使句（add / fix / remove），不用過去式 |
| 開頭 | 小寫 |
| 結尾 | 不加 `.` |
| 長度 | 整行 ≤ 72 字元 |

### Good Example
- 祈使句 `reject`、小寫開頭、句尾無句點、整行未超過 72 字元
```text
fix(auth): reject expired refresh token before issuing new one
```

### Bad Example
- 使用過去式 `Fixed`、大寫開頭、句尾有句點
```text
fix(auth): Fixed expired refresh token check.
```

### Bad Example
- 整行超過 72 字元，細節應移到 body
```text
feat(order): add coupon validation, stacking rules, expiry check and audit log for checkout
```

## Rule 2 - 一個 commit 只包含一個邏輯變更
- 一個 commit 能用一句 subject 完整描述
- 重構與行為變更分開 commit
- 格式化（formatter、空白調整）獨立成一個 commit

### Good Example
- 重構與修 bug 拆成兩個 commit，各自的 subject 都能完整描述內容
- 情境：修正折扣計算錯誤前，先把計算邏輯抽成獨立函式
  1. `refactor(cart): extract discount calculation into DiscountCalculator`
  2. `fix(cart): round discount to two decimals before applying`
- reviewer 可以先確認第 1 個 commit 行為不變，再單獨審查第 2 個 commit 的修正

### Good Example
- formatter 造成的大量 diff 獨立成一個 commit，不混進功能變更
- 情境：導入 Prettier 後新增搜尋功能
  1. `style: apply prettier to src/`（120 個檔案，只有格式變動）
  2. `feat(search): add keyword highlight in results`（3 個檔案）

### Bad Example
- 一個 commit 混了三件不相關的事，subject 只描述了其中一件
- 情境：commit `fix(cart): fix discount rounding` 的 diff 包含
  - 折扣四捨五入修正（3 行）
  - 整個 `cart/` 目錄的 formatter 變動（40 個檔案）
  - 順手把 `getUser` 改名為 `fetchUser`（12 個檔案）
- reviewer 很難從 50 多個檔案中找出真正的修正；revert 時也會一併撤銷改名與格式化
