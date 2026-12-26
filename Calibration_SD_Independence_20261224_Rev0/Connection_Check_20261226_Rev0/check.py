"""Read firmware hashes and check DMM INFO/IDN and QR ARM in RAM only."""
import json
from pathlib import Path
from datetime import datetime, timezone
from mpremote.transport_serial import SerialTransport

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
remote = SerialTransport('COM6', timeout=2)
entered = False
def run(code):
    out, err = remote.exec_raw(code, timeout=25)
    with (OUT / 'operations.jsonl').open('a', encoding='utf-8') as f:
        f.write(json.dumps(dict(code=code, out=out.decode('utf-8','replace'), err=err.decode('utf-8','replace'))) + '\n')
    if err:
        raise RuntimeError(err.decode('utf-8','replace'))
    return json.loads(out.decode().strip())

try:
    remote.enter_raw_repl(soft_reset=False)
    entered = True
    state = run('''import sys,json,machine,binascii,hashlib,time
app=getattr(sys.modules.get('src.main'),'active_app',None)
assert app is not None
assert binascii.hexlify(machine.unique_id()).decode()=='69f7d45962cfdfad'
print(json.dumps({'uid':binascii.hexlify(machine.unique_id()).decode(),'test_running':app.logger.test_running,'active':app.logger.active,'busy':app._comm_busy(),'sd':app.logger.sd_status,'qr_active':app.qr_write.active,'qr_state':app.qr_write.state,'calibration_enabled':app.calibration_write is not None}))
''')
    (OUT/'Initial_State.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
    assert not any(state[k] for k in ('test_running','active','busy','qr_active')), state
    paths = ['/main.py','/calibration_limits.py'] + ['/src/'+p.name for p in (ROOT/'src').glob('*.py')]
    hashes = run('''def digest(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  while True:
   b=f.read(512)
   if not b: break
   h.update(b)
 return binascii.hexlify(h.digest()).decode()
print(json.dumps({p:digest(p) for p in '''+repr(paths)+''' if p!='/src/config.py'}))''')
    import hashlib
    differences=[]
    for p,h in hashes.items():
        local=ROOT/('firmware/main.py' if p=='/main.py' else p.lstrip('/'))
        if hashlib.sha256(local.read_bytes()).hexdigest()!=h: differences.append(p)
    (OUT/'Firmware_Hashes.json').write_text(json.dumps(dict(hashes=hashes,differences=differences),indent=2),encoding='utf-8')
    info=run('''assert app.server is None or not app.server.has_work()
link=app.external_link
assert link is not None and not link.busy
link.start_management('INFO')
started=time.ticks_ms()
reply=None
while time.ticks_diff(time.ticks_ms(),started)<2500:
 link.poll()
 reply=link.take_reply()
 if reply is not None: break
 time.sleep_ms(1)
print(json.dumps({'reply':reply,'host_info':link.host_info,'expected_chipid':link.expected_chipid,'elapsed_ms':time.ticks_diff(time.ticks_ms(),started)}))''')
    dmm=run('''from src.external_instrument_contract import parse_monitor_request
assert not link.busy
link.start(parse_monitor_request(b'EXT_QUERY 10000 *IDN?'))
started=time.ticks_ms()
reply=None
while time.ticks_diff(time.ticks_ms(),started)<11000:
 link.poll()
 reply=link.take_reply()
 if reply is not None: break
 time.sleep_ms(1)
print(json.dumps({'reply':reply,'elapsed_ms':time.ticks_diff(time.ticks_ms(),started)}))''')
    qr=run('''from src.qr_write_session import QRWriteSession
original=app.qr_write
assert original.arm_host and original.transport is not None
probe=QRWriteSession(original.clock,original.nonce,original.transport,arm_host=True)
probe.sequence=original.sequence
probe.start_trial()
probe.start(3000)
started=time.ticks_ms()
while time.ticks_diff(time.ticks_ms(),started)<3100:
 probe.poll()
 if probe.state!='ARMING': break
 time.sleep_ms(1)
result={'state':probe.state,'error':probe.error,'arm_discarded':probe.arm_discarded,'seq':probe.last_seq,'elapsed_ms':time.ticks_diff(time.ticks_ms(),started)}
original.sequence=probe.sequence
probe.end_trial()
print(json.dumps(result))''')
    result=dict(time=datetime.now(timezone.utc).isoformat(),initial=state,firmware_differences=differences,dmm_host=info,dmm_idn=dmm,qr_arm=qr)
    (OUT/'Result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result))
finally:
    try:
        if entered:
            remote.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
            time_module=__import__('time');time_module.sleep(.4)
            pending=remote.serial.read(remote.serial.in_waiting)
            (OUT/'Resume_Output.bin').write_bytes(pending)
    finally:
        remote.close()
