"""1000倍変更を変更前の実機退避・Git正本へ戻す。変更後内容は履歴へ保持。"""
import hashlib,json,subprocess,shutil
from pathlib import Path
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
OLD=ROOT/'docs/AD_Milli_Write_20261202_Rev0/Deployment_Rev2'
manifest=json.loads((OLD/'Preparation.json').read_text(encoding='utf-8'))
changed=['src/calibration_write.py','src/calibration_guard.py','tests/test_calibration_absolute_write.py','tests/test_direct_ad.py','tests/test_calibration_write.py','tests/test_calibration_guard.py','tests/test_calibration_serial_gate.py','tests/test_ate_unread_write_reply.py','tests/test_external_instrument_link.py']
record={}
for name in changed:
 p=ROOT/name;current=p.read_bytes()
 dest=OUT/'before_source_rollback'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(current)
 if name.startswith('src/'):
  data=(OLD/'backup'/name).read_bytes()
  assert hashlib.sha256(data).hexdigest()==manifest['before']['/'+name]
 else:
  data=subprocess.run(['git','show','HEAD:'+name],cwd=ROOT,capture_output=True,check=True).stdout
 p.write_bytes(data)
 record[name]={'before':hashlib.sha256(current).hexdigest(),'restored':hashlib.sha256(data).hexdigest()}
p=ROOT/'tests/test_calibration_milli_write.py'
if p.exists():shutil.move(str(p),str(OUT/'Superseded_test_calibration_milli_write.py.txt'))
(OUT/'Source_Restore.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
print('SOURCE_AND_SEVEN_TEST_FILES_RESTORED; SCALED_REGRESSION_ARCHIVED')
