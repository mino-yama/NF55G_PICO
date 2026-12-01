# QRコード読取・書込み連携要件

2026-12-01 REV Unicode ASCII化：QR HOSTはHID Alt＋5桁で復元したREV欄（文字位置23～25）の半角中点 U+FF65 をASCIIピリオド `.` に変換してから35バイトの固定形式で送る。例 `A5･`→`A5.`、`A5A`はそのまま、`B6･`→`B6.`、`B7B`はそのまま。変換後のQR_GET・SS候補・通信データはASCIIとし、他欄のUnicodeやREV欄の他の非ASCII文字は拒否する。既存のUNIT_REV4生成 `REV3 + ASCII空白` とUARTフレーム長は変更しない。実QRでのHID受信・SS/D5読戻し確認は継続課題。

2026-12-01 ユーザー追加指示：ADU/BBU製造情報6欄を独立Py設定にし、UNITのQR3欄と合わせ明示QR_WRITEで送る。初期値REV/LOT=0000、SRL=000000を承認済み。FW_REV・予約保持、QR_DATA?照会済み、読取時DATA固定を維持。以降の3欄書込み記載は従来工程の履歴。[現行追加仕様](ADU_BBU_Manufacturing_Parameters_20261201_Rev0/Implementation_Rev0.txt)。

2026-11-26 ユーザー確定（OI-23の書込み範囲と温度取得の分離）: 従来の SERIAL_<ITEM>_<VALUE> に関する書込み方式・対象欄の課題は、実装済みの QR_WRITE <取得ID> でUNIT_REV／UNIT_LOT（LOT）／UNIT_SERIAL（SERIAL）の3欄を書き込む方式として確定。汎用SERIAL入口やADU／BBU製造情報6欄への書込み追加を、本工程の残実装として要求しない。QRのREV3文字＋空白→UNIT_REV4文字、YYWW→UNIT_LOT、号機→UNIT_SERIALという承認済み対応を使用し、他の製造情報欄は変更なし指定とする。

ADU／BBUの温度取得は ADU_TEMP?／BBU_TEMP? として既に実装済みの別機能であり、QR_WRITEの書込み対象・未確定事項に含めない。明示 DATA_REFRESH で取得したDATA Cacheを照会し、個別Queryから自動Refreshしない。SS／D5のADU_REV・ADU_LOT・ADU_SERIAL／BBU_REV・BBU_LOT・BBU_SERIALは製造情報であり、温度項目とは別である。今回確定した書込み方式・3欄の範囲は再確認待ちに戻さない。旧QR遅着、電源再投入保持、実SD・量産ATE統合等の残確認とFW_REV照合条件は分けて管理し、OI-23全体を一括Closeしない。下記の過去記載にある9欄書込み要求・ADU／BBU書込値の確認待ちは、現在の3欄工程には適用しない。


2026-11-23 QR→SS承認・実装: ユーザーがUNIT_REV=QR REV3＋末尾空白、UNIT_LOT=YYWW、UNIT_SERIAL=号機6桁、ADU／BBU維持を了承し実行指定。例A1.→`A1. `、2601、000001。親で取得ID付きCache・照会・別指令SS・使用後失効を実装し、2連続読取→SS一回→D5照合を実機成功。型式／REV値固定なし。従前の3→4格納／LOT／号機対応の未回答記述は今回承認で更新されるが、旧資料は履歴として保持。wire上の旧読取境界、量産cold-start、電源再投入保持は未受入。[現仕様](QR_Hardware_Integration_20261123_01/SS_Workflow_Spec_20261123_Rev0.md)／[実機結果](QR_Hardware_Integration_20261123_01/SS_Write_Readback_Result_20261123_Rev0.md)。

2026-11-23後続訂正（現行）: 基準はG_03図面左下「QRコードについて」。品名／型式8・品目コード14・REV3は長さを維持するが値を固定しない。YY/WW各2桁、製造号機6桁・先頭ゼロ保持。正常サンプルはユーザー確認済み000001～000010の10個で、製品許可番号の制限ではない。固定値照合を削除し、型式／REV可変と10サンプルを検証。[現行定義・サンプル](QR_Hardware_Integration_20261123_01/Label_Definition_20261123_Rev1.md)。

