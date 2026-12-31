set -x
D=/mnt; [ -f $D/disk.raw ] || D=/root
cp /usr/share/OVMF/OVMF_VARS_4M.fd /tmp/vars.fd
qemu-system-x86_64 -enable-kvm -cpu host -machine q35 -smp 4 -m 10240 -display none -vga none -device virtio-vga,xres=1920,yres=1080 -serial file:/tmp/serial -monitor none \
  -qmp unix:/tmp/qmp,server=on,wait=off -device virtio-serial -chardev socket,id=a,path=/tmp/agent,server=on,wait=off -device virtserialport,chardev=a,name=agent \
  -device qemu-xhci -device usb-tablet -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd -drive if=pflash,format=raw,file=/tmp/vars.fd \
  -drive file=$D/disk.raw,format=raw,if=virtio,cache=unsafe,id=hd -nic user,model=virtio < /dev/null > /tmp/qemu.log 2>&1 &
sleep 3
set +x
timeout 1500 python3 -u vm/test.py; echo "test rc $?"
tail -c 3000 /tmp/serial; cat /tmp/qemu.log; kill %1
