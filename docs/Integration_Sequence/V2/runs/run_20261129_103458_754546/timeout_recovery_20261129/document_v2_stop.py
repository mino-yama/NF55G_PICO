"""原記録を残し、今回の停止を既存案件の課題・実機履歴へ追記する。"""
from pathlib import Path
import runpy
repo=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
runpy.run_path(str(Path(__file__).with_name('report_v2_stopped.py')),run_name='__main__')
report='Integration_Sequence/V2/runs/run_20261129_103458_754546/Report.md'
issue='INT-ATE-QUERY-TIMEOUT-20261129'
entries={
 'Open_Issues.md':f'''\n\n### {issue} — V2追加3セット目のローカルQuery無応答（OPEN）

- 2026-11-29、追加5セットを実施中、正常2セット後のT001435で停止。前半15と合わせ正常17セット、20セット未達。残り3セットは未実施。
- IT_QR_RESTOREは94msでOK。続くRETRY_COUNT?はPC受信0バイト、12.031秒でATE応答タイムアウト。製品ACK_TIMEOUTではない。PC側再送・試験自動再開なし。
- 停止後RAMで直前製品SSは成功・非ambiguous、IDLE、SD OK。新しいATE識別応答後、D5全26項目を元情報と照合して一致。製品への追加制御・SSなし。TEST_ENDを明示しログ終了、終了自己診断正常。
- 原因は未確定。治具が生成した応答とATE送信・PC受信経路の切分けを要する。以前のINT-SP-ACK-01とは別課題とし、どちらも独断Closeしない。
- 停止試行SDに無応答RETRY_COUNT?の論理結果があり、物理UART送信完了は未証明。またBATT_LOW_THD?=50の同一14欄RESULTが2行連続で存在し、PC記録は1件。厳密接頭照合の停止記録と原文を保全し、重複を明示した別Manifestを作成。正常17セットは全件一致。重複発生経路とタイムアウトとの因果関係は未確定。
- 付随して、追加初回attemptでLOGGER=MOUNT_ERR。SD再認識・製品指令なしのログ開閉で正常復帰。累積drop9を保全し、今回追加試験・停止後には増加なし。MOUNT_ERRおよび累積9件の由来は未確認。
- [実機結果と原記録]({report})
''',
 'Real_Hardware_Test_Log.md':f'''\n\n## 2026-11-29 V2 中断後の追加5セットと異常停止

- PC再起動で中断した前半15セットは原本保全し、ユーザー指定「残り5セットで通算20」を実施。
- SD MOUNT_ERRからのログ開閉検証後、全ATE0.1秒以上・セット間10秒で追加開始。2セット正常完了、3セット目のRETRY_COUNT?無応答12.031秒で停止。正常通算17、残り3は未実施。
- D0/D5全読出し、SC、疑似QR実書込み・元情報復元を含むV2。DMMは参考値、バッテリ未接続、CN/BC・校正は除外。
- 停止後にD5全26項目で元情報一致、TEST_END・終了自己診断正常。RAM疑似経路解除、SD原文回収と正常17セットPC記録の全件照合を実施。製品／治具／PC経路の原因切分けは未完了。
- [結果・SD照合・停止後確認]({report})。関連課題: {issue}、既存INT-SP-ACK-01はOPENを維持。
''',
 'CHANGELOG.md':f'''\n\n## 2026-11-29 — V2追加試験の停止記録

- PC再起動中断分を15正常セットとして保全し、追加5セットを実施。追加2正常後にローカルRETRY_COUNT?無応答で停止、通算17正常／20未達。
- SD復旧検証、QR復元D5読戻し、未終了ログ閉鎖、実SD原文回収・照合を記録。製品FW・治具FW・通信タイムアウト仕様は変更なし。
- 新規未解決事項 {issue} を追加。[詳細]({report})。
'''}
for name,entry in entries.items():
    path=repo/'docs'/name
    text=path.read_text(encoding='utf-8')
    assert issue not in text,f'Already documented: {name}'
    with path.open('a',encoding='utf-8') as f:f.write(entry)
print('Report, Open_Issues, Real_Hardware_Test_Log, CHANGELOG updated')
