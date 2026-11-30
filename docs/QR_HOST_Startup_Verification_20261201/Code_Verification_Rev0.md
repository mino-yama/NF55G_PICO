# QR HOST起動・復帰のコード検証結果 Rev.0

記録日：2026-11-30。状態：コード検証完了、実機検証は12月1日に実施予定。

本書はHandoff_Rev0.mdの「12月1日からソース比較開始」を、ユーザー追加指示により前倒しした結果である。元の引継ぎ文書は当初の履歴として保持する。

## 判定

QRにはDMM修正前と同じ「未送信要求の期限切れで親の恒久FAULTを保持する」経路は、今回の対象ソース・試験では確認されなかった。**DMM対策の機械的な移植は行わない。現時点の製品ソース・HOST FW変更はゼロ。**

一方、QRは受付要求を自動再送せず、起動・切断通知の受信時には現在の取得を失敗させる。このため「起動途中の最初のQR_SCANが成功する」とは保証できない。新しい明示QR_SCANで復帰することはソフトウェア試験で確認した。初回通信の安定性と実際の起動順序による影響は実機で判定する。

## 対象・証跡

- 対象：NF55G_Pico正本リポジトリ。開始時HEAD：9e47ff2a8a6b8421115abee3c349b39de34b5164。
- 個体config及び実機Flashの一致確認は明朝実施する。標準configではDMM/QR/ARMが無効なので、標準ファイルを実機へ一括上書きしない。
- 対象ファイルのSHA-256、Python版、試験指令、終了コード：[manifest](Code_Verification_Manifest.json)。
- [既存Host/Mock全試験ログ](Host_Mock_Regression.log)：620件成功、失敗・skipなし。
- [本案件の追加QR検証ログ](QR_Startup_Evidence.log)：7件成功。
- [追加試験ソース](test_qr_startup_evidence.py)、[実行・記録スクリプト](run_code_verification.py)。同名ログが存在する場合は原記録上書きを防ぐため実行を停止する。再実行時は別名の記録先を用意する。
- 先行確認として関連6モジュール105件も成功。これは620件に含まれるため別件として加算しない。
- 実機ポート接続、実機書込み、実機再起動は未実施。native C試験は実CロジックをPCで実行するもので、実RP2350・USB列挙・PIOの実時間動作の証明ではない。

## ソース比較で確認した事実

行番号は検証時点。パスはリポジトリルート基準。

| 項目 | DMM HOST・親 | QR HOST・親 | 判断 |
| --- | --- | --- | --- |
| 対象ビルド | firmware/usb_submcu_external_meter_host/CMakeLists.txtのrelayターゲット。relay_main.c、relay_host.c。diag用main.cとは区別 | firmware/usb_submcu_host_probe/CMakeLists.txt。PROBE_CONTINUOUS及びPROBE_QR_ARM有効時はqr-arm-diag-20261126.1 | 同一基板でもFW・プロトコルは異なる。現物版照合が必要 |
| HOST起動順序 | relay_main.c末尾：120MHz→UART→ID/ランダムboot nonce→relay初期化→USB初期化→各service。CDC設定完了でready | main.c:210以降：起動・IDレコード→UART→約3000ms待機→USB初期化→USB処理・受付処理。3000ms待機中はpump_uartのみでpump_arm_requestsを呼ばない | QR初期化中の要求保持・欠落は実機確認対象 |
| 親の起動確認 | external_instrument_link.py：初回H/hでID・FW・nonce・READYを照合。Q未生成の間のみ100ms以上間隔でH再照会 | qr_write_session.py:62以降：新受付IDでLF+A+ID+LFを送信、ARMING。kind16の一致応答後READING。HOST main.c:184以降はqr_enabled時のみACK生成 | QRのACKは対象リーダー準備と新取得の受付を確認する。DMMの識別Hとは役割が異なる |
| 送信回数 | Hだけ再照会、機器Qは1回 | QR受付要求は未送信断片のみ後続pollで送信。同一要求を自動再送するループはない | 両者を同じ再送処理として扱わない |
| 未準備の期限切れ | Q未生成ならTIMEOUT又はLINK_NOT_READY、AMBIGUOUS=0。新規fault保持なし | poll():126、fail():56。TIMEOUTでERROR、raw/data/reviewed/残り受付要求を失効 | QRのERRORは現在取得のエラーで、次のstartを禁止する恒久ラッチではない |
| 復帰 | 次の明示EXT要求で再照合。既存faultやQ送信後の成否不明は保持 | start():62はARMING/READING中だけBUSY。ERRORからcancelして新ID・新期限で開始可能 | QRタイムアウト後の明示再取得に親リセット不要（ソフトウェア確認） |
| HOST起動・切断通知 | 通常sessionを保持。親nonce変更時のHはHOST側でPARENT_RESTARTのFAULT対象 | _record():159のkind1/3/8でARMING/READING中は取得失敗。ARM対応でREADY中でも旧データを失効 | 起動通知を無条件に無視する対策は旧値保護を損なう |
| 旧データ・遅着 | session/request/mode/timeoutの照合、送信後成否不明の保持 | 新SCAN・取消・試行開始/終了で失効。kind16/17の内部受付ID照合、ARM時kind12拒否、期限到達後の入力拒否、最初の完成QR固定 | ATEのID省略仕様でも内部遅着排除を維持 |
| 製品書込み | 本検証では発行なし | main.py:_execute_qr。QR_DATA?で候補照会後の明示QR_WRITEのみSS。送信後はfinallyでconsume | 起動試験中にQR_WRITEを送る必要はない |

