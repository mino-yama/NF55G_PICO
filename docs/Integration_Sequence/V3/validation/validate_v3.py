"""Host/Mock検証だけを実施し、実機ポートを開かず証跡を保存する。"""
from contextlib import redirect_stdout
import io,json,sys,unittest
from pathlib import Path
import test_integration_sequence_v3 as tests

out=Path(__file__).parent/'validation'
out.mkdir(exist_ok=True)
modules=['test_integration_sequence_v3','test_integration_sequence_v2','test_run_integration_sequence',
         'test_run_integration_expanded_20261128','test_run_integration_endurance_20261128']
log=io.StringIO()
suite=unittest.defaultTestLoader.loadTestsFromNames(modules)
result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
(out/'Host_Mock_Tests.log').write_text(log.getvalue(),encoding='utf-8')
print(log.getvalue())
assert result.wasSuccessful()
r,d,_,_,waits=tests.RunnerTests().execute(count=1)
preview=io.StringIO()
with redirect_stdout(preview):tests.v3.main([])
(out/'Dry_Run.json').write_text(preview.getvalue(),encoding='utf-8')
assert json.loads(preview.getvalue())['hardware_sent'] is False
summary=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),
    hardware_sent=False,normal_set=r['per_set'][0],defaults=json.loads(preview.getvalue()))
(out/'Validation.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in summary.items() if k!='defaults'},ensure_ascii=False,indent=2))
