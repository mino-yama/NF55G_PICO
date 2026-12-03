"""CAL_WRITE成功後のATE戻り値を仮応答で再現。実機・製品校正にはアクセスしない。"""
import hashlib,html,json,struct,sys
from pathlib import Path
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
sys.path.insert(0,str(ROOT))
from src.main import FixtureApp
from src.frame import build_frame
from src.calibration_acquisition import Meter7355Voltage
from src.calibration_write import ad_calculated_reply
from src.mock_nf55g import FakeClock,MockUART,MockNF55GScenario,ScenarioStep
from tests.test_runtime_integration import BytePort

REV='Hypothetical_ATE_Returns_20261203_Rev0'
inputs=[
 ('DISCHG_I','1','A',b'+044.0000E-03\r\n','44.0000',2600,43980.125),
 ('DISCHG_I','1','B',b'+000.3000E-03\r\n','0.3000',60,300.125),
 ('BATT_CHG','4','A',b'+001.8500E-03\r\n','1.8500',2290,1849.875),
 ('BATT_CHG','4','B',b'+000.8050E-03\r\n','0.8050',976,805.8504638671875),
 ('BATT_V','2','A',b'+008.0000E+00\r\n','8.0000',2649,7999.875),
 ('BATT_V','2','B',b'+005.0000E+00\r\n','5.0000',1654,5000.125)]
circuits=('DISCHG_I','BATT_V','ACDC12V_V','BATT_CHG','12VOUT_V')
slots={(c,p):(0,0) for c in circuits for p in ('A','B')}
steps=[];rows=[]
for target,t,point,raw,value,adc,calc in inputs:
 calc_raw=struct.pack('>f',calc).hex().upper()
 data=(t+('1' if point=='A' else '2')+format(adc,'06X')+calc_raw).encode()
 slots[(target,point)]=(adc,int(float(value)))
 ar=b''.join(('{:06X}{:08X}'.format(*slots[(c,p)])).encode() for c in circuits for p in ('A','B'))
 steps += [ScenarioStep.ack_response('AD',data),ScenarioStep.ack_response('AR',ar)]
 rows.append({'target':target,'point':point,'write_input':value,'input_unit':'V' if target=='BATT_V' else 'A',
              'assumed_dmm_raw':raw.decode(),'assumed_adc':adc,'assumed_ad_calc_hex':calc_raw,
              'assumed_ar_ref_hex':format(slots[(target,point)][1],'08X'),
              'expected_calc':ad_calculated_reply(calc_raw.encode())})
clock=FakeClock();scenario=MockNF55GScenario(steps);nf=MockUART(clock=clock,scenario=scenario);ate=BytePort(max_write=1)
app=FixtureApp(nf55_uart=nf,ate_uart=ate,clock=clock,calibration_sample_enabled=True)
log=[]
def ask(command):
 start=len(ate.tx);ate.rx.extend(command.encode()+b'\r')
 for _ in range(2000):
  app.service_once();clock.advance_ms(1)
  response=bytes(ate.tx[start:])
  if response.endswith(b'\r'):
   log.append({'command':command,'ate_return':response[:-1].decode(),'ate_wire_hex':response.hex().upper()})
   return response[:-1].decode()
 raise RuntimeError('No ATE reply: '+command)
assert ask('TEST_START')=='OK'
app.cache.validate('INFO',{'FW_REV':'S1.14B','UNIT_SERIAL':'000001'},'D5')
for row,original in zip(rows,inputs):
 target,_,point,raw,_,_,_=original
 # DMMは仮原文を実アダプタで復号してCacheへ注入。外部HOST・実DMMには送信しない。
 value,unit=Meter7355Voltage.decode(raw,target)
 token=app.measurements.begin(target,point);assert app.measurements.complete(token,raw,value,unit)
 row['measurement_query']=ask('CAL_MEASUREMENT_'+target+'? '+point)
 row['cal_write_command']='CAL_WRITE_'+target+' '+point
 row['cal_write_return']=ask(row['cal_write_command'])
 before=len(nf.tx_log)
 row['ad_read_command']='AD_READ_'+target+' '+point
 row['ad_read_return']=ask(row['ad_read_command'])
 assert len(nf.tx_log)==before,'AD_READ unexpectedly transmitted'
 row['ar_read_command']='AR_READ_'+target+' '+point
 row['ar_read_return']=ask(row['ar_read_command'])
 assert row['cal_write_return']==row['expected_calc']==row['ad_read_return']
 assert row['ar_read_return']==str(int(row['assumed_ar_ref_hex'],16))+'.0'
assert scenario.handled_command_count==12
assert nf.tx_log.count(build_frame('AR'))==6
assert ask('TEST_END')=='OK'
after_end={'AD_READ_BATT_CHG B':ask('AD_READ_BATT_CHG B'),'AR_READ_BATT_CHG B':ask('AR_READ_BATT_CHG B')}
assert all(v=='ERR:CAL_NO_ACTIVE_TRIAL' for v in after_end.values())
sources={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ('src/calibration_write.py','src/command_parser.py','src/main.py','src/calibration_acquisition.py','calibration_limits.py')}
record={'kind':'hypothetical Mock data; not measured or expected production values','date':'2026-12-03',
 'assumptions':['Valid same trial and INFO S1.14B/000001, calibration diagnostic enabled.',
 'Six arbitrary successful AD calc responses; not a product correction formula simulation.',
 'AR REF assumes integer conversion of saved calibration input as in reference FW.',
 'DMM raw decoded by current adapter, then injected into measurement cache. No HOST/DMM I/O.'],
 'rows':rows,'ate_log':log,'after_test_end':after_end,'mock_nf55_command_count':scenario.handled_command_count,
 'physical_device_access':False,'firmware_changed':False,'source_sha256':sources}
