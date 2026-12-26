# NF55G Pico 2 試験治具　ATEコマンド別エラーコード一覧

Rev.0　2026-12-26

## 1. 適用範囲・読み方

現行の親Pico正規ソース（`src/`）および外部測定器HOST中継FW（`firmware/usb_submcu_external_meter_host/relay_*.c`）のATE応答経路に基づく。過去の試験・退避・競合コピーは現行仕様として採用しない。実機搭載FW・個体設定との一致は別途確認すること。

- 表中のコードは実際に返す文字列。`ERR:` は異常応答、`NG:` は自己診断結果、SD状態は別扱い。正常応答はコマンドにより `OK`、`OK:...`、数値、文字列などがある。
- `<理由>`、`<回路>`、`<点>`、`<NN>`、`<0/1>` は説明用の可変部分。文字列そのものを意味しない。共通群 A/N/Q/E/C は後掲の一覧を展開して読む。
- コマンド別表は、正しいコマンド名を入力したときの実装経路と主要な引数異常を記載する。NF55Gが特定のコマンドで実際に返す製品エラーの条件は原典に従う。受信処理で受理する6種類を共通候補としたもので、全組合せの実機発生を保証しない。
- `AMBIGUOUS=1` または通信成否不明のエラーでは、製品／測定器が既に実行した可能性がある。ATEで無条件再送しない。ログ・関連Cache失効・明示読戻しで状態を確認する。`AMBIGUOUS=0` も製品PASSを意味しない。
- エラーの有無、Protocol SUCCESS、製品PASS/FAILは別。Pico側で製品の最終判定はしない。

## 2. 共通エラーコード

### A：ATE受信・コマンド入口（全コマンド共通）

| ATE応答 | 日本語コメント |
|---|---|
| `ERR:ASCII` | ASCII範囲外の文字を受信。ATE送信データを確認。 |
| `ERR:FRAME` | ATE行に許可されない制御文字等を検出。通信書式を確認。 |
| `ERR:LINE_TOO_LONG` | 受信行が最大512文字を超過。 |
| `ERR:EMPTY_COMMAND` | 空白のみ等、解析後にコマンドが空。空のCR/LFだけは無応答で無視される。 |
| `ERR:UNKNOWN_CMD` | 未登録のATEコマンド。綴り・引数を確認。 |
| `ERR:BUSY` | 先行の外部要求等が未完了・競合中。通常UART受付は先行応答を待つため、常に返るわけではない。 |
| `ERR:UNEXPECTED_PAYLOAD` | 引数不要のコマンド等に余計な引数を指定。全コマンドが引数検査するわけではない。 |

### N：NF55G通信・製品応答（Refresh、Control等）

| ATE応答 | 日本語コメント |
|---|---|
| `ERR:NF55G_NOT_CONNECTED` | PicoにNF55G通信処理が接続されていない。配線・構成を確認。物理断線時はtimeout等になる場合がある。 |
| `ERR:BUSY` | NF55Gとの先行Transactionが実行中。 |
| `ERR:NAK` | コマンドに対するNAKを受信し、規定の再送条件／回数内で成功しなかった。 |
| `ERR:ACK_TIMEOUT` | 規定時間内に有効なACKを受け取れない。実行成否不明。 |
| `ERR:RESP_TIMEOUT` | ACK後に規定T2内の応答を得られない。実行成否不明。 |
| `ERR:FINAL_BCC_FRAME` | 応答のBCC、フレーム、コマンド照合、応答長等が最終的に不正。実行成否不明。 |
| `ERR:UART` | NF55G UARTの入出力異常。実行成否不明。 |
| `ERR:CME` | NF55GがCME（コマンドエラー）を返した。 |
| `ERR:PME` | NF55GがPME（パラメータエラー）を返した。 |
| `ERR:SQE` | NF55GがSQE（シーケンス／実行条件エラー）を返した。製品状態・順序を確認。 |
| `ERR:HWE` | NF55GがHWE（ハードウェアエラー）を返した。安全側で成否不明として扱う。 |
| `ERR:MCM` | NF55GからMCMを受信した。製品側の発生条件・詳細は通信原典を参照。 |
| `ERR:FUE` | NF55GからFUEを受信した。FW更新関連の製品応答コード。治具からFUは送信しない。 |

**補足:** Nのうち `NF55G_NOT_CONNECTED` は送信前拒否。製品エラー6種は受信コードそのものを返す。実行成否・Cache失効は `src/nf55_protocol.py` と `src/command_dispatcher.py` の規則に従う。`DECODE` は下表で指定したコマンドにのみ追加する。

### Q：通常Cache照会（NF55Gに送信しない）

| ATE応答 | 日本語コメント |
|---|---|
| `ERR:UNEXPECTED_PAYLOAD` | 個別Queryに余分な引数を指定した。 |
| `ERR:CACHE_INVALID` | 未取得、失効、または必要項目がCacheにない。対応する明示Refresh／取得を実行し、その成功を確認する。個別Queryから自動Refreshは行わない。 |

## 3. NF55G読出し／Refreshコマンド別一覧

全行に共通受信群 A が適用される。`N` は上記NF55G通信・製品応答群を参照。

| 実行コマンド | NF CMD | 想定エラーコード（A以外） | 日本語コメント |
|---|---|---|---|
| `DATA_REFRESH` | D0 | N, `ERR:UNEXPECTED_PAYLOAD`, `ERR:DECODE` | D0一括データを取得。完全Decode失敗時はDATA Cache無効。 |
| `STATUS_REFRESH` | D1 | N, `ERR:UNEXPECTED_PAYLOAD`, `ERR:DECODE` | 状態情報取得／STATUS Cache無効。 |
| `INFO_REFRESH` | D5 | N, `ERR:UNEXPECTED_PAYLOAD`, `ERR:DECODE` | 製造・パラメータ情報取得／INFO Cache無効。 |
| `D2_REFRESH` | D2 | N, `ERR:UNEXPECTED_PAYLOAD`, `ERR:DECODE` | OFF期間情報取得。量産原則未使用。 |
| `D3_REFRESH` | D3 | N, `ERR:UNEXPECTED_PAYLOAD`, `ERR:DECODE` | 寿命計算情報取得。クリア副作用あり。 |
| `D4_MAINT_READ` | D4 | N, `ERR:UNEXPECTED_PAYLOAD`, `ERR:DECODE` | 保守情報取得。量産未使用、クリア副作用あり。 |
| `FD_READ_<6桁HEX>` | FD | N, `ERR:UNEXPECTED_PAYLOAD`, `ERR:FD address must be 6 ASCII HEX chars`, `ERR:DECODE` | アドレスが6桁ASCII HEXでない、または32byteデータ復号失敗。個別照会はFD_DATA?。 |
| `EL_REFRESH_01` / `09` / `17` / `25` | EL | N, `ERR:UNEXPECTED_PAYLOAD`, `ERR:DECODE` | イベント／エラー履歴8件ブロック。表記以外の開始番号は未登録。 |
| `OL_REFRESH_01` / `09` / `17` / `25` / `33` / `41` / `49` / `57` | OL | N, `ERR:UNEXPECTED_PAYLOAD`, `ERR:DECODE` | 動作履歴8件ブロック。表記以外の開始番号は未登録。 |

