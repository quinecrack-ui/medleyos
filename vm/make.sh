# test files made here: nothing third-party
set -ex
for f in usr/bin/medleyos-android usr/lib/medleyos/launcher/containers.py; do install -D -m "$(stat -c %a files/system/$f)" files/system/$f vm/overlay/$f; done
O=$PWD/vm/t; mkdir -p $O /tmp/m; cd /tmp/m
cat > w.c <<'C'
#include <windows.h>
#include <stdio.h>
int WINAPI WinMain(HINSTANCE a, HINSTANCE b, LPSTR c, int d){ FILE*f=fopen("Z:\\tmp\\x","r"); char p[600]; GetModuleFileNameA(0,p,600); MessageBoxA(0,p,TITLE,0); return 0; }
C
python3 - <<'P'
import struct
bmp=struct.pack("<IiiHHIIiiII",40,48,96,1,32,0,0,0,0,0,0)+b"\x20\xc0\x20\xff"*48*48+b"\0"*8*48
open("i.ico","wb").write(struct.pack("<HHH",0,1,1)+struct.pack("<BBBBHHII",48,48,0,0,1,32,len(bmp),22)+bmp)
P
echo '1 ICON "i.ico"' > r.rc; x86_64-w64-mingw32-windres r.rc r.o
x86_64-w64-mingw32-gcc -mwindows -DTITLE='"PORTABLE"' w.c r.o -s -o $O/portable.exe
x86_64-w64-mingw32-gcc -mwindows -DTITLE='"INSTALLED"' w.c r.o -s -o prog.exe
x86_64-w64-mingw32-gcc -mwindows -DTITLE='"FROMMSI"' w.c r.o -s -o msiprog.exe
cat > a.nsi <<'N'
Name "Ejemplo NSIS"
OutFile "nsis.exe"
InstallDir "$PROGRAMFILES64\EjemploNsis"
Page directory
Page instfiles
AutoCloseWindow true
Section
SetShellVarContext all
SetOutPath $INSTDIR
File prog.exe
WriteUninstaller "$INSTDIR\uninstall.exe"
CreateShortcut "$SMPROGRAMS\Ejemplo NSIS.lnk" "$INSTDIR\prog.exe"
CreateShortcut "$DESKTOP\Ejemplo NSIS.lnk" "$INSTDIR\prog.exe"
CreateShortcut "$SMPROGRAMS\Uninstall Ejemplo.lnk" "$INSTDIR\uninstall.exe"
WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\EjemploNsis" "DisplayName" "Ejemplo NSIS 1.0"
WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\EjemploNsis" "UninstallString" '"$INSTDIR\uninstall.exe"'
SectionEnd
Section "Uninstall"
SetShellVarContext all
Delete "$INSTDIR\prog.exe"
Delete "$INSTDIR\uninstall.exe"
RMDir "$INSTDIR"
Delete "$SMPROGRAMS\Ejemplo NSIS.lnk"
Delete "$DESKTOP\Ejemplo NSIS.lnk"
Delete "$SMPROGRAMS\Uninstall Ejemplo.lnk"
DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\EjemploNsis"
SectionEnd
N
makensis -V1 a.nsi; cp nsis.exe $O/installer.exe
cat > a.wxs <<'W'
<?xml version="1.0"?>
<Wix xmlns="http://schemas.microsoft.com/wix/2006/wi">
 <Product Id="*" Name="Ejemplo MSI" Language="1033" Version="1.0.0" Manufacturer="MedleyOS" UpgradeCode="7d6a5b1c-7a3e-4f57-9d3f-0f5d5a1b2c3d">
  <Package InstallerVersion="200" Compressed="yes" InstallScope="perMachine"/><Media Id="1" Cabinet="a.cab" EmbedCab="yes"/>
  <Directory Id="TARGETDIR" Name="SourceDir">
   <Directory Id="ProgramFilesFolder"><Directory Id="INSTALLDIR" Name="EjemploMsi">
    <Component Id="Main" Guid="*"><File Id="Prog" Source="msiprog.exe" KeyPath="yes">
     <Shortcut Id="S" Directory="ProgramMenuFolder" Name="Ejemplo MSI" Advertise="no" WorkingDirectory="INSTALLDIR"/></File></Component></Directory></Directory>
   <Directory Id="ProgramMenuFolder" Name="Programs"/>
  </Directory><Feature Id="All" Level="1"><ComponentRef Id="Main"/></Feature></Product></Wix>
