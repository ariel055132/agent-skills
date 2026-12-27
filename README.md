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

這份倉庫就是本機使用的版本。安裝工具依 [skills.txt](skills.txt) 逐套建立直接連結，兩個入口會讀取同一份檔案。編輯檔案、切換分支或更新倉庫都會改變下次讀取的內容，未提交的草稿也會生效。

```text
~/.agents/skills/repo-code-map  ──┐
                                  ├──→ <repo>/skills/repo-code-map
~/.claude/skills/repo-code-map  ──┘
```

### 新 Mac 安裝與換機還原

需要 Git、Python 3.9 以上與兩個工具預設的個人 Skills 目錄。安裝腳本只使用 Python 標準函式庫。先選好長期存放倉庫的位置，避免日後搬動造成連結失效。

```sh
git clone https://github.com/ariel055132/agent-skills.git
cd agent-skills
python3 scripts/skills.py plan
python3 scripts/skills.py install
python3 scripts/skills.py check
```

若已有本機倉庫，直接在根目錄執行最後三行。換機前先確認所需修改已推送，並記下 `git rev-parse HEAD`。要還原特定版本，可在安裝前用 `git switch --detach <commit>` 選擇含安裝工具的已驗收版本。Git 的本機信箱設定、其他 Skills 和各平台的登入狀態需另外處理。

`check` 會核對套件入口、同層引用和兩端的符號連結。接著在 [Codex](https://learn.chatgpt.com/docs/build-skills) 與 [Claude Code](https://code.claude.com/docs/en/skills) 各開一個新對話，指定 `repo-code-map` 並比對讀取的 `SKILL.md` 路徑。若清單仍舊，重新啟動 Codex，或在 Claude Code 執行 `/reload-skills`。

### 已安裝同名 Skills

一般安裝遇到同名資料夾或其他連結會停止。若要接管舊安裝，請先結束正在改寫 Skills 的工作，預覽後再執行遷移。

```sh
python3 scripts/skills.py plan --migrate
python3 scripts/skills.py install --migrate
```

- 工具會比對檔案、子目錄與執行位元。遇到內容差異、套件內的連結或未知的同名連結，請先在倉庫外備份並釐清差異。
- 舊的實體套件與原先從 Claude 指向 `~/.agents/skills/` 的連結會移入 `~/.local/share/agent-skills/backups/<id>/`。工具也會檢查 `~/.codex/skills/` 的同名舊套件，避免重複載入。舊目錄與備份區須在同一檔案系統。
- 安裝失敗時會嘗試自動還原。若安裝中斷或想復原，從原本的倉庫位置執行 `python3 scripts/skills.py rollback <id>`，將 `<id>` 換成安裝時印出的備份目錄名稱。多次安裝請由新到舊還原。這只還原入口和搬走的原始套件，保留工作區修改。

### 日常更新

- **修改現有套件**　直接編輯 `skills/<name>/`，測試後再提交與推送。要隔離實驗，請在另一個 Git worktree 開發。
- **同步另一台 Mac**　先檢查 `git status`，確認工作區乾淨後執行 `git pull --ff-only`，再執行 `python3 scripts/skills.py install`。正確的入口會沿用。
- **新增套件**　將目錄名稱加到 `skills.txt`，執行 `plan` 和 `install`。更名或移除套件前先核對舊連結，工具會回報仍指向本倉庫的清單外入口，保留它們供人工核對。
- **驗證工具**　在倉庫根目錄執行 `python3 -B -m unittest discover -s tests -v`。測試會建立暫存家目錄。

### 選用的類別圖功能

類別圖功能另有執行需求。[產生 PNG](skills/plan-with-class-diagram/references/class-diagram-image.md) 需要 Python 3.9 以上及 Chrome、Edge 或 Chromium，首次執行會下載 Mermaid。[分析 Java 類別](skills/plan-with-class-diagram/references/java-class-graph.md) 使用 Python 3.10 以上及 `uv`，請保留腳本旁的 `.py.lock`。

## 維護與授權

修改套件前請閱讀[維護指南](AGENTS.md)。本倉庫目前未為原創內容指定開源授權。引用與改寫的內容見[第三方來源與授權](THIRD_PARTY_NOTICES.md)。
