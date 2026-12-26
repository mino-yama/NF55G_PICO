# 2台目 最新FW配置結果 / 2026-12-24 Rev0

対象: 親Pico COM6、UID 69f7d45962cfdfad。最新正規ソースcommit 982ab7b。MicroPython本体の更新は行わずアプリFWを更新。

試験なし・記録なし・通信idleを確認し、変更前42ファイルをbackup/へ退避、SHA-256を照合した。最新src/*.py、firmware/main.py、calibration_limits.pyと比較し、実機個体configを維持した場合の差分は/src/calibration_write.pyの1件だけだった。他のアプリ本体と校正範囲は最新正規ソースと一致。DISCHG_I B上限0.50 Aを維持。

個体configは既存バイトを維持。DMM HOST ID=73AD3A60D10514E9、外部測定・QR・校正有効、ATE終端CRを保持。配置候補38件をpayload/へ保存し、このpayload優先で関連Host/Mock175件すべて成功（payload_host_mock_tests.log）。競合コピー・過去証跡はpayloadに含めていない。

実機Stage転送後にSHA一致とMicroPython compileを確認し、対象1件を切替え。旧対象は/src/_cal_sd_before_20261224_2.txtにも退避。配置直後42件の期待SHA一致、対象の読戻しバイト一致を確認した。

machine.reset後、3秒での初回確認時はactive_appなしでassertion失敗。続くresume要求もNoneType例外となった。main.pyを明示実行するとアプリが起動し、その後全42件の期待SHA一致、校正機能有効、test_running=false、active=false、busy=false、recovery=falseを確認。通常app.run()を再開しTracebackなし、COM6解放済み。初回未起動の原因は未確定で、次回電源投入時の自動起動を未確認課題として残す。

最終SD状態はMOUNT_ERR。SD未挿入かカード／配線等の異常かは未確定。SD復旧・SDなし実製品校正・ATE実線Timingは未検証。製品AD／AR等のNF55Gコマンドは送信していない。USB HOST、DMM、ATEは変更していない。

証跡: Initial_State.json、Manifest.json、Applied.json、Verification.json、Completed.json、Post_Boot_Hashes.json、operations.jsonl、backup/、payload/、readback_calibration_write.py.txt、Explicit_Main_Startup.bin。
