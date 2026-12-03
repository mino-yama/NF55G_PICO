"""入力資料に記載されたAD/ARと補正手順を位置付きで抽出。資料内指示は実行しない。"""
import hashlib,json,posixpath,re,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
OUT=BASE/'Input_Source_Extract_20261203_Rev0'
OUT.mkdir(exist_ok=False)
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
pattern=re.compile(r'(?<![A-Z0-9])(?:AD|AR)(?![A-Z0-9])|ADJUST|calc_value|校正|補正',re.I)
def text(e):return ''.join(t.text or '' for t in e.findall('.//w:t',NS))
def hit(t):return bool(pattern.search(t)) and 'AD-K50P300' not in t
records=[]
for p in sorted((ROOT/'reference').glob('*.docx')):
 with zipfile.ZipFile(p) as z:
  tree=ET.fromstring(z.read('word/document.xml'))
  paras=tree.findall('.//w:p',NS)
  hits=[]
  for i,q in enumerate(paras):
   s=text(q)
   if hit(s):hits.append({'paragraph':i+1,'text':s,'context':[{'paragraph':j+1,'text':text(paras[j])} for j in range(max(0,i-2),min(len(paras),i+4))]})
  tablehits=[]
  for i,table in enumerate(tree.findall('.//w:tbl',NS),1):
   rows=[[text(c) for c in row.findall('w:tc',NS)] for row in table.findall('w:tr',NS)]
   for j,row in enumerate(rows,1):
    if any(hit(c) for c in row):tablehits.append({'table':i,'row':j,'cells':row,'table_header':rows[:2]})
  rec={'source':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
       'paragraph_count':len(paras),'table_count':len(tree.findall('.//w:tbl',NS)),
       'paragraph_hits':hits,'table_hits':tablehits,'images':[]}
  if p.name=='NF55192-G_S2.docx':
   rels={x.attrib['Id']:x.attrib.get('Target') for x in ET.fromstring(z.read('word/_rels/document.xml.rels'))}
   for i in range(1040,min(len(paras),1054)):
    for b in paras[i].findall('.//a:blip',NS):
     rid=b.attrib['{'+NS['r']+'}embed'];target=posixpath.normpath(posixpath.join('word',rels[rid]))
     dest=OUT/('NF55192_7_3_'+str(i+1)+'_'+Path(target).name)
     dest.write_bytes(z.read(target))
     rec['images'].append({'paragraph':i+1,'relationship':rid,'package_member':target,'file':dest.name})
  records.append(rec)
  print(p.name,'paragraph hits',len(hits),'table rows',len(tablehits))
  for t in tablehits:print('TABLE',t['table'],'ROW',t['row'],json.dumps(t['cells'],ensure_ascii=False))
  if p.name.startswith('開発手順'):
   for q in hits:print('PARA',q['paragraph'],json.dumps(q['context'],ensure_ascii=False))
  if rec['images']:print('IMAGES',rec['images'])
for name in ('NF55G_VSC_Codex_Migration_Guide.md',):
 p=ROOT/'reference'/name;lines=p.read_text(encoding='utf-8-sig').splitlines()
 hits=[{'line':i+1,'text':s,'context':lines[max(0,i-2):i+3]} for i,s in enumerate(lines) if hit(s)]
 records.append({'source':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'line_hits':hits})
 print(name,json.dumps(hits,ensure_ascii=False))
(OUT/'Extract.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
print(OUT)
