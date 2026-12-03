"""AR_READ全10点を共通ATE入口で実行。必要なら読出し専用の確認試行を作る。"""
import hashlib,json,time
from pathlib import Path
from datetime import datetime,timezone,timedelta
from serial.tools import list_ports
from mpremote.transport_serial import SerialTransport
BASE=Path(__file__).resolve().parent
OUT=BASE/('AR_Read_All_'+datetime.now(timezone(timedelta(hours=9))).strftime('%Y%m%d_%H%M%S'))
OUT.mkdir()
UID='2d35a1e11ac125e3'
ports=[p.device for p in list_ports.comports() if (p.serial_number or '').lower()==UID]
assert len(ports)==1,repr(ports)
t=SerialTransport(ports[0],timeout=2);resume=False;created=False
record={'results':{},'product_write_sent':False,'soft_reset':False,'setup':{}}
STATE="{'trial':app.logger.trial_id,'active':app.logger.active,'test_running':app.logger.test_running,'busy':app._comm_busy(),'ate_tx':bool(app.server.tx),'ate_pending':len(app.server.pending),'sd':app.logger.sd_status,'drop':app.logger.drop_count}"
def run(code):
 out,err=t.exec_raw(code,timeout=20)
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
 state=record['state_before']=get(STATE)
 assert not state['busy'] and not state['ate_tx'] and not state['ate_pending']
 if not state['active'] and not state['test_running']:
  reply=get("app.execute_ate_line('TEST_START')")
  record['setup']['TEST_START']=reply
  created=reply=='OK'
  assert created,'Cannot start read-only verification trial'
  record['verification_trial']=get('app.logger.trial_id')
 elif not (state['active'] and state['test_running']):
  raise RuntimeError('Inconsistent trial state; not changing it')
 record['setup']['INFO_REFRESH']=get("app.execute_ate_line('INFO_REFRESH')")
 assert record['setup']['INFO_REFRESH']=='OK','Product info acquisition failed'
 record['identity']=get("app.cache.get('INFO')")
 assert get('app.calibration_write._identity_allowed()'),'Product identity not allowed'
 for target in ('DISCHG_I','BATT_V','ACDC12V_V','BATT_CHG','12VOUT_V'):
  for point in ('A','B'):
   command='AR_READ_'+target+' '+point
   record['results'][command]=get('app.execute_ate_line('+repr(command)+')')
 record['status']='all_10_success' if all(not str(v).startswith('ERR:') for v in record['results'].values()) else 'completed_with_errors'
except Exception as e:
 record['status']='error';record['error']=repr(e)
finally:
 try:
  if resume:
   if created:
    record['setup']['TEST_END']=get("app.execute_ate_line('TEST_END')")
   record['state_after']=get(STATE)
   t.exec_raw_no_follow('app.run()');time.sleep(.5)
   b=t.serial.read(t.serial.in_waiting);(OUT/'Resume.bin').write_bytes(b)
   record['app_resume_submitted']=True;record['resume_traceback']=b'Traceback' in b
 finally:
  t.close();record['port_closed']=True
  (OUT/'Result.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
  lines=['# AR_READ 全10点の実行結果','','PicoのATE共通入口から得た返却文字列。各AR_READは実NF55G ARを送信。実ATE線上の受信試験とは区別する。校正書込みなし。','','|コマンド|ATEへの戻り値|','|---|---|']
  lines+=['|`'+k+'`|`'+v+'`|' for k,v in record['results'].items()]
  lines+=['','実行状態：'+record.get('status','unknown'),'','準備/終了：`'+json.dumps(record['setup'],ensure_ascii=False)+'`','', 'AR補正REFは整数HEXを小数点付き十進数で表記。製品応答にない小数桁を復元しない。']
  (OUT/'Result.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
  print(json.dumps({'folder':str(OUT),**record},ensure_ascii=False,indent=2))
