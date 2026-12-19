# -*- coding: utf-8 -*-
"""Minimal Android binary XML (AXML) parser -> nested dict / printable tree.

Purely stdlib. Used to decode AndroidManifest.xml straight out of the APK.
"""
import struct

RES_STRING_POOL = 0x0001
RES_XML = 0x0003
RES_XML_START_NAMESPACE = 0x0100
RES_XML_END_NAMESPACE = 0x0101
RES_XML_START_ELEMENT = 0x0102
RES_XML_END_ELEMENT = 0x0103
RES_XML_CDATA = 0x0104
RES_XML_RESOURCE_MAP = 0x0180

# common android attr type ids
TYPE_STRING = 0x03
TYPE_NULL = 0x00
TYPE_INT_DEC = 0x10
TYPE_INT_HEX = 0x11
TYPE_INT_BOOLEAN = 0x12
TYPE_INT_COLOR = 0x1C
TYPE_REFERENCE = 0x01
TYPE_ATTRIBUTE = 0x02
TYPE_FLOAT = 0x04


def _read_utf8_len8(buf, off):
    ln = buf[off]
    off += 1
    if ln & 0x80:
        ln = ((ln & 0x7F) << 8) | buf[off]
        off += 1
    return ln, off


def _read_utf16_len(buf, off):
    ln = struct.unpack_from('<H', buf, off)[0]
    off += 2
    if ln & 0x8000:
        ln = ((ln & 0x7FFF) << 16) | struct.unpack_from('<H', buf, off)[0]
        off += 2
    return ln, off


def parse_string_pool(buf, off, header_size):
    chunk_type, chunk_hsize, chunk_size, string_count, style_count, flags, strings_start, styles_start = struct.unpack_from('<HHIIIIII', buf, off)
    is_utf8 = bool(flags & (1 << 8))
    offsets = struct.unpack_from('<%dI' % string_count, buf, off + header_size)
    strings = []
    for so in offsets:
        p = off + strings_start + so
        if is_utf8:
            _, p = _read_utf8_len8(buf, p)  # char count
            ln, p = _read_utf8_len8(buf, p)  # byte count
            s = buf[p:p + ln]
            strings.append(s.decode('utf-8', 'replace'))
        else:
            ln, p = _read_utf16_len(buf, p)
            strings.append(buf[p:p + ln * 2].decode('utf-16-le', 'replace'))
    return strings


class Element(object):
    def __init__(self, name, attrs):
        self.name = name
        self.attrs = attrs  # list of (ns, name, raw_value, value)
        self.children = []
        self.text = None

    def get(self, name, default=None):
        for _, n, _, v in self.attrs:
            if n == name:
                return v
        return default

    def find(self, path):
        """path like 'application/activity' (all matches)."""
        parts = path.split('/')
        cur = [self]
        for part in parts:
            nxt = []
            for c in cur:
                for ch in c.children:
                    if ch.name == part:
                        nxt.append(ch)
            cur = nxt
        return cur


def parse_axml(data):
    if struct.unpack_from('<H', data, 0)[0] != RES_XML:
        raise ValueError('not AXML')
    total = struct.unpack_from('<I', data, 4)[0]
    pos = struct.unpack_from('<H', data, 2)[0]
    strings = []
    res_map = []
    root = Element('#document', [])
    stack = [root]
    while pos < total:
        ctype, hsize, csize = struct.unpack_from('<HHI', data, pos)
        if csize == 0:
            break
        if ctype == RES_STRING_POOL:
            strings = parse_string_pool(data, pos, hsize)
        elif ctype == RES_XML_RESOURCE_MAP:
            n = (csize - hsize) // 4
            res_map = list(struct.unpack_from('<%dI' % n, data, pos + hsize))
        elif ctype == RES_XML_START_ELEMENT:
            ns_idx, name_idx = struct.unpack_from('<II', data, pos + 16)
            attr_start, attr_size, attr_count = struct.unpack_from('<HHH', data, pos + 24)
            attrs = []
            ap = pos + 16 + attr_start
            for _ in range(attr_count):
                a_ns, a_name, a_raw = struct.unpack_from('<III', data, ap)
                v_type = data[ap + 15]
                v_data = struct.unpack_from('<I', data, ap + 16)[0]
                raw = strings[a_raw] if a_raw != 0xFFFFFFFF and a_raw < len(strings) else None
                name = strings[a_name] if a_name < len(strings) else ''
                ns = strings[a_ns] if a_ns != 0xFFFFFFFF and a_ns < len(strings) else ''
                if v_type == TYPE_STRING:
                    val = strings[v_data] if v_data < len(strings) else ''
                elif v_type == TYPE_INT_BOOLEAN:
                    val = v_data != 0
                elif v_type == TYPE_INT_HEX:
                    val = hex(v_data)
                elif v_type == TYPE_INT_DEC:
                    val = v_data if v_data < 0x80000000 else v_data - 0x100000000
                elif v_type == TYPE_REFERENCE:
                    val = '@ref/0x%08x' % v_data
                elif v_type == TYPE_ATTRIBUTE:
                    val = '?attr/0x%08x' % v_data
                elif v_type == TYPE_FLOAT:
                    val = struct.unpack('<f', struct.pack('<I', v_data))[0]
                elif v_type == TYPE_NULL:
                    val = raw
                else:
                    val = raw if raw is not None else v_data
                attrs.append((ns, name, raw, val))
                ap += attr_size or 20
            el = Element(strings[name_idx], attrs)
            stack[-1].children.append(el)
            stack.append(el)
        elif ctype == RES_XML_END_ELEMENT:
            if len(stack) > 1:
                stack.pop()
        elif ctype == RES_XML_CDATA:
            txt_idx = struct.unpack_from('<I', data, pos + 16)[0]
            if len(stack) > 1:
                stack[-1].text = strings[txt_idx]
        pos += csize
    return root


def dump(el, indent=0):
    out = []
    a = ' '.join('%s="%s"' % (n, v) for _, n, _, v in el.attrs if n not in ('debug',))
    out.append('%s<%s %s>' % ('  ' * indent, el.name, a))
    for c in el.children:
        out.extend(dump(c, indent + 1))
    return out


if __name__ == '__main__':
    import sys
    root = parse_axml(open(sys.argv[1], 'rb').read())
    print('\n'.join(dump(root)))
