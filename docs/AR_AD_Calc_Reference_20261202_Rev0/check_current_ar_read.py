"""既存試行のAR参考表示だけを共通ATE入口から確認。リセット・製品指令なし。"""
import hashlib
import json
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from mpremote.transport_serial import SerialTransport
from serial.tools import list_ports

BASE = Path(__file__).resolve().parent
OUT = BASE / ('Current_AR_Read_' + datetime.now(timezone(timedelta(hours=9))).strftime('%Y%m%d_%H%M%S'))
OUT.mkdir()
UID = '2d35a1e11ac125e3'
record = {'started_jst': datetime.now(timezone(timedelta(hours=9))).isoformat(),
          'results': {}, 'soft_reset': False, 'firmware_changed': False}
ports = [p.device for p in list_ports.comports() if (p.serial_number or '').lower() == UID]
assert len(ports) == 1, repr(ports)
transport = SerialTransport(ports[0], timeout=2)
resume = False

def run(code):
    out, err = transport.exec_raw(code, timeout=15)
    with (OUT / 'Operations.jsonl').open('a', encoding='utf-8') as f:
        f.write(json.dumps({'code': code, 'stdout': out.decode('utf-8', 'replace'),
                            'stderr': err.decode('utf-8', 'replace')}, ensure_ascii=False) + '\n')
    if err:
        raise RuntimeError(err.decode('utf-8', 'replace'))
    return out.decode('utf-8', 'replace')

def get(expr):
    value = run("print('__JSON__'+json.dumps(" + expr + ")+'__END__')")
    return json.loads(value.rsplit('__JSON__', 1)[1].split('__END__')[0])

try:
    transport.enter_raw_repl(soft_reset=False)
    run("import sys,machine,binascii,json,hashlib\nassert binascii.hexlify(machine.unique_id()).decode()=='" + UID + "'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is not None")
    resume = True
    expected = hashlib.sha256((BASE / 'Deployment_Rev1/readback/src/calibration_write.py').read_bytes()).hexdigest()
    actual = get("binascii.hexlify(hashlib.sha256(open('/src/calibration_write.py','rb').read()).digest()).decode()")
    assert actual == expected, 'Unverified calibration implementation'
    record['implementation_sha256'] = actual
    record['state'] = get("{'trial':app.logger.trial_id,'active':app.logger.active,'test_running':app.logger.test_running,'comm_busy':app._comm_busy(),'ate_tx':bool(app.server.tx) if app.server else False,'ate_pending':len(app.server.pending) if app.server else 0,'references':{str(k):v['value'] for k,v in app.calibration_write.calculated.items()}}")
    assert not record['state']['comm_busy'], 'Communication busy; no commands executed'
    assert not record['state']['ate_tx'] and not record['state']['ate_pending'], 'ATE work pending; no commands executed'
    for target, point in [('DISCHG_I','B'),('DISCHG_I','A'),('BATT_CHG','B'),('BATT_CHG','A'),('BATT_V','A'),('BATT_V','B')]:
        command = 'AR_READ_' + target + ' ' + point
        record['results'][command] = get('app.execute_ate_line(' + repr(command) + ')')
    record['status'] = 'completed'
    record['nf55g_commands_sent'] = 0
except Exception as exc:
    record['status'] = 'error'
    record['error'] = repr(exc)
finally:
    try:
        if resume:
            transport.exec_raw_no_follow('app.run()')
            time.sleep(.3)
            data = transport.serial.read(transport.serial.in_waiting)
            (OUT / 'Resume.bin').write_bytes(data)
            record['resume_traceback'] = b'Traceback' in data
            record['app_resume_submitted'] = True
    finally:
        transport.close()
        record['port_closed'] = True
        (OUT / 'Result.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps({'folder': str(OUT), **record}, ensure_ascii=False, indent=2))
