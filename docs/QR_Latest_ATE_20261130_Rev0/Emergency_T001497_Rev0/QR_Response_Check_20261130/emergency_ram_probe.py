"""QR診断用。Flash変更・製品送信なし。待機中にのみRAM記録を準備する。"""
import argparse,ctypes,json,os,threading,time
from pathlib import Path
from short_transport import ShortTransport

ROOT=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
CASE=ROOT/'docs/QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0'
p=argparse.ArgumentParser();p.add_argument('action',choices=['snapshot','install','export','remove','scan','queries']);p.add_argument('--port',default='COM6');p.add_argument('--uid',default='69f7d45962cfdfad');p.add_argument('--output-subdir');args=p.parse_args()
assert args.uid in ('69f7d45962cfdfad','2d35a1e11ac125e3')
if args.output_subdir:
 assert args.output_subdir.replace('_','').isalnum()
 CASE=CASE/args.output_subdir
CASE.mkdir(exist_ok=True)
out=CASE/(args.action+'_'+time.strftime('%Y%m%d_%H%M%S')+'_'+str(time.time_ns())[-9:]+'.json')
header="""import sys,machine,binascii,json,time
a=sys.modules['src.main'].active_app
assert binascii.hexlify(machine.unique_id()).decode()=='69f7d45962cfdfad'
assert a is not None
q=a.qr_write
def snap():
 return {'uid':binascii.hexlify(machine.unique_id()).decode(),'ticks':time.ticks_ms(),'busy':a._comm_busy(),
  'test_running':a.logger.test_running,'logger_active':a.logger.active,'qr_state':q.state,'qr_error':q.error,
  'qr_active':q.active,'ate_pending':len(a.server.pending),'ate_tx_bytes':len(a.server.tx),
  'token':q.token,'host_id':q.host_id.decode() if q.host_id else None,'arm_request_hex':binascii.hexlify(q.arm_request).decode(),
  'arm_discarded':q.arm_discarded,'last_seq':q.last_seq,'ignored':q.ignored,'partial_line_hex':binascii.hexlify(q.line).decode(),
  'qr_transport':str(type(q.transport)),'qr_arm':q.arm_host,'qr_uart_bytes':q.transport.any() if q.transport else None,
  'protocol_state':a.protocol.state,'protocol_states':a.protocol.state_trace,'t1':sys.modules['src.config'].T1_ACK_TIMEOUT_MS,
  'sd_status':a.logger.sd_status if hasattr(a.logger,'sd_status') else None}
"""
install="""
assert not a._comm_busy()
assert not a.server.pending and not a.server.tx
assert q.transport is not None and q.arm_host
assert not hasattr(a,'_qr_emergency_probe')
t=q.transport
d={'started':time.ticks_ms(),'lifetime_ms':300000,'records':[],'errors':[],'rx':bytearray(),'tx':bytearray(),
   'rx_truncated':False,'tx_truncated':False,'expired':False,'before':snap(),
   'original_record':q._record,'original_read':t.read,'original_write':t.write}
a._qr_emergency_probe=d
def detach():
 q._record=d['original_record'];t.read=d['original_read'];t.write=d['original_write'];d['expired']=True
def alive():
 if time.ticks_diff(time.ticks_ms(),d['started'])>=d['lifetime_ms']:
  detach();return False
 return True
def capture_record(line):
 before=q.state
 result=d['original_record'](line)
 kind=-1
 try:kind=int(line[17:19],16)
 except Exception:pass
 item=[time.ticks_ms(),before,q.state,q.error,line.decode('ascii','replace')]
 if len(d['records'])>=128:d['records'].pop(0)
 d['records'].append(item)
 if kind in (7,9,10,13) and len(d['errors'])<32:d['errors'].append(item)
 return result
def capture_read(count=1):
 raw=d['original_read'](count)
 if alive() and raw:
  room=16384-len(d['rx']);d['rx'].extend(raw[:room])
  if len(raw)>room:d['rx_truncated']=True
 return raw
def capture_write(data):
 count=d['original_write'](data)
 if alive() and count:
  room=1024-len(d['tx']);d['tx'].extend(data[:min(count,room)])
  if count>room:d['tx_truncated']=True
 return count
q._record=capture_record;t.read=capture_read;t.write=capture_write
print(json.dumps({'status':'RAM_PROBE_INSTALLED_5_MINUTES','snapshot':snap(),'no_flash_change':True,'product_commands_sent':False}))
"""
export="""
d=getattr(a,'_qr_emergency_probe',None)
if d is None:print(json.dumps({'status':'NO_RAM_PROBE','snapshot':snap()}))
else:
 result=None
 import gc
 gc.collect()
 print(json.dumps({'type':'metadata','started':d['started'],'expired':d['expired'],'rx_truncated':d['rx_truncated'],'tx_truncated':d['tx_truncated'],'before':d['before'],'snapshot':snap()}))
 for item in d['errors']:print(json.dumps({'type':'error','item':item}))
 for item in d['records']:print(json.dumps({'type':'record','item':item}))
 for offset in range(0,len(d['rx']),256):print(json.dumps({'type':'rx','offset':offset,'hex':binascii.hexlify(d['rx'][offset:offset+256]).decode()}))
 for offset in range(0,len(d['tx']),256):print(json.dumps({'type':'tx','offset':offset,'hex':binascii.hexlify(d['tx'][offset:offset+256]).decode()}))
 print(json.dumps({'type':'complete'}))
"""
remove="""
d=getattr(a,'_qr_emergency_probe',None)
if d is not None:
 q._record=d['original_record'];q.transport.read=d['original_read'];q.transport.write=d['original_write']
 d['expired']=True
print(json.dumps({'status':'RAM_PROBE_DETACHED','snapshot':snap()}))
if d is not None:
 del a._qr_emergency_probe
 d=None
 result=None
 import gc
 gc.collect()
"""
scan="""
assert q.active and not a._comm_busy() and not a.server.pending and not a.server.tx
print(json.dumps({'response':a.execute_ate_line('QR_SCAN 60000'),'snapshot':snap()}))
"""
queries="""
assert not a._comm_busy() and not a.server.pending and not a.server.tx
print(json.dumps({'checks':{command:a.execute_ate_line(command) for command in ('QR_GET?','QR_DATA?')},'snapshot':snap()}))
"""
code=header.replace("=='69f7d45962cfdfad'","=="+repr(args.uid))+{'snapshot':'print(json.dumps(snap()))','install':install,'export':export,'remove':remove,'scan':scan,'queries':queries}[args.action]
kernel=ctypes.WinDLL('kernel32');kernel.GetCurrentProcess.restype=ctypes.c_void_p
kernel.TerminateProcess.argtypes=[ctypes.c_void_p,ctypes.c_uint];handle=kernel.GetCurrentProcess()
def expired():
 os.write(2,b'PORT_BUDGET_EXCEEDED\n');kernel.TerminateProcess(handle,72)
