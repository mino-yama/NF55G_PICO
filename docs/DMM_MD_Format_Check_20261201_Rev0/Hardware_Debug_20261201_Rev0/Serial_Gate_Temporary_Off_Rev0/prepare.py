import json,hashlib,shutil
from pathlib import Path
from mpremote.transport_serial import SerialTransport
out=Path(__file__).resolve().parent
root=out.parents[3]
previous=out.parent/'Latest_FW_20261201_Rev0'
baseline=json.loads((out.parent/'Charge_B_Limit_20261201_Rev0/Deployment_Result_Rev0.json').read_text(encoding='utf8'))['after_hashes']
t=SerialTransport('COM14',timeout=2)
resume=False
def run(code):
 a,b=t.exec_raw(code,timeout=45)
 with (out/'prepare_operations.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps({'code':code,'stdout':a.decode('utf8','replace'),'stderr':b.decode('utf8','replace')})+'\n')
 if b:raise RuntimeError(b.decode('utf8','replace'))
 return a.decode('utf8','replace')
try:
 t.enter_raw_repl(soft_reset=False)
 run("import sys,machine,binascii,json\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is not None\nassert not app._comm_busy()")
 resume=True
 run("if app.logger.active or app.logger.test_running:\n assert app.execute_ate_line('TEST_END')=='OK'\napp.service_once()\nassert not app.logger.active and not app.logger.test_running\nassert not app.logger.queue\nassert app.logger.sd_sink.file is None")
 shutil.copytree(previous/'payload',out/'payload')
 (out/'payload/calibration_limits.py').write_bytes((root/'calibration_limits.py').read_bytes())
 for target,want in baseline.items():
  assert hashlib.sha256((out/'payload'/target.lstrip('/')).read_bytes()).hexdigest()==want
 (out/'backup').mkdir()
 for target in ('/src/calibration_write.py','/src/config.py'):
  data=t.fs_readfile(target)
  assert hashlib.sha256(data).hexdigest()==baseline[target]
  (out/'backup'/Path(target).name).write_bytes(data)
 code=(root/'src/calibration_write.py').read_bytes()
 (out/'payload/src/calibration_write.py').write_bytes(code)
 cfg=(out/'payload/src/config.py').read_text(encoding='utf8')
 assert 'CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED' not in cfg
 cfg+='\n# 2026-12-01 ユーザー指定：000001限定の号機照合を暫定停止。FW・INFO・範囲保護は維持。\nCALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED = False\n'
 (out/'payload/src/config.py').write_text(cfg,encoding='utf8')
 candidate={p:hashlib.sha256((out/'payload'/p.lstrip('/')).read_bytes()).hexdigest() for p in baseline}
 m={'release_id':'NF55G_Pico_20261201_SerialGateOff_Rev0','uid':'2d35a1e11ac125e3','port':'COM14','status':'candidate','targets':['/src/calibration_write.py','/src/config.py'],'before':baseline,'candidate':candidate}
 (out/'Candidate_Manifest_Rev0.json').write_text(json.dumps(m,indent=2),encoding='utf8')
 print('TRIAL_ENDED; TWO_FILES_BACKED_UP; PAYLOAD_PREPARED',flush=True)
finally:
 if resume:t.exec_raw_no_follow('app.run()')
 t.close()
