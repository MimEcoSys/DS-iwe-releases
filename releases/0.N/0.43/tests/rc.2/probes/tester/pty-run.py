#!/usr/bin/env python3
"""usage: pty-run.py <reply> <cmd...>
Run <cmd> on a pseudo-terminal (so interactive prompts appear, as for a person in a terminal) and, when the
output stops for 2 s on an unfinished line (a prompt is waiting), send <reply> + newline once.
<reply> "-" means: send only Enter. The whole terminal output goes to stdout."""
import os, pty, select, sys, time

reply, cmd = sys.argv[1], sys.argv[2:]
pid, fd = pty.fork()
if pid == 0:
    os.execvp(cmd[0], cmd)
sent = 0
last = time.time()
tail = b''
while True:
    r, _, _ = select.select([fd], [], [], 1.0)
    if r:
        try:
            data = os.read(fd, 65536)
        except OSError:
            break
        if not data:
            break
        sys.stdout.buffer.write(data)
        tail = data[-1:]
        sys.stdout.buffer.flush()
        last = time.time()
    elif time.time() - last > 2 and sent < 3 and tail not in (b'\n', b'\r', b''):
        text = "" if reply == "-" else reply
        sys.stdout.buffer.write(("\n<<< tester sends: %r + Enter >>>\n" % text).encode())
        sys.stdout.buffer.flush()
        os.write(fd, (text + "\n").encode())
        sent += 1
        last = time.time()
    elif time.time() - last > 120:
        sys.stdout.buffer.write(b"\n<<< tester: no output for 120 s, stopping >>>\n")
        os.kill(pid, 15)
        break
_, status = os.waitpid(pid, 0)
code = os.waitstatus_to_exitcode(status)
print("\n### exit=%d replies_sent=%d" % (code, sent))
