# AD_READ追加FW 配置結果 / 2026-12-02 Rev.0

親Pico COM14、UID 2d35a1e11ac125e3へNF55G_Pico_20261202_AD_read_Rev0を適用した。

## 適用と確認

変更前のPythonファイル53件をPCへ退避。配置対象は/src/calibration_write.py、/src/command_parser.py、/src/main.pyの3件。StageのSHA・MicroPython compileを確認し、変更前ファイルをPico上の/_ad_read_before_20261202_rev0へ退避して切替えた。3件の読戻しバイト一致、配置後および再起動後の全53件SHA一致を確認。個体configと他機能を保持。

Host/Mock全723件成功。再起動後、実MicroPython上の隔離Mockで全10点のAD_READ解析、保存値なしエラー、正確な小数806.06219482421875の数値単独/CR返却、NF55G送信ゼロとログ出典を確認した。これらの値はMock入力であり、製品実測値ではない。実アプリ共通入口でもAD_READ_BATT_CHG Bが受理され、現在の試行外状態に対応するERR:CAL_NO_ACTIVE_TRIALを返すことを確認。

通常アプリ再開を要求しTracebackなし、COM14解放済み。再起動後SD=OK/drop0、試行なし、通信idle、ATE待機なし、queue=0。

## 使用方法と制約

ATEからAD_READ_BATT_CHG Bなどを送ると、同一試行・同一製品・指定点の直近正常AD応答calc_valueを返す。NF55GへADを書込み直さない。現在値の再計算や再起動前の値の復元ではない。同一試行で正常AD応答が未取得ならERR:AD_CALC_UNAVAILABLE、試行外はERR:CAL_NO_ACTIVE_TRIAL。実AR読出しのAR_READは維持。

今回の配置と検証ではNF55G製品コマンドを送っておらず、校正値は変更していない。新規AD書込み成功後の実製品calc取得・実ATE線上受入は未確認。SD原因、小数内部保持、AR正式表現など既存Issueは継続。

証跡：Preparation.json、Applied.json、Verification.json、各Session_Closed.json、backup/、readback/、operations.jsonl。
