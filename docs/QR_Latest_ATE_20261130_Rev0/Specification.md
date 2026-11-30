# QRの直前取得情報を使うATE指令 改良仕様 Rev.0

2026-11-30ユーザー指示：ATEは取得IDを付加できないため、ID照合をせず直前の情報で処理する。親Pico2台へ配置する。従来資料のID必須の記述は、以下の省略形式では適用しない。

## 固定指令での実行

```text
TEST_START
QR_SCAN 10000
QR_GET?
QR_DATA?
QR_WRITE
INFO_REFRESH
UNIT_REV?
UNIT_LOT?
UNIT_SERIAL?
TEST_END
```

QR_SCANを受付後、読取り可能になってからスキャナーで対象QRを読む。QR_GET?は読取り完了まで同じ固定文字列で照会する。QR_DATA?で書込み候補を取得・確認し、採用時だけQR_WRITEを送る。応答を待たずに次の指令を重ねない。

| 指令 | 対象・応答 |
|---|---|
| QR_SCAN 10000 | 直前の取得を失効させ、新たに10秒間待つ。従来通りOK:QR_PENDING:<内部ID>またはOK:QR_ARMED:<内部ID>を返すが、ATEは内部IDを無視でき、保存・照合・返送不要。 |
| QR_GET? | 現試行の直前QR_SCANで固定した完成QRを返す。OK:QR_GET:<原文35文字>。ID照合なし。 |
| QR_DATA? | 同じ取得の書込み候補50バイトを100桁HEXで返す。OK:QR_DATA:<100桁HEX>。ID照合なし。この照会に成功すると候補照会済みになる。 |
| QR_WRITE | 直前の候補照会済みQRをSSで書く。OK:QR_WRITE。ID照合なし。実書込み完了後は消費し、再使用しない。 |
| QR_CANCEL | 現在の情報を失効。OK。 |

既存のID付きQR_GET?／QR_DATA?／QR_WRITEも互換用に維持する。IDを明示した旧形式は従来のID照合と応答形式を保つ。新しい省略形式はID照合を通らず、現在の取得を直接選ぶ。QR_SCANの応答を解析してIDを抜き出す処理は不要。

## 状態・失効条件

- ERR:QR_ARMING：HOST受付応答待ち。ERR:QR_READING：受付後のQR入力待ち。いずれも読取り完了ではない。
- 現試行で最後に開始したQR_SCANの最初の完全1件を固定。無断で届いた次のQRで、確認済み候補を置き換えない。次のQRを使う場合は改めてQR_SCAN。
- QR_DATA?成功前の書込みはERR:QR_NOT_REVIEWED。QR_GET?だけでは書込みを許可しない。
- QR_CANCEL、新しいQR_SCAN、TEST_START、TEST_END、Pico再起動で以前の情報は再利用しない。現試行で未取得ならERR:QR_IDLE、試行外の省略指令はERR:QR_NO_TRIAL。
- 取得待ちの期限切れ、HOST再起動・切断・不正受信等は現行のエラーを返して書込みを拒否する。例：ERR:QR_TIMEOUT。
- SS実行結果を得たら成功・明示拒否・成否不明とも消費する。繰返しQR_WRITEはERR:QR_CONSUMED。成否不明なら自動再書込みせず明示D5で実値を確認する。
- BUSYや製品未接続など送信前拒否では候補を保持する。

ATEへのID要求だけを省略する。親―QR HOST内部の受付識別・遅着排除と、ログのacquisition_idは維持する。これらのIDをATEが扱う必要はない。

QR入力から製品PASS/FAILをPicoは判定しない。対象3欄（UNIT_REV/LOT/SERIAL）以外を変更しないSS指定、DATA/INFO Cache失効、FU禁止、明示D5読戻しを維持する。QR HOST UF2とDMM HOST UF2の変更は不要。

## 変更・検証対象

- src/command_parser.py：3指令のID省略を受理。
- src/qr_write_session.py：省略時はID照合なしで現在の取得を使い、状態・照会済み条件を維持。
- src/main.py：省略形式の応答から取得IDを外し、ログでは内部IDを保存。
- tests/test_qr_latest_ate.py：実ATE UARTサーバーを通す新規11件。IDなしSS/D5、更新・失効、未照会拒否、書込み消費、成否不明、内部HOST旧受付排除、既存ID互換を確認。

実機反映先は1台目69f7d45962cfdfadと2台目2d35a1e11ac125e3。各実機のconfig.pyとSD原本を維持し、1台ずつ識別して配置する。試験・通信・記録が稼働中なら書換えず停止する。
