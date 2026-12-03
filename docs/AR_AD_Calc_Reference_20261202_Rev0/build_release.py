"""AR参考表示の検証済みソースを配置用ZIPへ固定する。実機接続なし。"""
import hashlib,json,re,shutil,zipfile
from pathlib import Path
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
REV='NF55G_Pico_20261202_AR_calc_reference_Rev0'
STAGE=OUT/REV;STAGE.mkdir(exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
log=(OUT/'Host_Mock_Tests.log').read_text(encoding='utf-8-sig')
assert re.search('Ran 707 tests',log) and log.rstrip().endswith('OK')
replay=json.loads((OUT/'CSV_Replay_Results.json').read_text(encoding='utf-8'))
assert replay['commands']==28 and replay['nf_ar_commands']==0
files=[(p,'src/'+p.name) for p in sorted((ROOT/'src').glob('*.py'))]
files += [(ROOT/'firmware/main.py','main.py'),(ROOT/'calibration_limits.py','calibration_limits.py'),(ROOT/'manufacturing_parameters.py','manufacturing_parameters.py')]
entries=[]
for source,target in files:
 b=source.read_bytes();compile(b,target,'exec');p=STAGE/'source_snapshot'/target;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 entries.append({'path':target,'bytes':len(b),'sha256':sha(b)})
payload=[]
for n in ['calibration_write.py','command_parser.py','main.py']:
 b=(ROOT/'src'/n).read_bytes();p=STAGE/'payload/src'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 payload.append({'target':'/src/'+n,'sha256':sha(b),'expected_before_sha256':sha((OUT/'before_source'/n).read_bytes())})
tests=[]
for source in sorted((ROOT/'tests').rglob('*.py')):
 if '__pycache__' in source.parts:continue
 target=source.relative_to(ROOT).as_posix();b=source.read_bytes();p=STAGE/target;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 tests.append({'path':target,'sha256':sha(b)})
manifest={'revision':REV,'date':'2026-12-02','status':'prepared; not deployed','payload':payload,'source_snapshot':entries,'test_sources':tests,
 'host_mock_tests':707,'new_reference_tests':11,'csv_replay_commands':28,'nf55g_commands_sent_to_hardware':False,
 'ar_read_source':'last successful AD response in same trial / INFO identity / circuit / point',
 'actual_nf55g_ar_command':'AR_NF_READ_<target> <A/B>','configuration_policy':'Preserve deployed config and settings'}
(STAGE/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
readme='''AR_READ直近AD計算値参考表示 Rev.0 / 2026-12-02
AR_READ_<回路> <A/B>で、同じ試行・製品・点の直近正常AD応答calcを小数数値＋設定終端（CR）で表示。
NF55GへARを送信せず、EEPROM実読戻しや現在の再計算値としては扱わない。
未成功・失敗・試行終了等で無効ならERRを返す。過去値・0で補わない。
出所はログにLAST_AD_RESPONSE / NF55G_TX=0として明記する。
CAL_WRITEの数値返却・ADの1000倍なし・既存範囲設定は保持。
実NF55G AR診断はAR_NF_READ_<回路> <A/B>へ分離。

更新対象はpayload/src/の3ファイルを一組として配置する。
実機/src/config.py、校正・製造設定、/main.pyは保持。
source_snapshot/は既定設定を含む正本再現用であり一括配置しない。
配置前にidle・試行/ログ終了を確認して3ファイルを退避し、配置・SHA照合・再起動・起動後検証を行う。
この改修版は実機未配置・実MicroPython未検証。

Host/Mock707件、新規11試験、実CSV28コマンド再生成功。
全回帰の再実行には元リポジトリのnative Cテスト用依存・ソースが必要。
実製品精度・保持、実AR小数形式とtimeout、既存SD欠落等は未解決のまま。
'''
(STAGE/'README.txt').write_text(readme,encoding='utf-8')
for n in ['Implementation_Rev0.md','Host_Mock_Tests.log','Focused_Tests.log','CSV_Replay_Results.json','CSV_Replay_Transcript.txt']:shutil.copyfile(OUT/n,STAGE/n)
archive=OUT/(REV+'.zip')
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(STAGE.rglob('*')):
  if p.is_file():z.write(p,p.relative_to(STAGE).as_posix())
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for e in entries:assert sha(z.read('source_snapshot/'+e['path']))==e['sha256']
 for e in payload:assert sha(z.read('payload'+e['target']))==e['sha256']
 for e in tests:assert sha(z.read(e['path']))==e['sha256']
checksum=sha(archive.read_bytes());(OUT/(REV+'.sha256')).write_text(checksum+'  '+archive.name+'\n',encoding='ascii')
result={'revision':REV,'zip':archive.name,'bytes':archive.stat().st_size,'sha256':checksum,'payload_files':len(payload),'source_files':len(entries),'host_mock_tests':707,'csv_replay_commands':28,'zip_all_hashes_verified':True,'deployed':False}
(OUT/'Build_Result_Rev0.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))
