# SOP 撰寫規則

## Rule 1 - Phase 標題描述該 Phase 的里程碑
- 格式為 `## Phase N：<標題>`，N 從 1 開始連續編號
- 標題描述該 Phase 結束時達成的里程碑

### Good Example
- 看標題就知道每個 Phase 要達成什麼
```markdown
## Phase 1：釐清流程
## Phase 2：撰寫 SOP
## Phase 3：驗證
```

### Bad Example
- 標題只有編號或籠統詞，看不出里程碑；格式也不一致
```markdown
## Phase 1
## Phase 2 - 處理
## 第三階段：其他
```

## Rule 2 - 每個步驟恰好一個出自動詞表的粗體動詞
- 動詞只能使用下表六個
- 需要第二個動詞才說得清楚的步驟，就拆成兩步

| 動詞 | 用途 | 步驟中必須寫明 |
|---|---|---|
| READ | 取得資訊：讀檔、讀使用者訊息、讀既有輸出；不改變任何狀態 | 讀什麼 |
| THINK | 內部推理、設計、決策；不對外輸出 | 要回答的問題 |
| WRITE | 產生外部可見的結果：寫檔或回覆使用者 | 寫到哪、寫什麼 |
| ASK | 向呼叫者提問並等待；受委派時先向委派方取得缺項 | 問什麼、答覆後前往何處 |
| CHECK | 依條件分支 | 判斷條件、每個分支的跳轉目標 |
| DELEGATE | 把這一步交給 script、指令、其他 Skill 或 subagent | 交給誰、拿回什麼 |

### Good Example
- 讀取與判斷拆成兩步，每步只有一個動詞
```markdown
1. **READ** 使用者的流程描述 → 流程描述
2. **CHECK** 流程描述是否足以撰寫 SOP
   - 足夠 → Phase 2 步驟 1
   - 不足 → Phase 1 步驟 3
```

### Bad Example
- 一步同時做了讀取與判斷兩件事
```markdown
1. **READ** 使用者的流程描述並判斷是否足夠 → 判斷結果
```

### Bad Example
- `分析` 不在動詞表中
```markdown
2. **分析** 使用者需求 → 需求摘要
```

## Rule 3 - 非 CHECK 的步驟以 `→ <產出>` 結尾
- READ、THINK、WRITE、DELEGATE 的產出寫這一步得到什麼
- ASK 的產出寫明取得答覆後前往何處

### Good Example
- READ 寫明得到什麼，ASK 寫明答覆後回到哪一步
```markdown
1. **READ** 使用者的流程描述 → 流程描述
3. **ASK** 使用者缺少的流程資訊 → 取得答案後回到 Phase 1 步驟 2
```

### Bad Example
- WRITE 沒有產出；ASK 沒寫答覆後去哪裡
```markdown
2. **WRITE** 目標 Skill 的 SKILL.md
3. **ASK** 使用者缺少的流程資訊
```

## Rule 4 - CHECK 的分支互斥且涵蓋所有情況
- 每種結果只會落入一個分支，所有分支合起來涵蓋全部結果
- 每個分支以 `→ Phase N 步驟 M` 指向目標

### Good Example
- 「符合」與「不符合」互為補集，且都有跳轉目標
```markdown
1. **CHECK** SOP 草稿是否符合撰寫要求
   - 符合 → Phase 3 步驟 2
   - 不符合 → Phase 2 步驟 2
```

### Bad Example
- 「大部分符合」與「有不符合」重疊；第二個分支沒有跳轉目標
```markdown
1. **CHECK** SOP 草稿是否符合撰寫要求
   - 大部分符合 → Phase 3 步驟 2
   - 有不符合 → 修正後再檢查
```

## Rule 5 - 所有跳轉目標都存在
- `→ Phase N 步驟 M` 指向的 Phase 與步驟都必須存在
- 增刪步驟後，重新核對所有跳轉

