# もう1セットへの反映引継ぎ（2026-12-01）Rev.0

ユーザー指示：本日の変更をcommit/pushし、もう1セットのマイコンへの反映は明日実施する。現時点では追加書込みをしない。

## 今日の状態

- 親2d35a1e11ac125e3（COM14）にはQR ID省略版とDMM起動待ち対策を反映済み。個体configのDMM有効設定True、HOST ID BFCF2EDB84B0B37F。全体OFF/ON3回で、最終READY/7355識別/F01成功。
- 親69f7d45962cfdfad（従来COM6）には本日12:36にQR ID省略版を反映済み。DMM起動待ち対策の反映はまだ未確認・未実施。
- DMM HOSTのFWは今回の起動待ち対策で変更していない（meter-host-relay-20261125.2）。QR HOSTのFWも今回の変更対象ではない。
- DMM初回H/USB起動待ちの修正は親src/external_instrument_link.py。新規11件を含む全620試験成功。

## 明日の対象確認

USBポート番号だけで対象を決めず、machine.unique_idを確認する。従来のもう1台は69f7d45962cfdfad。交換されていれば実個体を再識別する。

親config.pyと接続HOST実IDを読み取り照合する。1台目の既知DMM HOSTは73AD3A60D10514E9、もう1台はBFCF2EDB84B0B37F。配置時点の実配線を優先し、過去の名称だけで決めない。

**他方のconfig.pyや標準config.pyを一括で上書きしない。** DMM有効設定、HOST ID、QR/ARM、校正許可など各個体設定を保持。標準リポジトリconfigはDMM無効を既定としており、そのまま個体へ上書きすると中継を無効に戻してしまう。

## 配置と確認

1. ATE/REPLを停止し、試験・ログが終了した待機状態を確認する。
2. 実機src/external_instrument_link.pyとconfig.pyを新しい個体別フォルダへ退避。
3. 起動待ち対策のソースをcompile・SHA-256で確認し、親のadapter1ファイルだけ配置。QR対応済み3ファイルの状態も照合し、古ければ現物差分を確認して個別反映する。
4. 親再起動後12秒間は保守REPLへ接続せず、起動完了を待って実機SHAとconfig不変を確認する。
5. 親だけの再起動後はHOSTに以前の親sessionが残ることがある。量産確認の前に親・HOST・DMMを通常の全体OFF/ONとし、BOOTSELを押さない。片側再起動を自動FAULT解除と扱わない。
6. COM7相当のATE経路から次を順に送る。各応答を完了してから次へ進む。

```text
*IDN?
EXT_QUERY 10000 *IDN?
HOST_INFO? METER
EXT_QUERY 2500 F?
```

初回10秒待ちが完了するまでPC/ATE側も受信を待てるようにする。HOST READY、実DMM識別、F01を確認し、全体電源OFF/ONを繰り返して原文・nonce・初回要求結果を保存する。

## 実行用資材

同フォルダDMM_Startup_RootCause_20261130_Rev0にsource_manifest.json、配置スクリプトdeploy_dmm_startup_fix.py、原記録、Specification.mdを保存している。配置スクリプトは既知ID2台の--uid/--portを受け、旧SHA不一致・試験中・DMM中継未生成なら停止する。停止条件を無視して強制配置しない。

変更前adapter SHA-256：1c04ac33ac9151e5878ea483533e16e88448eac20ecf54f840f50f594654cb21。

対策版adapter SHA-256：1582463c991ccddc2a3aef4ac19c0c30f7b33f294325b7d55793499a0ace1b09。

親2d35a1e11ac125e3の個体config SHA：c6dbca1d8ed97813afd2159e631b815df1739fec25f11f26ba647fc55599a035。他の親のconfigにこのハッシュを要求しない。

## 残件

QRの「.」と「・」の違いは入力QRの誤りだったとのユーザー申告を記録済み。正しいQRでの読取・候補・製品書込みは必要な実機手順で確認する。ERPの応答待ち超過は別課題。既存の曖昧FAULT保持やHOST自身FAULTの安全条件は解除していない。

[本日の電源投入試験](DMM_Startup_RootCause_20261130_Rev0/Cold_Power_Acceptance_Rev1.md)
