"""配置済み版に整数返却2件だけを重ねる。シリアル接続・実機書込みは行わない。"""
import json,hashlib,shutil,sys,unittest
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parents[3]
prior=out.parent/'Serial_Gate_Temporary_Off_Rev0'
before=json.loads((prior/'Verification_Result_Rev0.json').read_text(encoding='utf8'))['files']
log=(out/'Host_Mock_Test_Rev0.log').read_text(encoding='utf-8-sig')
assert 'Ran 672 tests' in log and log.rstrip().endswith('OK')
shutil.copytree(prior/'payload',out/'payload')
for path,want in before.items():
 assert hashlib.sha256((out/'payload'/path.lstrip('/')).read_bytes()).hexdigest()==want
candidate=before.copy()
targets=['/src/calibration_write.py','/src/nf55_decode.py']
for target in targets:
 source=root/target.lstrip('/')
 dest=out/'payload'/target.lstrip('/')
 shutil.copyfile(source,dest)
 candidate[target]=hashlib.sha256(dest.read_bytes()).hexdigest()
sys.path.insert(0,str(out/'payload'))
from src import config,calibration_write,nf55_decode
assert config.CALIBRATION_SAMPLE_ENABLED is True
assert config.CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED is False
assert Path(nf55_decode.__file__).resolve()==(out/'payload/src/nf55_decode.py').resolve()
suite=unittest.defaultTestLoader.loadTestsFromNames([
 'tests.test_ar_decimal_response','tests.test_ar_timing','tests.test_calibration_write',
 'tests.test_realtime_current_integer','tests.test_runtime_integration'])
with (out/'Payload_Focused_Test_Rev0.log').open('w',encoding='utf8') as stream:
 result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
assert result.wasSuccessful()
manifest={'status':'PREPARED_NOT_DEPLOYED','uid':'2d35a1e11ac125e3','port':'COM14',
          'targets':targets,'before':before,'candidate':candidate,
          'source_tests':672,'payload_focused_tests':result.testsRun,'manufacturing_change_included':False}
(out/'Candidate_Manifest_Rev0.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
examples={raw:calibration_write.ar_reference_reply(raw) for raw in ('00000000','00000001','000001F4','0000073A','0000FFFF','FFFFFFFF')}
(out/'Response_Simulation_Rev0.json').write_text(json.dumps(examples,indent=2),encoding='utf8')
(out/'Result_Rev0.txt').write_text('読戻し整数返却 修正結果 2026-12-01 Rev.0\n\n'
 '13.4.1の電流3項目はmA整数を保持し、IOUT12?／CHG_CURR?／BATT_CURR?へそのまま返す。\n'
 '例HEX 073A→1850、FFFF→65535。Aへの÷1000換算・小数点付加なし。\n'
 'AR_READも選択点REF8を十進整数単独で返す。例0000073A→1850。\n'
 'ARの8桁REFを通常電流の4桁へ切詰めず、正式物理単位の未確定Issueは維持。\n'
 'ADC/REF原文はログ保持し、書込み値との比較・小数補完・製品PASS判定は行わない。\n'
 'DMM測定取得・照会の小数返却、電圧Query等は今回変更しない。\n'
 '全ソースHost/Mock672件が20.530秒で成功。\n'
 '実機config込み配置候補の関連'+str(result.testsRun)+'件も成功。\n'
 '配置候補は実機既存37件にcalibration_write.py／nf55_decode.pyの2件だけを反映。\n'
 '別案件ADU/BBUの未配置変更は含めない。\n'
 '実機への書込み・変更後の実ATE受信・製品AR・量産Timingは未確認。監視は継続。\n'
 '詳細Implementation_Rev0.txt、全37件SHA Candidate_Manifest_Rev0.json、\n'
 '試験Host_Mock_Test_Rev0.log／Payload_Focused_Test_Rev0.logを参照。\n',encoding='utf8')
print(json.dumps({'status':manifest['status'],'source_tests':672,'payload_tests':result.testsRun,'examples':examples},indent=2))