jsonpath=BASE/(REV+'.json');assert not jsonpath.exists()
jsonpath.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
lines=['CAL_WRITE成功後のATE戻り値一覧（仮情報）','2026-12-03 Rev.0',
       '全て仮のDMM/製品応答。実測値・現品期待値・合否基準ではない。実機操作なし。',
       '同一試行・同一製品、INFO確認・校正診断有効、書込み正常終了を仮定。',
       '各応答は単位なしASCII数値＋CR。下記ではCRを省略表示。','']
for r in rows:
 lines += [r['target']+' '+r['point']+'  仮書込み値='+r['write_input']+' '+r['input_unit'],
           '  '+r['cal_write_command']+' → '+r['cal_write_return'],
           '  '+r['ad_read_command']+' → '+r['ad_read_return'],
           '  '+r['ar_read_command']+' → '+r['ar_read_return'],'']
lines += ['CAL_WRITEとAD_READは同一AD応答のcalc値を返す。AR_READは別の補正REF。',
          'ARの小数部.0は整数REFの表示形式であり、AD calcの小数を復元したものではない。',
          'ACDC12V_V/12VOUT_VのCAL_WRITEは現行未対応のため、成功後一覧の対象外。',
          '取得ID式CAL_WRITE <ID>はBATT_CHG Aのみ。上記は回路名式CAL_WRITE。',
          'TEST_END後はAD_READ/AR_READともERR:CAL_NO_ACTIVE_TRIAL。']
(BASE/(REV+'.txt')).write_text('\n'.join(lines)+'\n',encoding='utf-8')
head=['回路・点','仮の書込み値（A/V）','CAL_WRITE戻り値','AD_READ戻り値','AR_READ戻り値']
trs=['<tr>'+''.join('<th>'+x+'</th>' for x in head)+'</tr>']
for r in rows:
 cells=[r['target']+' '+r['point'],r['write_input']+' '+r['input_unit'],r['cal_write_return'],r['ad_read_return'],r['ar_read_return']]
 trs.append('<tr>'+''.join('<td><code>'+html.escape(x)+'</code></td>' for x in cells)+'</tr>')
body='<h1>CAL_WRITE後のATE戻り値 仮情報</h1><p>2026年12月3日 Rev.0。<strong>すべて仮の応答値です。実測値・現品期待値・合否基準ではありません。</strong>実機接続・書込み・FW変更は行っていません。</p><p>同一試行・同一製品、INFO確認・診断有効、CAL_WRITE正常終了を仮定。仮DMM原文を現行アダプタで復号し、現行FWのATE UART処理へ照会・書込み・読出しコマンドを投入したMock結果です。AR REFは参考製品FWの整数化を仮定しています。calc値は説明用に任意設定した応答で、製品の補正式を再現した値ではありません。</p><p>以下はATEへ返す文字列。単位やOK接頭辞を付けず、CRで終端します。表ではCRを省略しています。</p><table>'+''.join(trs)+'</table>'
body+='<h2>コマンドと返却の全文</h2><pre>'+html.escape('\n'.join(lines))+'</pre><h2>違いと対象外</h2><ul><li>CAL_WRITEはADをMock送信して受け取ったcalcを返します。</li><li>AD_READは同じcalcの保存値を返します。追加のNF55G送信がないことを確認しました。</li><li>AR_READは別のMock ARを送信し補正REFを返します。calcと同値を期待しません。</li><li>ACDC12V_V/12VOUT_VのCAL_WRITEは未対応です。両回路は直接AD方式と読出し入口を持ちますが、今回のCAL_WRITE成功後例には含めません。</li><li>試行外、未取得、範囲外、通信失敗時は数値の代わりにエラーが返ります。例えば試行終了後は両READともERR:CAL_NO_ACTIVE_TRIALです。</li></ul><p>Mock NF55G要求はAD6件＋AR6件。AD_READによる送信は0件。全コマンドのATE送信バイト列HEX・仮応答HEX・対象ソースSHAは<a href="'+REV+'.json">根拠JSON</a>に保存。</p>'
css='body{font-family:"Yu Gothic","Meiryo",sans-serif;max-width:1300px;margin:24px auto;padding:0 24px;line-height:1.8}table{width:100%;border-collapse:collapse;font-size:14px}th,td{border:1px solid #c9d2dd;padding:10px;text-align:left}th{background:#edf2f7}pre{background:#f3f5f8;padding:16px;white-space:pre-wrap}code,pre{font-family:Consolas,"Meiryo",monospace;overflow-wrap:anywhere}h1{font-size:25px}h2{font-size:20px;margin-top:30px}'
(BASE/(REV+'.html')).write_text('<!doctype html><html lang="ja"><head><meta charset="utf-8"><title>CAL_WRITE後のATE戻り値 仮情報</title><style>'+css+'</style></head><body>'+body+'</body></html>',encoding='utf-8')
print(json.dumps({'rows':[{k:r[k] for k in ('target','point','write_input','cal_write_return','ad_read_return','ar_read_return')} for r in rows],
 'mock_commands':scenario.handled_command_count,'ate_responses':len(log),'html':str(BASE/(REV+'.html'))},ensure_ascii=False,indent=2))
