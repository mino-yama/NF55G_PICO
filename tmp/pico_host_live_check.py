"""Single-shot read-only HOST_INFO/DMM query check through the deployed Pico."""
import json
from mpremote.transport_serial import SerialTransport

PORT = "COM6"
remote = None
try:
    remote = SerialTransport(PORT, timeout=1)
    remote.enter_raw_repl(soft_reset=False)
    code = """import sys,machine,binascii,json,time
assert binascii.hexlify(machine.unique_id()).decode()=='69f7d45962cfdfad'
import src.main as mainmod
app=getattr(mainmod,'active_app',None)
assert app is not None
peer=None
try:
 peer=app.server.uart
except Exception:
 pass
# Host management only. No DMM range/measurement, QR scan, NF55G or product command.
print(json.dumps({'start_host_info':app.execute_ate_line('HOST_INFO? METER')}))
for _ in range(12):
 app.service_once()
 time.sleep_ms(100)
reply=app.take_external_response()
print(json.dumps({'end_host_info':reply,'host_info':getattr(app.external_link,'host_info',None),'host_fault':getattr(app.external_link,'fault',None),'busy':getattr(app.external_link,'busy',None),'nf55g_transaction':app.protocol.last_result is not None,'comm_busy':app._comm_busy()}))
"""
    stdout, stderr = remote.exec_raw(code, timeout=12)
    if stderr:
        raise RuntimeError(stderr.decode("utf-8", "replace"))
    print(stdout.decode("utf-8", "replace").strip())
finally:
    if remote:
        try:
            remote.exec_raw_no_follow("import sys\nm=sys.modules.get('src.main')\na=getattr(m,'active_app',None) if m else None\nif a is not None:a.run()")
        except Exception:
            pass
        remote.close()
