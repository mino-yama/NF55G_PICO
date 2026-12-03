"""配置済みAD_READで全10点のATE共通入口の返却を記録する。製品書込みなし。"""
import hashlib,json,time
from pathlib import Path
from datetime import datetime,timezone,timedelta
from serial.tools import list_ports
from mpremote.transport_serial import SerialTransport
BASE=Path(__file__).resolve().parent
OUT=BASE/('Read_All_'+datetime.now(timezone(timedelta(hours=9))).strftime('%Y%m%d_%H%M%S'))
OUT.mkdir()
UID='2d35a1e11ac125e3'
ports=[p.device for p in list_ports.comports() if (p.serial_number or '').lower()==UID]
assert len(ports)==1,repr(ports)
t=SerialTransport(ports[0],timeout=2);resume=False
record={'results':{},'product_write_sent':False,'trial_changed':False,'soft_reset':False}
def run(code):
 out,err=t.exec_raw(code,timeout=15)
 with (OUT/'Operations.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps({'code':code,'stdout':out.decode('utf-8','replace'),'stderr':err.decode('utf-8','replace')},ensure_ascii=False)+'\n')
 if err:raise RuntimeError(err.decode('utf-8','replace'))
 return out.decode('utf-8','replace')
def get(expr):
 s=run("print('__JSON__'+json.dumps("+expr+")+'__END__')")
 return json.loads(s.rsplit('__JSON__',1)[1].split('__END__')[0])
try:
 t.enter_raw_repl(soft_reset=False)
 run("import sys,machine,binascii,json,hashlib\nassert binascii.hexlify(machine.unique_id()).decode()=='"+UID+"'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is not None")
 resume=True
 for name in ('calibration_write.py','command_parser.py','main.py'):
  expected=hashlib.sha256((BASE/'Deployment_Rev0/readback/src'/name).read_bytes()).hexdigest()
  assert get("binascii.hexlify(hashlib.sha256(open('/src/"+name+"','rb').read()).digest()).decode()")==expected
 record['state']=get("{'trial':app.logger.trial_id,'active':app.logger.active,'test_running':app.logger.test_running,'busy':app._comm_busy(),'ate_tx':bool(app.server.tx),'ate_pending':len(app.server.pending),'references':{str(k):v['value'] for k,v in app.calibration_write.calculated.items()}}")
 assert not record['state']['busy'] and not record['state']['ate_tx'] and not record['state']['ate_pending']
 for target in ('DISCHG_I','BATT_V','ACDC12V_V','BATT_CHG','12VOUT_V'):
  for point in ('A','B'):
   command='AD_READ_'+target+' '+point
   record['results'][command]=get('app.execute_ate_line('+repr(command)+')')
 record['status']='completed'
except Exception as e:
 record['status']='error';record['error']=repr(e)
finally:
 try:
  if resume:
   t.exec_raw_no_follow('app.run()');time.sleep(.3)
   b=t.serial.read(t.serial.in_waiting);(OUT/'Resume.bin').write_bytes(b)
   record['app_resume_submitted']=True;record['resume_traceback']=b'Traceback' in b
 finally:
  t.close();record['port_closed']=True
  (OUT/'Result.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
  lines=['# AD_READ 全10点確認','','PicoのATE共通入口から得た実返却文字列。実ATE線上の受信試験ではない。校正書込み・試行操作なし。','','|コマンド|ATEへの戻り値|','|---|---|']
  lines+=['|`'+k+'`|`'+v+'`|' for k,v in record['results'].items()]
  (OUT/'Result.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
  print(json.dumps({'folder':str(OUT),**record},ensure_ascii=False,indent=2))