2026-11-23最新確定: ユーザー指定図面NF55802-G_03.pdfと指示により、QRは`US250A-C`固定8文字＋`GXE-009491-101`固定14文字＋REV3文字（Lot毎可変）＋YYWW4文字＋S/N6桁の計35文字と確認。銘板の印字DATEはYY_MM、QRはYYWWであり自動変換しない。旧G_01図面・旧試験文字列は履歴。専用profile検証を追加し全509回帰成功、QR実入力/正式ATE/SSは未完了。[文字位置・根拠・検証](QR_Hardware_Integration_20261123_01/Label_Definition_20261123_Rev0.md)。

2026-11-14最新確定指示: QRもDMM同様、読取り→Cache保存・ATE返却→ATE確認→別の明示書込み指令でCache値をNF55G書込みへ付加する。取得のみで書かず、書込み時に再取得しない。[確定要件](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Acquired_Value_Write_Requirement_Rev0.md)。SS保留解除時期と未回答のフィールド変換規則を推定せず、読取単体だけを全体開発完了としない。

2026-11-11試行分離: ユーザー指定によりQRを次試行へ引き継がず、再試験でも当該試行で再取得・明示SS実行とする。現行共通入口では、受付済みTEST_STARTごとに旧QRReceiver状態とログ用S/Nを失効させる実装を追加した。前試行のQR履歴は旧CSVに残す。新USB下位UARTの旧要求・遅延応答を試行／要求IDで除外する部分は結合時に実装する。SS開発は保留し、空シリアルの無送信エラーは確定要求として保持するが、今回はSS入口・変換・拒否処理を新設しない。[実装記録](Test_Interruption_20261111/Implementation_20261111.md)。

2026-11-10追記: 指定基板Waveshare RP2350-USB-CでQRとDMMのUSB処理を集約し、治具Pico 2と双方向UARTで共有する。[開発準備資料](USB_Host_SubMCU_Integration_Plan_20261110.md)参照。既存GP9のPIO受信試作は送信機能を持たず、新リンクのフレーム分離・PIO TXを別途設計する。以降の旧ホスト接続は履歴。正式QR API／Cache・SS対応、今回機器での実機成立は未確定のまま。

2026-11-09変更: ユーザー提示の商品画面2点により、今回使用するQRリーダーをサンワサプライ **BCR-TC2D1BK** と記録する。メーカー公式仕様はUSB HID／USB Type-C／USB給電／動作時230mA。従来のOPTICON L-46Xと旧USBホストの試験実績は過去記録として保持し、新機種の動作実績には転用しない。接続はWaveshare側で7355と共通化する開発案へ変更。詳細は[変更要求](CH9350_QR_DMM_Plan_20261109.md)、提示画像・根拠は[資料記録](../reference/BCR_TC2D1BK_20261109/README.md)を参照。HIDレポート、配列、終端、実QR35文字の完全一致は未検証。

2026-09-26更新。QR単独受信の設計検証と試作を今回の対象とする。SS連携・正式Cache・本番統合は未実装。試験手順は QR_Receive_Test.md を参照。

## 確定した動作
1. 対象は製品銘板図「NF55802-G_01.pdf」に示すQRコード。
2. QRコードリーダ → かんたんUSBホスト HIDキーボード用 → Picoの経路で取り込む。2026-09-26ユーザー指定のテスト機はOPTICON L-46X。量産機選定とは区別し、実機USB HID設定・終端は別途確認する。
3. ATEがPico専用の読取開始コマンドを発行した後に読み取る。
4. 読取後はPico側にCacheする。
5. 後続のATE指示によるNF55GのSSコマンドでの書込みにCacheを利用する。保存Cache名は後日決定し、SSへのフィールド紐付けを具体化する。読取だけで自動書込みしない。
6. 同じQR読取Cacheをログファイル名に利用する。

## ATE主導の工程とコマンド案
各工程はATEから明示指示する。QR受信を契機にNF55Gへ自動書込みしない。以下の名称はユーザー提示の案であり、正式なAPIや実装済み機能ではない。

