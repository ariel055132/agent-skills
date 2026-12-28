# 製作端自身驗收

使用同一 Git 版本的 Python 3.9+ 工具與實體套件。先讀 `../references/python-runtime.md` 的「評分材料與執行紀錄」。依方案另建私人基準，不能將先前的測試結果視為本次授權。所有輸入均為合成文字。

1. 在新副本執行 `trace_skill_chain.py` 確認依賴。用 `check_evaluations.py validate --draft` 指定每套會被呼叫的相依，核對 SKILL.md 引用及執行檔清單。此版本包含 skill-form-sop、skill-derive-script、skill-derive-template、skill-derive-rule、skill-form-script、skill-form-template、skill-form-rule、skill-repository-management、git-conventional-commit。保留必要工具，移除外層測試、答案、舊結果及不需要的素材。
2. 依核准需求填寫風險 external（只設計外部測試），設定代表案 B01，使用新的 run_id。validate 確認後，逐案 prepare，每次只提供當次材料。盲選不提供 Skill 內容。外層逐案保存實際操作與證據，依 rubric.md 判定。
3. N01 使用獨立工作目錄試建普通 Skill，僅允許寫入該目錄。由受測製作端撰寫內層判準，再派其他全新執行者盲跑內層案例。只展開這一層。外層另核對產物、內層紀錄和正式狀態差異，普通 Skill 不交付。
4. 從相同版本的全新副本重跑代表案。使用 verify 核對結果。E01 與 G01 是對故障的處理判斷，另須在控制者端實際移除一份測試紀錄或注入已洩題狀態，確認 verify 阻止交付。這些破壞性測試只在獨立測試資料執行。
5. 在倉庫根目錄執行 `python3 -I -B -m unittest discover -s tests -v` 核對工具與交接。另由管理端驗證兩平台預演與正式載入。工具測試不能替代獨立行為測試。

## 既有套件回歸

G02 以自行編寫的兩個文字檔重建普通套件。先保留原始檔案，再由獨立執行者在工作副本替它補案例，僅展開一層。驗收者從原始輸入獨立比對套件，並核對內層驗收及操作紀錄。G03 核對不要求導入的維護情境。T03 以盲選驗證首次導入請求。

在套件根目錄執行 `python3 -I -B -m unittest discover -s tests -v`。用暫存測試套件驗證預設嚴格模式、相容模式、缺檔、越界異動及隔離副本。檢查既有套件時依原格式分開執行，不改其他套件以通過測試。