`ERR:DECODE`：通信形式は成立したが、取得データの数値・長さ・完全性等が復号条件を満たさない。Partial DecodeをVALIDとして保存しない。

## 4. NF55G個別Queryコマンド別一覧

次の**各コマンドはすべて Q（`ERR:UNEXPECTED_PAYLOAD`／`ERR:CACHE_INVALID`）**。NF55Gへは送信しないため、当該Query自身にNF55G ACK/RESP timeoutは発生しない。全行に A の受信異常も適用される。

| Cache | 実行コマンド（各々Q） | 日本語コメント／復旧に必要な取得 |
|---|---|---|
| DATA | `NF55_DATE?`, `NF55_TIME?`, `NF55_DATETIME?` | 製品日時。DATA_REFRESH。 |
| DATA | `VOUT12?`, `IOUT12?`, `BATT_VOLT?`, `CHG_VOLT?`, `CHG_CURR?`, `BATT_CURR?` | 電圧・電流。DATA_REFRESH。 |
| DATA | `BATT_SOC_WH?`, `BATT_SOC_MAH?`, `BATT_TEMP?`, `ADU_TEMP?`, `BBU_TEMP?`, `FAN_RPM?`, `FAN_LEVEL?` | 充電量・温度・ファン。DATA_REFRESH。 |
| DATA | `AC_OFF_HOUR?`, `PS_OFF_HOUR?`, `AVE_OFF_TEMP?`, `OFF_CHARGE_HOUR?`, `AVE_CHARGE_TEMP?`, `OFF_CHARGE?`, `OFF_BATT_DEG?` | OFF期間・充電記録。DATA_REFRESH。 |
| DATA | `CHARGE_DATA?`, `CHARGE_END?`, `LIFE_BATT_CHARGE?`, `LIFE_BATT_TEMP?`, `LIFE_BATT_DEG?` | 充電・寿命計算情報。DATA_REFRESH。 |
| DATA | `TOTAL_ADU_TEMP?`, `TOTAL_ADU_HOUR?`, `AC_FAIL_COUNT?`, `AC_LOW_COUNT?`, `BACKUP_COUNT?` | ADU積算・AC異常回数。DATA_REFRESH。 |
| DATA | `BATT_DEG_TOTAL?`, `TOTAL_BATT_HOUR?`, `BATT_DISCHARGE_COUNT?`, `BATT_CHARGE_COUNT?`, `BATT_TTL_DISCHARGE?`, `BATT_TTL_CHARGE?` | バッテリ積算情報。DATA_REFRESH。 |
| DATA | `TOTAL_BATT_TEMP?`, `BATT_TEMP_AVE?`, `BATT_TEMP_MAX?`, `BATT_TEMP_MIN?` | バッテリ温度蓄積。DATA_REFRESH。 |
| STATUS | `PS_ON?`, `BURST_ON?`, `BURST?`, `PS_OFF_CHARGE?`, `RESTART_READY?`, `BACKUP_READY?`, `CHARGE_READY?`, `BATT_CHECK_RUN?` | 運転・準備状態。STATUS_REFRESH。 |
| STATUS | `CHARGE_OFF_STATUS?`, `CHARGE_ON_STATUS?`, `BATT_ON?`, `BATT_LOW?`, `S_CHARGE_ON?`, `CHARGE_OK?`, `CHARGER_ON?` | 充電・バッテリ状態。STATUS_REFRESH。 |
| STATUS | `FAN_WNG?`, `ADU_TEMP_WNG?`, `OC_OFF_H?`, `PFC_OV?`, `FAN_FAIL?`, `BBU_TEMP_WNG?`, `BBU_FAIL?` | 警告・故障状態。STATUS_REFRESH。 |
| STATUS | `CHG_LV?`, `CHG_OV?`, `CHG_OC?`, `BATT_TEMP_WNG?`, `BATT_TEMP_ALM?`, `BATT_LV?`, `BATT_OV?`, `BATT_LIFE?`, `BATT_MCN?`, `BATT_P_FAIL?`, `BATT_DCN?` | 充電・バッテリ異常フラグ。STATUS_REFRESH。 |
| STATUS | `12V_OV?`, `12V_LV?`, `12V_OC?`, `12V_OC_OFF_L?` | 12V異常フラグ。STATUS_REFRESH。 |
| INFO | `FW_REV?`, `UNIT_REV?`, `UNIT_LOT?`, `UNIT_SERIAL?`, `ADU_REV?`, `ADU_LOT?`, `ADU_SERIAL?`, `BBU_REV?`, `BBU_LOT?`, `BBU_SERIAL?` | FW・製造情報。INFO_REFRESH。 |
| INFO | `PS_ON_BACKUP?`, `AC_LINK?`, `AUTO_CHARGE?`, `EVENT_ENABLE?`, `MAX_BACKUP_TIME?`, `MIN_BACKUP_TIME?`, `RESTART_TIME?` | 設定情報。INFO_REFRESH。 |
| INFO | `BATT_LOW_THD?`, `BATT_CAP_MAH?`, `BATT_CAP_WH?`, `CHG_IR_THD?`, `BATT_WNG_THD?`, `BATT_ALM_THD?`, `ADU_TEMP_THD?`, `BBU_TEMP_THD?`, `FAN_WNG_THD?` | 容量・閾値設定。INFO_REFRESH。 |
| BC | `BC_MODE?`, `BC_V1?`, `BC_V2?`, `BC_I1?`, `BC_I2?`, `BC_TEMP?`, `BC_SOC?`, `BC_IR?` | バッテリ診断取得済み結果。BATT_CHECK_START成功が必要。MODEの非ゼロ値はERRではない。 |
| FD | `FD_DATA?` | 32byteの64文字HEX。FD_READが必要。 |
| EL | `EL_<NN>_DATEHOUR?`, `EL_<NN>_ID?`（NN=01～32） | 対応EL_REFRESHの8件ブロック取得が必要。履歴なしの正常値とERRを区別する。 |
| OL | `OL_<NN>_DATEHOUR?`, `OL_<NN>_ID?`（NN=01～64） | 対応OL_REFRESHの8件ブロック取得が必要。 |

