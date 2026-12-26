import json,time
from pathlib import Path
from mpremote.transport_serial import SerialTransport
OUT=Path(__file__).resolve().parent
r=SerialTransport('COM6',timeout=2)
try:
 r.enter_raw_repl(soft_reset=False)
 code='''import sys,json,time
from src.qr_write_session import QRWriteSession
app=sys.modules['src.main'].active_app
assert not app.logger.test_running and not app.logger.active and not app._comm_busy()
original=app.qr_write
port=original.transport
before_error=port.take_error()
discarded=0
for i in range(32):
 if not port.any(): break
 discarded+=len(port.read(min(512,port.any())))
probe=QRWriteSession(original.clock,original.nonce,port,arm_host=True)
probe.sequence=original.sequence
probe.start_trial()
events=[]
try:
 probe.start(3000)
 started=time.ticks_ms()
 while time.ticks_diff(time.ticks_ms(),started)<3100:
  probe.poll()
  if probe.state!='ARMING': break
  time.sleep_ms(1)
 result={'state':probe.state,'error':probe.error,'arm_discarded':probe.arm_discarded,'seq':probe.last_seq,'elapsed_ms':time.ticks_diff(time.ticks_ms(),started)}
except Exception as e:
 result={'exception':str(e),'state':probe.state}
finally:
 original.sequence=probe.sequence
 probe.end_trial()
result['initial_uart_error']=before_error
result['drained_bytes']=discarded
result['final_test_running']=app.logger.test_running
result['final_busy']=app._comm_busy()
print(json.dumps(result))
'''
 out,err=r.exec_raw(code,timeout=10)
 (OUT/'QR_Retry.json').write_text(json.dumps({'out':out.decode(),'err':err.decode()},indent=2),encoding='utf-8')
 print(out.decode(),err.decode())
finally:
 try:
  r.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
  time.sleep(.5)
  output=r.serial.read(r.serial.in_waiting)
  (OUT/'Resume_Retry.bin').write_bytes(output)
  print('RESUME',repr(output))
 finally:r.close()
