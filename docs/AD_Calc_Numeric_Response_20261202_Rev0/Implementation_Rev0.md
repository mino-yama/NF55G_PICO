# AD calc_value 数値単独返却 FW改修 Rev.0

日付：2026-12-02。開発配布ID：NF55G_Pico_20261202_AD_calc_numeric_Rev0。

## ユーザー指示と変更対象

NF55Gから受信したAD応答末尾8文字のcalc_valueを、追加換算せず十進数単独でATEへ返す。AD指定値とAR値の一致判定は行わない。NF55Gのコマンド名称・EEPROM・補正処理は変更しない。

対象はCAL_WRITE_<回路> <A/B>、直接指定AD_<TYPE>_<A/B>_<VALUE>、旧取得ID式CAL_WRITE <取得ID>の正常応答。全入口を共通処理に統一する。

## 正常応答

- 旧正常応答OK:CAL_WRITE／OK:CAL_WRITE:...／OK:AD_WRITE:...を廃止し、受信calc_valueの十進数だけを返す。
- 単位・TYPE・点・ADC・HEX・OK接頭辞はATE数値応答に付けない。終端は既存設定を使用（現行CR）。
- NF55Gからのcalc_valueに1000倍・÷1000・絶対値化・目標値置換を行わない。AD入力側のA/V絶対値・範囲検査と送信倍率なしは維持。
- float32のビットから整数演算で正確な固定小数点十進数へ展開する。指数表記・桁丸め・floatのstr/format桁制限による欠落を避ける。
- 常に小数点を含め、整数値は4950.0、0は0.0、負の0は-0.0。符号を維持する。
- 有限float32全域に対して最大152文字（負符号を含む、終端別）。通常の今回の受信値は6～16文字程度。長い十進表記は受信float32の正確な表現であり、測定精度の向上ではない。

例：4448E230→803.5341796875、45F83C38→7943.52734375、459AB000→4950.0。

## 異常応答・保護

- TYPE/POINT不一致、ADC不正、calc8不正HEX、NaN/Inf等はERR:CAL_WRITE_RESPONSE:AMBIGUOUS=1／ERR:AD_WRITE_RESPONSE:AMBIGUOUS=1。
- 不正値を0や前回値へ置き換えない。書込み済みの可能性があるためambiguous=Trueをログにも反映し、対象Cache・測定値の失効を維持する。
- 既存通信timeout・UART異常・範囲拒否等のERR応答は維持。Command Retryなし、NF55G単一Transaction、FU禁止、SDは通信外処理、ATE優先も維持。
- Cache／旧ID方式は使用測定値を破棄。直接AD方式は同回路A/Bを失効。DATA/ARをINVALID、STATUS/INFOへの応答昇格はしない。
- 数値応答は通信結果であり、Picoによる製品PASS判定ではない。

## ログ

入力値、VALUE8、AD_DATA、設定版、AD_ADC、CALC_RAW（受信ASCII8）、CALC_ASCII_HEX、受信フレームraw_hex、数値返却resultを保持する。ATEへ詳細文字列を混在させない。

## 変更しない機能

CAL_MEASURE／CAL_MEASUREMENTの返却・シャント換算・範囲設定は従来どおり。AR_READの整数返却・ACK後T2=100msは従来どおり。AR小数形式、T001569のAR timeout原因、放電Bの範囲等を今回の改修で解決・変更したとは扱わない。

## 互換性と配置

ATE側はCAL_WRITE／AD直接方式の正常応答を数値として受信する必要がある。旧OK接頭辞や区切り付き詳細を前提とする処理とは互換性がない。数値とERR応答を区別し、CRまで消費して次のコマンドへ進む。

親Pico用MicroPythonアプリの更新1ファイル：/src/calibration_write.py。payload/src/のみを配置対象とし、実機/src/config.py、校正・製造設定、/main.py等は保持する。通常アプリがidleかつ試行・ログが正常終了したことを確認し、旧1ファイルを退避→更新→SHA照合→再起動→起動後照合が必要。

source_snapshot/は正本再現用38ファイル。src/config.pyはリポジトリ既定値（校正・外部機器等False）なので、一括配置して実機個体設定を上書きしない。

NF55G本体FW・USBサブMCU・MicroPython UF2ランタイムは更新対象外。現時点で親Pico実機への配置・実MicroPythonでの動作確認は未実施。

## 実装・検証結果

src/calibration_write.pyに正確なfloat32十進化と全AD入口の数値返却、ログ保持、不正calcの曖昧扱いを実装。関連既存9テストファイルを更新、新規tests/test_ad_calc_numeric_response.pyの11試験を追加。

Host Unit Test／Mock NF55G全696件成功（27.342秒、Host_Mock_Tests.log）。新規試験では実CSV5応答・写真4応答、符号付き0、負値、最大値・非正規化数、2048個の乱数候補から非有限値を除いたfloat32と境界値に対するDecimal厳密一致・再符号化一致、1バイト分割ATE出力、NaN/Inf拒否・Cache失効・原文ログを確認。

T001569の実DMM原文6点・実AD応答5件を新FW経路へ再投入。26コマンド、Mock NF55G11件。正常AD5件の数値返却、放電B範囲拒否、ARの既存成功／timeout応答を維持。AR timeoutはACK後無応答として再現し、遅着再送波形の完全再現は対象外。

| 対象 | 新しいCAL_WRITE返却（終端CR省略） |
|---|---|
| BATT_CHG B | 803.5341796875 |
| BATT_CHG A | 1890.510986328125 |
| BATT_V A | 7943.52734375 |
| BATT_V B | 4950.0 |
| DISCHG_I B | ERR:CAL_WRITE_RANGE |
| DISCHG_I A | 43748.1171875 |

## 残課題

実機配置、実MicroPythonでの実行・メモリ・処理時間、実ATEの数値受信、実製品の校正精度・保持は未確認。既存AR仕様・timeout、製品停止原因等は継続。元CSV、写真、過去FW・復元物・調査結果は変更していない。

## 2026-12-02 実機配置追記

ユーザー指示で親COM14へ1ファイルを配置し、再起動・全51件SHA・実MicroPython隔離Mock/ATEバイト検証を完了。個体設定保持、通常常駐再開・ポート開放。再起動後SD OK/drop0だが、配置前MOUNT_ERR/drop563の原因・欠落は未解決。[配置結果](Deployment_Rev0/Deployment_Result_Rev0.txt)。
