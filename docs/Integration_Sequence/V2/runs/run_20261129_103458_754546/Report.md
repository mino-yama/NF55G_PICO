# NF55G 統合試験 V2 追加5セットの異常停止

## 結果

正常完了は前半15＋追加2＝**通算17セット**。追加3セット目のATE `RETRY_COUNT?` が12.031秒無応答となり、指定のタイムアウト停止条件で終了した。20セットは未達で、残り3セットは実行していない。試験プロセスは終了済み。

- 前半run: `run_20261128_235552_837263`、正常T001415～T001429。T001430はPC再起動による未完了試行なので含めない。
- 追加run: `run_20261129_103458_754546`、開始 2026-11-29T10:35:00.070676+09:00、停止 2026-11-29T10:52:45.600767+09:00。正常T001433～T001434、異常停止T001435。
- 全ATE指令（Query含む）送信開始間隔0.1秒以上、セット間10秒。正常17セットの実測最小 109.000ms、違反0件。
- 正常17セットのATE記録71689件、エラー応答0件。RETRY_COUNT照会2703件中、非ゼロ0件。異常停止試行はこれらに含めず下記に分離。
- D0・D1・D5は各制御後も全Queryを実施。DATA43／STATUS37／INFO26。正常1セットあたりD0は28回・DATA Query1204件、D1は28回・STATUS Query1036件、D5は48回・INFO Query1248件。
- SC（CLOCK_SYNC）、D2・D3、自己診断、全EL/OL、各種制御・パラメータ同値書込み・クリア・TEST_ENDを実施。D2・D3専用Queryは現行未定義。
- 正常17セットで疑似QRから実QR_WRITE、D5で書込み対象・非対象を確認し、元UNIT情報へSS復元・生100バイト照合を実施。
- バッテリ未接続、CN／BC・校正等は除外。DMMは参考電圧のみ。追加正常2セットの参考値は39.1892／39.1903mV。

## 今回の無応答と停止後確認

10:52:33.452に `IT_QR_RESTORE` を送信し94msでOKを受信。10:52:33.563に `RETRY_COUNT?` を送信したが、PC受信バイト0のまま12.031秒でタイムアウト。PCは指令を自動再送せず、TEST_ENDも即時には送らなかった。疑似QRのRAM経路はfinallyで解除した。

後刻の治具RAM読取りでは通信IDLE、直前の製品SSはok=True／ambiguous=False、SD OK、Queue0、累積drop9。新しいATE識別照会で再同期を確認後、INFO_REFRESH（D5）と全26項目を読み、QR変更前の全項目との一致を確認した。UNIT_REV=0001、UNIT_LOT=0001、UNIT_SERIAL=000001。追加のSSや製品制御は送っていない。

その後TEST_ENDを明示して未終了ログを閉じた。自己診断・TEST_LOGGER・TEST_LOG_DROPは全てOK、SD OK、通信IDLE。試験は再開していない。

停止試行SDには、タイムアウトしたRETRY_COUNT?に対する `OK:cmd=0,rsp=0` の論理結果が、停止後の新しい識別照会より前に記録されていた。SDのATE/TX/RESULTは実際のUART送信完了を意味しないため、物理送信・PC受信の成立までは断定しない。停止後の診断照会を含むRETRY_COUNT応答列は `['OK:cmd=0,rsp=0', 'OK:cmd=0,rsp=0']`。

また、停止試行のBATT_LOW_THD?=50がSDに同一14欄のRESULT行として2行連続で存在し、PC記録は1件だった。元の厳密な接頭一致照合はこの差分で停止しており、そのmanifestも変更せず保全した。重複1行を差分として明示的に数えるとPCの正常330応答は順序・値が一致し、その後に無応答Queryの論理結果1件と停止後確認の32応答が続く。重複の発生経路と今回の受信タイムアウトとの因果関係は未確定。原文の行は削除・修正していない。

今回PCが待っていたのは治具のローカルQuery応答で、製品コマンドに対するACK_TIMEOUTではない。製品／治具／ATE伝送／PC側の物理原因の特定は未完了。以前の `INT-SP-ACK-01` とは区別して調査する。

## PC再起動・SD復旧履歴

