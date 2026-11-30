# 2台目QR HOST 最新双方向FW配置

2026-11-30。新QR HOST `29A3112F4A8B04E3`（RP2350 A4、Flash2 MiB）をBOOTSELで識別。配置前はSDK2.2.0のusb_deviceデモ。親Pico・DMM HOST・1台目QR HOSTは書換えていない。

## 配置結果

- 1台目QR HOST `A06FEA01012EC137`と同じ現行の双方向受付対応FW **`qr-arm-diag-20261126.1`** を配置。
- UF2 86,016 byte、SHA-256 `6c3ffd0bd2fc5788c616ff4096df41dc2fb6c6ec7cfcb9a684ddb63d21d5c07c`。既存検証済み候補のmanifestと一致を確認して使用。
- 旧Flash2,097,152 byteを保存し、保存時verifyと独立verifyを確認。SHA-256 `1b90c7066b977f42d163b59d115742dbb56ba618f5e76862f91f2a490733b474`。
- picotool load -v、独立verify、対象IDと版文字列の再読出しすべて成功。
- 対象ID指定の通常再起動は終了0。対象BOOTSEL USBとRP2350ドライブの消失を確認した。

## 版の位置づけと未確認範囲

版名にdiagを含むが、1台目で実スキャナーの通常読取20・旧QR排除10セットおよび製品SS/D5を確認した双方向QR候補と同一のUF2。旧qr-fixed-20261123.1や工場usb_deviceではない。正式採用や全量産条件の受入完了を、この配置だけで意味しない。

今回の新個体では、FWの書込み・照合・通常再起動要求・BOOTSEL離脱までを確認した。実スキャナー認識、親へのQR受付応答、QR_WRITE／製品書込みの実機試験は未実施。元の実機確認は[1台目のQR試験](../../QR_Production_Integration_20261128_Rev0/Result.md)と区別する。

2台目親Pico COM14／2d35a1e11ac125e3の標準設定QR_HOST_ENABLED=False／QR_HOST_ARM_ENABLED=Falseは変更していない。UART配線・共通GND・給電・スキャナー接続を確認後、親側を双方向QR構成へ有効化し結合確認する必要がある。DMM HOST設定・製品通信は行っていない。

## 原記録

- [配置結果とSHA](result.json)
- [候補manifest](candidate_manifest.json)
- [配置前情報](before_info.log)
- [load -v](load_latest.log)
- [独立verify](independent_verify.log)
- [配置後の対象ID・版](after_info.log)
- [通常再起動](normal_reboot.log)
- [BOOTSEL離脱の観測](normal_boot_observation.json)
- before_flash_2MB.bin：元Flash原文
