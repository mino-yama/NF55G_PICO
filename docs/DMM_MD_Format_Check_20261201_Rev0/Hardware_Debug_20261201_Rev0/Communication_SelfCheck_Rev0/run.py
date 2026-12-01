"""親SELF CHECKと製品D5・HOST管理・計器R?を確認。製品への書込みは行わない。"""
import json,time,traceback
from pathlib import Path
from mpremote.transport_serial import SerialTransport
out=Path(__file__).resolve().parent
assert not (out/'Result_Rev0.json').exists()
t=None;resume=False;detached=False;own_trial=False
records=[];errors=[]
result={'status':'RUNNING','port':'COM14','product_commands':[],
        'product_write_sent':False,'physical_ate_wire_tested':False,'monitor_started':False}
def run(code):
 a,b=t.exec_raw(code,timeout=45)
 with (out/'operations.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps({'code':code,'stdout':a.decode('utf8','replace'),'stderr':b.decode('utf8','replace')})+'\n')
 if b:raise RuntimeError(b.decode('utf8','replace'))
 return a.decode('utf8','replace')
def get(expr):
 s=run("print(chr(10)+'__JSON__'+json.dumps("+expr+")+'__END__')")
 return json.loads(s.rsplit('__JSON__',1)[1].split('__END__')[0])
def command(text):
 response=get('check_exchange('+repr(text)+')')
 records.append({'command':text,'response':response})
 print(text+' -> '+str(response),flush=True)
 if str(response).startswith(('ERR:','NG:')):errors.append(text+': '+str(response))
 return response
try:
 t=SerialTransport('COM14',timeout=2)
 for attempt in range(3):
  try:t.enter_raw_repl(soft_reset=False);break
  except Exception:
   if attempt==2:raise
   time.sleep(1)
 run("import sys,machine,binascii,json\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is not None")
 resume=True
 run("assert not app._comm_busy()\nassert app.protocol is not None\nassert app.server is None or not app.server.has_work(), 'ATE request pending; no diagnostics injected'")
 result['before_runtime']=get("{'trial':app.logger.trial_id,'active':app.logger.active,'test_running':app.logger.test_running,'sd_status':app.logger.sd_status}")
 run("saved_check_server=app.server\nsaved_check_transact=app.protocol.transact\napp.server=None\ncheck_product_commands=[]\ndef check_transact(command,*args,**kwargs):\n assert command=='D5','Only product read D5 permitted'\n check_product_commands.append(command)\n return saved_check_transact(command,*args,**kwargs)\napp.protocol.transact=check_transact\ndef check_exchange(text):\n response=app.execute_ate_line(text)\n started=app.clock.ticks_ms()\n while response is None:\n  app._service_external()\n  response=app.take_external_response()\n  if app.clock.ticks_ms()-started>16000:raise RuntimeError('External response deadline')\n  if response is None:machine.idle()\n app.service_once()\n return response")
 detached=True
 command('*IDN?')
 command('PICO_SELF_CHECK?')
 command('COMM_STATUS?')
 if not result['before_runtime']['active'] and not result['before_runtime']['test_running']:
  if command('TEST_START')=='OK':own_trial=True
 result['trial_id']=get('app.logger.trial_id')
 if command('INFO_REFRESH')=='OK':
  result['product_fw']=command('FW_REV?')
  result['product_serial']=command('UNIT_SERIAL?')
 host=command('HOST_INFO? METER')
 if host.startswith('OK:HOST_INFO:'):
  result['meter_query_response']=command('EXT_QUERY 2500 R?')
 result['product_commands']=get('check_product_commands')
 if own_trial:
  command('TEST_END')
  own_trial=False
  try:
   path=get('app.logger.sd_sink.root+"/"+app.logger.sd_sink.bank+"/"+app.logger.last_test_filename')
   (out/'SD_Communication_Log.csv').write_bytes(t.fs_readfile(path))
   result['sd_log_path']=path
  except Exception as error:errors.append('SD log capture: '+repr(error))
 command('PICO_SELF_CHECK?')
 result['comm_status']=command('COMM_STATUS?')
 result['sd_status']=command('SD_STATUS?')
 result['log_drop_count']=command('LOG_DROP_COUNT?')
 result['uart_presence']=get("{'ate_uart':app.ate_uart is not None,'nf55_uart':app.nf55_uart is not None,'qr_transport':app.qr_write.transport is not None}")
 result['status']='PASS' if not errors else 'ISSUES_DETECTED'
except Exception as error:
 errors.append(repr(error));result['status']='CHECK_FAILED';result['traceback']=traceback.format_exc()
 print('CHECK_ERROR '+repr(error),flush=True)
finally:
 if t is not None:
  try:
   if detached:
    try:
     if own_trial:run("assert app.execute_ate_line('TEST_END')=='OK'")
     run('app.protocol.transact=saved_check_transact\napp.server=saved_check_server')
    except Exception as error:errors.append('restore: '+repr(error))
   if resume:
    t.exec_raw_no_follow('app.run()')
    result['app_resumed']=True
  finally:t.close()
 result.update(commands=records,errors=errors,port_closed=True)
 if errors and result['status']=='PASS':result['status']='ISSUES_DETECTED'
 (out/'Result_Rev0.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps({key:value for key,value in result.items() if key not in ('commands','traceback')},ensure_ascii=False,indent=2),flush=True)
