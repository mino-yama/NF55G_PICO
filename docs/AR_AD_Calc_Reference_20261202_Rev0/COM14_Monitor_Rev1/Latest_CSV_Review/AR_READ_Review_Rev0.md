# AR_READログ確認（2026-12-02 / Rev.0）

## 確認できた事実

指定されたT001571のCSVは前回取得時と同一（25679 bytes、SHA256 b1f392ac5a2d5d61d1bb8cc0d22948f883d1e80e6d79e53b609071184a73bed6）。CSV行番号はヘッダを1行目として数える。

| T001571コマンド | ATE返却値 | 行 |
|---|---|---|
| AR_READ_BATT_CHG A（13:11:40） | ERR:AR_READ_TIMEOUT | 102 |
| AR_READ_BATT_CHG A（13:11:43、別のATE要求） | 1 | 112 |
| AR_READ_DISCHG_I B | 0 | 198 |
| AR_READ_DISCHG_I A | ERR:AR_READ_TIMEOUT | 216 |

BATT_CHG Aは直前のCAL_WRITEが成功している。最初のAR応答はACK後約102ms時点で139 bytesの不完全フレーム、完全な146 bytesの応答はACK後約315msに記録されている。タイムアウト後の到着であり、この箇所は書込み成功と読出しタイムアウトが両立している。DISCHG_I AのAR要求にはACK/RX記録がなく、物理的原因までは確定できない。

T001571ではAR_READが実際にNF55GへARを送信する旧動作。最新の参考表示版とは区別する。

## 参考表示版の新しいログ

F:\BANK_AからT001572、T001573、T001574も読み取り、原本を変更せず本フォルダへ複写した。出典とハッシュはSource_Manifest.jsonに保存。

| ログ | DISCHG_I B測定値 [A] | CAL_WRITE | AR_READ |
|---|---:|---|---|
| T001572 | 0.4113 | ERR:CAL_WRITE_RANGE | ERR:AR_CALC_UNAVAILABLE |
| T001573 | 0.4042 | ERR:CAL_WRITE_RANGE | ERR:AR_CALC_UNAVAILABLE（2回） |
| T001574 | 0.4254 | ERR:CAL_WRITE_RANGE | ERR:AR_CALC_UNAVAILABLE（2回） |

最新T001574の経路：

| CSV行 | コマンド／処理 | 結果 |
|---:|---|---|
| 165 | CAL_MEASURE_DISCHG_I B 4000 MD? | 0.4254 |
| 167 | CAL_MEASUREMENT_DISCHG_I? B | 0.4254 |
| 169–170 | CAL_WRITE_DISCHG_I B | ERR:CAL_WRITE_RANGE |
| 172、174 | AR_READ_DISCHG_I B | ERR:AR_CALC_UNAVAILABLE |

現在のcalibration_limits.py（SETTINGS_REV=20261201-Rev0）はDISCHG_I Bを0.24～0.36 Aに制限する。上記の全B測定値は上限を超える。ログのREJECTと実装から、AD書込み前の拒否であり、その点の成功AD応答calc_valueがないためAR参考表示も取得不可になる。

T001574の他点は小数点付き数値を返却している：BATT_CHG B=804.71722412109375、A=1890.3826904296875、BATT_V A=7920.271484375、B=4963.5126953125。DISCHG_I AもCAL_WRITE=43585.72265625、AR_READ=43585.72265625（185、188–189行）。CALC_REFERENCEにはsource=LAST_AD_RESPONSE、NF55G_TX=0を記録。

T001573のDISCHG_I Aは別途CAL_WRITE_ACK_TIMEOUT:AMBIGUOUS=1となり、その後AR_CALC_UNAVAILABLE。T001572、T001574のA成功と混同しない。

## 解釈と未確認事項

最新ログのDISCHG_I Bでは、DMM取得成功を校正書込み成功と区別する必要がある。ARエラーの直接の前提は書込み範囲外拒否であり、小数点表示機能全体の不動作を示すものではない。

実際のB点電流が約0.4 Aになる理由や、許可範囲を変更すべきかは未確定。今回、範囲・FWの変更や書込みは行っていない。

COM14監視は受信0 bytesでUSBデバイスが消失したため、今回のエラー根拠はSDのCSVである。USB未認識と校正エラーの因果関係は未確認。
