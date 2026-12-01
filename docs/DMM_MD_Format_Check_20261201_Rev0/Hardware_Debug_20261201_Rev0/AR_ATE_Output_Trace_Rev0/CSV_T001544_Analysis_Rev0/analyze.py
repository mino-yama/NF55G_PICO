"""ユーザー提供SD CSVを読取専用で照合する。ログ内コマンドは実行しない。"""
import csv,io,json,hashlib,struct
from pathlib import Path
from src.frame import parse_frame
from src.nf55_decode import decode_ar
from src.logger import CSV_FIELDS

source=Path('F:/BANK_A/20261201_160151_T001544.csv')
out=Path(__file__).resolve().parent
data=source.read_bytes()
(out/source.name).write_bytes(data)
reader=csv.DictReader(io.StringIO(data.decode('utf-8-sig')))
assert reader.fieldnames==list(CSV_FIELDS),reader.fieldnames
rows=[]
for row in reader:
 assert None not in row and all(value is not None for value in row.values())
 row['source_line']=reader.line_num
 rows.append(row)
ate=[row for row in rows if row['category']=='ATE' and row['direction']=='TX']
selected=[row for row in ate if row['detail']=='AR_READ_BATT_CHG B']
assert len(selected)==1 and selected[0]['result']=='0'
frames=[]
for row in rows:
 if row['category']=='NF55' and row['direction']=='RX' and row['raw_hex'].startswith('024152'):
  frame=parse_frame(bytes.fromhex(row['raw_hex']))
  assert frame.cmd=='AR' and len(frame.data)==140
  decoded=decode_ar(frame.data)
  points=[]
  for circuit in ('DISCHG_I','BATT_V','ACDC12V_V','BATT_CHG','12VOUT_V'):
   for point in ('A','B'):
    prefix='AR_'+circuit+'_'+point
    raw=decoded[prefix+'_REF_RAW']
    points.append({'circuit':circuit,'point':point,'adc':decoded[prefix+'_ADC'],
                   'ref_hex':raw,'ref_integer':int(raw,16),
                   'requested':(circuit,point)==('BATT_CHG','B')})
  frames.append({'source_line':row['source_line'],'timestamp':row['timestamp'],'points':points})
assert len(frames)==1
b=[point for point in frames[0]['points'] if point['requested']][0]
assert b['adc']==977 and b['ref_hex']=='00000000'
assert selected[0]['result']==str(b['ref_integer'])
cal=[row for row in rows if row['category']=='CAL' and row['event']=='AR_READ']
assert len(cal)==1 and cal[0]['result']=='0'
assert 'ADC=977;REF_RAW=00000000' in cal[0]['detail']
write=[row for row in ate if row['detail']=='CAL_WRITE_BATT_CHG B']
assert len(write)==1
commands=['CAL_MEASURE_BATT_CHG B 4000 MD?','CAL_MEASUREMENT_BATT_CHG? B',
          'CAL_WRITE_BATT_CHG B','AR_READ_BATT_CHG B']
trace=[{key:row[key] for key in ('source_line','timestamp','detail','result')} for row in ate if row['detail'] in commands]
errors=[{key:row[key] for key in ('source_line','timestamp','detail','result')} for row in ate if row['result'].startswith('ERR:')]
evidence={'source_path':str(source),'source_sha256':hashlib.sha256(data).hexdigest(),
          'records':len(rows),'ate_responses':len(ate),'ar_frames':frames,'calibration_trace':trace,
          'ar_formatted_response_matches_selected_ref':True,'ate_errors':errors,
          'physical_ate_wire_capture':False,'cal_write_format_change_requested':False,
          'firmware_changed':False,'product_commands_sent':False}
(out/'Evidence_Rev0.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf8')
with (out/'AR_All_Points_Rev0.csv').open('w',newline='',encoding='utf-8-sig') as stream:
 writer=csv.DictWriter(stream,fieldnames=list(b))
 writer.writeheader();writer.writerows(frames[0]['points'])
lines=['CSV T001544 AR_READ返却経路の照合結果 2026-12-01 Rev.0','',
 '結論: CSVに記録されたAR_READのATE返却値は整形済み十進整数0。',
 '対象はユーザー回答どおりAR_READのみ。CAL_WRITEの詳細付き成功応答は変更しない。','',
 '確認できた事実',
 '16:03:15 取得→0.8044、16:03:18 照会→0.8044。',
 '16:03:19 CAL_WRITE_BATT_CHG B→'+write[0]['result']+'。',
 '続くAR要求はAR_READ_BATT_CHG B。製品AR DATA全140文字・5系統10点を分解。',
 '選択点BATT_CHG BのADC=977、REF_RAW=00000000、十進整数=0。',
 'CAL/AR_READのresult=0、ATE/TX/RESULTのresult=0がこのREFと一致。',
 '他回路のREF0000002A（DISCHG_I A=42）等をB点の返却値として選ばない。',
 'NF55/RX/RAWの長いARは製品受信原文の診断記録。ATE応答行とは別レコード。','',
 '重要な行番号（コピー原本のCSV行番号）',
 'NF55 AR受信: '+str(frames[0]['source_line']),
 'CAL AR読戻し記録: '+str(cal[0]['source_line']),
 'ATE AR返却記録: '+str(selected[0]['source_line']),
 '原本SHA-256: '+evidence['source_sha256'],'',
 '推測・未確認事項',
 '本CSVのATE/TX/RESULTは共通処理の論理応答ログで、物理ATE線のバイト捕捉ではない。',
 '物理ATEで別文字列が届く場合、ATE側の受信トレースと接続経路の確認が必要。',
 '既存UART通しMockではREF0/42/1850から0+CR／42+CR／1850+CRだけを送信済み。',
 'このCSVから、AR生フレームがATE UARTへ混入したとは確認できない。',
 '書込みREFの内部保存・小数保持をこの照合だけで判定しない。0はユーザーが許容済み。','',
 '別項目: ATEエラー記録は'+str(len(errors))+'件（詳細Evidence_Rev0.json）。',
 'ERP/STATUSの製品通信timeout、QR_ARMINGは別事象であり、本解析で修正・Closeしない。','',
 '今回の操作: 元CSV読取り・コピー・独立分解のみ。元ファイル、FW、実機、ポートを変更しない。',
 '保存物: 原CSVコピー、Evidence_Rev0.json、AR_All_Points_Rev0.csv、本結果。']
(out/'Result_Rev0.txt').write_text('\n'.join(lines)+'\n',encoding='utf8')
print(json.dumps({'records':len(rows),'selected_ref':b,'ate_ar_result':selected[0]['result'],
                  'lines':{'nf55':frames[0]['source_line'],'cal':cal[0]['source_line'],'ate':selected[0]['source_line']},
                  'ate_error_count':len(errors),'ar_format_match':True},ensure_ascii=False,indent=2))