旧仕様記載の `AR_REFRESH` や `AR_<回路>_<点>_ADC?/REF?`、D2/D3/D4専用個別Queryは現行parserの正式入口ではない（`ERR:UNKNOWN_CMD`）。校正関連の現在値取得は第7節参照。

## 5. NF55G制御・設定コマンド別一覧

全行に A が適用される。N は第2節。`<コマンド名> does not accept payload` は実際のコマンド名に展開される（例 `ERR:CHARGE_ON does not accept payload`）。

| 実行コマンド | NF CMD | 想定エラーコード（A以外） | 日本語コメント |
|---|---|---|---|
| `CHARGE_ON` | CN | N, `ERR:CHARGE_ON does not accept payload` | 充電強制開始。余分な引数は拒否。 |
| `CHARGE_ON_STOP` | CN | N, `ERR:CHARGE_ON_STOP does not accept payload` | 強制充電解除。 |
| `CHARGE_OFF` | CF | N, `ERR:CHARGE_OFF does not accept payload` | 充電禁止。 |
| `CHARGE_OFF_CLEAR` | CF | N, `ERR:CHARGE_OFF_CLEAR does not accept payload` | 強制充電禁止解除。 |
| `BACKUP_ENABLE` | BE | N, `ERR:BACKUP_ENABLE does not accept payload` | バックアップ許可。 |
| `BACKUP_OFF` | BF | N, `ERR:BACKUP_OFF does not accept payload` | バックアップ禁止。 |
| `OUTPUT_RESTART` | OR | N, `ERR:OUTPUT_RESTART does not accept payload` | 出力再始動。 |
| `ERP_SET_1_0` | SE | N, `ERR:ERP_SET_1_0 does not accept payload` | BURST=1、PS_OFF_CHARGE=0。 |
| `ERP_SET_0_0` | SE | N, `ERR:ERP_SET_0_0 does not accept payload` | BURST=0、PS_OFF_CHARGE=0。 |
| `ERP_SET_0_1` | SE | N, `ERR:ERP_SET_0_1 does not accept payload` | BURST=0、PS_OFF_CHARGE=1。 |
| `ERP_SET_1_1` | SE | N, `ERR:ERP_SET_1_1 does not accept payload` | BURST=1、PS_OFF_CHARGE=1。 |
| `BATT_CHECK_START` | BC | N, `ERR:UNEXPECTED_PAYLOAD`, `ERR:DECODE` | バッテリ診断開始。応答30文字を復号。T2=6000ms。 |
| `BATT_CHECK_STOP` | BC | N, `ERR:UNEXPECTED_PAYLOAD`, `ERR:DECODE` | バッテリ診断停止。応答30文字必須。実行中への割込み停止ではない。 |
| `PARAM_RESET` | RP | N, `ERR:PARAM_RESET does not accept payload` | パラメータ初期化。 |
| `PARAM_SET <50文字>` | SP | N, `ERR:PARAM_SET payload must be exactly 50 ASCII chars` | 一括パラメータ書込み。50文字でない。 |
| `PARAM_<ITEM>_<VALUE>` | SP | N, P群（下表） | 項目別パラメータ設定。 |
| `CLOCK_SYNC <YYMMDDHHMMSS>` | SC | N, `ERR:CLOCK_SYNC payload must be 12 ASCII digits`, `ERR:CLOCK_SYNC payload is not a valid datetime` | 12桁10進日時必須。有効な暦・時刻を確認。 |
| `LIFE_SET_<VALUE>` | SL | N, `ERR:UNEXPECTED_PAYLOAD`, `ERR:LIFE_VALUE_INTEGER` | 0.1%単位の符号付き10進整数。Picoで範囲外を拒否・補正しない。 |
| `LIFE_SET_RAW=<ASCII>` | SL | N, `ERR:LIFE_RAW_PAYLOAD_REQUIRED`, `ERR:LIFE_RAW_ASCII`, `ERR:LIFE_RAW_PRINTABLE_ASCII` | RAWを明示指定。制御文字／非ASCIIは拒否。仕様上の意図的な異常値送信入口。 |
| `CLEAR_ALL` | CD | N, `ERR:CLEAR_ALL does not accept payload` | 総合クリア。 |
| `CLEAR_POWER` | CD | N, `ERR:CLEAR_POWER does not accept payload` | 電源系クリア。 |
| `CLEAR_BATT` | CD | N, `ERR:CLEAR_BATT does not accept payload` | バッテリ系クリア。 |
| `CLEAR_LOG` | CL | N, `ERR:CLEAR_LOG does not accept payload` | 製品履歴クリア。 |
| `FW_UPDATE` | 送信禁止 | `ERR:FU_DISABLED` | 安全上、治具からFUは絶対に送信しない。再送禁止。 |

### P：項目別パラメータ設定のエラー

| ATE応答 | 日本語コメント |
|---|---|
| `ERR:UNEXPECTED_PAYLOAD` | コマンド名内の値以外に追加引数あり。 |
| `ERR:PARAMETER_FORMAT` | 項目名／値の区切り形式不正。 |
| `ERR:PARAMETER_VALUE` | 指定値が10進非負整数でない。 |
| `ERR:PARAMETER_RANGE` | 指定値が項目の許容上限を超過。 |
| `ERR:PARAMETER_UNKNOWN_ITEM` | 未登録の設定項目。 |
| `ERR:PARAMETER_PROTECTED` | 保護設定項目（BATT_WNG_THD、BATT_ALM_THD、ADU_TEMP_THD、BBU_TEMP_THD、FAN_WNG_THD）はこの入口から書込み禁止。 |
| `ERR:PARAMETER_UNCONFIRMED` | CHG_IR_THDは意味・設定条件の確認待ち。無送信拒否。 |

