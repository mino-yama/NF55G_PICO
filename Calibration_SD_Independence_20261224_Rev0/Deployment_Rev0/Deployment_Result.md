# 親Pico配置結果 Rev0 / 2026-12-24

ユーザー指示により親Pico COM14、UID 2d35a1e11ac125e3へ/src/calibration_write.pyの1ファイルを配置した。

実機の試験なし・ログ記録なし・通信idleを確認。変更前Python関連53件をbackup/へ退避し、対象ファイルが今回の修正前正規ソースとバイト一致することを確認した。payload/には対象1ファイルのみを保存。Stage転送後にSHA-256一致と実MicroPython compile成功を確認して切替え。実機の旧対象は/src/_cal_sd_before_20261224.txtとしても保持している（通常import対象外）。

配置直後は全53件のSHA-256が期待値と一致し、対象ファイルのPCへの読戻しバイト一致も確認。その他52件・実機config・calibration_limitsは配置前と同一。

machine.reset()でUSBが切断され、mpremoteはSerialExceptionを返した。初回スクリプトはそこで終了したため、再接続して確認を完了した。再起動後の実アプリ存在・校正機能有効・全53件SHA-256一致を確認。test_running=false、active=false、busy=false、recovery=false、SD=OK。通常アプリapp.run()を再開し、直後のTracebackなし、COM14を解放した。

今回NF55GへのAD／AR等の製品コマンドは送信していない。USB HOST・DMM・ATEは変更していない。SDなし試験・実製品校正・ATE実線Timingは未実施で、docs/Open_Issues.mdのCAL-SD-20261224実機チェックリストへ未完了のまま保存した。既存IssueはCloseしていない。

証跡: Initial_State.json / Manifest.json / Applied.json / readback_calibration_write.py.txt / Post_Boot_Hashes.json / Verification.json / Completed.json / operations.jsonl / resume_output.bin / backup/ / payload/。
