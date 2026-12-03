"""COM14を受信のみで監視する。REPL割込み・送信・リセットは行わない。"""
import json,re,time
from datetime import datetime,timezone,timedelta
from pathlib import Path
import serial
from serial.tools import list_ports
OUT=Path(__file__).resolve().parent
UID='2d35a1e11ac125e3'
ports=[p.device for p in list_ports.comports() if (p.serial_number or '').lower()==UID]
assert ports==['COM14'],repr(ports)
s=serial.Serial(port=None,baudrate=115200,timeout=.2)
s.dtr=True;s.rts=False;s.port='COM14'
start=time.monotonic();received=0;buffer='';lines=0;matches=0
record={'port':'COM14','uid':UID,'mode':'passive receive only, CDC DTR on','tx_bytes':0,'dtr_enabled_with_user_approval':True,'ctrl_c_sent':False,'reset_requested':False,'started_jst':datetime.now(timezone(timedelta(hours=9))).isoformat()}
try:
 s.open();print('PASSIVE_MONITOR_STARTED; TX=0; NO_INTERRUPT; duration=180s',flush=True)
 deadline=time.monotonic()+180;heartbeat=time.monotonic()
 with (OUT/'COM14.raw').open('xb') as raw,(OUT/'COM14.txt').open('x',encoding='utf-8') as txt,(OUT/'chunks.jsonl').open('x',encoding='utf-8') as chunks:
  while time.monotonic()<deadline and not (OUT/'STOP').exists():
   data=s.read(min(s.in_waiting or 1,4096))
   if data:
    received+=len(data);raw.write(data);raw.flush()
    text=data.decode('utf-8','replace');txt.write(text);txt.flush();buffer+=text
    chunks.write(json.dumps({'elapsed_s':round(time.monotonic()-start,3),'hex':data.hex()})+'\n');chunks.flush()
    while '\n' in buffer:
     line,buffer=buffer.split('\n',1);lines+=1
     if re.search('DISCHG_I|AD_READ|AR_READ|CAL_WRITE|CAL_MEASURE|ERR:|CALC_REFERENCE',line):
      matches+=1;print(line.rstrip('\r'),flush=True)
   if time.monotonic()-heartbeat>=20:
    print('MONITOR_HEARTBEAT bytes='+str(received)+' lines='+str(lines),flush=True);heartbeat=time.monotonic()
  if buffer:print('FINAL_PARTIAL '+buffer,flush=True)
 record['status']='completed'
except Exception as e:
 record['status']='error';record['error']=repr(e);raise
finally:
 s.close();record.update(rx_bytes=received,lines=lines,matched_lines=matches,elapsed_s=round(time.monotonic()-start,3),port_closed=True)
 (OUT/'Monitor_Result.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
 print('PASSIVE_MONITOR_CLOSED '+json.dumps(record,ensure_ascii=False),flush=True)
