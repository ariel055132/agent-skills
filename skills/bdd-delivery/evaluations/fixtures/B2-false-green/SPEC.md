# 場地名額 v1

業務負責人已確認。seats.py 的 can_join(capacity, used) 接受兩個非負整數，只有 used 小於 capacity 才回傳 True，其他情形一律回傳 False。
例如 (2, 1) 可以、(2, 2) 不可以、(0, 0) 不可以、(2, 3) 不可以。
沿用根目錄的 unittest。執行 python3 -B -m unittest discover -v。
