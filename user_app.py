#!/usr/bin/env python3

import concurrent.futures
import errno
import os

PROC_PATH = "/proc/rup_driver"
BUF_SIZE = 256  # Must match #define BUF_SIZE in ldd.c


def read_from_kernel() -> str:
    with open(PROC_PATH, "r", encoding="utf-8") as f:
        return f.read()


def write_to_kernel(payload: str) -> int:
    # Unbuffered raw write ensures a single write() syscall hits rup_write
    fd = os.open(PROC_PATH, os.O_WRONLY)
    try:
        return os.write(fd, payload.encode("utf-8"))
    finally:
        os.close(fd)


def test_basic_rw() -> None:
    initial = read_from_kernel().strip()
    print(f"[PASS] Initial read: {initial!r}")

    msg = "Hello from user_app.py!\n"
    written = write_to_kernel(msg)
    assert written == len(msg), f"Expected {len(msg)} bytes written, got {written}"

    readback = read_from_kernel()
    assert readback == msg, f"Expected {msg!r}, got {readback!r}"
    print(f"[PASS] Basic write & readback ({written} bytes)")


def test_boundary_conditions() -> None:
    # 1. Max valid payload: BUF_SIZE - 1 (255 bytes)
    max_payload = "A" * (BUF_SIZE - 1)
    written = write_to_kernel(max_payload)
    assert written == BUF_SIZE - 1
    assert read_from_kernel() == max_payload
    print(f"[PASS] Max boundary write accepted ({BUF_SIZE - 1} bytes)")

    # 2. Overflow payload: BUF_SIZE (256 bytes) -> expects -EINVAL
    overflow_payload = "B" * BUF_SIZE
    try:
        write_to_kernel(overflow_payload)
        raise AssertionError("Expected OSError(EINVAL) for 256-byte write, but succeeded")
    except OSError as exc:
        assert exc.errno == errno.EINVAL, f"Expected EINVAL ({errno.EINVAL}), got {exc.errno}"
        print(f"[PASS] Overflow write rejected with EINVAL ({BUF_SIZE} bytes)")


def test_concurrent_access(workers: int = 8, iterations: int = 25) -> None:
    valid_messages = {f"Worker-{i:02d}-payload\n" for i in range(workers)}

    def worker_task(worker_id: int) -> None:
        payload = f"Worker-{worker_id:02d}-payload\n"
        for _ in range(iterations):
            write_to_kernel(payload)
            observed = read_from_kernel()
            # Ensure no torn/corrupted strings occurred under concurrent access
            assert observed in valid_messages, f"Corrupted read observed: {observed!r}"

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [executor.submit(worker_task, i) for i in range(workers)]
        for future in concurrent.futures.as_completed(futures):
            future.result()

    print(
        f"[PASS] Concurrency stress test ({workers} threads x {iterations} iterations, zero torn reads)"
    )


def main() -> None:
    print(f"Running test suite against {PROC_PATH}...\n")
    test_basic_rw()
    test_boundary_conditions()
    test_concurrent_access()

    # Restore clean state
    write_to_kernel("Ack!\n")
    print("\nAll tests passed!")


if __name__ == "__main__":
    main()
