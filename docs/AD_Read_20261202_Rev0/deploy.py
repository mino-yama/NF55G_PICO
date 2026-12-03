"""AD_READ追加3件を親Picoへ配置。製品コマンドは送らない。"""
import hashlib,json,time,zipfile,argparse
from pathlib import Path
from serial.tools import list_ports
from mpremote.transport_serial import SerialTransport
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
OUT=BASE/'Deployment_Rev0'
UID='2d35a1e11ac125e3'
REV='NF55G_Pico_20261202_AD_read_Rev0'
STAGE='/_ad_read_stage_20261202_rev0'
BACKUP='/_ad_read_before_20261202_rev0'
HEADER="""import os,sys,machine,binascii,json,hashlib,gc
assert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'
def digest(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  while True:
   b=f.read(512)
   if not b:break
   h.update(b)
 return binascii.hexlify(h.digest()).decode()
def exists(p):
 try:os.stat(p);return True
 except OSError as e:
  if e.args[0]==2:return False
  raise
app=getattr(sys.modules.get('src.main'),'active_app',None)
assert app is not None
"""
STATE="{'active':app.logger.active,'test_running':app.logger.test_running,'trial':app.logger.trial_id,'busy':app._comm_busy(),'ate_pending':len(app.server.pending),'ate_tx':bool(app.server.tx),'queue':len(app.logger.queue),'sd':app.logger.sd_status,'drop':app.logger.drop_count}"
def save(n,v):(OUT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
 p=argparse.ArgumentParser();p.add_argument('action',choices=['apply','verify']);action=p.parse_args().action
 if action=='apply':OUT.mkdir(exist_ok=False)
 archive=BASE/(REV+'.zip')
 assert hashlib.sha256(archive.read_bytes()).hexdigest()==(BASE/'Archive_SHA256.txt').read_text().split()[0]
 with zipfile.ZipFile(archive) as z:
  assert z.testzip() is None
  m=json.loads(z.read('Manifest.json'))
  payload={'/'+n:z.read('payload/'+n) for n in m['payload']}
  for n,b in payload.items():assert hashlib.sha256(b).hexdigest()==m['files']['payload'+n]
  snapshot={('/'+n[len('source_snapshot/'):]):h for n,h in m['files'].items() if n.startswith('source_snapshot/')}
 ports=[p.device for p in list_ports.comports() if (p.serial_number or '').lower()==UID]
 assert len(ports)==1,repr(ports)
 t=SerialTransport(ports[0],timeout=2);resume=False;reset=False
 def run(code):
  out,err=t.exec_raw(code,timeout=30)
  with (OUT/(action+'_operations.jsonl')).open('a',encoding='utf-8') as f:f.write(json.dumps({'code':code,'stdout':out.decode('utf-8','replace'),'stderr':err.decode('utf-8','replace')},ensure_ascii=False)+'\n')
  if err:raise RuntimeError(err.decode('utf-8','replace'))
  return out.decode('utf-8','replace')
 def get(expr):
  text=run("print('__JSON__'+json.dumps("+expr+")+'__END__')")
  return json.loads(text.rsplit('__JSON__',1)[1].split('__END__')[0])
 try:
  t.enter_raw_repl(soft_reset=False);run(HEADER);resume=True
  state=get(STATE);save(action+'_Runtime.json',state)
  assert not state['active'] and not state['test_running'] and not state['busy'] and not state['ate_pending'] and not state['ate_tx'] and not state['queue'],'Not idle; no file changes'
  if action=='apply':
   paths=get("['/src/'+n for n in os.listdir('/src') if n.endswith(('.py','.mpy'))]+['/'+n for n in os.listdir('/') if n.endswith(('.py','.mpy')) and not os.stat('/'+n)[0]&0x4000]")
   before=get('{p:digest(p) for p in '+repr(paths)+'}')
   for name in paths:
    b=t.fs_readfile(name);assert hashlib.sha256(b).hexdigest()==before[name]
    dest=OUT/'backup'/name.lstrip('/');dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
   prior=json.loads((ROOT/'docs/AR_NF_Read_20261202_Rev0/Deployment_Rev0/Verification.json').read_text(encoding='utf-8'))['hashes']
   assert all(before.get(n)==prior[n] for n in payload),'Unexpected target firmware'
   assert all(before.get(n)==h for n,h in snapshot.items() if n not in payload and n!='/src/config.py'),'Dependency differs'
   expected=dict(before);expected.update({n:hashlib.sha256(b).hexdigest() for n,b in payload.items()})
   save('Preparation.json',{'release':REV,'uid':UID,'before':before,'expected':expected,'state':state,'device_backup':BACKUP})
   run('assert not exists('+repr(STAGE)+') and not exists('+repr(BACKUP)+')\nos.mkdir('+repr(STAGE)+');os.mkdir('+repr(STAGE+'/src')+')\nos.mkdir('+repr(BACKUP)+');os.mkdir('+repr(BACKUP+'/src')+')')
   for n,b in payload.items():
    t.fs_writefile(STAGE+n,b)
    run('assert digest('+repr(STAGE+n)+')=='+repr(expected[n])+'\ngc.collect()\nwith open('+repr(STAGE+n)+',"rb") as f:compile(f.read(),'+repr(n)+',"exec")')
   assert get('{p:digest(p) for p in '+repr(paths)+'}')==before
   run('stage='+repr(STAGE)+'\nbackup='+repr(BACKUP)+'\nafter='+repr({n:expected[n] for n in payload})+"""
assert not app._comm_busy() and not app.server.tx and not app.server.pending
saved=[];installed=[]
try:
 for n in after:
  os.rename(n,backup+n);saved.append(n)
  os.rename(stage+n,n);installed.append(n)
  assert digest(n)==after[n]
except Exception:
 for n in reversed(installed):os.rename(n,stage+n)
 for n in reversed(saved):os.rename(backup+n,n)
 raise
if hasattr(os,'sync'):os.sync()
""")
   reset=True
   for n,b in payload.items():
    actual=t.fs_readfile(n);assert actual==b
    dest=OUT/'readback'/n.lstrip('/');dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(actual)
   hashes=get('{p:digest(p) for p in '+repr(paths)+'}');assert hashes==expected
   save('Applied.json',{'hashes':hashes,'files_written':list(payload),'product_commands_sent':False,'config_preserved':True})
   resume=False;t.exec_raw_no_follow('import machine;machine.reset()');reset=False
   print('THREE_FILES_WRITTEN_ALL_HASHES_VERIFIED_RESET_SUBMITTED',flush=True)
  else:
   prep=json.loads((OUT/'Preparation.json').read_text(encoding='utf-8'))
   hashes=get('{p:digest(p) for p in '+repr(list(prep['expected']))+'}');assert hashes==prep['expected']
   run("""from src.calibration_write import SampleCalibrationWrite
from src.command_parser import parse_ate_command
from src.ate_server import ATEServer
class ProbeCache:
 def get(self,n):return {'FW_REV':'S1.14B','UNIT_SERIAL':'000001'}
class ProbeLogger:
 active=True
 test_running=True
 def __init__(self):self.rows=[]
 def log(self,**r):self.rows.append(r)
class ProbeProtocol:
 def transact(self,*a,**k):raise RuntimeError('AD_READ must not send product commands')
class ProbeUART:
 def __init__(self):self.tx=b''
 def write(self,b):self.tx+=b[:1];return 1
 def any(self):return 0
 def read(self,n):return b''
probe=SampleCalibrationWrite(None,ProbeProtocol(),ProbeCache(),ProbeLogger())
probe_results=[]
for target in ('DISCHG_I','BATT_V','ACDC12V_V','BATT_CHG','12VOUT_V'):
 for point in ('A','B'):
  cmd=parse_ate_command('AD_READ_'+target+' '+point)
  assert cmd.name=='AD_READ' and cmd.category=='CALIBRATION_READBACK'
  assert probe.read_calculated(target,point)=='ERR:AD_CALC_UNAVAILABLE'
  probe.calculated[(target,point)]={'value':'806.06219482421875','identity':('S1.14B','000001'),'frame_hex':'','adc':977,'raw':'444983FB','value8':'3F4E147B'}
  reply=probe.read_calculated(target,point)
  assert reply=='806.06219482421875'
  uart=ProbeUART();server=ATEServer(uart);server.reply(reply)
  while server.tx:server.flush_reply()
  assert uart.tx==b'806.06219482421875'+bytes((13,))
  probe_results.append(reply)
assert 'NF55G_TX=0' in probe.logger.rows[-1]['detail']
assert app.execute_ate_line('AD_READ_BATT_CHG B')=='ERR:CAL_NO_ACTIVE_TRIAL'
print('AD_READ_ALL_TEN_NO_TRANSMIT_AND_ATE_CR_OK')
""")
   result={'release':REV,'status':'REBOOT_HASH_AND_RAM_VERIFIED','hashes':hashes,'count':len(hashes),'ram_results':get('probe_results'),'state':get(STATE),'product_commands_sent':False,'config_preserved':True}
   run("for n in ('probe','probe_results','uart','server','ProbeCache','ProbeLogger','ProbeProtocol','ProbeUART'):globals().pop(n,None)\ngc.collect()")
   save('Verification.json',result);print(json.dumps({k:v for k,v in result.items() if k!='hashes'},ensure_ascii=False,indent=2),flush=True)
 finally:
  try:
   if resume:
    t.exec_raw_no_follow('app.run()');time.sleep(.5);b=t.serial.read(t.serial.in_waiting)
    (OUT/(action+'_Resume.bin')).write_bytes(b);assert b'Traceback' not in b,b
   elif reset:t.exec_raw_no_follow('import machine;machine.reset()')
  finally:
   t.close();save(action+'_Session_Closed.json',{'app_resume_submitted':resume,'port_closed':True,'reset_on_error':reset})
if __name__=='__main__':main()
