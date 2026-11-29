# 統合動作テスト V2：全ATE指令0.1秒、20セット、セット間10秒

## 今回の指定と実行入口

ユーザーの最終指示：全ATE指令（Queryを含む）の送信間隔0.1秒、20セット、正常完了セット間10秒。先行指定の0.5秒・10セット・60秒は今回使用しない。

```text
.venv/Scripts/python.exe scripts/run_integration_sequence_v2.py --execute --count 20 --command-interval-seconds 0.1 --interval-seconds 10
```

送信間隔はATEの送信開始から次の送信開始まで最低0.1秒。直前応答の完了も必ず待つ。応答が0.1秒以上かかった場合は受信完了後に次を送る。NF55G側のACK／NAK／規定再送の内部タイミングは変更しない。各要求のsent_at／send_gap_msをPCログへ記録する。

## 1セット

1. TEST_START、PICO_SELF_CHECK?、SD_STATUS?、LOG_DROP_COUNT?。
2. CLOCK_SYNCでSCを送信し、RTC_DATE?／TIME?／DATETIME?／RTC_CHECK?とSD_USAGE?を確認。
3. 必須共通読出し：D0全43 Query → D1全37 Query → D5全26 Query。元INFOと制御状態を保存。
4. PS_ON=1確認、D2／D3、必須共通読出し。未定義のD2/D3専用Queryは作らない。
5. RAM疑似QRの基準D5を取得 → QR_SCAN → QR_GET? → QR_DATA? → 通常QR_WRITEでSS → D5全Query照合 → 元UNIT3欄を明示SS復元 → D5全Queryと生100バイトの完全一致 → QR_CANCEL → 必須共通読出し。
6. DMM HOSTと設定を照会、MD?参考電圧を取得。値の大小や約40mVとの一致を合否に使わない。設定は変更しない。
7. 全EL32件・OL64件の日時・IDを取得。
8. 通常10項目の同値SP。各SP後に全D5照合と必須共通読出し。
9. ERP 00／10／01／11と元値復元、CF禁止・解除と元状態復元、PS_ON_BACKUP=0でBE/BFと元状態・設定復元、AC_LINK=0ならOR待ち設定。各操作後に必須共通読出しと指定状態の照合。
10. CLEAR_POWER、CLEAR_BATT、CLEAR_ALLを送り、それぞれ必須共通読出し。
11. CLEAR_LOGと全EL/OL再読出し。
12. 最終D5全26項目を元INFOと照合、TEST_END、最終自己診断・SD・破棄数・通信IDLE。D0/D5全Query実施を確認して完了回数へ加算。

次セットがある場合だけ10秒待機。通常約4,200要求/セット、20セットで約2〜3時間が目安。実際の件数・時刻はresult.json／ate.jsonlを正とする。

## 疑似QRと製品書込みの境界

固定疑似QRは `US250A-CGXE-009491-101A032601000002`。通常QRのARM応答と完成レコードをRAM専用portから入力する。実スキャナー／QR HOST／物理UARTの受入試験ではない。実HOSTの受信はbuffer保全のため読み捨て、そのバイト数を記録する。

QR_WRITEは通常FixtureApp／QRWriteSession／Command Core／NF55G UARTを通り、UNIT_REV=A03空白、UNIT_LOT=2601、UNIT_SERIAL=000002を書き込む。FW／ADU／BBU／予約欄は変更なし指定。書込み後D5で指定3欄と非対象全欄を確認し、元の3欄をSSで明示復元する。復元もD5全100バイト一致を確認する。

現在の既知サンプルFW S1.14B、UNIT_SERIAL=000001をD5で照合しなければ書かない。復元用SSは開始時に保存したUNIT3欄だけを使う。別個体・別試行・不一致・重複復元では送信しない。

治具の保存済みFWを変更せず、RAM上のQR入力とテスト専用dispatchだけを装着する。既存Protocol、設定、DMM HOST、GPIO、PIO、製品UARTは変更しない。終了後に元のQR portとdispatchへ戻す。元D5はPCログにも保存し、失敗後に盲目的なSS復元を行わない。

### RAM試験専用ATE入口

- IT_QR_BASELINE <実行nonce>：直前に明示取得した正常D5生100バイトを保存し、HEXで返す。製品送信なし。
- IT_QR_RESTORE <実行nonce>：書込み後D5で非対象欄一致を確認し、保存UNIT3欄だけをSS送信。1試行1回。製品通信あり。
- IT_QR_VERIFY <実行nonce>：明示D5の100バイトが元値と完全一致することを確認。製品送信なし。

通常QR_SCAN／GET／DATA／WRITE／CANCELは既存処理を使用する。IT入口はRAMハーネス装着中だけ存在し、通常FWの正式コマンド追加ではない。nonceは実行ごとに生成する。

## 条件と停止

バッテリ未接続。校正AD/AR/CAL、FU、D4、寿命SL、初期化RP、FD、CN強制充電、BC診断は除外。QR_WRITEはユーザーの実施許可を引き継ぐ。

timeout、確定ERR、NG診断、ログ破棄増加、読戻し・形式不一致で残りの試験・繰返しを停止。PC側自動再送、リセット、異常後の自動SS復元は行わない。同期維持時だけTEST_ENDを一度要求し、未終了は記録して別の終了処理で扱う。

前回のINT-SP-ACK-01は未解決。0.1秒間隔の試験で再発しなかったとしても、原因解明・修正・Issue Closeを意味しない。

## 作成時検証

新規V2 5件＋先行固定/拡張runner24件、計29件成功。20セットのMock反復と10秒待機19回、疑似QR→通常QR_WRITEの実際の処理、指定UNIT3欄だけのSS、復元生100バイト一致、非対象不一致時の復元禁止、誤nonce／未準備時の無送信、全指令100ms間隔と長応答完了待ちを確認。

PC結果は本フォルダruns以下へ新規保存。SD原本を保全し、回収・SHA／ATE照合は終了後に行う。元プログラムと過去結果は上書きしない。

## RAM入力の実機互換修正と再開始

初回run_20261128_235337_056399はTEST_START前のIDN待ちで停止。追加RAM入力のbytearrayスライス削除がMicroPython非対応だったため修正。製品指令・QR_WRITEは0件、RAM入力解除済み。実機の限定service_once、疑似ARM/GET/DATA、識別応答を無送信で確認し、V2 Mock5件を再実行して成功。修正版で全ATE 0.1秒・20セット・セット間10秒を最初から実行する。FW保存ファイル変更なし。


## 2026-11-29 継続性試験への変更

現在の実行入口は[統合試験V3](../V3/Sequence_V3.md)。全ATE0.1秒以上・セット間60秒・目標50セット、タイムアウト記録と同一指令1回再送、INFO Query削減を採用。V2の本書・コード・過去結果は履歴として保全。V3はHost/Mock検証済み、実機未実施。
