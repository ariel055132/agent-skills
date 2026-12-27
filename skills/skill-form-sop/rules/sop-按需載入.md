# 按需載入

## Rule 1 - 規則內容放在 rules 檔，由 READ 步驟按需載入
- rules 檔不會自動載入，只有 SOP 的 READ 步驟點名時才會讀進 context
- SKILL.md 在 skill 啟用時整份載入，寫在 SOP 步驟裡的內容每次都會佔用 context
- 需要說明或附 Example 的規則放進 rules 檔；一句話就能說清的判斷條件可以直接寫在步驟裡

### Good Example
- SOP 步驟只寫流程，詳細的撰寫規則放在 rules 檔，到撰寫前才讀
```markdown
1. **READ** `rules/sop-撰寫規則.md` → 撰寫要求
2. **WRITE** 目標 Skill 的 SKILL.md 的 `# SOP` 區段 → SOP 草稿
```

### Good Example
- 判斷條件只有一句話，直接寫在 CHECK 裡，不需要另開 rules 檔
```markdown
2. **CHECK** 規則素材是否足以寫出每條 Rule 的描述與具體情境
   - 足夠 → Phase 2 步驟 1
   - 不足 → Phase 1 步驟 3
```

### Bad Example
- 整份撰寫規則寫在 WRITE 步驟底下；skill 一啟用就全部載入，連 Phase 1 用不到時也佔著 context
```markdown
2. **WRITE** 目標 Skill 的 SKILL.md 的 `# SOP` 區段 → SOP 草稿
   - 動詞只能用 READ、THINK、WRITE、ASK、CHECK、DELEGATE
   - READ 寫明讀什麼；THINK 寫明要回答的問題；WRITE 寫明寫到哪、寫什麼
   - CHECK 的分支互斥且涵蓋所有情況，每個分支以 `→ Phase N 步驟 M` 結尾
   - 每條路徑都抵達 `→ 本流程完成`，每個迴圈都有離開條件
```

## Rule 2 - 只有 READ 步驟點名 rules 檔
- rules 檔的路徑或檔名只出現在讀取它的 READ 步驟
- 之後的步驟用該 READ 的產出名稱指稱
- 理由：AI 看到檔名會以為這一步要讀取，載入時機就不明確

### Good Example
- 讀取時點名一次，之後的 CHECK 只用產出名稱「格式要求」
```markdown
## Phase 2：撰寫
1. **READ** `rules/RuleFile-格式規範.md` → 格式要求
2. **WRITE** 目標檔案 → 草稿

## Phase 3：驗證
1. **CHECK** 草稿是否符合格式要求
```

### Bad Example
- THINK 和 CHECK 都點名〈RuleFile-格式規範〉，AI 無法判斷這兩步要不要重新讀檔
```markdown
2. **THINK** 依〈RuleFile-格式規範〉的顆粒度，規則素材要拆成哪幾條 Rule → Rule 清單
...
1. **CHECK** 草稿是否符合〈RuleFile-格式規範〉的範本與顆粒度
```

## Rule 3 - 檔案在第一個需要它的步驟才讀
- 適用於 rules 檔，以及目標 Skill 的檔案、專案檔案等其他會讀進 context 的檔案
- 讀取檔案的 READ 步驟，放在第一個用到它的步驟之前
- 不提前讀取後面才用到的檔案，也不晚於第一個用到它的步驟
- 只在部分情況才需要的檔案，用 CHECK 分支決定是否讀取

### Good Example
- Phase 1 只讀判斷素材需要的內容；格式規範到撰寫前才讀
```markdown
## Phase 1：釐清規則素材
1. **READ** 使用者的規則描述、目標檔案（修改既有檔案時）→ 規則素材
...
## Phase 2：撰寫
1. **READ** `rules/RuleFile-格式規範.md` → 格式要求
```

### Good Example
- 載入相關的規則只有在目標 Skill 有 rules 檔時才用得到，由 CHECK 決定是否讀取
```markdown
2. **CHECK** 目標 Skill 是否有 rules 檔，或流程描述中要讀取 rules 檔
   - 有 → Phase 2 步驟 3
   - 沒有 → Phase 2 步驟 4
