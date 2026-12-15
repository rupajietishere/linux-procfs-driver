# Linux procfs Kernel Module (`rup_driver`)

An out-of-tree Linux kernel module (`ldd.ko`) demonstrating how userspace system calls traverse the Virtual Filesystem (VFS) layer into `procfs` (`struct proc_ops`) to safely read and write data across the kernel-userspace boundary with mutex synchronization.

## Architecture: Read & Write Paths

### Read Path
When a userspace process reads `/proc/rup_driver`, the request crosses the privilege boundary through the following pipeline:

```text
User Space (cat /proc/rup_driver)
       │  openat() / read()
       ▼
VFS Layer (struct dentry / struct inode / struct file)
       │  vfs_read()
       ▼
procfs (struct proc_dir_entry -> proc_reg_read)
       │  pde->proc_ops->proc_read()
       ▼
Kernel Module (ldd.ko -> rup_read)
       │  mutex_lock_interruptible(&rup_lock)
       │  simple_read_from_buffer() / copy_to_user()
       ▼
User Space Buffer ("Ack!\n" or last written payload)
```

### Write Path
When a userspace process writes to `/proc/rup_driver`, data flows into kernel memory through the following pipeline:

```text
User Space (echo "Hello from userspace!" > /proc/rup_driver)
       │  openat() / write()
       ▼
VFS Layer (struct dentry / struct inode / struct file)
       │  vfs_write()
       ▼
procfs (struct proc_dir_entry -> proc_reg_write)
       │  pde->proc_ops->proc_write()
       ▼
Kernel Module (ldd.ko -> rup_write)
       │  Bounds check (count >= BUF_SIZE -> -EINVAL)
       │  mutex_lock_interruptible(&rup_lock)
       │  memset() + simple_write_to_buffer() / copy_from_user()
       ▼
Kernel Memory Buffer (kernel_buffer[256], null-terminated)
```

## Key Implementation Details

- **Entry Registration:** Creates `/proc/rup_driver` with read/write permissions (`0666`) during `module_init` via `proc_create()` and cleans up via `proc_remove()` on `module_exit`.
- **Concurrency & Synchronization:** Protects shared state (`kernel_buffer` and `kernel_buffer_len`) across concurrent readers and writers using `DEFINE_MUTEX(rup_lock)` and `mutex_lock_interruptible()`, returning `-ERESTARTSYS` if interrupted by a signal.
- **Safe Userspace Boundary Transfer:**
  - **Reads (`rup_read`):** Uses `simple_read_from_buffer()` with `__user` address-space annotations and `*offset` tracking to support partial reads and signal EOF cleanly.
  - **Writes (`rup_write`):** Enforces bounds checking against `BUF_SIZE` (`256` bytes, returning `-EINVAL` on overflow), zeroes the buffer via `memset()`, and copies up to `BUF_SIZE - 1` bytes via `simple_write_to_buffer()` to guarantee null-termination.
- **Kernel Lifecycle Annotations:** Marks initialization and teardown routines (`rup_module_init` / `rup_module_exit`) with `__init` and `__exit` so the kernel can reclaim setup memory after loading.

## Repository Structure

```text
├── ldd.c          # Kernel module source implementing proc_ops read/write callbacks
├── Makefile       # Out-of-tree kbuild Makefile
├── user_app.py    # Userspace test suite for boundary & concurrency testing
└── .gitignore     # Ignores kbuild artifacts (*.ko, *.o, *.mod.c, etc.)
```

## Prerequisites

- Linux kernel headers matching your running kernel (`uname -r`)
- `build-essential` (`gcc`, `make`)

On Ubuntu/Debian:
```bash
sudo apt update
sudo apt install -y build-essential linux-headers-\$(uname -r)
```

## Build, Load & Test

1. **Compile the kernel module:**
   ```bash
   make clean && make
   ```

2. **Insert the module into the running kernel:**
   ```bash
   sudo insmod ldd.ko
   ```

3. **Verify via CLI or run the automated Python test suite:**

   **Option A — Shell commands:**
   ```bash
   cat /proc/rup_driver
   # Output: Ack!

   echo "Hello from userspace!" > /proc/rup_driver
   cat /proc/rup_driver
   # Output: Hello from userspace!
   ```

   **Option B — Automated test suite (`user_app.py`):**
   Tests basic read/write, max boundary (`255` bytes), overflow rejection (`256` bytes returning `-EINVAL`), and multi-threaded concurrency against `rup_lock`:
   ```bash
   python3 user_app.py
   # Output:
   # Running test suite against /proc/rup_driver...
   #
   # [PASS] Initial read: 'Ack!'
   # [PASS] Basic write & readback (24 bytes)
   # [PASS] Max boundary write accepted (255 bytes)
   # [PASS] Overflow write rejected with EINVAL (256 bytes)
   # [PASS] Concurrency stress test (8 threads x 25 iterations, zero torn reads)
   #
   # All tests passed!
   ```

4. **Inspect kernel ring buffer logs:**
   ```bash
   sudo dmesg | tail -n 10
   ```

5. **Unload the module and clean build artifacts:**
   ```bash
   sudo rmmod ldd
   make clean
   ```

## Roadmap

- [x] Implement `.proc_read` callback with safe `copy_to_user` / `simple_read_from_buffer` handling
- [x] Implement `.proc_write` callback with `copy_from_user` and kernel buffer synchronization
