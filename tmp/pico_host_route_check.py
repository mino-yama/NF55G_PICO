"""Read-only Pico/host communication route check; no NF55G/DMM/QR product commands."""
import json
from mpremote.transport_serial import SerialTransport

PORT = "COM6"
UID = "69f7d45962cfdfad"
remote = SerialSerial = None
try:
    remote = SerialTransport(PORT, timeout=1)
    remote.enter_raw_repl(soft_reset=False)
    code = """import sys,os,machine,binascii,json
assert binascii.hexlify(machine.unique_id()).decode()=='69f7d45962cfdfad'
import src.config as cfg
m=sys.modules.get('src.main');a=getattr(m,'active_app',None) if m else None
assert a is not None
checks={}
for cmd in ('*IDN?','COMM_STATUS?','PICO_SELF_CHECK?','RTC_CHECK?','SD_STATUS?','LOG_DROP_COUNT?','FW_UPDATE','HOST_STATUS?','QR_STATUS?'):
 try:checks[cmd]=a.execute_ate_line(cmd)
 except Exception as exc:checks[cmd]='EXCEPTION:'+repr(exc)
print(json.dumps({'uid':binascii.hexlify(machine.unique_id()).decode(),'version':sys.version,'app':True,'idle':not a._comm_busy() and not a.logger.test_running and not a.logger.active,'comm_busy':a._comm_busy(),'test_running':a.logger.test_running,'logger_active':a.logger.active,'logger_status':a.logger.status(),'settings':{'EXTERNAL_INSTRUMENT_ENABLED':cfg.EXTERNAL_INSTRUMENT_ENABLED,'EXTERNAL_HOST_CHIPID':cfg.EXTERNAL_HOST_CHIPID,'QR_HOST_ENABLED':cfg.QR_HOST_ENABLED,'QR_HOST_ARM_ENABLED':cfg.QR_HOST_ARM_ENABLED,'CALIBRATION_SAMPLE_ENABLED':cfg.CALIBRATION_SAMPLE_ENABLED,'ATE_RESPONSE_TERMINATOR':cfg.ATE_RESPONSE_TERMINATOR},'checks':checks,'nf55g_tx_bytes':getattr(a,'nf55_tx_bytes',None),'product_transaction':a.protocol.last_result is not None}))
"""
    stdout, stderr = remote.exec_raw(code, timeout=10)
    if stderr:
        raise RuntimeError(stderr.decode("utf-8", "replace"))
    text = stdout.decode("utf-8", "replace").strip()
    print(text)
finally:
    if remote:
        try:
            remote.exec_raw_no_follow("import sys\nm=sys.modules.get('src.main')\na=getattr(m,'active_app',None) if m else None\nif a is not None:a.run()")
        except Exception:
            pass
        remote.close()
