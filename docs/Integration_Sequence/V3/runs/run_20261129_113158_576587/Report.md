# V3開始時のPC進捗保存エラー

2026-11-29 11:31:59開始、11:32:08停止。50セット計画、正常完了0、ATEタイムアウト0、QR書込み0。

最後の正常ATE記録はCHARGE_DATA?=0。次のCHARGE_END?の送信前進捗保存でPermissionError(13, アクセス拒否)となり停止した。該当指令のTX記録はなく、送信前進捗だけがinflightに残っている。製品・治具タイムアウトによる停止ではない。

保存先ファイルを一時的に他プロセスが開いていた可能性があるが、ロック元や正確なファイルパスは元例外記録に残っておらず未確定。同期ソフトや監視を原因と断定しない。

元result/ate/progress/ram記録と修正前ソースを保全。RAMハーネス解除後、COM7で識別・IDLEを確認してTEST_ENDを明示し、自己診断・SD・ログ欠落0を確認。製品制御とCOM6再操作は送っていない。

PC JSON保存だけ、PermissionError時に最大2秒の有界再試行を追加。永続エラーは無視せず停止し一時ファイルを残す。ATE再送・タイムアウト計数・間隔・目標セット数は変更しない。停止例外のパス情報とCOM6解放メッセージも追加。Host/Mock48件成功（共有ロック一時回復・永続失敗の2件追加）、実機50セットは別runで最初から開始する。

[終了確認](pc_io_closure.json)、[修正前ソース](source_before_pc_io_fix/run_integration_sequence_v3.py)、[修正後検証](../../validation_PC_IO_Rev1/Validation.json)。