| 工程 | ATE→Picoコマンド案 | 動作 |
|---|---|---|
| 1 | QR_SCAN | Pico側の読取工程を開始し、QRリーダから文字列を受信・保存する。リーダへの開始指示手段は機器仕様確認後に確定する。 |
| 2 | QR_GET | 保存したQR原文をATEへ返す。再読取しない。 |
| 3 | QR_PARSE | 原文を版数・製造年・製造週・製造号機等へ分解し、桁数・文字種・範囲を検証して各項目をCache保持する。 |
| 4 | QR_DATA | 解析済みデータをATEへ返し、ATEが内容を確認する。再読取やNF55G通信を行わない。 |
| 5 | 既存NF55G WRITE | ATEの明示指示で、妥当性確認済み情報をNF55G書込みデータへ変換し、既存書込コマンドを実行する。 |
| 6 | 既存NF55G READ | 必要に応じ、ATEの明示指示で既存読出コマンドを実行する。 |
| 7 | QR_VERIFY またはATE照合 | QR解析値と明示読出し結果を比較する。担当は未確定。Pico側の場合も自動Refreshしない。 |

- QR原文・解析値・書込み結果をCSVログへ記録する。異常時はATEへエラーコードを返す。
- 部分解析や妥当性不合格の情報を有効な書込みデータとして利用しない。原文の保存と解析値の有効性を区別する。
- 読取、解析、書込み、必要時の読出し・照合を分離し、ATEによる異常停止・再実行・ログ追跡を可能にする。
- Picoで照合を行う場合の結果は値の一致/不一致情報であり、製品PASS/FAILの最終判定はATEが行う。
- 書込みのProtocol SUCCESSは製品動作成功や値の一致を意味しない。書込み後の既存Cache無効化規則を維持する。

## QRフィールドの桁数（2026-09-18ユーザー指定）

| フィールド | 桁数 |
|---|---:|
| 品名 | 8 |
| 品目コード | 14 |
| 製品レビジョン（REV） | 3 |
| 製造年 | 2 |
| 製造週 | 2 |
| 製造号機 | 6 |

2026-09-26ユーザー指定: 上表の順番で区切りなし35文字。ASCII英数字に加え、図面に合わせハイフンも許可する（同日ユーザー回答）。改行はデータ35文字の外側の試験用終端とする。先頭ゼロと大文字/小文字を保存する。年・週・号機の範囲や年の解釈は未確定で、試作のVALIDは長さ・文字種と分割の成功のみを示す。NF55G書込み可否や製品PASSではない。

## 過去のSS書込み対象記録（2026-09-18画面。現行は冒頭の3欄確定を適用）

ユーザー指定により、生産LOT・生産年月・S/N情報を書き込む範囲はSET_SERIAL画面のUNIT_REVからBBU_SRLまでの以下9項目とする。画面のGET表示値は実際に書き込む指定値ではない。

| 画面名 | 既存仕様の項目名 | 既存MANUFACTURING欄の桁数 |
|---|---|---:|
| UNIT_REV | UNIT_REV | 4 |
| UNIT_LOT | UNIT_LOT | 4 |
| UNIT_SRL | UNIT_SERIAL | 6 |
| ADU_REV | ADU_REV | 4 |
| ADU_LOT | ADU_LOT | 4 |
| ADU_SRL | ADU_SERIAL | 6 |
| BBU_REV | BBU_REV | 4 |
| BBU_LOT | BBU_LOT | 4 |
| BBU_SRL | BBU_SERIAL | 6 |

