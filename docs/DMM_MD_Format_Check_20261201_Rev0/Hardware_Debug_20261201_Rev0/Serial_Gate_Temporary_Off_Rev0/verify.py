import json,time,hashlib
from pathlib import Path
from mpremote.transport_serial import SerialTransport
out=Path(__file__).resolve().parent
m=json.loads((out/'Candidate_Manifest_Rev0.json').read_text(encoding='utf8'))
time.sleep(35)  # 初期化途中に割り込まない。
t=SerialTransport('COM14',timeout=2)
resume=False
result={'status':'VERIFYING','product_ad_ar_sent':False,'latest_approved':False}
def run(code):
 a,b=t.exec_raw(code,timeout=45)
 with (out/'verify_operations.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps({'code':code,'stdout':a.decode('utf8','replace'),'stderr':b.decode('utf8','replace')})+'\n')
 if b:raise RuntimeError(b.decode('utf8','replace'))
 return a.decode('utf8','replace')
def get(expr):
 text=run("print(chr(10)+'__JSON__'+json.dumps("+expr+")+'__END__')")
 return json.loads(text.rsplit('__JSON__',1)[1].split('__END__')[0])
try:
 for attempt in range(3):
  try:t.enter_raw_repl(soft_reset=False);break
  except Exception:
   if attempt==2:raise
   time.sleep(1)
 run("import sys,machine,binascii,json\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is not None\nassert not app._comm_busy()")
 resume=True
 hashes={p:hashlib.sha256(t.fs_readfile(p)).hexdigest() for p in m['candidate']}
 assert hashes==m['candidate']
 run("from src import config\nfrom src.calibration_write import SampleCalibrationWrite\nassert config.CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED is False\nassert config.CALIBRATION_SAMPLE_ENABLED is True\nassert app.calibration_write is not None\nclass GateTestCache:\n def __init__(self,info):self.info=info\n def get(self,name):return self.info\ngate_checks=[]\nfor info in [{'FW_REV':'S1.14B','UNIT_SERIAL':'000832'},{'FW_REV':'S1.14B','UNIT_SERIAL':'000001'},{'FW_REV':'S1.14A','UNIT_SERIAL':'000832'},{}]:\n sample=SampleCalibrationWrite(None,None,GateTestCache(info),None)\n gate_checks.append(sample._identity_allowed())\nassert gate_checks==[True,True,False,False]\nfrom src import calibration_guard as guard\nfrom src.calibration_write import absolute_write_value,encode_ad_value\nassert guard.settings.BATT_CHG_B_UPPER==0.9\nassert guard.check_value('BATT_CHG','A','0.8070',encode_ad_value('0.8070'))=='RANGE'")
 result.update(status='APPLIED_REBOOT_VERIFIED',uid=m['uid'],port='COM14',files=hashes,
  serial_check_enabled=get('config.CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED'),
  calibration_enabled=get('config.CALIBRATION_SAMPLE_ENABLED'),gate_checks=get('gate_checks'),
  settings_revision=get('guard.settings.SETTINGS_REV'),sd_status=get('app.logger.sd_status'),
  host_mock_tests=656,app_resumed=False)
 print(json.dumps(result,indent=2),flush=True)
except Exception as error:
 result['error']=repr(error)
 raise
finally:
 if resume:
  t.exec_raw_no_follow('app.run()')
  result['app_resumed']=True
 t.close()
 (out/'Verification_Result_Rev0.json').write_text(json.dumps(result,indent=2),encoding='utf8')
