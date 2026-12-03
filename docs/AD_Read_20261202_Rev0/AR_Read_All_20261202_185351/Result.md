# AR_READ 全10点の実行結果

PicoのATE共通入口から得た返却文字列。各AR_READは実NF55G ARを送信。実ATE線上の受信試験とは区別する。校正書込みなし。

|コマンド|ATEへの戻り値|
|---|---|
|`AR_READ_DISCHG_I A`|`43.0`|
|`AR_READ_DISCHG_I B`|`0.0`|
|`AR_READ_BATT_V A`|`7.0`|
|`AR_READ_BATT_V B`|`4.0`|
|`AR_READ_ACDC12V_V A`|`11.0`|
|`AR_READ_ACDC12V_V B`|`4.0`|
|`AR_READ_BATT_CHG A`|`ERR:AR_READ_TIMEOUT`|
|`AR_READ_BATT_CHG B`|`ERR:BUSY`|
|`AR_READ_12VOUT_V A`|`ERR:BUSY`|
|`AR_READ_12VOUT_V B`|`ERR:BUSY`|

実行状態：completed_with_errors

準備/終了：`{"TEST_START": "OK", "INFO_REFRESH": "OK", "TEST_END": "ERR:BUSY"}`

AR補正REFは整数HEXを小数点付き十進数で表記。製品応答にない小数桁を復元しない。
