#!/usr/bin/env python3
"""Reproduce the Ginna test image from the two recovery images used to build it."""

import argparse
import hashlib
from pathlib import Path
import struct


PAGE_SIZE = 2048
MAGIC = b"ANDROID!"
HEADER_SIZE = 1660
ID_OFFSET = 576
DTBO_OFFSET = 1632
DTB_SIZE_OFFSET = 1648


def align(size):
    return (size + PAGE_SIZE - 1) // PAGE_SIZE * PAGE_SIZE


def image_id(sections):
    sha = hashlib.sha1()
    # TeamWin counts the empty second-stage and legacy DT sections in this ID.
    kernel, ramdisk, overlay, dtb = sections
    for section in (kernel, ramdisk, b"", b"", overlay, dtb):
        sha.update(section)
        sha.update(struct.pack("<I", len(section)))
    return sha.digest().ljust(32, b"\0")


def unpack(data):
    if len(data) < PAGE_SIZE or data[:8] != MAGIC:
        raise ValueError("expected an Android boot image")
    kernel, _, ramdisk, _, second, _, _, page, version, _ = struct.unpack_from(
        "<10I", data, 8
    )
    overlay, overlay_offset, header_size, dtb, _ = struct.unpack_from(
        "<IQIIQ", data, DTBO_OFFSET
    )
    if (second, page, version, header_size) != (0, PAGE_SIZE, 2, HEADER_SIZE):
        raise ValueError("expected the Ginna v2 layout with a 2048-byte page")
    sizes = kernel, ramdisk, overlay, dtb
    if not all(sizes):
        raise ValueError("expected a kernel, ramdisk, recovery DTBO, and base DTB")
    if overlay_offset != page + align(kernel) + align(ramdisk):
        raise ValueError("unexpected recovery DTBO offset")
    if len(data) != page + sum(map(align, sizes)):
        raise ValueError("unexpected image length or trailer")

    offset = page
    sections = []
    for size in sizes:
        sections.append(data[offset : offset + size])
        offset += align(size)
    if data[ID_OFFSET : ID_OFFSET + 32] != image_id(sections):
        raise ValueError("TeamWin boot image ID does not match its sections")
    return tuple(sections)


def pack(template, sections):
    kernel, ramdisk, overlay, dtb = sections
    header = bytearray(template[:PAGE_SIZE])
    struct.pack_into("<I", header, 8, len(kernel))
    struct.pack_into("<I", header, 16, len(ramdisk))
    struct.pack_into(
        "<IQ", header, DTBO_OFFSET, len(overlay),
        PAGE_SIZE + align(len(kernel)) + align(len(ramdisk)),
    )
    struct.pack_into("<I", header, DTB_SIZE_OFFSET, len(dtb))
    header[ID_OFFSET : ID_OFFSET + 32] = image_id(sections)
    return bytes(header) + b"".join(
        section.ljust(align(len(section)), b"\0") for section in sections
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True, help="working TeamWin image")
    parser.add_argument("--built", type=Path, required=True, help="source-built recovery")
    parser.add_argument("--out", type=Path, required=True, help="new test image path")
    args = parser.parse_args()

    try:
        base = args.base.read_bytes()
        built = args.built.read_bytes()
        base_sections = unpack(base)
        built_sections = unpack(built)
        if pack(base, base_sections) != base or pack(built, built_sections) != built:
            raise ValueError("input could not be repacked byte for byte")
        if pack(base, built_sections) != built or built_sections[-1] != base_sections[-1]:
            raise ValueError("boot settings or base DTB differ between the inputs")
        mixed_sections = (built_sections[0], *base_sections[1:])
        result = pack(base, mixed_sections)
        if unpack(result) != mixed_sections:
            raise ValueError("output section validation failed")
        with args.out.open("xb") as output:
            output.write(result)
    except (OSError, ValueError) as error:
        parser.exit(1, f"repack: {error}\n")

    print(f"{hashlib.sha256(result).hexdigest()}  {args.out}")


if __name__ == "__main__":
    main()
