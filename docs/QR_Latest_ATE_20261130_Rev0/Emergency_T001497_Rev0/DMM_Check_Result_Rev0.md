# DMM HOST実機確認結果 Rev.0

2026-11-30。COM7経由のDISABLED応答について、親COM14の実設定とDMM HOSTの実応答を照合した。保存先は継続中案件のEmergency_T001497_Rev0。

## 確認結果

| 対象 | 実機で確認した値 |
|---|---|
| 親Pico | 2d35a1e11ac125e3 / COM14 |
| DMM有効設定 | EXTERNAL_INSTRUMENT_ENABLED=False |
| 通常中継オブジェクト | a.external_link=None、external_error=None |
| 設定HOST ID | BFCF2EDB84B0B37F |
| 実接続HOST ID | **73AD3A60D10514E9** |
| HOST FW | meter-host-relay-20261125.2 |
| HOST応答 | 管理INFO・通常HELLOともREADYを取得 |
| DMM *IDN? | `ADC Corp.,7355,246410099,  A02\r\n`（32byte） |
| DMM F? | `F01\r\n`（5byte） |

したがって親―HOST―DMMの経路は実動している。COM7のHOST_MANAGEMENT_DISABLED/EXT_DISABLEDは、親で中継オブジェクトが生成されていないために返る。接続HOSTの動作停止を示すエラーではない。

接続中の親は以前の標準設定を保持したままで、DMMは無効、対象IDも別HOST用である。通常ATE中継を利用するには、当該治具の個体設定で有効化し、実接続ID 73AD3A60D10514E9に合わせて再起動・検証する必要がある。別治具用のBFCF2EDB84B0B37Fを全機一括で書き換えない。

## 診断方法・原記録

Flash設定は変更せず、未使用PIO1 SM4/5・GP12/13を一時診断で使った。親の試験フラグ/test_running/logger_activeは前後ともTrueのまま保持し、製品NF55Gへの指令は送信していない。親も再起動していない。

- [親の設定・稼働状態](DMM_Runtime_status_20261130_161347.json)
- [接続HOSTの実IDとREADY](DMM_Runtime_discover_20261130_161531.json)
- [DMM識別照会・成功](DMM_Runtime_idn_20261130_161653.json)
- [DMM F?・成功](DMM_Runtime_f_20261130_161703.json)
- [診断終了前HOST再起動・新boot確認・READY](DMM_Runtime_verify_20261130_161743.json)
- [一時診断PIO解除・設定保持](DMM_Runtime_close_20261130_161752.json)

原記録には親子のTX/RX ASCII、X1フレーム、CRC、応答内容を保存した。DMMの測定値は取得していない。F01はF?照会の返却値で、製品電流の合否を意味しない。COM14は各回0.11～0.406秒で解放し、常駐処理を再開した。終了時HOSTはREADY、診断HELLO sessionが未bindの通常待機状態へ戻した。

## 診断中の事象・未解決事項

最初の管理要求は設定ID BFCF2EDB84B0B37Fを指定したため、実HOSTからMANAGEMENT_FORMAT|0が返った。子機実装は対象ID不一致もこのエラーに集約する。

このエラー応答の処理で、親の既存external_instrument_link.pyがstr.isalnumを呼び、MicroPythonでAttributeErrorとなった。通常の成功応答経路とは別の既存エラー処理互換性問題である。FWは今回修正していない。原文は[DMM_Runtime_dump_20261130_161437.json](DMM_Runtime_dump_20261130_161437.json)に保全。

その後、診断側が識別HELLOと次の照会で異なる親nonceを使用してしまい、HOSTのPARENT_RESTART保護FAULTを発生させた。これは調査手順起因で、初期からHOSTがFAULTだったという結果ではない。最初のREADY応答と後のFAULTを別々に保存。HOSTのみ通常再起動し、新nonce/READYを確認後、同一親nonceでDMM2照会を成功させた。さらに診断終了時にHOSTを通常再起動して、診断セッションを残さず待機へ戻した。HOST再起動は合計2回。いずれも新boot nonceとREADYで確認済み。

QR_HOST_ERRORとERPタイミング異常は本件とは別調査であり、ここで解決したとは判断しない。QRのATE ID不要仕様、取得失敗時のSS禁止、親・HOSTのFWソース、親Flash設定は変更していない。
