"""COM6の占有を短時間に限定し、RAM解除とDMM経路の読取りだけを行う。"""
import json,time
from pathlib import Path
from mpremote.transport_serial import SerialTransport
record={};remote=None;entered=False
started=time.monotonic()
try:
    remote=SerialTransport('COM6',timeout=1)
    remote.enter_raw_repl(soft_reset=False);entered=True
    code="""import sys,json,binascii
a=sys.modules['src.main'].active_app
assert not a._comm_busy()
assert not a.logger.test_running and not a.logger.active
e=a.external_link
c=getattr(a,'_integration_qr_v2',None)
print(json.dumps({'external_fault':e.fault,'external_busy':e.busy,'reset_boot_nonce':binascii.hexlify(e._reset_boot_nonce).decode() if e._reset_boot_nonce else None,'host_info':e.host_info,'parent_nonce':binascii.hexlify(e.parent_nonce).decode(),'trial':a.logger.last_test_id,'sd':a.logger.sd_status,'drop':a.logger.drop_count,'qr_before':c.status() if c else None}))
if c is not None:
 c.detach()
 print(json.dumps({'qr_after':c.status()}))
 a._integration_qr_v2=None
"""
    stdout,stderr=remote.exec_raw(code,timeout=2)
    record.update(stdout=stdout.decode(),stderr=stderr.decode())
    if stderr:raise RuntimeError(stderr.decode())
    record['status']='RAM_DETACHED_STATE_READ_ONLY'
except Exception as exc:record.update(status='FAILED',error=repr(exc))
finally:
    try:
        if entered:remote.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
    finally:
        if remote:remote.close()
        record['com6_elapsed_seconds']=time.monotonic()-started
        print(json.dumps(record,ensure_ascii=False,indent=2))
        Path(__file__).with_name('short_com6_cleanup.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
raise SystemExit(0 if record.get('status')=='RAM_DETACHED_STATE_READ_ONLY' else 1)
