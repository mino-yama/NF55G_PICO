"""Confirm persistent firmware and the live calibrated-write implementation; no AD/AR."""
import json,hashlib
from pathlib import Path
from datetime import datetime,timezone,timedelta
from mpremote.transport_serial import SerialTransport
OUT=Path(__file__).resolve().parent
M=json.loads((OUT.parent/'Deployment_Result_Rev0.json').read_text(encoding='utf8'))
t=SerialTransport('COM14',timeout=2)
app_seen=False
def execute(code):
    out,err=t.exec_raw(code,timeout=40)
    with (OUT/'operations.jsonl').open('a',encoding='utf8') as f:
        f.write(json.dumps({'code':code,'stdout':out.decode('utf8','replace'),'stderr':err.decode('utf8','replace')},ensure_ascii=False)+'\n')
    if err:raise RuntimeError(err.decode('utf8','replace'))
    return out.decode()
def evaluate(expr):return json.loads(execute('print(json.dumps('+expr+'))').strip().splitlines()[-1])
try:
    t.enter_raw_repl(soft_reset=False)
    execute('''import sys,os,machine,binascii,hashlib,json
assert binascii.hexlify(machine.unique_id()).decode() == '2d35a1e11ac125e3'
app=getattr(sys.modules.get('src.main'),'active_app',None)
assert app is not None
''')
    app_seen=True
    execute('''assert not app._comm_busy(),'Communication active; retry when idle'
def digest(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  while True:
   b=f.read(512)
   if not b:break
   h.update(b)
 return binascii.hexlify(h.digest()).decode()
''')
    actual=evaluate('{p:digest(p) for p in '+repr(list(M['hashes']))+'}')
    assert actual==M['hashes'],'Device files differ from installed firmware manifest'
    data=t.fs_readfile('/src/calibration_write.py')
    assert hashlib.sha256(data).hexdigest()==M['candidate_sha256']
    (OUT/'calibration_write_readback.py').write_bytes(data)
    execute('''import src.calibration_write as cm
assert app.calibration_write is not None
assert app.calibration_write.__class__ is cm.SampleCalibrationWrite
assert sys.modules['src.config'].CALIBRATION_SAMPLE_ENABLED is True
assert cm.absolute_write_value('-1.8500')=='1.8500'
assert cm.absolute_write_value('-001.8500E-03')=='001.8500E-03'
assert binascii.hexlify(cm.encode_ad_value(cm.absolute_write_value('-1.85'))).decode()=='3feccccd'
print('PERSISTENT_AND_LIVE_FIRMWARE_VERIFIED')
''')
    state=evaluate("{'trial_id':app.logger.trial_id,'test_running':app.logger.test_running,'logger_active':app.logger.active,'sd_status':app.logger.sd_status,'calibration_enabled':sys.modules['src.config'].CALIBRATION_SAMPLE_ENABLED,'calibration_ready':app.calibration_write is not None,'comm_busy':app._comm_busy()}")
    result={'status':'ALREADY_WRITTEN_PERSISTENT_AND_LIVE_VERIFIED','time_jst':datetime.now(timezone(timedelta(hours=9))).isoformat(timespec='seconds'),'uid':M['uid'],'port':'COM14','verified_file_count':len(actual),'hashes':actual,'calibration_write_sha256':hashlib.sha256(data).hexdigest(),'runtime':state,'device_files_written_this_confirmation':False,'real_ad_ar_sent':False,'reset_performed':False,'resumed':False}
    (OUT/'Verification_Result_Rev0.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k!='hashes'},indent=2),flush=True)
finally:
    if app_seen:t.exec_raw_no_follow('app.run()')
    t.close()
    if (OUT/'Verification_Result_Rev0.json').exists():
        result=json.loads((OUT/'Verification_Result_Rev0.json').read_text(encoding='utf8'))
        result['resumed']=True
        (OUT/'Verification_Result_Rev0.json').write_text(json.dumps(result,indent=2),encoding='utf8')
