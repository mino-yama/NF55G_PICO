"""試験は再開せず、再同期・復元読戻し・未終了ログの終了だけを行う。"""
import json,sys
from pathlib import Path
import serial
repo=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
sys.path.insert(0,str(repo/'scripts'))
from run_integration_sequence_v2 import PacedLink
from run_integration_endurance_20261128 import AteLink
run=repo/'docs/Integration_Sequence/V2/runs/run_20261129_103458_754546'
result=json.loads((run/'result.json').read_text(encoding='utf-8'))
out=Path(__file__).parent/'v2_timeout_20261129';events=[]
state={'status':'STOPPED','test_resumed':False,'product_control_sent':False,'events':events}
try:
    with serial.Serial('COM7',57600,timeout=.05,write_timeout=1) as port:
        pending=port.read(4096);state['preexisting_rx_hex']=pending.hex()
        assert not pending,'Unexpected pending response; no commands sent'
        link=PacedLink(AteLink(port),.1)
        checks=[('*IDN?','NF55G_PICO_FIXTURE,Rev.0'),('COMM_STATUS?','OK:state=IDLE'),('RETRY_COUNT?',None),('SD_STATUS?','OK'),('LOG_DROP_COUNT?','9'),('INFO_REFRESH','OK')]
        checks += [(k+'?',v) for k,v in result['last_original_info'].items()]
        checks += [('TEST_END','OK'),('PICO_SELF_CHECK?',None),('SD_STATUS?','OK'),('LOG_DROP_COUNT?','9'),('COMM_STATUS?','OK:state=IDLE')]
        for cmd,expected in checks:
            e={'command':cmd};events.append(e)
            reply=link.exchange(cmd,e);e['reply']=reply
            print(cmd,reply,flush=True)
            assert not reply.startswith(('ERR:','NG'))
            if expected is not None:assert reply==expected,(cmd,reply,expected)
            if cmd=='FAN_WNG_THD?':state['original_all_info_readback_verified']=True
            if cmd=='TEST_END':state['test_closed']=True
    state['status']='FAILED_TRIAL_CLOSED_WITHOUT_RESUMING_TEST'
except Exception as exc:state['error']=repr(exc)
finally:(out/'closure.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
raise SystemExit(0 if state['status']=='FAILED_TRIAL_CLOSED_WITHOUT_RESUMING_TEST' else 1)
