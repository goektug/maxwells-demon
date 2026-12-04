#!/usr/bin/env python3
"""mdemon: command-line tool for the Maxwell's Demon box.

  setup    at the in-person meeting: make the pre-shared secret and the authenticated public matrix
  receive  Maxwell's Demon: make a one-time key, wait for the envelope, open it, forget the key
  send     the sender: check the key, seal a message into an envelope
  status   how many conversations a profile has left

Keys and envelopes are ordinary files: move them over any channel (e-mail, chat, USB stick).
A profile is a folder holding psk.bin, journal.txt, public_A.npy and public_A.tag. Never share or commit
psk.bin or journal.txt.
"""
import argparse, os, shutil, sys, time
import numpy as np
import maxwells_demon as md
from securemem import SecureBuffer

PSK, JOURNAL, AFILE, ATAG = "psk.bin", "journal.txt", "public_A.npy", "public_A.tag"

def p(profile, name):
    return os.path.join(profile, name)

def load(profile):
    for f in (PSK, AFILE, ATAG):
        if not os.path.exists(p(profile, f)):
            sys.exit(f"error: {p(profile, f)} is missing. Run 'mdemon.py setup' first and copy the profile.")
    psk = md.PreShared(p(profile, PSK), p(profile, JOURNAL))
    try:
        A = md.load_public_matrix(p(profile, AFILE), p(profile, ATAG), psk)
    except md.Rejected as e:
        psk.close(); sys.exit(f"error: {e}")
    return psk, A

def read_secret_file(path):
    """Read a file unbuffered straight into locked memory (no stray copies)."""
    size = os.path.getsize(path)
    buf = SecureBuffer(size)
    with open(path, "rb", buffering=0) as f:
        f.readinto(memoryview(buf.mm)[:size])
    return buf, buf.view(np.uint8, (size,))

def write_file(path, data, mode=0o644):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    try:
        os.write(fd, data); os.fsync(fd)
    finally:
        os.close(fd)

# ---------------------------------------------------------------- commands
def cmd_setup(a):
    for d in (a.receiver, a.sender):
        if os.path.exists(p(d, PSK)):
            sys.exit(f"error: {p(d, PSK)} already exists; refusing to overwrite a pre-shared secret")
        os.makedirs(d, exist_ok=True)
    print(f"Making the pre-shared secret for {a.conversations} conversations from physical noise ...")
    md.make_preshared(p(a.receiver, PSK), a.conversations)
    shutil.copyfile(p(a.receiver, PSK), p(a.sender, PSK)); os.chmod(p(a.sender, PSK), 0o600)
    print("Making the public matrix A from physical noise (about a minute) ...")
    A = md.public_matrix(p(a.receiver, AFILE))
    psk = md.PreShared(p(a.receiver, PSK), p(a.receiver, JOURNAL))
    md.tag_public_matrix(A, psk, p(a.receiver, ATAG)); psk.close()
    shutil.copyfile(p(a.receiver, AFILE), p(a.sender, AFILE)); shutil.copyfile(p(a.receiver, ATAG), p(a.sender, ATAG))
    print(f"Done.\n  Maxwell's Demon (receiver) keeps: {a.receiver}/\n  Give the sender, in person:       {a.sender}/")

def cmd_status(a):
    psk, _ = load(a.profile)
    left = psk.capacity - len(psk.used)
    print(f"{left} of {psk.capacity} conversations left; next number: {next_free(psk)}")
    psk.close()

def next_free(psk):
    for j in range(psk.capacity):
        if j not in psk.used:
            return j
    sys.exit("error: the pre-shared secret is used up. Meet again and run setup.")

def stable(path):
    """True once the file has stopped growing, so a half-copied envelope is never read."""
    size = os.path.getsize(path); time.sleep(1)
    return os.path.exists(path) and os.path.getsize(path) == size

