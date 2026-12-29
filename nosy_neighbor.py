#!/usr/bin/env python3
"""nosy-neighbor: what a program you start can learn about you and your Mac without a permission prompt.

What this file does
  1. It reads facts from Apple's own commands, from settings files, and from a few calls in Python.
     COMMANDS, FILES, FOLDERS and CALLS below are the whole list. Nothing else is read.
  2. It masks every value in one place, the function mask(). --show prints the real values.
  3. It prints a report.

What it does not do
  It does not use the network and does not write a file. It changes no setting and needs no sudo.
  It stays away from the places that macOS guards with a question. It shows what CAN be read.
  It does not know what any app HAS read.

Start it with ./nosy-neighbor. That starter runs this file inside the macOS sandbox.
"""
import argparse
import ctypes
import datetime
import json
import os
import plistlib
import pwd
import re
import sqlite3
import subprocess
import sys
import textwrap
import time

VERSION = "0.1.0"
HERE = os.path.dirname(os.path.abspath(__file__))
DOTS = "\u2022" * 6
HIDDEN = "readable, hidden"
PREFS = "~/Library/Preferences/"

# ---------------------------------------------------------------- 1. where the facts come from
# <you> becomes your login name and <Wi-Fi port> becomes for example en0, right before the start.

COMMANDS = {
    "profiler": ["/usr/sbin/system_profiler", "SPHardwareDataType", "SPPowerDataType", "SPNVMeDataType", "SPUSBDataType", "SPPrintersDataType", "-json"],
    "photo": ["/usr/bin/dscl", ".", "-read", "/Users/<you>", "JPEGPhoto"],
    "account_id": ["/usr/bin/dscl", ".", "-read", "/Users/<you>", "GeneratedUID"],
    "people": ["/usr/bin/dscl", ".", "-list", "/Users", "UniqueID"],
    "account_made": ["/usr/bin/dscl", ".", "-readpl", "/Users/<you>", "accountPolicyData", "creationTime"],
    "password_set": ["/usr/bin/dscl", ".", "-readpl", "/Users/<you>", "accountPolicyData", "passwordLastSetTime"],
    "failed_logins": ["/usr/bin/dscl", ".", "-readpl", "/Users/<you>", "accountPolicyData", "failedLoginCount"],
    "computer_name": ["/usr/sbin/scutil", "--get", "ComputerName"],
    "host_name": ["/usr/sbin/scutil", "--get", "LocalHostName"],
    "board": ["/usr/sbin/ioreg", "-rd1", "-c", "IOPlatformExpertDevice"],
    "chip_id": ["/usr/sbin/ioreg", "-w0", "-p", "IODeviceTree", "-rn", "chosen", "-d1"],
    "startup_disk": ["/usr/sbin/diskutil", "info", "-plist", "/"],
    "ports": ["/usr/sbin/networksetup", "-listallhardwareports"],
    "front": ["/usr/bin/lsappinfo", "front"],
    "open_apps": ["/usr/bin/lsappinfo", "list"],
    "idle": ["/usr/sbin/ioreg", "-r", "-d1", "-k", "HIDIdleTime", "-c", "IOHIDSystem"],
    "logins": ["/usr/bin/last"],
    "restarts": ["/usr/bin/last", "reboot"],
    "terminals": ["/usr/bin/who"],
    "booted": ["/usr/sbin/sysctl", "-n", "kern.boottime"],
    "slept": ["/usr/sbin/sysctl", "-n", "kern.sleeptime"],
    "woke": ["/usr/sbin/sysctl", "-n", "kern.waketime"],
    "saved_wifi": ["/usr/sbin/networksetup", "-listpreferredwirelessnetworks", "<Wi-Fi port>"],
    "vpn": ["/usr/sbin/scutil", "--nc", "list"],
    "interfaces": ["/sbin/ifconfig", "-a"],
    "proxy": ["/usr/sbin/scutil", "--proxy"],
    "local_ip": ["/usr/sbin/ipconfig", "getifaddr", "<Wi-Fi port>"],
    "neighbours": ["/usr/sbin/arp", "-an"],
    "tcp": ["/usr/sbin/netstat", "-an", "-p", "tcp"],
    "dns": ["/usr/sbin/scutil", "--dns"],
    "wifi_on": ["/usr/sbin/networksetup", "-getairportpower", "<Wi-Fi port>"],
    "receipts": ["/usr/sbin/pkgutil", "--pkgs"],
    "macos": ["/usr/bin/sw_vers"],
    "managed": ["/usr/bin/profiles", "status", "-type", "enrollment"],
    "filevault": ["/usr/bin/fdesetup", "status"],
    "firewall": ["/usr/libexec/ApplicationFirewall/socketfilterfw", "--getglobalstate"],
    "stealth": ["/usr/libexec/ApplicationFirewall/socketfilterfw", "--getstealthmode"],
    "firewall_apps": ["/usr/libexec/ApplicationFirewall/socketfilterfw", "--listapps"],
    "sip": ["/usr/bin/csrutil", "status"],
    "gatekeeper": ["/usr/sbin/spctl", "--status"],
    "screen_lock": ["/usr/sbin/sysadminctl", "-screenLock", "status"],
    "extensions": ["/usr/bin/systemextensionsctl", "list"],
    "shared": ["/usr/sbin/sharing", "-l"],
    "model": ["/usr/sbin/sysctl", "-n", "hw.model"],
    "chip": ["/usr/sbin/sysctl", "-n", "machdep.cpu.brand_string"],
    "cores": ["/usr/sbin/sysctl", "-n", "hw.ncpu"],
    "gpu": ["/usr/sbin/ioreg", "-w0", "-rd1", "-c", "AGXAccelerator"],
    "memory": ["/usr/sbin/sysctl", "-n", "hw.memsize"],
    "screen": ["/usr/sbin/ioreg", "-w0", "-rd1", "-c", "IOMobileFramebufferShim"],
    "display_sleep": ["/usr/bin/pmset", "-g", "custom"],
}
# These may answer "off" with an error code. Their patterns are strict, so an error text never matches.
ANY_EXIT_CODE = ("filevault", "firewall", "stealth", "sip", "gatekeeper")

