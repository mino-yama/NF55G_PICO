"""配置候補とパラメータ編集例を案件フォルダへ固定する。実機操作は行わない。"""
import hashlib,json,shutil
from pathlib import Path
from src.qr_write_session import serial_data_from_qr

out=Path(__file__).resolve().parent
root=out.parents[1]
manifest={'status':'PREPARED_NOT_DEPLOYED','files':{},'host_mock_tests':662,
          'product_ss_sent':False,'initial_values_user_approved':True}
log=(out/'Host_Mock_Test_Rev0.log').read_text(encoding='utf-8-sig')
assert 'Ran 662 tests' in log and log.rstrip().endswith('OK')
for name in ('manufacturing_parameters.py','src/qr_write_session.py'):
 source=root/name
 dest=out/'payload'/name
 dest.parent.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(source,dest)
 manifest['files']['/'+name]=hashlib.sha256(dest.read_bytes()).hexdigest()
for name in ('test_manufacturing_parameters.py','test_qr_ss_workflow.py','test_qr_arm_ate.py'):
 dest=out/'tests'/name
 dest.parent.mkdir(exist_ok=True)
 shutil.copyfile(root/'tests'/name,dest)
qr='US250A-CGXE-009491-101A1.2601000001'
data=serial_data_from_qr(qr)
assert data[20:48]==b'0'*28 and data[:6]==b'FFFFFF' and data[-2:]==b'FF'
simulation={'qr_example':qr,'ss_ascii':data.decode(),'ss_hex':data.hex().upper(),
            'length':len(data),'scope':'Host simulation only; no product write',
            'fields':{name:data[start:end].decode() for name,start,end in (
                ('FW_REV',0,6),('UNIT_REV',6,10),('UNIT_LOT',10,14),('UNIT_SERIAL',14,20),
                ('ADU_REV',20,24),('ADU_LOT',24,28),('ADU_SERIAL',28,34),
                ('BBU_REV',34,38),('BBU_LOT',38,42),('BBU_SERIAL',42,48),('RESERVED',48,50))}}
(out/'Candidate_Manifest_Rev0.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
(out/'SS_Simulation_Rev0.json').write_text(json.dumps(simulation,indent=2),encoding='utf8')
(out/'Result_Rev0.txt').write_text('ADU/BBU製造情報追加結果 2026-12-01 Rev.0\n\n'
 '独立設定manufacturing_parameters.pyとQR_WRITE組込みを追加済み。\n'
 '初期値はユーザー指定どおりREV/LOT="0000"、SRL="000000"。\n'
 '編集正本はリポジトリルートのmanufacturing_parameters.py。\n'
 '配置対象はpayload/の2件。関連34件／全Host・Mock662件成功。\n'
 'SS全50文字、FWと予約保持、6欄の配置と先頭ゼロを確認。\n'
 '設定不正時は無送信、QR_DATA確認済み値をQR_WRITEまで固定。\n'
 '実機書込み・実製品SS/D5・保持・量産Timingは未確認。COM14監視は維持。\n'
 '詳細はImplementation_Rev0.txt、模擬値はSS_Simulation_Rev0.json、\n'
 '配置SHAはCandidate_Manifest_Rev0.json、試験結果はHost_Mock_Test_Rev0.logを参照。\n',encoding='utf8')
print(json.dumps({'status':manifest['status'],'files':manifest['files'],'ss_ascii':data.decode()},indent=2))
