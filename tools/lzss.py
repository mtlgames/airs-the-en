"""LZSS codec matching SLPS_019.16 routine 0x80015E40.

Format (MSB-first bitstream):
  - 4096-byte ring buffer, initial write cursor rpos = 1 (uninitialized on stack).
  - Flag bit 1 -> 8-bit literal byte.
  - Flag bit 0 -> 12-bit ring index `ref`; ref == 0 terminates stream.
                  Otherwise 5-bit length `raw_len`, copy `raw_len + 3` bytes (3..34).
"""
from __future__ import annotations


def decompress(data: bytes | bytearray | memoryview, offset: int = 0, max_out: int = 2_000_000) -> tuple[bytes, int]:
    """Decompress an LZSS stream starting at `offset`. Returns `(raw_bytes, compressed_byte_len)`."""
    ring = bytearray(4096)
    rpos = 1
    out = bytearray()
    pos = offset
    n = len(data)
    mask = 0x80
    cur = 0

    while True:
        if mask == 0x80:
            if pos >= n:
                raise EOFError("Truncated LZSS stream (flag bit)")
            cur = data[pos]
            pos += 1
        flag = cur & mask
        mask >>= 1
        if mask == 0:
            mask = 0x80

        if flag:
            val = 0
            v1 = 0x80
            while v1:
                if mask == 0x80:
                    if pos >= n:
                        raise EOFError("Truncated LZSS stream (literal)")
                    cur = data[pos]
                    pos += 1
                if cur & mask:
                    val |= v1
                mask >>= 1
                if mask == 0:
                    mask = 0x80
                v1 >>= 1
            out.append(val)
            ring[rpos] = val
            rpos = (rpos + 1) & 0xFFF
        else:
            ref = 0
            v1 = 0x800
            while v1:
                if mask == 0x80:
                    if pos >= n:
                        raise EOFError("Truncated LZSS stream (ref)")
                    cur = data[pos]
                    pos += 1
                if cur & mask:
                    ref |= v1
                mask >>= 1
                if mask == 0:
                    mask = 0x80
                v1 >>= 1
            if ref == 0:
                break
            length = 0
            v1 = 0x10
            while v1:
                if mask == 0x80:
                    if pos >= n:
                        raise EOFError("Truncated LZSS stream (length)")
                    cur = data[pos]
                    pos += 1
                if cur & mask:
                    length |= v1
                mask >>= 1
                if mask == 0:
                    mask = 0x80
                v1 >>= 1
            length += 3
            for i in range(length):
                b = ring[(ref + i) & 0xFFF]
                out.append(b)
                ring[rpos] = b
                rpos = (rpos + 1) & 0xFFF

        if len(out) > max_out:
            raise ValueError(f"Decompressed output exceeded max_out={max_out}")

    return bytes(out), pos - offset


def _find_match(src: bytes, i: int, n: int) -> tuple[int, int]:
    """Return `(best_len, best_ref)` at position `i` in `src` (never returning `ref == 0`)."""
    if i + 3 > n:
        return 0, 0
    win_start = max(0, i - 4095)
    max_l = min(34, n - i)
    needle = src[i : i + 3]
    best_len = 0
    best_ref = 0
    p = src.rfind(needle, win_start, i)
    while p != -1:
        ref = (p + 1) & 0xFFF
        if ref != 0:
            l = 3
            while l < max_l and src[p + l] == src[i + l]:
                l += 1
            if l > best_len:
                best_len = l
                best_ref = ref
                if best_len == max_l:
                    break
        if p == win_start:
            break
        p = src.rfind(needle, win_start, p)
    return best_len, best_ref


def compress(src: bytes, lazy: bool = True) -> bytes:
    """Compress `src` into the 0x80015E40 LZSS format (with optional 1-byte lazy matching)."""
    n = len(src)
    out = bytearray()
    cur_byte = 0
    bit_mask = 0x80

    def put_bits(val: int, nbits: int) -> None:
        nonlocal cur_byte, bit_mask
        m = 1 << (nbits - 1)
        while m:
            if val & m:
                cur_byte |= bit_mask
            bit_mask >>= 1
            if bit_mask == 0:
                out.append(cur_byte)
                cur_byte = 0
                bit_mask = 0x80
            m >>= 1

    i = 0
    while i < n:
        best_len, best_ref = _find_match(src, i, n)
        if best_len >= 3 and lazy and best_len < 34 and i + 1 < n:
            next_len, _ = _find_match(src, i + 1, n)
            if next_len >= best_len + 2:
                best_len = 0
        if best_len >= 3:
            put_bits(0, 1)
            put_bits(best_ref, 12)
            put_bits(best_len - 3, 5)
            i += best_len
        else:
            put_bits(1, 1)
            put_bits(src[i], 8)
            i += 1

    # EOF sentinel: flag 0 + 12 zero bits
    put_bits(0, 1)
    put_bits(0, 12)
    if bit_mask != 0x80:
        out.append(cur_byte)
    return bytes(out)
