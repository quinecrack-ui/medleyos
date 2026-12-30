set -x
dnf5 -y install --setopt=install_weak_deps=False clamav clamav-freshclam 2>&1 | tail -30
rpm -q --qf '%{NAME} %{VERSION} %{SIZE}\n' clamav clamav-lib clamav-filesystem clamav-freshclam clamav-data libprelude 2>&1
systemctl is-enabled clamav-freshclam.service; ls -la /etc/pki/clamav /etc/clamav /etc/clamav/certs 2>&1 | head
for p in btrfs xdg-open notify-send clamscan freshclam; do command -v $p; done; ls /usr/share/icons/breeze/actions/*/folder-locked* /usr/share/icons/breeze/*/*/security-high* | head -4
useradd -m ana; cp -r /src/files/system/usr/lib/medleyos /usr/lib/; mkdir -p /usr/share/medleyos; cp /src/files/system/usr/bin/medleyos-antivirus /usr/bin/; cp /src/files/system/usr/share/medleyos/antivirus-menu.desktop /usr/share/medleyos/
cat > /tmp/u.sh <<'U'
export PYTHONUNBUFFERED=1; cd
time medleyos-antivirus update; echo code $?; du -sh .local/share/medleyos/antivirus/signatures; ls -la .local/share/medleyos/antivirus/signatures
mkdir -p Downloads Documents
printf '%s%s' 'X5O!P%@AP[4\PZX54(P^)7CC)7}$EICAR' '-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*' > Downloads/eicar.com
(cd Downloads && python3 -c "import zipfile;zipfile.ZipFile('e.zip','w').write('eicar.com')")
S=$HOME/.local/share/medleyos/antivirus/signatures
echo hi > Documents/one.txt
/usr/bin/time -v clamscan --no-summary --database=$S Documents/one.txt 2>&1 | grep -E "OK|Maximum|Elapsed"
time medleyos-antivirus scan $HOME/Downloads; echo code $?; medleyos-antivirus status --machine
cp -r /usr/lib64 Documents/lib64; du -sh Documents; find Documents -type f | wc -l
time medleyos-antivirus scan-home | tail -1; medleyos-antivirus status
I=$(medleyos-antivirus status --machine | grep ^found | head -1 | sed 's/found=//;s/|.*//'); medleyos-antivirus quarantine $I; medleyos-antivirus status; medleyos-antivirus restore $I; medleyos-antivirus update; echo again $?
U
dnf5 -y install time >/dev/null 2>&1; chmod 755 /tmp/u.sh; su - ana -c "bash /tmp/u.sh"
