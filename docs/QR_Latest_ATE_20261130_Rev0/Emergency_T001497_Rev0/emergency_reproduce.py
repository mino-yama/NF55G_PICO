import ast, binascii, difflib, hashlib, json, struct, subprocess, sys, types
from pathlib import Path
ROOT=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
sys.path.insert(0,str(ROOT))
from src import config
from src.frame import build_frame
from src.mock_nf55g import FakeClock, MockUART, MockNF55GScenario, ScenarioStep
from src.nf55_protocol import NF55Protocol
from src.qr_write_session import QRWriteSession

def erp_case(delay):
    clock=FakeClock(); uart=MockUART(clock,MockNF55GScenario([
        ScenarioStep.ack_response('SE','190100000000000',ack_delay_ms=8,response_delay_ms=delay),
        ScenarioStep.ack_timeout()]))
    protocol=NF55Protocol(uart,clock);trace=[]
    protocol.trace_hook=lambda direction,raw:trace.append({'ms':clock.ticks_ms(),'direction':direction,'hex':raw.hex()})
    result=protocol.transact('SE',b'1000',t2_ms=100)
    return {'response_delay_ms':delay,'ok':result.ok,'error':result.error,'retries':result.command_retry_count,
            'elapsed_ms':result.elapsed_ms,'states':protocol.state_trace,'trace':trace}

def record(seq,kind,payload):
    return b'@'+binascii.hexlify(struct.pack('<IIBBBB64s',seq,seq*10,kind,1,0,len(payload),payload))

def qr_case(order,cls=QRWriteSession):
    from tests.test_qr_ss_workflow import QR, QRPort
    q=cls(FakeClock(),'0123456789abcdef',QRPort(),arm_host=True)
    q.start_trial();q.start(10000);q.arm_request=b''
    q._record(record(1,16,q.host_id+b'\0'));assert q.state=='READING'
    transitions=[]
    for seq,kind in enumerate(order,2):
        payload=q.host_id+QR.encode() if kind==17 else b'\x08'
        q._record(record(seq,kind,payload))
        transitions.append({'kind':kind,'state':q.state,'error':q.error,'ignored':q.ignored})
    return {'order':order,'transitions':transitions}

cases=[erp_case(80),erp_case(125)]
assert cases[0]['ok'] and cases[0]['retries']==0
assert cases[1]['error']=='ACK_TIMEOUT' and cases[1]['retries']==1
assert cases[1]['states'].index('WAIT_RESPONSE')<cases[1]['states'].index('COMMAND_RETRY')
qr_cases=[qr_case([17,17]),qr_case([17,13]),qr_case([13,17])]
assert qr_cases[0]['transitions'][-1]['state']=='READY'
assert qr_cases[1]['transitions'][-1]['state']=='READY'
assert qr_cases[2]['transitions'][-1]['error']=='HOST_ERROR'
case=ROOT/'docs/QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0'
case.mkdir(exist_ok=True)
backup=ROOT/'docs/QR_Latest_ATE_20261130_Rev0/backup_source'
audit=[];diffs=[]
for name in ('command_parser.py','main.py','qr_write_session.py'):
    before=(backup/'src'/name).read_text(encoding='utf-8')
    after=(ROOT/'src'/name).read_text(encoding='utf-8')
    diffs.extend(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='before/src/'+name,tofile='after/src/'+name))
    old={n.name:ast.dump(n,include_attributes=False) for n in ast.walk(ast.parse(before)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
    new={n.name:ast.dump(n,include_attributes=False) for n in ast.walk(ast.parse(after)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
    audit.append({'file':'src/'+name,'changed_functions':[n for n in new if old.get(n)!=new[n]]})
mod=types.ModuleType('src._qr_before');mod.__package__='src'
exec((backup/'src/qr_write_session.py').read_text(encoding='utf-8'),mod.__dict__)
before_cases=[qr_case([17,17],mod.QRWriteSession),qr_case([17,13],mod.QRWriteSession),qr_case([13,17],mod.QRWriteSession)]
assert before_cases==qr_cases
unchanged=[]
for name in ('src/nf55_protocol.py','src/qr_pio_rx.py','src/pico_clock.py','firmware/usb_submcu_host_probe/main.c','firmware/usb_submcu_host_probe/qr_arm_gate.c'):
    head=subprocess.check_output(['git','show','HEAD:'+name],cwd=ROOT).decode('utf-8').replace('\r\n','\n')
    actual=(ROOT/name).read_text(encoding='utf-8')
    unchanged.append({'file':name,'equal_to_git_HEAD_normalized':head==actual})
assert all(item['equal_to_git_HEAD_normalized'] for item in unchanged)
output={'T1_ms':config.T1_ACK_TIMEOUT_MS,'SE_T2_ms':100,'erp_cases':cases,'qr_cases':qr_cases,
        'qr_before_cases':before_cases,'diff_audit':audit,'unchanged_sources':unchanged}
(case/'Source_Changes.diff').write_text(''.join(diffs),encoding='utf-8')
(case/'Reproduction.json').write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf-8')
(case/'emergency_reproduce.py').write_bytes(Path(__file__).read_bytes())
print(json.dumps(output,ensure_ascii=False,indent=2))
