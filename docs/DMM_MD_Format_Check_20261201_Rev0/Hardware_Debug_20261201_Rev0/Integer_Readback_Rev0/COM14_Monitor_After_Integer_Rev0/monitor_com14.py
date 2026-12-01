"""Receive the live COM14 log only. No serial writes, Ctrl-C, REPL, or reset."""
import csv,json,time,hashlib
from datetime import datetime,timezone,timedelta
from pathlib import Path
import serial
OUT=Path(__file__).resolve().parent
JST=timezone(timedelta(hours=9))
def now():return datetime.now(JST).isoformat(timespec='seconds')
state={'status':'starting','port':'COM14','started_jst':now(),'bytes':0,'lines':0,'ate_rx':0,'ate_tx':0,'cal_events':0,'errors':0,'last_received_jst':None,'latest_ate':None,'serial_writes':0}
def save():
    (OUT/'status.json').write_text(json.dumps(state,indent=2,ensure_ascii=False),encoding='utf8')
s=serial.Serial(port=None,baudrate=115200,timeout=.2,write_timeout=1)
s.dtr=True
s.rts=False
s.port='COM14'
buffer=bytearray()
try:
    s.open()
    state['status']='monitoring';save()
    print('MONITOR_OPEN COM14 RX_ONLY '+now(),flush=True)
    report=time.monotonic()
    with (OUT/'COM14_raw.bin').open('xb') as raw,(OUT/'COM14_received.log').open('x',encoding='utf8') as log,(OUT/'events.jsonl').open('x',encoding='utf8') as events:
        while not (OUT/'stop.request').exists():
            data=s.read(max(1,min(s.in_waiting,8192)))
            if data:
                state['bytes']+=len(data);state['last_received_jst']=now()
                raw.write(data);raw.flush();buffer.extend(data)
                while b'\n' in buffer:
                    line,_,remaining=buffer.partition(b'\n');buffer=bytearray(remaining)
                    text=line.decode('utf8','replace').rstrip('\r')
                    log.write(text+'\n');log.flush();state['lines']+=1
                    try:fields=next(csv.reader([text]))
                    except csv.Error:fields=[]
                    interesting=False
                    if len(fields)==14 and fields[1]=='ATE':
                        direction=fields[2]
                        if direction=='RX':state['ate_rx']+=1
                        if direction=='TX':state['ate_tx']+=1
                        state['latest_ate']={'direction':direction,'result':fields[12],'command':fields[13]}
                        payload=fields[13] if direction=='RX' else fields[12]
                        print('ATE '+direction+' '+payload[:230]+(' ['+fields[13]+']' if direction=='TX' else ''),flush=True)
                        interesting=True
                    if len(fields)==14 and fields[1] in ('CAL','HOST'):
                        if fields[1]=='CAL':state['cal_events']+=1
                        print(fields[1]+' '+fields[4]+' '+fields[12],flush=True);interesting=True
                    if 'ERR:' in text or 'Traceback' in text or 'WRITE_ERR' in text:
                        state['errors']+=1
                        if not interesting:print('ERROR '+text[:250],flush=True)
                        interesting=True
                    if interesting:
                        events.write(json.dumps({'received_jst':now(),'line':text},ensure_ascii=False)+'\n');events.flush()
                if len(buffer)>32768:
                    log.write(buffer.decode('utf8','replace'));log.flush();buffer.clear()
            if time.monotonic()-report>=10:
                save();print('MONITOR_STATUS '+json.dumps(state,ensure_ascii=False),flush=True);report=time.monotonic()
        if buffer:
            log.write(buffer.decode('utf8','replace'));log.flush()
    state['status']='stopped'
except Exception as e:
    state['status']='error';state['error']=repr(e)
    raise
finally:
    s.close();state['finished_jst']=now();save()
    print('MONITOR_CLOSED '+json.dumps(state,ensure_ascii=False),flush=True)
