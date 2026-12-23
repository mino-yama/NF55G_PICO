from pathlib import Path
import os,sys,json,contextlib,unittest,subprocess
root=Path(__file__).resolve().parents[2]
out=Path(__file__).resolve().parent
os.chdir(root)
sys.path.insert(0,str(root))
os.environ['C_INCLUDE_PATH']='tools/usb_submcu/host-test-tcc/tcc/include'
os.environ['LIBRARY_PATH']='tools/usb_submcu/host-test-tcc/tcc/lib'
with (out/'Host_Mock_Tests_Final.log').open('w',encoding='utf-8') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
 suite=unittest.defaultTestLoader.discover('tests',pattern='test_*.py')
 result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
summary={'run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'success':result.wasSuccessful()}
p=subprocess.run([sys.executable,'-m','pip','check'],capture_output=True)
summary['pip_check']={'exit':p.returncode,'stdout':p.stdout.decode('utf-8','replace'),'stderr':p.stderr.decode('utf-8','replace')}
(out/'Final_Test_Result.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary),flush=True)
sys.exit(0 if result.wasSuccessful() and p.returncode==0 else 1)
