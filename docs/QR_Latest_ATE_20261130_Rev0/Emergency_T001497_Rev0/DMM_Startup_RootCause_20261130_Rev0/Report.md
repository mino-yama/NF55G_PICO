# DMM電源投入時の不通・根本対策進捗 Rev.0

2026-11-30。状態：**ソース修正・620件回帰成功。実機反映と全体電源投入試験は待機中。**

## 確認した問題

親ExternalInstrumentLinkは初回H（HOST識別）未応答でQを一度も作成していなくてもfault=Trueを保持し、次の明示EXT要求をRECOVERY_REQUIREDで拒否していた。HOSTが後から起動しても親の保持状態は変わらず、HOSTだけの再起動で戻らない経路となる。NOT_READY応答では即時終了し、同じ要求期限内の起動待ちはなかった。

これはソースと実HOST Cエンジンで再現した事実。今回ユーザーが報告した全体電源投入時の現物不通がこの経路だけで説明できるかは、実機原文待ちで未確定。前回のDMM無効設定、個体ID違い、HOST自身のFAULT、親nonce切替によるFAULTは別条件であり混同しない。

## 対策と検証

初回Q送信前の識別Hだけを100ms間隔・元の要求期限内で再照会。未送信の接続待ちtimeoutは親FAULTを保持せず、次の明示要求を許可。管理エラー処理のMicroPython未対応str.isalnumも置き換えた。機器コマンドの再送・既存の成否不明FAULT解除・HOST自動リセットは追加していない。

- [限定仕様](Specification.md)
- [ソース差分](Source_Changes.diff)
- [修正前の起動問題再現](Before_Fix_Reproduction_Actual.log)：11試験中6失敗（対策対象の挙動）。
- [修正前のMicroPython管理例外再現](Before_Fix_MicroPython_Actual.log)：1件のAttributeError。
- [修正後の関連72試験](After_Fix_Focused_Tests_Final.log)：全成功。
- [全Host/Mock回帰620件](Full_Regression.log)：全成功。

新規試験は11件。既存native試験の待機ヘルパーは固定1000巡回から指定要求期限＋50msへ修正し、起動待ちの期限を正しく観測する。途中のコピー先・改行形式・試験模擬の修正による作業ログは残したが、製品側の不具合再現数へ混ぜない。

## 実機で残る確認

PCの冷間起動記録入口を準備しCOM7を開いたが、親COM14のUSBが不在で開始条件を満たさず、Cold_Start_R1_20261130_180159.jsonにSTOPPEDを記録。電源OFF/ON試験は実行していない。親USB接続とATE/REPL停止の確認をユーザーへ依頼済み。依頼時点で親未接続のため、まだFWを書き込んでいない。

次は現物の変更前起動原文を取り、親中継adapter1ファイルのみを配置・compile/hash/config保持・12秒待ち起動を確認する。全体OFF/ON、親先行、HOST先行の各条件でHOST READY・新nonceとDMM識別/F01を記録し、同じ条件を反復する。必要な電源操作はユーザーと同期する。

## 別件の記録

QRの桁数エラーについてユーザーから、入力元QRの「.」と「・」の相違が原因だったと申告あり。今回のDMM対策ではQRデコーダを緩和せず、その申告を別件として記録する。正しいQRを使った実機再確認はこの作業では未実施。


## 2026-11-30 18:38 実機反映と電源投入試験待機

初回のUSB接続は親ではなくDMM HOST BFCF2EDB84B0B37FのBOOTSELだった。picotoolで既存FW .25.2とboot type bootselを確認し、書換えなしで通常起動を指示した。この観測だけで毎回の電源投入不通の原因とは断定しない。その後、親COM14/2d35a1e11ac125e3へ中継adapter1ファイルを反映、実機compile・配置前後/再起動後SHA一致、config SHA保持、12秒待機後のactive_app/external_link生成と初期化エラーなしを確認。各COM占有は0.734/0.968/0.203秒。全体電源OFF/ONのCOM7記録を開始し、ユーザーの電源操作待ち。実機の冷間起動はまだ合格判定していない。[配置原記録](Deploy_2d35a1e11ac125e3_20261130_183747/result.json)。


## 2026-11-30 18:41 対策版の通常ATE応答確認

電源操作待機は親USB切断を180秒間検出せず終了。Cold_Start_R1_20261130_183814.jsonのSTOPPEDはPC側の操作待ち終了で、実機通信故障・電源試験失敗ではない。全体OFF/ONはまだ実行確認できていない。待機終了後、COM7でHOST READY・DMM7355識別32byte・F01/5byteを成功確認し解放。対策版通常通信は実機確認済み、冷間起動の受入だけ待機。[ATE原文](../DMM_COM7_20261130_184144.json)。


## 2026-11-30 電源投入3回の実機確認完了

全体OFF/ON3回でHOST新nonce・READY・DMM7355識別・F01成功。2回目の初回2500msではUSB未準備を観測し、FAULTを保持せず次の明示要求で復帰。3回目の初回10000msは初回成功。追加リセットなし、COM7解放。起動時の最初の確認は10000msとする。[受入結果 Rev.1](Cold_Power_Acceptance_Rev1.md)。
