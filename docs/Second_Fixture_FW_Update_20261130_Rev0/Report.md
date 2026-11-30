# 2台目治具・旧Pico 最新FW配置結果

## 確認済み

- 対象は旧Pico 2、COM14、固有ID `2d35a1e11ac125e3`。過去の開発個体と一致。1台目のID `69f7d45962cfdfad` にはアクセスしていない。
- 最新リポジトリ版 `f19e6c43eaa4c6610a096a4029e5b6a10e0cb0f7` のsrc35モジュール＋起動main.py＋calibration_limits.py、計37ファイルを配置。追加11／更新11／同一15。
- 全37ファイルのPC側compile、実機側compile、配置前ステージと再起動後のSHA-256一致を確認。レポート作成時にもリポジトリと配置候補37件の同一性を再確認。
- Host/Mock598件成功。正常起動後に `*IDN?=NF55G_PICO_FIXTURE,Rev.0`、通信IDLE、RTC OK、ログdrop0、FW_UPDATE禁止応答を確認。製品へのTransactionは発生させていない。
- 通常アプリの常駐ループを再開し、COM14を解放。配置は短い接続へ分割し、最大連続占有は1.984秒。SD追加確認の占有は0.219秒。
- MicroPython本体は既存v1.28.0を維持し、治具アプリFWだけを更新。旧Python/MPYはPCのbackup/とデバイスの `/_fixture_fw_before_20261130` へ保全。SD原本は消去・フォーマットしていない。

## 2台目の設定と未確認部分

ATE UARTは57600bps／8N1／応答CR、NF55G UARTは38400bps／8E1、REPLログON。最新の標準config.pyを使用。

2台目のDMM HOST・QR HOST接続個体と識別IDは未確認のため、EXTERNAL_INSTRUMENT_ENABLED／QR_HOST_ENABLED／QR_HOST_ARM_ENABLEDは標準のFalse、サンプル専用校正もFalse。1台目の特定HOST識別子や有効化設定を流用していない。2台目HOST接続後、その識別・配線に合わせた有効化と結合確認が必要。

## SDの未完事項

起動後の自己診断は `NG:ATE_UART=OK;NF55_UART=OK;RTC=OK;LOGGER=MOUNT_ERR`。

SD初期化段階CARD_INITで `OSError('CMD0 failed: -1')`。正式なSD_REINITを1回実施してもERR:MOUNT_ERRで、状態は変わらなかった。カードの挿入状態・電源・配線・媒体等のどれが原因かは特定していない。FW配置成功とSD記録機能の動作成功を区別し、2台目治具全体の受入完了とはしない。

実ATEケーブル・実NF55G・DMM／QR HOSTを接続した総合試験は未実施。現在の外部接続ポート一覧ではCOM14だけを確認した。

## 原記録

- [全配置マニフェスト・接続時間](result.json)
- [配置後の起動・識別・設定](runtime_verification.json)
- [SD状態と再認識1回](sd_post_update.json)
- [更新前の個体・ファイル一覧](inventory_before.json)
- [Host/Mock確認](Host_Mock_Verification.json)
- [デバイス操作の原文](operations.jsonl)
- backup/：配置前Python/MPY原文、payload/：配置候補の原文


## DMM HOSTの追加確認

同日の追加依頼により旧HOST BFCF2EDB84B0B37Fを確認。最新通常版25.2のUF2と全対象領域一致のため再書込み不要。全Flash退避・verify後、通常起動を指示しBOOTSEL離脱を確認。親HOST有効化と実配線・DMM受入は未実施。[DMM HOST結果](dmm_host/Report.md)。


## QR HOSTの追加配置

新個体29A3112F4A8B04E3のusb_deviceデモを、1台目と同じ双方向QR FW qr-arm-diag-20261126.1へ更新。全Flash退避とload -v/独立verify/版読戻し、通常再起動とBOOTSEL離脱を確認。親側QR有効化と新個体の実スキャナー結合試験は未実施。[QR HOST配置結果](qr_host/Report.md)。
