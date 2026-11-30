"""電源OFF/ONをPCで待ち、起動直後のATE原文を取得。FW/リセット操作なし。"""
import argparse,datetime,json,time
from pathlib import Path
import serial,serial.tools.list_ports
p=argparse.ArgumentParser();p.add_argument('--round',type=int,default=1);p.add_argument('--early-query',action='store_true');p.add_argument('--initial-timeout-ms',type=int,default=2500);args=p.parse_args()
assert 1<=args.initial_timeout_ms<=10000
case=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico/docs/QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Startup_RootCause_20261130_Rev0')
case.mkdir(exist_ok=True)
out=case/('Cold_Start_R'+str(args.round)+'_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'.json')
result={'status':'STARTING','round':args.round,'early_query':args.early_query,'initial_timeout_ms':args.initial_timeout_ms,'events':[],'reset_sent':False,'product_commands_sent':False};started=time.monotonic()
def save():out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
def event(kind,**fields):result['events'].append({'seconds':round(time.monotonic()-started,3),'kind':kind,**fields});save()
def parent_present():return any((p.serial_number or '').upper()=='2D35A1E11AC125E3' for p in serial.tools.list_ports.comports())
port=None;buffer=bytearray()
def query(command,timeout,expected):
 tx=command.encode('ascii')+b'\r';port.write(tx);port.flush();event('TX',command=command,hex=tx.hex())
 deadline=time.monotonic()+timeout
 while time.monotonic()<deadline:
  raw=port.read(max(1,port.in_waiting))
  if raw:buffer.extend(raw);event('RX_CHUNK',hex=raw.hex())
  while 13 in buffer or 10 in buffer:
   index=min(i for i,c in enumerate(buffer) if c in (10,13));line=bytes(buffer[:index]);del buffer[:index+1]
   if not line:continue
   reply=line.decode('ascii','replace');event('REPLY',command=command,reply=reply)
   if reply.startswith(expected) or reply.startswith('ERR:'):return reply
 event('NO_MATCHING_REPLY',command=command,partial_hex=bytes(buffer).hex());return None
try:
 port=serial.Serial('COM7',57600,timeout=.05,write_timeout=.5)
 assert parent_present(),'Expected parent COM14 not present'
 result['baseline']=query('HOST_INFO? METER',2,('OK:HOST_INFO:','OK:HOST_RESET_DONE:'))
 result['status']='WAITING_POWER_OFF';event('WAITING_POWER_OFF')
 print('CAPTURE_READY_POWER_OFF_AND_ON_NOW '+str(out),flush=True)
 deadline=time.monotonic()+180
 while parent_present():
  if time.monotonic()>deadline:raise TimeoutError('No parent USB disappearance within 180s')
  time.sleep(.2)
 event('PARENT_USB_DISAPPEARED');result['status']='WAITING_POWER_ON';save();print('POWER_OFF_DETECTED',flush=True)
 deadline=time.monotonic()+180
 while not parent_present():
  if time.monotonic()>deadline:raise TimeoutError('No parent USB return within 180s')
  time.sleep(.2)
 event('PARENT_USB_RETURNED');result['status']='CHECKING_STARTUP';save();print('POWER_ON_DETECTED_CHECKING_ATE',flush=True)
 if args.early_query:
  for attempt in range(1,21):
   identity=query('*IDN?',1.5,'NF55G_PICO_FIXTURE,')
   if identity and identity.startswith('NF55G_PICO_FIXTURE,'):break
  else:raise TimeoutError('Parent ATE not ready within bounded attempts')
  result['initial_idn']=query('EXT_QUERY '+str(args.initial_timeout_ms)+' *IDN?',args.initial_timeout_ms/1000+1,'OK:EXT_RX:')
  initial=result['initial_idn'] or ''
  if not (initial.startswith('OK:EXT_RX:') or initial in ('ERR:EXT_TIMEOUT:AMBIGUOUS=0','ERR:EXT_LINK_NOT_READY:AMBIGUOUS=0')):
   raise RuntimeError('Initial DMM query failed outside unsent startup wait: '+initial)
 for attempt in range(1,21):
  reply=query('HOST_INFO? METER',1.5,('OK:HOST_INFO:','OK:HOST_RESET_DONE:'))
  result['last_host_info']=reply
  if reply and reply.startswith('OK:') and reply.endswith(':READY'):break
  if reply and (reply.endswith(':FAULT') or reply.startswith('ERR:')):
   result['status']='STARTUP_HOST_ERROR';break
  time.sleep(.1)
 else:result['status']='STARTUP_NOT_READY'
 if result['status']=='CHECKING_STARTUP':
  result['idn']=result.get('initial_idn') if (result.get('initial_idn') or '').startswith('OK:EXT_RX:') else query('EXT_QUERY 2500 *IDN?',3.5,'OK:EXT_RX:')
  if result['idn'] and result['idn'].startswith('OK:EXT_RX:'):
   result['f']=query('EXT_QUERY 2500 F?',3.5,'OK:EXT_RX:')
   result['status']='PASS' if result['f']=='OK:EXT_RX:5:4630310D0A' else 'STARTUP_DMM_ERROR'
  else:result['status']='STARTUP_DMM_ERROR'
 if result['status']!='PASS':result['after_error_host_info']=query('HOST_INFO? METER',2,('OK:HOST_INFO:','OK:HOST_RESET_DONE:'))
except Exception as exc:
 result.update(status='STOPPED',error=repr(exc))
finally:
 if port:port.close()
 result['port_released']=True;save()
print(json.dumps({'file':str(out),**{k:v for k,v in result.items() if k!='events'}},ensure_ascii=False,indent=2),flush=True)
if result['status']!='PASS':raise SystemExit(1)