FILES = {
    "apple_account": PREFS + "MobileMeAccounts.plist",
    "git": "~/.gitconfig",
    "finder": PREFS + "com.apple.finder.plist",
    "language": PREFS + ".GlobalPreferences.plist",
    "keyboards": PREFS + "com.apple.HIToolbox.plist",
    "hosts": "/etc/hosts",
    "handlers": PREFS + "com.apple.LaunchServices/com.apple.launchservices.secure.plist",
    "dock": PREFS + "com.apple.dock.plist",
    "installs": "/Library/Receipts/InstallHistory.plist",
    "updates": "/Library/Preferences/com.apple.SoftwareUpdate.plist",
    "login_window": "/Library/Preferences/com.apple.loginwindow.plist",
    "xprotect": "/Library/Apple/System/Library/CoreServices/XProtect.bundle/Contents/Info.plist",
}
FOLDERS = {  # only the names in these folders are read, never what is in the files
    "crashes": ["~/Library/Logs/DiagnosticReports", "/Library/Logs/DiagnosticReports"],
    "disks": ["/Volumes"],
    "traces": ["~/Library/Application Support"],
    "prefs": ["~/Library/Preferences"],
    "brew": ["/opt/homebrew/Cellar", "/usr/local/Cellar"],
    "brew_apps": ["/opt/homebrew/Caskroom", "/usr/local/Caskroom"],
    "agents_user": ["~/Library/LaunchAgents"],
    "agents_system": ["/Library/LaunchAgents", "/Library/LaunchDaemons"],
    "helpers": ["/Library/PrivilegedHelperTools"],
    "fonts": ["/Library/Fonts", "~/Library/Fonts"],
    "terminal_saved": ["~/.zsh_sessions"],
}
DOWNLOADS_DB = PREFS + "com.apple.LaunchServices.QuarantineEventsV2"
AI_FOLDERS = ("~/.claude", "~/.codex", "~/.cursor", "~/.gemini", "~/.ollama")
DEV_TOOLS = ("/Library/Developer/CommandLineTools", "/Applications/Xcode.app")


def me():
    return pwd.getpwuid(os.getuid())


