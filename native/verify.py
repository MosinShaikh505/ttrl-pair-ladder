"""Inspect native formats and verify APK v2 plus tamper rejection; not device execution."""
import argparse, hashlib, json, pathlib, struct, subprocess, tempfile, zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
def verify(tools):
 exe=ROOT/'TTRL_Pair_Ladder.exe'; apk=ROOT/'releases/TTRL_Demo_Client.apk'
 raw=exe.read_bytes(); assert raw[:2]==b'MZ'
 pe=struct.unpack_from('<I',raw,0x3c)[0]
 assert raw[pe:pe+4]==b'PE\0\0' and struct.unpack_from('<H',raw,pe+4)[0]==0x8664
 optional=pe+24; assert struct.unpack_from('<H',raw,optional)[0]==0x20b
 assert struct.unpack_from('<H',raw,optional+68)[0]==3
 flags=struct.unpack_from('<H',raw,optional+70)[0]; assert flags & 0x140==0x140
 with zipfile.ZipFile(apk) as z:
  assert z.testzip() is None
  assert z.read('classes.dex').startswith(b'dex\n')
  assert z.read('AndroidManifest.xml')[:4]==b'\x03\x00\x08\x00'
  item=z.getinfo('classes.dex')
 # Exact tooling trust matches the local-build script.
 from importlib.util import spec_from_file_location,module_from_spec
 spec=spec_from_file_location('native_build',ROOT/'native/android/build.py'); module=module_from_spec(spec); spec.loader.exec_module(module)
 assert hashlib.sha256((tools/'apksig.jar').read_bytes()).hexdigest()==module.TOOLS['apksig.jar']
 with tempfile.TemporaryDirectory(prefix='ttrl-native-check-') as temp:
  b=pathlib.Path(temp)
  subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-cp',str(tools/'apksig.jar'),'-d',str(b),str(ROOT/'native/android/SignApk.java')],check=True,capture_output=True)
  cp=str(b)+':'+str(tools/'apksig.jar')
  good=subprocess.run(['java','-cp',cp,'SignApk',str(apk)],capture_output=True,text=True,check=True)
  changed=bytearray(apk.read_bytes()); start=item.header_offset
  name_len,extra_len=struct.unpack_from('<HH',changed,start+26)
  offset=start+30+name_len+extra_len+item.compress_size//2
  changed[offset]^=1; bad=b/'tampered.apk';bad.write_bytes(changed)
  rejected=subprocess.run(['java','-cp',cp,'SignApk',str(bad)],capture_output=True,text=True)
  assert rejected.returncode!=0, 'Tampered APK accepted'
 return dict(windows=dict(path=str(exe.relative_to(ROOT)),format='PE32+ AMD64 console',aslr=True,nx=True,authenticode_signed=False,executed_on_windows=False),android=dict(path=str(apk.relative_to(ROOT)),format='APK with binary Android manifest and DEX',signature_verification=good.stdout.strip().splitlines(),tampered_dex_rejected=True,device_tested=False,emulator_tested=False,min_sdk=26,target_sdk=28,production_signing=False),ios=dict(source='native/ios/TTRLClient.xcodeproj',compiled=False,ipa_created=False,blockers=['macOS/Xcode unavailable','Apple signing team/provisioning not configured']),sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (exe,apk)},ci_run=False,scope='Cross-build/static format/signature checks only; no device runtime certification')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--tools',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args()
 result=verify(a.tools.resolve());a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
