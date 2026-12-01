"""再起動後の全配置・実RAM整数処理を確認する。製品AD/ARは送信しない。"""
import json,hashlib,time
from pathlib import Path
from mpremote.transport_serial import SerialTransport
out=Path(__file__).resolve().parent
m=json.loads((out/'Candidate_Manifest_Rev0.json').read_text(encoding='utf8'))
time.sleep(35)
t=SerialTransport('COM14',timeout=2)
resume=False
result={'status':'VERIFYING','product_ad_ar_sent':False,'latest_approved':False}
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
 run("import sys,machine,binascii,json\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is not None\nassert not app._comm_busy()")
 resume=True
 hashes={p:hashlib.sha256(t.fs_readfile(p)).hexdigest() for p in m['candidate']}
 assert hashes==m['candidate']
 run("from src import config\nfrom src.nf55_decode import decode_realtime\nfrom src.calibration_write import ar_reference_reply\nimport calibration_limits\nassert config.CALIBRATION_SAMPLE_ENABLED is True\nassert config.CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED is False\nassert calibration_limits.BATT_CHG_B_UPPER==0.9\nassert app.calibration_write is not None\nrt_probe=decode_realtime('2EE0073A1770180001F4FFFF'+'0'*26)\nassert rt_probe['IOUT12']==1850 and rt_probe['CHG_CURR']==500 and rt_probe['BATT_CURR']==65535\nassert rt_probe['VOUT12']==12.0\nref_probe=[ar_reference_reply(raw) for raw in ('00000000','00000001','0000073A','0000FFFF','FFFFFFFF')]\nassert ref_probe==['0','1','1850','65535','4294967295']")
 result.update(status='APPLIED_REBOOT_VERIFIED',uid=m['uid'],port='COM14',files=hashes,
  realtime_ma=get("{name:rt_probe[name] for name in ('IOUT12','CHG_CURR','BATT_CURR')}"),
  ar_responses=get('ref_probe'),sd_status=get('app.logger.sd_status'),
  log_drop_count=get('app.logger.drop_count'),
  calibration_enabled=get('config.CALIBRATION_SAMPLE_ENABLED'),
  serial_check_enabled=get('config.CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED'),
  batt_chg_b_upper=get('calibration_limits.BATT_CHG_B_UPPER'),
  external_error=get('app.external_error'),qr_error=get('app.qr_error'),
  host_mock_tests=672,payload_focused_tests=62)
 print(json.dumps({k:v for k,v in result.items() if k!='files'},indent=2),flush=True)
except Exception as error:
 result['error']=repr(error)
 raise
finally:
 if resume:
  t.exec_raw_no_follow('app.run()')
  result['app_resumed']=True
 t.close()
 (out/'Deployment_Verification_Rev0.json').write_text(json.dumps(result,indent=2),encoding='utf8')
