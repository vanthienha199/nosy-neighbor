# Contributing

The most useful things right now:

1. **Try macOS 26 or 27, or an Intel Mac**, and say how many facts it read and which ones say `nothing found`.
2. **Tell us about a prompt.** If macOS asked you something during a run, the fact behind it goes out.
3. **Tell us when a value was wrong.** Say what kind of value it was. Never paste the output of `--show`.
4. **Add a fact.**

## Add a fact

1. One row in `FACTS` in `nosy_neighbor.py`: id, label, source, field, parser, mask and a short note.
2. If the source is new, one line in `COMMANDS`, `FILES`, `FOLDERS` or `CALLS`. A new command also goes on the list in `nosy-neighbor` and into `OPTIONS` in `tests/test_source.py`.
3. A made-up answer in `fixtures/`. Write it by hand. Never copy the output of a real Mac, not even an edited one.
4. The expected value in `tests/test_parsers.py`, and a planted value in `tests/test_masks.py`.
5. Check that macOS asked nobody. Run the new command alone, then look into the privacy log of the last minute:

```bash
/usr/bin/log show --last 1m --info --debug --predicate 'subsystem == "com.apple.TCC"' | grep name-of-the-command
```

No line may name the command. To see that this check works, try it with `system_profiler SPAudioDataType`, which does show up. That is why audio devices are not in the list.

A fact that needs a permission or sudo is not accepted. A command must answer in less than two seconds.

## Rules of the house

- Python 3.9, standard library only. The program stays one file.
- Every value goes through `mask()`. If you are not sure which mask is right, take the one that hides more.
- No network, no writing, no option that changes a setting.
- It says what a program can read. It never says that some app did.
- Plain sentences.

## Work on it

```bash
/usr/bin/python3 -m unittest -v   # all tests, less than 20 seconds
python3 scripts/demo.py           # record the picture and the film again, needs ffmpeg
python3 scripts/art.py            # draw the picture of the shared link again
```
