# NF55G 統合・反復試験 Rev.0

2026-11-28の会話に基づくPC側ATE試験スクリプト。校正・QRは除外。10セット、完了したセットと次セットの間に60秒待機する（計9回）。最終セット後は待たない。

## ワンセット

1. TEST_START、PICO_SELF_CHECK?、SD状態・ログ破棄数の確認。
2. PCの日本時刻をCLOCK_SYNC YYMMDDHHMMSSでNF55Gへ設定。RTC_CHECK?／RTC_DATETIME?で治具RTCを別途確認する。RTC自体は書き換えない。
3. DATA_REFRESH（D0）直後に全43 DATA Query、STATUS_REFRESH（D1）直後に全37 STATUS Query。
4. PS_ON=1を確認してD2_REFRESH、D3_REFRESH。D2・D3の専用ATE Queryは現行仕様で未定義のため送らない。正常応答は通信・完全Decode・Cache更新成功を意味し、専用値の読出し確認は範囲外。
5. INFO_REFRESH（D5）直後に全26 INFO Query。
6. DMMのF?／INIC?／TRS?／H?／R?を照会。DCV・連続・即時・ヘッダなし、R3またはR5を確認してMD?を一度取得。設定間の間隔は20ms。設定の自動変更はしない。
7. ERP_SET_0_0／1_0／0_1／1_1の4組合せを実施。各回、明示STATUS_REFRESH後にBURST?／PS_OFF_CHARGE?を読み戻して指定値と比較する。最後にそのセット開始時の両設定を明示復元・読戻しする。
8. 指定されたCD系クリア1種、CLEAR_LOG、TEST_END。
9. 最終PICO_SELF_CHECK?、SD_STATUS?、LOG_DROP_COUNT?、COMM_STATUS?を確認。

NF55G Transactionの直後にはRETRY_COUNT?を記録。NF55G側の既定リトライで回復した場合は継続し、PC側の自動再送は行わない。

## 停止条件と記録

- NF55G・DMMのtimeoutを含むERR応答、PC側受信timeout、NG自己診断、SD異常、ログ破棄数増加、応答形式異常、ERP読戻し不一致で停止。NG状態ビット自体を製品FAILにする規定は追加していない。
- 未実行の制御・消去・次セットへ進まない。PC側の応答timeout／受信同期喪失後はTEST_ENDも追加送信しない。完成した応答により同期を維持できている場合だけ、TEST_ENDを一度試みる。エラー後のERP自動復元は行わず、復元未完了フラグを残す。
- TEST_END自体が失敗した場合は再送しない。Ctrl+Cも同じ停止方針。PC・OS異常終了時の後処理は保証しない。
- ate.jsonlにセット番号、時刻、指令、受信値、送受信原文HEX、処理時間、失敗理由を逐次flushして保存。result.jsonに完了セット数・停止コマンド・DMM参考値・ERP復元状態・試験が継続中の可能性を保存する。
- DMMは約40mVの参考電圧。電流へ換算せず、40mVとの一致を合否条件にしない。負荷電流・実充電・バースト実動作・耐用寿命の検証結果として扱わない。
- SEQUENCE_COMPLETEはPC試験手順の完了を示す。製品PASSやSD CSV回収・内容照合済みを意味しない。

## 未確定事項・制約

- 「データ消去」の正式範囲は未確定。CLEAR_DATAというコマンドは未実装。CLEAR_ALL／CLEAR_POWER／CLEAR_BATTから実行時に必ず選択する。CLEAR_ALLへ自動置換しない。CLEAR_LOGはNF55G履歴消去であり、Pico SDの試験CSVは消さない。
- D3はLIFE_CALC clear、D2はDATA Cache無効化等の副作用あり。SCも製品時刻を変更する。CD系クリアで満充電情報等が初期化され、初期充電が動作し得る。今回の実負荷未接続という前提だけではバッテリ未接続とは判断しない。実行前に実機構成と選択した消去範囲を確認する。
- ERPの4組合せ・元値復元は本草案の試験設計。設定読戻しまでを対象とし、外部信号・負荷を伴う実動作判定は含めない。
- 専用ATE UARTのCOM番号は未確認。COM6はPCで認識したPico USBであり、本スクリプトのATE接続先とみなさない。57600bps 8N1、要求CR、現行FW応答CRが前提。REPL操作やFW配置は行わない。
- 校正・QR・FU・D4・BC・バックアップ・出力再起動は送信しない。充電単独CN/CFは今回合意したERPのPS_OFF充電設定と別であり追加しない。

## 使用方法

手順の表示だけ（ポートを開かず、実機送信なし）:

```powershell
python scripts/run_integration_endurance_20261128.py
```

正式なATEポートと消去範囲を確認後、以下のプレースホルダーを置換して実行する。ここではCOM番号・消去範囲を仮定しない。

```text
python scripts/run_integration_endurance_20261128.py --execute --ate-port <ATEのCOM番号> --clear-command <CLEAR_ALLまたはCLEAR_POWERまたはCLEAR_BATT>
```

実行にはpyserialが必要。結果保存先は既定で本フォルダ配下runs/run_日時。上書きしない。`--count`／`--interval-seconds`で変更可能。

根拠: AGENTS.md、ATE_Command_List_for_Test_Program_Rev6_20261128.md、src/nf55_command.py、src/diagnostic.py。D2/D3の未定義Queryを追加せず、現行FW契約を変更しない。

## 検証

Host/Mockで10セット・9回待機、timeout時の停止、余分なUART応答の検出、ERP不一致、ログ異常、DMM異常値、消去未指定時の無送信を確認する。実機送信・製品FW変更は未実施。実行結果はValidation.mdを参照。
