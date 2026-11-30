# 2台目治具用DMM HOST 最新FW確認

2026-11-30。旧DMM HOST `BFCF2EDB84B0B37F`（RP2350 A4、Flash2 MiB）をBOOTSELで識別。1台目の交換HOST `73AD3A60D10514E9` や親Picoは書換え対象にしていない。

## 結果

- 最新の検証済み**通常版** `meter-host-relay-20261125.2` と実機Flashが全対象領域で一致。独立したpicotool verifyを2回実行して成功。版文字列だけの一致確認ではない。
- UF2は101,376 byte、SHA-256 `088e6e2a11b2ea333e9de66af34dfe2558ab5d2c7a9ffbc6368110329d7035e4`。過去に正常受入した同一UF2のマニフェストを使用。一時的なUART診断版や電圧試験版は配置していない。
- 実機は既に同じ最新UF2だったため、Flash再書込みは実施していない。最新化のための変更は不要と確認した。
- 全Flash2,097,152 byteを保存し、保存時verifyと独立verifyを実施。バックアップSHA-256 `3cb2420fdce835ed4cb3c41bf264a6dbd95e4ca687d7cbd59751951800d5d4a6`。
- 対象IDを指定して通常アプリ再起動を指示、picotool終了0。対象BOOTSEL USBとRP2350ドライブの消失を確認した。

## 確認の限界・2台目との接続

通常再起動の要求とBOOTSEL離脱までの確認であり、HOSTのUART管理応答やDMM実コマンドの成功を今回確認したものではない。対象の親PicoはCOM14／`2d35a1e11ac125e3`。最新標準configのEXTERNAL_HOST_CHIPIDはこのHOST IDと一致するが、EXTERNAL_INSTRUMENT_ENABLED=Falseを維持している。

2台目の親Pico―HOSTのUART配線・共通GND・給電・DMM接続を確認してから、親側のHOST有効化と管理INFO・DMM識別応答を検証する。親の設定変更、DMMのレンジ設定・測定、製品NF55Gへの通信は実施していない。SD未認識の課題も別途残っている。

## 原記録

- [結果・UF2とバックアップSHA](result.json)
- [通常版マニフェスト](candidate_manifest.json)
- [配置前の実機情報](before_info.log)
- [初回UF2照合](candidate_initial_verify.log)
- [独立UF2再照合](candidate_final_verify.log)
- [通常再起動](normal_reboot.log)
- [BOOTSEL離脱の観測](normal_boot_observation.json)
- before_flash_2MB.bin：全Flash退避原文
