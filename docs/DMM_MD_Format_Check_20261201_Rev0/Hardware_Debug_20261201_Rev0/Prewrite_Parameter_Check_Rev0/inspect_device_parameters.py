"""Read live parameters and evaluate pure guard functions; never send AD/AR."""
import hashlib,json
from pathlib import Path
from mpremote.transport_serial import SerialTransport
OUT=Path(__file__).resolve().parent
t=SerialTransport('COM14',timeout=2);app_seen=False
def execute(code):
 out,err=t.exec_raw(code,timeout=35)
 with (OUT/'device_operations.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps({'code':code,'stdout':out.decode('utf8','replace'),'stderr':err.decode('utf8','replace')},ensure_ascii=False)+'\n')
 if err:raise RuntimeError(err.decode('utf8','replace'))
 return out.decode()
def evaluate(expr):return json.loads(execute('print(json.dumps('+expr+'))').strip().splitlines()[-1])
try:
 t.enter_raw_repl(soft_reset=False)
 execute('''import sys,machine,binascii,json
assert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'
app=getattr(sys.modules.get('src.main'),'active_app',None)
assert app is not None
''');app_seen=True
 execute('''assert not app._comm_busy(),'Communication active; retry when idle'
from src import calibration_guard as guard
from src.calibration_write import absolute_write_value,encode_ad_value
import calibration_limits
assert guard.settings is calibration_limits
''')
 limits=evaluate("{'revision':guard.settings.SETTINGS_REV,'limits':{target:{point:[getattr(guard.settings,target+'_'+point+'_LOWER'),getattr(guard.settings,target+'_'+point+'_UPPER')] for point in ('A','B')} for target in guard.TARGETS}}")
 execute('''audit_cases=[]
for audit_text in ('-0.8086','0.8086','-1.48','1.48','-1.85','1.85','-2.22','2.22'):
 audit_magnitude=absolute_write_value(audit_text)
 audit_verdict=guard.check_value('BATT_CHG','A',audit_magnitude,encode_ad_value(audit_magnitude))
 audit_cases.append({'input':audit_text,'absolute':audit_magnitude,'verdict':audit_verdict or 'ALLOW'})
''')
 cases=evaluate('audit_cases')
 disk=t.fs_readfile('/calibration_limits.py')
 (OUT/'device_calibration_limits.py').write_bytes(disk)
 local=Path.cwd()/'calibration_limits.py'
 assert disk==local.read_bytes(),'device parameters differ from repository'
 state=evaluate("{'trial_id':app.logger.trial_id,'test_running':app.logger.test_running,'calibration_enabled':app.calibration_write is not None,'sd_status':app.logger.sd_status}")
 result={'uid':'2d35a1e11ac125e3','port':'COM14','loaded_settings':limits,'flash_equals_repository':True,'parameters_sha256':hashlib.sha256(disk).hexdigest(),'pure_function_results':cases,'runtime':state,'ad_ar_sent':False,'files_changed':False}
 (OUT/'Device_Parameters_Rev0.json').write_text(json.dumps(result,indent=2),encoding='utf8')
 print(json.dumps(result,indent=2))
finally:
 if app_seen:t.exec_raw_no_follow('app.run()')
 t.close()
