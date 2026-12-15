import os

PROC_FILE = "/proc/rup_driver"

def main():
    # Read initial message from kernel
    driver_handle = open(PROC_FILE, "r")
    print("Initial:", driver_handle.read().strip())
    driver_handle.close()

    # Write a new message to kernel
    driver_handle = open(PROC_FILE, "w")
    driver_handle.write("Hello from user_app!\n")
    driver_handle.close()

    # Read it back
    driver_handle = open(PROC_FILE, "r")
    print("Updated:", driver_handle.read().strip())
    driver_handle.close()

    # Verify overflow check (>= 256 bytes should fail)
    try:
        fd = os.open(PROC_FILE, os.O_WRONLY)
        os.write(fd, b"A" * 256)
        os.close(fd)
    except OSError as e:
        print("Overflow blocked:", e)

if __name__ == "__main__":
    main()
