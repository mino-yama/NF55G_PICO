"""検証済みAD calc数値返却の親Pico更新パッケージを固定する。実機接続なし。"""
import hashlib,json,re,shutil,zipfile
from pathlib import Path
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
REV='NF55G_Pico_20261202_AD_calc_numeric_Rev0'
STAGE=OUT/REV
STAGE.mkdir(exist_ok=False)
sha=lambda data:hashlib.sha256(data).hexdigest()
log=(OUT/'Host_Mock_Tests.log').read_text(encoding='utf-8-sig')
assert re.search(r'Ran 696 tests',log) and log.rstrip().endswith('OK')
replay=json.loads((OUT/'CSV_Replay_Results.json').read_text(encoding='utf-8'))
assert len(replay['points'])==6
files=[(p,'src/'+p.name) for p in sorted((ROOT/'src').glob('*.py'))]
files += [(ROOT/'firmware/main.py','main.py'),(ROOT/'calibration_limits.py','calibration_limits.py'),(ROOT/'manufacturing_parameters.py','manufacturing_parameters.py')]
entries=[]
for source,target in files:
 data=source.read_bytes();compile(data,target,'exec')
 dest=STAGE/'source_snapshot'/target;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
 assert dest.read_bytes()==source.read_bytes()
 entries.append({'path':target,'bytes':len(data),'sha256':sha(data)})
payload=STAGE/'payload/src/calibration_write.py';payload.parent.mkdir(parents=True)
shutil.copyfile(STAGE/'source_snapshot/src/calibration_write.py',payload)
tests=[]
for source in sorted((ROOT/'tests').rglob('*.py')):
 if '__pycache__' in source.parts:continue
 relative=source.relative_to(ROOT).as_posix();data=source.read_bytes()
 dest=STAGE/relative;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
 tests.append({'path':relative,'sha256':sha(data)})
manifest={'revision':REV,'date':'2026-12-02','status':'development output; not deployed',
 'payload':[{'target':'/src/calibration_write.py','bytes':payload.stat().st_size,'sha256':sha(payload.read_bytes()),
             'expected_before_sha256':sha((OUT/'before_source/calibration_write.py').read_bytes())}],
 'source_snapshot':entries,'test_sources':tests,'host_mock_tests':696,'new_tests':11,'csv_replay_points':6,'csv_replay_commands':26,
 'config_policy':'Preserve deployed /src/config.py and calibration/manufacturing settings. source_snapshot contains repository defaults.',
 'hardware_tests':'not performed','nf55g_commands_sent':False,'normal_success_reply':'exact finite float32 as fixed decimal only; configured terminator',
 'previous_reply_compatibility':'CAL_WRITE and direct AD OK-prefixed success replies replaced by numeric text'}
(STAGE/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
readme='''AD calc_value 数値単独返却改版 / 2026-12-02
開発配布ID: NF55G_Pico_20261202_AD_calc_numeric_Rev0

CAL_WRITE全入口・直接ADの正常応答を、NF55GのAD calc_valueの十進数単独へ変更。
例: 4448E230 -> 803.5341796875 / 45F83C38 -> 7943.52734375。
追加倍率・単位換算なし。AR_READの返却・期限、校正範囲・個体設定は維持。
ATE側の受信処理は、旧OK接頭辞・詳細形式から数値受信へ合わせる必要がある。
エラーは従来のERR形式。数値・エラーとも設定終端（現行CR）まで消費する。

配置対象はpayload/src/calibration_write.pyの1ファイルだけ。
試行・通信停止とログ正常終了を確認し、現在の同ファイルを退避してから配置、
SHA照合・再起動・起動後照合を実施する。
実機の/src/config.py、calibration_limits.py、manufacturing_parameters.pyは保持する。
source_snapshot/は正本の再現用。src/config.pyは機能False等の既定値のため一括配置しない。
NF55G本体FW・USBサブMCU・UF2ランタイムは更新対象外。
この作業では実機接続・配置は行っていない。実MicroPythonでの動作・Timingも未確認。

検証: Host Unit / Mock NF55G全696件、新規11試験、実CSV6点26コマンド再生成功。
通常値・負値・符号付き0・有限float32境界、NaN/Inf拒否、分割UART、Cache・ログを確認。
ソース38件を構文検査し、正本とのバイト一致・SHA-256を照合。
全回帰の再実行には元リポジトリのUSBサブMCUソース・nativeテスト用依存が必要。
製品精度・保持・実ATE通し、既存AR timeout原因は別途確認事項。
'''
(STAGE/'README.txt').write_text(readme,encoding='utf-8')
for name in ['Implementation_Rev0.md','Host_Mock_Tests.log','Focused_Tests.log','CSV_Replay_Transcript.txt','CSV_Replay_Results.json']:
 shutil.copyfile(OUT/name,STAGE/name)
archive=OUT/(REV+'.zip')
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(STAGE.rglob('*')):
  if p.is_file():z.write(p,p.relative_to(STAGE).as_posix())
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for e in entries:assert sha(z.read('source_snapshot/'+e['path']))==e['sha256']
 assert z.read('payload/src/calibration_write.py')==z.read('source_snapshot/src/calibration_write.py')
 for e in tests:assert sha(z.read(e['path']))==e['sha256']
checksum=sha(archive.read_bytes())
(OUT/(REV+'.sha256')).write_text(checksum+'  '+archive.name+'\n',encoding='ascii')
result={'revision':REV,'archive':archive.name,'archive_bytes':archive.stat().st_size,'sha256':checksum,
 'source_files':len(entries),'payload_files':1,'host_mock_tests':696,'new_tests':11,'csv_replay_points':6,
 'csv_replay_commands':26,'zip_crc_and_all_hashes_verified':True,'deployed':False,'actual_micropython_tested':False}
(OUT/'Build_Result_Rev0.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
