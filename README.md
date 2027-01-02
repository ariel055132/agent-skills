# Agent Skills

給 Codex 和 Claude Code 共用的繁體中文 Skills。每套的入口是 `skills/<name>/SKILL.md`，相關規則、範例、腳本和測試放在同一套件內。

## 從任務選擇 Skill

### 產品設計與軟體開發

| 想做的事 | Skill |
| --- | --- |
| 釐清需求、比較方案，設計小規模驗證 | [double-diamond-principle](skills/double-diamond-principle/SKILL.md) |
| 用 BDD 帶領或接續軟體交付，從需求範例、規格審查到自動化測試、實作與驗收 | [bdd-delivery](skills/bdd-delivery/SKILL.md) |
| 找出功能入口、呼叫路徑與測試，建立程式碼地圖 | [repo-code-map](skills/repo-code-map/SKILL.md) |
| 在實作前用 Mermaid 類別圖討論設計 | [plan-with-class-diagram](skills/plan-with-class-diagram/SKILL.md) |
| 拆分能逐步整合到主幹的變更，規劃發布 | [trunk-based-development](skills/trunk-based-development/SKILL.md) |
| 審查 Java 與 Spring Boot 變更，找出缺陷並提出最小修正與驗證方式 | [java-spring-review](skills/java-spring-review/SKILL.md) |
| 依實際差異與專案慣例撰寫或審查提交訊息 | [git-conventional-commit](skills/git-conventional-commit/SKILL.md) |

試用範例

> 用 repo-code-map 追蹤「建立訂單」從接收請求到寫入資料庫的路徑，列出相關測試與檔案位置。先回報結果，保留現有檔案。

### 編寫與維護 Skills

要新建或改善一套 Skill，從 [skill-engineering](skills/skill-engineering/SKILL.md) 開始。它會整理方案，取得核准後在私人副本製作與驗收，再交給 [skill-repository-management](skills/skill-repository-management/SKILL.md) 審查公開內容、更新倉庫、安裝並查驗兩端。管理端只暫存可分離的本次差異，交由 [git-conventional-commit](skills/git-conventional-commit/SKILL.md) 擬提交訊息。Commit 和 Push 由你執行。

> 幫我建立一套 release-note-review Skill，檢查更新說明是否交代影響範圍和驗證方法。先給我看方案。

只想確認能否公開或檢查安裝時，可直接指定管理端。改善現有 Skill 時只使用目前對話和你明確提供的材料。公開範例採用合成資料，私人工作目錄與備份留在倉庫外。

若只需要其中一個製作步驟，用 [skill-form-sop](skills/skill-form-sop/SKILL.md) 整理步驟和分支。有了流程之後，按工作類型選擇下表的工具。

| 要處理的內容 | 直接撰寫或修改 | 從既有流程抽出並接回原步驟 |
| --- | --- | --- |
| 可判斷的規則與正反例 | [skill-form-rule](skills/skill-form-rule/SKILL.md) | [skill-derive-rule](skills/skill-derive-rule/SKILL.md) |
| 能重複執行的 Python 腳本 | [skill-form-script](skills/skill-form-script/SKILL.md) | [skill-derive-script](skills/skill-derive-script/SKILL.md) |
| 可重用的樣板與完整範例 | [skill-form-template](skills/skill-form-template/SKILL.md) | [skill-derive-template](skills/skill-derive-template/SKILL.md) |

`skill-derive-*` 會讀取同層的 `skill-form-sop` 和對應的 `skill-form-*`。若要使用全部三種抽取流程，請將這七套一起安裝，保留原目錄名稱。

## Codex 個人全域規則

將選用的範本全文依下列順序追加至工作電腦的 `~/.codex/AGENTS.md`，保留既有規則。若已設定 `CODEX_HOME`，使用該目錄下的 `AGENTS.md`。若已套用部分範本，只需補上尚未加入的段落，避免重複。

1. [開發前規劃](templates/codex/global/AGENTS.pre-development-planning.md)決定哪些變更要先提計畫，等你確認後才實作。這項規則不會自動切換介面的 Plan Mode。
2. [持續改善](templates/codex/global/AGENTS.continuous-improvement.md)讓 Codex 從錯誤中提出規則，經你確認後才更新指定檔案。
3. [開發流程自動化](templates/codex/global/AGENTS.workflow-automation.md)搭配第一段使用。需要先提計畫時，子代理在實作前分析、實作後獨立審查。所有完成的修改都附提交訊息草稿，遇到值得重用的流程時另提建議。
4. [開發環境隔離](templates/codex/global/AGENTS.environment-isolation.md)優先沿用專案既有的隔離機制。新專案可使用專屬虛擬環境、容器或本地套件管理工具。只有在你明確要求時，才會全域安裝依賴或修改全域套件與設定。

全域規則適用於各專案，測試指令與提交格式仍依專案規範。套用後，在有退款功能的專案開啟新的 Codex 對話，試著問「只做規劃。我要調整退款金額的捨入方式，請列出受影響的路徑和驗收情境。」主代理應委派子代理做唯讀分析，交付計畫後停下，不改檔、不附提交草稿。若環境無法啟動子代理，應說明缺少的分析。

