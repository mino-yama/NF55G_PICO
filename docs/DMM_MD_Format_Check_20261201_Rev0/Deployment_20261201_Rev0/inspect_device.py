"""Read the currently connected Pico identity and fixture role; no file writes or app start."""
import json
from pathlib import Path
from mpremote.transport_serial import SerialTransport
OUT = Path(__file__).resolve().parent
transport = SerialTransport('COM14', timeout=2)
try:
    transport.enter_raw_repl(soft_reset=False)
    code = '''import os,sys,machine,binascii,json
app=getattr(sys.modules.get('src.main'),'active_app',None)
print(json.dumps({'uid':binascii.hexlify(machine.unique_id()).decode(),
 'uname':str(os.uname()),'root':os.listdir('/'),'app_present':app is not None,
 'test_running':app.logger.test_running if app else None,
 'logger_active':app.logger.active if app else None,
 'comm_busy':app._comm_busy() if app else None}))
'''
    out, err = transport.exec_raw(code, timeout=15)
    (OUT/'initial_probe_stdout.txt').write_bytes(out)
    (OUT/'initial_probe_stderr.txt').write_bytes(err)
    if err:
        raise RuntimeError(err.decode('utf8','replace'))
    print(out.decode())
finally:
    transport.close()
