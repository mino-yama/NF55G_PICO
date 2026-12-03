import csv,json,struct,io
from pathlib import Path
OUT=Path(__file__).resolve().parent
rows=list(csv.DictReader(io.StringIO((OUT/'20261202_113256_T001569.csv').read_text(encoding='utf-8-sig'))))
for i,r in enumerate(rows,2):
 if r['category']=='CAL' or (r['category']=='ATE' and r['direction']=='TX' and r['detail'].startswith(('CAL_','AR_READ'))):
  row={'line':i,'time':r['timestamp'],'kind':r['category']+'/'+r['event'],'command':r['detail'] if r['category']=='ATE' else r['cmd'],'result':r['result'],'detail':r['detail'] if r['category']=='CAL' else ''}
  if r['category']=='CAL' and r['cmd']=='AD' and r['raw_hex']:
   raw=bytes.fromhex(r['raw_hex']);row['calc_hex']=raw[11:19].decode();row['calc_value']=struct.unpack('>f',bytes.fromhex(row['calc_hex']))[0]
  print(json.dumps(row,ensure_ascii=False))
print('ROW_COUNT',len(rows))
print('LAST',json.dumps(rows[-1],ensure_ascii=False))