def cmd_receive(a):
    psk, A = load(a.profile)
    demon = md.MaxwellsDemon(A, psk)
    j = a.conversation if a.conversation is not None else next_free(psk)
    try:
        key = demon.new_key(j)
    except md.Rejected as e:
        sys.exit(f"error: {e}")
    write_file(a.key_out, key)
    print(f"Conversation {j}: send {a.key_out} to the sender. Waiting for {a.envelope_in} ...", flush=True)
    deadline = time.monotonic() + min(a.wait, md.KEY_TTL)
    while time.monotonic() < deadline and j in demon.keys:
        if os.path.exists(a.envelope_in) and stable(a.envelope_in):
            with open(a.envelope_in, "rb") as f:
                envelope = f.read()
            ok, msg = demon.open(envelope)
            if ok:
                data = memoryview(msg.mm)[:msg.length]
                if a.out:
                    write_file(a.out, data, 0o600); print(f"Delivered: message written to {a.out}")
                else:
                    sys.stdout.buffer.write(data); sys.stdout.buffer.write(b"\n")
                del data; msg.wipe(); psk.close()
                return 0
            os.replace(a.envelope_in, a.envelope_in + ".rejected")
            left = md.MAX_FAIL - demon.keys[j]["fails"] if j in demon.keys else 0
            print(f"Rejected an envelope ({left} tries left before this key is erased). Still waiting ...", flush=True)
        time.sleep(1)
    for jj in list(demon.keys):
        demon._erase(jj)
    psk.close()
    sys.exit("No valid envelope arrived; the one-time key has been erased.")

def cmd_send(a):
    psk, A = load(a.profile)
    sender = md.Sender(A, psk)
    if a.message_file:
        buf, msg = read_secret_file(a.message_file)
    else:
        text = a.message.encode()             # convenience: the text also lives in Python strings
        buf = SecureBuffer(len(text)); msg = buf.view(np.uint8, (len(text),)); msg[:] = np.frombuffer(text, np.uint8)
        del text
    try:
        with open(a.key, "rb") as f:
            key = f.read()
        envelope = sender.seal(key, msg)
    except md.Rejected as e:
        buf.wipe(); psk.close(); sys.exit(f"error: {e}")
    buf.wipe()
    write_file(a.envelope_out, envelope)
    print(f"Sealed: send {a.envelope_out} to Maxwell's Demon ({len(envelope):,} bytes).")
    psk.close()

def main():
    ap = argparse.ArgumentParser(prog="mdemon.py", description="Maxwell's Demon box: post-quantum encryption from scratch.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("setup", help="make the pre-shared secret and public matrix (run once, at the meeting)")
    s.add_argument("--receiver", required=True, help="profile folder for Maxwell's Demon")
    s.add_argument("--sender", required=True, help="profile folder to hand to the sender")
    s.add_argument("--conversations", type=int, default=1000)
    r = sub.add_parser("receive", help="Maxwell's Demon: make a one-time key and wait for the envelope")
    r.add_argument("--profile", required=True); r.add_argument("--key-out", required=True)
    r.add_argument("--envelope-in", required=True); r.add_argument("--out", help="write the message here (default: print)")
    r.add_argument("--conversation", type=int, help="conversation number (default: the next unused one)")
    r.add_argument("--wait", type=float, default=md.KEY_TTL, help="seconds to wait (at most one hour)")
    d = sub.add_parser("send", help="seal a message for Maxwell's Demon")
    d.add_argument("--profile", required=True); d.add_argument("--key", required=True)
    g = d.add_mutually_exclusive_group(required=True)
    g.add_argument("--message"); g.add_argument("--message-file")
    d.add_argument("--envelope-out", required=True)
    t = sub.add_parser("status", help="conversations left in a profile")
    t.add_argument("--profile", required=True)
    a = ap.parse_args()
    return {"setup": cmd_setup, "receive": cmd_receive, "send": cmd_send, "status": cmd_status}[a.cmd](a)

if __name__ == "__main__":
    sys.exit(main())
