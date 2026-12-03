"""AR_READ直近AD参考表示を配置。実機RAM隔離Mockで検証し製品指令は送信しない。"""
import argparse, hashlib, json, time, zipfile
from pathlib import Path
from mpremote.transport_serial import SerialTransport

BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
OUT=BASE/'Deployment_Rev1'
UID='2d35a1e11ac125e3'
REV='NF55G_Pico_20261202_AR_calc_reference_Rev0'
STAGE='/_ar_calc_reference_stage_20261202_rev0'
BACKUP='/_ar_calc_reference_before_20261202_rev0'
TARGETS=['/src/calibration_write.py','/src/command_parser.py','/src/main.py']
HEADER="""import os,sys,machine,binascii,json,hashlib,gc
assert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'
def digest(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  while True:
   b=f.read(512)
   if not b:break
   h.update(b)
 return binascii.hexlify(h.digest()).decode()
def exists(path):
 try:os.stat(path);return True
 except OSError as e:
  if e.args[0]==2:return False
  raise
"""
sha=lambda b:hashlib.sha256(b).hexdigest()
def save(name,obj):
 (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

def main():
 action=argparse.ArgumentParser();action.add_argument('action',choices=['prepare','apply','verify']);args=action.parse_args()
 if args.action=='prepare':OUT.mkdir(exist_ok=False)
 assert OUT.is_dir()
 archive=BASE/(REV+'.zip')
 assert sha(archive.read_bytes())=='9b32beb89da6f535db18b7b39390059ca7791d3454b85a51ebd48745d1811d0d'
 with zipfile.ZipFile(archive) as z:
  assert z.testzip() is None
  release=json.loads(z.read('manifest.json'))
  payload={p:z.read('payload'+p) for p in TARGETS}
  snapshot={'/'+e['path']:e['sha256'] for e in release['source_snapshot']}
 for p,data in payload.items():assert sha(data)==snapshot[p]
 from serial.tools import list_ports
 ports=[p.device for p in list_ports.comports() if (p.serial_number or '').lower()==UID and p.vid==0x2e8a and p.pid==0x0005]
 assert len(ports)==1, 'Expected parent Pico not uniquely detected: '+repr(ports)
 port=ports[0]
 save('Connection.json',{'port':port,'expected_uid':UID})
 t=SerialTransport(port,timeout=2)
 resume=False
 reset_needed=False
 def run(code):
  out,err=t.exec_raw(code,timeout=45)
  with (OUT/(args.action+'_operations.jsonl')).open('a',encoding='utf-8') as log:
   log.write(json.dumps({'code':code,'stdout':out.decode('utf-8','replace'),'stderr':err.decode('utf-8','replace')},ensure_ascii=False)+'\n')
  if err:raise RuntimeError(err.decode('utf-8','replace'))
  return out.decode('utf-8','replace')
 def get(expr):
  s=run("print('__JSON__'+json.dumps("+expr+")+'__END__')")
  return json.loads(s.rsplit('__JSON__',1)[1].split('__END__')[0])
 try:
  t.enter_raw_repl(soft_reset=False)
  run(HEADER+"\napp=getattr(sys.modules.get('src.main'),'active_app',None)")
  resume=get('app is not None')
  if args.action=='prepare':
   state=get("{'app_present':app is not None,'trial':app.logger.trial_id if app else None,'active':app.logger.active if app else None,'test_running':app.logger.test_running if app else None,'queue':len(app.logger.queue) if app else None,'comm_busy':app._comm_busy() if app else None,'sd_status':app.logger.sd_status if app else None,'drop':app.logger.drop_count if app else None,'server_tx':bool(app.server.tx) if app and app.server else None,'server_pending':len(app.server.pending) if app and app.server else None}")
   save('Before_Runtime.json',state)
   run("assert app is not None and not app._comm_busy()\nassert not app.server.tx and not app.server.pending\nif app.logger.active or app.logger.test_running:\n assert app.execute_ate_line('TEST_END')=='OK'\nassert not app.logger.active and not app.logger.test_running\nassert app.logger.sd_sink.file is None")
   save('Trial_Close.json',{'trial':state['trial'],'closed_for_update':state['active'] or state['test_running'],'response':'OK' if state['active'] or state['test_running'] else 'already idle','product_commands_sent':False})
   run('assert app is not None\nassert not app._comm_busy() and not app.logger.active and not app.logger.test_running\nassert not app.logger.queue\nassert not app.server.tx and not app.server.pending')
   paths=get("['/src/'+n for n in os.listdir('/src') if n.endswith(('.py','.mpy'))]+['/'+n for n in os.listdir('/') if n.endswith(('.py','.mpy')) and not os.stat('/'+n)[0]&0x4000]")
   before=get('{p:digest(p) for p in '+repr(paths)+'}')
   for p in paths:
    data=t.fs_readfile(p);assert sha(data)==before[p]
    dest=OUT/'backup'/p.lstrip('/');dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
   assert before==get('{p:digest(p) for p in '+repr(paths)+'}')
   expected=dict(before)
   for p,data in payload.items():
    dest=OUT/'payload'/p.lstrip('/');dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data);expected[p]=sha(data)
   diffs={p:{'device':h,'snapshot':snapshot.get(p)} for p,h in before.items() if snapshot.get(p)!=h and p not in TARGETS and p!='/src/config.py'}
   record={'uid':UID,'port':port,'release':REV,'before':before,'expected':expected,'state':state,'dependency_differences':diffs,'config_preserved':True,'product_commands_sent':False}
   save('Preparation.json',record)
   print(json.dumps({'prepared':True,'files':len(before),'state':state,'dependency_differences':diffs},ensure_ascii=False,indent=2),flush=True)
   return
  prep=json.loads((OUT/'Preparation.json').read_text(encoding='utf-8'))
  if args.action=='apply':
   assert not (OUT/'Applied.json').exists()
   assert all(prep['before'][e['target']]==e['expected_before_sha256'] for e in release['payload']), 'Unexpected currently deployed target'
   assert set(snapshot).issubset(prep['before']), 'Missing application files'
   assert all(info['snapshot'] is None and not p.startswith('/src/') for p,info in prep['dependency_differences'].items()), 'Changed application dependency'
   save('Dependency_Review.json',{'application_files_matched_except_config_and_three_update_targets':True,'preserved_extra_root_files':list(prep['dependency_differences']),'preserved_total_files':len(prep['before'])})
   run('assert app is not None\nassert not app._comm_busy() and not app.logger.active and not app.logger.test_running\nassert not app.logger.queue\nassert not app.server.tx and not app.server.pending')
   assert get('{p:digest(p) for p in '+repr(list(prep['before']))+'}')==prep['before']
   t.enter_raw_repl(soft_reset=True);resume=False;reset_needed=True;run(HEADER)
   assert get('{p:digest(p) for p in '+repr(list(prep['before']))+'}')==prep['before']
   run('assert not exists('+repr(STAGE)+') and not exists('+repr(BACKUP)+')\nos.mkdir('+repr(STAGE)+');os.mkdir('+repr(STAGE+'/src')+')\nos.mkdir('+repr(BACKUP)+');os.mkdir('+repr(BACKUP+'/src')+')')
   for p,data in payload.items():
    t.fs_writefile(STAGE+p,data)
    run('assert digest('+repr(STAGE+p)+')=='+repr(sha(data))+'\ngc.collect()\nwith open('+repr(STAGE+p)+',"rb") as f: compile(f.read(),'+repr(p)+',"exec")')
   # 新モジュールをstageから単独読込みし、切替え前に実MicroPythonの整数演算を確認する。
   run('sys.path.insert(0,'+repr(STAGE+'/src')+');sys.path.insert(1,"/src")\nimport calibration_write as staged_write\nassert staged_write.ad_calculated_reply(b"4448E230")=="803.5341796875"\nassert staged_write.ad_calculated_reply(b"45F83C38")=="7943.52734375"\nassert binascii.hexlify(staged_write.encode_ad_value("0.8170"))==b"3f5126e9"\ngc.collect()')
   swap='before='+repr(prep['before'])+'\nafter='+repr({p:sha(b) for p,b in payload.items()})+'\nstage='+repr(STAGE)+'\nbackup='+repr(BACKUP)+"""
for p in before:assert digest(p)==before[p]
saved=[];installed=[]
try:
 for p in after:
  os.rename(p,backup+p);saved.append(p)
  os.rename(stage+p,p);installed.append(p)
  assert digest(p)==after[p]
except Exception:
 for p in reversed(installed):os.rename(p,stage+p)
 for p in reversed(saved):os.rename(backup+p,p)
 raise
if hasattr(os,'sync'):os.sync()
"""
   run(swap)
   for p,data in payload.items():
    b=t.fs_readfile(p);assert b==data
    dest=OUT/'readback'/p.lstrip('/');dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
   hashes=get('{p:digest(p) for p in '+repr(list(prep['expected']))+'}')
   assert hashes==prep['expected']
   save('Applied.json',{'status':'WRITTEN_READBACK_VERIFIED','hashes':hashes,'device_backup':BACKUP,'files_written':TARGETS,'config_preserved':True,'product_commands_sent':False})
   t.exec_raw_no_follow('import machine;machine.reset()')
   reset_needed=False
   print('THREE_FILES_WRITTEN_AND_ALL_HASHES_VERIFIED; RESET_SUBMITTED',flush=True)
   return
  if args.action=='verify':
   assert (OUT/'Applied.json').exists()
   assert resume,'Normal startup did not create active_app'
   run('assert not app._comm_busy() and not app.logger.active and not app.logger.test_running')
   hashes=get('{p:digest(p) for p in '+repr(list(prep['expected']))+'}')
   assert hashes==prep['expected']
   run("from src.calibration_write import ad_calculated_reply,encode_ad_value,SampleCalibrationWrite\nfrom src.calibration_measurement import CalibrationMeasurements,MeasurementError\nfrom src.calibration_acquisition import measurement_reply\nfrom src.models import TransactionResult\nfrom src.ate_server import ATEServer\nfrom src.frame import build_frame\nfrom src import config\nassert config.CALIBRATION_SAMPLE_ENABLED is True\nassert binascii.hexlify(encode_ad_value('0.8170'))==b'3f5126e9'\nassert config.T2_AR_MS==100\nclass ProbeCache:\n def __init__(self):self.invalidated=[]\n def get(self,name):return {'FW_REV':'S1.14B','UNIT_SERIAL':'000001'}\n def invalidate_many(self,names):self.invalidated.append(names)\nclass ProbeMeasurements:\n def discard(self,*args):return False\n def latest_token(self,*args):raise MeasurementError('MEASUREMENT_INVALID')\nclass ProbeLogger:\n active=True\n test_running=True\n def __init__(self):self.rows=[]\n def log(self,**row):self.rows.append(row)\nclass ProbeProtocol:\n def __init__(self):self.calc=b'4448E230';self.calls=[]\n def transact(self,cmd,data,**kwargs):\n  assert cmd=='AD' and data==b'423F5126E9'\n  assert kwargs['allow_command_retry'] is False and kwargs['t2_ms']==1000\n  self.calls.append((cmd,data))\n  response=b'420003D1'+self.calc\n  return TransactionResult(True,'AD',response_data=response,raw_response=build_frame('AD',response))\nclass ProbeUART:\n def __init__(self):self.tx=b''\n def write(self,data):self.tx+=data[:1];return 1\n def any(self):return 0\n def read(self,n):return b''\nprobe_protocol=ProbeProtocol();probe_cache=ProbeCache();probe_logger=ProbeLogger()\nprobe=SampleCalibrationWrite(ProbeMeasurements(),probe_protocol,probe_cache,probe_logger)\nprobe_cases=[(b'444983FB','806.06219482421875'),(b'44EC2BFD','1889.3746337890625'),(b'45F89CEC','7955.615234375'),(b'459A4B9D','4937.45166015625'),(b'472AE41E','43748.1171875'),(b'80000000','-0.0')]\nprobe_results=[]\nfor raw,wanted in probe_cases:\n probe_protocol.calc=raw\n reply=probe.execute('AD_DIRECT',('BATT_CHG','B','0.8170'))\n assert reply==wanted\n assert probe.readback('BATT_CHG','B')==wanted\n assert len(probe_protocol.calls)==len(probe_results)+1\n uart=ProbeUART();server=ATEServer(uart);server.reply(reply)\n while server.tx:server.flush_reply()\n assert uart.tx==wanted.encode()+bytes((13,))\n probe_results.append(reply)\nfor bad in (b'7F800000',b'7FC00001',b'4(*444-+'):\n probe_protocol.calc=bad\n assert probe.execute('AD_DIRECT',('BATT_CHG','B','0.8170'))=='ERR:AD_WRITE_RESPONSE:AMBIGUOUS=1'\n assert 'ambiguous=1' in probe_logger.rows[-1]['detail']\nassert len(probe_protocol.calls)==9\nassert probe_logger.rows[0]['raw_hex']==binascii.hexlify(build_frame('AD',b'420003D1444983FB')).decode()\nassert 'CALC_RAW=444983FB' in probe_logger.rows[0]['detail']\nassert probe_logger.rows[1]['event']=='CALC_REFERENCE'\nassert 'source=LAST_AD_RESPONSE' in probe_logger.rows[1]['detail']\nassert 'NF55G_TX=0' in probe_logger.rows[1]['detail']\nassert probe.readback('BATT_CHG','B')=='ERR:AR_CALC_UNAVAILABLE'\nprobe.reset()\nassert probe.readback('BATT_CHG','B')=='ERR:AR_CALC_UNAVAILABLE'\nfrom src.command_parser import parse_ate_command\nassert parse_ate_command('AR_READ_BATT_CHG B').name=='AR_READ'\nassert parse_ate_command('AR_NF_READ_BATT_CHG B').name=='AR_NF_READ'\nmeasure=CalibrationMeasurements();measure.start_trial();token=measure.begin('BATT_CHG','B');measure.complete(token,b'raw','-0.8170','mV')\nassert measurement_reply(measure,token)=='0.8170'\nfrom src.calibration_write import ar_reference_reply\nassert ar_reference_reply('00000007')=='7'\nprint('ISOLATED_MICROPYTHON_MOCK_AND_ATE_BYTES_OK')\n")
   state=get("{'uid':binascii.hexlify(machine.unique_id()).decode(),'idn':app.execute_ate_line('*IDN?'),'sd_status':app.logger.sd_status,'drop':app.logger.drop_count,'active':app.logger.active,'test_running':app.logger.test_running,'comm_busy':app._comm_busy(),'calibration_enabled':config.CALIBRATION_SAMPLE_ENABLED,'serial_check_enabled':config.CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED,'terminator':config.ATE_RESPONSE_TERMINATOR}")
   record={'status':'REBOOT_HASH_AND_RAM_CHECK_VERIFIED','uid':UID,'port':port,'release':REV,'hashes':hashes,'state':state,'config_preserved':True,'ram_checks_passed':True,'ram_numeric_results':get('probe_results'),'isolated_mock_transactions':9,'product_commands_sent':False}
   run("for _probe_name in ('probe','probe_protocol','probe_cache','probe_logger','probe_cases','probe_results','uart','server','measure','token','ProbeCache','ProbeMeasurements','ProbeLogger','ProbeProtocol','ProbeUART'):\n globals().pop(_probe_name,None)\ngc.collect()")
   save('Verification.json',record);print(json.dumps({k:v for k,v in record.items() if k!='hashes'},ensure_ascii=False,indent=2),flush=True)
 finally:
  try:
   if resume:
    t.exec_raw_no_follow('app.run()')
    time.sleep(1)
    data=t.serial.read(t.serial.in_waiting)
    (OUT/(args.action+'_resume_output.bin')).write_bytes(data)
    if b'Traceback' in data:raise RuntimeError(data.decode('utf-8','replace'))
   elif reset_needed:
    t.exec_raw_no_follow('import machine;machine.reset()')
  finally:
   t.close()
   save(args.action+'_Session_Closed.json',{'app_resume_submitted':resume,'reset_on_error':reset_needed,'port_closed':True})
if __name__=='__main__':main()
