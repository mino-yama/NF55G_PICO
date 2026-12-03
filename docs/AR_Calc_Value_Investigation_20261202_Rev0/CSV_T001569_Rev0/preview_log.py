import csv,hashlib,json,shutil
from pathlib import Path
OUT=Path(__file__).resolve().parent
SRC=Path('F:/BANK_A/20261202_113256_T001569.csv')
data=SRC.read_bytes();dest=OUT/SRC.name;dest.write_bytes(data)
assert hashlib.sha256(dest.read_bytes()).digest()==hashlib.sha256(data).digest()
rows=list(csv.DictReader(data.decode('utf-8-sig').splitlines()))
(OUT/'Source_Manifest.json').write_text(json.dumps({'source':str(SRC),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'rows':len(rows)},indent=2),encoding='utf-8')
for i,r in enumerate(rows,2):
 if r['category']=='CAL' or r['category']=='ATE' or (r['category']=='NF55' and (r['cmd'] in ('AD','AR') or r['raw_hex'].startswith(('024144','024152')))):
  print(str(i)+' '+json.dumps(r,ensure_ascii=False))
