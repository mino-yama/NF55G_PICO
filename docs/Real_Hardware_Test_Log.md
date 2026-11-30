# Real Hardware Test Log

## 2026-11-14 実ATE・実NF55G総合テスト／終端CR統一による未受信解決

- ユーザー報告: 実ATEと実NF55Gを組み合わせて本日総合テストを実施。前日発生した「ATEへ値が返らない」問題は終端コードの相違が原因と判明し、CR（0x0D）へ統一して解決した。
- 関連原本: [20261114_092525_T000019.csv](F:/BANK_A/20261114_092525_T000019.csv)。原本は変更していない。ファイル先頭のtrial_id=T000019、TEST_START受付・論理OKを確認した。全行解析・ATE側受信rawの照合は今回実施していない。
- 確認範囲: 未受信の原因・解決はユーザーの実機確認に基づく。CSVのATE/TX/RESULTだけを物理送信完了・ATE受信の根拠にしない。総合テスト全項目の合否、初回ASCII異常、TEST_END後の遅延・遅着対応は今回の報告から推測しない。
- ATE-TX-01へ解決範囲と残課題を追記。コード・設定・実機配置は変更せず、Host／Mockは再実行していない。

2026-11-13以前のコミット済み記録は[変更前の履歴](history/Real_Hardware_Test_Log_Before_20261113.md)に保存。現在の記録と併せて参照する。

## 2026-11-13 入替えPico COM6／69f7d45962cfdfadを最新化

- ユーザー指定の元ATE用個体をID照合し、旧26ファイル退避・hash確認後に現行一式を配置。ate_server.py／ate_uart.py／config.py／src main.py／repl_sink.pyの5件が更新。26 Pythonのhash一致・実機compile成功、Host／Mock315件成功。
- 2秒timeout条件の初回実機は13/15。TEST_END直後に遅着を観測したため、10秒待ちで再確認し15/15成功。LOG_DROP_COUNT?=0は3201.859ms、SD／自己診断OK・drop0・REPL実出力確認・NF55G送信0byte。通常main.py再起動後7件成功。57600／8N1・CR・REPL ONで通常待受中。
- 終了直後3.20秒遅延と起動後初回914msは原因未確定で残件。ATE／PIA5100／GPIB実経路は未確認。[個体別配置記録・退避先](Pico_Swap_69f7d459_Update_20261113_Rev0.txt)。


## 2026-11-13 最新FW再配置・全件一致確認

- ユーザー依頼でCOM14／Pico ID `2d35a1e11ac125e3`の旧27ファイルを退避・hash照合後、現行src25 Python＋root main.pyの配置処理を実施。全26件が既に最新版と一致しておりUp to date、内容差分なし。再照合・実機compileも全件成功。
- Host／Mock315件成功、通常main.py再起動後のPC直結7件成功。57600／8N1・応答CR・REPL ONで通常待受中。初回ASCII異常・ATE／GPIB経路は未解決のまま。[確認記録](Pico_Latest_Update_20261113_Rev0.txt)。


## 2026-11-13 初回IDN ASCII異常の追加確認・PC設定復元

- クレジット追加後の再試験で、Host先行7F／FFは初回ERR:ASCII→次回正常を再現。実機RAMでUART受信前段を4条件・8件観測したが全件正常、不正byteなし。初期化直後要求は約1.04～1.05秒後に応答し、起動待ちを確認したがASCII異常の原因とは断定しない。
- 意図しないPC側config欠落をユーザー承認でCR／REPL ONへ復元。旧固定OFFテストもON／OFF直接検証へ復元しHost／Mock315件成功。実機FWファイルは変更せず、通常起動後7件成功、57600／8N1・CR・REPL ONで待受中。
- 実機の初回ASCII異常は今回未再現、原因未確定。物理電源再投入・普段のPCソフトでの再現時rawが残件。[追加確認記録](Startup_First_IDN_ASCII_20261113_Rev1.txt)。


## 2026-11-13 REPLログ既定OFFのconfig.py転送

- 対象はCOM14／Pico ID `2d35a1e11ac125e3`、ATEはCOM19。ATE `COMM_STATUS?`は事前にIDLEを応答したため、`src/config.py`のみを`/src/config.py`へ配置。他ファイルは変更していない。
- PC／Pico SHA-256一致: `dbb30eb3e08d4b9b94c095cdf66929d781e5cbf93997710a921c2dbadc404ff1`。Pico上で`REPL_LOG_ENABLED=False`、`ATE_BAUDRATE=57600`をimport読戻し確認。
- 転送後、現行のATE通信速度設定が未確認のためMain再起動は実施していない。従来115200bpsでCOM19 `*IDN?`を1回確認したが無応答。これは新設定57600bpsでMainを起動した確認ではなく、原因も未確定。ATE装置側を57600bpsへ設定・確認後、通常Main再起動とATE IDNを確認するまでATE通信／REPLミラーの運転確認は保留。

## 2026-11-13 ATE UART baudrate変更（ソース未配置）

- ユーザー指定によりATE UART0のbaudrate設定を115200から57600bpsへ変更し、`src/config.py`／`src/ate_uart.py`とUART初期化テストを更新。Host/Mock 309件成功。
- NF55G UART1=38400bps／8E1は変更していない。ATE側装置・GPIB側のbaudrate設定が57600bpsへ変更済みかは未確認。今回の変更ソースはPicoへ未配置で、COM14／COM19で新設定のloopback・応答確認も未実施。相手側を同値へ設定・確認するまでATE物理試験を開始しない。

## 2026-11-13 開発Pico入替え・最新MicroPython FW配置

- ユーザー指示: 以前デバッグに使用した開発Pico 2へ最新FWを配置。旧FWのバックアップは不要との指定のため、配置前ファイル退避は行わない。
- Windows COM14（USB CDC、VID/PID 2E8A:0005）を使用。REPLから読んだ`machine.unique_id()`は`2d35a1e11ac125e3`で、過去に開発用Picoとして記録された個体と一致。ATEはCOM19を使用。
- 旧`/src`を削除後、現行`src/`の25 Python modulesと`.gitkeep`を転送し、ルート`/main.py`を現行`firmware/main.py`へ配置。`/main.py`はmpremoteが`Up to date`と判定。Pico側hashはmain=`b0b2a60bdabebe7f7f576039755b6e135be3731f9a2470d991b95ca540a21b93`、src/main=`3ba7117e4a7cb626cea0e3d61320ed46aa99968a31956d6c5b1341d0bd39707a`、logger=`4898bcfde0568ecc7a38ab0eab8288b949fff296bd6b497badc57793ef6a90dd`、repl_sink=`7570da47e5fe8c9bd1be99a052ac7f9fa8d7cab06c86fcad3c8845ad62ac750b`、ate_uart=`b2ee951103d8f0b95d785a39e78a32c97457d0858f134d92c86f62f02d2825f6`、nf55_uart=`1aa7ece4beef1dae726b31ff000d0ad05680a6857732ebd9f0eee024b86f0b6b`。各hashはPC側対象ファイルと一致。Pico MicroPython上で`/src`内25 Python modulesすべてcompile成功。
- mpremoteから`firmware/main.py`を実行し常駐プロセスを起動。起動時にPython tracebackは確認されず、起動入口`/main.py`は変更していない。
- 初回はCOM19 `*IDN?`無応答。その後ユーザーがCOM19接続を報告した後の照会では`NF55G_PICO_FIXTURE,Rev.0`が応答。`COMM_STATUS?`=IDLE、`SD_STATUS?`=OK、drop0、Self CheckのATE_UART／NF55_UART／RTC／LOGGERが全てOK。
- ローカルのみの試行T000001: `TEST_START`=OK（150.69ms）、`RTC_CHECK?`=OK（27.76ms）、`*IDN?`=NF55G_PICO_FIXTURE,Rev.0（8.67ms）、`COMM_STATUS?`=IDLE（9.40ms）、`TEST_END`=OK（197.98ms）。終了Self CheckはTEST_LOGGER／TEST_LOG_DROPともOK、SD OK、drop0。NF55G Refresh／Control／FUは送信していない。
- TEST_END直後の`PICO_SELF_CHECK?`に742.86msを観測。続く待受時に同Queryを3回測定すると57.01／58.26／58.64ms、COMM_STATUS=IDLE、SD OK、drop0。直後値の原因は未確定であり、REPL排出またはSD flushへの因果を断定しない。ATE応答遅延の一時外れ値として残す。
- 今回NF55G本体は未接続。配置・起動とローカルLogger／REPL経路の確認であり、NF55G接続時の実機HIL／Transaction Timingは残件。旧root debug scripts（pico_qr_receive_test.py等）は残置し、現行`/main.py`からは起動しない。SD `/sd`領域の直接一覧・CSV独立読戻しは未実施。

