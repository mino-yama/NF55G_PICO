"""電源再投入後の状態を読取る。進行中の試行は終了・変更しない。"""
import json,time
from pathlib import Path
from mpremote.transport_serial import SerialTransport
OUT=Path(__file__).resolve().parent/'Deployment_Rev1'
t=SerialTransport('COM14',timeout=2);resume=False;record={}
def run(code):
 out,err=t.exec_raw(code,timeout=30)
 with (OUT/'PowerCycle_State_Operations.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps({'code':code,'stdout':out.decode('utf-8','replace'),'stderr':err.decode('utf-8','replace')})+'\n')
 if err:raise RuntimeError(err.decode('utf-8','replace'))
 return out.decode()
try:
 t.enter_raw_repl(soft_reset=False)
 run("import sys,machine,binascii,json\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is not None")
 resume=True
 expression="{'uid':binascii.hexlify(machine.unique_id()).decode(),'sd':app.logger.sd_status,'drop':app.logger.drop_count,'active':app.logger.active,'test_running':app.logger.test_running,'trial':app.logger.trial_id,'comm_busy':app._comm_busy(),'new_reference_implementation':hasattr(app.calibration_write,'calculated'),'reference_values':{str(k):v['value'] for k,v in app.calibration_write.calculated.items()},'sd_stage':app.logger.sd_sink.mount_stage}"
 out=run("print('__JSON__'+json.dumps("+expression+")+'__END__')")
 record=json.loads(out.rsplit('__JSON__',1)[1].split('__END__')[0]);record['product_commands_sent']=False
 print(json.dumps(record,indent=2),flush=True)
finally:
 try:
  if resume:
   t.exec_raw_no_follow('app.run()');time.sleep(.3)
   data=t.serial.read(t.serial.in_waiting);(OUT/'PowerCycle_State_Resume.bin').write_bytes(data)
   assert b'Traceback' not in data
 finally:
  t.close();record['port_closed']=True;record['app_resume_submitted']=resume
  (OUT/'PowerCycle_State.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
