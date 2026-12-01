"""RAM限定のQR HOST診断。製品通信・FW書込みなし、終了時に元状態を復元。"""
import json
import time
import traceback
import sys
import struct
from pathlib import Path
from mpremote.transport_serial import SerialTransport

out = Path(__file__).resolve().parent
if len(sys.argv)>1:
    subdir = sys.argv[1]
    assert subdir and all(c.isalnum() or c in '_-' for c in subdir)
    out = out/subdir
    out.mkdir(exist_ok=True)
assert not (out / 'Capture_Rev0.json').exists()
t = None
resume = False
installed = False
result = {'firmware_written': False, 'product_commands_sent': False}

def run(code, timeout=12):
    stdout, stderr = t.exec_raw(code, timeout=timeout)
    if stderr:
        raise RuntimeError(stderr.decode('utf8', 'replace'))
    return stdout.decode('utf8', 'replace')

try:
    t = SerialTransport('COM14', timeout=2)
    for attempt in range(3):
        try:
            t.enter_raw_repl(soft_reset=False)
            break
        except Exception:
            if attempt == 2:
                raise
            time.sleep(1)
    run("import sys,machine,binascii,json,time\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is not None,'Application unavailable'")
    resume = True
    run("assert not app._comm_busy()\nassert app.server is None or not app.server.has_work(),'ATE pending'\nqrdiag_q=app.qr_write\nqrdiag_saved=qrdiag_q.__dict__.copy()\nqrdiag_cls=type(qrdiag_q)\nqrdiag_original=qrdiag_cls._record\nqrdiag_events=[]\ndef qrdiag_record(self,line):\n try:\n  seq,ms,kind,addr,inst,size,payload=__import__('struct').unpack('<IIBBBB64s',binascii.unhexlify(line[1:]))\n  if kind in (1,3,7,8,9,10,13,16,17) and len(qrdiag_events)<32:\n   qrdiag_events.append([seq,ms,kind,addr,inst,size,binascii.hexlify(payload[:size]).decode(),self.state])\n except Exception:pass\n qrdiag_original(self,line)\nqrdiag_cls._record=qrdiag_record")
    installed = True
    print('CAPTURE_READY: 同じQRを1回読み取ってください（50秒間）', flush=True)
    text = run("qrdiag_q.start_trial()\nqrdiag_token=qrdiag_q.start(60000)\nqrdiag_start=time.ticks_ms()\nwhile time.ticks_diff(time.ticks_ms(),qrdiag_start)<50000:\n qrdiag_q.poll()\n if qrdiag_q.state in ('ERROR','READY'):break\n machine.idle()\nprint('__QR_DIAG__'+json.dumps({'state':qrdiag_q.state,'error':qrdiag_q.error,'arm_host':qrdiag_q.arm_host,'events':qrdiag_events,'elapsed_ms':time.ticks_diff(time.ticks_ms(),qrdiag_start)}))", timeout=58)
    result['capture'] = json.loads(text.split('__QR_DIAG__', 1)[1].strip())
    result['decoded_details'] = []
    for event in result['capture']['events']:
        if event[2]==13 and event[5]==20:
            reason,version,position,digits,value,modifier,key,size,report=struct.unpack('<BBBBIBBH8s',bytes.fromhex(event[6]))
            result['decoded_details'].append({'reason':reason,'version':version,'character_position_zero_based':position,
                'alt_digits_before_report':digits,'alt_value_before_report':value,'unicode_candidate':f'U+{value:04X}',
                'previous_modifier':modifier,'previous_key':key,'report_size':size,'hid_hex':report.hex()})
except Exception as exc:
    result.update(error=repr(exc), traceback=traceback.format_exc())
finally:
    if t is not None:
        try:
            if installed:
                run('qrdiag_cls._record=qrdiag_original\nfor k,v in qrdiag_saved.items():setattr(qrdiag_q,k,v)')
                result['ram_state_restored'] = True
        except Exception as exc:
            result['restore_error'] = repr(exc)
        finally:
            if resume:
                try:
                    t.exec_raw_no_follow('app.run()')
                    result['application_resumed'] = True
                except Exception as exc:
                    result['resume_error'] = repr(exc)
            t.close()
    result['port_closed'] = True
    (out / 'Capture_Rev0.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
