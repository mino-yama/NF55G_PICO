"""指定CSVの校正/ATE記録を抽出する。機器接続なし。"""
import csv,hashlib,io,json
from pathlib import Path
OUT=Path(__file__).resolve().parent
SRC=Path('F:/BANK_A/20261202_131051_T001571.csv')
data=SRC.read_bytes();(OUT/SRC.name).write_bytes(data)
assert (OUT/SRC.name).read_bytes()==data
rows=list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
(OUT/'Source_Manifest.json').write_text(json.dumps({'source':str(SRC),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'rows':len(rows)},indent=2),encoding='utf-8')
for i,r in enumerate(rows,2):
 if r['category']=='CAL' or (r['category']=='ATE' and r['direction']=='TX' and r['detail'].startswith(('CAL_','AR_'))):
  print(json.dumps({'line':i,'time':r['timestamp'],'category':r['category'],'event':r['event'],'result':r['result'],'detail':r['detail'],'raw_hex':r['raw_hex'] if r['cmd'] in ('AD','AR') else ''},ensure_ascii=False))
print('LAST',json.dumps(rows[-1],ensure_ascii=False))
