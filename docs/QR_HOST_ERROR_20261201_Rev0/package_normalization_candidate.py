"""ビルド済みの限定変換候補を、過去の配布物とは別に保存する。実機書込みなし。"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent/'REV_Normalization_Candidate_Rev0'
assert not OUT.exists(), 'Preserve prior artifacts'
TOOL = ROOT/'tools/usb_submcu/picotool-2.2.0/picotool/picotool.exe'
BUILD = ROOT/'tmp/qr_error_detail_20261201'
version='qr-arm-revnorm-detail-20261201.1'
info=subprocess.run([str(TOOL),'info','-a',str(BUILD/'usb_submcu_host_probe.uf2')],capture_output=True,check=True).stdout.decode('utf8','replace')
assert version in info,info
OUT.mkdir()
(OUT/'Image_Info_Rev0.txt').write_text(info,encoding='utf8')
manifest={'status':'PREPARED_NOT_DEPLOYED','version':version,'rp2350_build':'success',
          'host_mock_tests':684,'host_mock_result':'OK','product_commands_sent':False,
          'firmware_written':False,'artifacts':{},'sources':{}}
for ext in ['uf2','bin','elf']:
    source=BUILD/('usb_submcu_host_probe.'+ext)
    target=OUT/source.name
    shutil.copy2(source,target)
    manifest['artifacts'][target.name]={'bytes':target.stat().st_size,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
for name in ['main.c','qr_error_detail.h','qr_alt_decoder.c','qr_alt_decoder.h','qr_arm_gate.c','qr_arm_gate.h','CMakeLists.txt']:
    source=ROOT/'firmware/usb_submcu_host_probe'/name
    target=OUT/'source'/name
    target.parent.mkdir(exist_ok=True)
    shutil.copy2(source,target)
    manifest['sources'][name]=hashlib.sha256(source.read_bytes()).hexdigest()
(OUT/'Candidate_Rev0.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
print(json.dumps(manifest,indent=2))
