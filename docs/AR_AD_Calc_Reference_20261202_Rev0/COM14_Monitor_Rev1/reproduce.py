"""COM14監視の補助：入力名・範囲拒否・参考値未取得をオフライン再現。"""
import json,sys
from pathlib import Path
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[2];sys.path.insert(0,str(ROOT))
from src.main import FixtureApp
from src.mock_nf55g import FakeClock,MockUART,MockNF55GScenario,ScenarioStep

def fixture(steps=()):
 clock=FakeClock();scenario=MockNF55GScenario(steps);uart=MockUART(clock=clock,scenario=scenario)
 app=FixtureApp(nf55_uart=uart,clock=clock,calibration_sample_enabled=True)
 assert app.execute_ate_line('TEST_START')=='OK'
 app.cache.validate('INFO',{'FW_REV':'S1.14B','UNIT_SERIAL':'000001'},'D5')
 return app,scenario
cases=[]
app,sc=fixture();cases.append({'condition':'未登録コマンド名','command':'AD_READ_DISCHG_I B','reply':app.execute_ate_line('AD_READ_DISCHG_I B'),'nf_commands':sc.handled_command_count})
app,sc=fixture();cases.append({'condition':'AD未成功','command':'AR_READ_DISCHG_I B','reply':app.execute_ate_line('AR_READ_DISCHG_I B'),'nf_commands':sc.handled_command_count})
for value,step in [('0.4024',None),('0.3000',ScenarioStep.ack_response('AD',b'120000163E99999A'))]:
 app,sc=fixture([step] if step else [])
 token=app.measurements.begin('DISCHG_I','B');app.measurements.complete(token,b'synthetic DMM',value,'mV')
 query=app.execute_ate_line('CAL_MEASUREMENT_DISCHG_I? B');write=app.execute_ate_line('CAL_WRITE_DISCHG_I B');read=app.execute_ate_line('AR_READ_DISCHG_I B')
 cases.append({'condition':'疑似DMM値='+value+' A','query':query,'write':write,'command':'AR_READ_DISCHG_I B','reply':read,'nf_commands':sc.handled_command_count})
(OUT/'Offline_Reproduction.json').write_text(json.dumps({'scope':'Offline candidates only, not observed COM14 failure','cases':cases},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(cases,ensure_ascii=False,indent=2))