### Good Example
- Phase 2 有步驟 1、2，CHECK 指向的步驟 2 存在
```markdown
## Phase 2：撰寫 SOP
1. **READ** `rules/sop-撰寫規則.md` → 撰寫要求
2. **WRITE** 目標 Skill 的 SKILL.md 的 `# SOP` 區段 → SOP 草稿

## Phase 3：驗證
1. **CHECK** SOP 草稿是否符合撰寫要求
   - 符合 → Phase 3 步驟 2
   - 不符合 → Phase 2 步驟 2
```

### Bad Example
- Phase 2 刪掉一步後只剩兩步，CHECK 仍指向不存在的 Phase 2 步驟 3
```markdown
## Phase 2：撰寫 SOP
1. **READ** `rules/sop-撰寫規則.md` → 撰寫要求
2. **WRITE** 目標 Skill 的 SKILL.md 的 `# SOP` 區段 → SOP 草稿

## Phase 3：驗證
1. **CHECK** SOP 草稿是否符合撰寫要求
   - 符合 → Phase 3 步驟 2
   - 不符合 → Phase 2 步驟 3
```

## Rule 6 - 每條路徑都抵達 `→ 本流程完成`，每個迴圈都有離開條件
- 從 Phase 1 步驟 1 出發，不論走哪個分支，最後都抵達以 `→ 本流程完成` 結尾的步驟
- 每個迴圈中至少有一個 CHECK 分支能跳出迴圈

### Good Example
- ASK 迴圈在流程描述足夠時跳出
```markdown
2. **CHECK** 流程描述是否足以撰寫 SOP
   - 足夠 → Phase 2 步驟 1
   - 不足 → Phase 1 步驟 3
3. **ASK** 使用者缺少的流程資訊 → 取得答案後回到 Phase 1 步驟 2
```

### Bad Example
- 兩個分支都回到 Phase 2，迴圈沒有出口，也到不了本流程完成
```markdown
## Phase 3：驗證
1. **CHECK** 測試是否通過
   - 通過 → Phase 2 步驟 1
   - 未通過 → Phase 2 步驟 2
```

## Rule 7 - 每個 Phase 只收斂到一個里程碑產出
- 一個 Phase 結束時只得到一個里程碑
- 出現第二個里程碑時，切成新的 Phase

### Good Example
- Phase 只收斂到「SOP 草稿」一個里程碑；驗證放在下一個 Phase
```markdown
## Phase 2：撰寫 SOP
1. **READ** `rules/sop-撰寫規則.md` → 撰寫要求
2. **WRITE** 目標 Skill 的 SKILL.md 的 `# SOP` 區段 → SOP 草稿
```

### Bad Example
- 同一個 Phase 先產出需求文件，又產出程式碼，兩個里程碑擠在一起
```markdown
## Phase 1：需求與實作
1. **WRITE** `docs/spec.md` → 需求文件
2. **WRITE** `src/` 底下的程式碼 → 可執行的功能
```

## Rule 8 - 依本次目標行為判定保留與重設範圍
- 沿用符合本次流程描述與有效需求的內容；已確立的重構範圍可以刪除、合併、搬移或替換流程，不以既有格式合規或改動行數作為保留理由。
- 仍有效的能力與契約外行為繼續保留。變更跳轉或責任後，按目標動作重新核對所有受影響入口，不讓被取代的舊假設透過其他路徑繼續生效。

### Good Example
- 改寫依據是已確立的目標與責任，能解除結構問題。
```text
重構約定：已知輸入由上游整理，下游只確認真正缺項。
即使兩套既有收集 Phase 都符合格式，仍可合併其重複責任，保留缺項詢問能力。
```

### Bad Example
- 格式通過卻阻止目標流程的必要重設。
```text
已確認重複蒐集是根因，卻因舊 Phase 編號與動詞都正確而全部保留，只加「不要重問」。
```
