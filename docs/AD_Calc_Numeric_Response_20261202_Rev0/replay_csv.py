"""T001569の実DMM・ADフレームを新FWの全6校正点経路へ再投入する。実機接続なし。"""
import json,sys
from pathlib import Path
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];sys.path.insert(0,str(ROOT))
from src.main import FixtureApp
from src.frame import parse_frame
from src.mock_nf55g import FakeClock,MockNF55GScenario,MockUART,ScenarioStep
from tests.test_calibration_acquisition import ScriptedLink
from tests.test_runtime_integration import BytePort
SOURCE=ROOT/'docs/AR_Calc_Value_Investigation_20261202_Rev0/CSV_T001569_Rev0/Analysis_Rev0.json'
source=json.loads(SOURCE.read_text(encoding='utf-8'))
clock=FakeClock();link=ScriptedLink(clock,[]);scenario=MockNF55GScenario()
nf=MockUART(clock=clock,scenario=scenario);ate=BytePort(max_write=1)
app=FixtureApp(ate_uart=ate,nf55_uart=nf,clock=clock,external_link=link,calibration_sample_enabled=True)
operations=[]
def ask(command):
 start=len(ate.tx);ate.rx.extend(command.encode()+b'\r')
 for _ in range(2000):
  app.service_once();clock.advance_ms(1)
  wire=bytes(ate.tx[start:])
  if wire.endswith(b'\r'):
   assert wire.count(b'\r')==1
   result=wire[:-1].decode();operations.append({'command':command,'reply':result,'wire_hex':wire.hex().upper()});return result
 raise AssertionError('No ATE result')
assert ask('TEST_START')=='OK'
app.cache.validate('INFO',{'FW_REV':'S1.14B','UNIT_SERIAL':'000832'},'D5')
results=[]
for p in source['points']:
 target,point=p['target'],p['point']
 answers=[b'F01\r\n',b'INIC1\r\n',b'TRS0\r\n',b'RN0,00000\r\n',b'00256\r\n',b'00000\r\n',b'00257\r\n',p['dmm_raw_ascii'].encode()]
 link.responses=[(0,r) for r in answers]
 assert ask('CAL_MEASURE_'+target+' '+point+' 4000 MD?')==p['measure_reply']
 assert ask('CAL_MEASUREMENT_'+target+'? '+point)==p['query_reply']
 if p['ad_request_count']:
  frame=parse_frame(bytes.fromhex(p['ad_response_raw_hex']),expected_cmd='AD',expected_length=16)
  scenario.add(ScenarioStep.ack_response('AD',frame.data))
 before=scenario.handled_command_count
 written=ask('CAL_WRITE_'+target+' '+point)
 if p['ad_request_count']:
  assert written==str(p['calc_float32'])
  assert any(b.hex().upper()==p['ad_request_raw_hex'] for b in nf.tx_log)
 else:
  assert written==p['write_reply'] and scenario.handled_command_count==before
 t=next(t for t in source['ar_transactions'] if t['target']==target and t['point']==point)
 if p['ar_reply'].startswith('ERR:'):
  # timeout記録はACK後無応答として再現。遅着再送の波形を完全再現する試験ではない。
  scenario.add(ScenarioStep.resp_timeout())
 else:
  raw=next(c['raw_hex'] for c in t['captures'] if c['complete_bcc_valid'])
  scenario.add(ScenarioStep.ack_response('AR',parse_frame(bytes.fromhex(raw)).data))
 ar=ask('AR_READ_'+target+' '+point)
 assert ar==p['ar_reply']
 results.append({'target':target,'point':point,'measure':p['measure_reply'],'old_write_reply':p['write_reply'],
  'new_write_reply':written,'ar_reply':ar})
assert ask('TEST_END')=='OK'
assert scenario.handled_command_count==11
(OUT/'CSV_Replay_Results.json').write_text(json.dumps({'scope':'Offline only; primary AD/AR results replay; no devices','points':results,'operations':operations},ensure_ascii=False,indent=2),encoding='utf-8')
with (OUT/'CSV_Replay_Transcript.txt').open('w',encoding='utf-8') as log:
 for op in operations:log.write(op['command']+'<CR>\n  -> '+op['reply']+'<CR>\n  HEX='+op['wire_hex']+'\n')
print(json.dumps({'points':results,'commands':len(operations),'nf_mock_commands':scenario.handled_command_count,'all_checks_passed':True},ensure_ascii=False,indent=2))
