"""2台目の既知DMM HOSTを通常最新UF2と照合し、必要時のみ配置して通常起動へ戻す。"""
import hashlib,json,subprocess,time
from pathlib import Path
REPO=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
OUT=REPO/'docs/Second_Fixture_FW_Update_20261130_Rev0/dmm_host'
SOURCE=REPO/'docs/USB_Host_Reset_Study_20261121/Debug_20261125_01/candidate_20261125_105200_326526'
TOOL=REPO/'tools/usb_submcu/picotool-2.2.0/picotool/picotool.exe'
UID='BFCF2EDB84B0B37F';VERSION='meter-host-relay-20261125.2'
state={'status':'PREPARING','uid':UID,'version':VERSION,'flash_write_performed':False,
       'product_commands_sent':False,'dmm_commands_sent':False,'parent_config_changed':False}
def sha(data):return hashlib.sha256(data).hexdigest()
def save():(OUT/'result.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
def run(label,*args,check=True):
    result=subprocess.run([str(TOOL),*map(str,args),'--ser',UID],capture_output=True,timeout=90)
    text=(result.stdout+result.stderr).decode('utf-8','replace')
    (OUT/(label+'.log')).write_text(text,encoding='utf-8')
    with (OUT/'operations.jsonl').open('a',encoding='utf-8') as log:
        log.write(json.dumps({'label':label,'arguments':list(map(str,args)),'uid':UID,'exit_code':result.returncode,'output':text})+'\n')
    print(label+': '+str(result.returncode),flush=True)
    if check and result.returncode:raise RuntimeError(label+': '+text)
    return result.returncode,text
try:
    assert not OUT.exists(),'Do not overwrite previous evidence'
    OUT.mkdir()
    (OUT/'update_meter_host.py').write_bytes(Path(__file__).read_bytes())
    manifest=json.loads((SOURCE/'manifest.json').read_text())
    entry=next(item for item in manifest['files'] if item['name'].endswith('.uf2'))
    image=SOURCE/entry['name']
    assert manifest['version']==VERSION
    assert sha(image.read_bytes())==entry['sha256']=='088e6e2a11b2ea333e9de66af34dfe2558ab5d2c7a9ffbc6368110329d7035e4'
    (OUT/entry['name']).write_bytes(image.read_bytes())
    (OUT/'candidate_manifest.json').write_bytes((SOURCE/'manifest.json').read_bytes())
    _,info=run('before_info','info','-a')
    assert UID.lower() in info.lower() and 'RP2350' in info and '2048K' in info and 'bootsel' in info.lower()
    state['before_info_version_already_matches']=VERSION in info
    backup=OUT/'before_flash_2MB.bin'
    run('backup_save','save','-a','-v',backup)
    assert backup.stat().st_size==2097152
    run('backup_verify','verify',backup)
    state.update(backup_sha256=sha(backup.read_bytes()),backup_bytes=backup.stat().st_size,
                 candidate_sha256=entry['sha256'],candidate_bytes=entry['bytes'])
    save()
    code,text=run('candidate_initial_verify','verify',image,check=False)
    if code==0:
        state['update_action']='ALREADY_CURRENT_FULL_IMAGE_VERIFIED'
    else:
        # 先に独立した全Flash読戻しに成功している。比較差分以外のUSB障害なら止める。
        assert any(word in text.lower() for word in ('differ','mismatch','does not match','not match')),text
        run('load_latest','load','-v',image)
        state['flash_write_performed']=True
        state['update_action']='LATEST_NORMAL_IMAGE_LOADED'
    run('candidate_final_verify','verify',image)
    _,info=run('after_info','info','-a')
    assert UID.lower() in info.lower() and VERSION in info
    state['status']='LATEST_NORMAL_IMAGE_INDEPENDENTLY_VERIFIED';save()
    run('normal_reboot','reboot','-a')
    state['normal_boot_requested']=True
    state['status']='LATEST_NORMAL_IMAGE_VERIFIED_NORMAL_BOOT_REQUESTED';save()
    time.sleep(2)
    print(json.dumps(state,ensure_ascii=False,indent=2),flush=True)
except Exception as exc:
    state.update(status='STOPPED',error=repr(exc))
    if OUT.exists():save()
    raise
