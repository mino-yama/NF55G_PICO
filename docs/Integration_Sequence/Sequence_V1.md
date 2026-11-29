# 統合動作テスト：1セット標準シーケンス

版：V1／作成日：2026-11-28  
識別子：`NF55G_INTEGRATION_NO_BATTERY_V1`  
案件：NF55G_PICO。実行入口：`scripts/run_integration_sequence.py`。

## 今後の呼び出し方

「**統合動作テストをN回**」と指定した場合、本書の1セットをN回繰り返す。回数以外の条件は変更しない。バッテリ接続や試験範囲を変更する指示があれば、その条件で本書を改版する。

- 1セットはTEST_STARTからTEST_ENDと最終診断まで。各セットで別の試験ログを作成する。
- 正常完了したセットと次セットの間に60秒待機する。N回では待機N−1回。最終セット後に待機しない。
- D0・D5と対応する全Queryは各セットで必須。全ての共通読出し点でもD0→D1→D5と全Queryを実行する。未取得・不完全・エラーを成功扱いせず、そのセットは未完了とする。
- DMMは参考電圧を記録するだけ。約40mVとの一致・値の大小による合否判定、電流換算、校正値への利用は行わない。ただし通信エラーは停止条件。
- 元の設定は各セットで取得し、正常系で明示復元・照合する。固定の推定初期値には戻さない。
- PC結果へシーケンスID、依存するPCスクリプト3本のSHA-256、セット別のD0/D1/D5回数・Query数を保存する。製品FWへ判定機能を追加しない。

## 実行条件

現在のユーザー確認済み条件は、バッテリ未接続、負荷電流なし、DMMは約40mVの参考入力、校正・QR除外。専用ATE UARTはCOM7、57600bps／8N1、要求・応答終端CR。COM6のUSB REPLをATEとして使用しない。

試験前に治具識別、通信IDLE、ログ破棄数を照会。各セットの自己診断・SD・RTC等が正常であることを確認する。D2とBE/BF等のためPS_ON=1が必要。

## 1セットの順序

「共通読出し」は、必ず`DATA_REFRESH`＋全43 Query → `STATUS_REFRESH`＋全37 Query → `INFO_REFRESH`＋全26 Queryの順で行う。個別QueryはCache読出しのみで、自動Refreshしない。NF55G Transaction直後にRETRY_COUNT?を記録する。

| 順序 | 処理 |
|---:|---|
| 1 | TEST_START、自己診断・SD状態・ログ破棄数 |
| 2 | CLOCK_SYNC（SC、PC日本時刻）、RTC日時・SD使用量 |
| 3 | 必須共通読出し：D0全43 Query → D1全37 Query → D5全26 Query |
| 4 | 元のINFO設定、ERP、充電禁止、バックアップ許可状態を記録 |
| 5 | PS_ON=1確認、D2 → D3 → 共通読出し（D2/D3専用Queryは未定義） |
| 6 | DMM状態と設定を照会、MD?を参考電圧として1回記録 |
| 7 | EL全32件・OL全64件：日時とIDを全件読出し |
| 8 | 通常10設定項目を同値書戻し：各SP後D5全項目照合＋共通読出し |
| 9 | ERP 0_0 → 1_0 → 0_1 → 1_1 → 元値：各操作後共通読出しと設定照合 |
| 10 | CF充電禁止・解除の双方 → 元の禁止状態：各操作後共通読出しと状態照合 |
| 11 | PS_ON_BACKUP=0 → BF/BEの双方 → 元の許可状態・設定：各操作後共通読出し |
| 12 | AC_LINK=0のときOUTPUT_RESTART（OR）：共通読出しとRESTART_READY照合 |
| 13 | CLEAR_POWER → 共通読出し → CLEAR_BATT → 共通読出し → CLEAR_ALL → 共通読出し |
| 14 | CLEAR_LOG → EL全32件・OL全64件を再読出し |
| 15 | 最終D5全26項目を元値と照合 → TEST_END → 最終自己診断・SD・破棄数・IDLE |
| 16 | D0/D5全Queryの実施を確認して1セット完了。次セットがある場合だけ60秒待機 |

