from pathlib import Path
import json,hashlib,sys,subprocess,os,importlib.metadata
root=Path(__file__).resolve().parents[2]
out=Path(__file__).resolve().parent
env=os.environ.copy();env['PYTHONIOENCODING']='utf-8'
results={'python':sys.version,'interpreter':sys.executable,'dependencies':{name:importlib.metadata.version(name) for name in ['pyserial','python-docx','mpremote']}}
for name,args in {'pip312':['pip3.12.exe','--version'],'pip':['pip.exe','--version'],'mpremote':['mpremote.exe','--version'],'cmake':['cmake.exe','--version'],'ninja':['ninja.exe','--version']}.items():
 p=subprocess.run([str(root/'.venv/Scripts'/args[0]),*args[1:]],capture_output=True,env=env,timeout=30)
 results[name]={'exit':p.returncode,'stdout':p.stdout.decode('utf-8','replace'),'stderr':p.stderr.decode('utf-8','replace')}
for name,args in {'vscode_status':['status','--short','--','.vscode'],'staged_final':['diff','--cached','--name-status'],'source_staged_final':['diff','--cached','--name-status','--','src','firmware','tests','scripts','tools','calibration_limits.py','manufacturing_parameters.py']}.items():
 p=subprocess.run(['git','-c','core.safecrlf=false',*args],cwd=root,capture_output=True,timeout=60)
 (out/(name+'.txt')).write_bytes(p.stdout)
 results[name]={'exit':p.returncode,'stdout_bytes':len(p.stdout),'stderr':p.stderr.decode('utf-8','replace')}
original=json.loads((out/'Source_Index_Comparison.json').read_text(encoding='utf-8'))
changed=[]
for entry in original:
 if entry['path'].startswith('.vscode/'):continue
 data=(root/entry['path']).read_bytes()
 digest=hashlib.sha1(b'blob '+str(len(data)).encode()+bytes([0])+data).hexdigest()
 if digest!=entry['raw']:changed.append(entry['path'])
results['source_changes_since_start']=changed
results['activation_old_path_remains']='OneDrive\\My Document' in (root/'.venv/Scripts/activate.bat').read_text(encoding='utf-8')
(out/'Final_Environment_Check.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'launcher_checks':{name:results[name]['exit'] for name in ['pip312','pip','mpremote','cmake','ninja']},'source_changes':changed,'old_activation_path':results['activation_old_path_remains']}),flush=True)
