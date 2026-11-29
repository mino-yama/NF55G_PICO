# NF55G 統合・反復試験 実機結果

## 確認できた事実

- 再試行ラン: `run_20261128_231052_479258`。開始 2026-11-28T23:10:52.777005+09:00、終了 2026-11-28T23:23:08.244381+09:00。
- 計画 10セット、正常完了 4セット。セット間待機60秒。実行結果 `STOPPED`。
- 正常完了セットでSC、自己診断、D0/D1/D2/D3/D5、DMM参考値、TEST_END・終了診断を実施。各制御後にD0全43／D1全37 Query、各SP後にD5全26 Query。全EL32件・OL64件の日時/IDをCL前後に取得。CF禁止/解除、BE/BFとPS_ON_BACKUP復元、OR、全CDを含む。
- 要求総数 14257、Query総数 13702。Refresh内訳 {'DATA_REFRESH': 117, 'STATUS_REFRESH': 117, 'INFO_REFRESH': 76, 'D2_REFRESH': 5, 'D3_REFRESH': 5}。
- 終了状態 `STOPPED`、ERP元設定復元 `True`。D2/D3専用Queryは現行未定義で送信なし。
- DMM参考電圧は 39.2019000 ～ 39.2045000 mV。負荷電流は試験していない。
- 正常処理後のRETRY_COUNT?記録544件は全て0。停止後の診断およびSDの失敗Transactionではcmd_retry=1／rsp_retry=0。PC側の自動再送なし。
- SD CSV5件の原文を回収（正常完了セットと、停止後に閉じた未完了セット）。実SDとPCファイルのSHA-256一致、ATE応答順序・内容および試験開始／終了マーカー一致。
- SD回収後に常駐アプリを再開。ATE識別、IDLE、自己診断、SD OK、ログ破棄0、HOST READY、DMM F01を確認。COM6／COM7を解放。

## 制御指令の実績

| 指令 | 要求回数（失敗を含む） |
|---|---:|
| `BACKUP_ENABLE` | 4 |
| `BACKUP_OFF` | 4 |
| `CHARGE_OFF` | 4 |
| `CHARGE_OFF_CLEAR` | 4 |
| `CLEAR_ALL` | 4 |
| `CLEAR_BATT` | 4 |
| `CLEAR_LOG` | 4 |
| `CLEAR_POWER` | 4 |
| `CLOCK_SYNC` | 5 |
| `ERP_SET_0_0` | 4 |
| `ERP_SET_0_1` | 4 |
| `ERP_SET_1_0` | 8 |
| `ERP_SET_1_1` | 4 |
| `OUTPUT_RESTART` | 4 |
| `PARAM_AC_LINK_0` | 5 |
| `PARAM_AUTO_CHARGE_2` | 5 |
| `PARAM_BATT_CAP_MAH_4900` | 4 |
| `PARAM_BATT_CAP_WH_36` | 4 |
| `PARAM_BATT_LOW_THD_50` | 5 |
| `PARAM_EVENT_ENABLE_0` | 5 |
| `PARAM_MAX_BACKUP_TIME_0` | 5 |
| `PARAM_MIN_BACKUP_TIME_15` | 5 |
| `PARAM_PS_ON_BACKUP_0` | 4 |
| `PARAM_PS_ON_BACKUP_1` | 9 |
| `PARAM_RESTART_TIME_15` | 5 |

スキップ記録 0件。パラメータ復元 False（5セット目の同値SP後の読戻し未確認）、充電禁止状態復元 True、バックアップ設定復元 True。

## 初回停止と再実施

拡張版の初回run_20261128_230957_666072はSD_USAGEの正規応答をPC側が数値と誤認して停止。受信形式を現行仕様へ修正し19件のMock成功後、最初から再実施した。修正後の5セット目PARAM_BATT_LOW_THD_50でACK_TIMEOUT、規定のCommand Retry 1回後に停止した。直後のTEST_ENDはBUSYだったが、後刻の待機確認後にログ終了だけを明示実行して成功。追加の製品制御・自動リセット・試験再開は行っていない。タイムアウト原因および同値SPの実行成否は未確認。製品FW・治具FWは変更していない。

## 試験の限界

校正、QR、実負荷電流、充電電流、バースト実動作、電池耐久・耐用寿命、全量産条件の合否は確認していない。ERPは設定と状態読戻しまで。正常完了は4セットで、5セット目の途中で停止した。製品PASSや10セット完了とは判定しない。

## 記録

- [PC実行結果](result.json)
- [ATE全応答](ate.jsonl)
- [実SD回収と照合](./sd_export_20261128_232527_570165/manifest.json)
- [回収後の通常通信確認](./sd_export_20261128_232527_570165/postcheck.json)

## 停止時の受信RAW記録と未確認事項

停止したSPはBATT_LOW_THDへ現値50を同値指定する要求。失敗CSV `20261128_232222_T001414.csv`には、SP送信ticks_ms=1933436、受信RAW 06（ACK）1933456、SP再送1933559、受信RAW 025350033030（SP応答フレーム）1933586、最終Transaction ERR:ACK_TIMEOUT／cmd_retry=1／rsp_retry=0／ambiguous=Trueが記録されている。

受信RAWがあるため「製品が応答しなかった」とは断定しない。どの待ち状態で受信データが処理されたか、期限判定・ログ処理・配線／製品応答等との因果は未確認。製品／治具FWを修正して吸収していない。停止後は製品への追加指令や設定復元を行わず、ローカル診断・ログ終了・SD回収だけを実施した。停止後の診断は全OK、SD OK、drop0、HOST READY、DMM F01、常駐アプリ再開・ポート解放を確認。

[停止後のログ終了記録](post_stop_closure.json)。原本result.jsonのtest_may_be_active=trueは停止時点の記録として保持し、その後のTEST_END正常終了は上記別記録を正とする。
