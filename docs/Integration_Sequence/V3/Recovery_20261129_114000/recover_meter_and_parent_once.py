"""承認済みHOST/親各1回の再起動と応答確認。COM6を保持したまま待たない。"""
import datetime as dt,json,sys,time
from pathlib import Path
import serial
from mpremote.transport_serial import SerialTransport
repo=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
sys.path.insert(0,str(repo/'scripts'))
from run_integration_sequence_v2 import PacedLink
from run_integration_endurance_20261128 import AteLink,decode_meter
out=Path(__file__).with_name('recovery_once_'+dt.datetime.now().strftime('%Y%m%d_%H%M%S')+'.json')
state={'status':'STOPPED','host_reset_requests':0,'parent_reset_requests':0,'events':[]}
def save():out.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
def ask(link,command):
    event={'command':command};state['events'].append(event)
    try:
        reply=link.exchange(command,event);event['reply']=reply
        print(command,reply,flush=True)
        assert not reply.startswith(('ERR:','NG')),reply
        return reply
    finally:save()
try:
    with serial.Serial('COM7',57600,timeout=.05,write_timeout=1) as port:
        assert not port.read(4096),'Pending ATE output'
        link=PacedLink(AteLink(port),.1)
        assert ask(link,'COMM_STATUS?')=='OK:state=IDLE'
        state['before_host']=ask(link,'HOST_INFO? METER')
        state['host_reset_requests']=1;save()
        reply=ask(link,'HOST_RESET METER')
        assert reply.startswith('OK:HOST_RESET_ACCEPTED:73AD3A60D10514E9:')
        old_nonce=reply.split(':')[-1]
        time.sleep(1.5)
        deadline=time.monotonic()+10
        confirmed=False
        while True:
            reply=ask(link,'HOST_INFO? METER')
            if reply.startswith('OK:HOST_RESET_DONE:73AD3A60D10514E9:'):
                parts=reply.split(':');assert parts[3]==old_nonce and parts[4]!=old_nonce
                state['new_host_nonce']=parts[4];confirmed=True
            if confirmed and reply.endswith(':READY'):break
            assert time.monotonic()<deadline,'HOST not READY after reboot'
            time.sleep(.5)
    remote=None;entered=False;reset_submitted=False;started=time.monotonic()
    try:
        remote=SerialTransport('COM6',timeout=1)
        remote.enter_raw_repl(soft_reset=False);entered=True
        code="import sys,binascii,machine\na=sys.modules['src.main'].active_app\nassert binascii.hexlify(machine.unique_id()).decode()=='69f7d45962cfdfad'\nassert not a._comm_busy() and not a.logger.test_running and not a.logger.active\nprint('RESET_READY')"
        stdout,stderr=remote.exec_raw(code,timeout=2)
        state['parent_precheck_stdout']=stdout.decode();state['parent_precheck_stderr']=stderr.decode()
        assert not stderr and 'RESET_READY' in stdout.decode()
        state['parent_reset_requests']=1;save()
        remote.exec_raw_no_follow('import machine;machine.reset()')
        reset_submitted=True
    finally:
        try:
            if entered and not reset_submitted:
                remote.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
        finally:
            if remote:remote.close()
            state['com6_elapsed_seconds']=time.monotonic()-started;save()
            print('COM6_RELEASED after {:.3f}s; parent reset submitted={}'.format(state['com6_elapsed_seconds'],reset_submitted),flush=True)
    time.sleep(3)
    with serial.Serial('COM7',57600,timeout=.05,write_timeout=1) as port:
        assert not port.read(4096),'Pending ATE output after reset'
        link=PacedLink(AteLink(port),.1)
        assert ask(link,'*IDN?')=='NF55G_PICO_FIXTURE,Rev.0'
        assert ask(link,'COMM_STATUS?')=='OK:state=IDLE'
        assert ask(link,'PICO_SELF_CHECK?').startswith('OK:')
        assert ask(link,'SD_STATUS?')=='OK'
        assert ask(link,'LOG_DROP_COUNT?')=='0'
        host=ask(link,'HOST_INFO? METER')
        assert host.startswith('OK:HOST_INFO:73AD3A60D10514E9:') and host.endswith(':READY')
        assert host.split(':')[-2]==state['new_host_nonce']
        identity=decode_meter(ask(link,'EXT_QUERY 2500 *IDN?'))
        assert identity.strip();state['dmm_identity']=identity
        assert decode_meter(ask(link,'EXT_QUERY 2500 F?'))=='F01'
    state['status']='HOST_AND_PARENT_RESTARTED_DMM_VERIFIED'
except Exception as exc:
    state['error']=repr(exc)
finally:
    save();print(json.dumps({'status':state['status'],'records':str(out),'error':state.get('error'),'com6_seconds':state.get('com6_elapsed_seconds')},ensure_ascii=False),flush=True)
raise SystemExit(0 if state['status']=='HOST_AND_PARENT_RESTARTED_DMM_VERIFIED' else 1)
