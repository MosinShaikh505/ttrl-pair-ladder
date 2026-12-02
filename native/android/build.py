"""Local build only. No downloads, CI, embedded keystore, or SDK license acceptance."""
import argparse, hashlib, os, pathlib, subprocess, tempfile, zipfile
ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOLS = {
 'android.jar': '84072541cbb711eff89f7277100ff854929a446dba7ceb1b195c340e0b4fd3cb',
 'aapt2.jar': '028916a040b58f34c9c89984e1bc48f8da6581662014f2b66391860def8b9c36',
 'r8.jar': '58366f77067207c39a17d469de7b05701d2877212a9c55201bcb0af43e59e903',
 'apksig.jar': 'c070ed1394629d74641aa0906f60b2ffa1ee77e6366a1f93437f59717b1aeb89',
}
def main():
 p=argparse.ArgumentParser(); p.add_argument('--tools',type=pathlib.Path,required=True); p.add_argument('--keystore',type=pathlib.Path,required=True); p.add_argument('--output',type=pathlib.Path,required=True); a=p.parse_args()
 tools=a.tools.resolve(); output=a.output.resolve(); keystore=a.keystore.resolve()
 if output.exists(): raise SystemExit('Refusing to overwrite an APK')
 if not os.environ.get('TTRL_APK_STORE_PASSWORD'): raise SystemExit('TTRL_APK_STORE_PASSWORD is required')
 if keystore.is_relative_to(ROOT): raise SystemExit('Keystore must be outside the repository')
 for name,digest in TOOLS.items():
  if hashlib.sha256((tools/name).read_bytes()).hexdigest()!=digest: raise SystemExit('Tool hash mismatch: '+name)
 def run(*args): subprocess.run([str(x) for x in args],check=True)
 with tempfile.TemporaryDirectory(prefix='ttrl-apk-') as temp:
  b=pathlib.Path(temp); classes=b/'classes'; dex=b/'dex'; classes.mkdir(); dex.mkdir()
  with zipfile.ZipFile(tools/'aapt2.jar') as z: (b/'aapt2').write_bytes(z.read('aapt2'))
  (b/'aapt2').chmod(0o700)
  run('java','-m','jdk.compiler/com.sun.tools.javac.Main','-source','8','-target','8','-classpath',tools/'android.jar','-d',classes,ROOT/'native/android/src/tech/ttrl/pairladder/MainActivity.java')
  run(b/'aapt2','link','-I',tools/'android.jar','--manifest',ROOT/'native/android/AndroidManifest.xml','-o',b/'unsigned.apk')
  run('java','-cp',tools/'r8.jar','com.android.tools.r8.D8','--lib',tools/'android.jar','--min-api','26','--output',dex,*sorted(classes.rglob('*.class')))
  with zipfile.ZipFile(b/'unsigned.apk','a') as z: z.write(dex/'classes.dex','classes.dex')
  run('java','-m','jdk.compiler/com.sun.tools.javac.Main','-cp',tools/'apksig.jar','-d',b,ROOT/'native/android/SignApk.java')
  cp=str(b)+os.pathsep+str(tools/'apksig.jar')
  run('java','-cp',cp,'SignApk',keystore,b/'unsigned.apk',output)
  run('java','-cp',cp,'SignApk',output)
if __name__=='__main__': main()