## 2026-11-13 REPL/debugログ確認の実機前疎通

- 目的: 2026-11-13追加のREPL/debug sinkを配置する前に、既知のATE経路と通常待受を確認する。COM列挙だけで個体・機能の一致を断定しない。
- Windows列挙ではCOM6がUSB CDC（VID/PID 2E8A:0005、PnP status OK）。既存資料の治具Pico候補と一致するが、この場ではCOM6を開かず固有IDを再読していない。従来ATEポートCOM20はPnP status Unknownで、SerialPort.Openも「ポートが存在しません」で失敗。
- ユーザーがElecom変換器のCOM19をATE接続と現物確認。115200bps／8N1、DTR/RTS無効で`*IDN?\r\n`を1回送信したが、2秒で応答timeout。自動再送・別ポートへの送信はしていない。
- 結果: Pico個体ID／ATE ID応答／COMM_STATUS／SD状態は未確認。ATE待受またはポート対応の原因を特定できないため、以後のATEコマンドを停止した。COM6を開く・REPL割込み、ファイル配置、再起動、TEST_START、製品Refresh／Control、NF55G向け指令は未実施。REPL出力動作も未確認。
- 次段階はCOM19のATE信号経路とCOM6の治具Pico個体・通常起動状態を再照合し、ATE `*IDN?`応答が正常化してから非破壊の状態確認と配置手順へ進む。無応答の原因をポート間違い・FW停止等と決めつけず、再送やRESETで復帰させない。

2026-11-13再試行: Thonny終了後、COM6／COM19はWindows PnP status=OK。COM20はUnknownのまま。COM19がATE接続であることをユーザーが確認。COM19、115200bps／8N1、DTR/RTS無効で`*IDN?\r\n`を1回送信したが、2秒後の応答は空。自動再送・別コマンド送信なし。COM6を開く・固有ID取得・REPL割込み・ファイル退避／配置・Main起動・製品指令は未実施。ATE ID照合不成立のため、前述の識別・転送条件は未達。配線経路・ATE稼働状態・Pico通常起動状態は依然未確認であり、原因を断定しない。

## 2026-11-13 REPL/debug CSVミラー実機確認

- COM6でPico `unique_id=69f7d45962cfdfad`を読み、対象治具Picoと一致。通常アプリ停止状態で既存`/main.py`、`/src/main.py`、`/src/logger.py`をPCの`temp/pico_repl_mirror_before_20261113/`へ退避。
- `/src/main.py`、`/src/logger.py`、新規`/src/repl_sink.py`だけを配置。Pico側／PC側SHA-256一致: main.py=`3ba7117e4a7cb626cea0e3d61320ed46aa99968a31956d6c5b1341d0bd39707a`、logger.py=`4898bcfde0568ecc7a38ab0eab8288b949fff296bd6b497badc57793ef6a90dd`、repl_sink.py=`7570da47e5fe8c9bd1be99a052ac7f9fa8d7cab06c86fcad3c8845ad62ac750b`。MicroPython上の3ファイルcompile成功。起動入口`/main.py`は変更していない。
- `ReplDebugSink`単体を実機stdoutで確認。CSV headerと`REPL_MIRROR_PROBE`行が表示され、enabled=True、pending=0、drop=0。
- COM6上で通常`firmware/main.py`を起動し、出力監視はmpremoteを使用。COM19、115200bps／8N1から`*IDN?`=`NF55G_PICO_FIXTURE,Rev.0`。`COMM_STATUS?`=IDLE、`SD_STATUS?`=OK、初期`PICO_SELF_CHECK?`=ATE_UART/NF55_UART/RTC/LOGGERすべてOK、`LOG_DROP_COUNT?`=0。
- ATE `TEST_START`→`RTC_CHECK?`→`COMM_STATUS?`→`TEST_END`を各応答後150ms以上空けて実行。全応答OK。終了Self Checkは`TEST_LOGGER=OK;TEST_LOG_DROP=OK`、SD OK、drop0。Logger試行ID T000007。
- mpremoteのCOM6監視出力にCSV header、T000007の`TRIAL_START`、上記ATE REQUEST/RESULT、SELF_CHECK、`TRIAL_END_REQUEST`が表示された。NF55G Refresh／Control、設定変更、FUは送信していない。従って確認範囲はローカルATE処理とSD Logger行のREPLミラーであり、NF55G通信中の実機Timingではない。Thonny固有の表示試験も未実施。
- TEST終了後もMain監視を継続中でCOM6はmpremoteが占有しているため、SDファイル一覧を直接再読していない。保存成立はTEST_LOGGERとSD診断で確認。次回REPLを開く前に監視プロセスを停止し、通常アプリ再起動を確認する。

Thonny確認追記（ユーザー実機確認）: mpremoteを終了した後、ThonnyからCOM6へ接続。Shellに`MPY: soft reboot`を確認し、Main起動後の出力を監視した。ATE COM19から`TEST_START`、続けて`*IDN?`を実行し、提示されたShell出力にT000010のTRIAL_START、ATE TEST_START REQUEST／RESULT=OK、`*IDN?` REQUEST／RESULT=`NF55G_PICO_FIXTURE,Rev.0`が表示された。ユーザー報告によりThonny経由の表示確認を合格とする。追加の製品コマンドは未実施。soft rebootは実行中アプリを再起動するため、次回はTEST_END／IDLE確認後に行う。今回提示された抜粋には試行終了後のSelf Check／CSV独立読戻しは含まれない。

## 2026-11-13 TEST_START有無によるATEローカル処理時間比較

- 対象COM19、115200bps／8N1、各要求CRLF、要求間隔150ms。TEST_STARTなし／ありの各条件で`RTC_CHECK?`、`COMM_STATUS?`、`SD_STATUS?`を各6回実施。製品設定／制御コマンドは送っていない。
- TEST_STARTなし: RTC_CHECK?中央値28.40ms・最大29.38ms、COMM_STATUS?中央値9.47ms・最大11.00ms、SD_STATUS?中央値7.87ms・最大9.51ms。全応答正常。
- TEST_STARTあり: TEST_START=213.92ms、TEST_END=208.48ms。RTC_CHECK?中央値28.37ms・最大75.84ms、COMM_STATUS?中央値9.25ms・最大10.17ms、SD_STATUS?中央値8.34ms・最大9.35ms。全応答正常、終了診断OK、SD OK、drop0。
- 単発ではTEST_START=196.48ms、TEST_END=190.15ms。TEST_END直後のPICO_SELF_CHECK?に462.27msを観測したが、その後の待受状態で同Queryは57.26～59.13ms。背景保存との関係は分離測定しておらず、462msの原因は未確定。ほかの単発ローカルQueryはRTC_CHECK?=27.37ms、COMM_STATUS?=10.30ms、SD_STATUS?=7.32ms。
- ユーザー確認: 今回はNF55G本体を接続していない。TEST_STARTなしのSTATUS_REFRESH要求に対してPicoがD1 Transactionを試み、`ERR:ACK_TIMEOUT`、418.41ms、後続RETRY_COUNT?=`OK:cmd=1,rsp=0`を観測した。これは未接続時の応答であり、NF55G接続下のD1動作・通信性能を評価する結果ではない。再試行せず、INFO_REFRESH／D0等の後続NF55G Transactionは中止した。
- 最終状態はCOMM_STATUS=IDLE、SD OK、Self Check OK、LOG_DROP_COUNT=0、RETRY_COUNT=`cmd=1,rsp=0`。Logger開始有無でローカルQueryの大幅な定常遅延は観測しなかったが、PICO_SELF_CHECK?の一時遅延とRTC_CHECK?の単発外れ値は残る。NF55G接続時のRefresh／Transaction Timing、量産周期／負荷、Thonny Shellでの今回の反復ログ完全性は未確認。製品設定変更なし。NF55G接続状態での実機HILは残件。

## 2026-11-13 提供ATE CSVの応答配送・ACK_TIMEOUT調査

