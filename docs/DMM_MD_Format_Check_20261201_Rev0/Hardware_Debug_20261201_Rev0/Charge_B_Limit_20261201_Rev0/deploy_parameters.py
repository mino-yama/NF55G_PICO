"""校正設定1件だけを退避・配置し、再起動後に読込値を確認する。製品AD/ARは送信しない。"""
import hashlib
import json
import time
from pathlib import Path
from mpremote.transport_serial import SerialTransport

out = Path(__file__).resolve().parent
baseline = json.loads((out.parent / 'Latest_FW_20261201_Rev0/Final_Status_Rev0.json').read_text(encoding='utf8'))
expected = baseline['files'].copy()
data = (out / 'calibration_limits.py').read_bytes()
sha = lambda value: hashlib.sha256(value).hexdigest()
assert 'Ran 649 tests' in (out / 'Host_Mock_Test_Rev0.log').read_text(encoding='utf-8-sig')
assert (out / 'Host_Mock_Test_Rev0.log').read_text(encoding='utf-8-sig').rstrip().endswith('OK')
assert not (out / 'Deployment_Result_Rev0.json').exists()
target = '/calibration_limits.py'
stage = '/_cal_limits_20261201_rev0.stage'
backup = '/_cal_limits_before_20261201_rev0.py'
t = None
resume = False
result = {'status': 'PREPARING', 'port': 'COM14', 'uid': baseline.get('uid', '2d35a1e11ac125e3'),
          'product_ad_ar_sent': False, 'latest_approved': False}

def execute(code):
    stdout, stderr = t.exec_raw(code, timeout=40)
    with (out / 'device_operations.jsonl').open('a', encoding='utf8') as file:
        file.write(json.dumps({'code': code, 'stdout': stdout.decode('utf8', 'replace'),
                               'stderr': stderr.decode('utf8', 'replace')}, ensure_ascii=False) + '\n')
    if stderr:
        raise RuntimeError(stderr.decode('utf8', 'replace'))
    return stdout.decode('utf8', 'replace')

def evaluate(expr):
    text = execute("print(chr(10)+'__PARAM_JSON__'+json.dumps(" + expr + ")+ '__PARAM_END__')")
    return json.loads(text.split('__PARAM_JSON__')[-1].split('__PARAM_END__')[0])

header = """import sys,os,machine,binascii,hashlib,json
assert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'
app=getattr(sys.modules.get('src.main'),'active_app',None)
assert app is not None
assert not app._comm_busy()
def digest(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  while True:
   chunk=f.read(512)
   if not chunk:break
   h.update(chunk)
 return binascii.hexlify(h.digest()).decode()
def exists(path):
 try:os.stat(path);return True
 except OSError as err:
  if err.args[0]==2:return False
  raise
"""
try:
    t = SerialTransport('COM14', timeout=2)
    t.enter_raw_repl(soft_reset=False)
    execute(header)
    resume = True
    execute("assert not app.logger.active and not app.logger.test_running, 'Active trial; no change'\napp.service_once()\nassert not app.logger.queue\nassert app.logger.sd_sink.file is None")
    hashes = evaluate('{p:digest(p) for p in ' + repr(list(expected)) + '}')
    assert hashes == expected, 'Installed files differ from recorded baseline'
    before = t.fs_readfile(target)
    (out / 'before_calibration_limits.py').write_bytes(before)
    result['before_hashes'] = hashes
    result['before_revision'] = evaluate('__import__("calibration_limits").SETTINGS_REV')
    execute('assert not exists(' + repr(stage) + ') and not exists(' + repr(backup) + ')')
    t.fs_writefile(stage, data)
    execute('assert digest(' + repr(stage) + ')==' + repr(sha(data)) + '\ncompile(open(' + repr(stage) + ", 'rb').read(), 'calibration_limits.py', 'exec')")
    execute('os.rename(' + repr(target) + ',' + repr(backup) + ')\ntry:\n os.rename(' + repr(stage) + ',' + repr(target) + ')\n assert digest(' + repr(target) + ')==' + repr(sha(data)) + '\nexcept Exception:\n if exists(' + repr(target) + '):os.rename(' + repr(target) + ',' + repr(stage) + ')\n os.rename(' + repr(backup) + ',' + repr(target) + ')\n raise\nif hasattr(os,"sync"):os.sync()')
    readback = t.fs_readfile(target)
    assert readback == data
    (out / 'readback_calibration_limits.py').write_bytes(readback)
    expected[target] = sha(data)
    result.update(status='WRITTEN_READBACK_VERIFIED', device_backup=backup, parameters_sha256=sha(data))
    (out / 'Deployment_Result_Rev0.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    t.exec_raw_no_follow('import machine; machine.reset()')
    resume = False
    t.close()
    t = None
    time.sleep(2)
    for attempt in range(12):
        try:
            t = SerialTransport('COM14', timeout=2)
            break
        except Exception:
            if attempt == 11: raise
            time.sleep(1)
    t.enter_raw_repl(soft_reset=False)
    execute(header)
    resume = True
    after = evaluate('{p:digest(p) for p in ' + repr(list(expected)) + '}')
    assert after == expected
    execute("from src import calibration_guard as guard\nfrom src.calibration_write import absolute_write_value,encode_ad_value\nassert guard.settings.SETTINGS_REV=='20261201-Rev0'\nassert guard.settings.BATT_CHG_B_UPPER==0.9\nparameter_checks=[]\nfor point,text in [('B','-0.8086'),('B','0.9'),('B','0.9000000001'),('A','0.8086')]:\n magnitude=absolute_write_value(text)\n verdict=guard.check_value('BATT_CHG',point,magnitude,encode_ad_value(magnitude))\n parameter_checks.append([point,text,verdict or 'ALLOW'])\nassert [row[2] for row in parameter_checks]==['ALLOW','ALLOW','RANGE','RANGE']")
    result.update(status='APPLIED_REBOOT_VERIFIED', after_hashes=after,
                  loaded_revision=evaluate('guard.settings.SETTINGS_REV'),
                  limits=evaluate("{target:{point:[getattr(guard.settings,target+'_'+point+'_LOWER'),getattr(guard.settings,target+'_'+point+'_UPPER')] for point in ('A','B')} for target in guard.TARGETS}"),
                  pure_guard_checks=evaluate('parameter_checks'),
                  sd_status=evaluate('app.logger.sd_status'))
    print(json.dumps(result, indent=2), flush=True)
except Exception as error:
    result['error'] = repr(error)
    raise
finally:
    if t is not None:
        try:
            if resume:
                t.exec_raw_no_follow('app.run()')
                result['app_resumed'] = True
        finally:
            t.close()
    (out / 'Deployment_Result_Rev0.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')
