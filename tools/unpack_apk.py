# -*- coding: utf-8 -*-
"""Unpack + decrypt the encrypted Lua/text assets of fzjh12.12.apk.

Container format (from jhserver.zip/fz_crypto.py):
    ASCII hex text -> unhexlify -> b"JHHU02" + AES-256-CBC(plaintext + '0'*pad)
    key = cbIhHHuYQIJ1JkwlLupIvNIvdQDfNxSF   iv = PcIQIZifRalhZ88n
The plaintext Lua in the APK uses CRLF; the shipped local package uses LF.

Usage:
    python unpack_apk.py <apk> <out_dir> [--list-only]
"""
import binascii
import os
import sys
import zipfile

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

IV = b'PcIQIZifRalhZ88n'
KEYS = {
    b'JHHU02': b'cbIhHHuYQIJ1JkwlLupIvNIvdQDfNxSF',
    b'FZJH03': b'52100396d57d106c434bbfec3893adc8',
    b'FZJH02': b'eb42cb65f5a811030770ca7e4a5b7e6f',
    b'FXXF03': b'eb42cb65f5a811030770ca7e4a5b7e6f',
}


def looks_encrypted(data):
    head = data[:64]
    if not head:
        return False
    try:
        raw = binascii.unhexlify(b''.join(head.split()))
    except (binascii.Error, ValueError):
        return False
    return raw[:6] in KEYS


def decrypt(raw):
    data = binascii.unhexlify(b''.join(raw.split()))
    magic, ct = data[:6], data[6:]
    key = KEYS[magic]
    dec = Cipher(algorithms.AES(key), modes.CBC(IV)).decryptor()
    pt = dec.update(ct) + dec.finalize()
    return magic, pt.rstrip(b'0')


def main():
    apk, out = sys.argv[1], sys.argv[2]
    list_only = '--list-only' in sys.argv
    z = zipfile.ZipFile(apk)
    n_ok = n_enc = 0
    bad = []
    for info in z.infolist():
        if info.is_dir():
            continue
        name = info.filename
        if not (name.endswith('.lua') or name.endswith('.luac') or name.endswith('.json')):
            continue
        data = z.read(name)
        if not looks_encrypted(data):
            continue
        n_enc += 1
        try:
            magic, pt = decrypt(data)
        except Exception as e:  # noqa: BLE001
            bad.append((name, repr(e)))
            continue
        n_ok += 1
        if not list_only:
            safe = name.replace('..', '_').lstrip('/')
            dst = os.path.join(out, safe)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, 'wb') as f:
                f.write(pt)
    print('encrypted-looking assets:', n_enc, 'decrypted:', n_ok, 'failed:', len(bad))
    for b in bad[:20]:
        print('  FAIL', b)


if __name__ == '__main__':
    main()