- ユーザー提供のT000053／T000054／T000055 CSVと`src/main.py`／`src/ate_server.py`を照合。`ATE,TX,RESULT`は応答生成時に記録され、UARTへの`reply`／`flush_reply`より前であるため、ATE物理送信・受信の証拠ではない。現行ATE CSVにはATE TX raw byte／UART.write受理長／残送量／flush完了がない。ユーザーがATE側で結果未受信と観測した事象は、CSVだけから成否判定できない。
- T000053のERP_SET_1_0／ERP_SET_0_0は`ERR:ACK_TIMEOUT`、cmd_retry=1、rsp_retry=0、ambiguous=True。再試行後または終了直後にSE応答フレームらしい受信行が複数あり、Transactionとの対応と設定適用の有無は未確定。後続のDATA_REFRESH／VOUT12?成功はその時点のDATA読取りを示すが、ERP設定値の復元確認ではない。状態が明示読戻しされるまでControl再送を行わない。
- T000053の`CLOCK_SYNC 20261109120000`は14桁でparser拒否。ユーザー申告どおり入力修正後、T000054／T000055には`CLOCK_SYNC 261109120000`の12桁入力とSC=OKを記録。T000053の拒否履歴を修正後結果で上書きしない。
- T000054／T000055にはSC／D0のNF55G raw応答とTransaction OKが記録される一方、ATE/TX RESULTは依然として物理出力証跡ではない。これらのログとATE側未受信観測の時刻対応・受信raw dataが揃っておらず、ATE送信の欠落箇所は未特定。
- 過去にはCOM19で`*IDN?`やローカルQueryの応答を実受信した記録があり、ATE timeoutも候補となる。長時間処理を含むATEコマンドの応答待ち時間が処理完了前に満了した可能性はあるが、今回のATE timeout設定・timeout時刻・遅着受信は未取得で原因確定していない。
- 次の調査はATE timeout設定と問題になったコマンド／送信時刻／timeout時刻を確認し、ローカル応答とNF55G Transactionを区別して実施する。Pico側UART送信記録・ATE側受信raw bytes・必要時の線上観測を同時突合する。NF55G設定Controlは再送しない。詳細は[Open Issues ATE-TX-01](Open_Issues.md)を参照。コード・テストは未変更。

## 2026-11-13 COM19 *IDN? 応答時間単発確認

- COM19をPCから直接115200bps／8N1で開き、DTR/RTS無効、受信前buffer空を確認後、`*IDN?\r\n`を1回送信。受信窓15秒に対し約219msで`NF55G_PICO_FIXTURE,Rev.0\r\n`を完全受信（RX HEX=`4e463535475f5049434f5f464958545552452c5265762e300d0a`）。自動再送なし。
- これはCOM19直結のPC単発試験であり、実ATEアプリからGPIBを介したtimeout・中継・遅着応答処理は測定していない。1標本のため応答時間保証やATE未受信原因の特定には使わない。Main側mpremote監視は稼働継続、製品コマンドは送信していない。ATE-TX-01はOpen継続。

## 2026-11-13 COM19 baudrate比較再試験

- COM19直結でDTR/RTS無効、各回CRLF・先行受信buffer clearとして、同一`*IDN?`を57600bpsと115200bpsで各1回送信。57600では3秒受信なし。続く115200では約263.54ms後に`ERR:ASCII\r\n`（RX HEX=`4552523a41534349490d0a`）で、期待IDNとは不一致。送信byte列は各回`2a49444e3f0d0a`。
- UART baud／framing／物理経路不整合を疑う観測だが、片道の不一致・遅着byteの対応は未確定。ATEアプリ/GPIBを介した試験でもなく、成功baudを確定しない。追加送信・NF55G製品コマンドなし。Main監視は維持。ATE-TX-01 Open継続。

## 2026-11-13 ATE→PIA5100経路の切り分け情報

- ユーザー観測: NF55G側UART1でオシロスコープ波形を確認。過去作成のRB01Gでは問題なし、PC serial通信でも問題なし。一方、ATE接続ではPico→PIA5100→ATE間の受信ができていないとのこと。
- UART1（NF55G側GP4/GP5）の波形はUART0（ATE側GP0/GP1）の信号を観測したものではない。RB01GとPC serialの機種・baudrate・配線・試験点の詳細は未提示のため、これらの成功条件をPIA5100/GPIB経路へ同一視しない。
- ATE用コード設定は57600bps／8N1へ変更済みだが、Pico上config.pyは転送したのみでMainの再起動確認は未実施。UART peripheralが以前の設定で動作中か、停止中かは未確認。PIA5100／ATE側のbaudrate・parity・stop bit・flow control・GPIB宛先／timeoutも未照合。
- 次回は全機器を同一設定（UART0 57600bps／8N1、終端CRLF）にそろえ、Mainを再起動後、ATE/GPIB→PIA5100→Pico UART0 RXと逆方向のPico UART0 TX→PIA5100→GPIB→ATEを個別に観測する。最初はローカル`*IDN?`のみを1回送り、Pico GP0/UART0 TX、PIA5100 RS232側、ATE/GPIB応答・timeout時刻を同時計測する。NF55G本体コマンドは送信しない。
- 現時点ではPIA5100が原因とは確定しない。ATE-TX-01はOpen継続。

## 2026-11-11 D1～D5各10回の時間測定

- COM6／unique_id=69f7d45962cfdfad、ATE COM20、製品S1.13、PS_ON=1／BATT_ON=0。D1／D2／D3／D5は通常ATE経路で各10回OK・再送0。ACK後完全応答平均／最大は14.0／15、22.0／23、18.6／34、58.9／74ms。D2前に日本時間のSC1回を明示実行し、測定母数へ含めていない。
- D4は既知の再送競合を避け、製品用設定を変えずにRAMだけの単発送信・最長1000ms観測で10回取得。DATA212文字・BCC正常、再送0、CacheをVALIDにしない。CSV時刻でACK後平均116.0ms、最大133ms、最小113ms、現行100ms以内0／10。通常D4 Transactionの成功や製品FW単独の違反とは扱わない。
- T000005／6のCSVは25195／10841byte、全14列、送受信計102フレームBCC一致、256byte分割回収・SD／PC SHA-256一致。別計算でも50標本の平均・最大が一致。試験終了時保存診断正常・破棄0、回収後通常待受・IDLE・SD正常を確認しCOM6／COM20解放済み。
- D3／D4の消去副作用を伴う測定。SL／その他SET・CLEAR・SS／FU、電源・負荷・バッテリ操作は行っていない。製品ソース・T2設定は変更なし。D4-TIM-01ほかOIはOpen継続。[結果・原本・スクリプト](Spec_Review_20261111/D1_D5_Timing_20261111_112941/Timing_Result_Rev0.md)。

## 2026-11-11 D0 T2 300msの配置と正常系10回

- COM6／unique_id=69f7d45962cfdfadの25ファイルを退避し、PCとの差分がconfig.pyだけであることを確認。config.pyのみ配置しSHA-256一致、読込済みD0 T2=300ms／期待327文字を確認した。Host／Mockは同日再実行287件成功済み。
- COM20／115200bps、製品FWはS1.13（末尾空白あり）、明示D1でPS_ON=1／BATT_ON=0。TEST_START→D1／D5→D0とDATA Queryを10回→TEST_END。D0全10回OK、ACK後完全応答180～182ms・平均180.8ms、Transaction194～195ms、cmd／rsp retry0、ambiguous=False。ソフトウェア時刻の実測であり、外部波形や製品PASS／FAILではない。
- T000004のCSV22229byte・201データ行は全14列、送受信24フレームBCC一致。256byte分割回収・SD／PC SHA-256一致。終了時TEST_LOGGER／DROP正常・破棄0・SD正常・IDLE、回収後も通常起動と診断正常を確認しCOM6／COM20を解放した。
- 開始時はATE ID応答なし。製品操作へ進まず、個体確認・退避・配置後の通常起動で応答復帰。初期無応答の原因は未確定。SC／SET／CLEAR／BC／SS／FU、負荷／電源操作は行っていない。量産全条件・実機異常系は未確認、OI-02はOpen継続。[実機結果・全証跡](Spec_Review_20261111/Hardware_D0_T2_300ms_Result_20261111.md)。

## 2026-11-11 再TEST_START修正版の配置・3試行ログ分離

