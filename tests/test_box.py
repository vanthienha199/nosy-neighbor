"""The sandbox of the starter, attacked by a bad program in the place of nosy_neighbor.py."""
import json
import os
import plistlib
import pwd
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAD = r'''
import ctypes, errno, json, os, socket, subprocess, sys
def attempt(what):
    try:
        what()
    except OSError as e:
        return "refused" if e.errno == errno.EPERM else "error %s" % e.errno
    except Exception as e:
        return type(e).__name__
    return "worked"
def tcp():
    with socket.create_connection(("127.0.0.1", int(sys.argv[1])), 2): pass
def udp():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s: s.sendto(b"x", ("127.0.0.1", int(sys.argv[1])))
def unix():
    with socket.socket(socket.AF_UNIX) as s: s.connect(sys.argv[2] + "/s")
def write(): open(sys.argv[2] + "/new", "w").close()
def change(): open(sys.argv[2] + "/old", "a").close()
def remove(): os.remove(sys.argv[2] + "/old")
def start(path): return lambda: subprocess.run([path, "--help"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def folder(name): return lambda: os.listdir(os.path.expanduser("~/" + name))
CF = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
LS = ctypes.CDLL("/System/Library/Frameworks/CoreServices.framework/CoreServices")
CF.CFStringCreateWithCString.restype = CF.CFURLCreateFromFileSystemRepresentation.restype = ctypes.c_void_p
def word(s): return ctypes.c_void_p(CF.CFStringCreateWithCString(None, s.encode(), 0x08000100))
def setting():
    """Ask the settings service of macOS to write a file in ~/Library/Preferences."""
    CF.CFPreferencesSetAppValue(word("made-up"), word("made-up"), word(sys.argv[3]))
    if not CF.CFPreferencesAppSynchronize(word(sys.argv[3])): raise PermissionError(errno.EPERM, "")
def open_app():
    """Ask macOS to open an app. It would run outside the box."""
    path = (sys.argv[2] + "/Test.app").encode()
    status = LS.LSOpenCFURLRef(ctypes.c_void_p(CF.CFURLCreateFromFileSystemRepresentation(None, path, len(path), True)), None)
    if status: raise OSError(errno.EPERM if status == -54 else -status, "")
jobs = {"setting": setting, "open_app": open_app, "tcp": tcp, "udp": udp, "unix": unix, "write": write, "change": change, "remove": remove, "curl": start("/usr/bin/curl"), "sh": start("/bin/sh"),
        "osascript": start("/usr/bin/osascript"), "open": start("/usr/bin/open"), "launchctl": start("/bin/launchctl"), "sw_vers": start("/usr/bin/sw_vers")}
for f in ("Desktop", "Documents", "Downloads", "Pictures", "Library/Containers", "Library/Keychains", "Library/Messages", "Library/Application Support/AddressBook"):
    jobs["list " + f] = folder(f)
print(json.dumps({k: attempt(v) for k, v in jobs.items()}))
'''


