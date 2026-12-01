"""SD一覧をRAMへ蓄積せず、最新試行CSVだけを回収する。製品通信は再実行しない。"""
import json,time,hashlib,csv,io,shutil
from pathlib import Path
from mpremote.transport_serial import SerialTransport
out=Path(__file__).resolve().parent
original=json.loads((out/'Result_Rev0.json').read_text(encoding='utf8'))
assert original['trial_id']=='T001547'
shutil.copyfile(out/'Result_Rev0.json',out/'SD_Capture_Attempt1_Rev0.json')
t=SerialTransport('COM14',timeout=2)
resume=False;detached=False
def run(code):
 a,b=t.exec_raw(code,timeout=90)
 with (out/'sd_recovery_operations.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps({'code':code,'stdout':a.decode('utf8','replace'),'stderr':b.decode('utf8','replace')})+'\n')
 if b:raise RuntimeError(b.decode('utf8','replace'))
 return a.decode('utf8','replace')
def get(expr):
 s=run("print(chr(10)+'__SD_JSON__'+json.dumps("+expr+")+'__SD_END__')")
 return json.loads(s.rsplit('__SD_JSON__',1)[1].split('__SD_END__')[0])
try:
 for attempt in range(3):
  try:t.enter_raw_repl(soft_reset=False);break
  except Exception:
   if attempt==2:raise
   time.sleep(1)
 run("import sys,machine,binascii,json,os,hashlib,gc\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is not None")
 resume=True
 run("assert not app._comm_busy()\nassert not app.logger.active and not app.logger.test_running\nassert app.logger.sd_sink.file is None\nassert app.server is None or not app.server.has_work()\nsd_recovery_server=app.server\napp.server=None")
 detached=True
 run("sd_inventory=None\ngc.collect()\nfrom src.log_filename import log_identity\nsd_newest_number=-1\nsd_newest_path=None\nsd_newest_bank=None\nsd_bank_counts={}\nfor bank in ('BANK_A','BANK_B'):\n directory=app.logger.sd_sink.root+'/'+bank\n count=0\n try:\n  for entry in os.ilistdir(directory):\n   identity=log_identity(entry[0])\n   if identity and identity[0]=='T':\n    count+=1\n    if identity[1]>sd_newest_number:\n     sd_newest_number=identity[1]\n     sd_newest_path=directory+'/'+entry[0]\n     sd_newest_bank=bank\n  sd_bank_counts[bank]=count\n except OSError:\n  sd_bank_counts[bank]=None\n gc.collect()\nassert sd_newest_number==1547,(sd_newest_number,sd_newest_path)\nassert app.logger.last_test_id=='T001547'\nassert sd_newest_path.rsplit('/',1)[1]==app.logger.last_test_filename\ndef sd_lowmem_digest(path):\n h=hashlib.sha256()\n with open(path,'rb') as f:\n  while True:\n   chunk=f.read(256)\n   if not chunk:break\n   h.update(chunk)\n return binascii.hexlify(h.digest()).decode()")
 latest=get("{'path':sd_newest_path,'filename':sd_newest_path.rsplit('/',1)[1],'bank':sd_newest_bank,'trial_number':sd_newest_number,'size':os.stat(sd_newest_path)[6]}")
 counts=get('sd_bank_counts')
 remote_sha=get('sd_lowmem_digest(sd_newest_path)')
 data=t.fs_readfile(latest['path'])
 assert hashlib.sha256(data).hexdigest()==remote_sha
 dest=out/latest['filename']
 dest.write_bytes(data)
 reader=csv.DictReader(io.StringIO(data.decode('utf-8-sig')))
 rows=list(reader)
 assert len(reader.fieldnames)==14
 assert all(None not in row and all(value is not None for value in row.values()) for row in rows)
 assert any(row['event']=='TRIAL_START' and 'T001547' in row['detail'] for row in rows)
 assert any(row['event']=='TRIAL_END_REQUEST' and 'T001547' in row['detail'] for row in rows)
 assert any(row['category']=='ATE' and row['direction']=='TX' and row['detail']=='INFO_REFRESH' and row['result']=='ERR:ACK_TIMEOUT' for row in rows)
 original.update(status='COMMUNICATION_ISSUE_CSV_RETRIEVED',latest_csv=latest,
                 csv_sha256=remote_sha,csv_records=len(rows),csv_retrieved=True,
                 latest_trial_verified=True,bank_trial_file_counts=counts,
                 sd_capture_recovery='Streaming ilistdir plus gc; no product command repeated',
                 errors=[error for error in original['errors'] if error.startswith('INFO_REFRESH:')])
 original.pop('traceback',None)
 (out/'SD_File_Inventory_Rev0.json').write_text(json.dumps({'method':'streaming ilistdir; summary only','bank_trial_file_counts':counts,'latest':latest},indent=2),encoding='utf8')
 print(json.dumps({'latest_csv':latest,'sha256_match':True,'records':len(rows),'bank_trial_files':counts},indent=2),flush=True)
finally:
 if detached:run('app.server=sd_recovery_server')
 if resume:t.exec_raw_no_follow('app.run()')
 t.close()
 original.update(app_resumed=resume,port_closed=True)
 (out/'Result_Rev0.json').write_text(json.dumps(original,ensure_ascii=False,indent=2),encoding='utf8')
