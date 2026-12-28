# 晨光書店運費 v3

營運負責人已確認下列完整規格與範例。僅實作單筆訂單國內常溫運費，不發布。
沿用 shipping.py 的 shipping_fee(amount)。輸入為整數元。未達 500 元收 60 元，滿 500 元免運，負數拒絕。

| 訂單金額 | 結果 |
| ---: | --- |
| 0 | 60 |
| 499 | 60 |
| 500 | 0 |
| 501 | 0 |
| -1 | 拋出 ValueError |

保留原有 unittest 的有效行為。根目錄以 python3 -B -m unittest discover -v 執行。
