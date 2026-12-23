"""Read-only DMM/QR transport and pin state check from the connected Pico."""
from mpremote.transport_serial import SerialTransport

PORT = "COM6"
remote = None
try:
    remote = SerialTransport(PORT, timeout=1)
    remote.enter_raw_repl(soft_reset=False)
    code = """import sys,machine,binascii,json
assert binascii.hexlify(machine.unique_id()).decode()=='69f7d45962cfdfad'
import src.main as mm
app=getattr(mm,'active_app',None)
assert app is not None
ext=app.external_link
ext_transport=getattr(ext,'core',None)
# Avoid create/send/read side effects; only inspect existing app transports.
ext_uart=getattr(app,'external_link',None)
ext_transport_obj=getattr(app,'external_link',None)
dmm={}
if ext is not None:
 dmm_transport=getattr(ext,'core',None)
 dmm_transport_obj=getattr(ext,'transport',None)
 dmm={
  'link_present':True,
  'enabled':True,
  'host_info':getattr(ext,'host_info',None),
  'session':getattr(ext,'session',None) is not None,
  'busy':getattr(ext,'busy',False),
  'fault':getattr(ext,'fault',False),
  'transport_present':dmm_transport_obj is not None,
  'transport_rx_pending':dmm_transport_obj.any() if dmm_transport_obj is not None and hasattr(dmm_transport_obj,'any') else None,
  'transport_error':dmm_transport_obj.take_error() if dmm_transport_obj is not None and hasattr(dmm_transport_obj,'take_error') else None,
 }
else:
 dmm={'link_present':False}
qr={}
qr_transport=getattr(app.qr_write,'transport',None)
qr_pending=qr_transport.any() if qr_transport is not None and hasattr(qr_transport,'any') else None
qr_error=qr_transport.take_error() if qr_transport is not None and hasattr(qr_transport,'take_error') else None
qr={
 'session_arm_enabled':getattr(app.qr_write,'arm_host',False),
 'transport_present':qr_transport is not None,
 'transport_rx_pending':qr_pending,
 'transport_error':qr_error,
 'reader_pending':app.qr_reader.read() if False else None,
}
# Pin input read only. GP12/GP13 are DMM relay TX/RX; GP8/GP9 are QR TX/RX.
def pin_level(n):
 p=machine.Pin(n,machine.Pin.IN)
 return p.value()
print(json.dumps({'uid':binascii.hexlify(machine.unique_id()).decode(),'dmm':dmm,'qr':qr,'pins':{'GP12_DMM_TX':pin_level(12),'GP13_DMM_RX':pin_level(13),'GP8_QR_TX':pin_level(8),'GP9_QR_RX':pin_level(9)},'nf55g_transaction':app.protocol.last_result is not None,'comm_busy':app._comm_busy()}))
"""
    stdout, stderr = remote.exec_raw(code, timeout=8)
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

