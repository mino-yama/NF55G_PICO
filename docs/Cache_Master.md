# Cache / Invalidation / Post-Action Confirmation Master

2026-12-02 方針決定者・山田の明示確認：先のAR=書込み/AD=計算値専用読出しという指示は、両コマンドの理解違いによる指示誤りとして訂正。製品AD=EEPROM書込み＋calc応答、AR=保存補正情報読出し、Pico AR_READ=実AR指定点REF、AD_READ=同一試行の直近正常AD応答calc保存値照会で確定。ATEは単位なし・丸めなし・小数点付き10進数/CRを維持。現行3ファイルは配置済み改版のSHAと一致、追加FW修正/配置なし。名称認識差は人間確認により解消、他の精度/形式/受入Issueは継続。[方針決定・指示訂正記録](AR_AD_Command_Clarification_20261202_Rev0/Decision_Rev1.md)。


2026-12-02 AD_READ_<回路> <A/B>を追加。同一試行/製品/点の直近正常AD応答calcを、丸めず単位なし小数文字列で返す。製品へのAD送信・再書込み・AR代用なし。保存値なしはERR:AD_CALC_UNAVAILABLE、試行外はERR:CAL_NO_ACTIVE_TRIAL。AR_READ実AR読出しは維持。関連IssueはOpen継続。[仕様](AD_Read_20261202_Rev0/Implementation_Rev0.md)。


2026-12-02 ユーザー指示：`AR_READ_<回路> <A/B>`を直近AD参考表示から実NF55G AR読出しへ変更。選択点の整数HEX REF8を丸めず単位なし小数点付き十進数（例1.0）で返す。ARにない小数桁の復元やAD calcによる代用は行わない。既存AR_NF_READ整数診断、試行/個体保護、ACK後T2=100msを維持。配布準備のみ・実機未配置。関連IssueはOpen継続。[仕様・検証](AR_NF_Read_20261202_Rev0/Implementation_Rev0.md)。


2026-12-02 ユーザーの参考確認用途によりAR_READを直近正常AD応答calcの小数参考表示へ変更。試行/製品/回路/点を限定し、NF55GへのAR送信なし。無効時ERR:AR_CALC_UNAVAILABLE、失敗・試行終了等で旧値を返さない。ログにLAST_AD_RESPONSE/NF55G_TX=0を明記。実NF55G AR診断はAR_NF_READへ分離して保持。Host/Mock707件成功、実CSV28コマンド再生成功。開発配布ID `NF55G_Pico_20261202_AR_calc_reference_Rev0`、実機未配置。[新仕様・検証](AR_AD_Calc_Reference_20261202_Rev0/Implementation_Rev0.md)。


2026-11-27 校正改版を実装：校正点はA/B、Cache書込みは回路＋点の一重指定、直接ADもA/B指定へ切替。必須3回路×A/Bの上下限をルートcalibration_limits.pyで管理し、送信直前に共通検証する。旧形式は拒否。現行契約は[校正実装仕様Rev.0](Calibration_AB_Implementation_20261127_Rev0.md)を優先する。以下の過去日付の旧点表記・実装許可待ちは履歴であり現行書式ではない。サンプル個体限定・AR小数保持等のOpen Issueは維持。2026-11-27に親Picoへ配置し、36件読戻し一致・起動・保護処理を確認。[親Pico配置結果Rev.1](Calibration_AB_Pico_Deployment_20261127_Rev1/Result.md)参照。実測校正は未実施。

2026-11-26 直接指定AD: 人の読取り値をATEから指定するAD入口を追加。測定Cacheは参照・自動取得しない。AD正常／成否不明時にDATA／ARと同回路のDMM Cache A／B・照会済み記録を失効。正常応答の対象・ADCを検証した場合のみ同試行のAD_VERIFY用比較元を記録し、同点の後続AD成否不明時は旧比較元を破棄。AR／STATUS／INFOへの応答転用なし。[契約](AD_Direct_ATE_20261126_Rev0.md)。

2026-11-23 QR書込みCache追加: `QRWriteSession`に起動nonce／試行世代／取得ID・原文35文字・SS DATA・READY・照会済み状態を保持。既存製品INFO Cacheとは別。QR_SCANで旧値を破棄し、最初の完成1件だけ固定、READY後の入力で置換しない。QR_DATA?は取得済み値の照会だけ。QR_WRITE実行結果で使用取得値を消費し、SS成功／ambiguous時はDATA／INFOをINVALID。TEST_START新世代／TEST_END成立／取消で旧取得値を失効。親受付前からHOST内で処理中の遅着を識別するwire境界は未実装。[仕様と限界](QR_Hardware_Integration_20261123_01/SS_Workflow_Spec_20261123_Rev0.md)。

