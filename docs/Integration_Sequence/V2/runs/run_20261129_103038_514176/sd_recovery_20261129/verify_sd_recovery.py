"""製品指令なしで、SD再認識と実際の試験ログ開閉を確認する。"""
import json,sys
from pathlib import Path
import serial
repo=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
sys.path.insert(0,str(repo/'scripts'))
from run_integration_sequence_v2 import PacedLink
from run_integration_endurance_20261128 import AteLink
events=[]
out=Path(__file__).parent/'v2_interruption_20261129'/'sd_recovery_close_verification.json'
state={'product_commands_sent':False,'status':'STOPPED','events':events}
try:
    with serial.Serial('COM7',57600,timeout=.05,write_timeout=1) as port:
        assert not port.read(4096)
        link=PacedLink(AteLink(port),.1)
        for command,expected in [('COMM_STATUS?','OK:state=IDLE'),('SD_STATUS?','OK'),('LOG_DROP_COUNT?','9'),('TEST_END','OK'),('SD_STATUS?','OK'),('LOG_DROP_COUNT?','9'),('PICO_SELF_CHECK?',None),('COMM_STATUS?','OK:state=IDLE')]:
            event={'command':command}
            try:
                reply=link.exchange(command,event)
                event['reply']=reply
                print(command,reply,flush=True)
                assert not reply.startswith(('ERR:','NG')),reply
                if expected is not None:assert reply==expected,reply
            finally:events.append(event)
    state['status']='SD_LOG_OPEN_CLOSE_VERIFIED'
except Exception as exc:state['error']=repr(exc)
finally:out.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(state,ensure_ascii=False,indent=2))
raise SystemExit(0 if state['status']=='SD_LOG_OPEN_CLOSE_VERIFIED' else 1)