W
wixl -o $O/package.msi a.wxs
# Linux app: a GTK/none window would need libraries; zenity is a dependency from the distribution
mk() { mkdir -p r/usr/bin r/usr/share/applications r/usr/share/icons/hicolor/scalable/apps
printf '#!/bin/sh\nzenity --info --title="%s" --text="%s $(. /etc/os-release; echo $PRETTY_NAME) $*"\n' "$1" "$1" > r/usr/bin/$2; chmod 755 r/usr/bin/$2
printf '[Desktop Entry]\nType=Application\nName=%s\nExec=%s %%F\nIcon=%s\nMimeType=text/plain;\nCategories=Utility;\n' "$1" $2 $2 > r/usr/share/applications/$2.desktop
echo '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><rect width="64" height="64" fill="purple"/></svg>' > r/usr/share/icons/hicolor/scalable/apps/$2.svg; }
rm -rf r; mk "Ejemplo DEB" ejemplo-deb; mkdir r/DEBIAN; printf 'Package: ejemplo-deb\nVersion: 1\nArchitecture: all\nDepends: zenity\nMaintainer: x <x@example.org>\nDescription: x\n' > r/DEBIAN/control
dpkg-deb --build --root-owner-group r $O/debian.deb
rpmb() { cat > a.spec <<S
Name: $1
Version: 1
Release: 1
Summary: x
License: MIT
BuildArch: noarch
$3
%description
x
%install
mkdir -p %{buildroot}; cp -r /tmp/m/r/* %{buildroot}/
%files
$2
S
rpmbuild -bb --quiet --define "_topdir /tmp/m/rpm" a.spec; }
rm -rf r; mk "Ejemplo RPM" ejemplo-rpm; rpmb ejemplo-rpm "/usr/bin/ejemplo-rpm
/usr/share/applications/ejemplo-rpm.desktop
/usr/share/icons/hicolor/scalable/apps/ejemplo-rpm.svg" "Requires: zenity"; cp rpm/RPMS/noarch/ejemplo-rpm*.rpm $O/fedora.rpm
rm -rf r; mkdir -p r/usr/share/capa; echo x > r/usr/share/capa/a; rpmb capa /usr/share/capa/a "" || true
# rpm-ostree does not read the packages that Ubuntu makes
sudo podman run --rm -v /tmp/m:/tmp/m registry.fedoraproject.org/fedora:45 sh -c 'dnf -yq install rpm-build && cd /tmp/m && rm -rf rpm && rpmbuild -bb --quiet --define "_topdir /tmp/m/rpm" a.spec'; cp rpm/RPMS/noarch/capa*.rpm $O/layer.rpm
cat > ai.c <<'C'
#include <stdlib.h>
int main(){ return system("kdialog --title APPIMAGE --msgbox 'APPIMAGE runs'"); }
C
gcc -static ai.c -o ai; printf 'AI\x02' | dd of=ai bs=1 seek=8 conv=notrunc; cp ai $O/image.AppImage; chmod 644 $O/image.AppImage
# apk
B=$(ls -d /usr/local/lib/android/sdk/build-tools/*| sort -V | tail -1); P=$(ls -d /usr/local/lib/android/sdk/platforms/android-3[3-6] | head -1)/android.jar
mkdir -p a/org/medleyos/ejemplo; cat > a/org/medleyos/ejemplo/Main.java <<'J'
package org.medleyos.ejemplo;
public class Main extends android.app.Activity { public void onCreate(android.os.Bundle b){ super.onCreate(b); android.widget.TextView t=new android.widget.TextView(this); t.setText("ANDROID RUNS"); t.setTextSize(40); setContentView(t);} }
J
cat > AndroidManifest.xml <<'X'
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="org.medleyos.ejemplo" android:versionCode="1" android:versionName="1"><uses-sdk android:minSdkVersion="26" android:targetSdkVersion="33"/><application android:label="Ejemplo APK"><activity android:name=".Main" android:exported="true"><intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter></activity></application></manifest>
X
javac -source 8 -target 8 -cp $P a/org/medleyos/ejemplo/Main.java; $B/d8 --lib $P --output . a/org/medleyos/ejemplo/Main.class
$B/aapt2 link -o u.apk --manifest AndroidManifest.xml -I $P; python3 -c "import zipfile; zipfile.ZipFile('u.apk','a').write('classes.dex')"
$B/zipalign -f 4 u.apk v.apk; keytool -genkeypair -keystore k -storepass 123456 -alias a -dname CN=x -keyalg RSA; $B/apksigner sign --ks k --ks-pass pass:123456 --out $O/android.apk v.apk
cp $O/portable.exe $O/invoice.pdf.exe; echo hola > $O/note.txt; head -c 300 /dev/urandom > $O/broken.deb
ls -l $O
