# 目標 Skill 的定位判準

## Rule 1 - 以使用者指定或對話已確立的 Skill 為目標
- 使用者明確指定目標時，以該指定為準；沒有重新指定時，可沿用對話中已明確確立的目標。
- 協助撰寫的 Skill 與被修改的 Skill 是不同角色，不能因剛載入某個輔助 Skill 就將它當成目標。

### Good Example
- 對話已有明確目標，這次請求延續同一項工作，不必要求使用者重複提供名稱或路徑。

```text
對話脈絡：正在撰寫 skill-derive-rule 的 SKILL.md，已知其所在位置。
使用者：「請為 Phase 1 步驟 2 進行 derive rule。」
判斷：目標仍是 skill-derive-rule，可沿用已知位置。
```

### Bad Example
- 把撰寫時使用的輔助 Skill 當成修改目標，忽略對話已確立的對象。

```text
對話脈絡：正在撰寫 skill-derive-rule，並使用 skill-form-sop 把關格式。
使用者：「請為 Phase 1 步驟 2 進行 derive rule。」
錯誤判斷：剛讀過 skill-form-sop，因此將它的 Phase 1 步驟 2 當成目標。
```

## Rule 2 - 唯一對應到既有的 SKILL.md 才判定能定位
- 目標資訊須能對應到一份確實存在的 SKILL.md。可依使用者提供的位置、可用 Skill 清單或已知專案資訊確認，不要求使用者一律提供絕對路徑。
- 沒有對應檔案，或有多個候選且現有資訊無法區分時，判定「不能」，由後續 ASK 取得缺少的資訊。
- 不能只憑名稱拼出未確認的路徑，或任選一個同名候選後判定「能」。

### Good Example
- 使用者只提供名稱，但現有資訊已能唯一對應到實際檔案，因此可以繼續。

```text
使用者指定：plan-with-class-diagram。
可用 Skill 清單中的位置：/workspace/skills/plan-with-class-diagram/SKILL.md。
檔案狀態：該位置確實存在 SKILL.md，沒有未釐清的同名候選。
判斷：能定位，接著讀取這份檔案。
```

### Bad Example
- 同名候選尚未區分，不能把搜尋順序當成使用者的選擇。

```text
使用者指定：review。
候選一：/workspace/team-a/skills/review/SKILL.md。
候選二：/workspace/team-b/skills/review/SKILL.md。
對話中沒有指定團隊或專案。
錯誤判斷：候選一先被找到，所以判定能定位並使用候選一。
```

## Rule 3 - 此處只判斷目標檔案是否可定位
- 這個 CHECK 不以 Phase、步驟或新增規則是否明確作為通過條件。
- 檔案可定位時，先進入讀取既有流程的步驟；要補強的步驟是否唯一，由後續的 CHECK 判斷。

### Good Example
- 檔案位置已確定，即使步驟描述還不明確，也應先讀取流程，再由對應的 CHECK 處理。

```text
已知目標：/workspace/skills/plan-with-class-diagram/SKILL.md，檔案存在。
使用者：「幫這個 Skill 的檢查步驟補上規則。」
判斷：能定位目標檔案。
後續：讀取既有流程；若其中有多個 CHECK，再釐清使用者指定哪一步。
```

### Bad Example
- 把規則內容是否充分混入檔案定位，導致已知目標被誤判為無法定位。

```text
已知目標：/workspace/skills/plan-with-class-diagram/SKILL.md，檔案存在。
使用者已指定 Phase 1 步驟 5，但只說「需要更多規則」。
錯誤判斷：尚未提供具體規則，所以不能定位目標 Skill，要求使用者重新提供檔案路徑。
```
