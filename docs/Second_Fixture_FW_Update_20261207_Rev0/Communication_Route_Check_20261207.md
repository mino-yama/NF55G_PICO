# Pico／DMM HOST／QR HOST 通信経路確認 2026-12-07

## 対象

- Pico: COM6、UID `69f7d45962cfdfad`、最新Pico FW配置済み
- DMM HOST: UID `73AD3A60D10514E9`、`meter-host-relay-20261125.2`と照合済み
- QR HOST: UID `29A3112F4A8B04E3`、`qr-arm-diag-20261126.1`と照合済み

## 確認結果

- Pico app常駐、通信idle、試験停止、Logger停止、NF55G Transactionなし。
- `*IDN?`応答 `NF55G_PICO_FIXTURE,Rev.0`。
- `COMM_STATUS?=OK:state=IDLE`。
- `RTC_CHECK?=OK`、ATE UART/NF55 UART自己診断OK。
- `FW_UPDATE=ERR:FU_DISABLED`。
- DMM transport生成済み、`EXTERNAL_HOST_CHIPID=73AD3A60D10514E9`、HOST faultなし、busyなし、受信pending 0、transport errorなし。
- QR transport生成済み、ARM有効、受信pending 0、transport errorなし。
- GP12 TX、GP13 RX、GP8 TX、GP9 RXはいずれもレベルHIGH。
- SDは`MOUNT_ERR`で、通信経路確認とは別の未解決項目。

## HOST_INFO確認

- `HOST_INFO? METER`を1回実行したが、約1.2秒以内にHOST_INFO応答を取得できなかった。
- host_infoは未取得、faultはfalse、busyはfalse、NF55G Transactionは0件。
- DMM Hostの実応答・配線・USB CDC経路は未受入。

## QR確認

- QR transportは生成済みだが、スキャンデータの受信pendingは0。
- スキャナー読取、QR_DATA/QR_WRITE、製品NF55GへのSS送信は実施していない。

## 未実施／残課題

- DMMのSCPI `*IDN?`または測定指令は送信していない。
- QRの実スキャナー読取は未実施。
- 製品NF55GのTransactionは送信していない。
- DMM/QR HOSTの配線、給電、共通GND、電圧レベルは実機確認が必要。
- SD MOUNT_ERRと製造パラメータ未設定は量産受入前に解決が必要。
