import csv,json
from pathlib import Path
OUT=Path(__file__).resolve().parent
for p in sorted(OUT.glob('*.csv')):
 print('FILE '+p.name)
 rows=list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
 for i,r in enumerate(rows,2):
  if (r['category']=='CAL' and r['event'] in ('WRITE','REJECT','CALC_REFERENCE','AR_READ')) or (r['category']=='ATE' and r['direction']=='TX' and r['detail'].startswith(('CAL_MEASURE_','CAL_MEASUREMENT_','CAL_WRITE_','AR_READ_','AD_READ_'))):
   print(json.dumps({'line':i,'time':r['timestamp'],'kind':r['category']+'/'+r['event'],'result':r['result'],'detail':r['detail']},ensure_ascii=False))
