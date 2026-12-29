"""Nothing planted gets out. A second made-up person has a long, odd value in every field that identifies.
The tests run the whole program on that person and search all output for each value and for short pieces of it."""
import copy
import io
import json
import os
import plistlib
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import nosy_neighbor as nn  # noqa: E402

FACT = {f[0]: f for facts in nn.FACTS.values() for f in facts}
# fact id: planted value. Letters are chosen so that no piece of three is a part of the program's own words.
IDS = {"serial": "QXJ7ZK9WVQ", "hw_uuid": "7QZX-9JKV-XQ7W-ZZQJ", "ssd_serial": "ZQ9JXVK7QQZ", "battery_serial": "JQ7XZVVQ9KZ",
       "volume_id": "VQ9X-7ZJK-QQXV", "model_number": "XZ9QVJ7KQ", "account_id": "KQ7Z-XJ9V-ZQZQ"}
TEXTS = {"full_name": "Zyqxwolf Vrajkquist", "apple_email": "zyqxwolf@vrajkquist.example", "git_name": "Qyzzvark Jhuxpol",
         "git_email": "qyzzvark@jhuxpol.example", "user_name": "zyqxwolf", "computer_name": "Zyqxwolfs Bjyxkbook",
         "front_app": "Wvyxqpad Pjrokz", "finder_goto": "/Qkzyvault/Fjwqx", "local_ip": "203.0.113.77", "region": "qzj_XQ", "browser": "zz.wqyjxfox.kvuzbrowser"}
LISTS = {"people": "zyqxwolf", "open_apps": "Wvyxqpad Pjrokz", "finder_folders": "Yjqkz Dvorwxq", "saved_wifi": "Kxqjwifi Hzvyqnet", "vpn_setups": "Fqxjvpnz Wkzy",
         "dns_domains": "jqxkcorp.vzwqy.example", "hosts": "wzqxjbuild.vkyqz", "disks": "Vyxqzdisk Jwkf", "apps": "Bzxqjapp Kwvyz", "dock_apps": "Ujqxzdock Wvkyq",
         "ai_tools": "qzxjbot", "brew": "xqzjbrewlib", "brew_apps": "xqzjcaskapp", "installs": "Pqxzjinstall Vkwy",
         "agents_user": "zqj.xwvkone.yqzz.plist", "agents_system": "zqj.xwvkall.yqzz.plist", "helpers": "zqj.xwvkhelper.yqzz",
         "printers": "Hqzxjprinter Wvky", "usb": "Tzqxjusb Kwvy", "fonts": "Nzqxjfonq Wvky.ttf", "crashes": "Mqzxjcrash Vwky.ips",
         "keyboards": "Rzqxjkeys Vwky", "shared": "Szqxjshare Vwky", "languages": "qxz-JQ", "port_addresses": "02:00:5e:9d:7c:e3", "neighbours": "2:0:5e:9d:7c:e4",
         "extensions": "zqj.xwvkext.yqzz", "terminals": "zyqxwolf ttyqzxj", "sessions": "zyqxwolf ttyqzxj"}
PLAINLY_STATE = {"activation_lock", "vpn_on", "proxy", "managed", "dep", "filevault", "firewall", "stealth", "sip", "gatekeeper", "screen_lock", "auto_updates", "guest"}


