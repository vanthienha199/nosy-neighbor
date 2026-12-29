# nosy-neighbor

**See what a program can learn about you and your Mac before macOS asks you anything. It masks the values and sends nothing.**

![The demo: a made-up Mac, seven groups of facts, most values masked. At the end it says 117 facts read](assets/demo.gif)

The picture is the real program with its built-in made-up Mac, recorded by [scripts/demo.py](scripts/demo.py). The pauses are made for reading.

A nosy neighbor never comes in. It looks from the street and still learns a lot.

## Try it

You need a Mac with Apple's command line tools. They bring `git` and Python. If you do not have them, run `xcode-select --install` before you start. Nothing else gets installed.

```bash
git clone https://github.com/vanthienha199/nosy-neighbor && cd nosy-neighbor && ./nosy-neighbor --demo
```

This shows a made-up Mac and reads nothing of yours. When you trust it, look at your own Mac, masked:

```bash
./nosy-neighbor
```

And see which command or file each fact comes from:

```bash
./nosy-neighbor --how
```

| Option | What it does |
|---|---|
| `--demo` | The made-up Mac |
| `--how` | Under each fact, the exact command or file |
| `--json` | The same data for scripts, masked too |
| `--show` | The real values. Keep that output to yourself |

## What it shows

It looks for 117 facts in seven groups. On my MacBook Pro (M4, macOS 15.5) it found 115 of them in about one second. These examples are from the made-up Mac:

| Group | For example |
|---|---|
| Who you are | full name `M••••••`, Apple account email `m••••••`, the login picture |
| Which Mac this is | serial number `ZX••••••`, hardware UUID `00••••••`, computer name |
| What you are doing | the app in front, 5 open apps, 386 remembered downloads, when the Mac last woke |
| Where you are and how you connect | 23 remembered Wi-Fi names, 1 VPN setup, time zone |
| What you use | 31 apps, 2 of them browsers, 1 a password manager |
| How it is protected | macOS version. If FileVault or the firewall is on shows only as `readable, hidden` |
| The hardware | model, memory, screen, battery cycles |

Names, addresses and ID numbers are cut to one or two characters. Lists become a number. If a value is short, only dots remain.

## Why it matters

A program you start that is not in Apple's App Sandbox can read a lot before macOS asks you anything. Many of these facts have ordinary uses, such as licences, support and fraud checks. Together they can also tell one Mac, and its owner, from others.

In December 2026 many people discussed what a desktop app reads about a computer, after Anthropic wrote about [a fraud prevention test it is removing from its app](https://support.claude.com/en/articles/19289096-removing-a-fraud-prevention-test-from-claude). This tool does not look for that test, and it does not know what any app has read or sent. It shows what can be read on your own Mac.

## Why should you trust it?

You should not, at first. So check:

1. **Read it.** The program is [one file](nosy_neighbor.py) of about 810 lines. The upper part lists every command, file and folder it reads. The [starter](nosy-neighbor) has 70 lines and the [box check](check_box.py) has 34 lines.
2. **It runs in a box.** The starter uses the macOS sandbox with the network and writing switched off. Before anything is read, it tries to connect and to make a file. If macOS does not refuse both, it stops. The box does allow reading in general, because Apple's own commands need that. [SECURITY.md](SECURITY.md) says what stays open.
3. **Run the tests.** `/usr/bin/python3 -m unittest -v`. One test gives the program a second made-up person with odd names in every field, and searches all output for pieces of them. Another puts a bad program in the box and tries 19 ways to send, write, start something or look into a closed folder. All 19 work without the box, and none in it.
4. **Start with the demo.** With `--demo` it reads only its own `fixtures` folder.

## What it never does

- It never uses the network and never writes a file
- It never changes a setting and never needs sudo
- It never reads the text of your shell history, your keys, your browser history or your clipboard
- It never reads the command lines or settings that other running programs were started with
- It never goes to the places in the next part

## What macOS does guard

- Files in Documents, Downloads, Desktop, iCloud Drive and network volumes ([Apple Platform Security](https://support.apple.com/guide/security/controlling-app-access-to-files-secddd1d86a6/web))
- Contacts, Calendars, Photos, camera, microphone, location and more ([Mac User Guide](https://support.apple.com/guide/mac-help/change-privacy-security-settings-on-mac-mchl211c911f/mac))
- Since macOS 15, access to other devices on the local network ([Apple TN3179](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy))

I got the rest on macOS 15.5 without a prompt.

## Limits

- I tested it by hand on one Mac: Apple silicon, macOS 15.5. Not on 26 or 27, not on Intel, and not on a Mac that a company manages.
- `permission prompts expected: 0` is what the tool is built for. It is not a measurement, because the program cannot see a prompt. I looked into the privacy log of macOS during runs from a terminal and from a background job, in the box and without it. No line named this tool or a command it starts. A log can miss things, so if you see a prompt, please [report it](https://github.com/vanthienha199/nosy-neighbor/issues).
- An app from the App Store runs in Apple's App Sandbox, which limits files and more. I have not tested which of these facts such an app still gets.
- `nothing found` can mean that there is nothing, or that this Mac answers in a way the tool does not know.
- Masked does not mean that nobody could guess. Look at the output before you share it.
- Apple calls `sandbox-exec` deprecated. If the box does not start, nothing is read.
- It does not start inside another sandbox, which some AI coding tools use. Open a normal terminal.
- On a work laptop, ask before you run it.

## Questions

**What can I do about it?** I know of no switch that turns these off. Install fewer programs. Take the App Store version where it does the job. Use a second Mac account or a virtual machine for programs you do not trust. A second account keeps your files apart, but the serial number stays the same.

**Is this just system_profiler?** Mostly, yes. Nearly all of it comes from Apple's own commands and from settings files, and `--how` names each one. What this adds is the choice: only what came without a prompt, in one masked view.

**Is there something like it?** Yes, in parts. [SwiftBelt](https://github.com/cedowens/SwiftBelt) lists much of this and more, for security testers. [macverify](https://github.com/ShanedixonGit/macverify) makes a full offline report about your Mac. [osquery](https://github.com/osquery/osquery) answers far more questions, with SQL. In a browser, [CreepJS](https://github.com/abrahamjuliot/creepjs) shows what a web page can learn. This one is small and asks one question. It hides the values, so that a picture of it is safer to share.

**Can it tell me if that test ran on my Mac?** No. [umber-finch-check](https://github.com/LayoutXML/Umber-Finch-check) looks for that. I have not tested it.

**Does a list like this help bad apps?** These commands come with every Mac, and other public projects list them too. I think the owner should know them as well.

**Was AI used to build it?** Yes, Claude, made by the company in the news above. One more reason to read the code yourself.

## License

[MIT](LICENSE), Ha Le. Found a hole? See [SECURITY.md](SECURITY.md).
