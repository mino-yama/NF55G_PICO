# 接続中 DMM HOST 版数確認・通常起動記録

2026-12-05、BOOTSELで接続中のUID `73AD3A60D10514E9`（RP2350 A4、Flash 2 MiB）を確認した。

## 結果

- 現行版は `meter-host-relay-20261125.2`。既知の最新検証済み通常版と一致。
- 候補UF2は101,376 byte、SHA-256 `088e6e2a11b2ea333e9de66af34dfe2558ab5d2c7a9ffbc6368110329d7035e4`。実機Flashへのpicotool verifyが成功したため、再書込みは不要と判断した。
- 全Flash 2,097,152 byteを `before_flash_2MB.bin` へ保存。保存時検証と独立verifyが成功。SHA-256 `ebc2b613b960395c13226aa5d01c16cedee4a0468ab369f8d0798b8c73e2fbbe`。
- 対象UIDへ通常起動を要求し、BOOTSELとして見えなくなったことを確認。
- 再起動後のpicotoolは対象を「RP-series MicroPython device, not in BOOTSEL」と報告した。DMM Host UART READY、親Picoとの通信、DMM応答は確認していない。

## 実施していない操作

DMMへのSCPI指令、測定、NF55G製品通信、親Pico設定変更は実施していない。版数・Flash一致はDMM機能の受入完了を意味しない。

## 証跡

- [機械可読結果](result.json)
- `before_flash_2MB.bin`: 全Flashバックアップ
