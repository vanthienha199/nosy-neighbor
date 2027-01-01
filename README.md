# nosy-neighbor

**See what a program can learn about you and your Mac before macOS asks you anything. On my MacBook: 99 facts in one to two seconds. It masks what names you or this Mac, and it sends nothing.**

[CreepJS](https://github.com/abrahamjuliot/creepjs) shows what a web page can learn about you. This shows what a program on your Mac can learn.

![The demo: a made-up Mac and the first groups of facts, with names and ID numbers masked. It ends with five things a program can read without asking, and 101 facts read](assets/demo.gif)

The picture is the real program with its built-in made-up Mac, recorded by [scripts/demo.py](scripts/demo.py). The pauses are made for reading, and the middle of the list runs by fast.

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

It looks for 101 facts in seven groups, and ends with a short view of five. On my MacBook Pro (M4, macOS 15.5) it found 99 of them in one to two seconds. These examples are from the made-up Mac:

| Group | For example |
|---|---|
| Who you are | full name `M••••••`, Apple account email `m••••••`, the login picture |
| Which Mac this is | serial number `ZX••••••`, hardware UUID `00••••••`, computer name |
| What you are doing | the app in front, 5 open apps, 386 remembered downloads, when the Mac last woke |
| Where you are and how you connect | 23 remembered Wi-Fi names, 1 VPN setup, time zone |
| What you use | 31 apps, 2 of them browsers, 41 Homebrew packages |
| How it is protected | macOS version. If FileVault or the firewall is on shows only as `readable, hidden` |
| The hardware | model, memory, screen, battery cycles |

Names, email addresses and ID numbers are cut to one or two characters. If a value is short, only dots remain. Network addresses are hidden or only counted. Lists become a number.

Not everything is masked. Model, macOS version, memory, screen size and most counts are the real ones. `readable, hidden` means that a program can read the value and this report does not print it. The report does not name sensitive kinds of apps, such as a wallet or a password manager. It says so on every Mac, with or without such an app.

## Why it matters

A program you start that is not in Apple's App Sandbox can read a lot before macOS asks you anything. Many of these facts have ordinary uses, such as licences, support and fraud checks. Together they can also tell one Mac, and its owner, from others. Most of this is ordinary, and a long list here does not mean that something is wrong with your Mac.

In December 2026 many people discussed what a desktop app reads about a computer. The reason was a device check in Claude Desktop. Anthropic calls it [a fraud prevention test](https://support.claude.com/en/articles/19289096-removing-a-fraud-prevention-test-from-claude). Its page lists what the test collected: hashed device identifiers, hardware, system and security settings, network and region settings, and more. Anthropic says it has turned the test off for all users, is deleting what was collected and has removed the code with an app update. This tool does not look for that test, and it does not know what any app has read or sent. It shows what can be read on your own Mac.

## Why should you trust it?

You should not, at first. So check:

1. **Read it.** The program is [one file](nosy_neighbor.py) of about 820 lines. The short way: lines 50 to 180 list every command, file, folder and call it reads from. The two functions right after them, `run()` and `read()`, start the commands and open the files. The [starter](nosy-neighbor) has 72 lines and the [box check](check_box.py) has 42 lines.
2. **It runs in a box.** The starter uses the macOS sandbox. It refuses direct network connections, direct file writes, opening other apps and writing settings. Before anything is read, it checks these four, and it stops if one is open. The box does allow reading in general and talking to system services, because Apple's own commands need that. So it is a second guard, and it is not proven against a program written to get around it. The main check is reading the file. [SECURITY.md](SECURITY.md) says what stays open.
3. **Run the tests.** `/usr/bin/python3 -m unittest -v`. One test gives the program a second made-up person with odd names in every field, and searches all output for pieces of them. Another puts a bad program in the box and tries 21 ways to send, write, start something or look into a closed folder. All 21 work without the box, and none in it.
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
- Since macOS 15, an app that wants to reach other devices on the local network ([Apple TN3179](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy)). Command line tools started from Terminal are allowed without a question

What you allowed for Terminal can also count for programs you start in Terminal.

On macOS 15.5 the 99 facts came without a sign of a prompt in the privacy log. See [Limits](#limits).

## Limits

- It was tested by hand on one Mac: Apple silicon, macOS 15.5. On GitHub's test machines the tests and a masked run also pass on macOS 15 with Intel and on macOS 26. It was not tested on 27, and not on a Mac that a company manages.
- `permission prompts expected: 0` is what the tool is built for. It is not a measurement, because the program cannot see a prompt. The privacy log of macOS was checked for runs from a background job, in the box and without it. No line named this tool or a command it starts. Nobody watched the screen for a dialog during those runs, and a log can miss things. So if you see a prompt, please [report it](https://github.com/vanthienha199/nosy-neighbor/issues).
- An app from the App Store runs in Apple's App Sandbox, which limits files and more. I have not tested which of these facts such an app still gets.
- `nothing found` can mean that there is nothing, or that this Mac answers in a way the tool does not know.
- Masked does not mean that nobody could guess. Many small facts together can point to one Mac. Look at the output before you share it.
- Apple calls `sandbox-exec` deprecated. If the box does not start, nothing is read.
- It does not start inside another sandbox, which some AI coding tools use. Open a normal terminal.
- It does not look into `~/Library/Application Support`. macOS asks no question for most of that folder, and Chrome, Firefox and many other apps keep their data there. So a program can reach more than this list shows. A reader on Reddit pointed this out.
- I have not put a run from Terminal next to a run started outside Terminal. A program started in Terminal can use what you allowed for Terminal, so the two can differ. See [issue 1](https://github.com/vanthienha199/nosy-neighbor/issues/1).
- It does not read the privacy database (`TCC.db`). It shows what a program can reach, never what you already allowed.
- On a work laptop, ask before you run it.

## Questions

**What can I do about it?** I know of no switch that turns these off. Install fewer programs. Take the App Store version where it does the job. Use a second Mac account or a virtual machine for programs you do not trust. A second account keeps your files apart, but the serial number stays the same.

**Is this just system_profiler?** Mostly, yes. Nearly all of it comes from Apple's own commands and from settings files, and `--how` names each one. What this adds is the choice: only what came without a prompt, in one masked view.

**Is there something like it?** Yes, in parts. [SwiftBelt](https://github.com/cedowens/SwiftBelt) lists some of this, and also things this tool leaves alone, such as the clipboard. It is made for security testers. [macverify](https://github.com/ShanedixonGit/macverify) makes a full offline report about your Mac. [osquery](https://github.com/osquery/osquery) answers far more questions, with SQL. This one is small and asks one question. It masks names and ID numbers, so that a picture of it is safer to share.

**Can it tell me if that test ran on my Mac?** No. [umber-finch-check](https://github.com/LayoutXML/Umber-Finch-check) looks for that. I have not tested it.

**Does a list like this help bad apps?** These commands come with every Mac, and other public projects list them too. I think the owner should know them as well.

**Was AI used to build it?** Yes, Claude, made by the company in the news above. One more reason to read the code yourself.

## Its sister

[ten-second-burglar](https://github.com/vanthienha199/ten-second-burglar) counts the keys that lie open on the same Mac for any package you install, and says how to lock each one.

## License

[MIT](LICENSE), Ha Le. Found a hole? See [SECURITY.md](SECURITY.md).
