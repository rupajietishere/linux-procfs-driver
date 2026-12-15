# Linux procfs Kernel Module (`rup_driver`)

A small out-of-tree Linux kernel module (`ldd.ko`) to test reading and writing data between userspace and kernel space via `/proc/rup_driver`.

## How it works

When a process interacts with `/proc/rup_driver`, system calls pass through the Virtual Filesystem (VFS) into the module's `proc_ops` callbacks:

- **Read Path:** `read()` -> `vfs_read()` -> `rup_read()` -> copies data from `kernel_buffer` to userspace via `simple_read_from_buffer()`.
- **Write Path:** `write()` -> `vfs_write()` -> `rup_write()` -> validates payload size (`< 256` bytes) and copies data from userspace into `kernel_buffer` via `simple_write_to_buffer()`.
- **Synchronization & Safety:** Uses a mutex (`rup_lock`) to prevent race conditions during concurrent reads/writes and returns `-EINVAL` on buffer overflow.

## Files

- `ldd.c` - Kernel module source
- `Makefile` - Builds `ldd.ko` against installed kernel headers
- `user_app.py` - Python script to test read, write, and buffer overflow

## Build & Run

```bash
# Build
make

# Load module
sudo insmod ldd.ko

# Test from shell or python
cat /proc/rup_driver
echo "testing write" > /proc/rup_driver
cat /proc/rup_driver
python3 user_app.py

# Check kernel logs & unload
sudo dmesg | tail -n 10
sudo rmmod ldd
make clean
```

## Roadmap

- [x] Implement `.proc_read` callback with `simple_read_from_buffer`
- [x] Implement `.proc_write` callback with `simple_write_to_buffer` and mutex locking
