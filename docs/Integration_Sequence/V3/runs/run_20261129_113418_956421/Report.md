# V3初回セット：DMM復旧要求で停止

開始2026-11-29 11:34:20、停止11:35:03（日本時刻）。目標50、正常完了0セット。タイムアウト0、ATE再送0。

開始時RAM装着正常、COM6を解放してATE COM7で実行。D0/D1・SC・D2/D3・D5取得とQuery、疑似QRから通常QR_WRITE、変更対象・非対象の100バイト確認、元情報SS復元とD5生100バイト一致を実施。restore_verified=True。

HOST_INFO? METERはREADY。続くEXT_QUERY 2500 F?でERR:EXT_RECOVERY_REQUIRED:AMBIGUOUS=0が172msで返った。無応答・timeoutではなく確定拒否のため、指定どおり後続試験を停止。DMM参考値取得、以降のERP/CF/BE/BF等の一連試験には未到達で、正常1セットには数えない。PC進捗保存エラーは今回記録なし。

終了時のRAM解除はCOM6にアクセスできずfailed to access COM6。ユーザーがREPL監視する前提のため、その接続を強制解除したりリセットしたりしていない。RAMハーネス解除未完了。

停止後COM7の新しい識別・通信IDLEを確認し、TEST_ENDを明示。自己診断ATE/NF55/RTC/LOGGER/TEST_LOGGER/TEST_LOG_DROP全てOK、SD OK、累積drop0。試験は終了、ポートCOM7解放。後続の製品制御・SS・HOST/Picoリセットは送信していない。

DMM経路の復旧要求が残った原因は未確認。HOST READYだけでDMM通信受付可能とは判断しない。COM6監視を切り替えてからRAM解除と経路状態確認が必要。

元result.jsonは停止時点のtest_may_be_active=Trueを含めて変更せず保全し、別の[終了確認](post_stop_closure.json)で試験終了成功を記録する。

[ATE原文](ate.jsonl)、[実行結果](result.json)、[RAM解除失敗](ram_detach.json)。


## 監視切断後の短時間解除・状態確認

ユーザーのCOM6切断後、COM6占有0.157秒でRAM試験設定を解除し、常駐アプリ再開・ポート解放。親external_fault=True、busy=False、SD OK、drop0、QR元情報復元済みを確認。親/HOSTのリセット・fault手動解除・試験再開は行っていない。

続いてCOM7のみで現在のHOST_INFO? METERを照会し、HOSTもFAULTと確認。保存された過去状態だけではなく、現在の管理応答もFAULT。異常を発生させた原因は未確認。

次の復旧候補はHOST_RESET METERによるHOST1回再起動と、親Pico1回再起動、その後の識別・HOST情報・DMM F?確認。試験中の自動リセットをしない方針に従い、再起動の実施確認待ち。COM6の実占有は数秒以内を目安にし、再認識待ちはポートを保持せず待つ。

[短時間COM6解除記録](short_com6_cleanup_20261129/short_com6_cleanup.json)、[現在のHOST状態](short_com6_cleanup_20261129/current_meter_host.json)。
