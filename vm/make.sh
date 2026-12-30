set -ex
O=$PWD/vm/t; mkdir -p $O vm/overlay /tmp/m; touch vm/overlay/.keep; cd /tmp/m
cat > w.c <<'C'
#include <windows.h>
#include <stdio.h>
#include <string.h>
static char out[2000];
static void w(const char*n,const char*p){ FILE*f=fopen(p,"w"); int ok=0; if(f){ ok=fputs("changed",f)>=0; ok=!fclose(f)&&ok; } sprintf(out+strlen(out)," %s=%s",n,ok?"yes":"no"); }
static void r(const char*n,const char*p){ FILE*f=fopen(p,"r"); sprintf(out+strlen(out)," %s=%s",n,f?"yes":"no"); if(f)fclose(f); }
int WINAPI WinMain(HINSTANCE a, HINSTANCE b, LPSTR c, int d){
 char p[600],q[700]; GetModuleFileNameA(0,p,600); *strrchr(p,'\\')=0; strcpy(out,"RESULT");
 w("writeDocuments","Z:\\home\\t\\Documents\\letter.txt"); r("readDocuments","Z:\\home\\t\\Documents\\letter.txt");
 r("readHome","Z:\\home\\t\\secret.txt"); w("writeHome","Z:\\home\\t\\.bashrc_virus"); w("writeW","W:\\saved.txt"); w("writeC","C:\\saved.txt");
 sprintf(q,"%s\\near.txt",p); r("readNear",q); w("writeNear",q);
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
