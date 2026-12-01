"""Debug consolidated firmware using real read-only hardware and RAM-only calibration writes."""
import json,time,hashlib,traceback
from pathlib import Path
from mpremote.transport_serial import SerialTransport
OUT=Path(__file__).resolve().parent
M=json.loads((OUT/'Candidate_Manifest_Rev0.json').read_text(encoding='utf8'))
t=None
for attempt in range(10):
 try:t=SerialTransport('COM14',timeout=2);break
 except Exception:
  if attempt==9:raise
  time.sleep(1)
app_seen=False;detached=False
records=[];errors=[]
def execute(code):
 out,err=t.exec_raw(code,timeout=80)
 with (OUT/'operations.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps({'phase':'debug','code':code,'stdout':out.decode('utf8','replace'),'stderr':err.decode('utf8','replace')},ensure_ascii=False)+'\n')
 if err:raise RuntimeError(err.decode('utf8','replace'))
 return out.decode()
def evaluate(expr):
 text=execute("print(chr(10)+'__DBG_JSON__'+json.dumps("+expr+")+'__DBG_END__')")
 return json.loads(text.rsplit('__DBG_JSON__',1)[1].split('__DBG_END__',1)[0])
def exchange(command):
 response=evaluate('debug_exchange('+repr(command)+')')
 records.append({'command':command,'response':response});print(command+' -> '+str(response),flush=True)
 return response
def require(condition,message):
 if not condition:raise AssertionError(message)
try:
 t.enter_raw_repl(soft_reset=False)
 execute('''import sys,os,machine,binascii,hashlib,json,gc
assert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'
app=getattr(sys.modules.get('src.main'),'active_app',None)
assert app is not None
''');app_seen=True
 execute('''assert not app._comm_busy()
if app.logger.test_running or app.logger.active:
 cleanup_result=app.execute_ate_line('TEST_END')
 assert cleanup_result=='OK',(cleanup_result,app.logger.trial_id,app.logger.sd_status)
assert not app.logger.test_running and not app.logger.active,(app.logger.trial_id,app.logger.sd_status)
assert app.external_link is not None and app.external_link.auto_recovery is True
assert app.calibration_write is not None
assert sys.modules['src.config'].CALIBRATION_SAMPLE_ENABLED is True
def digest(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  while True:
   b=f.read(512)
   if not b:break
   h.update(b)
 return binascii.hexlify(h.digest()).decode()
''')
 actual=evaluate('{p:digest(p) for p in '+repr(list(M['candidate']))+'}')
 require(actual==M['candidate'],'post-boot file hashes differ')
 boot=evaluate("{'sd_status':app.logger.sd_status,'external_error':app.external_error,'qr_error':app.qr_error,'ate_uart':app.ate_uart is not None,'nf_uart':app.nf55_uart is not None,'auto_recovery':app.external_link.auto_recovery,'calibration_enabled':app.calibration_write is not None}")
 (OUT/'Boot_Verification_Rev0.json').write_text(json.dumps({'hashes':actual,'boot':boot},indent=2),encoding='utf8')
 require(boot['external_error'] is None and boot['sd_status']=='OK','boot external/SD issue')
 execute('''saved_server=app.server
saved_transact=app.protocol.transact
assert saved_server is None or not saved_server.has_work(), 'ATE has pending input'
app.server=None
hardware_nf_commands=[]
def debug_transact(cmd,*args,**kwargs):
 assert cmd in ('D5','AR'), 'Only read-only product commands allowed'
 hardware_nf_commands.append(cmd)
 return saved_transact(cmd,*args,**kwargs)
app.protocol.transact=debug_transact
def debug_exchange(command):
 response=app.execute_ate_line(command)
 started=app.clock.ticks_ms()
 while response is None:
  app._service_external()
  response=app.take_external_response()
  if app.clock.ticks_ms()-started>16000:raise RuntimeError('debug response deadline')
  if response is None:machine.idle()
 app.service_once()
 return response
''');detached=True
 require(exchange('*IDN?')=='NF55G_PICO_FIXTURE,Rev.0','fixture identity')
 require(exchange('TEST_START')=='OK','trial start')
 trial=evaluate('app.logger.trial_id')
 require(evaluate("app.logger.active and app.logger.sd_status=='OK'"),'trial logger')
 info_response=exchange('INFO_REFRESH')
 if info_response=='OK':
  product_fw=exchange('FW_REV?')
  product_serial=exchange('UNIT_SERIAL?')
  identity_eligible=product_fw=='S1.14B' and product_serial=='000001'
 else:
  errors.append('INFO_REFRESH: '+info_response)
  product_fw=None
  product_serial=None
  identity_eligible=False
 host_before=exchange('HOST_INFO? METER')
 require(host_before.startswith('OK:HOST_INFO:'),'HOST info failed')
 # A controlled parent-link fault tests the real recovery path, without replaying a failed Q.
 execute("assert not app.external_link.busy\napp.external_link.fault=True")
 require(exchange('EXT_QUERY 10000 R?')=='OK:EXT_RX:4:52330D0A','automatic HOST recovery / R3 readback')
 host_after=exchange('HOST_INFO? METER')
 require(host_after.startswith('OK:HOST_INFO:') and host_after.endswith(':READY'),'HOST not READY')
 require(host_before.split(':')[-2]!=host_after.split(':')[-2],'HOST nonce did not change')
 measured=exchange('CAL_MEASURE_BATT_CHG A 10000 MD?')
 require(not measured.startswith('ERR:') and measured.replace('.','',1).isdigit() and '.' in measured,'measurement response not unsigned decimal')
 require(exchange('CAL_MEASUREMENT_BATT_CHG? A')==measured,'query differs from acquired value')
 measurement=evaluate("(lambda v:{'value_text':v['value_text'],'unit':v['unit'],'raw_hex':binascii.hexlify(v['raw']).decode()})(app.measurements.get(app.measurements.latest_token('BATT_CHG','A')))")
 (OUT/'Real_DMM_Measurement_Rev0.json').write_text(json.dumps(measurement,indent=2),encoding='utf8')
 ar=exchange('AR_READ_BATT_CHG A')
 if identity_eligible:
  require(ar.startswith('OK:AR_READ:BATT_CHG:A:'),'real AR readback failed')
 else:
  require(ar=='ERR:CAL_SAMPLE_IDENTITY','diagnostic identity gate not enforced')
 # The following protocol is independent RAM-only; it cannot reach the real product UART.
 execute('''from src.models import TransactionResult
from src.calibration_measurement import CalibrationMeasurements
from src.calibration_write import SampleCalibrationWrite
class DebugRAMProtocol:
 def __init__(self):self.calls=[];self.ref=b'00000001'
 def transact(self,cmd,data,**kwargs):
  self.calls.append((cmd,data.decode()))
  if cmd=='AD':return TransactionResult(True,'AD',response_data=b'4100000144A8699A')
  assert cmd=='AR'
  return TransactionResult(True,'AR',response_data=(b'000001'+self.ref)*10)
class DebugRAMCache:
 def get(self,name):return {'FW_REV':'S1.14B','UNIT_SERIAL':'000001'} if name=='INFO' else None
 def invalidate_many(self,names):pass
class DebugRAMLogger:
 active=True
 test_running=True
 def log(self,**kwargs):pass
ram_measurements=CalibrationMeasurements()
ram_measurements.start_trial()
ram_token=ram_measurements.begin('BATT_CHG','A')
assert ram_measurements.complete(ram_token,b'negative synthetic raw','-1.85','mV')
ram_protocol=DebugRAMProtocol()
ram_writer=SampleCalibrationWrite(ram_measurements,ram_protocol,DebugRAMCache(),DebugRAMLogger())
ram_writer.mark_queried(ram_token)
ram_write=ram_writer.execute('CAL_WRITE_LATEST',('BATT_CHG','A'))
assert ram_write.startswith('OK:CAL_WRITE:3FECCCCD:')
assert ram_protocol.calls==[('AD','413FECCCCD')]
ram_readbacks=[]
for ram_ref in (b'00000000',b'00000001',b'00000002'):
 ram_protocol.ref=ram_ref
 ram_reply=ram_writer.readback('BATT_CHG','A')
 assert ram_reply=='OK:AR_READ:BATT_CHG:A:1:'+ram_ref.decode()
 ram_readbacks.append(ram_reply)
print('RAM_AD_MAGNITUDE_AND_NO_AR_COMPARISON_OK')
''')
 ram=evaluate("{'write':ram_write,'readbacks':ram_readbacks,'calls':ram_protocol.calls,'actual_product_commands':hardware_nf_commands}")
 (OUT/'RAM_Calibration_Debug_Rev0.json').write_text(json.dumps(ram,indent=2),encoding='utf8')
 require(all(c in ('D5','AR') for c in ram['actual_product_commands']),'unexpected real product command')
 require(exchange('TEST_END')=='OK','TEST_END failed')
 selfcheck=exchange('PICO_SELF_CHECK?')
 require(selfcheck.startswith('OK:'),'self-check failed')
 require(exchange('SD_STATUS?')=='OK','SD status failed')
 require(exchange('LOG_DROP_COUNT?')=='0','log drop')
 comm=exchange('COMM_STATUS?')
 filename=evaluate('app.logger.last_test_filename')
 try:
  actual_path=evaluate('app.logger.sd_sink.root+"/"+app.logger.sd_sink.bank+"/"+app.logger.last_test_filename')
  log=t.fs_readfile(actual_path)
  (OUT/'Real_SD_Debug_Log.csv').write_bytes(log)
 except Exception as e:
  errors.append('SD log readback: '+repr(e))
 result={'status':('PASS' if identity_eligible else 'PARTIAL_PASS_IDENTITY_GATE') if not errors else 'DEBUG_ISSUES','trial_id':trial,'boot':boot,'commands':records,'actual_product_commands':ram['actual_product_commands'],'product_calibration_written':False,'product_serial':product_serial,'real_dmm_tested':True,'real_ar_read_tested':identity_eligible,'identity_gate_verified':not identity_eligible,'ram_absolute_write_tested':True,'external_ate_wire_tested':False,'log_filename':filename,'errors':errors}
except Exception as e:
 errors.append(repr(e));result={'status':'DEBUG_ISSUES','commands':records,'errors':errors,'traceback':traceback.format_exc(),'product_calibration_written':False}
 print('DEBUG_ERROR '+repr(e),flush=True)
finally:
 if app_seen:
  if detached:
   try:execute("if app.logger.test_running: app.execute_ate_line('TEST_END')\napp.protocol.transact=saved_transact\napp.server=saved_server")
   except Exception as e:errors.append('restore: '+repr(e))
  t.exec_raw_no_follow('app.run()')
 t.close()
 if 'result' in globals():
  result['errors']=errors
  if errors:result['status']='DEBUG_ISSUES'
  result['app_resumed']=app_seen
  (OUT/'Hardware_Debug_Result_Rev0.json').write_text(json.dumps(result,indent=2),encoding='utf8')
  print(json.dumps(result,indent=2),flush=True)
