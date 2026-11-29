# 作成時の検証結果

2026-11-28。実機送信なし。以下はHost/Mockおよびコード契約の確認結果であり、実機試験の合格記録ではない。

- 新規スクリプト試験12件成功。10セット完了・60秒待機9回、再送回復後継続、DMM参考電圧保存、ERP復元、NF55Gエラー時の一回終了、PC timeout後の無送信、開始／終了timeout、ERP不一致、異常STATUS、ログNG、DMM不正値、未指定クリア、UART余剰・途中受信を検証。
- 現行リポジトリのHost/Mock既存597件成功（python -B -m unittest discover -s tests -q）。
- 実装のDATA_QUERY_FIELDS／STATUS_QUERY_FIELDS／INFO_QUERY_FIELDSとの集合一致: 43／37／26項目。正式parserで117指令を受付確認。
- 手順表示を実行し、10セット・60秒・未選択クリアが表示され、pyserial未読込み・実機無送信を確認。
- 未確定: 実ATE COM番号、CD系クリアの選択、現サンプルの電源・バッテリ条件、ERP4組合せの実機成立。D2／D3専用Queryは未定義。実機試験・SD CSV内容回収照合は未実施。

新規検証コマンド:

```text
python -B -m unittest discover -s scripts -p test_run_integration_endurance_20261128.py -v
```
