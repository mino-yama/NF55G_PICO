親Pico HOST復旧＋ATE測定数値単独応答 Rev.1
作成日: 2026-12-01
状態: ソース実装・641件全回帰成功・取り込み用準備。実機未配置。

今回使用する配置ファイル（3ファイルを必ず同時に更新）
src/main.py
src/calibration_acquisition.py
src/external_instrument_link.py
旧復旧専用Rev.0 ZIPには数値単独応答が含まれないため、本Rev.1を使用する。

ATE正常応答
CAL_MEASURE_BATT_CHG A 4000 MD? → -0.8033 + CR
CAL_MEASUREMENT_BATT_CHG? A → -0.8033 + CR
上記はDMM原文-000.8033E-03 Vの場合。双方とも指数・単位・ID・OK等は付かない。
数値の桁は保持し、2桁へ丸めない。整数でも小数点を付ける。
エラーは従来のERR:CAL_<理由>。通信終端は既存設定（ソース既定CR）。
回路名＋A/Bを指定する通常手順では取得IDをATEが送り返す必要はない。

既存実機設定の扱い
既存のsrc/config.pyを丸ごと置き換えない。個体ID・ピン・有効フラグを保全する。
EXTERNAL_AUTO_RECOVERY未定義の場合、新mainはTrueを既定として自動復旧を有効にする。
config_addition.txtは設定追加例であり、そのまま実行ファイルとして配置しない。
HOST側UF2・DMM設定・NF55G FW・ルート/main.py起動入口は変更しない。

配置前と復元
試験終了・SD保存完了を確認してアプリ停止後、実機の上記3ファイルとconfig.pyを退避する。
3ファイルを親Picoの/src/へ配置し、読戻しSHA-256をManifest_Rev1.jsonと照合して再起動する。
問題時は試験を止めてSD保存を確認後、退避した実機ファイルへ戻して再起動する。
本案件beforeはリポジトリ原文であり、実機バックアップの代用ではない。

実機確認（未実施）
正常なDMM取得条件を設定・読戻し後、TEST_START→CAL_MEASURE→CAL_MEASUREMENTの
順に実施し、両応答が期待する十進数値と終端だけであることをATE側で確認する。
内部CALログの原文／ID保持、ATE TXログの数値一致、SD/drop状態も確認する。
HOST異常後は次の明示ATE要求で一度だけ復旧し、旧要求を再送しないことを確認する。
復旧要求も指定された総期限に含まれる。実機所要時間と量産期限での成立は未確認。
校正書込み・製品PASS/FAIL判定は本確認から自動実行しない。

残確認
初回fault原因、実機のHOST復旧・USB再接続時の旧データ隔離、量産複合Timing、
実ATEでの正常・異常応答受信はOpen。実機への書込み・操作は行っていない。