通常構成ではD0/D1各27回、D5は44回、1セット約4,011要求となる。書込み範囲外の現値や条件付きORの除外で件数は変わる。件数の実績は各実行のresult.json／ate.jsonlで確認する。

## 制御と復元の詳細

- SPは通常10項目：PS_ON_BACKUP、AC_LINK、AUTO_CHARGE、EVENT_ENABLE、MAX_BACKUP_TIME、MIN_BACKUP_TIME、RESTART_TIME、BATT_LOW_THD、BATT_CAP_MAH、BATT_CAP_WH。同値を書き戻す。対象欄・非対象の全INFOが期待どおりか確認する。実装の入力範囲外の現値は変更せず除外理由を記録する。
- ERPは00、10、01、11を順番に指定し、元の組合せへ戻す。BURST?／PS_OFF_CHARGE?で照合する。
- CFは元の禁止状態が0なら禁止→解除、1なら解除→禁止。CHARGE_OFF_STATUS?とINFOを確認する。実充電電流の成立確認とは区別する。
- BE/BFは原典条件どおりPS_ON_BACKUPを明示0へ設定して試験し、元のBACKUP_READYとPS_ON_BACKUPへ戻す。実停電を発生させない。
- ORはAC_LINK=0の場合だけ送る。RESTART_READY?を確認する。停電後の実出力停止は試験しない。AC_LINK=1なら理由を記録して除外する。
- CDは電源、電池、全体の順。承認済みの全体消去の範囲内。CLはNF55G内部履歴を消し、Pico SDのCSVは消さない。CL前後にEL32件・OL64件の日時・IDを全件記録する。

## 除外項目

校正AD/AR/CAL、QR/SS、禁止FU、D4、寿命情報SL、初期化RP、アドレス未確定のFDは送信しない。バッテリ未接続のためCN強制充電とBC診断も除外する。D2/D3の専用ATE Queryは現行未定義なので作らず、Refreshの通信・Decode結果まで確認する。

## 停止と完了の条件

timeout、確定ERR、NG診断、ログ破棄増加、形式異常、読戻し・非対象欄の不一致で残りの試験と繰返しを止める。Pico内の規定リトライで回復すれば回数を記録して継続する。PC側の盲目的再送、自動リセット、異常後の自動設定復元は行わない。

受信同期が維持される場合はTEST_ENDを一度要求する。PC受信timeout・同期喪失後はTEST_ENDも追送しない。TEST_ENDがBUSY等の場合は未終了の可能性を記録し、別の明示的な復帰確認とログ終了処理で扱う。未完了セットを完了回数へ含めない。

正常完了は、全シーケンス・必須読出し・復元照合・最終自己診断・SD状態・破棄数・IDLEの確認が通ったこと。製品PASS、実負荷性能、電池耐久の判定ではない。

既知の未解決事項：前回拡張試験は5セット目の同値SPでACK_TIMEOUTとなり停止した。INT-SP-ACK-01は未解決で、本シーケンス作成により解決したとは扱わない。[前回実機結果](../Integration_Endurance_20261128_Rev1/runs/run_20261128_231052_479258/Report.md)。

## コマンドライン

手順表示のみ（無送信）:

```text
python scripts/run_integration_sequence.py --count 5
```

実機で5回実行:

```text
.venv/Scripts/python.exe scripts/run_integration_sequence.py --execute --count 5
```

実機実行時は回数指定が必須。既定ATEはCOM7、待機60秒、CLEAR_ALL／CLEAR_LOGを含む固定内容。結果は`docs/Integration_Sequence/runs/run_日時/`に新規保存し、旧結果は上書きしない。SD原本は保持し、必要なログ回収は試験終了後に行う。

## 必須Query一覧

### D0：DATA全43項目