3. **READ** `rules/sop-按需載入.md` → 載入要求
4. **WRITE** 目標 Skill 的 SKILL.md 的 `# SOP` 區段 → SOP 草稿
```

### Bad Example
- Phase 1 只需判斷素材夠不夠，卻提早讀了撰寫時才用到的格式規範
```markdown
## Phase 1：釐清規則素材
1. **READ** `rules/RuleFile-格式規範.md`、使用者的規則描述 → 格式規範與規則素材
```

### Bad Example
- 撰寫時就要遵守的檢查項目，到寫完後的 Phase 3 才讀，撰寫當下看不到
```markdown
## Phase 2：撰寫 SOP
1. **READ** `rules/sop-動詞表.md` → 動詞定義
2. **WRITE** 目標 Skill 的 SKILL.md 的 `# SOP` 區段 → SOP 草稿

## Phase 3：驗證
1. **READ** `rules/sop-檢查清單.md` → 檢查項目
```

### Bad Example
- 目標 Skill 的 `rules/` 檔案清單到 Phase 2 的 CHECK 才用到，卻在 Phase 1 判斷素材時就讀進來
```markdown
## Phase 1：釐清流程
1. **READ** `rules/sop-流程素材.md`、使用者的流程描述、目標 Skill 既有的 SKILL.md 與 `rules/` 檔案清單 → 判斷標準、流程描述與 rules 檔清單
...
## Phase 2：撰寫 SOP
...
2. **CHECK** 目標 Skill 是否有 rules 檔
```

## Rule 4 - READ 不讀內容重複或用不到的檔案
- 每個被讀的檔案都要提供這一步需要、且其他檔案沒有的資訊
- 給人看的範例、與規範內容重複的示範，不放進 READ

### Good Example
- 格式規範已包含撰寫與驗證所需的全部要求，只讀這一份
```markdown
1. **READ** `rules/RuleFile-格式規範.md` → 格式要求
```

### Bad Example
- 範例檔只是把格式規範套在另一個主題上，沒有新的要求，讀進來只佔 context
```markdown
1. **READ** `rules/RuleFile-格式規範.md`、`rules/RuleFile-範例.md` → 格式要求與完整示範
```

## Rule 5 - rules/ 底下每個檔案都至少被一個 READ 步驟讀取
- 沒有任何步驟讀取的檔案永遠不會載入，留在 rules/ 只會造成誤解
- 發現沒被讀取的檔案時，補上讀取它的 READ 步驟，或把它移出 rules/

### Good Example
- 每個檔案都對應到讀取它的步驟
```text
rules/
├── sop-流程素材.md   ← Phase 1 步驟 1 讀取
├── sop-撰寫規則.md   ← Phase 2 步驟 1 讀取
└── sop-按需載入.md   ← Phase 2 步驟 3 讀取
```

### Bad Example
- `RuleFile-範例.md` 沒有任何步驟讀取
```text
rules/
├── RuleFile-格式規範.md   ← Phase 2 步驟 1 讀取
└── RuleFile-範例.md       ← 沒有任何步驟讀取
```

## Rule 6 - SOP 中的其他名詞不和 rules 檔檔名中的名詞相同
- 要撰寫的目標、使用者提供的素材、READ 的產出名稱，都不使用 rules 檔檔名中的名詞
- 理由：同一個詞同時指「要讀的 rules 檔」和其他東西，AI 分不清哪一步要讀取

### Good Example
- 要寫的檔案叫「目標檔案」，產出叫「格式要求」，都不和檔名中的 RuleFile、格式規範相同
```markdown
1. **READ** `rules/RuleFile-格式規範.md` → 格式要求
2. **WRITE** 目標檔案 → 草稿
```

### Bad Example
- 「RuleFile」同時指要寫的檔案和 `RuleFile-格式規範.md`
```markdown
1. **READ** `rules/RuleFile-格式規範.md` → 格式規範
2. **WRITE** 目標 RuleFile → RuleFile 草稿
```

### Bad Example
- 「流程素材」同時是 rules 檔名和使用者提供的資料，CHECK 時 AI 不確定要判斷的是哪一個
```markdown
1. **READ** `rules/sop-流程素材.md`、使用者的流程描述 → 判斷標準與流程素材
2. **CHECK** 流程素材是否足以撰寫 SOP
```
