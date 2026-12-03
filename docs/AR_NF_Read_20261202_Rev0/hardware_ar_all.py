"""実ARを1回だけ送り全10点を保存。校正書込み・FW配置・試行開始終了なし。"""
import hashlib
import json
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from mpremote.transport_serial import SerialTransport
from serial.tools import list_ports

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
sys.path.insert(0, str(ROOT))
from src.nf55_decode import decode_ar
from src.calibration_write import ar_reference_reply

OUT = BASE / ('Hardware_All_' + datetime.now(timezone(timedelta(hours=9))).strftime('%Y%m%d_%H%M%S'))
OUT.mkdir()
UID = '2d35a1e11ac125e3'
record = {'started_jst':datetime.now(timezone(timedelta(hours=9))).isoformat(),
          'mode':'native_AR_all_10_points','soft_reset':False,'firmware_changed':False,
          'calibration_write_sent':False,'trial_start_or_end_sent':False}
transport = None
resume = False

def run(code):
    out, err = transport.exec_raw(code, timeout=15)
    with (OUT/'Operations.jsonl').open('a', encoding='utf-8') as f:
        f.write(json.dumps({'code':code,'stdout':out.decode('utf-8','replace'),
                            'stderr':err.decode('utf-8','replace')},ensure_ascii=False)+'\n')
    if err:
        raise RuntimeError(err.decode('utf-8','replace'))
    return out.decode('utf-8','replace')

def get(expr):
    text = run("print('__JSON__'+json.dumps("+expr+")+'__END__')")
    return json.loads(text.rsplit('__JSON__',1)[1].split('__END__')[0])

try:
    ports = [p.device for p in list_ports.comports() if (p.serial_number or '').lower()==UID]
    assert len(ports)==1, repr(ports)
    record['port'] = ports[0]
    transport = SerialTransport(ports[0], timeout=2)
    transport.enter_raw_repl(soft_reset=False)
    run("import sys,machine,binascii,json,hashlib\nassert binascii.hexlify(machine.unique_id()).decode()=='"+UID+"'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is not None")
    resume = True
    actual = get("binascii.hexlify(hashlib.sha256(open('/src/calibration_write.py','rb').read()).digest()).decode()")
    known = {hashlib.sha256(p.read_bytes()).hexdigest() for p in (
        ROOT/'src/calibration_write.py',
        ROOT/'docs/AR_AD_Calc_Reference_20261202_Rev0/Deployment_Rev1/readback/src/calibration_write.py')}
    assert actual in known, 'Unknown implementation; no product command sent'
    record['installed_calibration_sha256'] = actual
    record['state_before'] = get("{'active':app.logger.active,'test_running':app.logger.test_running,'trial':app.logger.trial_id,'comm_busy':app._comm_busy(),'ate_tx':bool(app.server.tx) if app.server else False,'ate_pending':len(app.server.pending) if app.server else 0,'sd':app.logger.sd_status,'drop':app.logger.drop_count}")
    state = record['state_before']
    assert not state['comm_busy'] and not state['ate_tx'] and not state['ate_pending'], 'Busy; no AR sent'
    # 製品への指令はAR空DATAのみ。既存の100ms期限・再送なし設定を使用する。
    run("assert not app._comm_busy()\nassert app.server is None or (not app.server.tx and not app.server.pending)\nar_all_result=app.calibration_write._transact('AR',b'',140)")
    record['transaction'] = get("{'ok':ar_all_result.ok,'cmd':ar_all_result.cmd,'error':ar_all_result.error,'elapsed_ms':ar_all_result.elapsed_ms,'ambiguous':ar_all_result.ambiguous,'command_retry':ar_all_result.command_retry_count,'response_retry':ar_all_result.response_retry_count,'raw_hex':binascii.hexlify(ar_all_result.raw_response).decode(),'data_hex':binascii.hexlify(ar_all_result.response_data).decode()}")
    result = record['transaction']
    raw = bytes.fromhex(result['raw_hex'])
    (OUT/'AR_Response.bin').write_bytes(raw)
    if result['ok']:
        data = bytes.fromhex(result['data_hex'])
        decoded = decode_ar(data)
        points = []
        for target in ('DISCHG_I','BATT_V','ACDC12V_V','BATT_CHG','12VOUT_V'):
            for point in ('A','B'):
                prefix = 'AR_'+target+'_'+point
                ref = decoded[prefix+'_REF_RAW']
                points.append({'target':target,'point':point,'adc':decoded[prefix+'_ADC'],
                               'ref_raw':ref,'decimal_text':ar_reference_reply(ref,decimal=True)})
        record['points'] = points
        record['status'] = 'all_10_decoded'
    else:
        record['status'] = 'AR_communication_failed'
except Exception as exc:
    record['status'] = 'error'
    record['error'] = repr(exc)
finally:
    try:
        if resume:
            record['state_after'] = get("{'active':app.logger.active,'test_running':app.logger.test_running,'trial':app.logger.trial_id,'comm_busy':app._comm_busy()}")
            transport.exec_raw_no_follow('app.run()')
            time.sleep(.3)
            data = transport.serial.read(transport.serial.in_waiting)
            (OUT/'Resume.bin').write_bytes(data)
            record['app_resume_submitted'] = True
            record['resume_traceback'] = b'Traceback' in data
    finally:
        if transport:
            transport.close()
        record['port_closed'] = True
        (OUT/'Result.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
        lines = ['# 実AR全10点読出し試験', '', '日時: '+record['started_jst'], '', '結果: '+record.get('status','unknown'), '',
                 'NF55Gの実AR通信を確認。新FWのAR_READをATE実線から実行した試験とは区別する。',
                 'FW変更、校正書込み、試行開始/終了操作、soft resetは実施していない。', '']
        if 'transaction' in record:
            lines += ['通信結果: `'+json.dumps(record['transaction'],ensure_ascii=False)+'`', '']
        if 'points' in record:
            lines += ['|回路|点|ADC|REF原文|小数点付き十進表示|','|---|---|---:|---|---:|']
            lines += ['|{target}|{point}|{adc}|{ref_raw}|{decimal_text}|'.format(**p) for p in record['points']]
            lines += ['', '十進表示は実ARの整数REFを無丸めで表記したもの。.0は小数情報の保持を示すものではない。']
        lines += ['', '記録詳細: Result.json、Operations.jsonl、AR_Response.bin。通信成功を製品PASSとは判定しない。']
        (OUT/'Result.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
        print(json.dumps({'folder':str(OUT),**record},ensure_ascii=False,indent=2))
