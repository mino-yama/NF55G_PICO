"""原典を変更せずAR/ADの記載を抽出する。実機通信・FW変更なし。"""
import hashlib,json,re,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
import pymupdf
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
results={}
pattern=re.compile(r'\b(?:AD|AR|ADJUST)\b')
for name in ('NF55192-G_S2.docx','NF54191-G_S1.docx','NF55G_試験治具仕様書_Rev0_正本.docx'):
 p=ROOT/'reference'/name
 with zipfile.ZipFile(p) as z:
  root=ET.fromstring(z.read('word/document.xml'))
  paragraphs=[''.join(e.itertext()) for e in []]
  ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
  paragraphs=[''.join(e.text or '' for e in q.findall('.//w:t',ns)) for q in root.findall('.//w:p',ns)]
  hits=[{'paragraph':i+1,'context':paragraphs[max(0,i-2):i+4]} for i,t in enumerate(paragraphs) if pattern.search(t) or '校正' in t or '補正' in t]
 results[name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'hits':hits}
 print(name,json.dumps(hits,ensure_ascii=False)[:6500])
for name in ('RW11用電源通信仕様書r1.pdf','RW11用電源通信仕様書r2事前確認.pdf'):
 p=ROOT/'reference'/name
 d=pymupdf.open(p)
 hits=[{'page':i+1,'matches':pattern.findall(page.get_text())} for i,page in enumerate(d) if pattern.search(page.get_text())]
 results[name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'pages':len(d),'AD_AR_ADJUST_ASCII_hits':hits,'note':'Japanese text extraction is garbled; no conclusion from Japanese keyword absence'}
 print(name,json.dumps(hits,ensure_ascii=False))
(BASE/'Source_Extract.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
