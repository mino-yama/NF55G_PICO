"""Independent Decimal decision against the actual ATE→Mock-NF write path."""
import json,struct
from decimal import Decimal
from pathlib import Path
from src import calibration_guard as guard
from src.calibration_write import DIRECT_AD_TYPES
from src.frame import build_frame
from src.mock_nf55g import ScenarioStep
from tests import test_direct_ad
OUT=Path(__file__).resolve().parent
results=[]
for target in guard.TARGETS:
 for point in ('A','B'):
  lower=Decimal(str(getattr(guard.settings,f'{target}_{point}_LOWER')))
  upper=Decimal(str(getattr(guard.settings,f'{target}_{point}_UPPER')))
  for candidate in (lower-Decimal('1e-10'),lower,(lower+upper)/2,upper,upper+Decimal('1e-10'),Decimal(0)):
   for sign in ('','-'):
    text=sign+str(candidate)
    expected=lower<=abs(Decimal(text))<=upper
    for mode in ('direct','cache'):
     typepoint=DIRECT_AD_TYPES[target]+(b'1' if point=='A' else b'2')
     h=test_direct_ad.DirectADTests()
     h.sample(ScenarioStep.ack_response('AD',typepoint+b'00000144A8699A'))
     token=None
     if mode=='cache':
      token=h.app.measurements.begin(target,point)
      h.app.measurements.complete(token,b'original signed reading',text,'V' if target=='BATT_V' else 'mV')
      h.ate(f'CAL_MEASUREMENT_{target}? {point}')
      saved=h.app.measurements.get(token)
     before=list(h.uart.tx_log)
     command=f'AD_{target}_{point}_{text}' if mode=='direct' else f'CAL_WRITE_{target} {point}'
     reply=h.ate(command)
     if expected:
      assert reply.startswith('OK:'),(command,reply)
      value8=struct.pack('>f',float(abs(Decimal(text)))).hex().upper()
      assert build_frame('AD',typepoint+value8.encode()) in h.uart.tx_log
      assert h.scenario.handled_command_count==2
     else:
      assert reply=='ERR:'+('AD_WRITE' if mode=='direct' else 'CAL_WRITE')+'_RANGE',(command,reply)
      assert h.uart.tx_log==before
      if token:
       assert h.app.measurements.get(token)==saved
       assert h.app.calibration_write.queried[(target,point)]==token
     assert build_frame('AR') not in h.uart.tx_log
     results.append({'target':target,'point':point,'input':text,'mode':mode,'allowed_expected':expected,'reply':reply})
from src.calibration_write import absolute_write_value,encode_ad_value
examples=[]
for text in ('-0.8086','0.8086','-1.48','1.48','-1.85','1.85','-2.22','2.22'):
 magnitude=absolute_write_value(text)
 verdict=guard.check_value('BATT_CHG','A',magnitude,encode_ad_value(magnitude))
 examples.append({'input':text,'absolute':magnitude,'verdict':verdict or 'ALLOW'})
result={'cases':len(results),'accepted':sum(r['allowed_expected'] for r in results),'rejected':sum(not r['allowed_expected'] for r in results),'all_passed':True,'examples':examples,'results':results}
(OUT/'Independent_Matrix_Rev0.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
print(json.dumps({k:v for k,v in result.items() if k!='results'},indent=2))
