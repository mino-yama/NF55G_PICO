# QR HOST FW Update 2026-12-26 Rev0

## 対象・結果

- 対象: UID `29A3112F4A8B04E3`, RP2350 A4, Flash 2 MiB
- 更新前: `qr-arm-diag-20261126.1`
- 更新後: `qr-arm-revnorm-detail-20261201.1`
- 使用UF2: `docs/QR_HOST_ERROR_20261201_Rev0/REV_Normalization_Candidate_Rev0/usb_submcu_host_probe.uf2`
- UF2 SHA-256: `1f075cf6c19da5e320bb492409a7fc8fb6adb97b48ba1845b5060f4b09dd6368`
- 候補記録の主要7ソースと現行正規ソースのSHA-256照合: 7/7一致

## 実施・検証

- 更新前の全Flash 2,097,152 byteを `before_flash_2MB.bin` に保存。picotool保存時verify成功。
- Flashバックアップ SHA-256: `5e12b27fcdd9d3cc9c4569a19db553d52f76d3c3a47c12e70888b48ecb0073d9`
- `picotool load -v`: 成功。
- 独立した `picotool verify`: 成功。
- 書込み後 `picotool info -a`: 同じUIDを確認し、FW版 `qr-arm-revnorm-detail-20261201.1` を読戻し確認。
- `picotool reboot`: 通常起動要求を実行。
- 再起動後の `picotool info -a` ではQR HOSTはBOOTSELとして見えず、親PicoのMicroPythonデバイスのみを確認。これだけではQR HOSTの通常動作や読取り成功を証明しない。

## 未確認・制約

- スキャナーによる実QR読取り、親Picoへの受付、`QR_WRITE`、NF55Gとの製品結合は未実施。
- 今回はQR HOSTのみ更新。親Pico、DMM HOST、NF55Gへの書込み・製品コマンド送信は行っていない。
- 最新候補のCMake ARMビルドを今回再実行していない。候補パッケージ記録はRP2350ビルド成功を示し、直近の別経路のCMake ABI検出はタイムアウト記録があるため、実機書込み後のFW/Flash一致を更新確認の根拠とした。
- 量産受入判定は行っていない。
