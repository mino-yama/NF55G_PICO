"""親Picoへ実AR読出し改版1件を配置し、全ファイル照合と隔離RAM検証を行う。"""
import argparse
import hashlib
import json
import time
import zipfile
from pathlib import Path
from mpremote.transport_serial import SerialTransport
from serial.tools import list_ports

BASE = Path(__file__).resolve().parent
OUT = BASE/'Deployment_Rev0'
REV = 'NF55G_Pico_20261202_AR_NF_read_Rev0'
UID = '2d35a1e11ac125e3'
TARGET = '/src/calibration_write.py'
STAGE = '/_ar_nf_read_stage_20261202_rev0.py'
BACKUP = '/_ar_nf_read_before_20261202_rev0.py'
HEADER = """import sys,os,machine,binascii,json,hashlib,gc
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
STATE = "{'active':app.logger.active,'test_running':app.logger.test_running,'trial':app.logger.trial_id,'busy':app._comm_busy(),'ate_tx':bool(app.server.tx),'ate_pending':len(app.server.pending),'queue':len(app.logger.queue),'sd':app.logger.sd_status,'drop':app.logger.drop_count}"

def save(name, value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['apply','verify'])
    action = parser.parse_args().action
    if action=='apply':
        OUT.mkdir(exist_ok=False)
    assert OUT.is_dir()
    archive = BASE/(REV+'.zip')
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == (BASE/'Archive_SHA256.txt').read_text().split()[0]
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        manifest = json.loads(z.read('Manifest.json'))
        payload = z.read('payload'+TARGET)
        assert hashlib.sha256(payload).hexdigest()==manifest['files']['payload'+TARGET]
        snapshot = {('/'+n[len('source_snapshot/'):]):h for n,h in manifest['files'].items() if n.startswith('source_snapshot/')}
    ports = [p.device for p in list_ports.comports() if (p.serial_number or '').lower()==UID]
    assert len(ports)==1, repr(ports)
    t = SerialTransport(ports[0],timeout=2)
    resume = False
    reset = False
    def run(code):
        out, err = t.exec_raw(code,timeout=30)
        with (OUT/(action+'_operations.jsonl')).open('a',encoding='utf-8') as f:
            f.write(json.dumps({'code':code,'stdout':out.decode('utf-8','replace'),'stderr':err.decode('utf-8','replace')},ensure_ascii=False)+'\n')
        if err:raise RuntimeError(err.decode('utf-8','replace'))
        return out.decode('utf-8','replace')
    def get(expr):
        value = run("print('__JSON__'+json.dumps("+expr+")+'__END__')")
        return json.loads(value.rsplit('__JSON__',1)[1].split('__END__')[0])
    try:
        t.enter_raw_repl(soft_reset=False)
        run(HEADER)
        resume = True
        state = get(STATE)
        save(action+'_Runtime.json',state)
        assert not state['active'] and not state['test_running'], 'Trial active; no file changes made'
        assert not state['busy'] and not state['ate_tx'] and not state['ate_pending'], 'Communication busy; no file changes made'
        if action=='apply':
            paths = get("['/src/'+n for n in os.listdir('/src') if n.endswith(('.py','.mpy'))]+['/'+n for n in os.listdir('/') if n.endswith(('.py','.mpy')) and not os.stat('/'+n)[0]&0x4000]")
            before = get('{p:digest(p) for p in '+repr(paths)+'}')
            for p in paths:
                data = t.fs_readfile(p)
                assert hashlib.sha256(data).hexdigest()==before[p]
                dest = OUT/'backup'/p.lstrip('/')
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(data)
            diffs = {p:{'installed':before.get(p),'release':h} for p,h in snapshot.items() if p!=TARGET and p!='/src/config.py' and before.get(p)!=h}
            save('Dependency_Differences.json',diffs)
            assert not diffs, 'Application dependency differs; not installing'
            assert before[TARGET]=='5068a50486fe5d2a818624270308f52e00c3bd1f132c8330c2f010494a13e653', 'Unexpected prior calibration module'
            expected = dict(before)
            expected[TARGET] = hashlib.sha256(payload).hexdigest()
            save('Preparation.json',{'release':REV,'uid':UID,'port':ports[0],'before':before,'expected':expected,'state':state,'device_backup':BACKUP})
            run('assert not exists('+repr(STAGE)+') and not exists('+repr(BACKUP)+')')
            t.fs_writefile(STAGE,payload)
            run('assert digest('+repr(STAGE)+')=='+repr(expected[TARGET])+'\ngc.collect()\nwith open('+repr(STAGE)+',"rb") as f:compile(f.read(),'+repr(TARGET)+',"exec")')
            assert get('{p:digest(p) for p in '+repr(paths)+'}')==before
            run("assert not app._comm_busy() and not app.server.tx and not app.server.pending\nos.rename("+repr(TARGET)+','+repr(BACKUP)+")\ntry:\n os.rename("+repr(STAGE)+','+repr(TARGET)+")\n assert digest("+repr(TARGET)+")=="+repr(expected[TARGET])+"\nexcept Exception:\n if exists("+repr(TARGET)+"):os.rename("+repr(TARGET)+','+repr(STAGE)+")\n os.rename("+repr(BACKUP)+','+repr(TARGET)+")\n raise\nif hasattr(os,'sync'):os.sync()")
            reset = True
            data = t.fs_readfile(TARGET)
            assert data==payload
            (OUT/'readback').mkdir()
            (OUT/'readback/calibration_write.py').write_bytes(data)
            hashes = get('{p:digest(p) for p in '+repr(paths)+'}')
            assert hashes==expected
            save('Applied.json',{'status':'WRITTEN_READBACK_VERIFIED','hashes':hashes,'files_written':[TARGET],'config_preserved':True,'product_commands_sent':False})
            resume = False
            t.exec_raw_no_follow('import machine;machine.reset()')
            reset = False
            print('ONE_FILE_WRITTEN; ALL_HASHES_VERIFIED; RESET_SUBMITTED',flush=True)
        else:
            prep = json.loads((OUT/'Preparation.json').read_text(encoding='utf-8'))
            hashes = get('{p:digest(p) for p in '+repr(list(prep['expected']))+'}')
            assert hashes==prep['expected']
            run("""from src.calibration_write import SampleCalibrationWrite,ar_reference_reply,ad_calculated_reply
