import os

name = os.listdir("/input")[0]
with open("/input/" + name, "rb") as f:
    data = f.read().rstrip(b"\r\n")
n = len(data)

# Treat the line as one big integer. XOR with itself shifted by one byte
# gives 0 at every position that repeats the previous letter and a
# nonzero byte at the first letter of each run. Translating that gives
# B: 1 for a repeated letter, 0 for a run start. All the per-letter
# work below is then done by C loops over whole integers / bytes
# instead of a Python loop over 900,000 letters.
x = int.from_bytes(data, "big")
m = (x ^ (x >> 8)).to_bytes(n, "big")
B = m.translate(bytes([1] + [0] * 255))
b = int.from_bytes(B, "big")
dup = b.bit_count()  # B holds only 0/1 bytes, so this counts repeats

if dup == 0:  # every run has length 1
    out = bytearray(2 * n)
    out[0::2] = data
    out[1::2] = b"1" * n
    result = bytes(out)
elif dup == n - 1:  # one single run
    result = data[:1] + str(n).encode()
else:
    R = int.from_bytes(b"\x01" * n, "big")  # 1 in every byte
    # s starts as '1' in every byte. c, after k steps, has a 1 in byte i
    # exactly when the run through i continues at least k more letters,
    # so adding c for k = 1..9 leaves, at each run start, '1' plus the
    # number of extra letters, capped at ':' (58) for runs of 10+.
    s = 49 * R
    b1 = b << 8
    c = b1
    s += c
    for _ in range(8):
        c = (c << 8) & b1
        s += c
        if not c:
            break
    # 255 in every run-start byte, 0 elsewhere: ANDing with it and
    # deleting the zero bytes picks out one byte per run.
    mask = 255 * (R - b)
    letters = (x & mask).to_bytes(n, "big").translate(None, delete=b"\x00")
    digits_masked = (s & mask).to_bytes(n, "big")
    digits = digits_masked.translate(None, delete=b"\x00")
    out = bytearray(2 * len(letters))
    out[0::2] = letters
    out[1::2] = digits
    # Runs of 10+ are the ':' bytes in digits_masked. They are rare in
    # practice, so fix each one by splicing in its real count; the
    # splice loop is over long runs only, never over all runs.
    longs = []
    pos = 0
    run_idx = 0
    scanned = 0
    while True:
        p = digits_masked.find(b":", pos)
        if p < 0:
            break
        # Runs before p = positions before p minus repeats before p.
        run_idx += (p - scanned) - int.from_bytes(B[scanned:p], "big").bit_count()
        nxt = B.find(b"\x00", p + 1)
        longs.append((run_idx, (nxt if nxt >= 0 else n) - p))
        scanned = p
        pos = p + 1
    if longs:
        segs = []
        prev = 0
        for idx, length in longs:
            segs.append(bytes(out[prev:2 * idx + 1]))
            segs.append(str(length).encode())
            prev = 2 * idx + 2
        segs.append(bytes(out[prev:]))
        result = b"".join(segs)
    else:
        result = bytes(out)

with open("/output/" + name[:-3] + ".out", "wb") as f:
    f.write(result)
    f.write(b"\n")
