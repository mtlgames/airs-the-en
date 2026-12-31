"""LZSS codec matching SLPS_019.16 routine 0x80015E40.

Format (MSB-first bitstream):
  - 4096-byte ring buffer, initial write cursor rpos = 1 (uninitialized on stack).
  - Flag bit 1 -> 8-bit literal byte.
  - Flag bit 0 -> 12-bit ring index `ref`; ref == 0 terminates stream.
                  Otherwise 5-bit length `raw_len`, copy `raw_len + 3` bytes (3..34).
"""
from __future__ import annotations
import collections


def decompress(
    data: bytes | bytearray | memoryview,
    offset: int = 0,
    max_out: int = 2_000_000,
    preset: bytes = b"",
) -> tuple[bytes, int]:
    """Decompress an LZSS stream starting at `offset`. Returns `(raw_bytes, compressed_byte_len)`.

    When `preset` is non-empty, `ring[4096 - len(preset) : 4096]` is pre-populated with `preset`
    before reading the stream (matching the Phase 7 EXE hook at 0x80015E40).
    """
    ring = bytearray(4096)
    if preset:
        if len(preset) >= 4096:
            raise ValueError("preset must be shorter than 4096 bytes")
        ring[4096 - len(preset) : 4096] = preset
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


def compress_dp(src: bytes, preset: bytes = b"") -> bytes:
    """Optimal shortest-path DP LZSS compressor matching 0x80015E40 (with optional preset at ring[4096-D:4096])."""
    D = len(preset)
    if D >= 4096:
        raise ValueError("preset must be shorter than 4096 bytes")
    N = len(src)
    buf = preset + src
    total = len(buf)

    # 3-byte hash chains over buf = preset + src
    head: dict[bytes, int] = {}
    prev = [-1] * total
    for p in range(0, total - 2):
        key = buf[p : p + 3]
        prev[p] = head.get(key, -1)
        head[key] = p

    INF = 10**9
    cost = [INF] * (N + 1)
    choice: list[tuple[int, int] | None] = [None] * N
    cost[N] = 0

    for i in range(N - 1, -1, -1):
        j = D + i
        best_c = 9 + cost[i + 1]
        best_ch: tuple[int, int] | None = None

        if i + 3 <= N:
            p = prev[j]
            steps = 0
            best_len_seen = 2
            while p != -1 and steps < 256:
                steps += 1
                if p < D:
                    # Preset byte at ring[4096 - D + p], untouched while i + 1 < ref
                    ref = 4096 - D + p
                    if i + 1 >= ref:
                        p = prev[p]
                        continue
                    max_l = min(34, N - i, D - p)
                    if max_l <= best_len_seen:
                        p = prev[p]
                        continue
                else:
                    src_idx = p - D
                    if i - src_idx > 4095:
                        break
                    ref = (src_idx + 1) & 0xFFF
                    if ref == 0:
                        p = prev[p]
                        continue
                    max_l = min(34, N - i)

                if buf[p + best_len_seen] == buf[j + best_len_seen] and buf[p : p + 3] == buf[j : j + 3]:
                    l = 3
                    while l < max_l and buf[p + l] == buf[j + l]:
                        l += 1
                    if l > best_len_seen:
                        for cand_l in range(best_len_seen + 1, l + 1):
                            c = 18 + cost[i + cand_l]
                            if c < best_c:
                                best_c = c
                                best_ch = (ref, cand_l)
                        best_len_seen = l
                        if best_len_seen == 34 or best_len_seen == N - i:
                            break
                p = prev[p]

        cost[i] = best_c
        choice[i] = best_ch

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
    while i < N:
        ch = choice[i]
        if ch is None:
            put_bits(1, 1)
            put_bits(src[i], 8)
            i += 1
        else:
            ref, length = ch
            put_bits(0, 1)
            put_bits(ref, 12)
            put_bits(length - 3, 5)
            i += length

    put_bits(0, 1)
    put_bits(0, 12)
    if bit_mask != 0x80:
        out.append(cur_byte)
    return bytes(out)


def build_dict(bodies_weighted: list[tuple[bytes, int]], size: int = 1360) -> bytes:
    """Build a deterministic `size`-byte LZSS preset dictionary maximizing bit savings per byte."""
    if size % 4 != 0 or not 0 < size < 4096:
        raise ValueError("dictionary size must be a multiple of 4 in (0, 4096)")
    counts: collections.Counter[bytes] = collections.Counter()
    for b, w in bodies_weighted:
        n = len(b)
        for L in range(3, 15):
            for i in range(0, n - L + 1):
                counts[b[i : i + L]] += w
    cands = [(s, c) for s, c in counts.items() if c >= 6]
    cands.sort(key=lambda kv: (-kv[1] * (9 * len(kv[0]) - 18) / len(kv[0]), kv[0]))
    buf = bytearray()
    for s, _ in cands:
        if len(buf) >= size:
            break
        if s in buf:
            continue
        ov = 0
        for k in range(min(len(s) - 1, len(buf)), 0, -1):
            if buf[-k:] == s[:k]:
                ov = k
                break
        add = s[ov:]
        if len(buf) + len(add) <= size:
            buf.extend(add)
    return bytes(buf).ljust(size, b" ")
