"""What medleyos-open uses. See `medleyos-open --help` and docs/decisions.md.

  formats.py     reads files without running them: Windows programs, .lnk, APK
  desktop.py     list of installed apps, menu entries, notifications, progress
  windows.py     .exe and .msi, in a Bottles bottle, or in WinBoat
  android.py     .apk, in Waydroid
  containers.py  .deb and .rpm, in a Distrobox container
  others.py      AppImage, Flatpak, and .rpm installed on the system
"""