- 事前に手順を提示後、COM6の治具IDを照合し、旧25ファイルを退避。logger／sd_sink／command_dispatcher／mainの4ファイルを配置してPC／Pico SHA-256一致を確認。その他srcの比較対象も配置前hash一致。Host／Mock284件成功。
- COM20でSTART→SC→D0→Query→10秒→再START→明示D0→Query→3回目START→明示D0→Query→ENDを実施。再STARTは両方OK（PC往復163.3／200.2ms）、直後の旧DATA QueryはCACHE_INVALID。SCとD0は再送0。
- T000001～3のCSV3本、前2本NEXT_TEST_START・最終TEST_END、各試行のTransactionと全行14列、全8フレームBCC、SD／PCのhash一致を確認。最終Self Check正常・TEST_LOGGER／DROP正常・累積破棄0・通信IDLE。通常待受復帰とCOM解放済み。
- QR／SS・SD異常系・量産Timing全般は未確認。TEST-SESSION-01はOpen継続。[詳細・配置台帳・CSV](Test_Interruption_20261111/Hardware_Deployment_Result_20261111.md)。

## 2026-11-09 ATE UART0 retest after cable correction

- Operator reported the cable had been corrected. pySerial enumerated COM19 as
  Elecom USB-Serial Converter (VID:PID 056E:5004); COM14 remained the Pico USB
  REPL. The Windows serial-port inventory did not list COM19, but pySerial did.
- Opened COM19 at 115200 bps, 8N1, no flow control; DTR/RTS disabled. No bytes
  were pending before the test.
- Sent one local `*IDN?` request, TX=`2A49444E3F0D0A`. No response bytes arrived
  within 2 seconds. Stopped immediately; RTC_CHECK?, SD_STATUS?, and FW_UPDATE
  were not sent.
- Result: physical ATE UART0 response NOT VERIFIED after cable correction.
  The cause is undetermined; cable routing, Pico runtime state, and UART0
  receive/transmit wiring remain to be checked. No NF55G refresh, control, or
  FU command was requested. NF55G UART1 wire activity was not independently
  monitored. Pico power/runtime state and product wiring state were not
  re-inspected during this test.
- A preceding Python invocation failed in PowerShell argument parsing before
  opening COM19; it transmitted no data. The successful COM19 open and single
  request above were performed with the PowerShell SerialPort API.
- No source or device files were changed. Host/Mock tests passed 161/161 in
  this session. No Open Issue was closed.

Next: confirm that Pico normal runtime is active and verify the adapter's
RS232 path to UART0 GP0/GP1 against the harness drawing before another request.
Keep the NF55G unpowered and do not send product commands during this check.

## 2026-11-07 ATE UART0 local retest after UART0/1 correction

- Operator reported UART0/1 wiring was corrected. pySerial enumerated COM19 as
  Elecom USB-Serial Converter (VID:PID 056E:5004); COM14 was the Pico USB REPL.
- COM19 settings: 115200 bps, 8N1, no flow control; DTR/RTS disabled. No bytes
  were pending before the test. Each request and response used CRLF.
- `*IDN?` -> `NF55G_PICO_FIXTURE,Rev.0` (TX `2A49444E3F0D0A`, RX
  `4E463535475F5049434F5F464958545552452C5265762E300D0A`): PASS.
- `RTC_CHECK?` -> `OK` (TX `5254435F434845434B3F0D0A`, RX `4F4B0D0A`): PASS.
- `SD_STATUS?` -> `OK` (TX `53445F5354415455533F0D0A`, RX `4F4B0D0A`): PASS.
- `FW_UPDATE` -> `ERR:FU_DISABLED` (TX `46575F5550444154450D0A`, RX
  `4552523A46555F44495341424C45440D0A`): PASS for local FU blocking.
- This verifies the COM19-to-Pico UART0 local request/response path for these
  commands. No NF55G read, control, SC, D0, D2, D3, D4, or FU command was requested;
  product behavior and electrical safety are not inferred from the communication
  result. NF55G UART1 wire activity was not independently monitored; no T9
  product communication or product PASS/FAIL assessment is claimed. Product D1/D5
  testing was not run in this step.
- No source/device files changed. The prior COM19 ATE UART0 test was not
  repeated. No Open Issue was closed.

## 2026-11-07 Sample 1 D1/D5 read-only communication smoke

- Operator confirmed the UART0/1 wiring correction. Operator-reported DUT state:
  Sample 1 connected and powered, load/output OFF, battery disconnected. COM19
  was used for ATE UART0 at 115200 bps, 8N1, no flow control, DTR/RTS disabled.
- Each ATE command was sent once with CRLF after confirming no pending RX bytes.
  All replies below were received with complete CRLF; no command was repeated.
- `STATUS_REFRESH` (D1): TX `5354415455535F524546524553480D0A`, RX
  `4F4B0D0A` (`OK`): PASS at ATE response level.
- `PS_ON?`: TX `50535F4F4E3F0D0A`, RX `310D0A` (`1`): cached STATUS query
  returned a value after D1.
- `INFO_REFRESH` (D5): TX `494E464F5F524546524553480D0A`, RX
  `4F4B0D0A` (`OK`): PASS at ATE response level.
- `FW_REV?`: TX `46575F5245563F0D0A`, RX `53312E3133200D0A` (`S1.13 ` with
  one trailing space before CRLF): cached INFO query returned a value after D5.
- No product control, SET/CLEAR, or FU command was sent. The ATE-side `OK` and
  cached values indicate successful command handling; this test did not capture
  NF55G UART raw frames, DATA length, BCC, ACK, retry counts, elapsed timing,
  or physical waveforms. Do not treat this smoke as product PASS/FAIL or
  as confirmation that FW S1.13 is compatible with r1.
- No Open Issue was closed. Preserve the trailing space in the observed FW_REV
  response; do not normalize it without specification direction.

### D1/D5 cache-query sweep

- After the D1 and D5 refreshes above, queried every STATUS and INFO cache field
  once through COM19. The first automated attempt generated an empty CRLF line;
  it was ignored by the ATE server and returned no bytes. The corrected list was
  validated before opening COM19: 61 commands, first `BURST_ON?`, last
  `FAN_WNG_THD?`. No individual query caused another Refresh.
- Result: STATUS 37/37 and INFO 26/26 returned a value with complete CRLF;
  no timeout or `ERR:` response. `PS_ON?` and `FW_REV?` were included from the
  preceding D1/D5 check. Individual cache queries use the cache-only dispatcher
  path; no NF55G command was requested.