from src.models import TransactionResult
from src.ate_server import ATEServer
from src import config
assert config.T2_AR_MS==100
assert ad_calculated_reply(b'444983FB')=='806.06219482421875'
class ProbeCache:
 def get(self,name):return {'FW_REV':'S1.14B','UNIT_SERIAL':'000001'}
class ProbeLogger:
 active=True
 test_running=True
 def __init__(self):self.rows=[]
 def log(self,**row):self.rows.append(row)
class ProbeProtocol:
 def __init__(self):self.calls=[]
 def transact(self,cmd,data,**kwargs):
  assert cmd=='AR' and data==b''
  assert kwargs['expected_length']==140 and kwargs['t2_ms']==100 and kwargs['allow_command_retry'] is False
  self.calls.append(cmd)
  response=b''.join(('%06X%08X'%(1000+i,10+i)).encode() for i in range(10))
  return TransactionResult(True,'AR',response_data=response)
class ProbeUART:
 def __init__(self):self.tx=b''
 def write(self,data):self.tx+=data[:1];return 1
 def any(self):return 0
 def read(self,n):return b''
probe_protocol=ProbeProtocol();probe_logger=ProbeLogger()
probe=SampleCalibrationWrite(None,probe_protocol,ProbeCache(),probe_logger)
probe_results=[]
for i,target in enumerate(('DISCHG_I','BATT_V','ACDC12V_V','BATT_CHG','12VOUT_V')):
 for j,point in enumerate(('A','B')):
  wanted=str(10+i*2+j)+'.0'
  reply=probe.readback(target,point)
  assert reply==wanted
  uart=ProbeUART();server=ATEServer(uart);server.reply(reply)
  while server.tx:server.flush_reply()
  assert uart.tx==wanted.encode()+bytes((13,))
  probe_results.append(reply)
assert len(probe_protocol.calls)==10
assert ar_reference_reply('FFFFFFFF',decimal=True)=='4294967295.0'
assert 'source=NF55G_AR_RESPONSE' in probe_logger.rows[0]['detail']
assert probe_logger.rows[0]['event']=='AR_READ'
assert probe.readback_nf55('BATT_CHG','B')=='17'
print('ISOLATED_MICROPYTHON_AR_ALL_10_AND_ATE_CR_OK')
""")
            results = get('probe_results')
            run("for _probe_name in ('probe','probe_logger','probe_protocol','probe_results','uart','server','ProbeCache','ProbeLogger','ProbeProtocol','ProbeUART'):globals().pop(_probe_name,None)\ngc.collect()")
            verification = {'status':'REBOOT_HASH_AND_RAM_VERIFIED','release':REV,'uid':UID,'port':ports[0],
                            'hashes':hashes,'all_existing_file_count':len(hashes),'config_preserved':True,
                            'ram_results':results,'product_commands_sent':False,'state':get(STATE)}
            save('Verification.json',verification)
            print(json.dumps({k:v for k,v in verification.items() if k!='hashes'},ensure_ascii=False,indent=2),flush=True)
    finally:
        try:
            if resume:
                t.exec_raw_no_follow('app.run()')
                time.sleep(.5)
                data = t.serial.read(t.serial.in_waiting)
                (OUT/(action+'_Resume.bin')).write_bytes(data)
                assert b'Traceback' not in data, data
            elif reset:
                t.exec_raw_no_follow('import machine;machine.reset()')
        finally:
            t.close()
            save(action+'_Session_Closed.json',{'port_closed':True,'app_resume_submitted':resume,'reset_on_error':reset})

if __name__=='__main__':main()
