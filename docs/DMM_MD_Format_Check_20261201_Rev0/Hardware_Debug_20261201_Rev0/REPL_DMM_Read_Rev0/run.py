"""REPLから共通コマンドで通信確認後、DMMへR?とMD?を送る。設定・校正値は書かない。"""
import json,time,traceback
from pathlib import Path
from decimal import Decimal,InvalidOperation
from datetime import datetime,timezone,timedelta
from mpremote.transport_serial import SerialTransport
out=Path(__file__).resolve().parent
assert not (out/'Result_Rev0.json').exists()
t=None;resume=False;detached=False
records=[];errors=[]
result={'status':'RUNNING','port':'COM14','uid':'2d35a1e11ac125e3',
        'started_jst':datetime.now(timezone(timedelta(hours=9))).isoformat(),
        'product_write_sent':False,'meter_settings_written':False,
        'firmware_written':False,'physical_ate_wire_tested':False,'monitor_started':False}
def run(code):
 a,b=t.exec_raw(code,timeout=50)
 with (out/'operations.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps({'code':code,'stdout':a.decode('utf8','replace'),'stderr':b.decode('utf8','replace')})+'\n')
 if b:raise RuntimeError(b.decode('utf8','replace'))
 return a.decode('utf8','replace')
def get(expr):
 s=run("print(chr(10)+'__DMM_JSON__'+json.dumps("+expr+")+'__DMM_END__')")
 return json.loads(s.rsplit('__DMM_JSON__',1)[1].split('__DMM_END__')[0])
def connect():
 global t
 t=SerialTransport('COM14',timeout=2)
 for attempt in range(3):
  try:t.enter_raw_repl(soft_reset=False);break
  except Exception:
   if attempt==2:raise
   time.sleep(1)
 run("import sys,machine,binascii,json\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\napp=getattr(sys.modules.get('src.main'),'active_app',None)")
def command(text):
 reply=get('repl_dmm_exchange('+repr(text)+')')
 records.append({'command':text,'response':reply})
 print(text+' -> '+str(reply),flush=True)
 if str(reply).startswith(('ERR:','NG:')):errors.append(text+': '+str(reply))
 return reply
def external_bytes(reply):
 assert reply.startswith('OK:EXT_RX:'),reply
 _,_,size,raw=reply.split(':',3)
 value=bytes.fromhex(raw)
 assert len(value)==int(size)
 return value
try:
 connect()
 result['app_present_initially']=get('app is not None')
 if not result['app_present_initially']:
  result['normal_boot_requested']=True
  # raw REPLで止まった初期化を抜け、通常モードでsoft rebootしてmain.pyを実行する。
  t.exit_raw_repl()
  t.serial.write(b'\x04')
  t.close();t=None
  time.sleep(35)
  connect()
 assert get('app is not None'),'Normal fixture application did not start'
 resume=True
 run("assert not app._comm_busy()\nassert app.protocol is not None\nassert app.server is None or not app.server.has_work(), 'ATE input pending'")
 result['runtime']=get("{'trial':app.logger.trial_id,'active':app.logger.active,'test_running':app.logger.test_running,'sd_status':app.logger.sd_status}")
 run("repl_dmm_saved_server=app.server\nrepl_dmm_saved_transact=app.protocol.transact\napp.server=None\nrepl_dmm_nf_commands=[]\ndef repl_dmm_read_only(command,*args,**kwargs):\n assert command=='D5','Only product D5 read permitted'\n repl_dmm_nf_commands.append(command)\n return repl_dmm_saved_transact(command,*args,**kwargs)\napp.protocol.transact=repl_dmm_read_only\ndef repl_dmm_exchange(text):\n reply=app.execute_ate_line(text)\n started=app.clock.ticks_ms()\n while reply is None:\n  app._service_external()\n  reply=app.take_external_response()\n  if app.clock.ticks_ms()-started>16000:raise RuntimeError('External response deadline')\n  if reply is None:machine.idle()\n app.service_once()\n return reply")
 detached=True
 command('*IDN?')
 result['self_check']=command('PICO_SELF_CHECK?')
 result['nf55_info_response']=command('INFO_REFRESH')
 if result['nf55_info_response']=='OK':
  result['product_fw']=command('FW_REV?')
  result['product_serial']=command('UNIT_SERIAL?')
 result['host_info']=command('HOST_INFO? METER')
 range_reply=command('EXT_QUERY 2500 R?')
 if range_reply.startswith('OK:EXT_RX:'):
  result['meter_range_raw']=external_bytes(range_reply).decode('ascii')
 # MD?は現在レンジの値を要求するだけで、R3等の設定コマンドは送らない。
 md_reply=command('EXT_QUERY 4000 MD?')
 if md_reply.startswith('OK:EXT_RX:'):
  raw=external_bytes(md_reply)
  result['dmm_raw_hex']=raw.hex().upper()
  result['dmm_raw_ascii']=raw.decode('ascii')
  text=result['dmm_raw_ascii'].strip()
  try:
   number=Decimal(text)
   if number.is_finite() and abs(number)<Decimal('9E37'):
    result['dmm_numeric_text']=format(number,'f')
    if result.get('meter_range_raw','').strip() in ('R3','R5'):
     result['dmm_volts']=format(number,'f')
     result['dmm_millivolts']=format(number*1000,'f')
   else:result['dmm_value_status']='NONFINITE_OR_OVERRANGE'
  except InvalidOperation:result['dmm_value_status']='NON_NUMERIC_RESPONSE'
 result['comm_status']=command('COMM_STATUS?')
 result['sd_status']=command('SD_STATUS?')
 result['log_drop_count']=command('LOG_DROP_COUNT?')
 result['product_commands']=get('repl_dmm_nf_commands')
 result['status']='PASS' if not errors else 'ISSUES_WITH_RESULTS'
except Exception as error:
 errors.append(repr(error));result['status']='INCOMPLETE';result['traceback']=traceback.format_exc()
 print('READ_ERROR '+repr(error),flush=True)
finally:
 if t is not None:
  try:
   if detached:
    try:run('app.protocol.transact=repl_dmm_saved_transact\napp.server=repl_dmm_saved_server')
    except Exception as error:errors.append('restore: '+repr(error))
   if resume:
    t.exec_raw_no_follow('app.run()')
    result['app_resumed']=True
  finally:t.close()
 result.update(commands=records,errors=errors,port_closed=True)
 (out/'Result_Rev0.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps({key:value for key,value in result.items() if key not in ('commands','traceback')},ensure_ascii=False,indent=2),flush=True)
