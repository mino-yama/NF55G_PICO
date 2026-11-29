"""COM6は使わず現在のHOST管理状態だけを照会する。"""
import json,sys
from pathlib import Path
import serial
repo=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
sys.path.insert(0,str(repo/'scripts'))
from run_integration_sequence_v2 import PacedLink
from run_integration_endurance_20261128 import AteLink
record={'com6_accessed':False,'reset_executed':False,'events':[]}
with serial.Serial('COM7',57600,timeout=.05,write_timeout=1) as port:
    pending=port.read(4096);record['pending_hex']=pending.hex();assert not pending
    link=PacedLink(AteLink(port),.1)
    for command in ('COMM_STATUS?','HOST_INFO? METER'):
        event={'command':command};record['events'].append(event)
        try:event['reply']=link.exchange(command,event)
        except Exception as exc:event['error']=repr(exc);break
Path(__file__).with_name('current_meter_host.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(record,ensure_ascii=False,indent=2))
