import json,struct
from pathlib import Path
root=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
case=root/'docs/QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/QR_Response_Check_20261130'
source=case/'export_20261130_162916_712848700.json'
data=json.loads(source.read_text(encoding='utf-8'))
assert data['data']['complete']
stream=data['stream'];records=[];invalid_records=[]
for event in stream:
 if event['type']!='record':continue
 ticks,before,after,error,line=event['item']
 if len(line)!=153 or not line.startswith('@'):
  invalid_records.append({'parent_ticks':ticks,'before':before,'after':after,'error':error,'raw_ascii':line});continue
 raw=bytes.fromhex(line[1:]);seq,ms,kind,addr,instance,size,payload=struct.unpack('<IIBBBB64s',raw)
 payload=payload[:size]
 r={'parent_ticks':ticks,'before':before,'after':after,'error':error,'seq':seq,'host_ms':ms,'kind':kind,'usb_addr':addr,'usb_instance':instance,'size':size,'payload_hex':payload.hex(),'raw_ascii':line}
 if kind==14:
  loops,frames,drops,qrs,hids,flags=struct.unpack('<6I',payload)
  r['health']={'main_loops':loops,'usb_frames':frames,'drops':drops,'qr_count':qrs,'hid_count':hids,'flags':flags,'qr_enabled':bool(flags&1)}
 if kind==16:r['arm']={'id':payload[:24].decode(),'discarded':payload[-1]}
 if kind==13:r['host_error_code']=payload[0];r['host_error_name']={6:'QR_ALT_DIGITS'}.get(payload[0],'OTHER')
 records.append(r)
rx_parts=[];rx_issues=[];expected_offset=0
for x in stream:
 if x['type']!='rx':continue
 if x['offset']!=expected_offset:rx_issues.append({'offset':x['offset'],'issue':'OFFSET_GAP','expected':expected_offset})
 try:rawpart=bytes.fromhex(x['hex'])
 except ValueError:
  rx_issues.append({'offset':x['offset'],'issue':'INVALID_HEX','text':x['hex']});expected_offset=x['offset']+256;continue
 if len(rawpart)!=256 and x['offset']!=11008:rx_issues.append({'offset':x['offset'],'issue':'SHORT_CHUNK','bytes':len(rawpart)})
 rx_parts.append({'offset':x['offset'],'hex':x['hex']});expected_offset=x['offset']+256
tx=b''.join(bytes.fromhex(x['hex']) for x in stream if x['type']=='tx')
(case/'parent_to_qr_host.bin').write_bytes(tx)
(case/'parent_to_qr_host.txt').write_text(tx.decode('ascii'),encoding='utf-8')
(case/'Received_Chunk_Recovery.json').write_text(json.dumps({'complete':not rx_issues,'valid_parts':rx_parts,'issues':rx_issues},ensure_ascii=False,indent=2),encoding='utf-8')
(case/'Decoded_Valid_Record_Lines.txt').write_text('\n'.join(r['raw_ascii'] for r in records)+'\n',encoding='utf-8')
errors=[r for r in records if r['kind']==13]
acks=[r for r in records if r['kind']==16]
assert len(errors)==1 and errors[0]['host_error_code']==6
assert acks and acks[-1]['after']=='READING'
assert acks[-1]['arm']['id'] in tx.decode('ascii')
health=[r for r in records if r['kind']==14]
output={'source':source.name,'records':records,'invalid_records':invalid_records,'recovered_rx_complete':not rx_issues,'rx_recovery_issues':rx_issues,'acks':acks,'errors':errors,'completed_qr_records':sum(r['kind']==17 for r in records),
 'first_health':health[0]['health'],'last_health':health[-1]['health'],'rx_truncated':data['data']['metadata']['rx_truncated'],'tx_truncated':data['data']['metadata']['tx_truncated']}
(case/'Decoded_Records.json').write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in output.items() if k!='records'},ensure_ascii=False,indent=2))
