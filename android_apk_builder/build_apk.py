"""Build and cryptographically sign EarlyGuard-v1.0.0-android.apk using official Android SDK tools."""
import os
import re
import shutil
import socket
import subprocess
import sys
import zipfile

from PIL import Image

ROOT = os.path.abspath(os.path.dirname(__file__))
RELEASES_DIR = os.path.abspath(os.path.join(ROOT, "..", "releases"))
BUILD_DIR = os.path.join(ROOT, "build")
RES_DIR = os.path.join(ROOT, "res")

JDK_BIN = r"D:\Apps\Android Studio\jbr\bin"
SDK_DIR = r"C:\Users\DELL\AppData\Local\Android\Sdk"
BT_DIR = os.path.join(SDK_DIR, "build-tools", "36.0.0")
ANDROID_JAR = os.path.join(SDK_DIR, "platforms", "android-35", "android.jar")

AAPT2 = os.path.join(BT_DIR, "aapt2.exe")
D8 = os.path.join(BT_DIR, "d8.bat")
ZIPALIGN = os.path.join(BT_DIR, "zipalign.exe")
APKSIGNER = os.path.join(BT_DIR, "apksigner.bat")
JAVAC = os.path.join(JDK_BIN, "javac.exe")
KEYTOOL = os.path.join(JDK_BIN, "keytool.exe")


def detect_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "10.8.85.65"


def generate_icons() -> None:
    sizes = {
        "mipmap-mdpi": 48,
        "mipmap-hdpi": 72,
        "mipmap-xhdpi": 96,
        "mipmap-xxhdpi": 144,
        "mipmap-xxxhdpi": 192,
    }
    logo_src = os.path.abspath(os.path.join(ROOT, "..", "admin", "logo_icon.png"))
    if not os.path.exists(logo_src):
        logo_src = os.path.abspath(os.path.join(ROOT, "..", "admin", "logo.png"))
    base_logo = Image.open(logo_src).convert("RGBA")
    for folder, sz in sizes.items():
        d = os.path.join(RES_DIR, folder)
        os.makedirs(d, exist_ok=True)
        base_logo.resize((sz, sz), Image.Resampling.LANCZOS).save(os.path.join(d, "ic_launcher.png"))


def stage_bundled_assets() -> str:
    assets_dir = os.path.join(BUILD_DIR, "assets")
    os.makedirs(assets_dir, exist_ok=True)
    admin_dir = os.path.abspath(os.path.join(ROOT, "..", "admin"))
    for fname in ("styles.css", "app.js", "offline_engine.js", "logo.png", "logo.jpg"):
        shutil.copyfile(os.path.join(admin_dir, fname), os.path.join(assets_dir, fname))
    with open(os.path.join(admin_dir, "index.html"), "r", encoding="utf-8") as f:
        html = f.read()
    html = html.replace("/admin-assets/", "./")
    html = re.sub(r"\?v=[0-9a-zA-Z._-]+", "", html)
    html = html.replace(
        '<a class="btn btn-sm btn-primary" href="/download/earlyguard.apk" style="display:block;text-align:center;text-decoration:none;margin-bottom:6px;">Download Android APK</a>',
        "",
    )
    with open(os.path.join(assets_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    return assets_dir


def run(cmd: list[str], env=None) -> None:
    print(">>", " ".join(cmd))
    res = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if res.returncode != 0:
        print("STDOUT:", res.stdout)
        print("STDERR:", res.stderr)
        sys.exit(res.returncode)


def build_apk() -> str:
    if os.path.exists(BUILD_DIR):
        shutil.rmtree(BUILD_DIR)
    for sub in ("compiled_res", "gen", "classes", "dex"):
        os.makedirs(os.path.join(BUILD_DIR, sub), exist_ok=True)
    os.makedirs(RELEASES_DIR, exist_ok=True)

    lan_ip = detect_lan_ip()
    java_path = os.path.join(ROOT, "src", "org", "earlyguard", "mobile", "MainActivity.java")
    if lan_ip and not lan_ip.startswith("127."):
        with open(java_path, "r", encoding="utf-8") as f:
            src = f.read()
        src = re.sub(r'DEFAULT_SERVER_URL = "http://[^"]+"', f'DEFAULT_SERVER_URL = "http://{lan_ip}:8001"', src)
        with open(java_path, "w", encoding="utf-8") as f:
            f.write(src)

    generate_icons()
    assets_dir = stage_bundled_assets()

    env = os.environ.copy()
    env["JAVA_HOME"] = r"D:\Apps\Android Studio\jbr"
    env["PATH"] = JDK_BIN + os.pathsep + env.get("PATH", "")

    res_zip = os.path.join(BUILD_DIR, "compiled_res", "res.zip")
    run([AAPT2, "compile", "--dir", RES_DIR, "-o", res_zip], env=env)

    base_apk = os.path.join(BUILD_DIR, "base.apk")
    run([
        AAPT2, "link",
        "-I", ANDROID_JAR,
        "--manifest", os.path.join(ROOT, "AndroidManifest.xml"),
        "-A", assets_dir,
        "--java", os.path.join(BUILD_DIR, "gen"),
        "-o", base_apk,
        res_zip,
    ], env=env)

    r_java = os.path.join(BUILD_DIR, "gen", "org", "earlyguard", "mobile", "R.java")
    run([
        JAVAC, "--release", "11",
        "-classpath", ANDROID_JAR,
        "-d", os.path.join(BUILD_DIR, "classes"),
        r_java, java_path,
    ], env=env)

    class_files = [
        os.path.join(dp, fn)
        for dp, _, fns in os.walk(os.path.join(BUILD_DIR, "classes"))
        for fn in fns if fn.endswith(".class")
    ]
    run([
        D8, "--min-api", "29",
        "--lib", ANDROID_JAR,
        "--output", os.path.join(BUILD_DIR, "dex"),
        *class_files,
    ], env=env)

    dex_apk = os.path.join(BUILD_DIR, "unaligned.apk")
    shutil.copyfile(base_apk, dex_apk)
    with zipfile.ZipFile(dex_apk, "a", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(os.path.join(BUILD_DIR, "dex", "classes.dex"), "classes.dex")

    aligned_apk = os.path.join(BUILD_DIR, "aligned.apk")
    run([ZIPALIGN, "-f", "-p", "4", dex_apk, aligned_apk], env=env)

    keystore = os.path.join(ROOT, "earlyguard-release.jks")
    if not os.path.exists(keystore):
        run([
            KEYTOOL, "-genkeypair", "-v",
            "-keystore", keystore,
            "-storepass", "EarlyGuardSign2027",
            "-keypass", "EarlyGuardSign2027",
            "-alias", "earlyguard",
            "-keyalg", "RSA", "-keysize", "2048", "-validity", "3650",
            "-dname", "CN=EarlyGuard Mobile, OU=Engineering, O=EarlyGuard, L=Fort Portal, ST=Western, C=UG",
        ], env=env)

    final_apk = os.path.join(RELEASES_DIR, "EarlyGuard-v1.0.0-android.apk")
    run([
        APKSIGNER, "sign",
        "--ks", keystore,
        "--ks-key-alias", "earlyguard",
        "--ks-pass", "pass:EarlyGuardSign2027",
        "--key-pass", "pass:EarlyGuardSign2027",
        "--out", final_apk,
        aligned_apk,
    ], env=env)

    run([APKSIGNER, "verify", "--verbose", final_apk], env=env)
    print(f"\nSUCCESS! Signed v1.2.0 Android APK built at:\n  {final_apk} ({os.path.getsize(final_apk)} bytes)")
    return final_apk


if __name__ == "__main__":
    build_apk()
