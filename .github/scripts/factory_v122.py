#!/usr/bin/env python3
"""Construct a clean factory image with the exact published V1.1.22 OTA application."""
import argparse, hashlib, struct
from pathlib import Path
from web_factory import validate, APP_OFFSET, SLOT_SIZE, MAX_FLASH

def require(condition, message):
    if not condition:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def image_end(data):
    require(len(data) >= 24 and data[0] == 0xe9 and 1 <= data[1] <= 16, 'Invalid ESP image header')
    require(data[12:14] == b'\x05\x00', 'Not ESP32-C3')
    pos = 24
    checksum = 0xef
    for _ in range(data[1]):
        require(pos + 8 <= len(data), 'Truncated segment header')
        addr, size = struct.unpack_from('<II', data, pos)
        pos += 8
        require(size <= len(data) - pos, 'Truncated segment payload')
        for byte in data[pos:pos+size]:
            checksum ^= byte
        pos += size
    end = (pos | 15) + 1
    require(end <= len(data) and data[end-1] == checksum, 'ESP image checksum mismatch')
    require(data[23] == 1, 'Expected appended SHA-256')
    require(end + 32 <= len(data) and data[end:end+32] == hashlib.sha256(data[:end]).digest(), 'ESP image SHA-256 mismatch')
    return end + 32

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('template', type=Path)
    p.add_argument('ota', type=Path)
    p.add_argument('output', type=Path)
    a = p.parse_args()
    base = a.template.read_bytes()
    app = a.ota.read_bytes()
    require(len(base) == MAX_FLASH, 'Wrong template flash size')
    require(sha(base) == '71edbb5c0732b77fe411f5f97656cde119e487950c2a151317ac8b6612902408', 'Unexpected template digest')
    require(len(app) == 1903936 and sha(app) == '261aa2f1ef05c2c9ac23231371e40725d7a0278fcaf6e0bec1b0fb139091ea44', 'Unexpected original OTA digest')
    validate(base, 'V1.1.21')
    parts = []
    pos = 0x8000
    while base[pos:pos+2] == b'\xaa\x50' and pos < 0x8c00:
        typ, sub, off, size = struct.unpack_from('<BBII', base, pos+2)
        require(size > 0 and off+size <= MAX_FLASH, 'Invalid partition bounds')
        parts.append((typ, sub, off, size))
        pos += 32
    require(base[pos:pos+2] == b'\xeb\xeb' and base[pos+16:pos+32] == hashlib.md5(base[0x8000:pos]).digest(), 'Partition table MD5 mismatch')
    spans = sorted((off, off+size) for _,_,off,size in parts)
    require(all(x[1] <= y[0] for x,y in zip(spans, spans[1:])), 'Overlapping partitions')
    require((0,0x10,APP_OFFSET,SLOT_SIZE) in parts and (0,0x11,APP_OFFSET+SLOT_SIZE,SLOT_SIZE) in parts, 'Unexpected OTA offsets')
    require(any(t==1 and s==0 and o==0xe000 and n==0x2000 for t,s,o,n in parts), 'Unexpected OTA metadata partition')
    # Preserve the published bootloader, partition table and initialized boot_app0 exactly.
    old_slot = base[APP_OFFSET:APP_OFFSET+SLOT_SIZE]
    old_end = image_end(old_slot)
    new_end = image_end(app)
    require(all(x in (0xff,0) for x in app[new_end:]), 'Unexpected trailing OTA data')
    require(all(x in (0xff,0) for x in old_slot[old_end:]), 'Unexpected trailing template data')
    require(app[2:4] == old_slot[2:4], 'Flash mode/size/speed differ from template')
    require(len(app) <= SLOT_SIZE, 'OTA does not fit')
    require(all(b==255 for b in base[APP_OFFSET+SLOT_SIZE:]), 'Template contains unexpected data beyond first app slot')
    image = base[:APP_OFFSET] + app + b'\xff'*(SLOT_SIZE-len(app)) + base[APP_OFFSET+SLOT_SIZE:]
    require(len(image) == MAX_FLASH, 'Wrong output size')
    require(image[:APP_OFFSET] == base[:APP_OFFSET] and image[APP_OFFSET+SLOT_SIZE:] == base[APP_OFFSET+SLOT_SIZE:], 'Non-app bytes modified')
    require(sha(image[APP_OFFSET:APP_OFFSET+len(app)]) == sha(app), 'Original OTA bytes altered')
    require(image_end(image[APP_OFFSET:APP_OFFSET+SLOT_SIZE]) == new_end, 'Final image checksum invalid')
    print(validate(image, 'V1.1.22', app))
    a.output.write_bytes(image)
    print('PASS: original OTA preserved byte-for-byte; ESP image checksum, appended SHA-256, partition MD5, offsets and flash configuration verified')
    print('OTA SHA256:', sha(app))
    print('Factory SHA256:', sha(image))
    print('Hardware boot test not performed.')

if __name__ == '__main__':
    main()