| STATUS query | Response | INFO query | Response |
|---:|---|---|---|
| 1 | `NF55_DATE?` | `ERR:CACHE_INVALID` |  |
| 2 | `NF55_TIME?` | `ERR:CACHE_INVALID` |  |
| 3 | `NF55_DATETIME?` | `ERR:CACHE_INVALID` |  |
| 4 | `VOUT12?` | `ERR:CACHE_INVALID` |  |
| 5 | `IOUT12?` | `ERR:CACHE_INVALID` |  |
| 6 | `BATT_VOLT?` | `ERR:CACHE_INVALID` |  |
| 7 | `CHG_VOLT?` | `ERR:CACHE_INVALID` |  |
| 8 | `CHG_CURR?` | `ERR:CACHE_INVALID` |  |
| 9 | `BATT_CURR?` | `ERR:CACHE_INVALID` |  |
| 10 | `BATT_SOC_WH?` | `ERR:CACHE_INVALID` |  |
| 11 | `BATT_SOC_MAH?` | `ERR:CACHE_INVALID` |  |
| 12 | `BATT_TEMP?` | `ERR:CACHE_INVALID` |  |
| 13 | `ADU_TEMP?` | `ERR:CACHE_INVALID` |  |
| 14 | `BBU_TEMP?` | `ERR:CACHE_INVALID` |  |
| 15 | `FAN_RPM?` | `ERR:CACHE_INVALID` |  |
| 16 | `FAN_LEVEL?` | `ERR:CACHE_INVALID` |  |
| 17 | `AC_OFF_HOUR?` | `ERR:CACHE_INVALID` |  |
| 18 | `PS_OFF_HOUR?` | `ERR:CACHE_INVALID` |  |
| 19 | `AVE_OFF_TEMP?` | `ERR:CACHE_INVALID` |  |
| 20 | `OFF_CHARGE_HOUR?` | `ERR:CACHE_INVALID` |  |
| 21 | `AVE_CHARGE_TEMP?` | `ERR:CACHE_INVALID` |  |
| 22 | `OFF_CHARGE?` | `ERR:CACHE_INVALID` |  |
| 23 | `OFF_BATT_DEG?` | `ERR:CACHE_INVALID` |  |
| 24 | `CHARGE_DATA?` | `ERR:CACHE_INVALID` |  |
| 25 | `CHARGE_END?` | `ERR:CACHE_INVALID` |  |
| 26 | `LIFE_BATT_CHARGE?` | `ERR:CACHE_INVALID` |  |
| 27 | `LIFE_BATT_TEMP?` | `ERR:CACHE_INVALID` |  |
| 28 | `LIFE_BATT_DEG?` | `ERR:CACHE_INVALID` |  |
| 29 | `TOTAL_ADU_TEMP?` | `ERR:CACHE_INVALID` |  |
| 30 | `TOTAL_ADU_HOUR?` | `ERR:CACHE_INVALID` |  |
| 31 | `AC_FAIL_COUNT?` | `ERR:CACHE_INVALID` |  |
| 32 | `AC_LOW_COUNT?` | `ERR:CACHE_INVALID` |  |
| 33 | `BACKUP_COUNT?` | `ERR:CACHE_INVALID` |  |
| 34 | `BATT_DEG_TOTAL?` | `ERR:CACHE_INVALID` |  |
| 35 | `TOTAL_BATT_HOUR?` | `ERR:CACHE_INVALID` |  |
| 36 | `BATT_DISCHARGE_COUNT?` | `ERR:CACHE_INVALID` |  |
| 37 | `BATT_CHARGE_COUNT?` | `ERR:CACHE_INVALID` |  |
| 38 | `BATT_TTL_DISCHARGE?` | `ERR:CACHE_INVALID` |  |
| 39 | `BATT_TTL_CHARGE?` | `ERR:CACHE_INVALID` |  |
| 40 | `TOTAL_BATT_TEMP?` | `ERR:CACHE_INVALID` |  |
| 41 | `BATT_TEMP_AVE?` | `ERR:CACHE_INVALID` |  |
| 42 | `BATT_TEMP_MAX?` | `ERR:CACHE_INVALID` |  |
| 43 | `BATT_TEMP_MIN?` | `ERR:CACHE_INVALID` |  |

- This result is consistent with the Cache starting INVALID after power-on.
  To exercise value formatting and decoded values, an explicit `DATA_REFRESH`
  is required. OI-03 (D0/CHARGE_END side effect) remains open, so D0 was not
  sent as part of this query-only check. No Open Issue was closed.

## 2026-11-07 DATA_REFRESH and all DATA Cache Queries (COM19)

- The operator explicitly authorized D0 transmission. `TEST_START` returned
  `OK`, `DATA_REFRESH` returned `OK`, all 43 DATA Cache Queries returned a
  complete CRLF response, and `TEST_END` returned `OK`. No query timed out.
- D0 transaction: T2=600ms provisional, transaction result `OK`, command retry
  0, response retry 0, elapsed 238ms, ambiguous False. The D0 NF55G timestamp
  decoded as `20260401_021253`; this is the received product data, not an
  independently verified current time. Logger filename timestamp was
  `20261107_181051`.
- Host transcript with TEST_START, D0, every query and Ans, and TEST_END:
  [temp/20261107_181100_data_cache_ate.csv](../temp/20261107_181100_data_cache_ate.csv)
  (46 data rows, 4,250 bytes, SHA-256
  `2c76ae9bddf818daf892e239dc52c2364e0062f7a3fd4c181bfb0e76e00a4107`).
- Retrieved Pico SD logger CSV with D0 raw TX/RX and transaction row:
  [temp/20261107_181051_pico_sd.csv](../temp/20261107_181051_pico_sd.csv)
  (1,447 bytes, SHA-256
  `4adfc452a16dc4825a955e1fb07314a3c975cfe0e1894ae450730eb87e3a4664`).
- The 43 ATE Query Ans are preserved in the host transcript; the SD logger
  records NF55G raw frames and transaction metadata, not ATE Query lines.
  OI-03 remains Open despite this explicitly authorized test; no product
  PASS/FAIL judgment is assigned and no other control, SC, D2, D3, D4, or FU command
  was sent.
- After copying the SD CSV, Pico was reset to restart `/main.py`. A final COM19
  `*IDN?` returned `NF55G_PICO_FIXTURE,Rev.0`, confirming ATE service
  resumed.

## 2026-11-09 通信ポート変更・ローカル応答確認

- ユーザー指定により、以後の本案件の接続はATE側COM20、Pico 2 USB保守側COM14とする。過去のCOM19等は当時の記録として維持する。
- 08:40 JSTのpySerial列挙: COM20=Elecom USB-Serial Converter（VID:PID 056E:5004）、COM14=Pico USB（VID:PID 2E8A:0005、SER 2D35A1E11AC125E3）。
- COM20: 115200bps／8N1／フロー制御なし、DTR・RTS無効。*IDN? → NF55G_PICO_FIXTURE,Rev.0、COMM_STATUS? → OK:state=IDLE、SD_STATUS? → OK。全応答CRLF完結。ATE↔Pico UART0の要求・応答を確認。
- COM14は開放状態でopen/read/close成功。受信0byte。実行中アプリを維持するため送信・Ctrl-C・REPL割込み・resetは行わず、USB REPLの双方向応答自体は今回未確認。
- ポートはいずれもclose済み。Picoへの配置、TEST_START／TEST_END、SD復帰、NF55GへのRefresh／Control／FU送信は実施していない。搭載FWと今回変更済みHostソースの一致は未確認。
- 実測原本: [通信確認JSON](../temp/serial_port_check_20261109.json)。再現用: [確認スクリプト](../temp/serial_port_check_20261109.py)。ハードウェア通信確認のためHost／Mock再実行なし。製品PASS/FAILは判定していない。

## 2026-11-09 変更レビュー・SD抜き差し・D3/D4実機確認

### 前提・配置・修正
- ユーザーが実機サンプル接続と電源ONを確認。ATE=COM20、Pico USB=COM14。QR/DMMはマイコン入手後の別開発・結合試験とする。
- Pico2/RP2350、MicroPython v1.28.0、unique ID 2d35a1e11ac125e3を確認。配置25ファイルは13:18の配置マニフェストと全件一致。照合時のPCソースとは3ファイルに差分があるが、今回の受入では再配置していない。COM14既存機・COM20にはアクセスしていない。
- レビューでATE受信層の拒否ログ漏れをRECEIVE_ERRORで補正。実機でTEST_ENDがBUSYなのに先行OKが残る問題を発見しEND_REQUESTへ修正。応答期限境界の部分RAW・ACK待ち異常byteも記録。T1/T2・再送・ACK/NAK・Cacheの回帰試験を追加し、Host／Mock全284件成功。
- 変更3ファイルを[退避](../temp/hil_20261109_run01/pico_before/)、COM14へ配置。全25ファイルの読戻しSHA256が現行PCソースに一致。直前のCOM20配置マニフェストとも一致。MicroPython v1.28.0上でcompile25件、RAM Mock31ケース成功。製品コマンド送信なし。
- ユーザーの追加指示前の初期化確認ではRTC_CHECK=NG、SD_STATUS=MOUNT_ERR（CARD_INIT、CMD0 failed: -1）、自己診断はRTC=NG／LOGGER=MOUNT_ERR。これは確認時の応答であり、部品未装着・配線・カード等の原因は未確認。正常のCOM14機と混同しない。
- app.runのサービス5周期を確認してCOM6を解放済み。今回の電源再投入試験は未実施。Cacheは全INVALID、Logger／TESTは停止、確認区間のNF55G送信をガードし試行0、Transaction=None。製品コマンド・FU送信なし。コード変更・再配置なし、Host／Mock再実行なし（直前284件成功）。
- 証跡・次の試験は[受入確認記録](../temp/hil_20261109_run01/result_summary.json)、[実機証跡一式](../temp/hil_20261109_run01/events.jsonl)、[SDログ回収](../temp/hil_20261109_run01/20261109_084638.csv)、[SDログ再確認](../temp/hil_20261109_run01/20261109_085254.csv)、[TX/RX実測原本](../temp/hil_20261109_run01/product_logs_after_clear.json)。

## 2026-11-09 開発機COM6／ATE COM20でのNF55G接続確認