timer=threading.Timer(5,expired);timer.daemon=True
r=None;entered=False;started=time.monotonic();timer.start()
try:
 print('PORT_OPEN_BEGIN',flush=True)
 r=ShortTransport(args.port);r.enter_raw_repl(soft_reset=False);entered=True
 stdout,stderr=r.exec_raw(code,timeout=2)
finally:
 try:
  if entered:r.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
 finally:
  if r:r.close()
  timer.cancel()
print('PORT_RELEASED',flush=True)
record={'action':args.action,'port':args.port,'port_seconds':time.monotonic()-started,'stdout':stdout.decode('utf-8','replace'),'stderr':stderr.decode('utf-8','replace')}
try:record['data']=json.loads(record['stdout'])
except ValueError:
 try:
  items=[json.loads(line) for line in record['stdout'].splitlines() if line.strip()]
  record['stream']=items
  record['data']={'metadata':next((x for x in items if x.get('type')=='metadata'),None),'error_records':[x for x in items if x.get('type')=='error'],'complete':bool(items and items[-1].get('type')=='complete')}
 except ValueError:pass
out.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'file':str(out),'port_seconds':record['port_seconds'],'data':record.get('data'),'stderr':record['stderr']},ensure_ascii=False,indent=2))
if stderr:raise SystemExit(1)
