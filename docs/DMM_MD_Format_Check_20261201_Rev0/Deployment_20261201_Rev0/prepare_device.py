"""Preserve the actual parent runtime and close its existing test log before deployment."""
import hashlib,json
from pathlib import Path
from mpremote.transport_serial import SerialTransport
OUT=Path(__file__).resolve().parent
UID='2d35a1e11ac125e3'
t=SerialTransport('COM14',timeout=2)
def execute(code):
    out,err=t.exec_raw(code,timeout=45)
    with (OUT/'operations.jsonl').open('a',encoding='utf8') as f:
        f.write(json.dumps({'phase':'prepare','code':code,'stdout':out.decode('utf8','replace'),'stderr':err.decode('utf8','replace')},ensure_ascii=False)+'\n')
    if err:raise RuntimeError(err.decode('utf8','replace'))
    return out.decode()
def evaluate(expr):
    text=execute('print(json.dumps('+expr+'))')
    return json.loads(text.strip().splitlines()[-1])
try:
    t.enter_raw_repl(soft_reset=False)
    execute('''import os,sys,machine,binascii,json
assert binascii.hexlify(machine.unique_id()).decode() == '2d35a1e11ac125e3'
app=getattr(sys.modules.get('src.main'),'active_app',None)
assert app is not None and not app._comm_busy()
assert app.execute_ate_line('*IDN?') == 'NF55G_PICO_FIXTURE,Rev.0'
''')
    before=evaluate("{'active':app.logger.active,'test_running':app.logger.test_running,'sd_status':app.logger.sd_status,'filename':app.logger.current_filename,'recovery_pending':getattr(app.logger,'recovery_pending',False)}")
    if before['active'] or before['test_running']:
        response=evaluate("app.execute_ate_line('TEST_END')")
        assert response=='OK',response
    idle=evaluate("{'active':app.logger.active,'test_running':app.logger.test_running,'sd_status':app.logger.sd_status,'comm_busy':app._comm_busy(),'recovery_pending':getattr(app.logger,'recovery_pending',False)}")
    assert not any(idle[k] for k in ('active','test_running','comm_busy')),idle
    diagnostic=evaluate("{'queue':app.logger.queue,'drop_count':app.logger.drop_count,'history':app.logger.test_history,'last_test_sd_status':app.logger.last_test_sd_status,'last_test_drop_count':app.logger.last_test_drop_count}")
    (OUT/'logger_before_deploy.json').write_text(json.dumps(diagnostic,indent=2),encoding='utf8')
    paths=evaluate("['/src/'+n for n in os.listdir('/src') if n.endswith(('.py','.mpy')) and not os.stat('/src/'+n)[0]&0x4000]+['/main.py','/calibration_limits.py']")
    hashes={}
    for path in paths:
        data=t.fs_readfile(path)
        dest=OUT/'backup'/path.lstrip('/')
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:f.write(data)
        hashes[path]=hashlib.sha256(data).hexdigest()
        print('BACKUP '+path,flush=True)
    (OUT/'device_backup_manifest.json').write_text(json.dumps({'uid':UID,'port':'COM14','before_log':before,'idle_after_end':idle,'hashes':hashes},indent=2),encoding='utf8')
    print('BACKUP_COMPLETE; NO_FW_FILES_CHANGED',flush=True)
finally:
    t.close()
