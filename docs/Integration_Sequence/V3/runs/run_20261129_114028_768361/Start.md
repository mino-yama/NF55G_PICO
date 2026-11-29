# V3復旧後の50セット試験 開始記録

2026-11-29 11:40:28に新規run作成。ユーザーの「再開」承認によりHOST_RESET METERを1回実行し、管理応答で新boot nonceとREADYを確認。親Picoもmachine.resetを1回実行、COM6実占有0.094秒で解放した。再起動待ちはCOM6を保持せず実施。

再起動後のATE識別・IDLE・自己診断・SD OK/drop0、HOST READY、実DMMの識別ADC Corp.,7355,246410099,A02とF01を確認。故障フラグの手動書換えやFW変更は行っていない。

実行条件：全ATE送信開始間隔0.1秒以上、セット間60秒、目標50正常セット、timeout計数と同一指令1回再送。過去の正常/未完了セットは今回50へ加算しない。

RAM設定後COM6_RELEASEDを確認し、ユーザーへCOM6監視開始を通知。1セット目600指令時点でtimeout0を確認。DMM設定照会・参考値取得とQR書込み・元情報復元を通過。これは開始・途中確認記録であり、50セット完了の証明ではない。

現時点の正本は[実行結果](result.json)、[全試行](ate.jsonl)、[タイムアウト履歴](timeouts.jsonl)。[復旧の原記録](../../Recovery_20261129_114000/recovery_once_20261129_114000.json)。

実行中のCOM6はユーザー監視用。終了時のRAM解除はCOM6接続切替えが必要な場合があり、解除失敗は別記録に残す。既存INT-SP-ACK-01／INT-ATE-QUERY-TIMEOUT-20261129／INT-DMM-RECOVERY-20261129は原因未確定のためCloseしない。
