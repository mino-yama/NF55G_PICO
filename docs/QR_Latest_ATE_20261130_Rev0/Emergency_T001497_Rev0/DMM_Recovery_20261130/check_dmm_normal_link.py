import argparse,json,time
from pathlib import Path
from short_transport import ShortTransport
p=argparse.ArgumentParser();p.add_argument('action',choices=['info','idn','f']);args=p.parse_args()
case=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico/docs/QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Recovery_20261130')
header="""import sys,json,time,binascii,machine
a=sys.modules['src.main'].active_app
assert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'
assert not a._comm_busy() and not a.server.pending and not a.server.tx
assert a.external_link is not None and a.external_error is None
from src import config as cfg
assert cfg.EXTERNAL_INSTRUMENT_ENABLED and cfg.EXTERNAL_HOST_CHIPID=='BFCF2EDB84B0B37F'
from src.external_instrument_contract import parse_monitor_request
link=a.external_link;t=link.transport
original_read=t.read;original_write=t.write
rx=bytearray();tx=bytearray()
def record_read(n=64):
 raw=original_read(n)
 if len(rx)+len(raw)<=4096:rx.extend(raw)
 return raw
def record_write(data):
 count=original_write(data)
 if len(tx)+count<=4096:tx.extend(data[:count])
 return count
t.read=record_read;t.write=record_write
reply=None
try:
 OPERATION
 deadline=time.ticks_add(time.ticks_ms(),2800)
 while time.ticks_diff(deadline,time.ticks_ms())>=0:
  link.poll();reply=link.take_reply()
  if reply is not None:break
  time.sleep_ms(1)
finally:t.read=original_read;t.write=original_write
print(json.dumps({'normal_runtime_link':True,'enabled':cfg.EXTERNAL_INSTRUMENT_ENABLED,'expected_host':cfg.EXTERNAL_HOST_CHIPID,
 'reply':reply,'fault':link.fault,'host_info':link.host_info,'tx_ascii':bytes(tx).decode(),'rx_ascii':bytes(rx).decode()}))
"""
operation="link.start_management('INFO')" if args.action=='info' else 'link.start(parse_monitor_request('+repr(b'EXT_QUERY 2500 *IDN?' if args.action=='idn' else b'EXT_QUERY 2500 F?')+'))'
code=header.replace('OPERATION',operation);compile(code,'<normal_dmm_check>','exec')
r=ShortTransport('COM14');started=time.monotonic();entered=False
try:
 r.enter_raw_repl(soft_reset=False);entered=True
 stdout,stderr=r.exec_raw(code,timeout=4)
finally:
 if entered:r.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
 r.close()
record={'action':args.action,'port_seconds':round(time.monotonic()-started,3),'stdout':stdout.decode(),'stderr':stderr.decode()}
try:record['data']=json.loads(record['stdout'])
except ValueError:pass
out=case/('Normal_Link_'+args.action+'_'+time.strftime('%Y%m%d_%H%M%S')+'.json');out.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'record':str(out),**record},ensure_ascii=False,indent=2))
if stderr:raise SystemExit(1)
