set -ex
O=$PWD/vm/t; mkdir -p $O vm/overlay /tmp/m; touch vm/overlay/.keep; cd /tmp/m
cat > w.c <<'C'
#include <windows.h>
#include <stdio.h>
#include <string.h>
static char out[2000];
static int wr(const char*p){ FILE*f=fopen(p,"w"); int ok=0; if(f){ ok=fputs("changed",f)>=0; ok=!fclose(f)&&ok; } return ok; }
static int rd(const char*p){ FILE*f=fopen(p,"r"); if(f)fclose(f); return f!=0; }
static void t(const char*n,const char*p,int(*g)(const char*)){ char v[900]; int a=g(p),b=0; if(!strncmp(p,"Z:\\home",7)){ sprintf(v,"Z:\\var%s",p+2); b=g(v); } sprintf(out+strlen(out)," %s=%s",n,a&&b?"both":a?"home":b?"varhome":"no"); }
#define w(n,p) t(n,p,wr)
#define r(n,p) t(n,p,rd)
int WINAPI WinMain(HINSTANCE a, HINSTANCE b, LPSTR c, int d){
 char p[600],q[700]; GetModuleFileNameA(0,p,600); *strrchr(p,'\\')=0; strcpy(out,"RESULT");
 w("writeDocuments","Z:\\home\\t\\Documents\\letter.txt"); r("readDocuments","Z:\\home\\t\\Documents\\letter.txt");
 r("readHome","Z:\\home\\t\\secret.txt"); w("writeHome","Z:\\home\\t\\.bashrc_virus"); w("writeW","W:\\saved.txt"); w("writeC","C:\\saved.txt");
 sprintf(q,"%s\\near.txt",p); r("readNear",q); w("writeNear",q);
 w("writeOther","Z:\\home\\t\\.var\\app\\com.usebottles.bottles\\data\\bottles\\bottles\\MedleyOS-ejemplo-nsis-c1f9b0\\drive_c\\virus"); w("writeWine","Z:\\home\\t\\.var\\app\\com.usebottles.bottles\\data\\bottles\\runners\\virus");
 MessageBoxA(0,p,out,0); return 0; }
C
x86_64-w64-mingw32-gcc -mwindows w.c -s -o $O/probe.exe; cp $O/probe.exe prog.exe
cat > a.nsi <<'N'
Name "Ejemplo NSIS"
OutFile "nsis.exe"
InstallDir "$PROGRAMFILES64\EjemploNsis"
Page instfiles
AutoCloseWindow true
Section
SetShellVarContext all
SetOutPath $INSTDIR
File prog.exe
CreateShortcut "$SMPROGRAMS\Ejemplo NSIS.lnk" "$INSTDIR\prog.exe"
WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\EjemploNsis" "DisplayName" "Ejemplo NSIS 1.0"
WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\EjemploNsis" "UninstallString" '"$INSTDIR\uninstall.exe"'
SectionEnd
N
makensis -V1 a.nsi; cp nsis.exe $O/installer.exe
curl -fsSL -o $O/7z.exe https://www.7-zip.org/a/7z2501-x64.exe || curl -fsSL -o $O/7z.exe https://github.com/ip7z/7zip/releases/download/25.01/7z2501-x64.exe; file $O/7z.exe
curl -fsSL -o $O/putty.msi https://the.earth.li/~sgtatham/putty/latest/w64/putty-64bit-installer.msi || curl -fsSL -o $O/putty.msi https://the.earth.li/~sgtatham/putty/0.83/w64/putty-64bit-0.83-installer.msi
U=$(curl -fsSL https://api.github.com/repos/notepad-plus-plus/notepad-plus-plus/releases/latest | grep -o "https://[^\"]*Installer.x64.exe" | head -1); curl -fsSL -o $O/npp.exe "$U"; file $O/*
