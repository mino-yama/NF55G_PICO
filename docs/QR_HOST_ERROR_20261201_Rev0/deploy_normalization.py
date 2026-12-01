"""検証済みREV正規化候補をQR HOST限定で退避・照合・配置する。"""
import hashlib
import json
from pathlib import Path
import subprocess
from datetime import datetime, timezone, timedelta

ROOT=Path(__file__).resolve().parents[2]
CASE=Path(__file__).resolve().parent
SOURCE=CASE/'REV_Normalization_Candidate_Rev0'
OUT=CASE/'REV_Normalization_Deployment_Rev0'
TOOL=ROOT/'tools/usb_submcu/picotool-2.2.0/picotool/picotool.exe'
UID='A06FEA01012EC137'
OLD='qr-arm-detail-20261201.1'
NEW='qr-arm-revnorm-detail-20261201.1'
OUT.mkdir(exist_ok=True)
assert not (OUT/'before_flash_2MB.bin').exists(),'Preserve existing backup'
manifest=json.loads((SOURCE/'Candidate_Rev0.json').read_text(encoding='utf8'))
assert manifest['version']==NEW and manifest['host_mock_result']=='OK'
for name,details in manifest['artifacts'].items():
    assert hashlib.sha256((SOURCE/name).read_bytes()).hexdigest()==details['sha256'],name
result={'uid':UID,'previous_version':OLD,'candidate_version':NEW,
        'started_jst':datetime.now(timezone(timedelta(hours=9))).isoformat(),
        'product_commands_sent':False,'parent_firmware_written':False,
        'firmware_write_attempted':False,'candidate_verified':False,'real_qr_acceptance':False}

def run(name,*args):
    p=subprocess.run([str(TOOL),*map(str,args),'--ser',UID],capture_output=True,timeout=60)
    (OUT/(name+'.log')).write_bytes(p.stdout+p.stderr)
    if p.returncode:
        raise RuntimeError(name+': '+(p.stdout+p.stderr).decode('utf8','replace'))
    print(name+' OK',flush=True)
    return p.stdout.decode('utf8','replace')

def info(name,version):
    text=run(name,'info','-a')
    assert UID.lower() in text.lower() and version in text and '2048K' in text and 'bootsel' in text.lower(),text

try:
    info('before',OLD)
    backup=OUT/'before_flash_2MB.bin'
    run('backup','save','-a','-v',backup)
    assert backup.stat().st_size==2097152
    run('backup_verify','verify',backup)
    result.update(backup_verified=True,backup_sha256=hashlib.sha256(backup.read_bytes()).hexdigest())
    (OUT/'backup.sha256').write_text(result['backup_sha256']+'\n',encoding='ascii')
    try:
        result['firmware_write_attempted']=True
        run('load','load','-v',SOURCE/'usb_submcu_host_probe.uf2')
        run('verify','verify',SOURCE/'usb_submcu_host_probe.uf2')
        info('after',NEW)
        result['candidate_verified']=True
    except Exception:
        run('failure_restore','load','-v',backup)
        run('failure_restore_verify','verify',backup)
        result['previous_flash_restored']=True
        run('failure_reboot','reboot')
        raise
    run('reboot','reboot')
    result.update(status='FLASH_VERIFIED_NORMAL_REBOOT_REQUESTED',normal_reboot_requested=True)
except Exception as exc:
    result.update(status='INCOMPLETE',error=repr(exc))
    raise
finally:
    (OUT/'Result_Rev0.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(result,ensure_ascii=False,indent=2),flush=True)
