# Linux procfs Kernel Module (`rup_driver`)

A small out-of-tree Linux kernel module (`ldd.ko`) to test reading and writing data between userspace and kernel space via `/proc/rup_driver`.

## How it works

- **Read (`/proc/rup_driver`)**: `vfs_read()` -> `proc_ops.proc_read` (`rup_read`) -> `simple_read_from_buffer()` -> userspace.
- **Write (`/proc/rup_driver`)**: `vfs_write()` -> `proc_ops.proc_write` (`rup_write`) -> `simple_write_to_buffer()` -> `kernel_buffer` (256 bytes max).
- Uses a mutex (`rup_lock`) so concurrent reads/writes don't collide, and returns `-EINVAL` if input is >= 256 bytes.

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
