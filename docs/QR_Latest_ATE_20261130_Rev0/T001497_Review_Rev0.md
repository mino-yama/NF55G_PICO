# 修正後ログT001497の再確認 Rev.0

確認日：2026-11-30。対象：F:/BANK_A/20261130_123915_T001497.csv（読取時7158バイト、最終更新12:40:22）。冒頭から末尾UNIT_SERIAL?まで読取り確認。元CSV・FW・実機は変更していない。

## 結論

ATE ID省略の修正は反映されている。QR_GET? / QR_DATA? / QR_WRITEはERR:QR_IDでなくERR:QR_HOST_ERRORを返した。QR_SCANの受付後、QR HOSTレコード処理でエラー状態に入り、取得・候補照会・SS書込みに進めていない。QR_HOST_ERRORの詳細はCSVに記録されておらず、根本原因は未確定。

## 確認した事実

| ログ時刻 | ATE指令 | 応答・観測 |
|---|---|---|
| 12:39:15 | TEST_START | OK |
| 12:39:15 | ERP_SET_1_0 | ERR:ACK_TIMEOUT、cmd_retry=1、elapsed_ms=127、ambiguous=True |
| 12:39:43 | ERP_SET_0_0 | 初回ERR:ACK_TIMEOUT（408ms）、次の同一ATE指令はOK（312ms、cmd_retry=1） |
| 12:39:58 | CLOCK_SYNC 261110120000 | SC正常24ms |
| 12:39:59 | DATA_REFRESH | D0正常245ms |
| 12:40:00～01 | NF55_DATE? / NF55_TIME? | 20261110 / 120000 |
| 12:40:06 | INFO_REFRESH | D5正常78ms |
| 12:40:07 | QR_SCAN 10000 | OK:QR_PENDING:Q42fdd8ae13e5ae1e-00000001-00000001 |
| 12:40:15 | QR_GET? | ERR:QR_HOST_ERROR |
| 12:40:16 | QR_DATA? | ERR:QR_HOST_ERROR |
| 12:40:17 | QR_WRITE | ERR:QR_HOST_ERROR |
| 12:40:18 | INFO_REFRESH | D5正常78ms |
| 12:40:19～21 | UNIT_REV? / UNIT_LOT? / UNIT_SERIAL? | 0001 / 0001 / 000001 |

このCSVにSSの送信・TRANSACTION・QR WRITEログはない。実装でもQR_WRITEは候補取得条件で拒否され、SSを呼ぶ前に戻る。後段のD5は通信成功だが、QR内容を書けたことの証拠ではない。

製品通信TRANSACTIONは計7件：SEが3件（ACK_TIMEOUT2件、OK1件）、SCが1件OK、D0が1件OK、D5が2件OK。ATEへのQR_HOST_ERRORは3応答だが、同じ保持エラーの照会でありHOST障害3回とは数えない。

ログはUNIT_SERIAL?の応答で終わり、TEST_END/TRIAL_ENDは見当たらない。このファイルの範囲で終了記録を確認できないという意味であり、試験終了操作の未実施やフリーズを断定しない。

## 実装と照合して分かったこと

src/qr_write_session.pyの_recordは、HOSTレコードkind=7/9/10/13をHOST_ERRORにまとめ、取得待ち状態をERRORにする。現在のCSVには当該kind・payload・発生時刻が保存されていないため、以下のどれかは特定不能。

| kind | HOST実装での意味 |
|---|---|
| 7 | USB HID受信要求の受付失敗 |
| 9 | HID report長64バイト超 |
| 10 | HOSTクロックまたはUSB HOST初期化失敗 |
| 13 | QRデコード等のエラー。payloadに詳細コード（長さ、文字、桁、プロファイル、途中5秒timeout、切断等）。 |

12:40:15の最初の照会はQR_SCAN受付から約8秒後で、10秒の取得期限前からHOST_ERRORが観測される。単なるQR_SCANの10秒待ち終了を示すQR_TIMEOUTではない。ただしkind=13にはHOSTデコーダ内部の5秒timeoutも含まれ、timeout由来全般を除外はできない。QR_PENDINGは親側受付であり、HOST ARM受付完了や読取り成功を証明しない。

ERP初回ではTX ticks=9882、RX ACK=9890（+8ms）にもかかわらずTX再送=9994、RX応答=10007、最終ACK_TIMEOUTとなる。その後同一応答が複数回届いている。ACK受信記録と判定の整合は別途調査が必要。製品がACKを一度も送らなかったとは言えず、QR HOSTエラーと同じ原因とも断定しない。

## 次に必要な確認

QR HOSTの生レコードkindとpayloadを取得してHOST_ERRORの内訳を特定する。合わせてQR_SCAN後のARMING→READING遷移、スキャナーのHID report・35文字完成までの入力を確認する。現在のCSVだけでFWや配線・スキャナー設定のどれかを原因と決めず、エラー詳細の診断記録を追加するのが次の切分けとなる。今回の依頼ではログ調査のみを実施し、FW再変更・実機操作はしていない。

別件としてCLOCK_SYNCの指定は2026-11-10 12:00:00で、ログ日付2026-11-30とは異なる。D0読戻しは指定通り。意図した試験値かは未確認で、今回のQRエラー原因とは判断していない。

## 原資料の扱い

対象CSVは最初の読取り時に全行を確認したが、その後Fドライブが一覧から消えて再読取りできなくなった。本報告は確認済みの行と現行ソースの照合結果であり、元CSVの複製ではない。既存ログ・案件資料は上書きしていない。
