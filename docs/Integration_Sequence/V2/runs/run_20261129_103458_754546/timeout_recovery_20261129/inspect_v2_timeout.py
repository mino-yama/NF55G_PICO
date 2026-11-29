"""ATE無応答後、未終了ログ・最後の製品通信・D5キャッシュを読取り保存する。"""
import json
from pathlib import Path
from mpremote.transport_serial import SerialTransport
out=Path(__file__).parent/'v2_timeout_20261129';out.mkdir(exist_ok=True)
r=SerialTransport('COM6',timeout=2);record={}
try:
    r.enter_raw_repl(soft_reset=False)
    code="""import sys,json,binascii,machine,gc
a=sys.modules['src.main'].active_app
p=a.protocol
t=p.last_result
print(json.dumps({'uid':binascii.hexlify(machine.unique_id()).decode(),'test_running':a.logger.test_running,'logger_active':a.logger.active,'last_test_id':a.logger.last_test_id,'trial_id':a.logger.trial_id,'current_filename':a.logger.current_filename,'logger_status':a.logger.sd_status,'drop':a.logger.drop_count,'queue_length':len(a.logger.queue),'comm_busy':a._comm_busy(),'protocol_state':p.state,'last_transaction':{'cmd':t.cmd,'ok':t.ok,'error':t.error,'ambiguous':t.ambiguous} if t else None,'free_memory':gc.mem_free()}))
"""
    stdout,stderr=r.exec_raw(code,timeout=20)
    record={'stdout':stdout.decode(),'stderr':stderr.decode()}
    if not stderr:record['snapshot']=json.loads(stdout.decode().strip())
    print(json.dumps(record,ensure_ascii=False,indent=2))
finally:
    try:r.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
    finally:r.close()
    (out/'parent_snapshot.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
