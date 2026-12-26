from pathlib import Path
import subprocess,os,json,tempfile,psutil
root=Path(__file__).resolve().parent.parent
out=Path(__file__).resolve().parent
cmake=root/'.venv/Lib/site-packages/cmake/data/bin/cmake.exe'
tool=Path(os.environ['LOCALAPPDATA'])/'Arduino15/packages/rp2040/tools/pqt-gcc/4.1.0-1aec55e'
def run(cmd,log):
 with log.open('wb') as f:
  proc=subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT)
  try:return proc.wait(timeout=60)
  except subprocess.TimeoutExpired:
   owner=psutil.Process(proc.pid)
   for child in reversed(owner.children(recursive=True)):
    try:child.terminate()
    except psutil.NoSuchProcess:pass
   owner.terminate();proc.wait();return 'TIMEOUT_60S'
results={}
for name,source,target,extra in [
 ('qr','usb_submcu_host_probe','usb_submcu_host_probe',['-DPROBE_UART_TX_PIN=0','-DPROBE_CONTINUOUS=ON','-DPROBE_QR_ARM=ON','-DPROBE_QR_ERROR_DETAIL=ON']),
 ('dmm','usb_submcu_external_meter_host','usb_submcu_external_meter_relay',[])]:
 build=Path(tempfile.mkdtemp(prefix='nf55g_arm_'+name+'_'))
 cmd=[str(cmake),'-S',str(root/'firmware'/source),'-B',str(build),'-G','Ninja',
 '-DPICO_SDK_PATH='+str(root/'tools/usb_submcu/pico-sdk-2.2.0'),'-DPICO_TOOLCHAIN_PATH='+str(tool),
 '-Dpioasm_DIR='+str(root/'tools/usb_submcu/sdk-tools-2.2.0/pioasm'),
 '-Dpicotool_DIR='+str(root/'tools/usb_submcu/picotool-2.2.0/picotool'),
 '-DCMAKE_MAKE_PROGRAM='+str(root/'.venv/Scripts/ninja.exe'),'-DCMAKE_BUILD_TYPE=Release',*extra]
 rc=run(cmd,out/(name+'_configure_short.log'))
 results[name]={'configure':rc,'command':cmd,'build_dir':str(build)}
 print(name,'configure',rc,flush=True)
 if rc==0:
  rc=run([str(cmake),'--build',str(build),'--target',target,'--parallel','8'],out/(name+'_build.log'))
  results[name]['build']=rc
  print(name,'build',rc,flush=True)
 (out/'arm_results.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
