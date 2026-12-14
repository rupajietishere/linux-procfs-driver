# Linux `procfs` Kernel Module (`rup_driver`)

An out-of-tree Linux kernel module (`ldd.ko`) demonstrating how userspace system calls traverse the **Virtual Filesystem (VFS)** layer into **`procfs`** (`struct proc_ops`) to safely read data from kernel memory.

## Architecture & Read Path

When a userspace process reads `/proc/rup_driver`, the request crosses the privilege boundary through the following pipeline:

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
           │  simple_read_from_buffer() / copy_to_user()
           ▼
    User Space Buffer ("Ack!\n")

### Key Implementation Details
* **Entry Registration:** Creates `/proc/rup_driver` with read-only permissions (`0444`) during `module_init` via `proc_create()` and cleans up via `proc_remove()` on `module_exit`.
* **Safe Userspace Boundary Transfer:** Uses `simple_read_from_buffer()` with `__user` address-space annotations and proper `*offset` tracking to support partial reads and signal EOF cleanly.
* **Kernel Lifecycle Annotations:** Marks initialization and teardown routines with `__init` and `__exit` so the kernel can reclaim setup memory after loading.

## Repository Structure

    ├── ldd.c          # Kernel module source implementing proc_ops read callback
    ├── Makefile       # Out-of-tree kbuild Makefile
    ├── user_app.py    # Userspace test script for reading /proc/rup_driver
    └── .gitignore     # Ignores kbuild artifacts (*.ko, *.o, *.mod.c, etc.)

## Prerequisites

* Linux kernel headers matching your running kernel (`uname -r`)
* `build-essential` (`gcc`, `make`)

On Ubuntu/Debian:

    sudo apt update
    sudo apt install -y build-essential linux-headers-$(uname -r)

## Build, Load & Test

1. **Compile the kernel module:**

       make

2. **Insert the module into the running kernel:**

       sudo insmod ldd.ko

3. **Read from the `/proc` entry and inspect kernel logs:**

       cat /proc/rup_driver
       # Output: Ack!

       sudo dmesg | tail -n 5

4. **Unload the module and clean build artifacts:**

       sudo rmmod ldd
       make clean

## Roadmap
- [x] Implement `.proc_read` callback with safe `copy_to_user` / `simple_read_from_buffer` handling
- [ ] Implement `.proc_write` callback with `copy_from_user` and kernel buffer synchronization
