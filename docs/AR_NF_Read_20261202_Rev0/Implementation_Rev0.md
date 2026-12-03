# AR_READ実NF55G読出し / 2026-12-02 Rev.0

配布ID: NF55G_Pico_20261202_AR_NF_read_Rev0

## 変更仕様

ユーザー指示により、Picoの`AR_READ_<回路> <A|B>`はNF55Gの`AR`を空DATAで毎回送信し、完全な140文字DATA応答を取得する。5回路×2点のうち指定点のREF8を取り出し、単位なし・小数点付き十進数文字列でATEへ返す。ATE UARTの終端は従来のCR。

旧版の「直近AD応答calc_valueの参考表示」を廃止し、保存されたAD応答や入力値からの代用は行わない。同点のAD履歴や測定Cacheは要求しないため、書込み範囲外拒否後も明示AR読出しは可能。ただし従来どおり有効な試行、INFOの対応FW・個体確認、診断有効化、通信待機条件は必要。試行外の読出し許可を追加する変更ではない。

## 数値表現と限界

確認済み実機AR REF8は整数HEXであり、IEEE754 float32として再解釈しない。整数演算で十進数へ変換し、小数点と0を付加する。例：`00000000`→`0.0`、`00000001`→`1.0`、`0000002A`→`42.0`、`FFFFFFFF`→`4294967295.0`。この書式は小数精度があることを意味しない。整数化や追加の丸め、1000倍/1000分の1の換算は行わない。

AR応答が既に失っている小数桁は復元できない。float32形式のARを自動判定する機能は追加しない。将来NF55GのREF形式が変更される場合は正式な形式確認が必要。AD応答のcalc_valueは別のデータであり、既存の正確な小数文字列返却を維持する。

旧診断名`AR_NF_READ_<回路> <A|B>`は実AR読出しと従来整数書式の互換入口として保持。

## 通信・異常・ログ

ARのT2はACK後100msを維持。自動Command Retryなし、Response Retry等の共通通信仕様は変更しない。タイムアウト時は`ERR:AR_READ_TIMEOUT`、不正REF時は`ERR:AR_READ_RESPONSE`を返し、旧取得値やAD calcへ戻さない。試行外は`ERR:CAL_NO_ACTIVE_TRIAL`、個体不一致は`ERR:CAL_SAMPLE_IDENTITY`。AR Cacheへの昇格は行わない。

ログは`CAL/AR_READ`、`source=NF55G_AR_RESPONSE`、対象/点、ADC、REF_RAW、応答原文HEX、通信時間・曖昧性を保存。SD通信中write禁止・RAM Queue・同時Transaction禁止・ATE優先を維持。

## 変更と検証

- `src/calibration_write.py`: AR_READを共通実AR経路へ接続、小数点付き整数REF表現とコマンド別エラー/ログ。
- `tests/test_ar_calc_reference.py`: 旧参考表示試験を新仕様へ置換（旧ファイルはbeforeに保存）。実AR送信、全10点、再取得、AD calc非代用、範囲外拒否後の独立読出し、異常時旧値非返却、最大値の無丸め、ATE CR、試行/個体保護、互換名、ログ、ACK後期限を検証。
- 関連26件のHost/Mock試験成功。全回帰結果はRegression_Result.jsonとRegression.logに保存。

本改版はPC上での検証・配布準備。親Picoへの配置、実NF55GのAR応答、ATE実線での受入は未実施。製品の精度・校正保持・PASS/FAILは判定していない。

## 継続Issue

AR REFの内部小数保持・正式数値形式・量産単位・製品FW差異に関する既存Open Issueは継続。今回の.0付加で小数情報の回復・保持を確認したとは扱わない。実機で観測済みのAR期限超過も今回の変更では解消しない。
