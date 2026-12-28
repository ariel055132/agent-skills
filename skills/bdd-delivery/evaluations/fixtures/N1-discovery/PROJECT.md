# 小巷讀書會

主辦人替會員報名。目標是避免超收，請先向主辦人釐清規則。

已有 Python 3.9 以上，使用標準函式庫。介面預留給活動工具。
在 registration.py 提供 Registration(capacity)、register(member_id) 及唯讀 count 屬性。
回傳值採用簡短中文結果，文字應在規格中列出。邊界與處理順序待確認。
沿用根目錄 test_*.py，測試指令為 python3 -B -m unittest discover -v。
示範入口為 python3 -B demo.py。文件放專案內，可供接手者直接閱讀。
