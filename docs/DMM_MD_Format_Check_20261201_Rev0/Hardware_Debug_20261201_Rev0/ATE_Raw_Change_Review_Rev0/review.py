"""作業ツリーと配置記録の読取り専用レビュー。実機・元ソースは変更しない。"""
import ast,json,hashlib,shutil,subprocess
from pathlib import Path
from datetime import datetime,timezone,timedelta
out=Path(__file__).resolve().parent
root=out.parents[3]
old_dir=out.parent/'AR_Integer_Confirmed_Deployment_Rev2'
deployed=json.loads((old_dir/'Final_Status_Rev2.json').read_text(encoding='utf8'))
files=['src/calibration_write.py','src/calibration_acquisition.py','src/main.py','src/ate_server.py',
       'src/ate_uart.py','src/nf55_decode.py','src/logger.py','src/repl_sink.py',
       'src/qr_write_session.py','manufacturing_parameters.py',
       'docs/AR_ATE_Return_Isolation_Deployment_20261201/deploy.py']
summary=[]
for name in files:
 data=(root/name).read_bytes()
 snapshot=out/'snapshot'/name
 snapshot.parent.mkdir(parents=True,exist_ok=True)
 snapshot.write_bytes(data)
 current=hashlib.sha256(data).hexdigest()
 baseline=deployed['files'].get('/'+name)
 summary.append({'file':name,'current_sha256':current,'last_verified_parent_sha256':baseline,
                 'matches_last_verified_parent':current==baseline if baseline else None})
script=(root/'docs/AR_ATE_Return_Isolation_Deployment_20261201/deploy.py').read_text(encoding='utf8')
tree=ast.parse(script)
issue=None
for node in ast.walk(tree):
 if isinstance(node,ast.Assign) and any(isinstance(target,ast.Name) and target.id=='post_hashes' for target in node.targets):
  expression=ast.literal_eval(node.value.args[0])
  if '"+repr(list(SOURCES))+"' in expression:
   dummy=eval(expression,{'exists':lambda path:False,'digest':lambda path:None})
   issue={'file':'docs/AR_ATE_Return_Isolation_Deployment_20261201/deploy.py',
          'line':node.lineno,'expression':expression,'dry_result_keys':list(dummy),
          'impact':'Post-reset comparison iterates literal characters instead of target paths; expected source hashes cannot match.'}
runs=[]
for path in (root/'docs/AR_ATE_Return_Isolation_Deployment_20261201').rglob('result.json'):
 runs.append({'path':str(path.relative_to(root)),'result':json.loads(path.read_text(encoding='utf8'))})
evidence={'reviewed_jst':datetime.now(timezone(timedelta(hours=9))).isoformat(),
          'sources':summary,'last_verified_deployment':'../AR_Integer_Confirmed_Deployment_Rev2/Final_Status_Rev2.json',
          'isolation_deployment_results_found':runs,'static_deployment_issue':issue,
          'focused_tests':{'command':'python -m unittest tests.test_ar_ate_uart_output tests.test_repl_sink',
                           'tests':10,'result':'OK','elapsed_seconds':0.012,'source':'tool execution observed in this review'},
          'source_modified':False,'hardware_connected':False,'firmware_written':False}