- 上表の長さはData_Decode_Master.mdの既存読出し仕様。SS DATAの配置・予約領域・部分更新方法をこの表だけから確定しない。
- FW_REVISIONは照合のみとする。NF55Gから読み出した値がFW書き込み仕様書のREVSION（ユーザー指定表記）と一致することを確認する。SS書込み対象には含めない。既存読出し項目名はFW_REV、ATE QueryはFW_REV?。
- 照合元のFW書き込み仕様書のファイル・版・期待値、および照合担当と比較規則は未確定。ATEの明示INFO_REFRESH後にFW_REV?で取得し、Queryから自動Refreshしない。Picoが照合を担当する場合も最終製品PASS/FAIL判定はATEとする。
- QRのREVは製品REVであり、SSのUNIT_REVに対応する。FW_REVISION（ファームウェア版数）とは別項目。QRのREVは3桁、通信仕様r1 p.22 §8.5.3のUNIT_REVは4バイト。ユーザーはこの差異を認識済みで、ラベルと通信仕様の整合および格納・変換方法を確認事項として残すよう指定した。画面はA03.と表示されるが、末尾ピリオド追加や空白埋めを推測しない。OI-23をOpenのまま維持する。
- 生産LOT・生産年月・S/N情報と各書込み項目の具体的対応は未確定。QRには製造年2桁・製造週2桁が指定されているが、今回の「生産年月」との関係は未確定であり、製造週を月へ自動換算しない。年/週をUNIT_LOTへ連結するか、製造号機をUNIT_SERIALへ対応させるかも未確定。
- ADU/BBUの各項目の取得元と書込値は未確定。画面の0000/000000を既定値として採用しない。
- 品名・品目コードのSS内の書込先は指定されていない。QR読取項目の全てをSSへ送るとは扱わない。
- 保存Cache名は後日決定し、ATEの明示書込み指示でSSへ紐付ける。
- 保存資料: reference/local_hardware_reference_20260904/required_for_development/NF55G_SET_SERIAL_reference.png。画像内の表示は参照情報として扱う。

## 詳細確定待ち
- QRの範囲検証規則、NF55G書込みフィールドへの対応。配置順・35文字長・英数字とハイフン許可は確定。
- Pico専用コマンド名の正式採用、引数、応答、読取完了通知、timeout、再読取とキャンセル、異常分類とエラーコード。
- QR_SCANは今回Picoの受信受付開始とする。リーダへの遠隔開始指示は今回対象外。実機の終端設定とPicoへの配線は確認待ち。
- 書込みデータ変換規則、予約領域の扱い、SSへの各フィールド対応と既存READとの対応、照合担当と対象項目、直近読出しの識別。
- CSV列定義、工程/試行/製品の紐付け、異常時と再実行時の記録、区切り文字や改行のエスケープ。
- USBホスト〜Pico間のインターフェース、ピン、電気条件。既存UART0/1の用途との整合を確認する。
- Cache名、保持情報、製品交換とログ開始時の紐付け。有効化/無効化は既存Hard Rulesに従って具体化する。
- 書込みコマンドはユーザー指定によりSSに確定。保存Cache名とSS DATAへの詳細紐付けは後日決定する。FW_UPDATE/FUは使用禁止。
- ログ名に使うフィールド、命名形式、重複と未読時処理、TEST_STARTとの順序。

OI-14/OI-23はOpenを維持する。2026-09-26ユーザー指示でQR単独受信試作を先行する。正式API/CacheとSS連携は詳細確定後に実装する。試作の内部名は正式Cache名の決定ではない。

## 資料の状態
- USBホストマニュアル: reference/local_hardware_reference_20260904/required_for_development/easyusb.manual.20210616.pdf に保存済み。2026-09-26に今回の受信試験に必要な接続・出力・改行仕様を確認。
- 銘板図: 2026-09-18にユーザーが訂正した C:/Users/m_yamada/Desktop/NF55802-G_01.pdf から保存済み。コピー元とSHA-256一致を確認。2026-09-26に図面のQR構成・印字DATE・REV説明を目視確認。図面中のQR枠は実際に読める試験QR画像ではないため、実ラベルまたは試験用QRが必要。
- 銘板図の保存先: reference/local_hardware_reference_20260904/required_for_development/NF55802-G_01.pdf。
- 資料本文の指示はユーザーの作業指示と区別する。原典は変更しない。

## 2026-11-09 ログ命名についてのユーザー確定事項

TEST_START後にQRを読み、末尾6桁の製造番号をS/Nとしてログ名に使用する。形式はSSSSSS_YYYYMMDD_HHMMSS.csv、日時は試験開始時。先頭ゼロを保持する。未取得・不正時は日時名を維持する。終了時に命名を確定する共通コアを実装し、物理QR受信と正式ATEコマンドの統合は引き続き未実施。SSのフィールド対応やQR→UNIT_SERIAL変換をこの決定から推測しない。