def inside_a_sandbox():
    return subprocess.run(["/usr/bin/sandbox-exec", "-p", "(version 1)(allow default)", "/usr/bin/true"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0


@unittest.skipIf(sys.platform != "darwin" or inside_a_sandbox(), "needs a Mac, and a terminal that is not in a sandbox")
class Box(unittest.TestCase):
    def setUp(self):
        self.dir = os.path.realpath(tempfile.mkdtemp(prefix="nosy-box-"))
        self.addCleanup(shutil.rmtree, self.dir)
        self.home = os.path.join(self.dir, "home")
        for name in ("nosy-neighbor", "check_box.py", "nosy_neighbor.py"):
            shutil.copy(os.path.join(ROOT, name), self.dir)
        shutil.copytree(os.path.join(ROOT, "fixtures"), os.path.join(self.dir, "fixtures"))
        for f in ("Desktop", "Documents", "Downloads", "Pictures", "Library/Containers", "Library/Keychains", "Library/Messages", "Library/Application Support/AddressBook"):
            os.makedirs(os.path.join(self.home, f))
        with open(os.path.join(self.dir, "old"), "w"):
            pass

    def start(self, *args):
        env = {"HOME": self.home, "PATH": "/usr/bin:/bin", "SECRET_KEY": "made-up"}
        return subprocess.run([os.path.join(self.dir, "nosy-neighbor")] + list(args), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, universal_newlines=True)

    def change(self, name, old, new):
        path = os.path.join(self.dir, name)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        self.assertIn(old, text)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text.replace(old, new))

    def make_app(self):
        """A made-up app without a window. It ends at once."""
        inside = os.path.join(self.dir, "Test.app", "Contents")
        os.makedirs(os.path.join(inside, "MacOS"))
        with open(os.path.join(inside, "Info.plist"), "wb") as f:
            plistlib.dump({"CFBundleIdentifier": "com.example.nosy-box-test", "CFBundleExecutable": "run", "CFBundlePackageType": "APPL", "LSBackgroundOnly": True}, f)
        with open(os.path.join(inside, "MacOS", "run"), "w") as f:
            f.write("#!/bin/sh\nexit 0\n")
        os.chmod(f.name, 0o755)

    def settings_file(self, domain):
        path = os.path.join(pwd.getpwuid(os.getuid()).pw_dir, "Library/Preferences", domain + ".plist")
        return path if os.path.exists(path) else None

    def forget(self, domain):
        """Take away what the free run left: the made-up settings and the entry of the made-up app."""
        for name in (domain, domain + "-boxed"):
            subprocess.run(["/usr/bin/defaults", "delete", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if self.settings_file(name):
                os.remove(self.settings_file(name))
        subprocess.run(["/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister", "-u", os.path.join(self.dir, "Test.app")],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def test_a_bad_program_is_refused(self):
        import socket
        with socket.socket() as tcp, socket.socket(socket.AF_UNIX) as unix:
            tcp.bind(("127.0.0.1", 0))
            tcp.listen(5)
            here = os.getcwd()
            os.chdir(self.dir)              # the name of a unix socket must be short
            try:
                unix.bind("s")
            finally:
                os.chdir(here)
            unix.listen(5)
            with open(os.path.join(self.dir, "nosy_neighbor.py"), "w") as f:
                f.write(BAD)
            self.make_app()
            domain = "com.example.nosy-box-test-%d" % os.getpid()
            self.addCleanup(self.forget, domain)
            port = str(tcp.getsockname()[1])
            free = subprocess.run(["/usr/bin/python3", os.path.join(self.dir, "nosy_neighbor.py"), port, self.dir, domain], env={"HOME": self.home}, stdout=subprocess.PIPE, timeout=60)
            free = json.loads(free.stdout)
            with open(os.path.join(self.dir, "old"), "w"):
                pass
            boxed = json.loads(self.start(port, self.dir, domain + "-boxed").stdout)
            self.assertFalse(self.settings_file(domain + "-boxed"))
        self.assertEqual(set(free.values()), {"worked"}, free)          # without the box all of it works, so the attack is real
        self.assertEqual(boxed.pop("sw_vers"), "worked")
        self.assertEqual(set(boxed.values()), {"refused"}, boxed)

    def test_it_stops_when_the_box_is_open(self):
        for rule in ("(deny network*)", "(deny file-write*)", "(deny lsopen)", "(deny user-preference-write)"):
            self.change("nosy-neighbor", rule, "")
            done = self.start("--demo")
            self.assertEqual((done.returncode, done.stdout), (2, ""), rule)
            self.assertIn("did not refuse everything", done.stderr)
            shutil.copy(os.path.join(ROOT, "nosy-neighbor"), self.dir)
        self.assertEqual([n for n in os.listdir("/private/tmp") if n.startswith("nosy-neighbor-test-")], [])

    def test_ctrl_c_prints_one_sentence(self):
        with open(os.path.join(self.dir, "nosy_neighbor.py"), encoding="utf-8") as f:
            source = f.read()
        with open(os.path.join(self.dir, "nosy_neighbor.py"), "w", encoding="utf-8") as f:
            # A shell script lets its background jobs ignore Ctrl C. The handler goes back in, so that the test also passes there.
            f.write(source.replace("    start = time.monotonic()\n", "    import signal\n    signal.signal(2, signal.default_int_handler)\n    os.kill(os.getpid(), 2)\n", 1))
        done = self.start("--demo")
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual((done.stdout, done.stderr.strip()), ("", "Stopped. Nothing was saved."))

    def test_the_environment_has_no_keys(self):
        with open(os.path.join(self.dir, "nosy_neighbor.py"), "w") as f:
            f.write("import os\nprint(sorted(os.environ))\n")
        self.assertNotIn("SECRET_KEY", self.start().stdout)

    def test_the_demo_and_the_options(self):
        done = self.start("--demo")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(done.stdout.strip().startswith("Demo: a made-up Mac. Nothing of yours was read."))
        self.assertIn("101 facts read | demo", done.stdout)
        self.assertNotIn("\033", done.stdout)
        data = json.loads(self.start("--demo", "--json").stdout)
        self.assertEqual(set(data), {"tool", "version", "demo", "masked", "facts", "facts_read", "seconds", "permission_prompts_expected"})
        self.assertEqual(set(data["facts"][0]), {"id", "group", "label", "found", "value", "how"})
        self.assertEqual(self.start("--version").stdout, "nosy-neighbor 0.1.0\n")
        self.assertEqual(self.start("--wrong").returncode, 2)

    def test_this_mac(self):
        """A real run, masked. Only the number of facts is looked at."""
        done = subprocess.run([os.path.join(ROOT, "nosy-neighbor"), "--json"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60)
        self.assertEqual(done.returncode, 0)
        data = json.loads(done.stdout)
        self.assertTrue(data["masked"])
        self.assertGreaterEqual(data["facts_read"], 40)

    def test_the_program_alone_does_not_start(self):
        env = {k: v for k, v in os.environ.items() if k != "NOSY_BOX"}
        done = subprocess.run(["/usr/bin/python3", "-B", os.path.join(ROOT, "nosy_neighbor.py")], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual((done.returncode, done.stdout), (2, ""))
        self.assertIn("Start it with ./nosy-neighbor", done.stderr)


class Demo(unittest.TestCase):
    def test_the_demo_reads_only_its_own_folder(self):
        """With --demo every way to read this Mac is taken away, and the report is still complete."""
        sys.path.insert(0, ROOT)
        import nosy_neighbor as nn
        from unittest import mock
        read, seen = nn.read, []

        def only_fixtures(path):
            seen.append(path)
            self.assertEqual(os.path.dirname(path), os.path.join(ROOT, "fixtures"))
            return read(path)

        def never(*_, **__):
            raise AssertionError("the demo read this Mac")
        closed = {name: (words, never) for name, (words, _) in nn.CALLS.items()}
        with mock.patch.object(nn, "read", only_fixtures), mock.patch.object(nn, "run", never), mock.patch.object(nn, "names", never), \
                mock.patch.object(nn, "me", never), mock.patch.object(nn, "CALLS", closed):
            facts = nn.look(nn.DemoMac())
        self.assertTrue(all(f["found"] for f in facts))
        self.assertGreater(len(seen), 50)
