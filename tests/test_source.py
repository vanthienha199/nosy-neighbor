"""What the program is able to do, read from its own source. A new command, import or option must be added here on purpose."""
import ast
import os
import re
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import nosy_neighbor as nn  # noqa: E402

with open(os.path.join(ROOT, "nosy_neighbor.py"), encoding="utf-8") as f:
    SOURCE = f.read()
with open(os.path.join(ROOT, "nosy-neighbor"), encoding="utf-8") as f:
    STARTER = f.read()
TREE = ast.parse(SOURCE)
ALLOWED = {"argparse", "ctypes", "datetime", "json", "os", "plistlib", "pwd", "re", "sqlite3", "subprocess", "sys", "textwrap", "time"}
GUARDED = ["/Desktop", "/Documents", "/Downloads", "/Pictures", "/Movies", "/Music", "/Containers", "Group Containers", "Mobile Documents", "/Library/Mail", "/Messages",
           "/Safari", "/Cookies", "/Calendars", "/Keychains", "AddressBook", "CallHistoryDB", "MobileSync", "com.apple.TCC", "Knowledge", "sharedfilelist"]
# Every option of every command, written a second time. Some of these commands can also change settings, with other options.
OPTIONS = {
    "system_profiler SPHardwareDataType SPPowerDataType SPNVMeDataType SPUSBDataType SPPrintersDataType -json",
    "dscl . -read /Users/<you> JPEGPhoto", "dscl . -read /Users/<you> GeneratedUID", "dscl . -list /Users UniqueID", "dscl . -readpl /Users/<you> accountPolicyData creationTime",
    "dscl . -readpl /Users/<you> accountPolicyData passwordLastSetTime", "dscl . -readpl /Users/<you> accountPolicyData failedLoginCount",
    "scutil --get ComputerName", "scutil --nc list", "scutil --proxy", "scutil --dns",
    "ioreg -rd1 -c IOPlatformExpertDevice", "ioreg -w0 -p IODeviceTree -rn chosen -d1", "ioreg -r -d1 -k HIDIdleTime -c IOHIDSystem", "ioreg -w0 -rd1 -c AGXAccelerator",
    "ioreg -w0 -rd1 -c IOMobileFramebufferShim", "diskutil info -plist /", "networksetup -listallhardwareports", "networksetup -listpreferredwirelessnetworks <Wi-Fi port>",
    "lsappinfo front", "lsappinfo list", "last", "who", "sysctl -n kern.boottime", "sysctl -n kern.sleeptime",
    "sysctl -n kern.waketime", "sysctl -n hw.model", "sysctl -n machdep.cpu.brand_string", "sysctl -n hw.ncpu", "sysctl -n hw.memsize", "ifconfig -a",
    "ipconfig getifaddr <Wi-Fi port>", "arp -an", "netstat -an -p tcp", "sw_vers", "profiles status -type enrollment", "fdesetup status",
    "socketfilterfw --getglobalstate", "socketfilterfw --getstealthmode", "socketfilterfw --listapps", "csrutil status", "spctl --status", "sysadminctl -screenLock status",
    "systemextensionsctl list", "sharing -l",
}


def calls():
    for node in ast.walk(TREE):
        if isinstance(node, ast.Call):
            yield ast.unparse(node.func) if hasattr(ast, "unparse") else "", node