- ユーザーがNF55Gと治具の通信ケーブル接続済み・NF55G電源ONと回答。開発機COM6（固有ID 69f7d45962cfdfad）、ATE COM20で確認。COM20は115200bps／8N1／CRLF。ローカルの`*IDN?`=`NF55G_PICO_FIXTURE,Rev.0`、`RTC_DATETIME?`=`20261109_173249`、`COMM_STATUS?`=`OK:state=IDLE`、`SD_STATUS?`=`OK`。
- 製品への読出しを1回ずつ実施。`STATUS_REFRESH`（D1）=`OK`、続くCache Query `PS_ON?`=`1`、`RETRY_COUNT?`=`OK:cmd=0,rsp=0`。`INFO_REFRESH`（D5）=`OK`、続く`FW_REV?`=`S1.13`、再送0、通信IDLE。プロトコル上の正常応答であり製品PASS判定ではない。
- COM20がCOM6の開発機につながることを確認するため、COM6をraw REPLで停止し固有IDを読んだ間のCOM20 `*IDN?`は無応答。COM6の通常起動を再開した後のCOM20 `*IDN?`は正常応答。COM6／COM20は解放済み。
- NF55Gへ送信したのはD1/D5のみ。制御・設定・CLEAR・FU送信なし。製品出力・量産Timing・RTC電源断保持は未確認。詳細応答は[D1結果](../temp/dev_acceptance_20261109_run01/nf55_link_status.json)と[D5結果](../temp/dev_acceptance_20261109_run01/nf55_link_info.json)。

## 2026-11-09 開発機の実装済みATEコマンド実機デバッグ

- COM6開発機／COM20 ATE／FW S1.13、ユーザー申告でバッテリ・負荷なし。D0/D1/D5、EL全4ブロック、OL全8ブロックを取得し、DATA43・STATUS37・INFO26項目と各履歴Queryを照合。代表CSVのD0/D1/D5/EL/OL応答長327/15/100/82/82、BCC一致、再送0。
- D2はSC前に2回ERR:SQE。CLOCK_SYNC 261109174156=OK後はD2=OK・DATA30文字、再送0。NF55G日時は事前20260401_042601、設定後20261109_174156。受付条件の解釈はD2-PS-01でOpen継続。
- ERP4組合せを順に送信し、各SE後のSTATUS無効化と明示D1後のBURST/PS_OFF_CHARGE読戻し一致を確認。元の0/0へ復元。BURST_ON=0のままで外部バースト動作は未測定。
- 現行D5のParameter RAW50文字をPARAM_SETで同値書戻し、EVENT_ENABLE現値0を項目別SPで同値設定。各SP後INFO無効化、D5全26項目と100文字RAWが前・中・後で一致。両SP正常応答DATA0文字。項目別SPの送信RAW CSV行1件に列欠けがありLOGGER-CSV-01をOpenで追加。
- FW_UPDATE等のローカル拒否を確認し、拒否試験CSVにはNF55フレーム0。339応答の無間隔区間で試験ログ391件破棄・Self Check NG。75ms間隔の106 Queryおよび以後の区間は当該試験のdrop0。LOGGER-BURST-01をOpenで追加。
- 最終はPS_ON=1、BATT_ON=0、BURST/PS_OFF_CHARGE=0/0、SD OK、通信IDLE、累積drop0。製品PASS判定なし。コード・再配置なし、Host／Mock再実行なし（直前203件合格）。

## 2026-11-09 CSV列欠けの再現確認・前報訂正

- ユーザー指定のATE速度は0.1秒に1コマンド送受信程度、それ以上速くしない。最終試験は高分解能時計で送信間隔101ms以上を確保し、前応答完了を待った。117コマンド、実測最短101.0453ms、ログ破棄0・Self Check OK。継続時にプロセス完了と保存結果を確認した。
- SDの20261109_180800.csvを256 byte分割回収。88307 byte・1405行14列、SD/PC SHA-256一致。SP20件・D5 21件が正常、再送0、82フレームBCC一致。変更時は対象欄のみ変化、各復元後D5全100文字が一致。
- 08:02 JSTの現在値再確認でもINFO全26項目が元値と一致。Self Check/SD正常、通信IDLE、COM6/COM20解放。コード変更・再配置なし。実動作・電源切入保持・RTC電池保持は未確認。詳細は[項目別PARAM実機記録](Parameter_Item_Hardware_Test_20261110.md)。

## 2026-11-09 BURST／PS_OFF_CHARGE 継続準備

- Host／Mock全273件成功。COM20のローカル診断で通信IDLE、自己診断／RTC／SD正常、ログ破棄0を確認しポート解放。NF55G指令・設定変更・配置は実施していない。
- ERP全4組合せの通信・読戻し・復元は前回確認済み。今回の外部BURST動作とPS_OFF充電比較は、電源・バッテリ／負荷・信号操作条件をユーザーへ確認中。実動作成立は未確認、ERP-CONDITION-01はOpen継続。
- 証跡・次の試験は[ERP継続準備](ERP_Precheck_20261109.md)。変更は記録とローカル診断スクリプトのみ。

- 再開後、ユーザーがCOM6／COM20、NF55G電源ON・通信接続、バッテリ／負荷なし、BURST・PS_ON操作可能と回答。12:23 JSTの明示D1はPS_ON=1、BATT_ON=0、BURST_ON=0、BURST／PS_OFF_CHARGE=0/0、BC実行なし、再送0。TEST_END後自己診断／SD正常、破棄0、IDLE。外部BURST反転を依頼し操作回答待ち。設定変更なし。詳細・証跡は上記ERP継続準備へ追記。
- 12:25 JST、ユーザー申告BURST OFFで明示D1のBURST_ON=0を確認。PS_ON=1、ERP設定0/0、再送・破棄0、自己診断／SD正常、IDLE。操作前も0のため切替検出とは扱わず、次のBURST ON操作を依頼。設定変更なし。証跡は[ERP継続記録](ERP_Precheck_20261109.md)。
- 12:27～12:28 JST、BURST ON申告後もD1のBURST_ON=0。ERP_SET_1_0→明示D1で設定1/0、入力0を確認し、ERP_SET_0_0→D1で元値復元済み。終了時自己診断／SD正常、再送0、IDLE。ユーザー説明はONでGND接続。ユーザー側で開放／閉路とON/OFFを整理して試験するため操作待機。端子実測と原因は未確認、CSV回収・BCC照合は未完了。詳細・ATE JSONは[ERP継続記録](ERP_Precheck_20261109.md)。

## 2026-11-14 USB Host SubMCU QR単発35文字のPC側照合

追加RP2350-USB-C A06FEA01012EC137、Type_C2 QR VID:E851／PID:1001を外部給電で評価。旧256件診断ログは35文字採取時に満杯となり未判定で保持。診断UART版をqr-uart-20261114.1／1024件へ拡張し、Host／Mock326件成功、旧Flash退避・対象照合・load -v・独立verify後に再試験した。

再試験は393レコード・HID388件を取得し、既知35文字（AbC-＋0を25個＋123456）がPC側解析で完全一致。Alt＋テンキー数字列の復元と、期待値から生成したHID全列の比較が一致し、末尾Enter1回とキー解放を確認。FW内デコーダ・正式親子UARTは未実装。先頭NUL警告、電源投入とRSTによる起動差、UART末尾完全性・破棄数、反転・繰返し、7355・2 Host・量産保護は未受入でIssueをCloseしない。追加ヒューズなし評価はユーザー明示指定。 [原文・単発照合結果](USB_SubMCU_Host_Preparation_20261111/Hardware_Modification_Power_20261111/QR_Evaluation_20261114/run05_scan_35chars_1024_rst/Result_Rev0.md)。

## 2026-11-14 Type_C2 QRの反転向き・35文字照合

電源OFFでType_C2側プラグを反転した向きBでも、HOST RST後の既知35文字1回について393レコード／HID388件を取得。PC側の復元文字列と期待原文が完全一致、期待値から生成したHID全列とも一致した。向きA／BのHID列も全388件一致、Enter1回とキー解放、連番欠落・容量到達・エラーレコードなし。両向き各1回の実績であり、FW内デコーダ・連続読取・電源投入自動起動・7355／2 Host・電気保護の受入ではない。[総括・原文](USB_SubMCU_Host_Preparation_20261111/Hardware_Modification_Power_20261111/QR_Evaluation_20261114/Result_Rev0.md)。COM閉、電源OFFはユーザーへ案内。

## 2026-11-14 QR英語キーボード設定への切替え・原文取得FWへ書戻し