`NF55_DATE?`, `NF55_TIME?`, `NF55_DATETIME?`, `VOUT12?`, `IOUT12?`, `BATT_VOLT?`, `CHG_VOLT?`, `CHG_CURR?`, `BATT_CURR?`, `BATT_SOC_WH?`, `BATT_SOC_MAH?`, `BATT_TEMP?`, `ADU_TEMP?`, `BBU_TEMP?`, `FAN_RPM?`, `FAN_LEVEL?`, `AC_OFF_HOUR?`, `PS_OFF_HOUR?`, `AVE_OFF_TEMP?`, `OFF_CHARGE_HOUR?`, `AVE_CHARGE_TEMP?`, `OFF_CHARGE?`, `OFF_BATT_DEG?`, `CHARGE_DATA?`, `CHARGE_END?`, `LIFE_BATT_CHARGE?`, `LIFE_BATT_TEMP?`, `LIFE_BATT_DEG?`, `TOTAL_ADU_TEMP?`, `TOTAL_ADU_HOUR?`, `AC_FAIL_COUNT?`, `AC_LOW_COUNT?`, `BACKUP_COUNT?`, `BATT_DEG_TOTAL?`, `TOTAL_BATT_HOUR?`, `BATT_DISCHARGE_COUNT?`, `BATT_CHARGE_COUNT?`, `BATT_TTL_DISCHARGE?`, `BATT_TTL_CHARGE?`, `TOTAL_BATT_TEMP?`, `BATT_TEMP_AVE?`, `BATT_TEMP_MAX?`, `BATT_TEMP_MIN?`

### D1：STATUS全37項目

`PS_ON?`, `BURST_ON?`, `BURST?`, `PS_OFF_CHARGE?`, `RESTART_READY?`, `BACKUP_READY?`, `CHARGE_READY?`, `BATT_CHECK_RUN?`, `CHARGE_OFF_STATUS?`, `CHARGE_ON_STATUS?`, `BATT_ON?`, `BATT_LOW?`, `S_CHARGE_ON?`, `CHARGE_OK?`, `CHARGER_ON?`, `FAN_WNG?`, `ADU_TEMP_WNG?`, `OC_OFF_H?`, `PFC_OV?`, `FAN_FAIL?`, `BBU_TEMP_WNG?`, `BBU_FAIL?`, `CHG_LV?`, `CHG_OV?`, `CHG_OC?`, `BATT_TEMP_WNG?`, `BATT_TEMP_ALM?`, `BATT_LV?`, `BATT_OV?`, `BATT_LIFE?`, `BATT_MCN?`, `BATT_P_FAIL?`, `BATT_DCN?`, `12V_OV?`, `12V_LV?`, `12V_OC?`, `12V_OC_OFF_L?`

### D5：INFO全26項目

`FW_REV?`, `UNIT_REV?`, `UNIT_LOT?`, `UNIT_SERIAL?`, `ADU_REV?`, `ADU_LOT?`, `ADU_SERIAL?`, `BBU_REV?`, `BBU_LOT?`, `BBU_SERIAL?`, `PS_ON_BACKUP?`, `AC_LINK?`, `AUTO_CHARGE?`, `EVENT_ENABLE?`, `MAX_BACKUP_TIME?`, `MIN_BACKUP_TIME?`, `RESTART_TIME?`, `BATT_LOW_THD?`, `BATT_CAP_MAH?`, `BATT_CAP_WH?`, `CHG_IR_THD?`, `BATT_WNG_THD?`, `BATT_ALM_THD?`, `ADU_TEMP_THD?`, `BBU_TEMP_THD?`, `FAN_WNG_THD?`


## 作成時の検証

固定入口5件＋拡張7件＋旧runner12件、計24件のHost/Mock成功。3セット・60秒待機2回、全観測点のD0/D5、D5失敗時の未完了、実行時の回数必須、無送信表示、依存runnerの復元を確認。今回はシーケンスの作成と模擬検証のみで、実機送信は行っていない。

## 2026-11-28 QR_WRITEの実施許可（V1コードへの未反映事項）

ユーザーからQR_WRITE実施可の指示を受けた。今後のQR試験は疑似データの取得だけでなく、製品へのSS書込みとD5／Query読戻しを対象にできる。ただし、疑似注入入口とQR工程はこのV1コードへまだ実装していない。V1の実際の送信内容は引き続き上記の固定手順どおりで、QRを含まない。次改版で入力経路と書込み・復元手順を具体化する。許可受領と実装済みを区別する。

INT-SP-ACK-01は初回ACK受理後の応答待ちから再送したことまで確認。[製品／治具の切分け進捗](ACK_Separation_20261128_Rev0/Report.md)。物理的な遅延の原因は未確定。