def count_processes():
    """Ask macOS for the numbers of all running programs, and only count them."""
    lib = ctypes.CDLL("/usr/lib/libproc.dylib")
    room = (ctypes.c_int * 65536)()
    size = lib.proc_listpids(1, 0, room, ctypes.sizeof(room))
    return sum(1 for pid in room[:size // 4] if pid) if size > 0 else None


def downloads():
    """[how many records, the oldest one in seconds since 2001]. mode=ro and immutable: the file is not changed."""
    db = sqlite3.connect("file:%s?mode=ro&immutable=1" % os.path.expanduser(DOWNLOADS_DB), uri=True)
    try:
        return list(db.execute("select count(*), min(LSQuarantineTimeStamp) from LSQuarantineEvent").fetchone())
    finally:
        db.close()


def file_size(path):
    path = os.path.expanduser(path)
    return os.stat(path).st_size if os.access(path, os.R_OK) else None


def installed_apps():
    """[[name, bundle id]] of the apps directly in the two Applications folders."""
    out = []
    for folder in ("/Applications", "~/Applications"):
        for name in names([folder]) or []:
            if name.endswith(".app"):
                try:
                    info = plistlib.loads(read("%s/%s/Contents/Info.plist" % (folder, name)))
                    out.append([name[:-4], str(info.get("CFBundleIdentifier", ""))])
                except Exception:
                    out.append([name[:-4], ""])
    return out


CALLS = {  # name: (what --how prints, the call)
    "account": ("Python: pwd.getpwuid(os.getuid())", lambda: {"name": me().pw_name, "full": me().pw_gecos, "shell": me().pw_shell}),
    "groups": ("Python: os.getgrouplist()", lambda: list(os.getgrouplist(me().pw_name, me().pw_gid))),
    "processes": ("proc_listpids in /usr/lib/libproc.dylib", count_processes),
    "downloads": (DOWNLOADS_DB, downloads),
    "history": ("size of ~/.zsh_history", lambda: file_size("~/.zsh_history")),
    "known_hosts": ("size of ~/.ssh/known_hosts", lambda: file_size("~/.ssh/known_hosts")),
    "setup": ("date of /private/var/db/.AppleSetupDone", lambda: os.stat("/private/var/db/.AppleSetupDone").st_birthtime),
    "zone": ("where /etc/localtime points", lambda: os.readlink("/etc/localtime")),
    "apps": ("names in /Applications and ~/Applications, and each Contents/Info.plist", installed_apps),
    "ai_tools": ("which of these exist: " + " ".join(AI_FOLDERS), lambda: [p[3:] for p in AI_FOLDERS if os.path.isdir(os.path.expanduser(p))]),
    "dev_tools": ("if one of these exists: " + " ".join(DEV_TOOLS), lambda: any(os.path.isdir(p) for p in DEV_TOOLS)),
}

# ---------------------------------------------------------------- 2. the only functions that read something


def run(argv, any_code=False):
    """Start one of Apple's commands: full path, no shell, no input, five seconds at most."""
    done = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5)
    if done.returncode and not any_code:
        return None
    return done.stdout or done.stderr or None      # sysadminctl answers on the error channel


def read(path):
    with open(os.path.expanduser(path), "rb") as f:
        return f.read()


def names(folders):
    """The names in one or two folders, without hidden files. None if no folder could be listed."""
    found = None
    for folder in folders:
        try:
            found = (found or []) + sorted(n for n in os.listdir(os.path.expanduser(folder)) if not n.startswith("."))
        except OSError:
            pass
    return found


class Mac:
    """This Mac. Each source is read once and kept for the facts that share it."""
    demo = False

    def __init__(self):
        self.kept, self.now = {}, time.time()

    def get(self, name):
        if name not in self.kept:
            try:
                self.kept[name] = self.fetch(name)
            except Exception:       # refused, missing, too slow: "nothing found". The error text can hold a name, so it is dropped
                self.kept[name] = None
        return self.kept[name]

    def fetch(self, name):
        if name in CALLS:
            return CALLS[name][1]()
        if name in FILES:
            return read(FILES[name])
        if name in FOLDERS:
            return names(FOLDERS[name])
        argv = COMMANDS[name]
        if "<Wi-Fi port>" in argv:
            port = wifi_port(text(self.get("ports")))
            argv = [port if a == "<Wi-Fi port>" else a for a in argv]
        return run([a.replace("<you>", me().pw_name) for a in argv], name in ANY_EXIT_CODE)


class DemoMac(Mac):
    """The made-up Mac in fixtures/. It reads that folder and nothing else."""
    demo = True

    def __init__(self):
        self.kept = {}
        self.made_up = json.loads(read(os.path.join(HERE, "fixtures", "direct.json")))
        self.now = self.made_up["now"]

    def fetch(self, name):
        if name in CALLS or name in FOLDERS:
            return self.made_up[name]
        return read(os.path.join(HERE, "fixtures", name + ".txt"))


def how(source, field):
    """The sentence for --how. It is made from the same tables that are used for reading."""
    parts = []
    for name in source.split():
        if name in CALLS:
            parts.append(CALLS[name][0])
        elif name in FILES:
            parts.append(FILES[name])
        elif name in FOLDERS:
            parts.append("names in " + " and ".join(FOLDERS[name]))
        else:
            parts.append(" ".join(COMMANDS[name]))
    return " and ".join(parts) + (": " + field if field else "")


# ---------------------------------------------------------------- 3. parsers: from raw text to one value
# None means "nothing found". An empty list means "really read, and there are none".


def text(raw):
    return raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw


def whole(raw):
    return text(raw).strip() or None


def match(pattern, turn=str):
    """The first thing the pattern finds."""
    def parser(raw):
        hit = re.search(pattern, text(raw), re.M)
        return turn(hit.group(1).strip()) if hit else None
    return parser


def every(pattern, different=False):
    """All things the pattern finds."""
    def parser(raw):
        hits = re.findall(pattern, text(raw), re.M)
        return sorted(set(hits)) if different else hits
    return parser


def on_off(word):
    return {"enabled": "on", "disabled": "off", "yes": "yes", "no": "no", "on": "on", "off": "off"}.get(word.lower())


def dig(thing, key):
    """The first value with this key, at any depth."""
    if isinstance(thing, dict):
        if key in thing:
            return thing[key]
        thing = list(thing.values())
    if isinstance(thing, list):
        for part in thing:
            found = dig(part, key)
            if found is not None:
                return found
    return None


def profiler(key, turn=lambda v: v):
    def parser(raw):
        value = dig(json.loads(raw), key)
        return None if value is None else turn(value)
    return parser


def setting(key, turn=lambda v: v):
    """One key at the top of a settings file. A missing key is "nothing found", not "off"."""
    def parser(raw):
        value = plistlib.loads(raw).get(key)
        return None if value is None else turn(value)
    return parser


def apple_account(key):
    return setting("Accounts", lambda accounts: accounts[0].get(key) if accounts else None)


def git_user(key):
    """name or email from the [user] part of ~/.gitconfig."""
    def parser(raw):
        part, value = "", None
        for line in text(raw).splitlines():
            line = line.strip()
            if line.startswith("["):
                part = line.lower()
            elif part == "[user]" and re.match(key + r"\s*=", line, re.I):
                value = line.split("=", 1)[1].strip().strip('"') or None
        return value
    return parser


def photo_size(raw):
    hit = re.match(r"(?:dsAttrTypeStandard:)?JPEGPhoto:\s([0-9a-f\s]+)$", text(raw))
    return len(re.sub(r"\s", "", hit.group(1))) // 2 if hit else None


def people(raw):
    rows = [line.split() for line in text(raw).splitlines()]
    return [r[0] for r in rows if len(r) == 2 and r[1].isdigit() and int(r[1]) > 500 and not r[0].startswith("_")]


def board_serial(raw):
    """ioreg prints the letters as hex numbers with zeros at the end."""
    hit = re.search(r'"mlb-serial-number" = <([0-9a-f]+)>', text(raw))
    return bytes.fromhex(hit.group(1)).strip(b"\0").decode("ascii") or None if hit else None


def app_entries(raw):
    """[(name, number, kind)] from lsappinfo."""
    out = []
    for entry in re.split(r"^\s*\d+\) ", text(raw), flags=re.M)[1:]:
        head, kind = re.match(r'"(.*)" (ASN:\S+?):?\s*(?:\([a-z ]+\)\s*)?$', entry.split("\n")[0]), re.search(r'type="(\w+)"', entry)
        if head:
            out.append((head.group(1), head.group(2), kind.group(1) if kind else ""))
    return out


def open_apps(raw):
    return [name for name, _, kind in app_entries(raw) if kind == "Foreground"]


def front_app(front, listing):
    number = text(front).strip().rstrip(":")
    return next((name for name, asn, _ in app_entries(listing) if asn == number), None)


def login_lines(raw):
    lines = [line.strip() for line in text(raw).splitlines() if line.strip()]
    return [n for n in lines if not re.match(r"(wtmp|reboot|shutdown)\b", n)]


def wifi_port(ports):
    return re.search(r"^Hardware Port: Wi-Fi\nDevice: (\w+)$", ports, re.M).group(1)


def tunnels(raw):
    blocks = re.split(r"^(?=\w+: flags)", text(raw), flags=re.M)
    return [b.split(":")[0] for b in blocks if b.startswith("utun") and re.search(r"^\s+inet ", b, re.M)]


def neighbours(raw):
    """Different addresses, without this Mac itself and without the group addresses every Mac has."""
    rows = [line for line in text(raw).splitlines() if "permanent" not in line]
    found = {m.group(1) for m in (re.search(r" at ([0-9a-f]{1,2}(?::[0-9a-f]{1,2}){5}) ", r) for r in rows) if m}
    return sorted(a for a in found if not int(a.split(":")[0], 16) & 1)


def connections(raw):
    rows = [line.split() for line in text(raw).splitlines() if "ESTABLISHED" in line]
    return sum(1 for r in rows if not r[4].startswith(("127.", "::1.")))


def listening(raw):
    rows = [line.split() for line in text(raw).splitlines() if "LISTEN" in line]
    return [str(n) for n in sorted({int(r[3].rsplit(".", 1)[1]) for r in rows})]


def hosts(raw):
    rows = [line.split("#")[0].split() for line in text(raw).splitlines()]
    return [" ".join(r[1:]) for r in rows if len(r) > 1 and not set(r[1:]) <= {"localhost", "broadcasthost"}]


def vpn_on(raw):
    if not text(raw).startswith("Available network connection services"):
        return None                 # an answer this program does not know is not a "no"
    return "yes" if re.search(r"^\* \(Connected\)", text(raw), re.M) else "no"


def proxy(raw):
    if not text(raw).startswith("<dictionary>"):
        return None
    return "on" if re.search(r"^\s*(HTTPEnable|HTTPSEnable|SOCKSEnable|ProxyAutoConfigEnable) : 1$", text(raw), re.M) else "off"


def zone(raw):
    return raw.split("zoneinfo/", 1)[1]


def browser(raw):
    for one in plistlib.loads(raw).get("LSHandlers", []):
        if one.get("LSHandlerURLScheme") == "https":
            return one.get("LSHandlerRoleAll")
    return None


def app_kinds(raw):
    found = {}
    for name, bundle in raw:
        for kind, ids in KINDS.items():
            if bundle.lower() in ids.lower().split():
                found.setdefault(kind, []).append(name)
    return found


def usb(raw):
    def inside(items):
        return [n for i in items for n in [str(i.get("_name", "device"))] + inside(i.get("_items", []))]
    return [n for port in json.loads(raw)["SPUSBDataType"] for n in inside(port.get("_items", []))]


def screen(raw):
    wide, high = (re.findall(r'"Display%s" = ([1-9]\d*)' % side, text(raw)) for side in ("Width", "Height"))
    return "%s x %s" % (wide[0], high[0]) if wide and high else None


def firewall(raw):
    hit = re.search(r"State = ([012])", text(raw))
    return ("off", "on", "on, blocks everything")[int(hit.group(1))] if hit else None


def utc(date):
    return date.replace(tzinfo=datetime.timezone.utc).timestamp()


def oldest_install(raw):
    return min(utc(one["date"]) for one in plistlib.loads(raw))


def ending(*ends):
    return lambda found: [n for n in found if n.endswith(ends)]


def same(value):
    return value


# Bundle ids from the public Homebrew cask data, read on Dec 29 2026.
KINDS = {
    "browser": "com.google.Chrome org.mozilla.firefox com.microsoft.edgemac com.brave.Browser company.thebrowser.Browser "
               "com.operasoftware.Opera com.vivaldi.Vivaldi com.duckduckgo.macos.browser",
    "password manager": "com.1password.1password com.bitwarden.desktop org.keepassxc.keepassxc com.nordsec.nordpass",
    "VPN tool": "ch.protonvpn.mac com.nordvpn.macos net.mullvad.vpn com.express.vpn io.tailscale.ipn.macsys net.tunnelblick.tunnelblick "
                "com.surfshark.vpnclient.macos",
    "chat or meeting app": "com.tinyspeck.slackmacgap us.zoom.xos com.microsoft.teams2 com.hnc.Discord ru.keepcoder.Telegram "
                           "net.whatsapp.WhatsApp org.whispersystems.signal-desktop",
    "AI app": "com.anthropic.claudefordesktop com.electron.ollama ai.elementlabs.lmstudio",
    "developer tool": "com.microsoft.VSCode com.docker.docker com.googlecode.iterm2 com.sublimetext.4 com.github.GitHubClient com.postmanlabs.mac",
    "remote control tool": "com.teamviewer.TeamViewer com.philandro.anydesk com.carriez.rustdesk",
    "crypto wallet": "com.ledger.live",
    "file sync app": "com.getdropbox.dropbox com.google.drivefs com.microsoft.OneDrive",
    "security tool": "com.malwarebytes.mbam at.obdev.littlesnitch com.objective-see.lulu",
}

# ---------------------------------------------------------------- 4. the facts
# (id, label, source, field in that source, parser, mask, note). A mask is explained in mask() below.

FACTS = {
    "WHO YOU ARE": [
        ("full_name", "Full name", "account", "pw_gecos", lambda a: a["full"], "NAME", "typed when this login was made"),
        ("apple_email", "Apple account email", "apple_account", "AccountID", apple_account("AccountID"), "NAME", "often used everywhere else too"),
        ("apple_name", "Apple account name", "apple_account", "DisplayName", apple_account("DisplayName"), "NAME", ""),
        ("photo", "Login picture", "photo", "", photo_size, "SIZE", "the picture itself is readable"),
        ("git_name", "Name in Git", "git", "[user] name", git_user("name"), "NAME", ""),
        ("git_email", "Email in Git", "git", "[user] email", git_user("email"), "NAME", "often a work address"),
        ("user_name", "Login name", "account", "pw_name", lambda a: a["name"], "NAME", ""),
        ("account_id", "Account ID", "account_id", "", match(r"^GeneratedUID: (\S+)$"), "ID", ""),
        ("admin", "Administrator", "groups", "group 80", lambda g: 80 in g, "PLAIN", ""),
        ("people", "People with an account", "people", "numbers above 500", people, "COUNT", "who else uses this Mac"),
        ("account_made", "Account made", "account_made", "", match(r"^creationTime: ([\d.]+)$", float), "YEAR", ""),
        ("password_set", "Password last changed", "password_set", "", match(r"^passwordLastSetTime: ([\d.]+)$", float), "YEAR", "how old the Mac password is"),
        ("failed_logins", "Wrong passwords counted", "failed_logins", "", match(r"^failedLoginCount: (\d+)$", int), "COUNT", ""),
        ("shell", "Shell", "account", "pw_shell", lambda a: a["shell"].rsplit("/", 1)[-1], "PLAIN", ""),
    ],
    "WHICH MAC THIS IS": [
        ("serial", "Serial number", "profiler", "serial_number", profiler("serial_number"), "ID", "Apple knows this Mac by it"),
        ("hw_uuid", "Hardware UUID", "profiler", "platform_UUID", profiler("platform_UUID"), "ID", "stays when an app is deleted"),
        ("computer_name", "Computer name", "computer_name", "", whole, "NAME", "often holds a first name"),
        ("host_name", "Name on the network", "host_name", "", whole, "NAME", ""),
        ("udid", "Provisioning UDID", "profiler", "provisioning_UDID", profiler("provisioning_UDID"), "ID", ""),
        ("board_serial", "Logic board serial", "board", "mlb-serial-number", board_serial, "ID", ""),
        ("chip_id", "Chip ID", "chip_id", "unique-chip-id", match(r'"unique-chip-id" = <([0-9a-f]+)>'), "ID", ""),
        ("ssd_serial", "Disk serial number", "profiler", "device_serial", profiler("device_serial", str.strip), "ID", ""),
        ("battery_serial", "Battery serial number", "profiler", "sppower_battery_serial_number", profiler("sppower_battery_serial_number"), "ID", ""),
        ("volume_id", "Startup volume ID", "startup_disk", "VolumeUUID", setting("VolumeUUID"), "ID", ""),
        ("port_addresses", "Hardware addresses", "ports", "Ethernet Address", every(r"^Ethernet Address: ([0-9a-f:]{17})$"), "COUNT", "of Wi-Fi and other ports"),
        ("model_number", "Model number as sold", "profiler", "model_number", profiler("model_number"), "ID", ""),
        ("activation_lock", "Activation Lock", "profiler", "activation_lock_status",
         profiler("activation_lock_status", lambda v: on_off(v.replace("activation_lock_", ""))), "STATE", ""),
    ],
    "WHAT YOU ARE DOING": [
        ("front_app", "App in front", "front open_apps", "", front_app, "NAME", "what you look at right now"),
        ("open_apps", "Open apps", "open_apps", 'type="Foreground"', open_apps, "COUNT", "each with its start time"),
        ("idle", "Keyboard or mouse used", "idle", "HIDIdleTime", match(r'"HIDIdleTime" = (\d+)', lambda n: int(n) / 1e9), "IDLE", "if somebody sits at the Mac"),
        ("processes", "Running programs", "processes", "", same, "COUNT", "their names are readable too"),
        ("downloads", "Downloads remembered", "downloads", "LSQuarantineEvent", lambda d: d[0], "COUNT", "when, and with which app"),
        ("downloads_since", "Oldest download", "downloads", "LSQuarantineTimeStamp", lambda d: d[1] + 978307200 if d[1] else None, "YEAR", ""),
        ("finder_folders", "Folders opened lately", "finder", "FXRecentFolders",
         setting("FXRecentFolders", lambda v: [f.get("name", "folder") for f in v]), "COUNT", "their names are readable"),
        ("finder_goto", 'Last "Go to Folder"', "finder", "GoToField", setting("GoToField"), "HIDE", ""),
        ("sessions", "Login records", "logins", "", login_lines, "COUNT", "days and hours, with terminals"),
        ("restarts", "Restarts on record", "restarts", "", every(r"^(reboot .*\S)\s*$"), "COUNT", ""),
        ("terminals", "Open sessions", "terminals", "", every(r"^(\S.*\S)\s*$"), "COUNT", "the screen and each terminal"),
        ("booted", "Started", "booted", "", match(r"\bsec = ([1-9]\d*)", int), "AGO", ""),
        ("slept", "Last sleep", "slept", "", match(r"\bsec = ([1-9]\d*)", int), "AGO", ""),
        ("woke", "Last wake", "woke", "", match(r"\bsec = ([1-9]\d*)", int), "AGO", ""),
        ("crashes", "Crash and system reports", "crashes", "", ending(".ips", ".diag", ".crash", ".spin", ".hang", ".panic"), "COUNT", "which programs, and when"),
        ("history_size", "Shell history", "history", "", same, "SIZE", "text is readable, not opened"),
        ("known_hosts", "Known servers of SSH", "known_hosts", "", same, "SIZE", "text is readable, not opened"),
        ("setup_year", "Mac set up", "setup", "", same, "YEAR", ""),
    ],
    "WHERE YOU ARE AND HOW YOU CONNECT": [
        ("saved_wifi", "Wi-Fi names remembered", "saved_wifi", "", lambda r: [n.strip() for n in text(r).splitlines()[1:] if n.strip()], "COUNT", "hotels, offices, homes"),
        ("time_zone", "Time zone", "zone", "", zone, "PART", "the full name has a city"),
        ("region", "Region setting", "language", "AppleLocale", setting("AppleLocale"), "HIDE", ""),
        ("languages", "Languages", "language", "AppleLanguages", setting("AppleLanguages"), "COUNT", "that you read, in order"),
        ("keyboards", "Keyboard layouts", "keyboards", "AppleEnabledInputSources", setting("AppleEnabledInputSources",
         lambda v: [k["KeyboardLayout Name"] for k in v if "KeyboardLayout Name" in k]), "COUNT", "languages you type"),
        ("vpn_setups", "VPN setups", "vpn", "", every(r'^\*.*"(.*)"'), "COUNT", "the VPN's name is readable"),
        ("vpn_on", "VPN connected", "vpn", "(Connected)", vpn_on, "STATE", ""),
        ("tunnels", "Tunnels with an address", "interfaces", "utun with inet", tunnels, "COUNT", "a hint that a VPN is on"),
        ("proxy", "Web proxy", "proxy", "", proxy, "STATE", ""),
        ("local_ip", "Address on this network", "local_ip", "", whole, "HIDE", "not your public address"),
        ("neighbours", "Devices seen around you", "neighbours", "", neighbours, "COUNT", "on the same network"),
        ("connections", "Open connections", "tcp", "ESTABLISHED", connections, "COUNT", "with the servers' addresses"),
        ("open_ports", "Ports that wait", "tcp", "LISTEN", listening, "COUNT", "for connections"),
        ("dns", "Name servers", "dns", "nameserver", every(r"nameserver\[\d+\] : (\S+)", True), "COUNT", ""),
        ("dns_domains", "Search domains", "dns", "search domain", every(r"search domain\[\d+\] : (\S+)", True), "COUNT", "can name an employer"),
        ("hosts", "Lines you added to hosts", "hosts", "", hosts, "COUNT", ""),
        ("wifi_on", "Wi-Fi", "wifi_on", "", match(r"^Wi-Fi Power \(\w+\): (On|Off)$", str.lower), "PLAIN", ""),
        ("addresses_now", "Addresses in use now", "interfaces", "ether", every(r"^\s+ether ([0-9a-f:]{17})", True), "COUNT", ""),
        ("disks", "Mounted disks", "disks", "", same, "COUNT", "names only, not opened"),
    ],
    "WHAT YOU USE": [
        ("apps", "Apps installed", "apps", "", lambda a: [name for name, _ in a], "COUNT", "in the two app folders"),
        ("app_kinds", "Among them", "apps", "CFBundleIdentifier, matched to the list KINDS in this file", app_kinds, "KINDS", ""),
        ("browser", "Default browser", "handlers", "https", browser, "NAME", ""),
        ("dock_apps", "Apps kept in the Dock", "dock", "persistent-apps",
         setting("persistent-apps", lambda v: [a.get("tile-data", {}).get("file-label", "app") for a in v]), "COUNT", "your daily tools"),
        ("traces", "App folders", "traces", "", same, "COUNT", "removed apps can still show"),
        ("prefs", "Settings files", "prefs", "", len, "COUNT", ""),
        ("ai_tools", "AI tools used", "ai_tools", "", same, "COUNT", ""),
        ("brew", "Homebrew packages", "brew", "", same, "COUNT", "can tell your trade"),
        ("brew_apps", "Homebrew apps", "brew_apps", "", same, "COUNT", ""),
        ("dev_tools", "Developer tools", "dev_tools", "", same, "PLAIN", ""),
        ("installs", "Installs and updates", "installs", "displayName", lambda r: [i.get("displayName", "item") for i in plistlib.loads(r)], "COUNT", "each with name and date"),
        ("installs_since", "Oldest install", "installs", "date", oldest_install, "YEAR", ""),
        ("receipts", "Installer receipts", "receipts", "", every(r"^(\S+)$"), "COUNT", ""),
        ("agents_user", "Your background programs", "agents_user", "*.plist", ending(".plist"), "COUNT", ""),
        ("agents_system", "The same, for everyone", "agents_system", "*.plist", ending(".plist"), "COUNT", "security, VPN, remote tools"),
        ("helpers", "Helpers with more rights", "helpers", "", same, "COUNT", ""),
        ("printers", "Printers", "profiler", "SPPrintersDataType",
         lambda r: [p["_name"] for p in json.loads(r)["SPPrintersDataType"] if "_name" in p], "COUNT", "a name can tell the office"),
        ("usb", "USB devices", "profiler", "SPUSBDataType", usb, "COUNT", ""),
        ("fonts", "Font files", "fonts", "", same, "COUNT", "help to tell Macs apart"),
        ("terminal_saved", "Saved Terminal sessions", "terminal_saved", "*.session", ending(".session"), "COUNT", ""),
    ],
    "HOW IT IS PROTECTED": [
        ("macos", "macOS version", "macos", "ProductVersion", match(r"^ProductVersion:\s*(\S+)$"), "PLAIN", "which fixes may be missing"),
        ("build", "Build", "macos", "BuildVersion", match(r"^BuildVersion:\s*(\S+)$"), "PLAIN", ""),
        ("managed", "Managed by work, school", "managed", "MDM enrollment", match(r"^MDM enrollment: (Yes|No)\b", on_off), "STATE", ""),
        ("dep", "Enrolled when bought", "managed", "Enrolled via DEP", match(r"^Enrolled via DEP: (Yes|No)\b", on_off), "STATE", "by an organization"),
        ("filevault", "FileVault", "filevault", "", match(r"^FileVault is (On|Off)\b", on_off), "STATE", "if the disk is encrypted"),
        ("firewall", "Firewall", "firewall", "", firewall, "STATE", ""),
        ("stealth", "Firewall stealth mode", "stealth", "", match(r"stealth mode is (on|off)\b"), "STATE", ""),
        ("firewall_apps", "Apps with firewall rules", "firewall_apps", "", match(r"^Total number of apps = (\d+)", int), "COUNT", ""),
        ("sip", "System protection (SIP)", "sip", "", match(r"^System Integrity Protection status: (enabled|disabled)\b", on_off), "STATE", ""),
        ("gatekeeper", "Gatekeeper", "gatekeeper", "", match(r"^assessments (enabled|disabled)$", on_off), "STATE", "if macOS checks new apps"),
        ("screen_lock", "Password after sleep", "screen_lock", "", match(r"screenLock (?:delay )?is (\w+(?: seconds)?)"), "STATE", "how long an open Mac is open"),
        ("extensions", "System extensions", "extensions", "activated enabled",
         every(r"^.*?([\w.-]+) \([^()]*\).*\[activated enabled\]"), "COUNT", "network filters, security, VPN"),
        ("auto_updates", "Automatic macOS updates", "updates", "AutomaticallyInstallMacOSUpdates",
         setting("AutomaticallyInstallMacOSUpdates", lambda v: "on" if v else "off"), "STATE", ""),
        ("update_check", "Last update check", "updates", "LastSuccessfulDate", setting("LastSuccessfulDate", utc), "AGO", ""),
        ("updates_waiting", "Updates waiting", "updates", "RecommendedUpdates",
         setting("RecommendedUpdates", lambda v: [u.get("Display Name", "update") for u in v]), "HIDE", ""),
        ("guest", "Guest account", "login_window", "GuestEnabled", setting("GuestEnabled", lambda v: "on" if v else "off"), "STATE", ""),
        ("shared", "Folders set to be shared", "shared", "name", every(r"^name:\s*(.*\S)"), "COUNT", ""),
        ("xprotect", "Apple's malware list", "xprotect", "CFBundleShortVersionString", setting("CFBundleShortVersionString"), "PLAIN", "the copy in this one folder"),
    ],
    "THE HARDWARE": [
        ("model", "Model", "model", "", whole, "PLAIN", ""),
        ("chip", "Chip", "chip", "", whole, "PLAIN", ""),
        ("cores", "Processor cores", "cores", "", whole, "PLAIN", ""),
        ("gpu", "Graphics cores", "gpu", "gpu-core-count", match(r'"gpu-core-count" = (\d+)'), "PLAIN", ""),
        ("memory", "Memory", "memory", "", lambda r: "%d GB" % (int(r) / 2 ** 30), "PLAIN", ""),
        ("disk", "Disk size", "startup_disk", "APFSContainerSize", setting("APFSContainerSize", lambda n: "%d GB" % (n / 1e9)), "PLAIN", ""),
        ("disk_free", "Free space", "startup_disk", "APFSContainerFree", setting("APFSContainerFree", lambda n: n / 1e9), "ROUND 50 GB", ""),
        ("disk_model", "Disk model", "profiler", "device_model", profiler("device_model", str.strip), "PLAIN", ""),
        ("screen", "Screen", "screen", "DisplayWidth and DisplayHeight", screen, "PLAIN", ""),
        ("battery_cycles", "Battery cycles", "profiler", "sppower_battery_cycle_count", profiler("sppower_battery_cycle_count"), "ROUND 50", "how much this Mac was used"),
        ("battery_health", "Battery capacity left", "profiler", "sppower_battery_health_maximum_capacity", profiler("sppower_battery_health_maximum_capacity"), "PLAIN", ""),
        ("battery_now", "Battery charge now", "profiler", "sppower_battery_state_of_charge", profiler("sppower_battery_state_of_charge"), "ROUND 10 %", ""),
        ("charger", "Charger plugged in", "profiler", "sppower_battery_charger_connected", profiler("sppower_battery_charger_connected", lambda v: v == "TRUE"), "PLAIN", ""),
        ("display_sleep", "Screen turns off after", "display_sleep", "displaysleep", match(r"^\s*displaysleep\s+(\d+)", lambda n: "never" if n == "0" else n + " minutes"), "PLAIN", ""),
        ("firmware", "Firmware", "profiler", "boot_rom_version", profiler("boot_rom_version"), "PLAIN", ""),
    ],
}

# ---------------------------------------------------------------- 5. masks


def clean(value):
    """One line, without control characters: a file name can hold codes that change a terminal."""
    return " ".join("".join(c if c.isprintable() else " " for c in str(value)).split())


def ago(seconds):
    hours = int(seconds // 3600)
    n, unit = (hours, "hour") if hours < 48 else (hours // 24, "day")
    return "%d %s%s ago" % (n, unit, "" if n == 1 else "s") if hours >= 1 else "under an hour ago"


def some(items):
    return ", ".join(clean(i) for i in items[:12]) + (" and %d more" % (len(items) - 12) if len(items) > 12 else "") if items else "0"


def mask(rule, value, now):
    """Every masked value on the screen and in --json is made here. The dots are always six, so they do not tell a length."""
    kind, *more = rule.split()
    if kind == "ID":                     # first two characters
        return clean(value)[:2] + DOTS if len(clean(value)) >= 8 else DOTS
    if kind == "NAME":                   # first character
        return clean(value)[:1] + DOTS if len(clean(value)) >= 4 else DOTS
    if kind == "COUNT":                  # how many, not which
        return str(value if isinstance(value, int) else len(value))
    if kind == "KINDS":                  # how many of each kind
        return "at least " + ", ".join("%d %s%s" % (len(v), k, "" if len(v) == 1 else "s") for k, v in value.items()) if value else "0 of the known kinds"
    if kind == "SIZE":
        return "%d KB" % max(1, round(value / 1024)) if value else "0 KB"
    if kind == "YEAR":
        return time.strftime("%Y", time.localtime(value))
    if kind == "AGO":
        return ago(now - value)
    if kind == "IDLE":
        return "under a minute ago" if value < 60 else "over a minute ago"
    if kind == "ROUND":                  # nearest step, for example 50 GB
        step, unit = int(more[0]), "".join(more[1:]).replace("GB", " GB")
        near = int(round(float(value) / step)) * step
        return ("about %d%s" % (near, unit)) if near else "under %d%s" % (step, unit)
    if kind == "PART":                   # Europe/Lisbon becomes Europe
        return clean(value).split("/")[0] if "/" in value else HIDDEN
    if kind == "PLAIN":
        return ("yes" if value else "no") if isinstance(value, bool) else clean(value)
    return HIDDEN                        # HIDE and STATE. A mask nobody knows also ends here


def real(rule, value, now):
    """The value for --show. Pictures and history stay a size, because this tool does not print them."""
    kind, *more = rule.split()
    if kind in ("SIZE", "PLAIN") or (kind == "COUNT" and isinstance(value, int)):
        return mask(rule, value, now)
    if kind == "KINDS":
        return ", ".join("%s: %s" % (k, some(v)) for k, v in value.items()) or "0 of the known kinds"
    if kind in ("YEAR", "AGO"):
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(value))
    if kind == "IDLE":
        return "%d seconds ago" % value
    if kind == "ROUND":
        return "%d%s" % (value, "".join(more[1:]).replace("GB", " GB"))
    return some(value) if isinstance(value, list) else clean(value)


# ---------------------------------------------------------------- 6. the report


def look(mac, show=False):
    """Read all facts. Returns [{id, group, label, found, value, how, note}]. Only the finished text leaves this function."""
    out = []
    for group, facts in FACTS.items():
        for key, label, source, field, parser, rule, note in facts:
            value = None
            try:
                raw = [mac.get(name) for name in source.split()]
                got = None if None in raw else parser(*raw)
                if got is not None and got != "":
                    value = (real if show else mask)(rule, got, mac.now)
            except Exception:       # a form this parser does not know: "nothing found"
                pass
            out.append({"id": key, "group": group, "label": label, "found": value is not None, "value": value, "how": how(source, field), "note": note})
    return out


INTRO = """
  nosy-neighbor %s    what a program can read here without asking you
  %s
"""
OUTRO = """
  NOT TOUCHED (macOS asks you first, or needs a setting from you)
    Contacts, Calendars, Reminders, Photos, camera, microphone, location,
    Bluetooth, screen recording, accessibility, local network, Desktop,
    Documents, Downloads, iCloud Drive, network and removable disks,
    data of other apps, Mail, Messages, Safari
  ALSO LEFT ALONE (this tool chose not to read them)
    browser history, clipboard, shell history text, keys, and the command
    lines and settings that other running programs were started with

  Masked is not the same as unknown: many small facts together can still
  point to one Mac."""


def report(facts, seconds, args):
    color = sys.stdout.isatty() and "NO_COLOR" not in os.environ
    wide = int(os.environ.get("COLUMNS", "")) if os.environ.get("COLUMNS", "").isdigit() else 80
    wide = max(60, wide)

    def tone(code, words):
        return "\033[%sm%s\033[0m" % (code, words) if color and words else words

    def block(words, indent):
        return "\n".join(" " * indent + line for line in textwrap.wrap(words, wide - indent - 1))

    lines = []
    if args.demo:
        lines.append("\n  Demo: a made-up Mac. Nothing of yours was read.")
    if args.show:
        lines.append("\n  Real values below. Keep this output to yourself." if not args.demo else "  These are the made-up values without the mask.")
    second = "Values are not masked." if args.show else "Values are masked. --show prints them, --how tells where they come from."
    lines.append((INTRO % (VERSION, second)).rstrip())
    group = None
    for fact in facts:
        if fact["group"] != group:
            group = fact["group"]
            lines.append("\n  " + tone("1", group))
        value, note = fact["value"] if fact["found"] else "nothing found", fact["note"] if fact["found"] else ""
        if len(value) > 20:         # a long value gets its own lines, next to the label
            lines.append("    %-25s" % fact["label"] + block(value, 29).lstrip())
        else:
            room = wide - 50
            note = note if len(note) <= room else note[:room + 1].rsplit(" ", 1)[0]
            lines.append(("    %-25s%-21s" % (fact["label"], value) + tone("2", note)).rstrip())
        if args.how:
            lines.append(tone("2", block(fact["how"], 6)))
    lines.append("\n  " + tone("1", "%d facts read | %s | permission prompts expected: 0" % (sum(f["found"] for f in facts), "demo" if args.demo else "%.1f seconds" % seconds)))
    lines.append("  This program cannot see a prompt itself. If macOS asked you something\n  during this run, please report it as a bug.")
    lines.append(OUTRO + "\n")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="nosy-neighbor", description="Shows what a program can learn about you and your Mac without a permission prompt. "
                                     "It masks the values, sends nothing and writes nothing.")
    parser.add_argument("--demo", action="store_true", help="a made-up Mac, nothing of yours is read")
    parser.add_argument("--show", action="store_true", help="print the real values. Keep that output to yourself")
    parser.add_argument("--how", action="store_true", help="under each fact, the command or file it comes from")
    parser.add_argument("--json", action="store_true", help="the same data for scripts, masked unless --show")
    parser.add_argument("--version", action="version", version="nosy-neighbor " + VERSION)
    args = parser.parse_args(argv)
    if not args.demo and os.environ.get("NOSY_BOX") != "1":
        print("Start it with ./nosy-neighbor, so that it runs without the network.", file=sys.stderr)
        return 2
    start = time.monotonic()
    facts = look(DemoMac() if args.demo else Mac(), args.show)
    seconds = time.monotonic() - start
    if args.json:
        keep = ("id", "group", "label", "found", "value", "how")
        print(json.dumps({"tool": "nosy-neighbor", "version": VERSION, "demo": args.demo, "masked": not args.show, "facts": [{k: f[k] for k in keep} for f in facts],
                          "facts_read": sum(f["found"] for f in facts), "seconds": None if args.demo else round(seconds, 1), "permission_prompts_expected": 0}, indent=2, ensure_ascii=False))
    else:
        print(report(facts, seconds, args))
    return 0


if __name__ == "__main__":
    sys.exit(main())
