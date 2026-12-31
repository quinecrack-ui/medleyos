set -x
D=/mnt; [ "$(df --output=avail /mnt | tail -1)" -gt 40000000 ] || D=/root
podman build --timestamp $(date -d 2026-12-27 +%s) -q -t localhost/t:1 --build-arg BASE="$1" vm
podman inspect localhost/t:1 --format '{{index .Labels "org.opencontainers.image.revision"}} {{index .Labels "org.opencontainers.image.version"}}'
truncate -s 60G $D/disk.raw
for try in 1 2; do
  L=$(losetup -P --direct-io=off -f --show $D/disk.raw); date
  timeout 900 podman run --rm --privileged --pid=host --security-opt label=disable -v /dev:/dev -v /var/lib/containers:/var/lib/containers localhost/t:1 \
    bootc install to-disk --wipe --generic-image --skip-fetch-check --filesystem btrfs --target-imgref ghcr.io/quinecrack-ui/medleyos:latest --karg console=ttyS0 $L > /tmp/install.log 2>&1; rc=$?
  tail -5 /tmp/install.log; date; sync; losetup -d $L; [ $rc != 0 ] || break; dmesg | tail -20; df -h / /mnt
done; [ $rc = 0 ] || exit 1