2026-11-23 ADC取得接続: 採用済みCAL_MEASUREで現試行/対象/A-B/tokenを照合し、同点旧値を取得前に失効。7355 DCV完成応答を検証後だけ保存し、OL/演算エラー・失敗・取消・旧試行では復活させない。電流の測定値は厳密V→mV正規化、校正候補は同じ数値のA、元rawはV原文保持。CAL_MEASUREMENT?はCacheのみ。TEST_END/再STARTの全失効を維持し、NF読出しCacheとは分離。全497回帰成功。[仕様](ADC_Acquisition_20261123_01/ADC_Acquisition_Spec_Rev0.md)。

2026-11-19シャント換算追加: ユーザー指定50A/50mVに従い、電流2系統のmV値を親Picoの`get_calibration(token)`で同じ数値のAへ換算する。測定Cacheは原文・元のmV値を保持し変更しない。BATT_VはVのまま、対象と単位が不一致なら候補取得を拒否する。換算候補取得では再測定・AD送信しない。[詳細](ADC_Calibration_Development_20261119.md)。

2026-11-19 ADC測定Cache基盤: 製品読出しCacheと別の`CalibrationMeasurements`を追加。3系統×A/B、試行/取得token照合、取得開始時の旧値破棄、完成済み単一数値だけの保持、遅着/重複拒否、TEST_END成立時の全失効、再START時の世代更新を実装。書込み完了/成否不明時用の`discard`は内部入口のみでAD結果への接続は未実装。正式ATE取得/照会/書込み・CDC・換算は未実装、時間期限は未確定。[内部仕様と検証範囲](ADC_Calibration_Development_20261119.md)。

2026-11-14追加要件（未実装）: DMM/QR取得値をCacheしATEへ返し、ATE確認後の別の明示書込み指令でそのCache値を利用する。対象・補正点・試行/取得との対応を照合し、ATEが確認した値と送信値の同一性を保証する。取得失敗・不完全データをVALIDにせず、INVALID/欠落/不一致のCacheでは書込みを送信しない。Cache利用書込み時に再取得しない。書込み完了で使用Cacheを破棄し、TEST_ENDでは当該試行の全DMM/QR取得Cacheと未完了要求を失効させる。遅着で復活させず、再使用には再取得・ATE確認を必要とする。成否不明もHard Rule 15に従い関連CacheをINVALIDにする。ログ履歴は消去しない。正式Cache名・追加の時間期限・完了単位等は未確定。以下の既存Cache一覧や失効実装を変更済みとは扱わない。[確定要件](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Acquired_Value_Write_Requirement_Rev0.md)。

通信仕様基準: `reference/RW11用電源通信仕様書r1.pdf`（GVT-284454-001-00、初版 2026/9/4）。基準切替日: 2026-09-07。D6は過去比較用。未確定事項・暫定値は引き続きOpen Issuesに従う。
Revision: Rev.0

## Cache list
DATA, STATUS, INFO, BC, AR, D2, D3, D4, EL_01, EL_09, EL_17, EL_25, OL_01, OL_09, OL_17, OL_25, OL_33, OL_41, OL_49, OL_57, FD.

Power-on: all INVALID.

## Rules
- Query never triggers NF55G communication.
- Refresh invalidates target before transaction.
- Refresh success -> VALID.
- Refresh failure -> remains INVALID.
- Never restore old cache after failed refresh.
- VALID means last fetch/decode was successful, not that the data is current now.
- Control response status does not update STATUS cache.
- 2026-11-11: 受付済みTEST_STARTごとに全製品CacheをINVALIDにする。再STARTでも同じ。拒否されたSTARTでは失効させない。自動Refreshは行わない。QR受信状態とログ用S/Nも新試行へ引き継がない。

## Master
| Command | Success VALID | Success INVALID | Post |
|---|---|---|---|
| DATA_REFRESH | DATA | - | DATA query |
| STATUS_REFRESH | STATUS | - | STATUS query |
| INFO_REFRESH | INFO | - | INFO query |
| SP | - | DATA/STATUS/INFO | INFO_REFRESH |
| RP | - | DATA/STATUS/INFO | INFO_REFRESH |
| SE | - | DATA/STATUS | STATUS_REFRESH |
| SC | - | DATA/STATUS | DATA_REFRESH |
| SS | - | DATA/INFO | INFO_REFRESH |
| SL | - | DATA | DATA_REFRESH |
| BC START | BC | DATA/STATUS | BC query |
| BC STOP | - | BC/DATA/STATUS | STATUS_REFRESH |
| CN | - | DATA/STATUS | STATUS_REFRESH + ext current |
| CF | - | DATA/STATUS | STATUS_REFRESH + ext current |
| BE | - | DATA/STATUS | STATUS_REFRESH + ext 12V |
| BF | - | DATA/STATUS | STATUS_REFRESH + ext 12V |
| OR | - | DATA/STATUS | STATUS_REFRESH + ext 12V |
| D2 | D2 | DATA | optional DATA_REFRESH |
| D3 | D3 | DATA | optional DATA_REFRESH |
| D4 | D4 | DATA | optional DATA_REFRESH |
| EL | target block | - | EL query |
| OL | target block | - | OL query |
| CD | - | DATA/STATUS/BC | DATA+STATUS_REFRESH |
| CL | - | all EL/OL | EL/OL refresh |
| AD | - | DATA/AR | AR_REFRESH |
| AR | AR | - | AR query |
| FD | FD | old FD | none |
| FU | - | - | ERR:FU_DISABLED |

