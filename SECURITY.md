# Security

**Found a hole?** Please use [a private report](https://github.com/vanthienha199/nosy-neighbor/security/advisories/new) and not a public issue. Never send the output of `--show`. This is a small project without a bounty.

These count as holes:

- A value that should be masked, or a piece of it, in any output without `--show`
- A way for a program in the place of `nosy_neighbor.py` to send or to write while it runs under `nosy-neighbor`, also through a system service
- A permission prompt during a run
- A file name or a setting that makes the program do something else than print it

## What the box closes

The rules are in [nosy-neighbor](nosy-neighbor). They start with "allow", because Apple's own commands talk to many system services and stop without them. So this is not a box that denies everything. It closes these things:

- **Direct network connections**, also to your own Mac
- **Direct file writes.** The program and the commands it starts cannot make, change or delete a file. Only `/dev/null` stays open
- **Settings.** The system service that writes settings files refuses a program in the box
- **Other programs.** Only the 23 Apple commands on the list and Apple's developer tools can be started directly, and they start in the same box
- **Opening apps and web addresses.** An app opened that way would run outside the box, so macOS is told to refuse it
- **Orders to other apps** (Apple Events), and the system service that asks for permissions
- **Reading** in Desktop, Documents, Downloads, Pictures, Movies, Music, iCloud Drive, the protected containers of other apps (`~/Library/Containers` and `Group Containers`), Mail, Messages, Safari, cookies, calendars, the Keychain folder, contacts, call history and phone backups

Before `nosy_neighbor.py` starts, [check_box.py](check_box.py) tries to connect to an address reserved for examples and to make a file. macOS must refuse both with "operation not permitted". A slow or missing network does not count as a refusal. For opening apps and writing settings it only asks macOS if the box refuses them, through `sandbox_check`, a system call that Apple does not document. The tests really try both.

The program starts with an almost empty environment (home folder, language and screen settings), so it does not see keys you keep there. It loads no Python packages except the standard library.

## What the box cannot do

- **Reading is open** apart from the folders above. This includes most of `~/Library/Application Support`, where many apps keep data, browsers too. The box would let the program open your shell history or an SSH key. `nosy_neighbor.py` does not: it looks at the size of two such files. A test checks its list of places.
- **Apple's system services answer from outside the box.** A command in the box asks them, and they do the work. A bad program could ask them for things this one does not ask for, and that can include sending or changing something. Two such ways, opening apps and writing settings, are closed. Not every service was tried. The box is not proven against a program written to get around it this way. The main check is reading the file.
- It cannot protect you from a changed copy. If somebody changes `nosy-neighbor` itself, the rules are gone. Read the files, and get them from this repository.
- It cannot stop every signal to a program that already runs on the same Mac, for example through the process list. `nosy_neighbor.py` sends none.
- `nosy_neighbor.py` checks a variable to see that the starter was used. This is a guard against mistakes and not a lock.
- It does not hide the output. If you run this inside an AI agent or a build server, they see the text.
- It trusts macOS and Apple's Python.
