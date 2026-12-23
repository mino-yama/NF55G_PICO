from pathlib import Path
import sys,shutil,json,venv,importlib.metadata,subprocess
from pip._vendor.distlib.scripts import ScriptMaker
root=Path(__file__).resolve().parents[2]
out=Path(__file__).resolve().parent
env=root/'.venv'
scripts=env/'Scripts'
backup=out/'venv_scripts_before'
if backup.exists():raise SystemExit('Backup exists; do not overwrite')
shutil.copytree(scripts,backup)
shutil.copy2(env/'pyvenv.cfg',out/'pyvenv_before.cfg')
builder=venv.EnvBuilder(with_pip=False)
context=builder.ensure_directories(str(env))
builder.create_configuration(context)
builder.setup_scripts(context)
maker=ScriptMaker(None,str(scripts))
maker.executable=str(scripts/'python.exe')
maker.clobber=True
maker.variants={''}
written=[]
for entry in importlib.metadata.entry_points(group='console_scripts'):
 written.extend(maker.make(entry.name+' = '+entry.value))
checks={}
for name,args in {'pip':['pip.exe','--version'],'mpremote':['mpremote.exe','--version'],'pyserial':['pyserial-ports.exe','--help'],'cmake':['cmake.exe','--version'],'ninja':['ninja.exe','--version']}.items():
 p=subprocess.run([str(scripts/args[0]),*args[1:]],capture_output=True,timeout=30)
 checks[name]={'exit':p.returncode,'stdout':p.stdout.decode('utf-8','replace'),'stderr':p.stderr.decode('utf-8','replace')}
summary={'scripts_regenerated':[str(Path(x).name) for x in written],'checks':checks}
(out/'Venv_Repair_Result.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v['exit'] for k,v in checks.items()}),flush=True)