## Error policy
- Parser rejection: cache unchanged.
- PME/SQE/CME/MCM: existing cache generally unchanged; refresh target remains INVALID if refresh already started.
- ACK_TIMEOUT/RESP_TIMEOUT/final BCC/FRAME/UART/COMM: apply ambiguous invalidation same as success-invalidates.
- HWE: DATA/STATUS invalid at minimum.

## QR Cache追加要件（2026-09-18、未実装）
ATEのPico専用読取開始コマンド後に取得したQR情報をPico側にCacheし、後続のNF55G書込みとログファイル名生成に利用する。
これはNF55Gから取得したINFO Cacheとは別の情報源であり、QR受信だけでINFOをVALIDにしない。
正式Cache名、フィールド、検証条件、再読取・timeout・製品交換時の扱いはOI-23で確定する。既存Hard Rulesの完全Decode・INVALID方針を満たす設計とする。
詳細: [QR読取要件](QR_Reader_Requirements.md)。

### QR原文と解析値（2026-09-18追加、未実装）
QR原文を保存し、ATEの解析指示により版数・製造年・製造週・製造号機等を分解・検証して各項目をCache保持する。
原文取得と解析値の有効性を区別し、部分Decodeや桁数・文字種・範囲不正の結果をVALIDな書込み用Cacheにしない。
ATEは原文取得/解析値取得の各指示で内容を確認する。QR情報とNF55G読出し情報の一致比較は製品PASS/FAIL判定ではない。
具体的な世代管理、再読取時の無効化範囲、照合対象読出しの識別はOI-23で確定する。

### SSへの紐付け方針（2026-09-18ユーザー指定）
読取値の保存Cache名は後日決定し、NF55GのSSコマンドへ紐付ける。各フィールドのSS DATAへの対応は未確定のまま保持する。ATEの明示指示による書込みと、既存SSのDATA/INFO無効化規則を維持する。今回の指定のみではCache追加やSS連携を実装しない。

## 2026-09-26 QR単独試験のRAM Cache
QRReceiverのraw/fields/stateは試験専用で、正式Cache名の確定ではない。開始時に旧値を無効化し、35文字+終端の完全受信・文字種確認後に6項目を同時公開する。
開始前/完了後の入力は破棄。失敗後は旧VALIDへ戻さない。文字列の先頭ゼロを維持。SS/INFOへの転用なし。

## 2026-11-09 EL／OL／FD読出し入口

EL／OLは開始番号に対応する1ブロックだけを開始時にINVALIDにし、START_NO一致と全8件Decode成功後にVALIDへ更新する。Queryは該当ブロックだけを参照し、他ブロックのVALIDを取得済みとは扱わない。FDは最新1回分の64文字を保持し、次のFD_READ開始時に旧値をINVALIDにする。通信失敗・Decode失敗後に旧値を復元しない。不正要求はCache変更前に拒否する。Queryから通信しない。CL後は全履歴がINVALIDとなり、必要ブロックを明示再取得する。ERPと併せた実機確認は後日、今回未実施。

2026-11-09 項目別PARAM: SPの既存無効化規則を共用し、成功／ambiguousでDATA／STATUS／INFOをINVALIDにする。PME／SQE／CME等の明確な拒否とParser拒否ではCacheを保持する。未指定項目は原典の最大値による変更なし指定で送り、INFO Cacheからの自動読出し・自動Refresh・旧値補完は行わない。

2026-11-09 BC実装: STARTは結果更新を伴うため旧BCを処理開始時にINVALID化する。START成功でDATA／STATUSをINVALID、全30文字・8項目Decode成功時だけBCをVALIDにする。STARTのSQE等でも旧BCを戻さない。STOP成功／ambiguousでBC／DATA／STATUSをINVALIDにし、STOP応答からBCを有効化しない。明確なSTOP拒否ではCache保持。BC Queryは保存済み結果のみ。D0結果やControl内Statusからの昇格なし。

## 2026-11-09 SL正式入口のCache契約

LIFE_SET_<VALUE>／LIFE_SET_RAWは既存SL規則を使用する。成功／ambiguous時はDATAだけINVALID。明確なPME／SQE／CMEでは旧Cacheを保持する。SL応答や指定値からCacheをVALIDにしない。後日の範囲外試験では、拒否時も明示DATA_REFRESHを行ってBATT_DEG_TOTAL?を取得し、旧Cacheを実読戻しと扱わない。他Cacheの規則変更なし。
