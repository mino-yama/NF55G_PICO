"""実機配置済み版にAR表示修正1件だけを重ねて検証する。実機へは接続しない。"""
import json,hashlib,shutil,sys,unittest
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parents[3]
prior=out.parent/'Serial_Gate_Temporary_Off_Rev0'
before=json.loads((prior/'Verification_Result_Rev0.json').read_text(encoding='utf8'))['files']
log=(out/'Host_Mock_Test_Rev0.log').read_text(encoding='utf-8-sig')
assert 'Ran 667 tests' in log and log.rstrip().endswith('OK')
shutil.copytree(prior/'payload',out/'payload')
for path,want in before.items():
 assert hashlib.sha256((out/'payload'/path.lstrip('/')).read_bytes()).hexdigest()==want
target='/src/calibration_write.py'
shutil.copyfile(root/'src/calibration_write.py',out/'payload/src/calibration_write.py')
candidate=before.copy()
candidate[target]=hashlib.sha256((out/'payload/src/calibration_write.py').read_bytes()).hexdigest()
sys.path.insert(0,str(out/'payload'))
from src import config,calibration_write
assert Path(calibration_write.__file__).resolve()==(out/'payload/src/calibration_write.py').resolve()
assert config.CALIBRATION_SAMPLE_ENABLED is True
assert config.CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED is False
suite=unittest.defaultTestLoader.loadTestsFromNames([
 'tests.test_ar_decimal_response','tests.test_calibration_write','tests.test_direct_ad',
 'tests.test_calibration_absolute_write','tests.test_calibration_serial_gate','tests.test_ar_timing'])
with (out/'Payload_Focused_Test_Rev0.log').open('w',encoding='utf8') as stream:
 result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
assert result.wasSuccessful() and result.testsRun==37
manifest={'status':'PREPARED_NOT_DEPLOYED','targets':[target],'before':before,'candidate':candidate,
          'port':'COM14','uid':'2d35a1e11ac125e3','source_host_mock_tests':667,'payload_focused_tests':37,
          'product_ar_sent':False,'pending_manufacturing_change_included':False}
(out/'Candidate_Manifest_Rev0.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
simulation={value:calibration_write.ar_reference_reply(value) for value in (
 '00000000','00000001','00000002','0000000A','0000002A','FFFFFFFF')}
(out/'Response_Simulation_Rev0.json').write_text(json.dumps(simulation,indent=2),encoding='utf8')
tests=out/'tests'
tests.mkdir()
shutil.copyfile(root/'tests/test_ar_decimal_response.py',tests/'test_ar_decimal_response.py')
(out/'Result_Rev0.txt').write_text('AR_READ数値単独応答 修正結果 2026-12-01 Rev.0\n\n'
 '選択点REF8を整数HEXから小数点付き十進数へ変換し、ATE正常応答を数値一つに変更。\n'
 '例00000000→0.0、00000001→1.0、0000000A→10.0。\n'
 'ADC・REF原文・対象点・通信情報はCALログへ保持。\n'
 '書込み1.85／読戻しREF1でも返却は1.0。小数復元・Pico比較は行わない。\n'
 'エラー形式、AR T2=100ms、Command Retryなし、AR Cache非昇格を維持。\n'
 '全ソースHost/Mock667件成功（40.522秒）、実機設定込み配置候補の関連37件も成功。\n'
 '配置候補は既存実機37ファイルにcalibration_write.pyの変更1件のみを反映。\n'
 '別案件ADU/BBUの未配置変更は含めない。\n'
 '実機へは未書込み。変更後の実ATE受信・製品AR縦通し・量産Timingは未確認。\n'
 'COM14監視は継続し、今回はシリアル指令や製品書込みを行っていない。\n'
 '詳細Implementation_Rev0.txt、試験Host_Mock_Test_Rev0.log／Payload_Focused_Test_Rev0.log、\n'
 '全37件SHA Candidate_Manifest_Rev0.json、応答例Response_Simulation_Rev0.jsonを参照。\n',encoding='utf8')
print(json.dumps({'status':manifest['status'],'source_tests':667,'payload_tests':37,'responses':simulation},indent=2))
