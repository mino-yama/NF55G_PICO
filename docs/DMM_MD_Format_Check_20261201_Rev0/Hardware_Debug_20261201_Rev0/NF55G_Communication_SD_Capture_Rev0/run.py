"""NF55Gの明示読出し試験をSDへ記録して回収する。製品設定・校正値は変更しない。"""
import json,time,hashlib,traceback,csv,io
from pathlib import Path
from datetime import datetime,timezone,timedelta
from mpremote.transport_serial import SerialTransport
out=Path(__file__).resolve().parent
assert not (out/'Result_Rev0.json').exists()
records=[];errors=[];t=None;resume=False;detached=False;trial_open=False
result={'status':'RUNNING','port':'COM14','uid':'2d35a1e11ac125e3',
        'started_jst':datetime.now(timezone(timedelta(hours=9))).isoformat(),
        'physical_ate_wire_tested':False,'product_write_sent':False,'monitor_started':False}
def run(code):
 a,b=t.exec_raw(code,timeout=45)
 with (out/'operations.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps({'code':code,'stdout':a.decode('utf8','replace'),'stderr':b.decode('utf8','replace')})+'\n')
 if b:raise RuntimeError(b.decode('utf8','replace'))
 return a.decode('utf8','replace')
def get(expr):
 s=run("print(chr(10)+'__JSON__'+json.dumps("+expr+")+'__END__')")
 return json.loads(s.rsplit('__JSON__',1)[1].split('__END__')[0])
def command(text):
 reply=get('comm_sd_exchange('+repr(text)+')')
 records.append({'command':text,'response':reply})
 print(text+' -> '+str(reply),flush=True)
 if str(reply).startswith(('ERR:','NG:')):errors.append(text+': '+str(reply))
 return reply
try:
 t=SerialTransport('COM14',timeout=2)
 for attempt in range(3):
  try:t.enter_raw_repl(soft_reset=False);break
  except Exception:
   if attempt==2:raise
   time.sleep(1)
 run("import sys,machine,binascii,json,os,hashlib\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is not None")
 resume=True
 run("assert not app._comm_busy()\nassert app.protocol is not None\nassert app.server is None or not app.server.has_work(), 'ATE has pending input'")
 result['before_runtime']=get("{'trial':app.logger.trial_id,'active':app.logger.active,'test_running':app.logger.test_running,'sd_status':app.logger.sd_status}")
 run("comm_sd_server=app.server\ncomm_sd_transact=app.protocol.transact\napp.server=None\ncomm_sd_product_commands=[]\ndef comm_sd_read(command,*args,**kwargs):\n assert command in ('D5','D1','D0','AR'),'Only read-only product commands permitted'\n comm_sd_product_commands.append(command)\n return comm_sd_transact(command,*args,**kwargs)\napp.protocol.transact=comm_sd_read\ndef comm_sd_exchange(text):\n reply=app.execute_ate_line(text)\n assert reply is not None, 'Only synchronous diagnostic commands permitted'\n app.service_once()\n return reply")
 detached=True
 if result['before_runtime']['active'] or result['before_runtime']['test_running']:
  assert command('TEST_END')=='OK'
  result['previous_completed_test']=get("{'trial':app.logger.last_test_id,'filename':app.logger.last_test_filename,'sd_status':app.logger.last_test_sd_status,'drop':app.logger.last_test_drop_count}")
 assert command('TEST_START')=='OK'
 trial_open=True
 result['trial_id']=get('app.logger.trial_id')
 assert get("app.logger.active and app.logger.sd_status=='OK'"),'Trial SD logger unavailable'
 command('*IDN?')
 command('PICO_SELF_CHECK?')
 read_sequence=('INFO_REFRESH','STATUS_REFRESH','DATA_REFRESH','AR_READ_BATT_CHG B')
 for index,text in enumerate(read_sequence):
  reply=command(text)
  ok=(reply=='OK') if text!='AR_READ_BATT_CHG B' else (isinstance(reply,str) and reply.isdigit())
  if not ok:
   result['stopped_after']=text
   result['not_issued']=list(read_sequence[index+1:])
   break
  if text=='INFO_REFRESH':
   result['product_fw']=command('FW_REV?')
   result['product_serial']=command('UNIT_SERIAL?')
 result['product_commands']=get('comm_sd_product_commands')
 assert command('TEST_END')=='OK'
 trial_open=False
 result['final_self_check']=command('PICO_SELF_CHECK?')
 result['sd_status']=command('SD_STATUS?')
 result['log_drop_count']=command('LOG_DROP_COUNT?')
 result['comm_status']=command('COMM_STATUS?')
 run("assert not app._comm_busy()\nassert not app.logger.active and not app.logger.test_running\nassert app.logger.sd_sink.file is None\nfrom src.log_filename import log_identity\nsd_inventory=[]\nfor bank in ('BANK_A','BANK_B'):\n directory=app.logger.sd_sink.root+'/'+bank\n try:names=os.listdir(directory)\n except OSError:continue\n for name in names:\n  identity=log_identity(name)\n  if identity and identity[0]=='T':\n   path=directory+'/'+name\n   sd_inventory.append({'path':path,'filename':name,'bank':bank,'trial_number':identity[1],'size':os.stat(path)[6]})\nassert sd_inventory\nsd_latest=max(sd_inventory,key=lambda item:item['trial_number'])\nassert sd_latest['filename']==app.logger.last_test_filename\nassert sd_latest['trial_number']==int(app.logger.last_test_id[1:])\ndef sd_digest(path):\n h=hashlib.sha256()\n with open(path,'rb') as f:\n  while True:\n   chunk=f.read(512)\n   if not chunk:break\n   h.update(chunk)\n return binascii.hexlify(h.digest()).decode()")
 inventory=get('sd_inventory')
 latest=get('sd_latest')
 remote_sha=get('sd_digest(sd_latest["path"])')
 data=t.fs_readfile(latest['path'])
 assert hashlib.sha256(data).hexdigest()==remote_sha
 (out/latest['filename']).write_bytes(data)
 reader=csv.DictReader(io.StringIO(data.decode('utf-8-sig')))
 rows=list(reader)
 assert reader.fieldnames and len(reader.fieldnames)==14
 assert all(None not in row and all(value is not None for value in row.values()) for row in rows)
 assert any(row['category']=='FIXTURE' and row['event']=='TRIAL_START' and result['trial_id'] in row['detail'] for row in rows)
 assert any(row['event']=='TRIAL_END_REQUEST' and result['trial_id'] in row['detail'] for row in rows)
 (out/'SD_File_Inventory_Rev0.json').write_text(json.dumps(inventory,indent=2),encoding='utf8')
 result.update(latest_csv=latest,csv_sha256=remote_sha,csv_records=len(rows),
               csv_retrieved=True,latest_trial_verified=True,
               status='PASS' if not errors else 'COMMUNICATION_ISSUE_CSV_RETRIEVED')
 print('LATEST_SD_CSV_RETRIEVED '+latest['filename'],flush=True)
except Exception as error:
 errors.append(repr(error));result['status']='INCOMPLETE';result['traceback']=traceback.format_exc()
 print('CAPTURE_ERROR '+repr(error),flush=True)
finally:
 if t is not None:
  try:
   if detached:
    try:
     if trial_open:run("assert app.execute_ate_line('TEST_END')=='OK'")
     run('app.protocol.transact=comm_sd_transact\napp.server=comm_sd_server')
    except Exception as error:errors.append('restore: '+repr(error))
   if resume:
    t.exec_raw_no_follow('app.run()')
    result['app_resumed']=True
  finally:t.close()
 result.update(commands=records,errors=errors,port_closed=True)
 (out/'Result_Rev0.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps({key:value for key,value in result.items() if key not in ('commands','traceback')},ensure_ascii=False,indent=2),flush=True)
