"""Try to leave the box, before nosy_neighbor.py starts. ./nosy-neighbor runs this inside the same sandbox.

It tries to connect to an address that is reserved for examples, and to make a file.
macOS must refuse both with "operation not permitted". Any other result counts as a failure:
"no route" or "too slow" would only mean that the network is bad, not that it is closed.
Then it asks macOS if this box refuses to open apps and to write settings. It only asks, so that
nothing opens and no setting changes on a Mac where the answer is "allowed".
"""
import ctypes
import errno
import os
import socket
import sys


def refused(attempt):
    try:
        attempt()
    except OSError as error:
        return error.errno == errno.EPERM
    return False


def connect():
    with socket.socket() as s:
        s.settimeout(2)
        s.connect(("192.0.2.1", 9))


def write():
    path = "/private/tmp/nosy-neighbor-test-%d" % os.getpid()
    os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    os.remove(path)


def closed(operation):
    """1 means refused, 0 means allowed, -1 means that macOS does not know the name."""
    return ctypes.CDLL("/usr/lib/system/libsystem_sandbox.dylib").sandbox_check(os.getpid(), operation, 0) == 1


if __name__ == "__main__":
    sys.exit(0 if refused(connect) and refused(write) and closed(b"lsopen") and closed(b"user-preference-write") else 3)
