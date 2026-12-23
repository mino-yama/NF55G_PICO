# 2台目 QR HOST 版数確認・通常起動記録

2026-12-05、対象UID `29A3112F4A8B04E3`（RP2350 A4、Flash 2 MiB）をBOOTSELで識別した。

## 結果

- 起動中の版は検証済み候補 `qr-arm-diag-20261126.1` と一致。
- 候補UF2は86,016 byte、SHA-256 `6c3ffd0bd2fc5788c616ff4096df41dc2fb6c6ec7cfcb9a684ddb63d21d5c07c`。
- UF2と実機Flashのpicotool verifyが成功したため、再書込みは不要と判断。今回のFlash書込みは行っていない。
- 全Flash 2,097,152 byteを `before_flash_2MB.bin` に保存。保存時検証・独立verifyとも成功。SHA-256 `5e12b27fcdd9d3cc9c4569a19db553d52f76d3c3a47c12e70888b48ecb0073d9`。
- 対象UIDを指定して通常起動を要求し、その後BOOTSELデバイスとして見えなくなったことを確認。

## 未確認

通常起動後のスキャナー読取、親PicoへのQR受付、QR_WRITE、およびNF55Gとの製品結合試験は未実施。FW版数一致と実機受入は区別する。

DMM HOSTおよびPicoには操作していない。

## 証跡

- [機械可読結果](result.json)
- `before_flash_2MB.bin`: 全Flashバックアップ
