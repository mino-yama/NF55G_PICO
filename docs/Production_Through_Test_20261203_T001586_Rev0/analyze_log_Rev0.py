"""受領ログを読み取り専用で再解析する。出力先は標準出力。製品判定は行わない。"""
import csv
import hashlib
import json
import struct
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name('20261203_165312_T001586.csv')
blob = path.read_bytes()
table = list(csv.reader(blob.decode('utf-8-sig').splitlines()))
assert len(table[0]) == 14 and all(len(row) == 14 for row in table)
rows = [dict(zip(table[0], row)) for row in table[1:]]
frames, signals, errors, writes = [], Counter(), [], []
for line, row in enumerate(rows, 2):
    if row['result'].startswith('ERR:'):
        errors.append(dict(line=line, **row))
    if row['category'] == 'NF55' and row['event'] == 'RAW':
        raw = bytes.fromhex(row['raw_hex'])
        if raw.startswith(b'\x02'):
            etx = raw.rfind(b'\x03')
            bcc = 0
            for byte in raw[1:etx + 1]:
                bcc ^= byte
            valid = etx >= 3 and len(raw) == etx + 3 and raw[etx + 1:].upper() == f'{bcc:02X}'.encode()
            frames.append(dict(line=line, direction=row['direction'], cmd=raw[1:3].decode(), data_length=etx-3, bcc_ok=valid))
        else:
            signals[row['direction'] + ':' + raw.hex().upper()] += 1
    if row['category'] == 'CAL' and row['event'] == 'WRITE':
        details = dict(item.split('=', 1) for item in row['detail'].split(';') if '=' in item)
        value = abs(Decimal(details['input']))
        calc = Decimal(row['result'])
        response = bytes.fromhex(row['raw_hex'])
        # AD応答DATAはTYPE/POINT2字＋ADC6字＋calc HEX8字。
        data = response[3:response.rfind(b'\x03')].decode()
        previous_tx = next(r for r in reversed(rows[:line-2]) if r['category']=='NF55' and r['direction']=='TX' and r['raw_hex'].startswith('024144'))
        sent = bytes.fromhex(previous_tx['raw_hex'])
        sent_data = sent[3:sent.rfind(b'\x03')].decode()
        matching_read = next(r for r in rows[line-1:] if r['category']=='CAL' and r['event']=='AD_CALC_READ' and ('target='+details['target']+';point='+details['point']+';') in r['detail'])
        checks = dict(response_calc_hex=data[8:16] == details['CALC_RAW'], response_adc=int(data[2:8], 16) == int(details['AD_ADC']), sent_value=sent_data == details['AD_DATA'], value_hex=sent_data[2:] == details['VALUE8'], calc_decimal=Decimal(struct.unpack('>f',bytes.fromhex(details['CALC_RAW']))[0]) == calc, cached_read=matching_read['result'] == row['result'])
        writes.append(dict(line=line,target=details['target'],point=details['point'],input=str(value),calc=str(calc),difference_against_input_times_1000=str(calc-value*1000),reference_percent=str((calc-value*1000)/(value*1000)*100),checks=checks))
counts = Counter(row['result'] for row in rows if row['category']=='ATE' and row['result'].startswith('ERR:'))
result = dict(source=str(path),sha256=hashlib.sha256(blob).hexdigest(),bytes=len(blob),data_rows=len(rows),field_count=14,start=rows[0]['timestamp'],end=rows[-1]['timestamp'],ate_requests=sum(r['category']=='ATE' and r['event']=='REQUEST' for r in rows),ate_results=sum(r['category']=='ATE' and r['event']=='RESULT' for r in rows),ate_errors=dict(counts),error_rows=errors,complete_frame_count=len(frames),bad_frames=[f for f in frames if not f['bcc_ok']],frames=frames,signals=dict(signals),calibration=writes)
assert not result['bad_frames']
assert all(all(w['checks'].values()) for w in writes)
print(json.dumps(result, ensure_ascii=False, indent=2))