元PCログ最終正常JSONは02:05:55.763453、PC起動時刻02:06:30。元Pythonプロセスと終了結果はなく、PC再起動で中断したと判断した。再起動理由は未確認。元ログ末尾NULを変更せず、正常JSONを別ファイルへ抽出した。20セット無中断連続の実績ではない。

追加初回attempt `run_20261129_103038_514176` は開始直後のLOGGER=MOUNT_ERRで停止し、SC・D0・D5・QR_WRITE等の製品指令は未送信。終了後、SD_REINITと製品指令なしのログ開閉検証で正常を確認した。累積dropは復旧検証時9件で、今回の追加試験中・停止後確認に増加なし。過去値を0へ書換えていない。MOUNT_ERRの原因と累積9件の由来の全容は未確認。

## SD原文照合

20ファイルを回収し、実SDとのSHA-256一致を確認。正常17セットはSDとPCのATE応答順序・値が全件一致。PC再起動試行は残存PC応答の接頭一致、今回の停止試行は上記重複差分を明示した別照合とした。回収後もATE識別・IDLE・自己診断・SD OK・累積drop不変・HOST READY・DMM F01を確認し、ポートを解放した。

## 正常17セットの指令実績

| 指令 | 回数 |
|---|---:|
| `CLOCK_SYNC` | 17 |
| `DATA_REFRESH` | 476 |
| `STATUS_REFRESH` | 476 |
| `D2_REFRESH` | 17 |
| `D3_REFRESH` | 17 |
| `INFO_REFRESH` | 816 |
| `QR_WRITE` | 17 |
| `IT_QR_RESTORE` | 17 |
| `IT_QR_VERIFY` | 17 |
| `BACKUP_COUNT?` | 476 |
| `BACKUP_ENABLE` | 17 |
| `BACKUP_OFF` | 17 |
| `BACKUP_READY?` | 476 |
| `CHARGE_OFF` | 17 |
| `CHARGE_OFF_CLEAR` | 17 |
| `CHARGE_OFF_STATUS?` | 476 |
| `CLEAR_ALL` | 17 |
| `CLEAR_BATT` | 17 |
| `CLEAR_LOG` | 17 |
| `CLEAR_POWER` | 17 |
| `ERP_SET_0_0` | 17 |
| `ERP_SET_0_1` | 17 |
| `ERP_SET_1_0` | 34 |
| `ERP_SET_1_1` | 17 |
| `OUTPUT_RESTART` | 17 |
| `PARAM_AC_LINK_0` | 17 |
| `PARAM_AUTO_CHARGE_2` | 17 |
| `PARAM_BATT_CAP_MAH_4900` | 17 |
| `PARAM_BATT_CAP_WH_36` | 17 |
| `PARAM_BATT_LOW_THD_50` | 17 |
| `PARAM_EVENT_ENABLE_0` | 17 |
| `PARAM_MAX_BACKUP_TIME_0` | 17 |
| `PARAM_MIN_BACKUP_TIME_15` | 17 |
| `PARAM_PS_ON_BACKUP_0` | 17 |
| `PARAM_PS_ON_BACKUP_1` | 34 |
| `PARAM_RESTART_TIME_15` | 17 |

## 試験の限界・未解決事項

製品PASS/FAILは判定していない。実負荷・実バッテリ・充放電電流・バーストの電気的動作・寿命・実QRスキャナー入力は未評価。前回の `INT-SP-ACK-01` は未解決のままで、本試験を理由にCloseしない。

## 記録

- [前半とPC再起動](../run_20261128_235552_837263/pc_restart_recovery_20261129/Report.md)
- [追加試験結果](result.json)
- [追加試験ATE原文](ate.jsonl)
- [停止後RAM状態](timeout_recovery_20261129/parent_snapshot.json)
- [復元読戻し・ログ終了](timeout_recovery_20261129/closure.json)
- [SD回収と重複差分Manifest](cumulative_sd_export_20261129_105419/audit_manifest_Rev1.json)
- [元の厳密照合停止記録](cumulative_sd_export_20261129_105419/manifest.json)
- [回収後確認](cumulative_sd_export_20261129_105419/postcheck.json)
- [追加初回SD異常](../run_20261129_103038_514176/result.json)
- [SD復旧検証](../run_20261129_103038_514176/sd_recovery_20261129/sd_recovery_close_verification.json)