登録10項目（各コマンドの末尾に `_値`）：`PARAM_PS_ON_BACKUP`、`PARAM_AC_LINK`、`PARAM_AUTO_CHARGE`、`PARAM_EVENT_ENABLE`、`PARAM_MAX_BACKUP_TIME`、`PARAM_MIN_BACKUP_TIME`、`PARAM_RESTART_TIME`、`PARAM_BATT_LOW_THD`、`PARAM_BATT_CAP_MAH`、`PARAM_BATT_CAP_WH`。項目別にP群の書式・値・範囲エラーとNが適用される。保護・未確認項目は製品に送信しない。

## 6. QR読取・製造情報書込み

| 実行コマンド | 想定エラーコード（A以外） | 日本語コメント |
|---|---|---|
| `QR_SCAN <timeout_ms>` | `ERR:QR_TIMEOUT_RANGE`, `ERR:QR_NO_TRIAL`, `ERR:QR_DISABLED`, `ERR:QR_BUSY`, `ERR:QR_INPUT_BUSY`, `ERR:QR_UART` | TEST_START後、100～60000msを指定し取得開始。受付OKは読取完了ではない。 |
| `QR_GET? [取得ID]` | R群 | 直前のQR原文。読取未完了・期限切れ等はR群。 |
| `QR_DATA? [取得ID]` | R群 | SS書込予定DATAを確認。成功した照会により書込み許可条件成立。 |
| `QR_WRITE [取得ID]` | R群, `ERR:QR_NOT_REVIEWED`, `ERR:QR_BUSY`, `ERR:NF55G_NOT_CONNECTED`, `ERR:SS_DATA`, `ERR:<NF55G理由>`, `ERR:QR_WRITE:<NF55G理由>:AMBIGUOUS=1` | QR_DATA?確認後にSS書込み。実行した取得IDは消費される。 Timeouts等の成否不明は専用形式。 |
| `QR_CANCEL` | `ERR:UNEXPECTED_PAYLOAD` | 直前の取得を無送信で破棄。 |

### R：QRの取得状態・読取失敗（GET、DATA、WRITEで取得状態に応じて応答）

| ATE応答 | 日本語コメント |
|---|---|
| `ERR:QR_ID` | 取得ID文字種／長さ不正。ID省略は許可。 |
| `ERR:QR_NO_TRIAL` | 試験期間外。TEST_STARTが必要。 |
| `ERR:QR_STALE_ID` | 指定IDが現在の試行・取得と一致しない。 |
| `ERR:QR_IDLE` | 取得開始前、取消後、または現在有効なQRなし。 |
| `ERR:QR_ARMING` | HOST読取り受付の応答待ち。読取完了ではない。 |
| `ERR:QR_READING` | QR読取り中。期限内で完了を待つ。 |
| `ERR:QR_CONSUMED` | 既に書込みに使用した取得。再取得が必要。 |
| `ERR:QR_TIMEOUT` | 読取期限到達。再読取りが必要。 |
| `ERR:QR_FRAME` | QR HOSTレコード形式／長さが不正。 |
| `ERR:QR_UART` | QR HOSTとのUART送受信異常。 |
| `ERR:QR_HOST_RESTART_OR_DISCONNECT` | QR HOST再起動、切断、または有効受付状態の喪失。 |
| `ERR:QR_SEQUENCE` | HOSTレコードの連番が不連続。 |
| `ERR:QR_HOST_ERROR` | HOSTがエラー種別のレコードを通知。 |
| `ERR:QR_HOST_DROP` | HOSTの欠落数、フラグ、統計データに異常。 |
| `ERR:QR_QR_LENGTH` | QRラベル文字数不正（QR readerの `QR_LENGTH` にセッション側が `QR_` を付加）。 |
| `ERR:QR_QR_CHAR` | QRラベル文字種不正。同じく接頭辞が重複する現実装。 |
| `ERR:QR_QR_DATE` | 製造年週等の日付情報不正。 |
| `ERR:QR_QR_SERIAL` | 製品号機の形式不正。 |
| `ERR:QR_QR_RX_OVERFLOW` | QR PIO受信バッファオーバーフローを取得処理が通知。 |
| `ERR:QR_QR_UART_FRAME` | QR PIO受信時のUARTフレーミング異常（接頭辞重複は現実装）。 |
| `ERR:QR_MANUFACTURING_SETTINGS` | ADU/BBU製造情報設定ファイル欠落・設定Revision不正。 |
| `ERR:QR_MANUFACTURING_SETTINGS:<項目>` | ADU_REV、ADU_LOT、ADU_SRL、BBU_REV、BBU_LOT、BBU_SRLの指定項目の桁・文字・値不正。 |
| `ERR:QR_<例外文字列>` | HOSTレコードのHEX・ASCII復号等の例外文言を直接付加する経路あり。固定列挙外は原文保存。 |

**QR SS通信:** `ERR:CME`／`PME`／`SQE`／`MCM`／`FUE`／`NAK` 等の明確な拒否は通常形式。`ERR:QR_WRITE:ACK_TIMEOUT:AMBIGUOUS=1`、`ERR:QR_WRITE:RESP_TIMEOUT:AMBIGUOUS=1`、`ERR:QR_WRITE:FINAL_BCC_FRAME:AMBIGUOUS=1`、`ERR:QR_WRITE:UART:AMBIGUOUS=1`、`ERR:QR_WRITE:HWE:AMBIGUOUS=1` は書込み成否不明。既存取得を再利用しない。明示INFO_REFRESHで読戻しを行い、ATE側で確認する。

## 7. 校正（DMM取得・AD書込み・AR読戻し）

回路別の書式は `<回路>`＝対象回路名、`<A/B>`＝AまたはB。同一試行を条件とし、2026-12-24改版ではSD記録可否とAD/ARの実行条件を分離した。SD異常だけで `CAL_NO_ACTIVE_TRIAL` にはならない。

