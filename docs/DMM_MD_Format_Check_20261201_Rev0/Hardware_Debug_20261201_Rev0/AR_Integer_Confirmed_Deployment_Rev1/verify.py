"""実機配置照合とRAM上のAR返却経路を確認し、ポートを閉じる。製品へは送信しない。"""
import json,time
from pathlib import Path
from mpremote.transport_serial import SerialTransport
out=Path(__file__).resolve().parent
applied=json.loads((out/'Applied_Rev1.json').read_text(encoding='utf8'))
assert applied['status']=='WRITTEN_READBACK_VERIFIED'
time.sleep(35)
t=SerialTransport('COM14',timeout=2)
resume=False
result={'status':'VERIFYING','product_ad_ar_sent':False,'monitor_restarted':False,'latest_approved':False}
def run(code):
 a,b=t.exec_raw(code,timeout=45)
 with (out/'verify_operations.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps({'code':code,'stdout':a.decode('utf8','replace'),'stderr':b.decode('utf8','replace')})+'\n')
 if b:raise RuntimeError(b.decode('utf8','replace'))
 return a.decode('utf8','replace')
def get(expr):
 s=run("print(chr(10)+'__JSON__'+json.dumps("+expr+")+'__END__')")
 return json.loads(s.rsplit('__JSON__',1)[1].split('__END__')[0])
try:
 for attempt in range(3):
  try:t.enter_raw_repl(soft_reset=False);break
  except Exception:
   if attempt==2:raise
   time.sleep(1)
 run("import sys,machine,binascii,json,hashlib\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is not None")
 resume=True
 run("assert not app._comm_busy()\ndef digest(path):\n h=hashlib.sha256()\n with open(path,'rb') as f:\n  while True:\n   chunk=f.read(512)\n   if not chunk:break\n   h.update(chunk)\n return binascii.hexlify(h.digest()).decode()")
 hashes=get('{path:digest(path) for path in '+repr(list(applied['expected_files']))+'}')
 assert hashes==applied['expected_files']
 run("from src import config\nfrom src.calibration_write import SampleCalibrationWrite\nfrom src.models import TransactionResult\nassert config.CALIBRATION_SAMPLE_ENABLED is True\nassert config.CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED is False\nclass ARProbeCache:\n def get(self,name):return {'FW_REV':'S1.14B','UNIT_SERIAL':'000832'}\nclass ARProbeLogger:\n active=True\n test_running=True\n def __init__(self):self.rows=[]\n def log(self,**values):self.rows.append(values)\nclass ARProbeProtocol:\n def __init__(self):self.reference=b'00000000';self.calls=[]\n def transact(self,command,data,**kwargs):\n  assert command=='AR' and data==b''\n  assert kwargs['t2_ms']==100 and kwargs['allow_command_retry'] is False\n  self.calls.append(command)\n  return TransactionResult(True,'AR',response_data=(b'0003D1'+self.reference)*10)\nprobe_protocol=ARProbeProtocol()\nprobe_logger=ARProbeLogger()\nprobe=SampleCalibrationWrite(None,probe_protocol,ARProbeCache(),probe_logger)\nprobe_responses=[]\nfor raw in (b'00000000',b'00000001',b'0000002A',b'0000073A'):\n probe_protocol.reference=raw\n probe_responses.append(probe.readback('BATT_CHG','B'))\nassert probe_responses==['0','1','42','1850']\nassert len(probe_protocol.calls)==4\nassert 'ADC=977;REF_RAW=00000000' in probe_logger.rows[0]['detail']")
 result.update(status='APPLIED_REBOOT_VERIFIED',uid=applied['uid'],port='COM14',
               hardware_rewritten=True,files=hashes,ram_ar_responses=get('probe_responses'),
               sd_status=get('app.logger.sd_status'),log_drop_count=get('app.logger.drop_count'),
               host_mock_tests=37,ram_test_scope='Isolated mock protocol on real MicroPython; no product UART',
               calibration_enabled=get('config.CALIBRATION_SAMPLE_ENABLED'),
               serial_check_enabled=get('config.CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED'))
 print(json.dumps({key:value for key,value in result.items() if key!='files'},indent=2),flush=True)
except Exception as error:
 result['error']=repr(error)
 raise
finally:
 if resume:
  t.exec_raw_no_follow('app.run()')
  result['app_resumed']=True
 t.close()
 result['port_closed']=True
 (out/'Verification_Rev1.json').write_text(json.dumps(result,indent=2),encoding='utf8')