`scripts/skills.py` 不會安裝這些範本。倉庫根目錄的 [AGENTS.md](AGENTS.md) 是本倉庫的維護指南。

## Codex 專案規則

[開發前的 Git 分支管理](templates/codex/project/AGENTS.branch-management.md)適用於每個需求使用短期分支的專案。先依目標專案調整 `origin/main` 和 `codex/` 命名慣例，再將範例追加至該專案根目錄的 `AGENTS.md`，保留既有規則。`scripts/skills.py` 不會自動安裝這份範例。

從目標專案開啟新的 Codex 對話，試著問「只做分析。假設目前在 main，工作區乾淨，要修正 README 錯字，你會怎麼準備分支？」Codex 應說明如何從最新主幹建立分支，並保持 Git 狀態不變。

## Claude Code 專案審查規則

[審查規範範本](templates/claude/project/REVIEW.guidelines.md)提供七個章節。[SQL Generator 完整範例](templates/claude/project/REVIEW.guidelines.example.md)示範如何判斷批次寫入、失敗復原及測試斷言的風險。

1. 將範本複製到目標專案根目錄，命名為 `REVIEW.md`。若檔案已存在，先比對並合併需要的段落。
2. 依專案規格替換所有 `{{填位名稱}}`。同名填位使用相同內容，獨立成行的規則可填入多行 Markdown 清單或表格。以目標專案的資料、介面與測試契約為準。
3. 以一組已知錯誤及其修復版驗證審查結果。例如檔案應完整保留時，審查應指出只驗證檔案存在的缺口，恢復內容比對後不再重複回報。

Claude Code v2.1.333 起，內建的 [`/code-review`](https://code.claude.com/docs/en/code-review-local) 會讀取最近一次抓取的 `origin` 預設分支上的根目錄 `REVIEW.md`。合併規則並更新遠端追蹤資料後，可驗證內建審查是否套用規則。若要在合併前用自訂提示試跑，請明確提供可信任版本的規則。`scripts/skills.py` 不會安裝這些範本。

## 在新 Python 專案使用 Hooks

[Python 範本](templates/hooks/python/)提供兩種檢查，兩者共用目標專案 `.venv` 裡的 Ruff。

| 觸發時機 | 自動執行的工作 |
| --- | --- |
| Codex 透過 `apply_patch` 編輯 Python 檔案後 | `PostToolUse` 排版受影響的檔案並回報 lint 問題，保留暫時用不到的 import |
| 執行 `git commit` 前 | pre-commit 檢查已暫存的 Python 內容，套用 Ruff 安全修正與排版。有變更或錯誤時中止提交，讓你確認後再暫存 |

1. 在新專案根目錄按[安裝步驟](templates/hooks/README.md)加入 `pre-commit` 和 `ruff` 開發依賴，複製 `.pre-commit-config.yaml`、`.codex/hooks.json` 和 `.codex/ruff_after_edit.py`。已有設定時請先比對再合併。
2. 執行 `uv run --no-sync pre-commit install`，啟用這份 Git 工作副本的提交前檢查。
3. 從新專案啟動 Codex CLI，確認信任專案並檢閱腳本後在 `/hooks` 信任 `Checking edited Python files with Ruff`，再依[驗證範例](templates/hooks/README.md#驗證是否觸發)測試兩個 Hook。

範本由各專案複製後自行維護，`scripts/skills.py` 不會安裝或更新它們。重新 clone 已採用範本的專案時，只需[同步依賴並啟用本機 Hook](templates/hooks/README.md#重新安裝與更新)。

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
- **新增套件**　審查套件後，更新本頁與 `skills.txt`。例如在既有安裝上執行 `python3 scripts/skills.py plan --only sample-review`，確認後把 `plan` 換成 `install`，最後執行 `check`。請替換範例名稱。若其他套件也需要異動，限定安裝會整批停止。更名或移除套件前先核對舊連結，工具會回報仍指向本倉庫的清單外入口，保留它們供人工核對。
- **驗證工具**　在倉庫根目錄執行 `python3 -B -m unittest discover -s tests -v`。測試會建立暫存家目錄。另以 `python3 -B skills/skill-engineering/tests/test_scripts.py` 和 `python3 -B -m unittest discover -s skills/skill-repository-management/tests -v` 測試兩套工具。

### 選用的類別圖功能

類別圖功能另有執行需求。[產生 PNG](skills/plan-with-class-diagram/references/class-diagram-image.md) 需要 Python 3.9 以上及 Chrome、Edge 或 Chromium，首次執行會下載 Mermaid。[分析 Java 類別](skills/plan-with-class-diagram/references/java-class-graph.md) 使用 Python 3.10 以上及 `uv`，請保留腳本旁的 `.py.lock`。

## 維護與授權

修改套件前請閱讀[維護指南](AGENTS.md)。本倉庫目前未為原創內容指定開源授權。引用與改寫的內容見[第三方來源與授權](THIRD_PARTY_NOTICES.md)。
