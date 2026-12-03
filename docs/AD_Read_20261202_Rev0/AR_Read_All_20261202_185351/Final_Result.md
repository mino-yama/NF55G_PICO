# AR_READ 全ポイント最終結果

2026-12-02。確認試行T001575、NF55G S1.14B、号機000832。
PicoのATE共通処理入口を実行し、実NF55GのAR応答から得たATE返却文字列。実ATE線上受信試験とは区別する。

|回路|A点 ATE戻り値|B点 ATE戻り値|
|---|---:|---:|
|DISCHG_I|43.0|0.0|
|BATT_V|7.0|4.0|
|ACDC12V_V|11.0|4.0|
|BATT_CHG|1.0|0.0|
|12VOUT_V|11.0|4.0|

全10点の数値取得を確認。ARの整数HEX REFを単位なし小数点付き十進数として返す。.0は書式であり、小数精度を示さない。

初回BATT_CHG AはERR:AR_READ_TIMEOUT、後続3点はERR:BUSY。通常schedulerで遅着データを処理し、300msの静穏を確認して残4点を別要求として再実行し成功。AR T2=100msと再送設定は変更していない。初回の異常を成功で上書きせずResult.json/T001575.csvへ保持。

再確認の最初の保守スクリプトは時刻差API名の誤りで製品送信前に停止（Retry_Result.json）。SystemClockの単調累積時刻へ合わせて修正した後の実行結果はRetry2_Result.json。PicoのFW変更・リセットなし。

TEST_END=OK。終了後SD=OK/drop0、試行停止、通信idle、アプリ再開要求・Tracebackなし・COM14解放済み。AD・校正書込みは送っていない。

証跡：T001575.csv（PicoのSDから取得）、Result.json、Retry_Result.json、Retry2_Result.json、Final_Result.json、各Operations.jsonl。
