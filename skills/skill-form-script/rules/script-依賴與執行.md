# 腳本的依賴宣告與執行方案

## Rule 1 - 以腳本內的 PEP 723 宣告作為直接依賴的唯一來源
- 每支可執行 `.py` 都提供一個 `# /// script` 區塊，包含 `requires-python` 與 `dependencies`；只用標準函式庫時，後者為空陣列。
- Python 版本依實際語法、標準函式庫與套件需求決定；PEP 723 本身不構成所有腳本都必須使用 Python 3.11 的理由。
- 宣告腳本直接使用的第三方發行套件名稱與有依據的版本限制；不從 import 名稱猜安裝名稱，也不另外維護相同用途的 requirements.txt 或 SKILL.md 套件清單。[格式依據](https://packaging.python.org/en/latest/specifications/inline-script-metadata/)

### Good Example
- 腳本需要 Python 3.10 的語法，且直接使用 packaging；執行需求隨程式一起交付。

```python
# /// script
# requires-python = ">=3.10"
# dependencies = ["packaging>=25,<26"]
# ///
```

### Bad Example
- 只把套件寫在作者環境的安裝筆記，目標機器無法從腳本得知需求。

```text
腳本 import PIL，沒有 metadata。
SKILL.md 寫「缺少時 pip install PIL」，作者實際安裝的是 Pillow。
```

## Rule 2 - 依重現需求決定是否鎖定完整依賴
- 一般腳本先維護 inline metadata；需要固定解析結果時，才在製作階段以 `uv lock --script` 產生相鄰的 `.py.lock` 並一起交付。
- 直接依賴使用 `==` 不代表間接依賴已鎖定。採用鎖定檔的執行指引使用 `--locked`，讓宣告與鎖定檔不一致時報錯；更新鎖定檔屬於維護變更，不在正常執行時默默重解。[鎖定方式](https://docs.astral.sh/uv/guides/scripts/#locking-dependencies)

### Good Example
- 驗收要求相同工具版本產生相同報表，因此鎖住完整解析結果。

```text
交付 render_report.py 與 render_report.py.lock。
一般執行使用 uv run --locked --script render_report.py。
修改 metadata 後，維護時重新產生 lock 並驗證，再一起交付。
```

### Bad Example
- 把直接版本釘選誤認成完整鎖定，卻沒有固定其相依套件。

```text
dependencies 只有某個套件的 == 版本。
交付說明仍宣稱「所有直接與間接依賴完全固定」。
```

## Rule 3 - 依宣告與工具能力選擇執行方式
- 只有標準函式庫、沒有相鄰 `.py.lock`，且無 uv 專用執行限制時，可以直接使用符合 `requires-python` 的 Python；直接執行不會自動檢查或安裝 metadata 所述需求。
- 有第三方依賴時優先使用 `uv run --script`。沒有 uv、也沒有 `.py.lock` 或 uv 專用設定時，才採用獨立 venv 與 pip 26 以上的 `--requirements-from-script`，安裝完成後以同一個 venv 的 Python 執行。[uv 腳本支援](https://docs.astral.sh/uv/guides/scripts/)、[pip 選項](https://pip.pypa.io/en/stable/cli/pip_install/#cmdoption-requirements-from-script)
- 必須保留 uv 鎖定或專用設定時，缺少 uv 可在獨立工具環境安裝它；不能改用忽略這些條件的 pip 備援，也不能把依賴解析失敗當成任意切換工具的理由。

### Good Example
- 沒有 uv，但腳本只有標準 PEP 723 宣告，因此採用能力相符的備援。

```text
先建立新的 venv，確認其中 pip 至少為 26。
用該 venv 的 Python 執行 pip install --requirements-from-script。
安裝成功後，仍用同一支 Python 執行腳本。
```

### Bad Example
- 忽略現有鎖定檔，使備援路徑改變了原本約定的依賴解析結果。

```text
task.py.lock 已存在；因為找不到 uv，直接用 pip 重新解析 task.py 的版本範圍。
```

## Rule 4 - 將安裝與快取限制在獨立且可寫入的執行環境
- 第三方套件由執行工具準備隔離環境；腳本本身不捕捉 ImportError 後自行呼叫 pip，也不安裝到使用者的全域 Python 或任意現有專案環境。
- pip 備援使用新建的獨立 venv，直接呼叫其 Python，不以 activate 或修改 shell 設定為必要步驟。環境與快取使用允許寫入的目錄，不把 `.venv`、下載快取或機器專屬直譯器路徑打包進 Skill。[venv 執行方式](https://docs.python.org/3/library/venv.html#how-venvs-work)

### Good Example
- 目標 Skill 套件唯讀，仍能在可寫的暫存位置準備依賴。

```text
腳本位於唯讀套件的 scripts/。
執行器在允許寫入的暫存目錄建立 venv，使用其 Python 安裝和執行。
快取位置不可寫時，改指定允許寫入的位置。
```

### Bad Example
- 為了處理缺少套件，腳本自行修改了呼叫者的環境。

```python
try:
    import requests
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "requests"])
```

## Rule 5 - 讓執行指引隨目標套件獨立成立
- 優先沿用目標套件內同用途且內容完整的既有執行指引，無適用檔案時才預設新建 `references/python-runtime.md`；指引涵蓋實際適用的執行路徑、Python 版本選擇、依賴準備、路徑基準與失敗處理，由呼叫方式指出腳本參數及約定結果。
- 指引以腳本 metadata 為套件資訊來源，不複製一份需同步維護的版本清單。共用指引的修改須維持其他已知腳本的適用性。
- 執行目標 Skill 不應依賴安裝 `skill-form-script`，也不能留下指向作者電腦或製作 Skill 私有檔案的必要連結。

### Good Example
- 產物包含執行當下所需資訊，移到另一台電腦仍可由 AI 準備環境。

```text
目標套件有 scripts/convert.py 與 references/python-runtime.md。
指引說明如何從 metadata 選擇 Python 與 uv／pip 路徑。
呼叫契約說明 --input、--output 與成功結果，不重列套件版本。
```

### Bad Example
- 只在製作時口頭交代依賴處理，目標套件內沒有可用指引。

```text
目標 Skill 寫「安裝方式請參考 ../skill-form-script/references/python-runtime.md」。
使用者只複製了目標套件，因此該連結不存在。
```