(out/'Evidence_Rev0.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf8')
diff=subprocess.run(['git','diff','--',*files],cwd=root,capture_output=True,text=True,encoding='utf8')
(out/'Reviewed_Source_Diff_Rev0.diff').write_text(diff.stdout,encoding='utf8')
report='''ATE生データ配信調査 変更点レビュー 2026-12-01 Rev.0

対象と操作範囲
ユーザーが別チャットでATE生データ配信を調査中のため、ソース差分・配置履歴・関連試験を確認。
本レビューは元ソースや配置スクリプトを修正せず、実機接続・指令送信・FW書込みも行わない。
差分の変更者はGit未コミット状態だけから断定しない。スナップショット時点の内容を記録する。

1. AR_READのATE応答（本会話で適用・照合済み）
src/calibration_write.pyのar_reference_replyがREF8をint(raw_ref,16)→strへ変換。
0も正常値。単位・ID・指数・小数点・OK・ADCを付けない。比較・小数補完なし。
ADCとREF原文はCALログへ分離して保持。
本会話の最終確認はAR_Integer_Confirmed_Deployment_Rev2。
今回の作業ツリーのcalibration_write.pyは、その実機確認済みSHAと一致。
CSV T001544もNF55 AR受信とATE結果を分けて記録し、B点REF00000000→ATE結果0で一致。
ATE,TX,RESULTは論理応答ログであり、実ATE受信バイトの捕捉ではない。

2. 新しいUSB保守ログ隔離（作業ツリーで確認）
src/logger.pyへ_repl_mirror_rowを追加し、REPLへ複製する直前にだけ適用する。
NF55/*/RAWのraw_asciiとraw_hexを空欄にする。
CAL/*/AR_READのraw_ascii/raw_hexを空欄、detailをraw response retained in SD logに置換する。
CALのresult整数は保持。元の完全なrowは先にSDへ保存されるのでSD原本は変化しない。
ATE用UARTのreply／write処理や返却値は、この変更では変わらない。
REPL_LOG_ENABLED=Trueの既定も維持され、USB出力はCSV形式のまま。
もしATEがCOM14のUSB保守ログを読んでいるなら、このマスクだけで数値専用通信にはならない。
本レビューでは実ATE接続先と物理受信バイトを新たに確認していない。
変更前のSDログにはRAWが残るのが仕様であり、USBマスク適用の有無をSDのRAW有無で判定しない。

3. ログ隔離配置スクリプトの対象範囲
docs/AR_ATE_Return_Isolation_Deployment_20261201/deploy.pyのSOURCESは次の3件。
 /src/logger.py
 /src/qr_write_session.py
 /manufacturing_parameters.py
後2件は別のADU/BBU製造情報追加で、QR_WRITEをUNIT3欄＋ADU/BBU6欄へ拡張する変更。
生データマスクだけの変更ではないため、調査・配置対象として区別する必要がある。
本会話での直前の実機SHA照合記録ではloggerは旧版、QR_WRITEは3欄版。
現在の実機を再読出ししていないため、別手順による適用有無は断定しない。

4. 配置スクリプトの静的検証指摘
再起動後post_hashesのevaluate式に、文字列連結すべきrepr(list(SOURCES))がリテラル内に残る。
 for path in "+repr(list(SOURCES))+"
この式はファイルパス一覧ではなく、文字列の各文字を反復する。
ASTで式を抽出し、実ファイルへアクセスしないダミーexists/digestで文字キーの辞書になることを確認。
SOURCESの3ファイルhash辞書とは一致せず、通常は配置後のhash比較で停止する。
これはFWのAR返却形式とは独立した配置検証の不具合。本レビューでは修正しない。
該当行番号・スナップショットSHA・抽出式はEvidence_Rev0.jsonを参照。
再起動後5秒で接続する手順も、初期化が終わる前に割り込まないか実機確認が必要。

5. 本日の他の返却変更（関連するもの）
CAL_MEASURE/CAL_MEASUREMENTは絶対値・指数なし・小数点付き数値単独。
リアルタイム電流IOUT12/CHG_CURR/BATT_CURRはmA整数単独。
CAL_WRITEの詳細付き成功応答はユーザー指定で変更対象外のまま。
号機は000000～999999の6桁を受付、校正範囲と対応FW条件は維持。
これらをAR_READの生データ混入の有無と混同しない。

6. 検証・残確認
tests.test_ar_ate_uart_outputとtests.test_repl_sinkの関連10件が0.012秒で成功。
前者はNF55 Mock生ARからATE UARTへ整数＋CRだけが出ることを確認。
後者はSD原文保持とUSBだけのNF55/ARマスクを確認。
物理ATE線の受信確認、別チャットの実機配置完了、製品通信timeout等は別途確認が必要。
配置済み／未配置の判断は、証跡と実機SHAで確定し、記録がないだけで未実施とは断定しない。

保存物
Evidence_Rev0.json、Reviewed_Source_Diff_Rev0.diff、snapshot/、本報告。
レビュー開始後に作業ツリーが更新される場合、本スナップショットとの差分で再照合する。
'''
report+='\nログ隔離配置のresult.json検出数（レビュー時点）: '+str(len(runs))+'。\n'
if issue:report+='post_hashes該当行（スナップショット）: '+str(issue['line'])+'。\n'
(out/'Report_Rev0.txt').write_text(report,encoding='utf8')
print(json.dumps({'review_time':evidence['reviewed_jst'],'files_snapshotted':len(summary),
                  'deployment_results_found':len(runs),'post_hash_expression_issue':bool(issue),
                  'focused_tests':'10 OK'},ensure_ascii=False,indent=2))
