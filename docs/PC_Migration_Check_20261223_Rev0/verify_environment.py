from pathlib import Path
import sys, json, subprocess, unittest, contextlib, time, os
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0,str(ROOT))
results={}
with (OUT/'Host_Mock_Tests.log').open('w',encoding='utf-8') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_*.py')
    result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    results['tests']={'run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'success':result.wasSuccessful()}
print(json.dumps(results['tests']),flush=True)
commands={
'git_status':['--no-optional-locks','status','--porcelain=v1','-uall'],
'staged':['diff','--cached','--name-status'],
'source_staged':['diff','--cached','--name-status','--','src','firmware','tests','scripts','tools','calibration_limits.py','manufacturing_parameters.py'],
'head':['log','-1','--format=%H %cs %s'],
'remote_comparison':['rev-list','--left-right','--count','HEAD...origin/main'],
'git_environment':['config','--show-origin','--get-regexp',r'core.(autocrlf|safecrlf|eol|longpaths)'],
'historical_ignore_cr':['diff','--ignore-cr-at-eol','--exit-code','--','docs/USB_SubMCU_Host_Preparation_20261111'],
}
for name,args in commands.items():
    try:
        p=subprocess.run(['git','-c','core.safecrlf=false',*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
        (OUT/(name+'.stdout.txt')).write_bytes(p.stdout)
        (OUT/(name+'.stderr.txt')).write_bytes(p.stderr)
        results[name]={'exit':p.returncode,'stdout_bytes':len(p.stdout),'stderr_bytes':len(p.stderr)}
    except Exception as exc:
        results[name]={'error':str(exc)}
    (OUT/'Verification_Result.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    print(name+': '+json.dumps(results[name]),flush=True)
