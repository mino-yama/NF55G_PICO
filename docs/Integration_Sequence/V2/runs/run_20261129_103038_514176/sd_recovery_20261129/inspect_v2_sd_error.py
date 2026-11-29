"""SD異常の内部詳細を読む。状態解除・マウント・製品コマンドは実行しない。"""
import json
from pathlib import Path
from mpremote.transport_serial import SerialTransport

out=Path(__file__).parent/'v2_interruption_20261129'
r=SerialTransport('COM6',timeout=2)
record={}
try:
    r.enter_raw_repl(soft_reset=False)
    code='''import sys,json
a=sys.modules['src.main'].active_app
s=a.logger.sd_sink
print(json.dumps({'test_running':a.logger.test_running,'active':a.logger.active,'logger_status':a.logger.sd_status,'last_test_id':a.logger.last_test_id,'last_test_sd_status':a.logger.last_test_sd_status,'recovery_pending':a.logger.recovery_pending,'sink':{k:str(getattr(s,k,None)) for k in ['status','mount_stage','last_error','mounted','root','namespace_ready','log_high_watermark','trial_high_watermark','open_filename']}}))
'''
    stdout,stderr=r.exec_raw(code,timeout=20)
    record={'stdout':stdout.decode(),'stderr':stderr.decode()}
    print(json.dumps(record,ensure_ascii=False,indent=2))
finally:
    try:r.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
    finally:r.close()
    (out/'sd_error_snapshot.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
