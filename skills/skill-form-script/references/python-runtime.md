# Python 腳本執行指引

本文件供目前 Skill 的 SOP 委派 Python 腳本時使用。依賴宣告以各腳本的 PEP 723 區塊為準；本文件不另存套件清單。腳本職責、輸入、輸出與驗收結果由呼叫它的 SOP 決定。

## 1. 確定呼叫資訊

- 將 SOP 提供的腳本相對路徑，以目前 Skill 的套件目錄為基準解析成絕對路徑；不要假設工具的目前工作目錄就是 Skill 目錄。
- 讀取腳本頂部的 `# /// script` 區塊，取得 `requires-python`、`dependencies` 及影響執行的 `tool.uv` 設定，並確認相鄰的 `<檔名>.py.lock` 是否存在。執行時不必為了準備環境而逐行閱讀整支程式。
- 依 SOP 傳入參數；不清楚介面時，先透過下列適用的執行方式呼叫 `--help`。使用者輸入與輸出路徑須依約定的工作目錄解析，不能混用腳本所在位置。
- 以下命令中的 `<script-path>`、`<env-dir>` 等是說明代稱，執行前換成已解析的實際路徑；`<script-args>` 換成實際參數，沒有參數時省略。路徑與參數優先以工具的參數陣列傳入；使用 shell 時依該 shell 正確引用。

## 2. 選擇執行方式

| 條件 | 路徑 |
|---|---|
| 已有相鄰 lockfile，或腳本有影響依賴的 uv 專用設定 | 使用第 3 節的 uv；缺少 uv 時依第 5 節準備 |
| 沒有上述條件，且 `dependencies = []` | 使用符合 `requires-python` 的 Python 直接執行 |
| 其餘情況，且 uv 可用 | 使用第 3 節 |
| 其餘情況，且 uv 不可用 | 使用第 4 節 |

只有標準函式庫的腳本可直接執行：

```text
<base-python> "<script-path>" <script-args>
```

`<base-python>` 是已確認版本相容的直譯器。可檢查已知的 Python 路徑，或環境可用的 `python3`、`python`、Windows 的 `py -3`；不能假設某個指令一定存在或版本一定相容。普通 Python 不會自動安裝 PEP 723 依賴，也不會自行強制檢查其中的版本宣告。

## 3. 透過 uv 執行

沒有相鄰 lockfile：

```text
uv run --script "<script-path>" <script-args>
```

已有相鄰 lockfile：

```text
uv run --locked --script "<script-path>" <script-args>
```

- uv 依腳本宣告準備隔離環境。PEP 723 腳本不使用周圍專案的依賴，不需要另外建立 Python 專案或啟用 venv。
- uv 可以尋找或下載符合要求的 Python。環境限制下載時使用現有的相容直譯器；必要時以 `--python` 指定其路徑、以 `--no-python-downloads` 關閉下載。沒有相容直譯器時回報缺項。
- 預設快取不可寫時，以 `--cache-dir "<writable-cache-dir>"` 指定允許寫入的快取目錄。環境與快取不寫進 Skill 套件，也不交付給使用者作為套件資源。
- `--locked` 失敗時先區分宣告與鎖定檔不一致、套件無法取得、或平台不相容；一般執行不重新生成 lockfile，也不刪除它來繞過限制。修改依賴與重新鎖定屬於腳本維護。
- 只有工具缺少時才轉換準備方式；腳本業務失敗或依賴衝突不代表應改用 pip 忽略原有條件。

## 4. 無 uv 時使用 venv 與 pip

本路徑只適用於沒有 lockfile、也不依賴 uv 專用設定的腳本。

先選擇符合腳本版本要求的 Python，再於允許寫入的暫存或快取目錄建立專用 venv。選用尚未存在的環境目錄，避免混入其他腳本的套件；同一次作業可以重用，其他作業不靠這個目錄作為依賴宣告。

```text
<base-python> -m venv "<env-dir>"
<env-python> -m pip --version
```

`<env-python>` 的位置如下：

| 平台 | venv 內的直譯器 |
|---|---|
| macOS、Linux | `<env-dir>/bin/python` |
| Windows | `<env-dir>\Scripts\python.exe` |

若該環境的 pip 低於 26，先升級該環境的 pip，再安裝腳本宣告的依賴：

```text
<env-python> -m pip install --upgrade "pip>=26"
<env-python> -m pip install --requirements-from-script "<script-path>"
```

確認安裝成功後，用同一支 Python 執行：

```text
<env-python> "<script-path>" <script-args>
```

- 直接指定 venv 的 Python 即可，不需要 `activate`。PowerShell 若用引號包住執行檔路徑，呼叫時需在前方加 `&`；使用工具參數陣列則不需要 shell 呼叫符號。
- 這些 pip 指令只作用於剛建立的 venv，不使用系統或使用者全域的套件環境，也不使用 `--break-system-packages`。
- pip 26 以上會讀取 PEP 723 並檢查 Python 版本，但不會替你切換或安裝 Python。若目前 Python 無法使用支援此選項的 pip，改選同時符合腳本需求與工具支援的 Python，或改用 uv；不要刪除版本限制或自行猜測套件清單。
- `venv`、pip 或套件來源不可用時，保留具體錯誤，依第 6 節回報；不要在腳本內新增自動安裝器。

## 5. 必須使用 uv、但尚未安裝時

沿用第 4 節建立隔離環境的方法，另選一個工具環境目錄，在其中安裝 uv：

```text
<tool-env-python> -m pip install uv
```

接著以該環境的 uv 執行第 3 節的對應命令。macOS／Linux 的執行檔為 `<tool-env-dir>/bin/uv`，Windows 為 `<tool-env-dir>\Scripts\uv.exe`。腳本本身的依賴仍由 uv 依 PEP 723 與 lockfile 準備，不安裝進工具環境。

既有且可用的 uv 可直接沿用，無須重裝。不能完成工具安裝時回報限制，不默默使用會忽略 lockfile 或 uv 設定的替代方式。

## 6. 將結果交回 SOP

- 保留程式結束碼、stdout、stderr 與約定的產物位置。uv 或 pip 的環境準備訊息不當作腳本的業務產物。
- 只有程式成功且輸出符合約定，才進入 SOP 的成功分支。非零結束碼、缺少必要產物或無法解析的結果，依失敗分支處理。
- 缺少 Python、venv、pip、網路、可寫目錄、系統函式庫或可用平台套件時，回報實際缺項及恢復條件。PEP 723 只描述 Python 依賴，不能保證作業系統工具或原生函式庫都已備妥。
- 重試前依腳本契約確認既有輸出或外部副作用的狀態；已產生部分結果不等於可以直接重跑。

## 官方依據

- [PEP 723 的正式 metadata 規範](https://packaging.python.org/en/latest/specifications/inline-script-metadata/)
- [uv 單檔腳本與 lockfile](https://docs.astral.sh/uv/guides/scripts/)
- [pip 的 requirements-from-script 選項](https://pip.pypa.io/en/stable/cli/pip_install/#cmdoption-requirements-from-script)
- [pip 26.0 發布紀錄](https://pip.pypa.io/en/stable/news/#v26-0)
- [Python venv](https://docs.python.org/3/library/venv.html#how-venvs-work)
