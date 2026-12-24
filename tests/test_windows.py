import unittest

from helpers import BIN, load

windows = load(BIN / "medleyos-windows")

DUAL_BOOT = """BootCurrent: 0001
Timeout: 1 seconds
BootOrder: 0001,0000,0002
Boot0000* Windows Boot Manager\tHD(1,GPT,4c1e,0x800,0x32000)/\\EFI\\MICROSOFT\\BOOT\\BOOTMGFW.EFI57494e444f5753
Boot0001* Fedora\tHD(1,GPT,9a2b,0x800,0x12c000)/\\EFI\\fedora\\shimx64.efi
Boot0002* UEFI: USB, Partition 1\tPciRoot(0x0)/Pci(0x14,0x0)/USB(3,0)
"""

LINUX_ONLY = """BootCurrent: 0003
BootOrder: 0003,0004
Boot0003* Fedora\tHD(1,GPT,9a2b,0x800,0x12c000)/\\EFI\\fedora\\shimx64.efi
Boot0004* ubuntu\tHD(1,GPT,77aa,0x800,0x12c000)/\\EFI\\ubuntu\\shimx64.efi
"""


class ParseTest(unittest.TestCase):
    def test_finds_windows(self):
        self.assertEqual(windows.parse(DUAL_BOOT), ("0000", None))

    def test_no_windows(self):
        self.assertEqual(windows.parse(LINUX_ONLY), (None, None))

    def test_no_uefi_or_no_efibootmgr(self):
        self.assertEqual(windows.parse(""), (None, None))
        self.assertEqual(windows.parse("EFI variables are not supported on this system.\n"),
                         (None, None))

    def test_old_efibootmgr_prints_only_names(self):
        output = "BootOrder: 0001,000A\nBoot0001* debian\nBoot000A* Windows Boot Manager\n"
        self.assertEqual(windows.parse(output), ("000A", None))

    def test_reads_boot_next(self):
        self.assertEqual(windows.parse("BootNext: 0000\n" + DUAL_BOOT), ("0000", "0000"))

    def test_several_entries_the_first_active_one_in_the_order_wins(self):
        output = ("BootOrder: 0002,0005,0004\n"
                  "Boot0002  Windows Boot Manager\tHD(1)\n"
                  "Boot0004* Windows Boot Manager\tHD(2)\n"
                  "Boot0005* Windows Boot Manager\tHD(3)\n")
        self.assertEqual(windows.parse(output)[0], "0005")

    def test_similar_names_are_not_windows(self):
        output = ("Boot0001* Windows Boot Manager Backup\tHD(1)\n"
                  "Boot0002* My Windows Boot Manager\tHD(1)\n")
        self.assertEqual(windows.parse(output)[0], None)


if __name__ == "__main__":
    unittest.main()
