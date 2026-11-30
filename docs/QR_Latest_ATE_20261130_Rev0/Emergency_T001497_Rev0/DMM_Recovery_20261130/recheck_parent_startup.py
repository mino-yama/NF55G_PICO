import json,time
from pathlib import Path
from short_transport import ShortTransport
case=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico/docs/QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Recovery_20261130')
r=ShortTransport('COM14');r.enter_raw_repl(soft_reset=False)
try:
 stdout,stderr=r.exec_raw("import machine,binascii\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\nprint('EXPECTED_PARENT')",timeout=2)
 assert not stderr
 r.exec_raw_no_follow('import machine;machine.reset()')
finally:r.close()
print('RESET_SUBMITTED_PORT_RELEASED_WAITING_12_SECONDS',flush=True)
time.sleep(12)
r=ShortTransport('COM14');started=time.monotonic();entered=False
try:
 r.enter_raw_repl(soft_reset=False);entered=True
 stdout,stderr=r.exec_raw("import sys,json,gc\na=getattr(sys.modules.get('src.main'),'active_app',None)\nfrom src import config as cfg\nprint(json.dumps({'active_app_present':a is not None,'running':a.running if a else None,'enabled':cfg.EXTERNAL_INSTRUMENT_ENABLED,'expected_host':cfg.EXTERNAL_HOST_CHIPID,'external_link_present':a.external_link is not None if a else None,'external_error':a.external_error if a else None,'test_running':a.logger.test_running if a else None,'free':gc.mem_free()}))",timeout=2)
finally:
 if entered:r.exec_raw_no_follow("import sys\na=getattr(sys.modules.get('src.main'),'active_app',None)\nif a is not None:a.run()")
 r.close()
record={'wait_seconds':12,'stdout':stdout.decode(),'stderr':stderr.decode(),'verification_port_seconds':round(time.monotonic()-started,3)}
try:record['data']=json.loads(record['stdout'])
except ValueError:pass
out=case/('Parent_Startup_Wait12_'+time.strftime('%Y%m%d_%H%M%S')+'.json');out.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'record':str(out),**record},ensure_ascii=False,indent=2))