class PlantedMac(nn.DemoMac):
    """The demo Mac with a second person in it."""

    def __init__(self):
        super().__init__()
        d = self.made_up = copy.deepcopy(self.made_up)
        d["account"] = {"name": TEXTS["user_name"], "full": TEXTS["full_name"], "shell": "/bin/zsh"}
        d["zone"] = "/x/zoneinfo/Europe/Qzyxville"
        d["apps"] = [[LISTS["apps"], "zz.qqj.app"], ["Cqzxjbrowser Vwky", "org.mozilla.firefox"]]
        for key in ("disks", "ai_tools", "brew", "brew_apps", "agents_user", "agents_system", "helpers", "fonts", "crashes"):
            d[key] = [LISTS[key]]
        spb = json.loads(nn.read(os.path.join(ROOT, "fixtures", "profiler.txt")))
        spb["SPHardwareDataType"][0].update(serial_number=IDS["serial"], platform_UUID=IDS["hw_uuid"], model_number=IDS["model_number"])
        spb["SPNVMeDataType"][0]["_items"][0]["device_serial"] = IDS["ssd_serial"]
        spb["SPPowerDataType"][0]["sppower_battery_model_info"]["sppower_battery_serial_number"] = IDS["battery_serial"]
        spb["SPPrintersDataType"], spb["SPUSBDataType"] = [{"_name": LISTS["printers"]}], [{"_name": "bus", "_items": [{"_name": LISTS["usb"]}]}]
        tuples = {
            "profiler": json.dumps(spb), "account_id": "GeneratedUID: %s\n" % IDS["account_id"], "people": "%s 501\n" % LISTS["people"],
            "computer_name": TEXTS["computer_name"], "local_ip": TEXTS["local_ip"],
            "git": "[user]\nname = %s\nemail = %s\n" % (TEXTS["git_name"], TEXTS["git_email"]),
            "board": '"mlb-serial-number" = <%s>' % b"QZXJ7VWK9QZ\0\0".hex(), "chip_id": '"unique-chip-id" = <9d7ce39d7ce3a1b9>',
            "ports": "Hardware Port: Wi-Fi\nDevice: en0\nEthernet Address: %s\n" % LISTS["port_addresses"],
            "front": "ASN:0x0-0x1:\n", "open_apps": ' 1) "%s" ASN:0x0-0x1: (in front) \n type="Foreground"\n' % TEXTS["front_app"],
            "logins": LISTS["sessions"] + "\n", "terminals": LISTS["terminals"] + "\n",
            "saved_wifi": "Preferred networks on en0:\n\t%s\n" % LISTS["saved_wifi"], "vpn": 'Available network connection services in the current set (*=enabled):\n* (Connected) 1 VPN "%s" [VPN:x]\n' % LISTS["vpn_setups"],
            "interfaces": "en0: flags=1\n\tether 02:00:5e:9d:7c:e5 \nutun7: flags=1\n\tinet 203.0.113.78 --> x\n",
            "neighbours": "? (203.0.113.79) at %s on en0 ifscope [ethernet]\n" % LISTS["neighbours"],
            "tcp": "tcp4 0 0 203.0.113.77.61873 203.0.113.80.443 ESTABLISHED\ntcp4 0 0 *.61874 *.* LISTEN\n",
            "dns": "search domain[0] : %s\nnameserver[0] : 203.0.113.81\n" % LISTS["dns_domains"], "hosts": "203.0.113.82 %s\n" % LISTS["hosts"],
            "shared": "name:\t\t%s\n" % LISTS["shared"], "extensions": "*\t*\tT\t%s (1/1)\tQjxzname\t[activated enabled]\n" % LISTS["extensions"],
        }
        plists = {
            "apple_account": {"Accounts": [{"AccountID": TEXTS["apple_email"]}]},
            "startup_disk": {"VolumeUUID": IDS["volume_id"], "APFSContainerSize": 494384795648, "APFSContainerFree": 203000000000},
            "finder": {"FXRecentFolders": [{"name": LISTS["finder_folders"]}], "GoToField": TEXTS["finder_goto"]},
            "language": {"AppleLocale": TEXTS["region"], "AppleLanguages": [LISTS["languages"]]},
            "keyboards": {"AppleEnabledInputSources": [{"KeyboardLayout Name": LISTS["keyboards"]}]},
            "handlers": {"LSHandlers": [{"LSHandlerURLScheme": "https", "LSHandlerRoleAll": TEXTS["browser"]}]},
            "dock": {"persistent-apps": [{"tile-data": {"file-label": LISTS["dock_apps"]}}]},
            "installs": [{"displayName": LISTS["installs"], "date": nn.datetime.datetime(2025, 6, 1)}],
            "updates": {"RecommendedUpdates": [{"Display Name": "Qzxjupdate Vwky"}]},
        }
        self.kept.update({k: v.encode() for k, v in tuples.items()})
        self.kept.update({k: plistlib.dumps(v) for k, v in plists.items()})


MORE = ["02:00:5e:9d:7c:e5", "QZXJ7VWK9QZ", "9d7ce39d7ce3a1b9", "Qzyxville", "Cqzxjbrowser Vwky", "Qzxjupdate Vwky", "61873", "61874", "Qjxzname",
        "203.0.113.78", "203.0.113.79", "203.0.113.80", "203.0.113.81", "203.0.113.82", "utun7"]


def output(mac, *flags):
    out = io.StringIO()
    env = {k: v for k, v in os.environ.items() if k != "COLUMNS"}
    with mock.patch.dict(os.environ, dict(env, NOSY_BOX="1"), clear=True), mock.patch.object(nn, "Mac", mac), redirect_stdout(out):
        assert nn.main(list(flags)) == 0
    return out.getvalue()


def pieces(value, n):
    return {value[i:i + n].lower() for i in range(len(value) - n + 1)}


