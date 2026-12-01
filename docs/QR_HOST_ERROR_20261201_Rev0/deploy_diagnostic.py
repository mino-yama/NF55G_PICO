"""QR HOSTだけを識別し、全Flash退避・検証後に詳細記録版を配置する。"""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent/'Deployment_Rev0'
TOOL = ROOT/'tools/usb_submcu/picotool-2.2.0/picotool/picotool.exe'
UID = 'A06FEA01012EC137'

def run(name,*args):
    p = subprocess.run([str(TOOL),*map(str,args),'--ser',UID],capture_output=True,timeout=60)
    (OUT/(name+'.log')).write_bytes(p.stdout+p.stderr)
    if p.returncode:
        raise RuntimeError(name+': '+(p.stdout+p.stderr).decode('utf8','replace'))
    return p.stdout.decode('utf8','replace')

def info(name,version):
    text=run(name,'info','-a')
    assert UID.lower() in text.lower() and version in text and '2048K' in text and 'bootsel' in text.lower(),text

manifest=json.loads((OUT/'Candidate_Rev0.json').read_text(encoding='utf8'))
image=OUT/'usb_submcu_host_probe.uf2'
assert hashlib.sha256(image.read_bytes()).hexdigest()==manifest['artifacts'][image.name]['sha256']
assert not (OUT/'before_flash_2MB.bin').exists(),'Do not overwrite backup'
info('before','qr-arm-unicode-20261201.1')
backup=OUT/'before_flash_2MB.bin'
run('backup','save','-a','-v',backup)
assert backup.stat().st_size==2097152
run('backup_verify','verify',backup)
result={'uid':UID,'backup_sha256':hashlib.sha256(backup.read_bytes()).hexdigest(),'backup_verified':True,'firmware_written':False}
try:
    run('load','load','-v',image)
    result['firmware_written']=True
    run('verify','verify',image)
    info('after','qr-arm-detail-20261201.1')
    result['candidate_verified']=True
except Exception:
    run('failure_restore','load','-v',backup)
    run('failure_restore_verify','verify',backup)
    run('failure_reboot','reboot')
    result['restored_previous']=True
    (OUT/'Result_Rev0.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    raise
run('reboot','reboot')
result.update(normal_reboot_requested=True,real_qr_acceptance=False)
(OUT/'Result_Rev0.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result,indent=2))
