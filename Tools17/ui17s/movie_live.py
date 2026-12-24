"""Lossless movie writer shared with the 17S native capture format."""
import shutil
import struct

def png_size(file):
    if file.stat().st_size < 60:
        return None
    with file.open("rb") as f:
        header = f.read(24)
        f.seek(-12, 2)
        tail = f.read()
    if not header.startswith(b"\x89PNG\r\n\x1a\n") or tail[4:8] != b"IEND":
        return None
    return struct.unpack(">II", header[16:24])


def make_movie(frames, output):
    """Wrap original game PNGs in a QuickTime video track without recompression."""
    def ints(*values):
        return struct.pack(">" + "I" * len(values), *values)

    def atom(name, body):
        return ints(8 + len(body)) + name.encode("ascii") + body

    if len(frames) < 2:
        raise ValueError("Too few game frames")
    dims = png_size(frames[0][1])
    if not dims or min(dims) <= 0 or max(dims) > 65535:
        raise ValueError("Invalid game viewport")
    width, height = dims
    if any(png_size(path) != (width, height) for _, path in frames):
        raise ValueError("Invalid game screenshot")
    elapsed = [round((stamp - frames[0][0]) * 1000) for stamp, _ in frames]
    gaps = [b - a for a, b in zip(elapsed, elapsed[1:])]
    if min(gaps) <= 0:
        raise ValueError("Non-monotonic frame times")
    gaps.append(gaps[-1])
    duration = sum(gaps)
    files = [path for _, path in frames]
    sizes = [path.stat().st_size for path in files]
    ftyp = atom("ftyp", b"qt  " + ints(0) + b"qt  ")
    offsets = []
    pos = len(ftyp) + 8
    for size in sizes:
        offsets.append(pos)
        pos += size
    if pos >= 2**32:
        raise ValueError("Capture too large for 32-bit chunk offsets")
    matrix = ints(65536, 0, 0, 0, 65536, 0, 0, 0, 1 << 30)
    mvhd = atom("mvhd", ints(0, 0, 0, 1000, duration, 65536) + bytes(12) + matrix + bytes(24) + ints(2))
    tkhd = atom("tkhd", ints(7, 0, 0, 1, 0, duration) + bytes(16) + matrix + ints(width << 16, height << 16))
    mdhd = atom("mdhd", ints(0, 0, 0, 1000, duration, 0))
    hdlr = atom("hdlr", ints(0) + b"mhlrvide" + bytes(12) + b"\x05Rayon")
    vmhd = atom("vmhd", ints(1, 0, 0))
    dinf = atom("dinf", atom("dref", ints(0, 1) + atom("url ", ints(1))))
    desc = atom("png ", ints(0, 1) + bytes(16) + struct.pack(">HH", width, height)
                + ints(72 << 16, 72 << 16, 0) + b"\x00\x01" + bytes(32) + b"\x00\x20\xff\xff")
    stbl = atom("stbl",
                atom("stsd", ints(0, 1) + desc) +
                atom("stts", ints(0, len(gaps)) + b"".join(ints(1, g) for g in gaps)) +
                atom("stsc", ints(0, 1, 1, 1, 1)) +
                atom("stsz", ints(0, 0, len(files), *sizes)) +
                atom("stco", ints(0, len(files), *offsets)))
    mdia = atom("mdia", mdhd + hdlr + atom("minf", vmhd + dinf + stbl))
    with output.open("xb") as target:
        target.write(ftyp + ints(sum(sizes) + 8) + b"mdat")
        for path in files:
            with path.open("rb") as src:
                shutil.copyfileobj(src, target)
        target.write(atom("moov", mvhd + atom("trak", tkhd + mdia)))
