"""T001575の残4点を通信静穏確認後に明示再実行し、自分で開始した試行を終了する。"""
import json,time
from pathlib import Path
from mpremote.transport_serial import SerialTransport
BASE=Path(__file__).resolve().parent
OUT=BASE/'AR_Read_All_20261202_185351'
t=SerialTransport('COM14',timeout=2);resume=False
record={'results':{},'product_write_sent':False,'soft_reset':False}
def run(code):
 out,err=t.exec_raw(code,timeout=20)
 with (OUT/'Retry2_Operations.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps({'code':code,'stdout':out.decode('utf-8','replace'),'stderr':err.decode('utf-8','replace')},ensure_ascii=False)+'\n')
 if err:raise RuntimeError(err.decode('utf-8','replace'))
 return out.decode('utf-8','replace')
def get(expr):
 s=run("print('__JSON__'+json.dumps("+expr+")+'__END__')")
 return json.loads(s.rsplit('__JSON__',1)[1].split('__END__')[0])
try:
 t.enter_raw_repl(soft_reset=False)
 run("import sys,machine,binascii,json\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\napp=sys.modules['src.main'].active_app\nassert app is not None")
 resume=True
 run("assert app.logger.trial_id=='T001575' and app.logger.active and app.logger.test_running\ndef ar_wait_quiet():\n start=app.clock.ticks_ms();quiet=None\n while (app.clock.ticks_ms()-start)<3000:\n  app.service_once()\n  now=app.clock.ticks_ms()\n  if app._comm_busy():quiet=None\n  elif quiet is None:quiet=now\n  elif (now-quiet)>=300:return True\n  app.clock.sleep_ms(1)\n return False")
 for command in ('AR_READ_BATT_CHG A','AR_READ_BATT_CHG B','AR_READ_12VOUT_V A','AR_READ_12VOUT_V B'):
  assert get('ar_wait_quiet()'),'Communication did not settle'
  run("assert app.logger.trial_id=='T001575' and not app.server.tx and not app.server.pending\nassert not app._comm_busy()")
  record['results'][command]=get('app.execute_ate_line('+repr(command)+')')
 assert get('ar_wait_quiet()'),'Cannot close trial while communication busy'
 record['log_path']=get('app.logger.sd_sink.open_filename')
 record['TEST_END']=get("app.execute_ate_line('TEST_END')")
 # 延期終了の場合も既存schedulerで完了させる。
 run("for _ in range(500):\n if not app.logger.test_running and not app.logger.active:break\n app.service_once();app.clock.sleep_ms(1)")
 record['state_after']=get("{'active':app.logger.active,'test_running':app.logger.test_running,'trial':app.logger.trial_id,'busy':app._comm_busy(),'sd':app.logger.sd_status,'drop':app.logger.drop_count}")
 if not record['state_after']['active'] and not record['state_after']['busy'] and record['log_path']:
  (OUT/'T001575.csv').write_bytes(t.fs_readfile(record['log_path']))
 record['status']='completed'
except Exception as e:
 record['status']='error';record['error']=repr(e)
finally:
 try:
  if resume:
   t.exec_raw_no_follow('app.run()');time.sleep(.5)
   b=t.serial.read(t.serial.in_waiting);(OUT/'Retry2_Resume.bin').write_bytes(b)
   record['app_resume_submitted']=True;record['resume_traceback']=b'Traceback' in b
 finally:
  t.close();record['port_closed']=True
  (OUT/'Retry2_Result.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
  print(json.dumps(record,ensure_ascii=False,indent=2))
