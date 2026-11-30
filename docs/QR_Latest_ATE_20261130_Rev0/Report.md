# QR ID省略版・親Pico 2台への反映結果 Rev.0

2026-11-30。ATEから取得IDを返送せず、現在のQR取得情報で処理する改良を親Pico 2台へ反映した。

## 確認した事実

| 親Pico ID | ポート | 反映・再起動 | 1接続あたり最大占有 | 設定 |
|---|---|---|---|---|
| 2d35a1e11ac125e3 | COM14 | 成功 | 2.969秒 | QR_HOST_ENABLED / QR_HOST_ARM_ENABLEDのみFalseからTrue。他の設定保持。 |
| 69f7d45962cfdfad | COM6 | 成功 | 2.907秒 | config.pyのSHA-256は変更前後で同一。 |

両台とも3ソース（command_parser.py / qr_write_session.py / main.py）と個体別config.pyを退避し、実機上compile・配置前後SHA-256・再起動後SHA-256を確認した。QR transport生成・ARM有効・qr_errorなし。ローカル識別正常、通信IDLE、ATE_UART/NF55_UART/RTCの自己診断正常。常駐処理を再開しCOMを解放した。

試行外でIDなしQR_GET? / QR_DATA? / QR_WRITEを照会し、全てERR:QR_NO_TRIAL。旧ERR:QR_IDによる構文拒否がなく、状態に応じて受理されることを確認した。この確認で製品通信は送っていない。正常な製品書込みを意味する結果ではない。

ソースのHost/Mock回帰試験は609件成功（[原ログ](Host_Mock_Tests.log)）。実機結果・操作原文・旧ファイル・配置ファイルは個体ごとに保存した。

- [COM14の反映原記録](deploy_2d35a1e11ac125e3/replacement_20261130_123154/result.json)
- [COM6の反映原記録](deploy_69f7d45962cfdfad/replacement_20261130_123637/result.json)
- [固定ATE指令と失効条件](Specification.md)

## 未確認・残件

実QRのスキャナー読取り、実ATE経由のQR_DATA?、製品SS書込みと明示D5読戻しは本反映作業では未実施。製品＋ATEでのQR一連動作成功はまだ未確認。

両台ともSD_STATUS?はMOUNT_ERR。自己診断全体はLOGGER=MOUNT_ERRでNG。SDの復旧・記録は未確認で、原因も未特定。元SDは変更していない。COM6の過去の接続失敗記録は残し、今回の成功記録で上書きしていない。過去失敗の根本原因は未特定。既存Open IssueはCloseしない。

## ATEの実行方法

TEST_START後、QR_SCAN 10000で開始し、読取り完了までIDなしQR_GET?で照会。QR_DATA?成功で候補を確認してからQR_WRITEを実行する。各応答を待ち、指令を重ねない。QR_SCAN応答中の内部IDはATEで保存・照合・返送しなくてよい。実行結果確認は明示INFO_REFRESH/D5相当と各Queryで行い、最後にTEST_END。詳しくは上記仕様参照。
