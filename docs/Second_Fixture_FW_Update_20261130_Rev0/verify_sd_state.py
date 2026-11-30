"""更新後のSD詳細と、正式なSD再認識1回を記録。消去・フォーマットなし。"""
import json,time
from pathlib import Path
from mpremote.transport_serial import SerialTransport
out=Path(__file__).parent;record={};remote=None;entered=False;started=time.monotonic()
try:
    remote=SerialTransport('COM14',timeout=1)
    remote.enter_raw_repl(soft_reset=False);entered=True
    code='''import sys,json,machine,binascii
assert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'
a=sys.modules['src.main'].active_app
assert not a._comm_busy() and not a.logger.test_running and not a.logger.active
s=a.logger.sd_sink
def sd_state():
 return {k:str(getattr(s,k,None)) for k in ('status','mount_stage','last_error','mounted','namespace_ready','startup_delay_ms','cs_before_spi')}
before=sd_state()
reply=a.execute_ate_line('SD_REINIT')
after=sd_state()
checks={q:a.execute_ate_line(q) for q in ('SD_STATUS?','PICO_SELF_CHECK?','RTC_CHECK?','LOG_DROP_COUNT?','COMM_STATUS?')}
assert a.protocol.last_result is None
print(json.dumps({'before':before,'sd_reinit_reply':reply,'after':after,'checks':checks,'product_transactions_sent':False}))
'''
    stdout,stderr=remote.exec_raw(code,timeout=6)
    record.update(stdout=stdout.decode(),stderr=stderr.decode())
    if not stderr:record['snapshot']=json.loads(stdout.decode().strip())
finally:
    try:
        if entered:remote.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
    finally:
        if remote:remote.close()
        record['com14_seconds']=time.monotonic()-started
        (out/'sd_post_update.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(record,ensure_ascii=False,indent=2))