class Source(unittest.TestCase):
    def test_imports(self):
        found = set()
        for node in ast.walk(TREE):
            if isinstance(node, ast.Import):
                found |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                found.add(node.module.split(".")[0])
        self.assertEqual(found, ALLOWED)

    def test_it_opens_one_file_in_one_place_and_only_for_reading(self):
        opened = [n for name, n in calls() if name == "open"]
        self.assertEqual(len(opened), 1)
        self.assertEqual(opened[0].args[1].value, "rb")

    def test_it_starts_programs_in_one_place(self):
        used = {name for name, _ in calls() if name.startswith("subprocess.")}
        self.assertEqual(used, {"subprocess.run"})
        self.assertEqual(SOURCE.count("subprocess.run("), 1)
        self.assertNotIn("shell=", SOURCE)

    def test_nothing_that_writes_or_runs_text(self):
        bad = re.compile(r"(^|\.)(system|popen|spawn\w*|exec\w*|eval|compile|__import__|import_module|write_text|write_bytes|write|mkdir|makedirs|remove|unlink|rename|replace_file|"
                         r"rmdir|chmod|chown|link|symlink|truncate|kill|putenv|utime|fdopen|dump)$")
        for name, _ in calls():
            if name != "db.execute" and name != "re.compile":
                self.assertIsNone(bad.search(name), name)
        self.assertNotIn("os.open", SOURCE)

    def test_the_only_c_library(self):
        self.assertEqual(re.findall(r'CDLL\(([^)]*)\)', SOURCE), ['"/usr/lib/libproc.dylib"'])
        self.assertEqual(set(re.findall(r"\blib\.(\w+)", SOURCE)), {"proc_listpids"})

    def test_the_database_is_opened_for_reading(self):
        self.assertEqual(SOURCE.count("sqlite3.connect("), 1)
        self.assertIn("?mode=ro&immutable=1", SOURCE)

    def test_no_guarded_place(self):
        places = list(nn.FILES.values()) + [p for f in nn.FOLDERS.values() for p in f] + [h for h, _ in nn.CALLS.values()] + [a for c in nn.COMMANDS.values() for a in c]
        for place in places:
            for guarded in GUARDED:
                self.assertNotIn(guarded.lower(), place.lower())

    def test_the_options_are_the_known_ones(self):
        used = {" ".join([c[0].rsplit("/", 1)[1]] + c[1:]) for c in nn.COMMANDS.values()}
        self.assertEqual(used, OPTIONS)

    def test_the_box_allows_exactly_these_commands(self):
        allowed = set(re.findall(r'\(literal "(/(?:usr|sbin|bin)/[^"]+)"\)', STARTER))
        self.assertEqual(allowed, {c[0] for c in nn.COMMANDS.values()})

    def test_an_error_does_not_print_the_folder(self):
        """A traceback has the path of this file in it, and so perhaps a login name."""
        start = "import sys\nsys.path.insert(0, %r)\nimport nosy_neighbor as nn\n" % ROOT
        for end, code in (("raise KeyboardInterrupt", -2), ("nn.HERE = '/zyqxwolf'\nnn.main(['--demo'])", 1)):
            done = subprocess.run([sys.executable, "-B", "-c", start + end], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
            self.assertEqual(done.returncode, code)
            self.assertIn("Nothing was saved.", done.stderr)
            self.assertEqual(len(done.stderr.strip().splitlines()), 1)
            for word in ("Traceback", ROOT, "zyqxwolf"):
                self.assertNotIn(word, done.stderr)

    def test_the_report_ends_with_a_short_view(self):
        """In a window of 80 x 24 the end of the report still says what this is."""
        done = subprocess.run([os.path.join(ROOT, "nosy-neighbor"), "--demo"], stdout=subprocess.PIPE, universal_newlines=True, env={"HOME": os.path.expanduser("~")})
        if done.returncode == 2:
            self.skipTest("inside a sandbox")
        last = done.stdout.split("\n")[-23:]
        for words in ("NOT TOUCHED", "FIVE THINGS", "serial number ZX", "Demo: a made-up Mac", "%d facts read" % sum(map(len, nn.FACTS.values()))):
            self.assertIn(words, "\n".join(last))
        self.assertLessEqual(max(map(len, done.stdout.split("\n"))), 80)
        for _, parts in nn.FIVE:
            for _, key in parts:
                self.assertIn(key, [f[0] for group in nn.FACTS.values() for f in group])

    def test_neutral_words(self):
        for name in ("nosy_neighbor.py", "nosy-neighbor", "check_box.py", "README.md", "SECURITY.md", "CONTRIBUTING.md", "CHANGELOG.md"):
            with open(os.path.join(ROOT, name), encoding="utf-8") as f:
                words = f.read()
            self.assertIsNone(re.search(r"spyware|trojan|\bcaught\b|\bexposed\b|\bleak|secretly|stolen|victim|anonymous|100%|\u2014|\u2013", words, re.I), name)


class Facts(unittest.TestCase):
    def test_the_table(self):
        facts = [f for group in nn.FACTS.values() for f in group]
        ids = [f[0] for f in facts]
        self.assertEqual(len(ids), len(set(ids)))
        kinds = {"ID", "NAME", "HIDE", "STATE", "COUNT", "YEAR", "AGO", "IDLE", "ROUND", "PART", "PLAIN", "SIZE", "KINDS"}
        known, used = set(nn.COMMANDS) | set(nn.FILES) | set(nn.FOLDERS) | set(nn.CALLS), set()
        self.assertEqual(len(known), sum(map(len, (nn.COMMANDS, nn.FILES, nn.FOLDERS, nn.CALLS))))
        for key, label, source, field, _, rule, note in facts:
            self.assertIn(rule.split()[0], kinds, key)
            self.assertLessEqual(len(label), 24, key)
            self.assertLessEqual(len(note), 30, key)       # fits on a screen of 80 columns
            self.assertTrue(nn.how(source, field), key)
            used |= set(source.split())
        self.assertEqual(used, known)                      # nothing is read that no fact needs

    def test_the_readme_has_the_right_numbers(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            readme = f.read()
        self.assertIn("%d facts" % sum(map(len, nn.FACTS.values())), readme)
        first, last = map(int, re.search(r"lines (\d+) to (\d+)", readme).groups())
        lines = SOURCE.splitlines()
        self.assertTrue(lines[first - 1].startswith("COMMANDS = {"))
        self.assertEqual(lines[last - 1], "}")
        self.assertIn("the only functions that read something", "\n".join(lines[last:last + 3]))
        for name, said in (("nosy_neighbor.py", r"about (\d+) lines"), ("nosy-neighbor", r"\[starter\]\(nosy-neighbor\) has (\d+) lines"), ("check_box.py", r"\[box check\]\(check_box.py\) has (\d+) lines")):
            with open(os.path.join(ROOT, name), encoding="utf-8") as f:
                lines = len(f.read().splitlines())
            self.assertLessEqual(abs(int(re.search(said, readme).group(1)) - lines), 10 if "about" in said else 0, name)
