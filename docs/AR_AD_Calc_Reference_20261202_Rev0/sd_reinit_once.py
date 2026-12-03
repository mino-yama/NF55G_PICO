"""FW配置後のSD再認識をidle中に一回だけ実行。削除・フォーマット・製品通信なし。"""
import json,time
from pathlib import Path
from mpremote.transport_serial import SerialTransport
OUT=Path(__file__).resolve().parent/'Deployment_Rev1'
t=SerialTransport('COM14',timeout=2);resume=False
record={}
def run(code):
 out,err=t.exec_raw(code,timeout=45)
 with (OUT/'SD_Reinit_Operations.jsonl').open('a',encoding='utf-8') as log:log.write(json.dumps({'code':code,'stdout':out.decode('utf-8','replace'),'stderr':err.decode('utf-8','replace')})+'\n')
 if err:raise RuntimeError(err.decode('utf-8','replace'))
 return out.decode()
def get(expr):
 out=run("print('__JSON__'+json.dumps("+expr+")+'__END__')")
 return json.loads(out.rsplit('__JSON__',1)[1].split('__END__')[0])
try:
 t.enter_raw_repl(soft_reset=False)
 run("import sys,machine,binascii,json\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is not None")
 resume=True
 run("assert not app._comm_busy() and not app.logger.active and not app.logger.test_running\nassert not app.logger.queue and not app.server.tx and not app.server.pending")
 expression="{'sd':app.logger.sd_status,'drop':app.logger.drop_count,'stage':app.logger.sd_sink.mount_stage,'error':repr(app.logger.sd_sink.last_error)}"
 record['before']=get(expression)
 record['startup_diagnostic']=get("repr(getattr(sys.modules.get('src.main'),'startup_sd_diagnostic',None))")
 record['reply']=get("app.execute_ate_line('SD_REINIT')") if record['before']['sd']!='OK' else 'SKIPPED_ALREADY_OK'
 record['after']=get(expression)
 record['product_commands_sent']=False;record['format_or_delete_performed']=False
 print(json.dumps(record,indent=2),flush=True)
finally:
 try:
  if resume:
   t.exec_raw_no_follow('app.run()');time.sleep(1)
   output=t.serial.read(t.serial.in_waiting);(OUT/'SD_Reinit_Resume.bin').write_bytes(output)
   assert b'Traceback' not in output
 finally:
  t.close();record['port_closed']=True;record['app_resume_submitted']=resume
  (OUT/'SD_Reinit_Result.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
