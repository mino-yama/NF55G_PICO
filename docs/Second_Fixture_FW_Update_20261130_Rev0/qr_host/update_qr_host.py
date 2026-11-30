"""2台目QR HOSTの新個体だけへ、1台目と同じ双方向QR FWを配置する。"""
import hashlib,json,subprocess,time
from pathlib import Path
REPO=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
OUT=REPO/'docs/Second_Fixture_FW_Update_20261130_Rev0/qr_host'
SOURCE=REPO/'docs/REV_Read_Write_Debug_20261126/qr_arm_candidate_02'
TOOL=REPO/'tools/usb_submcu/picotool-2.2.0/picotool/picotool.exe'
UID='29A3112F4A8B04E3';VERSION='qr-arm-diag-20261126.1'
state={'status':'PREPARING','uid':UID,'version':VERSION,'flash_write_performed':False,
       'parent_config_changed':False,'scanner_test_performed':False,'product_commands_sent':False}
def sha(data):return hashlib.sha256(data).hexdigest()
def save():(OUT/'result.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
def run(label,*args):
    p=subprocess.run([str(TOOL),*map(str,args),'--ser',UID],capture_output=True,timeout=90)
    text=(p.stdout+p.stderr).decode('utf-8','replace')
    (OUT/(label+'.log')).write_text(text,encoding='utf-8')
    with (OUT/'operations.jsonl').open('a',encoding='utf-8') as log:
        log.write(json.dumps({'label':label,'arguments':list(map(str,args)),'uid':UID,'exit_code':p.returncode,'output':text})+'\n')
    print(label+': '+str(p.returncode),flush=True)
    if p.returncode:raise RuntimeError(label+': '+text)
    return text
try:
    assert UID not in ('A06FEA01012EC137','BFCF2EDB84B0B37F','73AD3A60D10514E9','69F7D45962CFDFAD','2D35A1E11AC125E3')
    assert not OUT.exists(),'Do not overwrite evidence'
    OUT.mkdir()
    (OUT/'update_qr_host.py').write_bytes(Path(__file__).read_bytes())
    manifest=json.loads((SOURCE/'manifest.json').read_text(encoding='utf-8'))
    image=SOURCE/manifest['file']
    assert manifest['version']==VERSION
    assert sha(image.read_bytes())==manifest['sha256']=='6c3ffd0bd2fc5788c616ff4096df41dc2fb6c6ec7cfcb9a684ddb63d21d5c07c'
    assert image.stat().st_size==manifest['bytes']==86016
    (OUT/manifest['file']).write_bytes(image.read_bytes())
    (OUT/'candidate_manifest.json').write_bytes((SOURCE/'manifest.json').read_bytes())
    info=run('before_info','info','-a')
    assert UID.lower() in info.lower() and 'RP2350' in info and '2048K' in info and 'bootsel' in info.lower()
    assert 'usb_device' in info,'Unexpected baseline firmware; do not overwrite'
    backup=OUT/'before_flash_2MB.bin'
    run('backup_save','save','-a','-v',backup)
    assert backup.stat().st_size==2097152
    run('backup_verify','verify',backup)
    state.update(backup_bytes=backup.stat().st_size,backup_sha256=sha(backup.read_bytes()),
                 uf2_bytes=image.stat().st_size,uf2_sha256=manifest['sha256'],backup_verified=True)
    save()
    try:
        state['flash_write_performed']=True;save()
        run('load_latest','load','-v',image)
        run('independent_verify','verify',image)
        after=run('after_info','info','-a')
        assert UID.lower() in after.lower() and VERSION in after
    except Exception:
        run('failure_restore','load','-v',backup)
        run('failure_restore_verify','verify',backup)
        state['rollback_verified']=True;save()
        raise
    state.update(status='LATEST_QR_IMAGE_FLASH_AND_VERSION_VERIFIED',flash_verified=True);save()
    run('normal_reboot','reboot','-a')
    state.update(status='LATEST_QR_IMAGE_VERIFIED_NORMAL_BOOT_REQUESTED',normal_boot_requested=True);save()
    time.sleep(2)
    print(json.dumps(state,ensure_ascii=False,indent=2),flush=True)
except Exception as exc:
    state.update(status='STOPPED',error=repr(exc))
    if OUT.exists():save()
    raise
