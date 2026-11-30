"""DMM経路だけ一時PIOで確認。Flash設定・製品通信・HOST resetは変更しない。"""
import argparse,ctypes,json,os,threading,time
from pathlib import Path
from short_transport import ShortTransport
p=argparse.ArgumentParser();p.add_argument('action',choices=['status','info','retarget_info','discover','reset','finish_reset','verify','dump','idn','f','close']);p.add_argument('--host-id');p.add_argument('--output-subdir');args=p.parse_args()
case=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico/docs/QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0')
if args.output_subdir:
 assert args.output_subdir.replace('_','').isalnum()
 case=case/args.output_subdir
out=case/('DMM_Runtime_'+args.action+'_'+time.strftime('%Y%m%d_%H%M%S')+'_'+str(time.time_ns())[-9:]+'.json')
header="""import sys,json,machine,binascii,time
a=sys.modules['src.main'].active_app
assert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'
assert not a._comm_busy()
assert not a.server.pending and not a.server.tx
from src import config as cfg
from src.external_instrument_link import ExternalInstrumentLink,new_nonce
from src.external_instrument_pio import ExternalPioUART
from src.external_instrument_contract import parse_monitor_request
baseline={'uid':binascii.hexlify(machine.unique_id()).decode(),'enabled_config':cfg.EXTERNAL_INSTRUMENT_ENABLED,
 'expected_host':cfg.EXTERNAL_HOST_CHIPID,'runtime_link_present':a.external_link is not None,'external_error':a.external_error,
 'test_running':a.logger.test_running,'logger_active':a.logger.active}
"""
info="""
assert a.external_link is None
assert not hasattr(a,'_dmm_runtime_probe')
class CapturePort:
 def __init__(self):
  self.port=ExternalPioUART();self.rx=bytearray();self.tx=bytearray();self.errors=[]
 def any(self):return self.port.any()
 def read(self,n=64):
  raw=self.port.read(n)
  if len(self.rx)+len(raw)<=8192:self.rx.extend(raw)
  return raw
 def write(self,data):
  count=self.port.write(data)
  if len(self.tx)+count<=4096:self.tx.extend(data[:count])
  return count
 def take_error(self):
  error=self.port.take_error()
  if error:self.errors.append(error)
  return error
 def close(self):self.port.close()
transport=CapturePort()
link=ExternalInstrumentLink(transport,a.clock,new_nonce(),cfg.EXTERNAL_HOST_CHIPID)
a._dmm_runtime_probe=(link,transport)
link.start_management('INFO')
deadline=time.ticks_add(time.ticks_ms(),1150)
reply=None
while time.ticks_diff(deadline,time.ticks_ms())>=0:
 link.poll();reply=link.take_reply()
 if reply is not None:break
 time.sleep_ms(1)
result={'baseline':baseline,'reply':reply,'host_info':link.host_info,'fault':link.fault,
 'tx_ascii':bytes(transport.tx).decode(),'rx_ascii':bytes(transport.rx).decode(),'uart_errors':transport.errors,'temporary_probe_retained':True}
if reply is None or not reply.startswith('OK:HOST_INFO:'):
 transport.close();del a._dmm_runtime_probe;result['temporary_probe_retained']=False
print(json.dumps(result))
"""
query="""
link,transport=a._dmm_runtime_probe
transport.rx=bytearray();transport.tx=bytearray();transport.errors=[]
link.start(parse_monitor_request(COMMAND))
deadline=time.ticks_add(time.ticks_ms(),2800)
reply=None
while time.ticks_diff(deadline,time.ticks_ms())>=0:
 link.poll();reply=link.take_reply()
 if reply is not None:break
 time.sleep_ms(1)
print(json.dumps({'baseline':baseline,'command':COMMAND.decode(),'reply':reply,'host_info':link.host_info,'fault':link.fault,
 'tx_ascii':bytes(transport.tx).decode(),'rx_ascii':bytes(transport.rx).decode(),'uart_errors':transport.errors}))
"""
close="""
probe=getattr(a,'_dmm_runtime_probe',None)
if probe is not None:probe[1].close();del a._dmm_runtime_probe
print(json.dumps({'baseline':baseline,'temporary_probe_closed':True,'normal_config_unchanged':True}))
"""
discover="""
from src.external_instrument_contract import encode_frame,decode_frame
old_link,transport=a._dmm_runtime_probe
transport.rx=bytearray();transport.tx=bytearray();transport.errors=[]
nonce=new_nonce();wire=encode_frame(nonce+bytes(8),0,'H',0,0,b'')
deadline=time.ticks_add(time.ticks_ms(),650);offset=0;raw=bytearray()
while time.ticks_diff(deadline,time.ticks_ms())>=0:
 if offset<len(wire):offset+=transport.write(wire[offset:])
 if transport.any():raw.extend(transport.read(512))
 if raw.endswith(b'\\r\\n'):break
 time.sleep_ms(1)
hello=decode_frame(bytes(raw));assert hello['kind']=='h' and hello['session'][:8]==nonce
identity,version,state=hello['payload'].decode().split('|')
assert identity.upper() in ('BFCF2EDB84B0B37F','73AD3A60D10514E9')
link=ExternalInstrumentLink(transport,a.clock,nonce,identity)
a._dmm_runtime_probe=(link,transport)
link.start_management('INFO');reply=None;deadline=time.ticks_add(time.ticks_ms(),1150)
while time.ticks_diff(deadline,time.ticks_ms())>=0:
 link.poll();reply=link.take_reply()
 if reply is not None:break
 time.sleep_ms(1)
print(json.dumps({'baseline':baseline,'hello_identity':identity,'hello_version':version,'hello_state':state,
 'reply':reply,'host_info':link.host_info,'tx_ascii':bytes(transport.tx).decode(),'rx_ascii':bytes(transport.rx).decode(),'uart_errors':transport.errors}))
"""
management="""
link,transport=a._dmm_runtime_probe
transport.rx=bytearray();transport.tx=bytearray();transport.errors=[]
link.start_management(OPERATION)
deadline=time.ticks_add(time.ticks_ms(),1250);reply=None
while time.ticks_diff(deadline,time.ticks_ms())>=0:
 link.poll();reply=link.take_reply()
 if reply is not None:break
 time.sleep_ms(1)
print(json.dumps({'baseline':baseline,'operation':OPERATION,'reply':reply,'host_info':link.host_info,
 'fault':link.fault,'tx_ascii':bytes(transport.tx).decode(),'rx_ascii':bytes(transport.rx).decode(),'uart_errors':transport.errors}))
if OPERATION=='INFO' and reply is not None and reply.startswith('OK:HOST_RESET_DONE:') and reply.endswith(':READY'):
 a._dmm_runtime_probe=(ExternalInstrumentLink(transport,a.clock,link.parent_nonce,link.expected_chipid),transport)
"""
if args.action=='status':
 code=header.replace('assert not a._comm_busy()','').replace('assert not a.server.pending and not a.server.tx','')+"\nprint(json.dumps({'baseline':baseline,'busy':a._comm_busy(),'protocol_state':a.protocol.state,'test_running':a.logger.test_running,'logger_active':a.logger.active,'pending':len(a.server.pending),'qr_state':a.qr_write.state}))"