class Planted(unittest.TestCase):
    def test_nothing_planted_gets_out(self):
        clean = output(nn.DemoMac).lower() + output(nn.DemoMac, "--how").lower() + output(nn.DemoMac, "--json").lower()   # words that are the program's own
        for flags in ([], ["--how"], ["--json"], ["--how", "--json"]):
            seen = output(PlantedMac, *flags).lower()
            for value, n in [(v, 3) for v in IDS.values()] + [(v, 4) for v in list(TEXTS.values()) + list(LISTS.values()) + MORE]:
                self.assertNotIn(value.lower(), seen)
                for piece in pieces(value, n):
                    if piece not in clean:
                        self.assertNotIn(piece, seen, "a piece of a planted value, with %s" % flags)

    def test_the_search_would_see_them(self):
        """With --show the planted values are there. So the test above looks at the right thing."""
        seen = " ".join(output(PlantedMac, "--show").split())
        for value in list(IDS.values()) + list(TEXTS.values()) + list(LISTS.values()) + ["QZXJ7VWK9QZ", "9d7ce39d7ce3a1b9", "Europe/Qzyxville"]:
            self.assertIn(value, seen)
        self.assertIn("Real values below", seen)

    def test_every_identifying_fact_is_planted(self):
        """A new fact with a mask that hides something needs a planted value here."""
        elsewhere = {"board_serial", "chip_id", "time_zone", "app_kinds", "updates_waiting"} | PLAINLY_STATE     # planted in MORE, or only on and off
        numbers = {"failed_logins", "processes", "downloads", "connections", "open_ports", "firewall_apps", "tunnels"}
        for key, fact in FACT.items():
            if fact[5].split()[0] in ("ID", "NAME", "HIDE", "STATE", "COUNT", "PART", "KINDS"):
                self.assertTrue(key in IDS or key in TEXTS or key in LISTS or key in elsewhere or key in numbers, key)

    def test_the_demo_is_masked_too(self):
        seen = output(nn.DemoMac)
        for value in ("Mia Example", "mia@example.com", "mia@work.example", "ZX00EXAMPLE", "Cafe Example", "192.0.2.", "corp.example.com", "Lisbon"):
            self.assertNotIn(value, seen)


class Masks(unittest.TestCase):
    LAST = ". Sensitive kinds, like wallets, are named only by --show"

    def m(self, rule, value, now=10 ** 9):
        return nn.mask(rule, value, now)

    def test_rules(self):
        d = nn.DOTS
        for rule, value, want in [
            ("ID", "ZX00EXAMPLE", "ZX" + d), ("ID", "ZX00EXA", d), ("NAME", "mia@example.com", "m" + d), ("NAME", "mia", d), ("NAME", "", d),
            ("HIDE", "x", nn.HIDDEN), ("STATE", "off", nn.HIDDEN), ("COUNT", ["a", "b"], "2"), ("COUNT", [], "0"), ("COUNT", 0, "0"), ("COUNT", 7, "7"),
            ("ROUND 50", 143, "about 150"), ("ROUND 50", 10, "under 50"), ("ROUND 50 GB", 203.4, "about 200 GB"), ("ROUND 10 %", 78, "about 80%"),
            ("PART", "Europe/Lisbon", "Europe"), ("PART", "Lisbon", nn.HIDDEN), ("PLAIN", True, "yes"), ("PLAIN", False, "no"), ("PLAIN", "Mac99,1", "Mac99,1"),
            ("SIZE", 41200, "40 KB"), ("SIZE", 3, "1 KB"), ("SIZE", 0, "0 KB"), ("IDLE", 59.9, "under a minute ago"), ("IDLE", 60, "over a minute ago"),
            ("KINDS", {}, "none of the harmless kinds" + self.LAST), ("KINDS", {"browser": ["A", "B"], "developer tool": ["C"]}, "at least 2 browsers, 1 developer tool" + self.LAST),
        ]:
            self.assertEqual(self.m(rule, value), want, rule)
        for seconds, want in [(60, "under an hour ago"), (3600, "1 hour ago"), (47 * 3600, "47 hours ago"), (48 * 3600, "2 days ago")]:
            self.assertEqual(self.m("AGO", 10 ** 9 - seconds), want)

    def test_a_sensitive_kind_of_app_changes_nothing(self):
        """The masked report is the same with and without a wallet, a password manager and so on."""
        self.assertEqual(set(nn.OPEN_KINDS) - set(nn.KINDS), set())
        for kind in set(nn.KINDS) - set(nn.OPEN_KINDS):
            self.assertEqual(self.m("KINDS", {kind: ["A"]}), self.m("KINDS", {}))
            self.assertEqual(self.m("KINDS", {"browser": ["A"], kind: ["B"]}), self.m("KINDS", {"browser": ["A"]}))

    def test_an_unknown_mask_hides(self):
        self.assertEqual(self.m("SOMETHING", "ZX00EXAMPLE"), nn.HIDDEN)

    def test_the_dots_do_not_tell_the_length(self):
        self.assertEqual(self.m("NAME", "Miaaaaaaaaaaaaaaaaaaaaaaa"), self.m("NAME", "Miaa"))

    def test_a_name_cannot_change_the_terminal(self):
        nasty = "a\033[2Jb\nc\r\u202ed\x07"
        for text in (nn.mask("PLAIN", nasty, 0), nn.mask("NAME", "\033]0;name", 0), nn.real("HIDE", nasty, 0), nn.real("COUNT", [nasty], 0), nn.real("KINDS", {"browser": [nasty]}, 0)):
            self.assertTrue(text.isprintable(), repr(text))

    def test_show_stops_after_twelve_names(self):
        self.assertTrue(nn.real("COUNT", ["n%d" % i for i in range(40)], 0).endswith("n11 and 28 more"))