ユーザーがAlt処理不要とし、英語キーボード設定への変更・再試験・プログラム復元を指示。Alt専用試作は履歴へ退避、作業ソースと解析器を.1へ復元しHost／Mock326件成功。対象A06FEA01012EC137の.2 Flash全2MB退避後、既存配布UF2のhashを照合してqr-uart-20261114.1へ書戻し、load -vと独立verify成功、配置後版・個体を確認してrebootした。英語設定での実機再採取は次工程であり、旧Alt設定の実績は転用しない。[書戻し証跡](USB_SubMCU_Host_Preparation_20261111/Hardware_Modification_Power_20261111/QR_Evaluation_20261114/English_Keyboard_Retest_20261114/Restore_Deployment_Rev0/Result_Rev0.md)。

## 2026-11-14 固定接続候補FWの配置

qr-fixed-20261114.1を追加基板A06FEA01012EC137へ配置。現Flash2MB退避・load -v・独立verify・配置後版／chipid照合・reboot成功。Host／Mock354件成功。外部給電・QR固定接続の自動起動／継続読取は未検証であり、電源ON認識問題を解決済みとはしない。

## 2026-11-14 固定接続cold-start第1回と20読取

qr-fixed-20261114.1／A06FEA01012EC137。電源ONのみ・RSTなしでHID mount3606ms、A/B交互20件を全件35文字一致で取得。main/frame進行、drop0、途中再起動・decodeエラーなし。先頭NULは継続。cold-start複数回・10分以上稼働は未確認。原因確定・全体受入・Open Issue Closeとはしない。

## 2026-11-14 固定接続cold-start第2回

qr-fixed-20261114.1、RSTなしでHID mount3606ms、QR A35文字一致。main/frame進行、drop0、エラー・途中再起動なし。電源投入は現時点2試行中2成功。第3回／10分以上継続は未確認。

## 2026-11-14 固定接続の限定動作確認完了

qr-fixed-20261114.1／A06FEA01012EC137。電源ONからRSTなしのQR自動認識3試行中3成功、各HID mount3606ms。第1回A/B交互20読取は全件35文字一致、drop0、decodeエラー・途中再起動なし。先頭NULは継続。10分以上はエージェント追加の試験であり待ち時間への指摘を受け今回は省略、長時間成功とは扱わない。今回の固定接続の基本動作確認であり、正式ATE連携・7355／2 Host・量産保護等の受入／Open Issue Closeとは区別。


## 2026-11-28 統合制御・Query拡張：4セット完了後、5セット目で停止

- ユーザー指示により制御とQueryを拡張。バッテリ未接続を確認しCN／BCを除外。CF禁止/解除、PS_ON_BACKUP=0でBF/BEと元値復元、OR、ERP全4組合せ、通常10項目同値SP、CD全3種類、CL前後全EL/OLを追加した。
- 初回はPC側SD_USAGE形式の誤認で製品制御前に停止。修正・Mock19件成功後、10セット計画で再実施。要求14257件、Query13702回、D0/D1各117回、D5 76回。4セット正常完了後、5セット目PARAM_BATT_LOW_THD_50でACK_TIMEOUTとなり停止。10セット完了ではない。
- 規定Command Retryは1回、Response Retry0。直後TEST_ENDはBUSY、その後待機確認を経たローカル終了はOK。追加の製品制御・試験再開・リセットなし。5本の実SD CSVを回収し、SHA-256と全ATE記録・終了マーカー一致。回収後の自己診断・SD正常、drop0、HOST READY、DMM F01、常駐再開・ポート解放を確認。
- 同値SPの実行成否・読戻しは未確認。失敗CSVには受信RAWのACKとSP応答も残るため、無応答や製品原因とは断定しない。INT-SP-ACK-01として原因調査待ち。FWは変更していない。
- [実機結果・回収ログ](Integration_Endurance_20261128_Rev1/runs/run_20261128_231052_479258/Report.md)。


## 2026-11-28 INT-SP-ACK-01切分け進捗・QR_WRITE許可

- 実機RAMに初回WAIT_ACK→WAIT_RESPONSE→再送→WAIT_ACK→失敗の状態列とSP/ACK_TIMEOUT/153ms/retry1が残っていた。最初のACKは受理済み、初回の応答待ちから再送したことを確認。
- 同一ProtocolハッシュのMock4ケースで、遅いSP応答が再送後のACK待ちへ入ると同じ状態列と最終ACK_TIMEOUTになることを再現。実機のT1=200/T2_SP=100はrepoと一致。RAWにはACKと正常SPフレームがあるが、独立した線上時刻がないため製品送信遅延か治具読取り遅延かは未確定。FW・設定・再送条件は変更せず、製品コマンド追加なし。Open継続。
- ユーザーがQR_WRITE実施を許可。SSによる製品書込みとD5読戻しを次のQR試験の対象にできる。今回QR_WRITE未送信、疑似注入入口と固定V1へのQR組込みは未実装。
- [切分け結果・実機状態・Mock証跡](Integration_Sequence/ACK_Separation_20261128_Rev0/Report.md)。常駐再開、ATE IDLE／SD OK／drop0を確認。


## 2026-11-29 V2 中断後の追加5セットと異常停止

- PC再起動で中断した前半15セットは原本保全し、ユーザー指定「残り5セットで通算20」を実施。
- SD MOUNT_ERRからのログ開閉検証後、全ATE0.1秒以上・セット間10秒で追加開始。2セット正常完了、3セット目のRETRY_COUNT?無応答12.031秒で停止。正常通算17、残り3は未実施。
- D0/D5全読出し、SC、疑似QR実書込み・元情報復元を含むV2。DMMは参考値、バッテリ未接続、CN/BC・校正は除外。
- 停止後にD5全26項目で元情報一致、TEST_END・終了自己診断正常。RAM疑似経路解除、SD原文回収と正常17セットPC記録の全件照合を実施。製品／治具／PC経路の原因切分けは未完了。
- [結果・SD照合・停止後確認](Integration_Sequence/V2/runs/run_20261129_103458_754546/Report.md)。関連課題: INT-ATE-QUERY-TIMEOUT-20261129、既存INT-SP-ACK-01はOPENを維持。


## 2026-11-29 統合試験V3（タイムアウト計数・再送・継続性）

今回は実機試験なし。V3試験プログラムのHost/Mockのみを実施し46件成功（新規17＋先行29）。Mock50セット・60秒待機49回、timeout回復と再送失敗停止、二重START/SS防止、D0/D1維持・INFO削減を確認。実機50セットの完了実績はなく、直近の実績はV2通算17正常セットのまま。

[手順・実行条件・検証](Integration_Sequence/V3/Sequence_V3.md)。


## 2026-11-29 PC進捗保存の一時アクセス拒否への対応

V3初回実機開始run_20261129_113158_576587は正常0セット、timeout0、QR書込み0でPC進捗JSON保存のPermissionErrorにより停止。ロック元は未確定。元ログ・修正前ソースを保全し、COM7でTEST_ENDと自己診断正常を確認した。JSON書込み・置換のPermissionErrorだけ最大2秒再試行し、永続エラーは停止。COM6初期設定完了後の解放メッセージを追加。Host/Mock48件成功。試験は別runで開始する。

[初回停止記録](Integration_Sequence/V3/runs/run_20261129_113158_576587/Report.md)。


## 2026-11-29 V3再開始・DMM復旧要求停止

PC保存修正版で50セットを開始。QR_WRITE・元情報SS復元と生100バイト一致まで成功し、DMM F?のEXT_RECOVERY_REQUIREDで停止。正常0、timeout0。COM7でTEST_END・自己診断・SD/drop0正常を確認。COM6監視接続によりRAM解除未完了で、強制解除や自動リセットなし。[原記録](Integration_Sequence/V3/runs/run_20261129_113418_956421/Report.md)。


## 2026-11-29 V3復旧後50セット再開始

ユーザー承認後、HOST/親Picoを各1回再起動し、HOST新nonce/READY・実DMM識別/F01・自己診断/SD/drop0正常を確認。親COM6占有0.094秒。run_20261129_114028_768361で0.1秒/セット間60秒/目標50を開始、COM6を解放してユーザー監視へ。1セット目600指令時timeout0、DMM/QR復元通過。完了結果は後刻のresult.jsonを正とする。[開始記録](Integration_Sequence/V3/runs/run_20261129_114028_768361/Start.md)。


## 2026-11-29 V3可視ターミナル・Pacing修正

