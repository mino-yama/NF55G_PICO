# SD異常時のAD／AR継続 修正・検証結果 Rev0

日付: 2026-12-24
作業・保存先: ユーザー指定のNF55G_Picoルート。実機配置は未実施。

## 確認できた事実

src/calibration_write.pyのexecute/read_calculated/readback_nf55にあるlogger.active依存を除去し、test_runningのみで試行期間を判定した。日本語コメントも同時更新。Logger自体は変更していない。

修正前: 新規回帰4テスト中、2テストが失敗（subTestを含む失敗6件）。NO_CARD/MOUNT_ERR/WRITE_ERR/OPEN_ERR/FULLでTEST_STARTとINFO_REFRESHはOKだが、ADはERR:CAL_NO_ACTIVE_TRIALとなった。開始前・CONT拒否と途中write異常の継続は修正前から成功。before_tests.log参照。

修正後: 新規5テスト成功（after_tests.log）。OKと開始異常5条件でAD送信値413FECCCCD、正常calc応答、AD_READ追加通信なし、AR_READ=1.0、AR_NF_READ=1を確認。SD異常表示とdrop増加を維持。終了後・開始前・CONTのみの拒否、INFO欠落、範囲外、通信BUSY、照会済み測定Cacheによる書込み、再START時の保存calc失効を確認。

関連Host/Mock: 175件すべて成功（related_tests.log）。実行コマンドはrelated_test_command.txt。

全体: python -m unittest discover -s tests -vは587件実行、errors=9。Cネイティブ試験のsetUpClassでtccコンパイルが失敗した。少なくともstream試験ではstdbool.h not foundを確認。他のCalledProcessErrorの詳細stderrはログに展開されておらず、9件すべて同一原因とは断定しない。全体成功とは扱わない（full_tests.log）。

git diff --check成功。製品PASS判定、Retry、Cache失効方針、SD再認識、通信中SD禁止は変更していない。

## 変更ファイル

- src/calibration_write.py: 試行判定3か所を修正。
- tests/test_calibration_sd_independence.py: 新規Host/Mock回帰5件。
- docs/ATE_Command_Master.md、docs/Logger_SD_Spec.md: SD非依存の校正実行条件を明記。
- docs/Test_Specification.md: 回帰試験項目を追加。
- docs/CHANGELOG.md: 修正履歴追加。
- docs/Open_Issues.md: CAL-SD-20261224をOpenで追加。

## 推測・未確認事項

今回の実機エラーはこの実装と整合するが、実機配置済みFW・実行時状態との照合は未実施。実機FWの退避・配置・再起動、SD未挿入時のATE実線AD／AR、量産Timing・電源断は未確認。SDログ保存不能時も製品通信が成立することと、製品動作成功・精度・PASSは別である。既存IssueはCloseしていない。

## 証跡

calibration_write_before.py.txtは変更前正規ソースのコピー（FW payload用ではない）。変更差分はchanges.patch、変更後ソース・テストのSHA-256はsha256.txt。ログと本記録は今回案件の証跡としてルート配下に保存。


## 追記：2026-12-24 親Pico実機配置完了

ユーザー指示により対象1件を親Pico COM14へ配置。再起動前後53件SHA一致、通常アプリ再開・ポート解放を確認。上記の実機未配置記載はソース検証完了時点の履歴。SD未挿入の実製品AD／ARと量産Timingは課題リストへ残す。[配置結果](Deployment_Rev0/Deployment_Result.md)。
