"""HOST再起動3回＋初期照会。各コマンドでCOMを解放し、Flashを変更しない。"""
import datetime,json,subprocess,sys,time
from pathlib import Path

stage=Path(__file__).resolve().parent
tag='DMM_Boot_Repeat_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
case=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico/docs/QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0')/tag
case.mkdir()
summary={'status':'RUNNING','test_type':'HOST_NORMAL_RESET_NOT_POWER_CYCLE','cycles':[],'operations':[],'config_changed':False,'product_commands_sent':False}
def save():
 (case/'result.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
def call(action):
 started=time.monotonic()
 proc=subprocess.run([sys.executable,'-B',str(stage/'dmm_runtime_check.py'),action,'--host-id','73AD3A60D10514E9','--output-subdir',tag],capture_output=True,text=True,timeout=7)
 try:data=json.loads(proc.stdout)
 except ValueError:data={'stdout':proc.stdout,'stderr':proc.stderr}
 summary['operations'].append({'action':action,'elapsed_seconds':round(time.monotonic()-started,3),'exit_code':proc.returncode,**data});save()
 if proc.returncode:raise RuntimeError(action+' failed: '+proc.stdout+proc.stderr)
 return data['data']
def boot_wait():
 observations=[];started=time.monotonic();confirmed=False
 while time.monotonic()-started<10:
  data=call('verify');reply=data.get('reply') or ''
  observations.append({'seconds_after_reset_ack':round(time.monotonic()-started,3),'reply':reply,'record':summary['operations'][-1]['record']})
  if reply.startswith('OK:HOST_RESET_DONE:'):confirmed=True
  if reply.startswith(('OK:HOST_RESET_DONE:','OK:HOST_INFO:')) and reply.endswith(':READY'):
   assert confirmed,'New boot nonce not confirmed'
   return observations
  if not reply.startswith(('OK:','ERR:HOST_TIMEOUT','ERR:HOST_RESET_NOT_CONFIRMED')):raise RuntimeError('Unexpected boot reply '+reply)
  time.sleep(.15)
 raise RuntimeError('HOST not READY within 10 seconds')
installed=False
try:
 initial=call('info');installed=True
 assert initial['reply'].startswith('OK:HOST_INFO:73AD3A60D10514E9:') and initial['reply'].endswith(':READY')
 summary['initial']=initial
 for index in range(1,4):
  cycle={'number':index};summary['cycles'].append(cycle);save()
  reset=call('finish_reset');cycle['reset_reply']=reset['reply']
  assert reset['reply'].startswith('OK:HOST_RESET_ACCEPTED:')
  cycle['boot_observations']=boot_wait()
  for action in ('idn','f'):
   data=call(action);reply=data.get('reply') or '';assert reply.startswith('OK:EXT_RX:') and not data['fault']
   _,_,count,hexdata=reply.split(':',3);raw=bytes.fromhex(hexdata);assert len(raw)==int(count)
   cycle[action]={'reply':reply,'decoded':raw.decode('ascii'),'record':summary['operations'][-1]['record']}
   if action=='idn':assert b',7355,' in raw
   else:assert raw==b'F01\r\n'
  cycle['status']='PASS';save();print('BOOT CYCLE '+str(index)+' PASS',flush=True)
 summary['status']='THREE_BOOT_CYCLES_PASS'
except Exception as exc:
 summary['status']='STOPPED';summary['error']=repr(exc)
finally:
 if installed:
  try:
   summary['cleanup_reset']=call('finish_reset')['reply']
   summary['cleanup_boot_observations']=boot_wait()
  except Exception as exc:
   summary['cleanup_error']=repr(exc);summary['status']='CLEANUP_NEEDS_ATTENTION'
  try:summary['close']=call('close')
  except Exception as exc:
   summary['close_error']=repr(exc);summary['status']='CLEANUP_NEEDS_ATTENTION'
 save()
 (case/'dmm_boot_repeat.py').write_bytes(Path(__file__).read_bytes())
 (case/'dmm_runtime_check.py').write_bytes((stage/'dmm_runtime_check.py').read_bytes())
print(json.dumps({'status':summary['status'],'records':str(case),'cycles':[{'number':c['number'],'status':c.get('status'),'ready':c.get('boot_observations'),'idn':c.get('idn',{}).get('decoded'),'f':c.get('f',{}).get('decoded')} for c in summary['cycles']],'error':summary.get('error'),'cleanup_error':summary.get('cleanup_error'),'close_error':summary.get('close_error')},ensure_ascii=False,indent=2),flush=True)
if summary['status']!='THREE_BOOT_CYCLES_PASS':raise SystemExit(1)
