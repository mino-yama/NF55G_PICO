"""親Picoの1ファイルだけを退避・段階配置・再起動後照合する。製品指令は送らない。"""
import hashlib
import json
from pathlib import Path
import time
from mpremote.transport_serial import SerialTransport

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
UID = '2d35a1e11ac125e3'
TARGET = '/src/calibration_write.py'
STAGE = '/src/_cal_sd_stage_20261224.txt'
BACKUP = '/src/_cal_sd_before_20261224.txt'


def save(name, obj):
    (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def execute(t, code):
    out, err = t.exec_raw(code, timeout=45)
    with (OUT / 'operations.jsonl').open('a', encoding='utf-8') as f:
        f.write(json.dumps({'code': code, 'out': out.decode('utf-8', 'replace'),
                            'err': err.decode('utf-8', 'replace')}, ensure_ascii=False) + '\n')
    if err:
        raise RuntimeError(err.decode('utf-8', 'replace'))
    return out.decode()


def evaluate(t, expr):
    return json.loads(execute(t, 'print(json.dumps(' + expr + '))').strip())


HEADER = '''import sys,os,json,machine,binascii,hashlib,gc
app=getattr(sys.modules.get('src.main'),'active_app',None)
assert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'
assert app is not None
def digest(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  while True:
   b=f.read(512)
   if not b: break
   h.update(b)
 return binascii.hexlify(h.digest()).decode()
'''


def state(t):
    return evaluate(t, "{'uid':binascii.hexlify(machine.unique_id()).decode(),'test_running':app.logger.test_running,'active':app.logger.active,'busy':app._comm_busy(),'sd':app.logger.sd_status,'recovery':app.logger.recovery_pending,'calibration_enabled':app.calibration_write is not None}")


def resume(t):
    t.exec_raw_no_follow('app.run()')
    time.sleep(1)
    data = t.serial.read(t.serial.in_waiting)
    (OUT / 'resume_output.bin').write_bytes(data)
    assert b'Traceback' not in data


def main():
    t = SerialTransport('COM14', timeout=2)
    restart = False
    try:
        t.enter_raw_repl(soft_reset=False)
        execute(t, HEADER)
        initial = state(t)
        save('Initial_State.json', initial)
        assert not any(initial[k] for k in ('test_running', 'active', 'busy')), initial
        paths = evaluate(t, "['/src/'+n for n in os.listdir('/src') if n.endswith(('.py','.mpy'))]+['/'+n for n in os.listdir('/') if n.endswith(('.py','.mpy'))]")
        before = evaluate(t, '{p:digest(p) for p in ' + repr(paths) + '}')
        for path in paths:
            data = t.fs_readfile(path)
            assert hashlib.sha256(data).hexdigest() == before[path]
            dest = OUT / 'backup' / path.lstrip('/')
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        old = (OUT / 'backup' / TARGET.lstrip('/')).read_bytes()
        assert old == (OUT.parent / 'calibration_write_before.py.txt').read_bytes(), 'Device source differs from reviewed baseline'
        candidate = (ROOT / 'src/calibration_write.py').read_bytes()
        sha = hashlib.sha256(candidate).hexdigest()
        (OUT / 'payload').mkdir()
        (OUT / 'payload/calibration_write.py').write_bytes(candidate)
        save('Manifest.json', {'before': before, 'target': TARGET, 'candidate': sha})
        execute(t, 'assert ' + repr(STAGE.rsplit('/', 1)[1]) + ' not in os.listdir("/src"); assert ' + repr(BACKUP.rsplit('/', 1)[1]) + ' not in os.listdir("/src")')
        t.fs_writefile(STAGE, candidate)
        execute(t, 'gc.collect(); compile(open(' + repr(STAGE) + ',"rb").read(),"/src/calibration_write.py","exec")')
        assert evaluate(t, 'digest(' + repr(STAGE) + ')') == sha
        assert before == evaluate(t, '{p:digest(p) for p in ' + repr(paths) + '}')
        execute(t, 'os.rename(' + repr(TARGET) + ',' + repr(BACKUP) + ')\ntry:\n os.rename(' + repr(STAGE) + ',' + repr(TARGET) + ')\nexcept:\n os.rename(' + repr(BACKUP) + ',' + repr(TARGET) + ')\n raise\nos.sync()')
        expected = dict(before)
        expected[TARGET] = sha
        assert evaluate(t, '{p:digest(p) for p in ' + repr(paths) + '}') == expected
        data = t.fs_readfile(TARGET)
        (OUT / 'readback_calibration_write.py.txt').write_bytes(data)
        assert data == candidate
        save('Applied.json', {'files': 1, 'all_hashes_matched': len(paths), 'uid': UID})
        t.exec_raw_no_follow('machine.reset()')
        restart = True
    finally:
        if not restart:
            try:
                resume(t)
            finally:
                t.close()
        else:
            t.close()
    time.sleep(3)
    t = SerialTransport('COM14', timeout=2)
    try:
        t.enter_raw_repl(soft_reset=False)
        execute(t, HEADER)
        final = state(t)
        assert not any(final[k] for k in ('test_running', 'active', 'busy'))
        assert final['calibration_enabled']
        after = evaluate(t, '{p:digest(p) for p in ' + repr(paths) + '}')
        assert after == expected
        save('Post_Boot_Hashes.json', after)
        save('Verification.json', {'state': final, 'all_hashes_matched': len(after),
                                  'product_commands_sent': False})
    finally:
        try:
            resume(t)
        finally:
            t.close()
    save('Completed.json', {'status': 'deployed_verified_app_resumed_port_closed', 'uid': UID})
    print('DEPLOYED_VERIFIED_APP_RESUMED_PORT_CLOSED', flush=True)


if __name__ == '__main__':
    main()