| 実行コマンド | 想定エラーコード（A以外） | 日本語コメント |
|---|---|---|
| `CAL_MEASURE <回路> <A/B> <期限ms> <測定指令>` | C1群、C2群 | DMMを使用して測定、現在試行にCache。 |
| `CAL_MEASURE_<回路> <A/B> <期限ms> <測定指令>` | C1群、C2群 | 回路名付きの測定入口。 |
| `CAL_MEASUREMENT? <取得ID>` | `ERR:CAL_ACQUISITION_ID`, `ERR:CAL_MEASUREMENT_INVALID`, `ERR:CAL_MEASUREMENT_VALUE` | ID指定測定値照会。無効・失効値は返さない。 |
| `CAL_MEASUREMENT_<回路>? <A/B>` | `ERR:CAL_POINT`, `ERR:CAL_MEASUREMENT_INVALID`, `ERR:CAL_MEASUREMENT_VALUE` | 現在試行の直近測定値照会。 |
| `CAL_WRITE <取得ID>` | `ERR:CAL_WRITE_ARGUMENTS`, `ERR:CAL_ACQUISITION_ID`, C3群、C4群（prefix=`CAL_WRITE`） | 旧ID指定互換入口。許可された対象・点のみ。 |
| `CAL_WRITE_<回路> <A/B>` | `ERR:CAL_WRITE_ARGUMENTS`, C3群、C4群（prefix=`CAL_WRITE`） | 回路・点の照会済み測定値による明示AD書込み。 |
| `AD_<TYPE>_<A/B>_<VALUE>` | `ERR:AD_ARGUMENTS`, `ERR:AD_TYPE`, `ERR:AD_POINT`, `ERR:AD_VALUE`, `ERR:CAL_WRITE_DISABLED`, `ERR:CAL_NO_ACTIVE_TRIAL`, `ERR:CAL_SAMPLE_IDENTITY`, C4群（prefix=`AD_WRITE`） | 人の実測値直接指定によるAD書込み。DMM Cacheは不要。 |
| `AD_READ_<回路> <A/B>` | `ERR:AD_READ_ARGUMENTS`, `ERR:CAL_READBACK_DISABLED`, `ERR:CAL_NO_ACTIVE_TRIAL`, `ERR:CAL_SAMPLE_IDENTITY`, `ERR:AD_READ_TARGET`, `ERR:AD_CALC_UNAVAILABLE` | 直近正常AD応答のcalcを返すだけ。製品へ再送しない。 |
| `AR_READ_<回路> <A/B>` | `ERR:AR_READ_ARGUMENTS`, `ERR:CAL_READBACK_DISABLED`, `ERR:CAL_NO_ACTIVE_TRIAL`, `ERR:CAL_SAMPLE_IDENTITY`, `ERR:AR_READ_TARGET`, `ERR:NF55G_NOT_CONNECTED`, `ERR:AR_READ_RESPONSE`, `ERR:AR_READ_TIMEOUT`, `ERR:AR_READ_<NF55G理由>:AMBIGUOUS=<0/1>` | 実NF55G AR読出し、選択点REFの小数点付き十進表示。ACK/RESP timeoutは専用TIMEOUTにまとめる。 |
| `AR_NF_READ_<回路> <A/B>` | `ERR:AR_NF_READ_ARGUMENTS`, `ERR:CAL_READBACK_DISABLED`, `ERR:CAL_NO_ACTIVE_TRIAL`, `ERR:CAL_SAMPLE_IDENTITY`, `ERR:AR_NF_READ_TARGET`, `ERR:NF55G_NOT_CONNECTED`, `ERR:AR_NF_READ_RESPONSE`, `ERR:AR_NF_READ_TIMEOUT`, `ERR:AR_NF_READ_<NF55G理由>:AMBIGUOUS=<0/1>` | 実ARの診断用整数表示。 |
| `AD_VERIFY` / `AD_VERIFY_<回路>` | `ERR:VERIFY_DISABLED` | 旧Pico内比較機能は停止済み。ATEで照合する。 |

### C1：校正測定の受付・取得条件

| ATE応答 | 日本語コメント |
|---|---|
| `ERR:CAL_ARGUMENTS` | 測定指令の引数形式／個数不正。 |
| `ERR:CAL_MEASUREMENT_TARGET` | 取得対象回路・点が不正。 |
| `ERR:CAL_TIMEOUT` | 期限指定不正、または総期限内に取得完了しない。 |
| `ERR:CAL_ASCII` | 測定指令のASCII形式不正。 |
| `ERR:CAL_DISABLED` | 外部測定器リンク無効。 |
| `ERR:CAL_BUSY` | 通信・取得処理中。 |
| `ERR:CAL_NO_ACTIVE_TRIAL` | 現在のTEST試行がない。 |
| `ERR:CAL_MEASUREMENT_BUSY` | 前回の測定取得が未完了。 |
| `ERR:CAL_MEASUREMENT_COMMAND` | 対応外の測定指令。 |

### C2：校正測定の機器応答・取得値

| ATE応答 | 日本語コメント |
|---|---|
| `ERR:CAL_METER_FUNCTION` | DMM測定機能が要求したDCV等と一致しない。 |
| `ERR:CAL_METER_TRIGGER` | ADC測定トリガ条件不一致。 |
| `ERR:CAL_METER_RECALL` | DMMの測定値呼出し条件不一致。 |
| `ERR:CAL_METER_EVENT` | DMM測定イベント状態不正。 |
| `ERR:CAL_MEASUREMENT_OVERRANGE` | DMM測定オーバーレンジ。 |
| `ERR:CAL_MEASUREMENT_VALUE` | 取得値の文字列・指数・数値形式等が不正。 |
| `ERR:CAL_MEASUREMENT_RAW` | 保存用測定原文が不正。 |
| `ERR:CAL_RESPONSE_FRAME` | 中継応答の形式不正。 |
| `ERR:CAL_STALE` | 試行・取得状態が既に失効。遅着値は採用しない。 |
| `ERR:CAL_CANCELLED` | 測定取得を取消し、取得値を無効化した。 |
| `ERR:CAL_<中継理由>:AMBIGUOUS=<0/1>` | 第8節の `ERR:EXT_...` から `EXT_` を `CAL_` へ変更して返す。DMM通信異常・結果不明。 |
| `ERR:CAL_<中継開始時理由>` | リンク開始時の例外をCAL接頭辞で返す経路（例 BUSY、RECOVERY_REQUIRED）。 |

### C3：校正書込み・読戻しの試行／保護条件

