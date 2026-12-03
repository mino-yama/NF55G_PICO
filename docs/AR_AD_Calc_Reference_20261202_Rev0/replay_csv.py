"""実ログT001571のDMM/ADを再生し、新AR_READ参考表示を確認。実機接続なし。"""
import json,sys
from pathlib import Path
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];sys.path.insert(0,str(ROOT))
from src.main import FixtureApp
from src.frame import parse_frame,build_frame
from src.mock_nf55g import FakeClock,MockUART,MockNF55GScenario,ScenarioStep
from tests.test_runtime_integration import BytePort
from tests.test_calibration_acquisition import ScriptedLink
source=json.loads((ROOT/'docs/AD_Calc_Numeric_Response_20261202_Rev0/Log_T001571_Rev0/Analysis_Rev0.json').read_text(encoding='utf-8'))
clock=FakeClock();nf_scenario=MockNF55GScenario();nf=MockUART(clock=clock,scenario=nf_scenario)
ate=BytePort(max_write=1);link=ScriptedLink(clock,[])
app=FixtureApp(nf55_uart=nf,ate_uart=ate,external_link=link,clock=clock,calibration_sample_enabled=True)
ops=[]
def ask(cmd):
 start=len(ate.tx);before=list(nf.tx_log);ate.rx.extend(cmd.encode()+b'\r')
 for _ in range(2000):
  app.service_once();clock.advance_ms(1);wire=bytes(ate.tx[start:])
  if wire.endswith(b'\r'):
   text=wire[:-1].decode();ops.append({'command':cmd,'reply':text,'wire_hex':wire.hex().upper()})
   if cmd.startswith('AR_READ_'):assert nf.tx_log==before
   return text
 raise AssertionError('No response')
assert ask('TEST_START')=='OK'
app.cache.validate('INFO',{'FW_REV':'S1.14B','UNIT_SERIAL':'000832'},'D5')
points=[]
for w in source['writes']:
 target,point=w['target'],w['point']
 samples=[s for s in source['samples'] if s['target']==target and s['point']==point]
 for sample in samples:
  responses=[b'F01\r\n',b'INIC1\r\n',b'TRS0\r\n',b'RN0,00000\r\n',b'00256\r\n',b'00000\r\n',b'00257\r\n',sample['raw'].encode()]
  link.responses=[(0,a) for a in responses]
  assert ask('CAL_MEASURE_'+target+' '+point+' 4000 MD?')==sample['reply']
 assert ask('CAL_MEASUREMENT_'+target+'? '+point)==w['latest_measurement']['reply']
 if w['ad_tx_count']:
  f=parse_frame(bytes.fromhex(w['raw_response_hex']),expected_cmd='AD',expected_length=16)
  nf_scenario.add(ScenarioStep.ack_response('AD',f.data))
 written=ask(w['command']);assert written==w['reply']
 reference=ask('AR_READ_'+target+' '+point)
 assert reference==(written if w['ad_tx_count'] else 'ERR:AR_CALC_UNAVAILABLE')
 points.append({'target':target,'point':point,'measurement':w['latest_measurement']['reply'],'write_reply':written,'ar_reference':reference,'source':'LAST_AD_RESPONSE' if w['ad_tx_count'] else 'UNAVAILABLE'})
assert ask('TEST_END')=='OK'
assert nf_scenario.handled_command_count==4
assert build_frame('AR') not in nf.tx_log
result={'scope':'Offline actual CSV replay; no devices','points':points,'commands':len(ops),'nf_mock_ad_commands':4,'nf_ar_commands':0,'operations':ops}
(OUT/'CSV_Replay_Results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
with (OUT/'CSV_Replay_Transcript.txt').open('w',encoding='utf-8') as log:
 for o in ops:log.write(o['command']+'<CR>\n  -> '+o['reply']+'<CR>\n')
print(json.dumps({k:v for k,v in result.items() if k!='operations'},ensure_ascii=False,indent=2))