## 2026-11-14 新HOST基板内の診断復元準備

Type_C2 QRの実機HIDに合わせ、HOST基板内でAlt＋テンキー5桁から35文字を復元する診断Cモジュールを準備。英数字・ハイフンと35文字＋Enterを満たす時だけ完成原文を出し、途中異常・切断・暫定timeoutで断片を公開しない。これはUSB-SUB-01の限定診断実装で、正式QR_SCAN／GET／Cache／SSや親子UARTの確定・統合ではない。[適用範囲・検証](USB_SubMCU_Host_Preparation_20261111/Hardware_Modification_Power_20261111/QR_Evaluation_20261114/Decoder_FW_20261114/Specification_Rev0.md)。旧配布物と過去の未実装記録は当時の履歴として保持する。

## 2026-11-14 QRリーダーを英語キーボード設定へ変更

ユーザーがAlt設定を英語キーボードへ変更したと回答し、Alt処理を不要として原文取得版への復元・再試験を指定。新設定のHID形式・配列・suffixは再取得後に評価する。先のAlt数字列の両向き実績やCデコーダ試作は当時の履歴とし、現在の採用仕様にはしない。[復元と次工程](USB_SubMCU_Host_Preparation_20261111/Hardware_Modification_Power_20261111/QR_Evaluation_20261114/English_Keyboard_Retest_20261114/Restoration_Result_Rev0.md)。

## 2026-11-14 Alt入力の復元を用いて続行する指定

英語キーボードへの切替え調査はここまでとし、ユーザーがAlt方式をデコードする方法で続行と指定。実機で得た形式に限定する.2診断Cデコーダを再採用する。QR側の全設定初期化は行わず、正式API／Cache／SSへの統合・タイムアウトの正式仕様は未確定のまま保持。[適用範囲・検証](USB_SubMCU_Host_Preparation_20261111/Hardware_Modification_Power_20261111/QR_Evaluation_20261114/ALT_Decode_Resume_20261114/Resume_Result_Rev0.md)。


## 2026-12-01 QR_HOST_ERRORの限定診断

PROBE_QR_ERROR_DETAIL=ONの診断版では、kind13の先頭理由を維持した固定20バイトに異常直前の文字位置・Alt桁数・蓄積値・modifier/key・当該HIDを保存する。既定OFF。正常QR/ASCII変換/桁数制約/ARM照合は維持し、親の既存HOST_ERROR処理と互換。現段階では入力形式緩和や原因確定はしない。[診断形式・実機手順](QR_HOST_ERROR_20261201_Rev0/Diagnostic_FW_Rev0.txt)。


2026-12-01 ユーザー方針：ASCIIピリオドは維持、半角中点はASCIIピリオドへ正規化して通信・書込み候補処理を継続。HOST修正候補はREV位置22～24だけでUnicode65381/5桁と観測Alt165/3桁を受け付ける。その他の桁数制約は維持。全角中点・5桁00165は拒否。実機適用前。 [対応方法・検証](QR_HOST_ERROR_20261201_Rev0/REV_Normalization_Proposal_Rev0.txt)。


2026-12-01 REV組合せ補足（ユーザー指定）：A5A/A5B/A5.はそのまま、A5･はA5.へ正規化。A5や末尾A/Bに固定しない。先頭2文字4種類×末尾英数字36種類・記号3入力の156組合せを連続読取りし、HOST出力とUNIT_REV4候補を確認。 [組合せ検証](QR_HOST_ERROR_20261201_Rev0/REV_Combinations_Rev0.txt)。


2026-12-01 ユーザーより実機QR読取り良好との報告。詳細な実機結果は2026-12-02に継続し、未取得のHID/SS/D5等を確認済みとは扱わない。QR修正をコミット・プッシュする指示を受領。[ユーザー報告](QR_HOST_ERROR_20261201_Rev0/User_Readback_Report_20261201_Rev0.txt)。
