import com.android.apksig.ApkSigner;
import com.android.apksig.ApkVerifier;
import java.io.*;
import java.security.*;
import java.security.cert.X509Certificate;
import java.util.*;
/** Keystore password is supplied through environment, never command-line or source. */
public class SignApk {
 public static void main(String[] args) throws Exception {
  if (args.length == 1) {
   ApkVerifier.Result r = new ApkVerifier.Builder(new File(args[0])).build().verify();
   if (!r.isVerified() || !r.isVerifiedUsingV2Scheme()) throw new Exception("APK v2 verification failed: " + r.getErrors());
   System.out.println("APK verified: v1="+r.isVerifiedUsingV1Scheme()+" v2="+r.isVerifiedUsingV2Scheme());
   for(X509Certificate c:r.getSignerCertificates()) System.out.println("Signer SHA256="+HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(c.getEncoded())));
   return;
  }
  char[] password=System.getenv("TTRL_APK_STORE_PASSWORD").toCharArray();
  KeyStore store=KeyStore.getInstance("PKCS12");
  try(InputStream in=new FileInputStream(args[0])) {store.load(in,password);}
  PrivateKey key=(PrivateKey)store.getKey("ttrl-demo",password);
  X509Certificate cert=(X509Certificate)store.getCertificate("ttrl-demo");
  ApkSigner.SignerConfig config=new ApkSigner.SignerConfig.Builder("ttrl-demo",key,List.of(cert)).build();
  new ApkSigner.Builder(List.of(config)).setInputApk(new File(args[1])).setOutputApk(new File(args[2]))
   .setMinSdkVersion(26).setV1SigningEnabled(true).setV2SigningEnabled(true).setV3SigningEnabled(false).build().sign();
 }
}
