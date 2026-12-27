# Agent Skills

給 Codex 和 Claude Code 共用的繁體中文 Skills。每套的入口是 `skills/<name>/SKILL.md`，相關規則、範例、腳本和測試放在同一套件內。

## 從任務選擇 Skill

### 產品設計與軟體開發

| 想做的事 | Skill |
| --- | --- |
| 釐清需求、比較方案，設計小規模驗證 | [double-diamond-principle](skills/double-diamond-principle/SKILL.md) |
| 找出功能入口、呼叫路徑與測試，建立程式碼地圖 | [repo-code-map](skills/repo-code-map/SKILL.md) |
| 在實作前用 Mermaid 類別圖討論設計 | [plan-with-class-diagram](skills/plan-with-class-diagram/SKILL.md) |
| 拆分能逐步整合到主幹的變更，規劃發布 | [trunk-based-development](skills/trunk-based-development/SKILL.md) |
| 依實際差異與專案慣例撰寫或審查提交訊息 | [git-conventional-commit](skills/git-conventional-commit/SKILL.md) |

試用範例

> 用 repo-code-map 追蹤「建立訂單」從接收請求到寫入資料庫的路徑，列出相關測試與檔案位置。先回報結果，保留現有檔案。

### 編寫與維護 Skills

從零定義流程，用 [skill-form-sop](skills/skill-form-sop/SKILL.md) 整理步驟和分支。有了流程之後，按工作類型選擇下表的工具。

| 要處理的內容 | 直接撰寫或修改 | 從既有流程抽出並接回原步驟 |
| --- | --- | --- |
| 可判斷的規則與正反例 | [skill-form-rule](skills/skill-form-rule/SKILL.md) | [skill-derive-rule](skills/skill-derive-rule/SKILL.md) |
| 能重複執行的 Python 腳本 | [skill-form-script](skills/skill-form-script/SKILL.md) | [skill-derive-script](skills/skill-derive-script/SKILL.md) |
| 可重用的樣板與完整範例 | [skill-form-template](skills/skill-form-template/SKILL.md) | [skill-derive-template](skills/skill-derive-template/SKILL.md) |

`skill-derive-*` 會讀取同層的 `skill-form-sop` 和對應的 `skill-form-*`。若要使用全部三種抽取流程，請將這七套一起安裝，保留原目錄名稱。

## 在同一台 Mac 共用一份 Skills

以下是手動安裝流程。單純 clone 倉庫不會變更現有安裝。

1. 選定已檢查過的 Git 版本，用 `git rev-parse HEAD` 記下完整 commit ID。從該版本匯出 `skills/` 到獨立目錄，例如 `~/.local/share/agent-skills/releases/<commit>/skills/`。這樣在工作區修改草稿時，已安裝的版本仍然可用。
2. 逐一檢查兩個工具的同名入口。若已有資料夾、連結或其他位置的同名 Skill，先比對與備份，避免覆寫或重複載入。
3. 針對選用的每套 Skill，在 [Codex](https://learn.chatgpt.com/docs/build-skills) 與 [Claude Code](https://code.claude.com/docs/en/skills) 的個人目錄各建一個符號連結，指向同一份套件。以 `repo-code-map` 為例，兩個入口如下。

   ```text
   ~/.agents/skills/repo-code-map  ──┐
                                     ├──→ ~/.local/share/agent-skills/releases/<commit>/skills/repo-code-map
   ~/.claude/skills/repo-code-map  ──┘
   ```

4. 在兩個工具各開一個新對話，指定同一套 Skill，核對讀到的 `SKILL.md` 與試用結果。更新時先建立新版本，保留舊目錄，以便將連結切回。換機時依保存的 commit ID 與套件清單重建連結。

類別圖功能另有執行需求。[產生 PNG](skills/plan-with-class-diagram/references/class-diagram-image.md) 需要 Python 3.9 以上及 Chrome、Edge 或 Chromium，首次執行會下載 Mermaid。[分析 Java 類別](skills/plan-with-class-diagram/references/java-class-graph.md) 使用 Python 3.10 以上及 `uv`，請保留腳本旁的 `.py.lock`。

## 維護與授權

修改套件前請閱讀[維護指南](AGENTS.md)。本倉庫目前未為原創內容指定開源授權。引用與改寫的內容見[第三方來源與授權](THIRD_PARTY_NOTICES.md)。
