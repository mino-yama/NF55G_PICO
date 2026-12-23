# 接続中 Pico 最新FW配置記録

2026-12-07、COM6のPico UID `69f7d45962cfdfad` を対象に、リポジトリHEAD `2113659c5c307e351013b47f5773c8c8a427ce9e` のPicoソースを配置した。ATE送信停止、NF55G切離し、量産試験idleのユーザー確認後に実施。

## 配置・検証

- 配置対象38ファイルをローカルでcompileし、Pico staging領域へ転送後、全38件のSHA-256とMicroPython compileを確認。
- `/src/`、`/main.py`、`/calibration_limits.py` を差替え、再起動後に全38件のSHA-256一致を確認。
- Pico UID `69f7d45962cfdfad`、MicroPython v1.27.0は維持。MicroPython本体、SDファイル、ATE個別設定は置換していない。
- 既存設定を保持：ATE応答CR、REPLログ有効、DMM Host有効（ID `73AD3A60D10514E9`）、QR Host有効・ARM有効、校正診断有効。
- `calibration_limits.py` を承認済み `20261203-Rev0` へ更新。DISCHG_I B上限0.50 A、BATT_CHG B上限0.9 Aを含む。
- Host/Mock全724件成功。
- 再起動後 `*IDN?=NF55G_PICO_FIXTURE,Rev.0`、`COMM_STATUS?=OK:state=IDLE`、`RTC_CHECK?=OK`、`FW_UPDATE=ERR:FU_DISABLED` を確認。NF55G Transactionは0件。
- Picoでcompileエラーがあったためconfigのみ別ステージで修復し、再起動後に全38件の再照合を実施。修復前configはPico内repair backupとPCバックアップに保持。

## 継続課題・制限

- SDは更新前から `MOUNT_ERR`。更新後も `SD_STATUS?=MOUNT_ERR`、`PICO_SELF_CHECK?=NG:...LOGGER=MOUNT_ERR`。原因調査・SD再初期化・SD書込みは今回行っていない。量産ログを要する試験の開始前に解消が必要。
- 実機に `/manufacturing_parameters.py` がなく、リポジトリのファイルはゼロ値の仮設定。誤った製造情報を入れないため今回配置していない。最新FWは設定欠落時にQR書込みをフェイルクローズする。実値を設定するまでQR_WRITEの受入は未完了。
- DMM実測、QRスキャナー読取、製品NF55G通信、校正値書込み・読戻しは未実施。

## 証跡

- [機械可読結果](result.json)
- [再起動後検証](runtime_verification.json)
- [更新前インベントリ・設定](inventory_before.json / settings_before.json)
- `backup/`: Picoから退避した42ファイル
- `payload/`: 配置した38ファイル
- `manifest.json`: 配置対象・SHA-256一覧
- `operations.jsonl`, `repair_operations.jsonl`: Pico操作記録
