"""PC pacing例外で中断した試行のログ終了。COM6・製品制御を使用しない。"""
import json,sys
from pathlib import Path
import serial
repo=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
sys.path.insert(0,str(repo/'scripts'))
from run_integration_sequence_v2 import PacedLink
from run_integration_endurance_20261128 import AteLink
events=[];state={'status':'STOPPED','com6_accessed':False,'product_control_sent':False,'events':events}
try:
    with serial.Serial('COM7',57600,timeout=.05,write_timeout=1) as port:
        pending=port.read(4096);state['pending_hex']=pending.hex();assert not pending
        # 終了確認には指令数が少ないため、既知の正間隔を明示して境界競合を避ける。
        import time
        link=AteLink(port)
        for command,expected in [('*IDN?','NF55G_PICO_FIXTURE,Rev.0'),('COMM_STATUS?','OK:state=IDLE'),
            ('TEST_END','OK'),('PICO_SELF_CHECK?',None),('SD_STATUS?','OK'),('LOG_DROP_COUNT?',None)]:
            event={'command':command};events.append(event)
            reply=link.exchange(command,event);event['reply']=reply
            print(command,reply,flush=True)
            assert not reply.startswith(('ERR:','NG'))
            if expected is not None:assert reply==expected
            time.sleep(.11)
    state['status']='FAILED_TRIAL_CLOSED_WITHOUT_PRODUCT_CONTROL'
except Exception as exc:state['error']=repr(exc)
finally:Path(__file__).with_name('pacing_stop_closure.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
raise SystemExit(0 if state['status']=='FAILED_TRIAL_CLOSED_WITHOUT_PRODUCT_CONTROL' else 1)