親main.py:445以降はQR/DMMのtransportを生成するが、その時点でHOSTのREADYを一括待機する処理ではない。実際の確認は各明示要求で行われる。QR初期化失敗はqr_errorとして記録されるため、実機では配線だけでなく個体設定と初期化状態も確認する。

## 追加7試験で確認した事実

1. HOST応答なしでTIMEOUTとなり、受付要求の自動再送なし。新しい明示SCANで復帰し、旧IDの遅着ACK・QRは拒否。
2. 起動通知を伴わない遅延ACKは、元の期限内なら受理して取得成功。
3. ARMING中の起動レコードkind1で現在取得はHOST_RESTART_OR_DISCONNECT。後続の新SCANで復帰。
4. 受付要求を部分送信したまま期限切れとなっても、新しいLF区切り要求とIDで再開可能（親の送信バッファを検証。実HOSTの起動中UART保持は未確認）。
5. READY・候補照会済みのQRもHOST再起動通知で失効し、旧原文・照会済み状態を保持しない。
6. 期限直前のACKで読取期限を延ばさず、期限到達後のデータを拒否。その後新SCANで復帰。
7. 取消・試行終了/再開始をまたぐ旧ACK・旧QRを拒否。

全7試験でNF55G送信なしも確認した。既存620件ではQRの実C受付ゲート・デコーダ、既読/旧入力排除、DMM初回H待ち・Q後のFAULT、QR_WRITEの消費・SS/Cache契約等を含めて回帰成功。

## 推測・原因候補（現物原因としては未確定）

- QR HOSTの約3秒の待機中は受付UART入力を処理しない。要求送信がこの期間やUART初期化前に重なると、受付要求の欠落・断片化等で初回取得が失敗する可能性がある。実際のFIFO状態・電源投入波形・発生率は未測定。
- 起動時レコードが親の取得開始後に到着すると、保護動作として初回取得を失敗させ得る。これは恒久FAULTではなく、取得単位の失効である。
- これらを根拠に、既に現物で起動不良が発生しているとは断定しない。

## 片側再起動の注意点・未確認事項

**DMMの親単独再起動は、今回の「初回起動待ち」だけでは復帰保証できない。** relay_host.c:75以降はbind済みHOSTへ別親nonceのHが来るとFAULTにする。既存test_new_parent_cannot_silently_rebind_old_host_session（test_external_instrument_link.py:941）の期待値はERR:EXT_RECOVERY_REQUIRED:AMBIGUOUS=0で、今回も成功した。試験成功とはこの保護動作の確認であり、手動リセット不要の復帰基準を満たす意味ではない。

DMM HOST単独再起動も、親に旧sessionが残る場合は新HOSTが旧sessionのQを受理しないため、期限切れ・親FAULTへ至り得る（ソースからの推論。今回新規の専用実機試験は未実施）。No.4/6でそのまま記録し、復帰させるための追加RESETを先に送って試験結果を隠さない。

明朝の未確認事項は、8条件の実動作、電源投入から受付までの時間、QR初回失敗の有無と後続明示SCANによる復帰、両HOST共存、個体別FW/configの一致、旧QRの実光学入力による失効である。

## 修正要否・次の判断

- DMM修正前と同じ恒久FAULTを理由としたQR水平展開：今回のコード検証では必要性を確認できず。
- QRの初回要求を同一要求期限内で待機・再照会させる改良：明朝の初回通信記録を基に必要性を判断。受付IDを省略・緩和する変更や実行済みコマンドの自動再送で解決しない。
- 片側再起動のDMMセッション問題：既存の安全仕様との関係を残課題として記録。成否不明FAULTやHOST自身FAULTの無条件解除は行わない。
- 次工程：[明朝の実機手順](Hardware_Procedure_Rev0.md)。実機結果が揃うまで案件を完了・受入済みとしない。
