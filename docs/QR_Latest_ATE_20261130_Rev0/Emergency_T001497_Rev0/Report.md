# NF55G 実機デバッグ緊急調査 T001497 Rev.0

2026-11-30。QR_HOST_ERRORとERP_SET通信異常を分離して調査。広範囲のFW変更なし。ATEのID不要仕様、QR取得失敗時の製品書込み禁止は保持。

## QR：確認できた発生条件

src/qr_write_session.pyの_recordで、正常に構造を読めたHOSTレコードkind=7/9/10/13をHOST_ERRORへ集約する。例外捕捉時に親状態がARMINGまたはREADINGならfailでERROR・raw/dataなし・reviewed=Falseとなる。requireはREADY以外を拒否するのでGET/DATA/WRITEが同じ保持エラーを返し、製品SS送信には進まない。

| kind | 子機の送出条件 |
|---|---|
| 7 | tuh_hid_receive_reportの受付失敗 |
| 9 | HID report長64バイト超 |
| 10 | システムクロック設定またはHOST初期化失敗 |
| 13 | qr_error。payloadの1バイトがqr_alt_error_tの詳細値 |

kind13の詳細：1=REPORT_SIZE、2=RESERVED、3=MODIFIER、4=KEY_COUNT、5=KEY、6=DIGITS、7=CHARACTER、8=LENGTH、9=TIMEOUT、10=PROFILE、11=DISCONNECT。TIMEOUTはHOSTの途中入力5秒超で、親QR_SCANの10秒期限とは別。

現行親はkind13のpayload・対象USB addr/instanceをATE応答へ出さない。kind7/9/10/13には取得IDの対応付けがなく、親はARMING/READING中の当該レコードで失敗する。旧入力や別インターフェース由来のエラーが関係する可能性はあるが、T001497の原CSVには内訳がなく未特定。

## 修正前後差分とID管理

[正確な差分](Source_Changes.diff)と[関数単位監査](Reproduction.json)を保存。

- command_parser.parse_ate_command：QR_GET?/QR_DATA?/QR_WRITEの取得ID省略を許可。
- QRWriteSession.require/get/write_data：ID省略なら現在の取得を選択、明示IDなら従来照合。READY・DATA照会済み・消費制御は維持。
- FixtureApp._execute_qr：IDなし応答形式とログ用内部ID保持。
- QRWriteSession.start/poll/_record、PIO UART、ERPプロトコル、時計、子機main/qr_arm_gateはこの修正で変更なし。

ATE取得IDはQ＋nonce16桁＋試行世代8桁＋取得連番8桁。内部HOST要求はLF＋A＋nonce大文字16桁/連番8桁の計24桁＋LF。子機はA＋24桁の16進文字を受理し、現在のキー解放・入力境界まで待ってkind16を返す。親は同じ24バイトの受付応答でARMING→READING。kind17は同じ内部IDの35文字だけ採用し、違うIDはignored加算。ATEにこのIDの返送・照合は不要。QR取得失敗時のSS禁止は維持。

## 二度読み仮説の確認

修正前ソースと修正後ソースの両方で以下を再現し、同じ結果となった。

| 親へのレコード順 | 結果 |
|---|---|
| 有効kind17→有効kind17 | 最初をREADYで保持、次はignored。キャンセルされない。 |
| 有効kind17→kind13 | READYを保持。kind13だけでは取得済みを失効しない。 |
| kind13→有効kind17 | ERROR/HOST_ERRORのまま。後続の正常データを採用しない。 |

子機も正常QR完成時にqr_arm_gate_takeで一度だけ公開し、その受付をdisarmする。次の正常読取りを自動的に同じ受付へ公開しない。qr_errorが入れば子機受付もcancelする。USB切断/再起動のkind1/3/8はREADYも失効させる別経路。したがって単純な「正常に2回読んだから取消」だけでは今回のHOST_ERRORを説明できない。実入力の前後順序・詳細コードの取得が必要。

## QR子機：構成と実機確認の範囲

ソース上：親GP8 TX/GP9 RX、PIO 115200 8N1。子UART0 GP0 TX/GP1 RX、115200 8N1。子USB HOSTはType_C2 GP12/GP13。対象HIDはVID E851/PID1001と既知の記述子完全一致。通常の任意キーボードを汎用認識する実装ではない。

kind1=FW版、kind11=子機ID、kind2=USB VID/PID、kind4/5=HID情報/記述子、kind14=健全性。kind14 payloadは6個のuint32（main_loops、USB frame count、drops、qr_count、hid_count、flags）。flags bit0がqr_enabled、bit3がhealth対応、bit1/2はGP12/13の端子レベルでありUSB正常判定ではない。

実機列挙ではCOM6/親ID69F7D45962CFDFADを確認した。子機の今回の起動・HID認識・生送受信はまだ採取前。以前のUF2反映成功記録を今回のHID動作成功とみなさない。

## ERP：ACK後再送の再現結果

設定：T1=200ms、SE T2=有効ACK後100ms、Command Retry最大1回、Response Retry最大1回。ACK認識は0x06完全一致、成功すればWAIT_RESPONSEへ進む。T2満了時も仕様通りCommand Retryを行う。初回ACKの無視を示す実装ではない。

実ログのticks：初回TX9882、ACK9890（+8ms）、再送9994（ACK後104ms）、応答10007（ACK後117ms）、最終ACK_TIMEOUT/127ms。これは初回ACK後のT2超過→再送→初回遅着応答が再送側WAIT_ACKへ到着という経路と整合する。

MockでTX0、ACK8、応答125msを与えると、WAIT_RESPONSE→COMMAND_RETRY→WAIT_ACK→FAILEDとなり、109ms再送、125msに同じSE応答を記録して最終ACK_TIMEOUT（retry1）を再現。応答80msの対照ではretry0で正常。

重要な実装挙動：_wait_ackはACK待ち中のSTXフレームを読むが、EBでないフレームならループをbreakしてTIMEOUTを返す。この場合は再送側T1の200ms満了前でもACK_TIMEOUTとなる。そのため最終エラー名だけでは「最初のACKを受けなかった」と判断できない。初回応答遅延の製品側原因・物理波形までは未確定。ERP現象はQRのID省略修正とは独立で、T1/T2の無断延長や広範囲変更は行っていない。

## 検証と次の実機採取

[関連40試験](Focused_Tests.log)成功。新しい診断再現はERP2条件＋QR3条件を修正前後で比較。[結果](Reproduction.json)。製品通信・Flash書換えなし。

短時間接続の診断スクリプトemergency_ram_probe.pyを準備。ATE/REPL停止・試験待機を確認してからのみRAMへ記録口を設定する。親子送信要求の実受付バイト、受信UART原文（上限16KiB）、完全HOSTレコード、エラー詳細と親状態遷移を5分間限定で採取し、その後元のメソッドへ戻る。製品SSやERPを自動送信しない。1回読取りと2回読取りの再試験後に回収・解除する。起動レコードは途中からでは取得できないため、必要なら別途子機再起動を行うが現時点では未実行。

ATE/REPL停止の確認を依頼中。実機送受信原文未採取の段階ではQR原因を確定せず、調査継続とする。ログ原本はFドライブ再読取り不可のため既に読めた原文と前報告を参照した。
