"""Each parser on the made-up Mac, and on texts it does not expect."""
import os
import sys
import unittest

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import nosy_neighbor as nn  # noqa: E402

FACT = {f[0]: f for facts in nn.FACTS.values() for f in facts}
WANT = {
    "full_name": "Mia Example", "apple_email": "mia@example.com", "apple_name": "Mia Example", "photo": 40000, "git_name": "Mia Example", "git_email": "mia@work.example",
    "user_name": "mia", "account_id": "AAAA0000-1111-2222-3333-444400000001", "admin": True, "people": ["mia", "sam"], "account_made": 1709300000.123456,
    "password_set": 1709300000.654321, "failed_logins": 0, "shell": "zsh",
    "serial": "ZX00EXAMPLE", "hw_uuid": "00000000-AAAA-BBBB-CCCC-000000000001", "computer_name": "Mia\u2019s MacBook Air", "host_name": "Mias-MacBook-Air",
    "udid": "00001111-000011112222EEEE", "board_serial": "ZX0000000EXAMPLE0", "chip_id": "00aa11bb22cc33dd", "ssd_serial": "0ex0000000000001",
    "battery_serial": "F0EXAMPLE00000001", "volume_id": "BBBB0000-1111-2222-3333-444400000002", "model_number": "ZZ000LL/A", "activation_lock": "on",
    "port_addresses": ["02:00:5e:00:00:01", "02:00:5e:00:00:02", "02:00:5e:00:00:03"],
    "front_app": "Example Notes", "open_apps": ["Mail", "Example Notes", "Finder", "Calendar", "Example Chat"], "idle": 12.0, "processes": 412, "downloads": 386,
    "downloads_since": 731000000 + 978307200, "finder_folders": ["Taxes 2025", "Holiday Photos", "Example Project", "Invoices"], "finder_goto": "~/Example Project/plans",
    "sessions": 65, "restarts": 9, "terminals": 2, "booted": 1798299900, "slept": 1798527540, "woke": 1798552740, "crashes": 4, "history_size": 41200, "known_hosts": 2900,
    "setup_year": 1709290000.0,
    "saved_wifi": 23, "time_zone": "Europe/Lisbon", "region": "en_PT", "languages": 3, "keyboards": ["U.S.", "Portuguese"], "vpn_setups": ["Example VPN"], "vpn_on": "yes",
    "tunnels": ["utun1"], "proxy": "off", "local_ip": "192.0.2.14", "neighbours": ["2:0:5e:0:0:21", "2:0:5e:0:0:22", "2:0:5e:0:0:23"], "connections": 17,
    "open_ports": ["5432", "7000", "8080"], "dns": ["192.0.2.1", "192.0.2.2"], "dns_domains": ["corp.example.com"], "hosts": ["build.corp.example.com"], "wifi_on": "on",
    "addresses_now": 2, "disks": 2,
    "apps": 31, "browser": "org.mozilla.firefox", "dock_apps": 6, "traces": 53, "prefs": 211, "ai_tools": ["claude", "ollama"], "brew": 41, "brew_apps": 1, "dev_tools": True,
    "app_kinds": {"password manager": ["1Password"], "chat or meeting app": ["Discord", "Slack"], "browser": ["Firefox", "Google Chrome"], "VPN tool": ["Tailscale"],
                  "developer tool": ["Visual Studio Code"]},
    "installs": 9, "installs_since": 1709373600.0, "receipts": 31, "agents_user": 2, "agents_system": 3, "helpers": 1, "printers": ["Example Office Printer 2nd Floor"],
    "usb": ["Example Hub", "Example Keyboard"], "fonts": 3, "terminal_saved": 2,
    "macos": "99.1", "build": "99A100", "managed": "no", "dep": "no", "filevault": "on", "firewall": "on", "stealth": "off", "firewall_apps": 2, "sip": "on", "gatekeeper": "on",
    "screen_lock": "300 seconds", "extensions": ["com.example.vpn.tunnel"], "auto_updates": "off", "update_check": 1798509600.0, "updates_waiting": ["macOS Example 99.2"],
    "guest": "off", "shared": ["Mia Example\u2019s Public Folder"], "xprotect": "9999",
    "model": "Mac99,1", "chip": "Apple M9", "cores": "10", "gpu": "10", "memory": "24 GB", "disk": "494 GB", "disk_free": 203.0, "disk_model": "EXAMPLE SSD 0001",
    "screen": "2560 x 1664", "battery_cycles": 143, "battery_health": "91%", "battery_now": 78, "charger": True, "display_sleep": "10 minutes", "firmware": "11111.1.1",
}


class Same(nn.DemoMac):
    """Every command and file answers with the same bytes."""

    def __init__(self, raw):
        super().__init__()
        self.raw = raw

    def fetch(self, name):
        return self.raw


class Parsers(unittest.TestCase):
    def test_every_fact_on_the_made_up_mac(self):
        mac = nn.DemoMac()
        self.assertEqual(set(WANT), set(FACT))
        for key, want in WANT.items():
            got = FACT[key][4](*[mac.get(n) for n in FACT[key][2].split()])
            self.assertEqual(len(got) if isinstance(want, int) and isinstance(got, list) else got, want, key)

    def test_strange_answers_never_stop_it(self):
        cut = nn.read(os.path.join(ROOT, "fixtures", "profiler.txt"))[:700]
        for raw in (None, b"", b"\xff\xfe\x00", b"Operation not permitted\n", b"{", b"[]", b"{}", cut, b"<plist><dict>", [], {}, 0):
            facts = nn.look(Same(raw))
            self.assertEqual(len(facts), len(FACT))

    def test_a_refusal_is_nothing_found_for_every_state(self):
        """A protection must never look like "off" because a command failed."""
        for raw in (None, b"Error: you must be root\n", b""):
            for fact in nn.look(Same(raw)):
                if FACT[fact["id"]][5] == "STATE":
                    self.assertFalse(fact["found"], fact["id"])

    def test_other_forms(self):
        self.assertEqual(FACT["screen_lock"][4](b"x sysadminctl[1:2] screenLock is off\n"), "off")
        self.assertEqual(FACT["screen_lock"][4](b"x sysadminctl[1:2] screenLock delay is immediate\n"), "immediate")
        self.assertEqual(nn.firewall(b"Firewall is disabled. (State = 0)"), "off")
        self.assertEqual(FACT["gatekeeper"][4](b"assessments disabled\n"), "off")
        self.assertEqual(FACT["usb"][4](b'{"SPUSBDataType": [{"_name": "bus"}]}'), [])
        self.assertEqual(FACT["printers"][4](b'{"SPPrintersDataType": [{"cupsversion": "9", "status": "The printers list is empty."}]}'), [])
        self.assertEqual(FACT["display_sleep"][4](b" displaysleep         0\n"), "never")
        self.assertIsNone(FACT["slept"][4](b"{ sec = 0, usec = 0 }"))
        self.assertEqual(nn.proxy(b"<dictionary> {\n  HTTPSEnable : 1\n}\n"), "on")
        self.assertEqual(nn.git_user("email")(b'[user "x"]\nemail = no@example\n[USER]\n Email = "a@example"\n[core]\nemail = no\n'), "a@example")

    def test_a_missing_setting_is_not_off(self):
        import plistlib
        for key in ("auto_updates", "guest"):
            self.assertIsNone(FACT[key][4](plistlib.dumps({})))