elif args.action in ('reset','finish_reset','verify','retarget_info'):
 if args.action=='retarget_info':
  assert args.host_id in ('BFCF2EDB84B0B37F','73AD3A60D10514E9')
  prepare="\nprevious,transport=a._dmm_runtime_probe\na._dmm_runtime_probe=(ExternalInstrumentLink(transport,a.clock,new_nonce(),"+repr(args.host_id)+"),transport)\n"
 else:
  prepare="\nprevious,transport=a._dmm_runtime_probe\na._dmm_runtime_probe=(ExternalInstrumentLink(transport,a.clock,new_nonce(),previous.expected_chipid),transport)\n" if args.action=='finish_reset' else ''
 code=header+prepare+'OPERATION='+repr('INFO' if args.action in ('verify','retarget_info') else 'RESET')+'\n'+management
else:
 code=header+({'info':info,'close':close,'discover':discover,'dump':"\nlink,transport=a._dmm_runtime_probe\nprint(json.dumps({'baseline':baseline,'tx_ascii':bytes(transport.tx).decode(),'rx_ascii':bytes(transport.rx).decode(),'uart_errors':transport.errors,'host_info':link.host_info,'fault':link.fault}))"}.get(args.action) or 'COMMAND='+repr(b'EXT_QUERY 2500 *IDN?' if args.action=='idn' else b'EXT_QUERY 2500 F?')+'\n'+query)
if args.host_id:
 assert args.host_id in ('BFCF2EDB84B0B37F','73AD3A60D10514E9')
 code=code.replace('new_nonce(),cfg.EXTERNAL_HOST_CHIPID)', 'new_nonce(),'+repr(args.host_id)+')')
compile(code,'<dmm_runtime_probe>','exec')
kernel=ctypes.WinDLL('kernel32');kernel.GetCurrentProcess.restype=ctypes.c_void_p;kernel.TerminateProcess.argtypes=[ctypes.c_void_p,ctypes.c_uint]
handle=kernel.GetCurrentProcess()
def expired():os.write(2,b'PORT_BUDGET_EXCEEDED\n');kernel.TerminateProcess(handle,72)
guard=threading.Timer(5,expired);guard.daemon=True;r=None;entered=False;started=time.monotonic();guard.start()
try:
 r=ShortTransport('COM14');r.enter_raw_repl(soft_reset=False);entered=True
 stdout,stderr=r.exec_raw(code,timeout=4)
finally:
 try:
  if entered:r.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
 finally:
  if r:r.close()
  guard.cancel()
record={'action':args.action,'port_seconds':round(time.monotonic()-started,3),'stdout':stdout.decode('utf-8','replace'),'stderr':stderr.decode('utf-8','replace')}
try:record['data']=json.loads(record['stdout'])
except ValueError:pass
case.mkdir(exist_ok=True);out.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'record':str(out),**record},ensure_ascii=False,indent=2))
if stderr:raise SystemExit(1)