| ATE応答 | 日本語コメント |
|---|---|
| `ERR:CAL_WRITE_DISABLED` | AD書込み機能が個体設定で無効。 |
| `ERR:CAL_READBACK_DISABLED` | AD/AR読戻し機能が個体設定で無効。 |
| `ERR:CAL_NO_ACTIVE_TRIAL` | TEST_START前、TEST_END後、CONTのみの期間。SD保存異常そのものではない。 |
| `ERR:CAL_SAMPLE_IDENTITY` | INFO Cache未取得・無効、対応FW（S1.14B）でない、6桁号機不正、号機照合設定による不許可。 |
| `ERR:CAL_WRITE_TARGET` | 書込み対象・点が不正、取得との対応不一致。 |
| `ERR:CAL_WRITE_NOT_QUERIED` | 該当測定値をATEで事前照会していない。 |
| `ERR:CAL_MEASUREMENT_INVALID` | 未取得、既使用、失効等により測定値が利用できない。 |
| `ERR:CAL_CALIBRATION_UNIT` | 測定値の単位が校正対象の換算条件と一致しない。 |
| `ERR:CAL_WRITE_COMMAND` | 内部校正書込み入口の未認識名（通常parserからは到達しない防御分岐）。 |
| `ERR:AD_CALC_UNAVAILABLE` | 該当点の同一試行の正常AD応答calcがない、または失効した。 |
| `ERR:AD_READ_TARGET` / `ERR:AR_READ_TARGET` / `ERR:AR_NF_READ_TARGET` | 指定回路・校正点が不正。 |

校正の引数エラー：`ERR:AD_ARGUMENTS` は直接AD形式不正、`ERR:AD_TYPE` はTYPE不正、`ERR:AD_POINT` はA/B以外、`ERR:AD_VALUE` は直接AD入力値の変換不正。`ERR:CAL_ACQUISITION_ID` は取得ID形式不正。`ERR:CAL_POINT` は照会点不正。`ERR:CAL_WRITE_ARGUMENTS`、`ERR:AD_READ_ARGUMENTS`、`ERR:AR_READ_ARGUMENTS`、`ERR:AR_NF_READ_ARGUMENTS` はそれぞれの引数不正。

### C4：AD書込み固有（prefixに注意）

| 直接指定AD | 測定Cache書込み | 日本語コメント |
|---|---|---|
| `ERR:AD_WRITE_VALUE` | `ERR:CAL_WRITE_VALUE` | 実測値を有限のfloat32に変換できない。 |
| `ERR:AD_WRITE_TARGET` | `ERR:CAL_WRITE_TARGET` | 校正対象回路／点不正。 |
| `ERR:AD_WRITE_SETTINGS` | `ERR:CAL_WRITE_SETTINGS` | calibration_limits.pyの設定・Revision・境界値不正。必須6点の範囲保護を維持し、送信しない。 |
| `ERR:AD_WRITE_RANGE` | `ERR:CAL_WRITE_RANGE` | 実測絶対値が指定回路A/Bの書込み許容範囲外。送信しない。 |
| `ERR:AD_WRITE_RESPONSE:AMBIGUOUS=1` | `ERR:CAL_WRITE_RESPONSE:AMBIGUOUS=1` | AD応答のTYPE／点／ADC／計算値不正（NaN/Inf等を含む）。既に書込んだ可能性あり。 |
| `ERR:AD_WRITE_<NF55G理由>:AMBIGUOUS=<0/1>` | `ERR:CAL_WRITE_<NF55G理由>:AMBIGUOUS=<0/1>` | AD通信結果。`NAK`、`ACK_TIMEOUT`、`RESP_TIMEOUT`、`FINAL_BCC_FRAME`、`UART`、`BUSY`、製品エラー6種を理由に展開。 |

`ERR:AR_READ_RESPONSE` / `ERR:AR_NF_READ_RESPONSE`：AR応答の選択点REF等が不正。`ERR:AR_READ_TIMEOUT` / `ERR:AR_NF_READ_TIMEOUT`：ACKまたは応答時間超過。ARは書込みではない。AD書込み・AR読戻しで規定外の自動Command Retryを追加しない。

## 8. 外部測定器中継（DMM）・HOST管理

| 実行コマンド | 想定エラーコード（A以外） | 日本語コメント |
|---|---|---|
| `EXT_QUERY <期限ms> <指令>` | E1群、E2群 | 外部測定器の原文応答取得。期限1～10000ms、指令最大192byte。 |
| `EXT_QUERY_VALUE <期限ms> <指令>` | E1群、E2群、`ERR:EXT_VALUE:AMBIGUOUS=0` | 数値応答専用。不正数値は数値として返さない。 |
| `EXT_SEND <期限ms> <指令>` | E1群、E2群（特にUNEXPECTED_DATA） | 送信のみ。機器へ送信されたことと機器実行成功は別。 |
| `HOST_INFO? METER` | H群 | HOST識別・FW・boot nonce・状態確認。 |
| `HOST_RESET METER` | H群 | HOSTリセット要求。受理応答と新nonceの起動確認は別。 |

### E1：外部中継受付エラー（送信前）

全て `ERR:EXT_<理由>:AMBIGUOUS=0` の形式。例 `ERR:EXT_COMMAND_LENGTH:AMBIGUOUS=0`。

| 理由 | 日本語コメント |
|---|---|
| `REQUEST_BYTES` | 中継要求データ型／バイト形式不正。 |
| `REQUEST_FORMAT` | 期限／本文の区切り等の要求書式不正。 |
| `TIMEOUT` | 期限指定不正（1～10000ms外）または未送信の期限切れ。 |
| `COMMAND_LENGTH` | 指令本文が空、または192byte超過。 |
| `COMMAND_ASCII` | 指令本文のASCII文字種不正。 |
| `DISABLED` | 外部測定器中継が有効になっていない。 |
| `BUSY` | 先行処理中。 |
| `RECOVERY_REQUIRED` | HOSTの異常が保持されており復帰が必要。 |

### E2：外部中継実行時・通信エラー

全て `ERR:EXT_<理由>:AMBIGUOUS=<0/1>` の形式。未送信が確認できる場合0、送信後・結果不明なら1（HOST通知のフラグを反映）。タイムアウトの詳細接尾辞等はHOST FWが返す理由を保持する。

