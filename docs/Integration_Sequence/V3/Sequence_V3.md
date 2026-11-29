# 統合動作テスト V3：タイムアウトを記録して継続性を確認

2026-11-29 ユーザー指示に基づく変更。V2の過去実績・コードを残し、V3を新しい実行入口とする。今回はHost/Mock検証のみで、実機50セットは未実施。

## 実行方法

リポジトリのルートで実行する。

```powershell
# 手順・条件表示のみ。機器へ送信しない。
.\.venv\Scripts\python.exe -B scripts/run_integration_sequence_v3.py

# 実機実行：目標50セット
.\.venv\Scripts\python.exe -B scripts/run_integration_sequence_v3.py --execute --count 50 --command-interval-seconds 0.1 --interval-seconds 60
```

既定値も50セット／全ATE送信開始間隔0.1秒以上／セット間60秒。`--count N`で目標正常完了セット数を指定する。「01秒」は直前までの設定に合わせ0.1秒と解釈。直前応答が0.1秒以上かかった場合は、その完了後に次を送る。回復確認・再送も同じ間隔制御を通す。NF55G内部のT1/T2、Command Retry最大1回の仕様は変更しない。

## タイムアウト時の動作

1. PCのATE応答待ち約12秒、または治具の`ERR:ACK_TIMEOUT`／`ERR:RESP_TIMEOUT`等を検出したら、セット番号・コマンド全文・初回/再送・時刻・原文・種類を保存し、タイムアウト回数を増やす。
2. 遅着バイトを捨てずHEXで記録する。最大2秒の範囲で受信が300ms静かになったことを確認する。
3. `*IDN?`の固有識別応答、`COMM_STATUS?`のIDLE応答で再同期を確認する。BUSY、無応答、別応答なら新しい製品Transactionを重ねず停止する。
4. RAM試験入口`IT_RETRY_ARM <実行nonce> <指令ASCIIのHEX>`で直前指令の再送を準備し、**タイムアウトした同じ文字列の指令を1回だけ再送する**。
5. 正しい応答が返れば回復として記録し、通常の読戻し・形式・状態確認を続ける。応答が戻ったことだけを製品PASSとしない。
6. 再送もタイムアウトなら2件目として加算して停止。再送拒否・NG・不一致、回復確認不能も停止。回復確認指令自体のタイムアウトも別に加算し、再帰的な回復・無限リトライはしない。

「直前指令」は応答を待っていた指令を指す。例：`RETRY_COUNT?`が無応答なら、その前のSSを再度送るのでなく`RETRY_COUNT?`を再送する。

タイムアウト件数は**PC応答待ち時間超過と、ATEへ返ったTIMEOUTエラー**を数える。NF55G内部の再送は`RETRY_COUNT?`に別記録し、内部再送の全てを推測でタイムアウトに加算しない。初回と再送が両方タイムアウトすれば2件。回復しても件数を消さない。

### 一度受け付けた指令の応答欠落

TEST_START、TEST_END、QR_SCAN、QR_WRITE、IT_QR_RESTOREは、成功済み応答だけがPCへ届かなかった場合、無条件に実処理を繰り返すと別試行や二重書込みを生む。そのためRAMハーネスは、明示ARMに対する同一指令の再送時だけ、直前の成功受付結果を再配信する。ATEからは同じ指令を再送するが、製品へ二重SSや別セット開始を送らない。

この場合は`REDELIVER_ACCEPTED`、通常の再実行は`REEXECUTE`としてPCへ記録し、再配信件数も別集計する。失敗したSSを成功扱いで再配信することはない。既存の書込み状態ガード等が再送を拒否した場合は停止する。通常の次セットSTARTにはこの再配信を使わない。

## 1セットの順序

1. TEST_START、自己診断・SD・開始時累積ログ欠落値の確認。
2. SCでPC日本時刻へ同期、RTC各Query、SD使用量確認。
3. D0＋全43 DATA Query、D1＋全37 STATUS Query、D5＋選択14 INFO Query。元設定・ERP・CF・バックアップ状態を保存。
4. PS_ON=1を確認しD2・D3、D0/D1全Query。
5. 明示D5の生100バイトを基準保存。疑似QR取得→通常QR_WRITE→D5＋UNIT3 Query→書込み後の100バイト照合（対象3欄＋非対象欄）→元情報SS復元→D5＋UNIT3 Query→生100バイトの元値一致→QR_CANCEL→D0/D1全Query。
6. DMM HOST・設定照会、MD?を参考電圧として取得。
7. EL32件・OL64件の日時・IDを取得。
8. 通常10設定の同値SP。各SP後は明示D5と**変更対象1項目だけ**をQueryし、D0/D1全Query。
9. ERP00/10/01/11と元値復元。CF禁止・解除と元状態復元。PS_ON_BACKUP=0でBE/BF双方と元状態・設定復元。AC_LINK=0ならOR。各制御後にD0/D1全Queryと指定状態照合。
10. CLEAR_POWER→D0/D1、CLEAR_BATT→D0/D1、CLEAR_ALL→D0/D1。
11. CLEAR_LOGと全EL/OL再取得。
12. D5＋選択14項目の元値一致。TEST_END、最終自己診断・SD・累積ログ欠落増加なし・IDLE確認で1セット完了。次セットがあるときだけ60秒待機。

