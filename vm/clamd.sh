bash /src/files/scripts/install-antivirus.sh 2>&1 | tail -15
rpm -qa --qf '%{NAME} %{VERSION} %{SIZE}\n' 'clam*'; command -v clamd clamdscan; rpm -ql clamd | grep -v doc
systemctl list-unit-files 'clam*'; ls /etc/clamd.d
useradd -m ana; cp -r /src/files/system/usr/lib/medleyos /usr/lib/; mkdir -p /usr/share/medleyos; cp /src/files/system/usr/bin/medleyos-antivirus /usr/bin/; cp /src/files/system/usr/share/medleyos/antivirus-menu.desktop /usr/share/medleyos/
cat > /tmp/u.sh <<'U'
export PYTHONUNBUFFERED=1; cd
medleyos-antivirus update >/dev/null; echo code $?
mkdir -p Downloads Documents
printf '%s%s' 'X5O!P%@AP[4\PZX54(P^)7CC)7}$EICAR' '-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*' > Downloads/eicar.com
echo hi > Documents/one.txt
M() { python3 - "$@" <<'P'
import sys, resource, subprocess, time
t=time.time(); subprocess.run(sys.argv[1:], stdout=subprocess.DEVNULL)
print("TIME %.2f s, MAX %d MB:" % (time.time()-t, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024), *sys.argv[1:4])
P
}
cp -r /usr/lib64 Documents/lib64; du -sh Documents; find Documents -type f | wc -l
sed -i 's/"enabled": false/"enabled": true/' .local/share/medleyos/antivirus/state.json
echo "== clamd"
medleyos-antivirus engine clamd >/dev/null; sed -i 's/"engine": "clamscan"/"engine": "clamd"/' .local/share/medleyos/antivirus/state.json; grep -E 'enab|engi' .local/share/medleyos/antivirus/state.json
s=$(date +%s.%N); medleyos-antivirus clamd > clamd.log 2>&1 &
for i in $(seq 100); do medleyos-antivirus status --machine | grep -q ready=yes && break; sleep .3; done; cat clamd.log; echo "LOADED in $(python3 -c "import time;print(round(time.time()-$s,1))") s"
P=$(pgrep -x clamd); mem() { echo "$1 $(grep -E 'VmRSS|VmHWM|RssAnon' /proc/$P/status | tr -s '\n\t ' ' ') cpu $(awk '{print $14+$15}' /proc/$P/stat)"; }
mem idle; for i in 1 2; do M medleyos-antivirus scan $HOME/Documents/one.txt; done
M clamdscan --config-file=$HOME/.local/share/medleyos/antivirus/clamd.conf Documents/one.txt
M medleyos-antivirus scan-home; medleyos-antivirus status; mem after
kill -USR2 $P; sleep 25; mem reloaded; sleep 20; mem quiet; medleyos-antivirus status --machine | grep ready; cat clamd.log | grep -v "OK$" | tail -30
U
chmod 755 /tmp/u.sh; su - ana -c "bash /tmp/u.sh"
