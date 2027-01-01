# Python 專案的 Git 與 Codex Hooks

這套範本適用於使用 Git、uv 和專案根目錄 `.venv` 的 Python 專案。以下指令可在 macOS 的 fish、Zsh 或 Bash 執行。請先準備 Git、uv 和 Python 3.11 以上。要使用編輯後檢查，另需 Codex CLI，並讓 Hook 能執行 `git` 和 `python3`（3.9 以上）。

## 第一次加入專案

要從零開始，先切換到 `agent-skills` 的上層目錄，再執行以下指令。範例使用已安裝的 Python 3.13，可替換為專案的版本。已有 Git 和 `pyproject.toml` 的專案略過這段。

```sh
mkdir demo-python
cd demo-python
git init
uv init --bare --python 3.13 --no-python-downloads
```

在新專案根目錄執行下列指令。假設 `agent-skills` 和新專案位於同一層，請按實際位置調整來源路徑。首次安裝需要套件來源或已有的 uv 快取。兩個 Hook 都沿用目標專案的 Ruff 設定，不會替換 `pyproject.toml` 裡的格式規範。

| 用途 | 範本檔案 | 複製到新專案的位置 |
| --- | --- | --- |
| Git 提交前檢查 | [pre-commit 設定](python/.pre-commit-config.yaml) | `.pre-commit-config.yaml` |
| Codex 編輯後檢查 | [事件設定](python/.codex/hooks.json) | `.codex/hooks.json` |
| 找出本次編輯的檔案並執行 Ruff | [Python 腳本](python/.codex/ruff_after_edit.py) | `.codex/ruff_after_edit.py` |

**已有設定時先比對。** `cp -n` 會略過同名檔案。保留既有的開發依賴約束，將缺少的 Ruff 項目合併到 `repos`，把 `ruff-check` 放在 `ruff-format` 前。將事件合併到 `hooks.PostToolUse`，檢查 `.codex/config.toml` 是否已宣告相同指令，避免執行兩次。若專案指定了 `core.hooksPath`，先確認原有 Git Hook 管理方式。

```sh
uv add --dev 'pre-commit>=4.4,<5' 'ruff>=0.11,<1'
mkdir -p .codex
cp -n ../agent-skills/templates/hooks/python/.pre-commit-config.yaml .
cp -n ../agent-skills/templates/hooks/python/.codex/hooks.json .codex/
cp -n ../agent-skills/templates/hooks/python/.codex/ruff_after_edit.py .codex/
uv run --no-sync pre-commit install
```

## 驗證是否觸發

在可丟棄的測試專案操作，以下步驟無須建立 commit。

1. 在專案根目錄執行 `codex`，確認信任此專案。檢閱上表的事件設定及腳本後，在 `/hooks` 選擇 `PostToolUse`，確認 `Checking edited Python files with Ruff` 的指令後信任它。
2. 在 Codex 輸入「只用 `apply_patch` 新增 `hook_demo.py`，第一行寫 `import os`，第二行寫 `value=  1`。不要手動執行 Ruff 或修正 lint 問題。」檔案應自動排版為 `value = 1`，保留 import。使用 Ruff 預設規則時，Codex 會收到 `F401`。
3. 在終端機執行下列指令。在預設規則下，第一次檢查會移除未使用的 import，並顯示 `Failed`，表示需要你確認修改。

```sh
git add -- hook_demo.py
uv run --no-sync pre-commit run
git diff -- hook_demo.py
```

確認 `git diff` 只有預期的修正後，重新暫存並執行第二輪檢查，兩項結果都應為 `Passed`。

```sh
git add -- hook_demo.py
uv run --no-sync pre-commit run
```

平常直接執行 `git commit` 就會觸發 Git Hook。若檔案只暫存了一部分，請用 `git add -p` 選擇要保留的修正，再用 `git diff --cached` 核對。兩個 Hook 都不會替你暫存、提交或執行 pytest。

## 重新安裝與更新

- **專案維護者**　將上表三個檔案、`pyproject.toml` 和 `uv.lock` 一起納入版本控制。檢查忽略規則是否擋住 `.codex/`，只加入要共用的設定與腳本，保留個人設定、信任紀錄、`.venv/` 和快取在本機。
- **使用已含範本的專案**　每份新 clone 在根目錄執行下列指令。使用 Codex 時確認專案及 Hook 的信任狀態，無須再複製範本。

```sh
uv sync --locked --no-python-downloads
uv run --no-sync pre-commit install
```

- **更新範本**　從 `agent-skills` 拉取更新不會改動其他專案。逐檔比對後合併需要的變更，重跑上述驗證。Hook 定義變更後請重新檢閱信任狀態，腳本變更也請檢查內容。

## 沒有觸發時

- **Codex**　請從目標專案開啟新對話。此 Hook 只處理 `apply_patch` 成功新增、修改或搬移的 `.py`、`.pyi`，不處理 Shell 寫檔或 IDE 存檔。它會排版整份受影響檔案，略過專案外路徑、符號連結及硬連結。若需排除產生的檔案，請沿用專案的 Ruff 排除設定。
- **Git**　確認已執行 `pre-commit install`，且 Git 能找到 `uv`。沒有暫存 Python 檔案時顯示 `Skipped` 屬正常行為。若找不到 Ruff 或鎖定檔已更新，重新執行 `uv sync --locked --no-python-downloads`。

參考 [Codex Hooks](https://learn.chatgpt.com/docs/hooks)、[pre-commit](https://pre-commit.com/) 及 [Ruff 整合說明](https://docs.astral.sh/ruff/integrations/)。
