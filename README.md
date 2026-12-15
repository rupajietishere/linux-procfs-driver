# linux-procfs-driver

Simple out-of-tree Linux kernel module (`ldd.ko`) that creates `/proc/rup_driver` and lets userspace read and write to a kernel buffer.

## How it works

```text
Userspace (cat / echo / user_app.py)
   |  open / read / write
   v
VFS -> procfs (struct proc_ops)
   |
   v
ldd.ko (rup_read / rup_write)
   |  mutex_lock_interruptible(&rup_lock)
   |  simple_read_from_buffer / simple_write_to_buffer
   v
kernel_buffer[256]
```

- Creates `/proc/rup_driver` with `0666` permissions on `insmod` and removes it on `rmmod`.
- Uses `DEFINE_MUTEX` so concurrent reads and writes don't race.
- Rejects writes `>= 256` bytes with `-EINVAL`.

## Files

- `ldd.c` - kernel module source
- `Makefile` - builds `ldd.ko` against running kernel headers
- `user_app.py` - quick script to test read/write, buffer limits, and threads

## Build and Run

Install headers if needed:
```bash
sudo apt install -y build-essential linux-headers-\$(uname -r)
```

Build, load, and test:
```bash
make
sudo insmod ldd.ko

cat /proc/rup_driver
echo "hello kernel" > /proc/rup_driver
cat /proc/rup_driver

python3 user_app.py
sudo dmesg | tail -n 10

sudo rmmod ldd
make clean
```

## Done
- [x] `.proc_read` with `simple_read_from_buffer`
- [x] `.proc_write` with `simple_write_to_buffer` and mutex locking
