# V3：正常1セット後のPC送信間隔計算例外

run_20261129_114028_768361は正常1セット完了、2セット目途中のBURST?送信前にValueError(sleep length must be non-negative)で停止。ATE timeout0。2セット目もQR書込み・元情報復元は確認済み。元result/ate/ramを保全し、RAM解除成功後にCOM7でTEST_END・自己診断・SD/drop0正常を確認した。

原因：従来のPacedLinkはwhile判定とsleep引数でmonotonic時刻を別々に読んでおり、間に期限を跨ぐと負のsleepを要求し得る。V3だけ残り時間を1回の読取りで算出・正負判定する実装に変更。V2コードと過去結果を変更しない。境界競合の再現テスト、0.1秒間隔・長応答待ち、二重ターミナル防止、正常1＋追加49＝通算50のMockを含め52件成功。

ユーザー指示により独立した可視ターミナルで残49セットを実行する入口scripts/start_integration_50_terminal.cmdを追加。同じジョブの並行起動・終了後の誤再起動は拒否する。既に完了した1セットだけを通算へ計上し、未完了セットは計上しない。失敗で止まった場合は自動で新しい49セットを起動しない。

[終了確認](post_stop_closure.json)、[修正前ソース](source_before_pacing_fix/run_integration_sequence_v3.py)、[検証](../../validation_Pacing_Rev2/Validation.json)。