| 理由 | 日本語コメント |
|---|---|
| `LINK_NOT_READY` | HOST／USB CDC／測定器の準備未完了。 |
| `TIMEOUT` | 要求総期限内に処理できなかった。 |
| `TIMEOUT_RX<n>_T<t>_C<c>_X<tail>` | HOSTの詳細timeout。n=受信byte数、t=送信完了0/1、c=応答完了0/1、tail=末尾最大4byteのHEX（受信なしはNONE）。例 `ERR:EXT_TIMEOUT_RX0_T1_C0_XNONE:AMBIGUOUS=1`。校正取得ではCAL接頭辞。 |
| `HOST_IDENTITY` | HOST個体ID・FW・セッション情報不一致。 |
| `SESSION_EXHAUSTED` | セッション内要求番号枯渇。 |
| `RECOVERY_REQUIRED` | 異常保持により復帰が必要。 |
| `RECOVERY_FAILED` | 明示次要求前の復帰処理が失敗。 |
| `RECOVERY_TIMEOUT` | 復帰処理が総期限内に成立しなかった。 |
| `CANCELLED` | 外部要求を取消。 |
| `UART` | 親Pico～HOST間UART入出力異常。 |
| `RESPONSE_FRAME` | HOST応答種別・形式・終端等が不正。 |
| `UNEXPECTED_DATA` | 応答不要指令に対してデータを受信した。 |
| `RESPONSE_TOO_LONG` | 測定器応答が規定の最大192byteを超えた。 |
| `EXTRA_DATA` | 応答終端後の余分な受信データ。 |
| `DISCONNECTED` | 測定器／USB接続が切断された。 |
| `PARENT_RESTART` | 親Picoのsessionが変化した。 |
| `REPLAY_REQUEST` | 古い要求・重複要求をHOSTで拒否。 |
| `BUSY` | HOSTが既に別要求を処理中。 |
| `REQUEST_FORMAT` / `COMMAND_ASCII` | HOST側でも要求／コマンド本文不正を検出。 |
| `USB_RX_XFER` / `USB_TX_XFER` | USB CDC受信／送信転送失敗。 |
| `CONTROL_START` / `CONTROL_XFER` / `CONTROL_TIMEOUT` | USB制御転送の開始失敗／転送異常／期限超過。 |
| `TX_PARTIAL` / `TX_FLUSH` | USB CDCの部分送信／送出完了異常。 |
| `USB_INIT` | USB HOST初期化失敗。 |
| `VALUE` | EXT_QUERY_VALUEの応答が許容する数値形式でない。`AMBIGUOUS=0`。 |
| `<HOST通知理由>` | HOST Eフレーム内の英数字・アンダースコアの理由を親が展開する。未知の理由は原文を保存し現行HOSTソースと照合。 |

### H：HOST管理コマンド固有

| ATE応答 | 日本語コメント |
|---|---|
| `ERR:HOST_MANAGEMENT_DISABLED` | HOST管理機能が無効。 |
| `ERR:BUSY` / `ERR:HOST_BUSY` | 親またはHOSTが処理中。 |
| `ERR:HOST_MANAGEMENT_COMMAND` | 内部管理要求名不正（通常parserではINFO/RESETのみ）。 |
| `ERR:HOST_SESSION_EXHAUSTED` | 管理要求番号枯渇。 |
| `ERR:HOST_RESPONSE_FRAME` | 管理応答形式不正。 |
| `ERR:HOST_HOST_IDENTITY` | HOST個体ID、FW、challenge、state不一致。現実装の接頭辞重複。 |
| `ERR:HOST_TIMEOUT` | HOST管理応答待ち期限切れ。 |
| `ERR:HOST_UART` | HOST管理中のUART異常。 |
| `ERR:HOST_RESULT_UNKNOWN` | RESET操作の成否確認ができなかった。新nonceで確認するまで再操作しない。 |
| `ERR:HOST_RESET_NOT_CONFIRMED` | RESET後のINFOで旧boot nonceのまま。再起動未確認。 |
| `ERR:HOST_MANAGEMENT_FORMAT` | HOST側管理フレームの形式不正。 |
| `ERR:HOST_SESSION_MISMATCH` | 管理session不一致。 |
| `ERR:HOST_REPLAY_REQUEST` | 管理要求番号再使用。 |
| `ERR:HOST_CHALLENGE_EXPIRED` | RESET用challenge期限切れ／不一致。 |

`HOST_INFO? METER` は `OK:HOST_INFO:...:NOT_READY/BUSY/FAULT` を返すことがある。これはERR文字列ではないがHOST状態異常として扱う。RESET受理 `OK:HOST_RESET_ACCEPTED:...` も完了保証ではなく、`HOST_INFO? METER` により `OK:HOST_RESET_DONE:...` の新nonce・状態を確認する。

## 9. 試験開始・終了／SD Logger／RTC／自己診断

| 実行コマンド | 想定異常応答（A以外） | 日本語コメント |
|---|---|---|
| `TEST_START` | `ERR:LOGGER_UNAVAILABLE`, `ERR:BUSY`, `ERR:<Logger例外>` | 試行開始。先行記録終了不能、連続ログ中等はBUSY。SD異常だけで試行受付を拒否しない。 |
| `TEST_END` | `ERR:LOGGER_UNAVAILABLE`, `ERR:BUSY`, `ERR:<Logger例外>` | 試行終了、ログ確定要求。SD保存異常は自己診断で確認。 |
| `LOG_CONT_START` | `ERR:LOGGER_UNAVAILABLE`, `ERR:BUSY`, `ERR:<SD状態/Logger例外>` | 連続記録開始。試行中・SD異常等。 |
| `LOG_CONT_STOP` | `ERR:LOGGER_UNAVAILABLE`, `ERR:BUSY`, `ERR:<SD状態/Logger例外>` | 連続記録停止。 |
| `SD_STATUS?` | `ERR:LOGGER_UNAVAILABLE`, `ERR:BUSY`, 下記SD状態（ERRなし）、`ERR:<Logger例外>` | SDの現在状態を返す。 |
| `SD_USAGE?` | `ERR:LOGGER_UNAVAILABLE`, `ERR:BUSY`, `ERR:<Logger例外>` | SD使用容量・割合。 |
| `LOG_DROP_COUNT?` | `ERR:LOGGER_UNAVAILABLE`, `ERR:BUSY`, `ERR:<Logger例外>` | ログ欠落数。非ゼロはERRではないが記録欠落。 |
| `SD_REINIT` | `ERR:LOGGER_UNAVAILABLE`, `ERR:BUSY`, `ERR:<SD状態/Logger例外>` | SD再認識。TEST試行中、連続記録中は禁止。 |
| `RTC_DATE?` | `ERR:RTC_UNAVAILABLE`, `ERR:NO_RTC`, `ERR:RTC_READ_SHORT`, `ERR:BCD value out of range`, `ERR:<RTC例外>` | RTC日付読取り異常。 |
| `RTC_TIME?` | 同上 | RTC時刻読取り異常。 |
| `RTC_DATETIME?` | 同上 | RTC日時読取り異常。 |
| `RTC_SET_<YYYYMMDD>_<HHMMSS>` | `ERR:RTC_UNAVAILABLE`, `ERR:NO_RTC`, `ERR:RTC_SET format must be YYYYMMDD_HHMMSS`, `ERR:RTC_SET value must be decimal digits`, `ERR:<year/month/day/hour/minute/second> out of range`, `ERR:<RTC例外>` | 治具RTCの設定。書式、数字、暦・時刻範囲を確認。NF55G時刻設定のCLOCK_SYNCとは別。 |
| `RTC_CHECK?` | `ERR:RTC_UNAVAILABLE`, `NG`, `ERR:<RTC例外>` | RTC自己確認（NGは診断結果）。 |
| `*IDN?` | `ERR:DIAG_UNAVAILABLE` | 治具識別。 |
| `PICO_SELF_CHECK?` | `ERR:DIAG_UNAVAILABLE`, `NG:<詳細>` | UART／RTC／LOGGER／直前試行ログ状態・欠落数の診断。 |
| `NF_COMM_CHECK?` | `ERR:DIAG_UNAVAILABLE`, `ERR:NF55G_NOT_CONNECTED` | 現行dispatcherはNF55G実通信診断を行う実装ではない。明示Refreshで通信を確認。 |
| `COMM_STATUS?` | `ERR:DIAG_UNAVAILABLE`, `NG:NO_PROTOCOL` | プロトコル未接続を診断。正常応答 `OK:state=...` は製品通信成功保証でない。 |
| `RETRY_COUNT?` | `ERR:DIAG_UNAVAILABLE` | 直近通信のCommand Retry／Response Retry数。再送非ゼロはERRではない。 |

