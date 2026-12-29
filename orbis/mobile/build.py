"""Build with JDK 17, Android platform 35 and build tools 35. No Gradle required."""
import os, subprocess, zipfile
from pathlib import Path
os.chdir(Path(__file__).parent)
sdk = Path(os.environ["ANDROID_HOME"])
java = Path(os.environ["JAVA_HOME"])/"bin"
bt = Path(os.getenv("ORBIS_BUILD_TOOLS", sdk/"build-tools"/"35.0.0"))
jar = Path(os.getenv("ORBIS_ANDROID_JAR", sdk/"platforms"/"android-35"/"android.jar"))
out = Path("build")
out.mkdir(exist_ok=True)
def run(*a):
    subprocess.run([str(x) for x in a], check=True)

run(bt/"aapt2", "compile", "--dir","res","-o",out/"res.zip")
run(bt/"aapt2","link","-I",jar,"--manifest","AndroidManifest.xml","-o",out/"app.zip",out/"res.zip")
boot = os.pathsep.join(map(str,[bt/"core-lambda-stubs.jar",jar]))
run(java/"javac","-encoding","UTF-8","-source","8","-target","8","-bootclasspath",boot,"-d",out,*Path("src").glob("*.java"))
run(java/"java","-cp",bt/"lib/d8.jar","com.android.tools.r8.D8","--min-api","28","--lib",jar,"--output",out,*list((out/"cz/hanzhub/orbis/mobile").glob("*.class")))
with zipfile.ZipFile(out/"app.zip","a") as apk:
    apk.write(out/"classes.dex","classes.dex")
run(bt/"zipalign","-f","4",out/"app.zip",out/"aligned.apk")
key = Path(os.environ["ORBIS_DEBUG_KEY"])
if not key.exists():
    run(java/"keytool","-genkeypair","-alias","orbis-test","-keystore",key,"-keyalg","RSA","-keysize","3072","-validity","3650","-storepass","android","-dname","CN=ORBIS Local Debug")
signer = [java/"java","-jar",bt/"lib/apksigner.jar"]
run(*signer,"sign","--ks",key,"--ks-pass","pass:android","--out",out/"Orbis-Scan.apk",out/"aligned.apk")
run(*signer,"verify","--verbose",out/"Orbis-Scan.apk")
