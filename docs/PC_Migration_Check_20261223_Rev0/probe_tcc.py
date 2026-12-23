from pathlib import Path
import subprocess, os, json
root=Path(__file__).resolve().parents[2]
out=Path(__file__).resolve().parent
tcc=root/'tools/usb_submcu/host-test-tcc/tcc'
c=out/'tcc_probe.c'
c.write_text('#include <stdbool.h>\n#include <stdio.h>\nint main(void){bool ok=true; puts(ok?"OK":"NG");return !ok;}\n',encoding='ascii')
results={}
for label,extra in [('baseline',{}),('environment',{'C_INCLUDE_PATH':'tools/usb_submcu/host-test-tcc/tcc/include','LIBRARY_PATH':'tools/usb_submcu/host-test-tcc/tcc/lib'})]:
 env=os.environ.copy();env.update(extra)
 p=subprocess.run([str(tcc/'tcc.exe'),str(c),'-o',str(out/('tcc_probe_'+label+'.exe'))],capture_output=True,env=env)
 results[label]={'exit':p.returncode,'stdout':p.stdout.decode('utf-8','replace'),'stderr':p.stderr.decode('utf-8','replace')}
 print(label,p.returncode,repr(p.stderr),flush=True)
(out/'TCC_Probe_Result.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