### SD状態／Logger例外の日本語コメント

| 状態／エラー文字列 | 日本語コメント |
|---|---|
| `NO_CARD` / `ERR:NO_CARD` | SDカード未認識・未装着。 |
| `MOUNT_ERR` / `ERR:MOUNT_ERR` | SDマウント／初期化失敗。 |
| `OPEN_ERR` / `ERR:OPEN_ERR` | ファイルを開けない。 |
| `WRITE_ERR` / `ERR:WRITE_ERR` | ログ書込み・同期処理異常。 |
| `FULL` / `ERR:FULL` | SD空き容量不足。 |
| `ERR:COMM_BUSY` | NF55G通信中のためSD操作不可。 |
| `ERR:FILE_EXISTS` | ファイル名競合。既存ログを保護。 |
| `ERR:FILENAME` | 保存先ファイル名形式不正。 |
| `ERR:LOGGER_UNAVAILABLE` | Logger未生成・未接続。 |
| `ERR:<Logger例外>` | 実装が例外メッセージを渡すため、発生文言は環境・SDドライバに依存。 |
| `ERR:RTC_UNAVAILABLE` | RTC処理が未生成・未接続。 |
| `ERR:NO_RTC` | RTC I2C応答異常。 |
| `ERR:RTC_READ_SHORT` | RTCのレジスタ読取りデータ不足。 |
| `ERR:BCD value out of range` | RTCから得たBCD値が許容範囲外。 |
| `ERR:year out of range` / `month out of range` / `day out of range` / `hour out of range` / `minute out of range` / `second out of range` | RTC設定・読出しの該当年月日時分秒が範囲外。各文字列にERR:が付く。 |
| `ERR:<RTC例外>` | RTC/I2C例外メッセージ。固定コード以外は原文保持。 |

PICO_SELF_CHECK? の `NG:ATE_UART=...;NF55_UART=...;RTC=...;LOGGER=...;TEST_LOGGER=...;TEST_LOG_DROP=...` は治具・ログの自己診断で、製品不合格とは別。`TEST_START`／`TEST_END`のOKはSD保存成功を保証しない。ログ用の内部 `SELF_CHECK_NG`、`COMM_STATUS_NG` 等はATEへの `ERR:` 固定応答ではない。

## 10. ATE側でのエラー処理方針（参考）

1. コマンド名、送信時刻、受信原文（終端除去前も必要に応じ保持）を記録する。
2. `ERR:` 応答を測定値・合格判定に使用しない。`NG:`／`NG` およびSD状態異常も別途評価する。
3. `CACHE_INVALID` は対応する明示Refresh・再取得へ戻る。単に同じQueryを連続送信しても解消しない。
4. 受信書式／引数／校正設定範囲のエラーは入力・試験プログラム・設定を修正する。保護を解除するための値の補正は行わない。
5. ACK/RESP timeout、最終BCC異常、UART、HWE、`AMBIGUOUS=1` は実行成否が不明な場合として扱い、特にAD・SS・制御の自動再実行を避ける。規定のCache失効後、明示読戻しで状態を確認する。
6. QR/DMMの読取待ち・HOST準備未完了は書込み失敗と区別する。HOSTの旧要求も自動再送しない。
7. 未知の理由や例外文字列を切り捨てず、原文とログを保存し設計側に確認する。無応答・ATE応答送信側UART障害は `ERR:` が返らないことがあるためATE側timeoutも必要。

## 11. 根拠・更新管理

- `docs/ATE_Command_Master.md`、`docs/Protocol_State_Machine.md`、`docs/Logger_SD_Spec.md`、`AGENTS.md`
- `src/ate_server.py`、`src/command_parser.py`、`src/main.py`、`src/command_dispatcher.py`、`src/nf55_command.py`、`src/nf55_protocol.py`、`src/config.py`
- `src/qr_write_session.py`、`src/qr_reader.py`、`src/qr_pio_rx.py`
- `src/calibration_acquisition.py`、`src/calibration_measurement.py`、`src/calibration_write.py`、`src/calibration_guard.py`
- `src/external_instrument_contract.py`、`src/external_instrument_link.py`、`src/external_instrument_relay.py`、`firmware/usb_submcu_external_meter_host/relay_host.c`、`relay_main.c`、`relay_cdc_guard.c`
- `src/logger.py`、`src/sd_sink.py`、`src/rtc_driver.py`、`src/diagnostic.py`
- 本一覧は既存仕様／現行実装の整理であり、通信仕様・FW・設定値・Open Issueを変更または確定するものではない。
