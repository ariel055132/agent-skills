---
name: skill-derive-rule
description: 為已有 SOP 的 Skill 抽取、改寫或重新銜接步驟規則；委派 skill-form-rule 製作內容，依本次目標整合讀取與所有入口，支援既有規則的刪改、合併與替換。
---

# SOP

## Phase 1：定位展開目標

1. **READ** 使用者或委派方的需求、對話已確立的目標與處理範圍 → 目標資訊與規則需求
2. **READ** `rules/derive-入口辨識.md` → 定位標準
3. **CHECK** 依定位標準，是否能定位目標 Skill 的 SKILL.md
   - 能 → Phase 1 步驟 4
   - 不能 → Phase 1 步驟 6
4. **READ** 目標 Skill 的 SKILL.md → 既有流程
5. **CHECK** 是否能在既有流程中唯一定位要補強的步驟
   - 能 → Phase 2 步驟 1
   - 不能 → Phase 1 步驟 6
6. **ASK** 呼叫者無法由現有資訊取得的目標 Skill 或步驟資訊，受委派時先交回委派方 → 取得答案後回到 Phase 1 步驟 1

## Phase 2：確定處理方案

1. **READ** `rules/derive-展開前後.md`、目標 Skill 的 `rules/` 檔案清單 → 銜接要求與既有檔案清單
2. **CHECK** 是否有目標步驟已引用或清單中可能適用的規則檔
   - 有 → Phase 2 步驟 3
   - 沒有 → Phase 2 步驟 4
3. **READ** 候選檔案 → 候選內容
4. **THINK** 依銜接要求與本次目標，應沿用、新建、刪改、合併或替換哪些內容、是否需修改目標 SOP，以及受影響使用位置與範圍為何 → 處理方案

## Phase 3：產出規則檔

1. **DELEGATE** `skill-form-rule`（`../skill-form-rule/SKILL.md`），提供目標步驟、規則需求、有效要求與處理方案，完成約定的內容製作；符合本次目標者沿用，必要缺項先交回委派方 → 規則內容、檔案位置與檢查狀態
2. **CHECK** 規則內容是否已完成約定的必要檢查
   - 已完成 → Phase 3 步驟 3
   - 未完成 → Phase 5 步驟 3
3. **CHECK** 處理方案是否需要修改目標 SOP
   - 需要 → Phase 4 步驟 1
   - 不需要 → Phase 5 步驟 1

## Phase 4：完成 SOP 銜接

1. **READ** `../skill-form-sop/rules/sop-撰寫規則.md`、`../skill-form-sop/rules/sop-按需載入.md` → 撰寫要求與載入要求
2. **WRITE** 依處理方案、銜接要求、撰寫要求與載入要求，修改目標 Skill 的 SKILL.md，只調整本次規則影響的步驟與跳轉 → 已銜接的 SOP

## Phase 5：驗證

1. **CHECK** 規則內容與目標 SOP 是否符合處理方案、銜接要求，以及撰寫要求與載入要求（有讀取時）
   - 符合 → Phase 5 步驟 2
   - 不符合 → Phase 2 步驟 1
2. **WRITE** 向呼叫者交回規則檔位置、各 Rule 的處置摘要、目標步驟的修改前後（未改動時註明）與檢查結果；受委派時只完成本次子流程 → 本流程完成
3. **WRITE** 向呼叫者交回已產生的內容、待釐清或待檢查項目與恢復條件，不將未完成的資源接成已驗收流程 → 本流程完成