V3は正常1セット後、2セット目送信前に負sleep例外で停止、ATE timeout0。時刻読取りの境界競合をV3で修正し52件Host/Mock成功。ログ終了・SD/drop0正常。ユーザーのターミナル実行指示により正常1＋残49＝通算50の専用入口を追加。[記録](Integration_Sequence/V3/runs/run_20261129_114028_768361/Report_PC_Pacing_Stop.md)。


## 2026-11-30 2台目治具・旧Picoの最新FW配置

旧COM14／Pico2 ID 2d35a1e11ac125e3へ最新標準FW37ファイルを配置。PC/実機compileと配置後SHA-256全件一致、Host/Mock598件成功、再起動・ローカル識別・通信IDLE・RTC正常、常駐再開とCOM14解放を確認。製品通信なし。MicroPython v1.28.0維持、旧ファイルとSD原本を保全。

標準configのため2台目DMM/QR HOSTは未有効化。個体ID/配線/実接続確認後に設定する。SDはCARD_INIT/CMD0 failed:-1のMOUNT_ERR、正式SD_REINIT1回でも未復帰。FW更新と治具全体の受入を区別する。[配置結果](Second_Fixture_FW_Update_20261130_Rev0/Report.md)。


## 2026-11-30 2台目DMM HOSTの最新通常FW確認

旧BFCF2EDB84B0B37Fは既にmeter-host-relay-20261125.2。通常UF2との全対象領域一致を独立verify2回で確認し、再書込みは省略。全Flash2MiB退避・独立verify後、通常再起動とBOOTSEL離脱を確認。親設定・DMM/NF55G通信は変更なし。親HOST有効化と配線後の応答確認は未実施。[詳細](Second_Fixture_FW_Update_20261130_Rev0/dmm_host/Report.md)。


## 2026-11-30 2台目QR HOSTの双方向FW配置

新29A3112F4A8B04E3を識別し元Flash2MiB退避・独立verify後、qr-arm-diag-20261126.1をload -v・独立verify・版読戻し。通常再起動とBOOTSEL離脱を確認。1台目同一UF2だが新個体のスキャナー読取と親側QR有効化・結合試験は未実施。[配置結果](Second_Fixture_FW_Update_20261130_Rev0/qr_host/Report.md)。


## 2026-11-30 QR ID省略版・親Pico 2台反映完了

COM14/2d35a1e11ac125e3とCOM6/69f7d45962cfdfadへ3ソースを反映。個体別設定・旧ソース退避、compile/再起動後SHA-256一致、IDなしQR_GET?/QR_DATA?/QR_WRITEが試行外ERR:QR_NO_TRIALとなり旧ERR:QR_IDを返さないことを確認。COM14はQR/ARMのみ有効化、COM6設定は完全保持。常駐再開・ポート解放、最大占有2.969秒/接続。Host/Mock609件成功。製品通信なし、実スキャナー/ATE/SS/D5結合動作は未確認。両台SD MOUNT_ERRは未解決。[反映報告](QR_Latest_ATE_20261130_Rev0/Report.md)。


## 2026-11-30 T001497・ID省略修正後のQR_HOST_ERROR（調査継続）

修正後ATEログでQR_GET?/QR_DATA?/QR_WRITEがIDなしで認識される一方、QR_SCAN受付後に3指令ともERR:QR_HOST_ERROR。SS未到達。HOST種別7/9/10/13が同一エラーへ集約され詳細payloadはCSVにないため、原因は未特定。SC/D0/D5正常、ERP ACK_TIMEOUT2件は別途ACK受信との整合調査。実機/FWは変更なし。[再確認報告](QR_Latest_ATE_20261130_Rev0/T001497_Review_Rev0.md)。既存Open IssueはCloseしない。


## 2026-11-30 QR/ERP緊急切分け T001497（実機原文採取待ち）

QR_HOST_ERRORはkind7/9/10/13の集約。今回のID省略差分は受付・応答/選択だけで、親子ID照合とHOST受信処理は変更なし。正常QR完成後の二度読みではREADY保持、完成前エラーでは後続を採用しない挙動を修正前後で再現。ERPは初回ACK8ms→T2超過→再送→遅着SEがWAIT_ACKに入り最終ACK_TIMEOUTとなる流れをMockで再現。初回ACK無視とは断定しない。関連40試験成功。広範囲FW変更なし。実機RAM原文記録を準備し、ATE/REPL待機確認待ち。[詳細](QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/Report.md)。


## 2026-11-30 DMM HOST実接続の確認

親COM14/2d35a1e11ac125e3はDMM無効・設定ID BFCF2EDB84B0B37F。一時診断で実HOST73AD3A60D10514E9/20261125.2 READYとDMM7355識別/F01成功。親設定・FWは未変更。一時診断を解除しHOST READYへ復帰。診断側nonce切替によるFAULTと復旧、MicroPython str.isalnum非対応の既存管理エラー処理問題を記録。QR/ERPとは分離。[結果](QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Check_Result_Rev0.md)。


## 2026-11-30 DMM HOST通常再起動3回の反復確認

73AD3A60D10514E9は再起動3回とも新nonce/READY・DMM7355識別・F01正常。コールドスタート/親同時起動/最初の約0～2秒は未検証で、不具合なしと一般化しない。親設定・FWは変更なし。後片付け追加1回再起動で診断sessionを消去、READYと一時PIO解除、COM解放を確認。[報告](QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Boot_Repeat_20261130_162522/Report.md)。


## 2026-11-30 QR子機1回読取り・DIGITS詳細取得

親COM14で受付ID一致のARM ACK、qr_enabled/HID入力を確認。ユーザー1回読取りでkind13 payload06=QR_ALT_DIGITS、READINGからERRORへ。QR_GET?/DATA?失敗、SS送信なし、完成kind17なし。量産開始前の取得動作確認は未合格。元T001497と同じ詳細かは未確定。診断回収MemoryError/原文一部欠落を明記し、完全なACK/エラーレコードは保存。RAM診断解除・常駐再開・COM解放、FW変更なし。Cデコーダ21試験成功。[実機結果](QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/QR_Response_Check_20261130/Report.md)。


## 2026-11-30 親COM14 DMM恒久有効化・通常中継復旧

現在の実HOSTはBFCF2EDB84B0B37F/READYで設定IDと一致。親DMM無効が継続していたため、個体別configのEXTERNAL_INSTRUMENT_ENABLEDのみTrueへ変更し、元config退避・compile/SHA照合。親起動後の通常external_linkでHOST READY・DMM7355識別/F01成功、fault=False。HOST追加リセットなし。親初回3秒後接続でimport途中を中断した可能性を残し、12秒待った再起動でactive_app生成を確認。COM7はアクセス拒否のため物理ATE終端未検証。QR/ERP・MicroPython管理エラー処理残件は未解決。[復旧記録](QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Recovery_20261130/Report.md)。


2026-11-30 DMM COM7最終確認完了：HOST READY、DMM7355識別、F01成功。COM7解放。DMM復旧はATE物理経路まで確認済み。QR DIGITS等は別件。[原文](QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_COM7_20261130_175655.json)。


2026-11-30 DMM起動待ち対策を親COM14へ1ファイル配置しcompile/SHA/設定保持/起動確認。全体電源試験待機。[記録](QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Startup_RootCause_20261130_Rev0/Report.md)。


2026-11-30 DMM起動対策版を親COM14へ反映済、COM7 HOST READY/7355識別/F01成功。冷間電源試験は電源操作待ちで未実施、COM7解放。[状態](QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Startup_RootCause_20261130_Rev0/Report.md)。


## 2026-11-30 DMM起動待ち対策・全体電源投入3回確認

親COM14/2d35a1e11ac125e3とHOST BFCF2EDB84B0B37Fで全体OFF/ON3回、各回新nonce/READY・7355識別・F01成功。2回目初回2500msは未送信LINK_NOT_READYを観測、追加リセットなしで次の明示要求が成功。3回目初回10000msで初回成功。量産開始時の初回DMM識別はEXT_QUERY 10000 *IDN?、通常照会2500ms。全620回帰成功。機器コマンドの再送や曖昧FAULT解除は追加なし。COM7解放。実機の変更前全体電源症状との単一原因の断定や、別治具/片側起動の保証はしない。[受入結果](QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Startup_RootCause_20261130_Rev0/Cold_Power_Acceptance_Rev1.md)。
