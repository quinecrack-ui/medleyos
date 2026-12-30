set -x
D=/mnt; [ "$(df --output=avail /mnt | tail -1)" -gt 40000000 ] || D=/root
podman build --timestamp $(date -d 2026-12-27 +%s) -q -t localhost/t:1 --build-arg BASE="$1" vm
podman inspect localhost/t:1 --format '{{index .Labels "org.opencontainers.image.revision"}} {{index .Labels "org.opencontainers.image.version"}}'
truncate -s 60G $D/disk.raw
podman run --rm --privileged --pid=host --security-opt label=disable -v /dev:/dev -v /var/lib/containers:/var/lib/containers -v $D:/out localhost/t:1 \
  bootc install to-disk --via-loopback --generic-image --skip-fetch-check --filesystem btrfs --target-imgref ghcr.io/quinecrack-ui/medleyos:latest --karg console=ttyS0 /out/disk.raw 2>&1 | tail -5
cp /usr/share/OVMF/OVMF_VARS_4M.fd /tmp/vars.fd
qemu-system-x86_64 -enable-kvm -cpu host -machine q35 -smp 4 -m 10240 -display none -vga virtio -serial file:/tmp/serial -monitor none \
  -qmp unix:/tmp/qmp,server=on,wait=off -device virtio-serial -chardev socket,id=a,path=/tmp/agent,server=on,wait=off -device virtserialport,chardev=a,name=agent \
  -device qemu-xhci -device usb-tablet -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd -drive if=pflash,format=raw,file=/tmp/vars.fd \
  -drive file=$D/disk.raw,format=raw,if=virtio,cache=unsafe -nic user,model=virtio < /dev/null > /tmp/qemu.log 2>&1 &
sleep 3
set +x
timeout 4200 python3 -u vm/test.py; echo "test rc $?"
tail -c 3000 /tmp/serial; cat /tmp/qemu.log; kill %1
