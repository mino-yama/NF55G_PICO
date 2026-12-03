"""復元済みFWと証跡を固定し、現行仕様へ取消指示を追記する。"""
import hashlib,json,re,zipfile
from pathlib import Path
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
DEP=OUT/'Deployment'
verification=json.loads((DEP/'Verification.json').read_text(encoding='utf-8'))
closed=json.loads((DEP/'verify_Session_Closed.json').read_text(encoding='utf-8'))
baseline=json.loads((ROOT/'docs/AD_Milli_Write_20261202_Rev0/Deployment_Rev2/Preparation.json').read_text(encoding='utf-8'))
assert verification['hashes']==baseline['before']
assert closed['app_resume_submitted'] and closed['port_closed']
log=(OUT/'Host_Mock_Restored_Rerun.log').read_text(encoding='utf-8')
assert re.search(r'Ran 685 tests',log) and log.rstrip().endswith('OK')
rev=verification['release']
report='''AD 1000倍変換取消・今朝の変更前への復元結果 / 2026-12-02

ユーザー指示: 「1000倍を取り止め、今朝の最初に戻して下さい」。
復元完了: ソース正本と親Picoのcalibration_write.py / calibration_guard.pyを、今朝1000倍変更前に実機から退避したバイト列へ戻した。
対象: 親Pico COM14 / UID 2d35a1e11ac125e3

確認できた事実
- NF55G書込み時の1000倍変換を取消し、従来のA/V絶対値float32 HEX8送信へ復元。ATE取得・照会・AR整数返却も変更前のまま。
- 復元前の試行T001562をTEST_END=OKで正常終了し、SDファイルを閉じた。復元直前の全51件を別途backup/へ保持。
- 2ファイルをstageへ転送・MicroPython構文検査・切替え・読戻し後に再起動。
- 再起動後の全51件SHA-256が、今朝の1000倍変更前のPreparation.jsonのbefore全件と完全一致。個体設定、校正範囲、号機照合OFF、QR等の機能は保持。
- 実機RAMで1.85の符号化=3FECCCCD、0.8075=3F4EB852を確認（1000倍なし）。ATE返却0.8075、内部負号保持、範囲境界・ARゼロ返却も確認。
- SD OK / drop0 / 試行終了 / 通信待機。通常常駐再開要求後、直後の受信にTracebackなし。COM14開放済み。
- Host Unit Test / Mock NF55G全685件成功（Host_Mock_Restored_Rerun.log）。初回の全回帰ではMock ACK/AR timeoutが2件あり、ソースを変更せず再実行で全件成功。初回ログも保持。これを実製品通信の成功証拠とは扱わない。
- 関連7テストファイルをGitの変更前へ戻し、1000倍専用追加テストは履歴へ移動。元の1000倍配布ZIP・配置記録は履歴として保持し、現行版へ再適用しない。

未確認・残課題
NF55G停止の原因は未確定。校正値の制御範囲超過はユーザーから示された可能性であり、断定しない。
今回復元したのはPico FWであり、NF55Gに既に保存された校正値は復元していない。NF55GへのAD/AR等の製品指令は送信していない。
NF55Gの復旧、保存校正値・制御状態・実校正精度、既存D5 timeout等の確認は継続する。

証跡
Deployment/Preparation.json、Applied.json、Verification.json、Trial_Close.json、verify_Session_Closed.json、各operations.jsonl、backup/、payload/、readback/。
Source_Restore.json、Host_Mock_Restored_Rerun.log。
'''
(OUT/'Rollback_Result_Rev0.txt').write_text(report,encoding='utf-8')
manifest={'revision':rev,'restored_from':'AD_Milli_Write_20261202_Rev0/Deployment_Rev2/backup','device_uid':verification['uid'],'whole_51_files_equal_morning_baseline':True,'host_mock_tests':685,'files':{p:verification['hashes'][p] for p in ['/src/calibration_write.py','/src/calibration_guard.py']}}
(OUT/'Rollback_Manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
archive=OUT/(rev+'.zip')
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
 for p in manifest['files']:
  b=(DEP/'readback'/p.lstrip('/')).read_bytes();assert hashlib.sha256(b).hexdigest()==manifest['files'][p]
  z.writestr('payload'+p,b)
 z.write(OUT/'Rollback_Manifest.json','manifest.json')
 z.write(OUT/'Rollback_Result_Rev0.txt','README.txt')
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
sha=hashlib.sha256(archive.read_bytes()).hexdigest()
(OUT/(rev+'.sha256')).write_text(sha+'  '+archive.name+'\n',encoding='ascii')
link='AD_Scale_Rollback_20261202_Rev0/Rollback_Result_Rev0.txt'
note='\n\n2026-12-02 ユーザー指示でADの1000倍変換を取り消し、今朝の変更前バックアップへソース・親COM14の2ファイルを復元。再起動後の全51件SHAが変更前と完全一致。従来のA/V float32送信、ATE値維持、SD OK/drop0、通常常駐再開・ポート開放を確認。Host/Mock685件成功。NF55G保存校正値は今回戻しておらず、停止原因・製品精度は未確認。先の1000倍採用・配置記載は履歴として扱い、現行仕様には適用しない。[復元結果]('+link+')。\n'
for name in ['ATE_Command_Master.md','Data_Decode_Master.md','Test_Specification.md','Open_Issues.md','CHANGELOG.md','FW_Release_Version_Register_Rev0_20261111.md']:
 p=ROOT/'docs'/name;s=p.read_text(encoding='utf-8');i=s.index('\n');p.write_text(s[:i]+note+s[i:],encoding='utf-8')
print(json.dumps({'rollback_verified':True,'files':len(verification['hashes']),'host_mock_tests':685,'archive':str(archive),'sha256':sha},indent=2))