## INFO Queryの削減

開始・終了時の14項目：

```text
FW_REV UNIT_REV UNIT_LOT UNIT_SERIAL
PS_ON_BACKUP AC_LINK AUTO_CHARGE EVENT_ENABLE
MAX_BACKUP_TIME MIN_BACKUP_TIME RESTART_TIME BATT_LOW_THD BATT_CAP_MAH BATT_CAP_WH
```

| 項目 | V2 | V3 |
|---|---:|---:|
| 正常1セットのATE要求数 | 4,217 | 2,953 |
| D0取得回数／DATA Query数 | 28／1,204 | 28／1,204 |
| D1取得回数／STATUS Query数 | 28／1,036 | 28／1,036 |
| D5取得回数 | 48 | 17 |
| INFO Query数 | 1,248 | 46 |

件数は現在のサンプルと同じ条件（10項目受付範囲内、元PS_ON_BACKUP=1、AC_LINK=0、再送なし）でのHost/Mock確認値。設定・スキップ・回復時には変わる。INFO非対象欄の毎回Queryは省略し、選択14項目は最終に照合する。QRの書込み・復元では生100バイト照合を維持する。全INFO26項目を各制御後に照会するV2網羅性とは異なり、V3は応答継続・回復実績を重視する。

## 記録と停止時の扱い

実行ごとに`docs/Integration_Sequence/V3/runs/run_<日時>/`を新規作成する。

- `ate.jsonl`：全送受信試行、初回/再送、回復確認、送信間隔、遅着受信HEX、エラー。1行ずつflush/fsync。
- `timeouts.jsonl`：TIMEOUT発生とRECOVERED／STOPPEDの結果。集計では`event=TIMEOUT`だけを件数に数え、OUTCOMEを二重計上しない。
- `result.json`：完了数、タイムアウト総数、指令全文別・指令名別件数、個別タイムアウトと回復結果、再送数、受付再配信数、停止指令、未終了試行の可能性、元設定・QR基準値。タイムアウト・セット終了・実行終了時に一時ファイルから置換保存。
- `progress.json`：各指令の送信前・結果受信後を保存。PC再起動時はこれとATE原文を突き合わせる。機器側実行成否をPCだけで推測しない。
- `ram_install.json`／`ram_detach.json`：RAM限定ハーネス装着・解除結果。

回復失敗では残り制御・次セット・盲目的なSS復元・自動リセットを行わず、ポートを閉じてPCログを保全する。通信未成立ならTEST_ENDも追加送信せず、`test_may_be_active`を残す。読戻し不一致等で通信同期が保たれている場合のみ既存RunnerのTEST_END終了処理を行う。SD/治具が応答不能な場合にSDのflush/close完了を保証するものではなく、PC原文と未終了情報を残して停止する。

バッテリ未接続、DMM参考値のみ、校正・FU・D4・寿命設定・初期化・CN・BCの除外を維持。保存済みPico FWと製品FWは変更しない。V3も同じサンプルFW S1.14B／UNIT_SERIAL=000001を照合してQRを書き込む。

## 検証と未解決事項

Host/Mock 46件成功（V3新規17件＋先行29件）。50セット・60秒待機49回、INFO削減、PC/製品timeout回復、再送無応答/拒否/回復確認失敗の停止、遅着HEX記録、実ProtocolのACK_TIMEOUT後D5再実行、二重START/SS防止、RAMソース一括読込みを確認。実機送信は実施していない。

[検証JSON](validation/Validation.json)、[全テストログ](validation/Host_Mock_Tests.log)、[送信なしの既定手順](validation/Dry_Run.json)。

既存INT-SP-ACK-01およびINT-ATE-QUERY-TIMEOUT-20261129はOpenを維持。再送で継続できても原因解明・修正・製品合格とは扱わない。V2の実SD重複記録、PC再起動、SD MOUNT_ERRの原因もこの変更で解消済みとしない。


## PC保存の一時ロック対応 Rev.1

開始時の進捗保存PermissionErrorを受け、PC JSON保存の書込み・置換のみ最大2秒の有界再試行を追加。改善不能なら停止し一時ファイルも保全する。指令送信間隔は最低値なので、PC保存待ちで長くなる場合がある。ATEタイムアウトとPCファイル保存エラーは別管理。Host/Mock48件成功。[検証Rev.1](validation_PC_IO_Rev1/Validation.json)。

開始時に`COM6_RELEASED`を表示したらCOM6は解放済み。実行中はCOM7のみ使用。終了時のRAM解除ではCOM6が必要で、ユーザーの監視接続中なら解除できない場合を記録する。


## 2026-11-29 可視ターミナル実行・Pacing Rev.2

V3の時刻境界競合による負sleepを修正。52件Host/Mock成功。正常1セットを保全し、scripts/start_integration_50_terminal.cmdから残49セットを独立ターミナルで実行する。合計50が目標。同一ジョブ二重起動と終了後の誤再実行を防ぐ。出力先はterminal_target50_20261129/runs/、総計はterminal_result.json。元V3 run1正常＋追加run49正常の集計であり、無中断50連続の証明ではない。[停止と修正](runs/run_20261129_114028_768361/Report_PC_Pacing_Stop.md)、[検証](validation_Pacing_Rev2/Validation.json)。
