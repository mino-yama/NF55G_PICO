"""Verify the installed parent firmware after reset and resume its normal service loop."""
import hashlib,json,time
from pathlib import Path
from mpremote.transport_serial import SerialTransport
OUT=Path(__file__).resolve().parent
M=json.loads((OUT/'deployment_manifest.json').read_text(encoding='utf8'))
expected=dict(M['before']);expected.update(M['candidate'])
t=None
for attempt in range(10):
    try:
        t=SerialTransport(M['port'],timeout=2)
        break
    except Exception:
        if attempt==9:raise
        time.sleep(1)
assert t is not None
def execute(code):
    out,err=t.exec_raw(code,timeout=40)
    with (OUT/'operations.jsonl').open('a',encoding='utf8') as f:
        f.write(json.dumps({'phase':'post_boot','code':code,'stdout':out.decode('utf8','replace'),'stderr':err.decode('utf8','replace')},ensure_ascii=False)+'\n')
    if err:raise RuntimeError(err.decode('utf8','replace'))
    return out.decode()
def evaluate(expr):
    return json.loads(execute('print(json.dumps('+expr+'))').strip().splitlines()[-1])
try:
    t.enter_raw_repl(soft_reset=False)
    execute('''import sys,os,machine,binascii,hashlib,json,gc
assert binascii.hexlify(machine.unique_id()).decode() == '''+repr(M['uid'])+'''
app=getattr(sys.modules.get('src.main'),'active_app',None)
assert app is not None
assert app.ate_uart is not None
assert app.external_link is not None and app.external_link.auto_recovery is True
def digest(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  while True:
   b=f.read(512)
   if not b:break
   h.update(b)
 return binascii.hexlify(h.digest()).decode()
''')
    hashes=evaluate('{p:digest(p) for p in '+repr(list(expected))+'}')
    assert hashes==expected,'post-reset files changed'
    state=evaluate("{'app_present':app is not None,'ate_uart_present':app.ate_uart is not None,'nf55_uart_present':app.nf55_uart is not None,'auto_recovery':app.external_link.auto_recovery,'external_error':app.external_error,'qr_error':app.qr_error,'qr_transport_ready':getattr(app.qr_write,'transport',None) is not None,'sd_status':app.logger.sd_status,'test_running':app.logger.test_running,'logger_active':app.logger.active,'comm_busy':app._comm_busy(),'drop_count':app.logger.drop_count}")
    assert state['external_error'] is None,state
    idn=evaluate("app.execute_ate_line('*IDN?')")
    assert idn=='NF55G_PICO_FIXTURE,Rev.0'
    execute('''from src.calibration_acquisition import decimal_response,measurement_reply,measurement_detail
from src.calibration_measurement import CalibrationMeasurements
assert decimal_response('-000.8033E+00')=='-0.8033'
assert decimal_response('+001.8500E+00')=='1.8500'
assert decimal_response('12')=='12.0'
verification_cache=CalibrationMeasurements()
verification_cache.start_trial()
verification_token=verification_cache.begin('BATT_CHG','A')
assert verification_cache.complete(verification_token,bytes.fromhex('2d3030302e38303333452d30330d0a'),'-000.8033E+00','mV')
assert measurement_reply(verification_cache,verification_token)=='-0.8033'
assert ':mV:' in measurement_detail(verification_cache,verification_token)
verification_cache.end_trial()
print('MICROPYTHON_DECIMAL_RESPONSE_VERIFIED')
''')
    result={'status':'BOOT_FILES_AND_DECIMAL_VERIFIED_RESUME_PENDING','uid':M['uid'],'port':M['port'],
            'hashes':hashes,'config_preserved':hashes['/src/config.py'],'boot':state,'local_idn':idn,
            'numeric_response_in_micropython':'-0.8033','hardware_dmm_acquisition_tested':False,
            'external_ate_wire_tested':False,'product_commands_sent':False,'resumed':False}
    (OUT/'runtime_verification.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    # Restarting the installed firmware service loop is part of the authorized firmware write.
    t.exec_raw_no_follow('app.run()')
    time.sleep(1)
    pending=t.serial.read(t.serial.in_waiting)
    (OUT/'resume_output.bin').write_bytes(pending)
    if b'Traceback' in pending:raise RuntimeError(pending.decode('utf8','replace'))
    result['status']='DEPLOYED_VERIFIED_APP_RESUMED'
    result['resumed']=True
    (OUT/'runtime_verification.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps({'status':result['status'],'uid':M['uid'],'file_count':len(hashes),'boot':state},indent=2))
finally:
    t.close()
