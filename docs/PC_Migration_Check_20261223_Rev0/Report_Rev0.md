# PC移行後のGit差分・開発環境確認 Rev.0

確認日: 2026-12-23 JST
対象: 現在のNF55G_Pico案件フォルダ

## 結果

製品ソースと既存テストの内容差は確認されませんでした。環境設定を修復し、Host Unit／Mock NF55Gテスト724件がすべて成功しました。過去調査記録20件の改行復元はユーザー確認待ちです。

## 確認できた事実

- HEAD: 56c0116a9e83a69b289e87ca3e1f43ffa9225578（2026-12-07）。ローカル保存済みorigin/mainとの差はahead 0／behind 0です。リモートの最新状態をネットワークで取得した比較ではありません。
- 作業開始時のソース・既存テスト・開発スクリプト・設定等560件をGit indexと照合し、525件はバイト一致、35件はCRLF→LFだけで一致しました。ソース本体のステージ済み差分もありません。
- 前回12月7日の保存ハッシュがあるソース37件は、現在もSHA-256がすべてバイト単位で一致しています。
- 環境設定2件を除く558件を環境整備後にも再照合し、作業開始時からの変更がないことを確認しました。
- docs/USB_SubMCU_Host_Preparation_20261111/配下の変更扱い20件は、CRLFをLFに置換したバイト列のGit blob IDがindexと一致します。本文の差はありません。現状はhistorical_crlf_before/へ退避し、元ファイルは変更していません。
- 開始時点で追加済み107件があります。内訳は復元報告1件、通し試験記録8件、12月5日治具記録7件、12月7日治具記録88件、tmp確認スクリプト3件です。追加状態を保持しています。
- 開始時の未追跡資料はProduction_Release_Check_20261207_Rev0/とate-U23002-B55.jsonlです。競合コピーを正規ソースとして採用していません。

## 環境整備

|対象|内容|
|---|---|
|.vscode/settings.json|CMakeの旧絶対パスをworkspaceFolder基準へ変更。実在するCMakeLists.txtを確認。Pythonテスト用環境ファイルを指定。|
|.vscode/tasks.json|Host／Mockタスクを日本語パス対応ランナーへ接続。依存関係確認タスクは維持。|
|.vscode/run_host_tests.py|英数字の一時パスへ必要ファイルをコピーし、元とSHA-256一致を確認して既存テストを実行するランナーを追加。製品ソース・既存テストは加工しない。|
|.vscode/test.env|直接テストする場合のTCCヘッダー・ライブラリ探索先を設定。|
|.venv/|既存パッケージを保持し、有効化スクリプトとPython用コマンドランチャーに埋め込まれた旧パスを再生成。|
|ローカルGit設定|core.autocrlf=inputを設定し、今後の自動CRLF化を抑止。グローバル設定と既存ファイルの改行は変更しない。|

Python 3.12.3、pyserial 3.5、python-docx 1.2.0、mpremote 1.29.0を確認しました。pip／mpremote／pyserial／CMake／Ninjaの起動とpip checkの成功を確認しています。新たなパッケージのダウンロードは行っていません。

## 検証と実行方法

最終結果: ASCII_Run_Rev1/Host_Mock_Tests.log。724件、21.524秒、OK、プロセス終了コード0です。一時コピー875件は元ファイルとのSHA-256一致を記録しています。準備時間はテスト実行時間に含みません。

VS Codeでは「ターミナル → タスクの実行 → NF55G: Host and Mock tests」を使用してください。コマンドからは案件フォルダで次を実行できます。

~~~powershell
.\.venv\Scripts\python.exe -B .vscode\run_host_tests.py
~~~

通常の結果はtemp/host_tests_日時/へ保存し、一時テストコピーは実行後に削除します。既存テストには日本語の絶対パスをCのincludeへ埋め込む処理があるため、直接unittestを起動する方法やテストエクスプローラーではなく、上記の確認済みタスクを使用してください。

実機への接続・FW書込み・製品へのコマンド送信・ARM FWのフルビルドは実施していません。

## 推測と未確認事項

- 20件の改行差は環境による改行変換と整合しますが、変換が発生した日時・操作は特定していません。
- 前回資料にも「既存のステージ済み追加資料あり」との記録がありますが、当時の107件と同一であることまでは証明していません。
- 未追跡ファイルにはHEAD上の比較元がありません。削除・自動コミットは行っていません。
- 過去記録20件をGit登録時のLFへ戻すか、ユーザーへ問い合わせ中です。回答前には復元しません。

## 証跡と退避

- Source_Index_Comparison.json: 開始時560件のGit blob比較。
- Previous_20261207_Source_Comparison.json: 前回37件とのSHA-256比較。
- Source_Unchanged_After_Setup.json: 環境整備後558件の再照合。
- Historical_Document_Comparison.json: 改行差20件の一覧とハッシュ。
- staged.stdout.txt: 開始時の追加済み107件。
- ASCII_Run_Rev1/Copied_File_Manifest.json、Result.json: 最終テスト入力と結果。
- Final_Environment_Check.json: 最終コマンド起動・ソース再照合。
- vscode_settings_before.json、vscode_tasks_before.json: 変更前のエディター設定。
- git_config_before.txt: 変更前のリポジトリ設定。
- pyvenv_before.cfg、venv_scripts_before/: 仮想環境起動設定の退避。
- historical_crlf_before/: 改行差20件の変更前コピー。

初期切り分けログも残していますが、最終テスト判定にはASCII_Run_Rev1を使用してください。製品仕様・既存Open Issueの内容は変更していません。
