# 親PICO FW・DMM／QR接続確認 2026-12-26 Rev0

対象は現在PCに接続されているCOM6、UID 69f7d45962cfdfad。

## 確認できた事実

- 親PICOのmain.py、calibration_limits.py、src内Python（個体config.pyを除く）計37ファイルのSHA-256が現在の正規ソースと一致。SD異常時の校正実行条件をtest_runningで判定する2026-12-24修正も配置済み。個体configは変更していない。
- 初期状態はtest_running=false、active=false、busy=false、QR IDLE、校正有効。SD状態はMOUNT_ERR。
- 関連Host/Mockテスト86件成功。実行: `python -m unittest tests.test_calibration_sd_independence tests.test_calibration_write tests.test_logger_sd tests.test_nf55_protocol tests.test_runtime_integration -q`（7.510秒、OK）。今回の端末出力で確認し、独立したテストログファイルは作成していない。
- DMM HOST INFO応答98ms。ID=73AD3A60D10514E9（設定と一致）、FW=meter-host-relay-20261125.2、nonce=6D1EEF59342F3925、状態NOT_READY。親↔DMM HOSTの管理通信は成立。
- DMM識別を`EXT_QUERY 10000 *IDN?`相当の既存link APIで1回要求したが、10001msで`ERR:EXT_LINK_NOT_READY:AMBIGUOUS=0`。DMM本体の識別応答は得られず、DMMへのQ未送信扱い。
- QRはRAM上の一時QRWriteSessionから既設transportを使いARM要求を実施。初回はUARTエラーでARM送信前に終了。再確認では初期UARTエラーなし、受信破棄0バイト、25msで同一受付IDのACKを受信しREADINGへ遷移（seq=467、arm_discarded=0）。親↔QR HOSTの双方向通信は成立。
- 一時QRセッションは終了し、親側sequenceは重複回避のため進めた。最終test_running=false、busy=false。両セッションのfinallyで通常app.run()を再開しCOM6を閉じた。再開直後の受信出力にTracebackなし。

実機Flash／ファイルへの書込み、FW更新、HOST reset、NF55G製品コマンド、校正書込みは行っていない。PCに確認スクリプトと証跡のみ新規保存した。

## 未確認事項・推測の扱い

- SD無し対応は実装・配置・Host/Mock試験で確認済み。SD未挿入状態での実製品AD／AR、ATE実線Timingは今回未実施。MOUNT_ERRだけではSD未挿入か別の異常かを断定しない。CAL-SD-20261224はCloseしない。
- DMM本体との通信準備は未完了。電源、USBケーブル、挿入先、USB認識等のどれが原因かは未確定。物理接続・給電の確認後にINFOとIDNの再確認が必要。
- QR ACKはHOST管理通信の成立を示す。実ラベル読取り、QRスキャナUSBの正常性、HOSTの現在FW版はこのACKだけでは確定しない。
- 初回QR UARTエラーの原因は未確定。長時間REPL停止中の受信蓄積等を今回の単一原因と断定しない。
- 保存ファイルのハッシュ一致は実行中モジュール全体のメモリ一致検証ではない。最新修正の配置・再起動履歴はSecond_Pico_Deployment_Rev0/Result.mdを参照。

## 証跡

Initial_State.json、Firmware_Hashes.json、operations.jsonl、QR_Retry.json、Resume_Output.bin、Resume_Retry.bin。check.pyはQR初回エラーで終了しておりResult.jsonは生成されていない。後続qr_retry.pyで再確認を完了した。
