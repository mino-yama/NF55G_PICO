# DMMハードリセット後の復旧対応 Rev.0

2026-11-30。現在の親COM14/2d35a1e11ac125e3について、親の通常DMM中継を有効化して、実HOST/DMMの正常往復を確認した。

## 今回の実接続と原因

現在の実HOSTは **BFCF2EDB84B0B37F**、FW meter-host-relay-20261125.2、管理応答READY。前の確認時に接続されていた73AD3A60D10514E9とは異なる。今回の親設定ID BFCF2EDB84B0B37Fとは一致しているため、今回はID不一致を原因としない。

親のEXTERNAL_INSTRUMENT_ENABLED=False、a.external_link=None、external_error=Noneを実機で確認。HOSTをリセットしても親設定は変わらず、通常ATE要求はHOSTへ届く前にDISABLEDとなる。恒久設定を未反映だったことが今回の中継不能の直接条件。

## 反映内容と実機確認

親実機/src/config.pyのEXTERNAL_INSTRUMENT_ENABLEDだけFalse→Trueに変更。個体ID・QR有効設定・その他定数は保持。変更前後configを退避、PC/実機compile・実機SHA照合後に親を通常再起動。リポジトリの全治具向け標準config、親アプリソース、HOST FW、DMM設定は変更していない。

12秒間保守接続せずに待った再起動で、active_app生成・通常external_link生成・external_error=None・有効設定の永続反映を確認。今回は一時PIOではなく、起動時に生成されたa.external_linkで次を実測した。

| 確認 | 実応答 |
|---|---|
| HOST管理INFO | BFCF2EDB84B0B37F / meter-host-relay-20261125.2 / READY |
| DMM *IDN? | ADC Corp.,7355,246410099, A02（原文は空白2個・CRLFを保持） |
| DMM F? | F01、CRLF、5byte |

正常中継fault=Falseを確認。通常の通信sessionを維持したまま常駐処理を再開し、COM14を解放した。確認で使った一時read/write記録口はfinallyで元に戻した。今回の復旧作業でHOSTの追加リセットは0回。親は設定反映と起動確認で2回通常再起動した。製品NF55Gへ指令なし。

[検算済み集計・原文索引](Recovery_Result.json)。[設定の退避・配置記録](Config_Enable_20261130_175126/result.json)。同フォルダconfig_before.py/config_after.pyと実機/_dmm_config_before_20261130_175126.pyに退避を残した。

## 起動確認での停止と未確認事項

初回は親再起動3秒後にraw REPLへ入った時点でsrc.mainが未ロードで、設定配置スクリプトはSTOPPEDを記録した。その後の読取りでsrc.mainは例外なくimportできた。改めて再起動し12秒間保守接続しなかった条件ではactive_app生成を確認。最初の3秒後のCtrl-Cで初期importを中断した可能性があるため、起動不具合やメモリ不足の確定根拠としない。原失敗記録は上書きせず、その後の確認をRecovery_Result.jsonへ別保存した。正確な起動所要時間・保守接続が早い場合の影響は未計測。

COM7はWindowsアクセス拒否でこちらから開けず、プロセスの強制終了はしていない。COM7からのATE物理終端を含む確認は未完了。上記成功は親の通常中継オブジェクトからの照会であり、COM7経由成功とは区別する。COM7を利用中の端末からHOST_INFO? METER、EXT_QUERY 2500 *IDN?、EXT_QUERY 2500 F?で再確認できる。

既知のMicroPython str.isalnum非対応は、最初に旧接続73AD3A60D10514E9宛の管理要求がMANAGEMENT_FORMATを返したときに再現した。原文を保存済み。今回の成功応答経路では発生せず、本復旧ではそのFW修正はしていない。管理エラー処理の別課題として残す。

QRのDIGITSエラー、ERP応答タイミング、別治具のDMM有効設定は今回の完了範囲に含まない。


## 2026-11-30 17:56 COM7最終確認完了

ユーザーがCOM7使用を停止した後、COM7からHOST_INFO? METERでBFCF2EDB84B0B37F/READY、EXT_QUERY 2500 *IDN?でADC7355識別32byte、EXT_QUERY 2500 F?でF01/5byteを確認。返却HEXのバイト数も一致。COM7を解放。前項のCOM7未確認はこの追加確認で解消。HOST再起動・追加設定変更・製品通信なし。[原文](../DMM_COM7_20261130_175655.json)、[最終集計](Final_COM7_Result.json)。
