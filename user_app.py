import os
import errno
import threading

PROC_FILE = "/proc/rup_driver"
BUF_SIZE = 256

def read_driver():
    with open(PROC_FILE, "r") as f:
        return f.read()

def write_driver(msg):
    # using os.write so python doesn't split the buffer into multiple syscalls
    fd = os.open(PROC_FILE, os.O_WRONLY)
    try:
        return os.write(fd, msg.encode())
    finally:
        os.close(fd)

# 1. basic read & write check
print("initial:", read_driver().strip())

write_driver("Hello from user_app.py!\n")
print("after write:", read_driver().strip())

# 2. boundary checks (255 ok, 256 should fail with EINVAL)
write_driver("A" * 255)
assert len(read_driver()) == 255
print("255 byte write ok")

try:
    write_driver("B" * 256)
    assert False, "256 bytes should have failed"
except OSError as e:
    assert e.errno == errno.EINVAL
    print("256 byte write blocked with EINVAL")

# 3. quick thread test for the mutex
msgs = ["thread-0\n", "thread-1\n", "thread-2\n", "thread-3\n"]

def spam_driver(tid):
    for _ in range(20):
        write_driver(msgs[tid])
        out = read_driver()
        assert out in msgs, f"got weird output: {out}"

threads = []
for i in range(4):
    t = threading.Thread(target=spam_driver, args=(i,))
    t.start()
    threads.append(t)

for t in threads:
    t.join()

print("thread test passed")

# reset back to default
write_driver("Ack!\n")
