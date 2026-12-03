# AR実読出しFW 配置結果 / 2026-12-02 Rev.0

対象：親Pico COM14、UID `2d35a1e11ac125e3`。配布ID：`NF55G_Pico_20261202_AR_NF_read_Rev0`。

## 適用結果

配布ZIPのSHA256を照合し、`/src/calibration_write.py`の1ファイルを適用した。変更前52ファイルをPCへ退避し、Pico上にも変更前の対象ファイルを`/_ar_nf_read_before_20261202_rev0.py`へ保存。StageのSHA・MicroPython compile確認後に切替え、読戻しバイト一致と全52件の期待SHA一致を確認した。個体configとEXT_QUERY_VALUEを含む他モジュールは保持。

再起動後も全52件のSHA一致。実MicroPython上で実製品から隔離したMockにより、AR空DATA送信経路・全10点の選択・`10.0`～`19.0`の単位なし数値/CR出力・uint32最大値の無丸め・AD calcの小数保持・AR_NF_READ旧整数書式を検証した。全成功。Mockを除去し、通常アプリ再開要求後にTracebackなし、COM14解放を確認。

変更後の`AR_READ_<回路> <A/B>`は実AR読出しであり、直近AD calcの参考表示ではない。有効な試行と製品情報確認が引き続き必要。AR応答の整数REFに小数点と0を付加する。ARにない小数桁を復元・代用しない。

## 状態と検証範囲

- 配置前：試行なし、通信idle、ATE送受信待機なし、queue=0、SD=MOUNT_ERR/drop0。
- 再起動後：試行なし、通信idle、ATE送受信待機なし、queue=0、SD=OK/drop0。
- 配置・再起動後検証ではNF55GへAD/ARその他の製品コマンドを送信していない。校正値の変更なし。
- 本FWの実ATE線上からのAR_READ受入は未確認。直前の別試験では実NF55G ARで全10点を99msで読出し済み（Hardware_All_20261202_181046）。これは配置後のATE実線試験とは区別する。
- Host/Mock全712件成功は配布時記録。SD不調の原因・再発防止、製品校正精度・小数内部保持・量産正式仕様は未確認のまま。

## 証跡

`Preparation.json`、`Applied.json`、`Verification.json`、`apply_Session_Closed.json`、`verify_Session_Closed.json`、`backup/`、`readback/`、各operations.jsonl。
