"""Pure-Python CityHash64 implementation (Google CityHash, MIT algorithm).

Removes the runtime dependency on the native `cityhash` C extension so UE4
FName hashes work identically from source and inside frozen PyInstaller builds.
"""

from __future__ import annotations

import struct

_MASK64 = 0xFFFFFFFFFFFFFFFF
_K0 = 0xC3A5C85C97CB3127
_K1 = 0xB492B66FBE98F273
_K2 = 0x9AE16A3B2F90404F


def _u64(x: int) -> int:
    return x & _MASK64


def _rotr(val: int, shift: int) -> int:
    val &= _MASK64
    return val if shift == 0 else ((val >> shift) | (val << (64 - shift))) & _MASK64


def _shift_mix(val: int) -> int:
    val &= _MASK64
    return (val ^ (val >> 47)) & _MASK64


def _fetch64(data: bytes | bytearray | memoryview, off: int) -> int:
    return struct.unpack_from("<Q", data, off)[0]


def _fetch32(data: bytes | bytearray | memoryview, off: int) -> int:
    return struct.unpack_from("<I", data, off)[0]


_KMUL = 0x9DDFEA08EB382D69


def _hash_128_to_64(u: int, v: int) -> int:
    a = _u64((u ^ v) * _KMUL)
    a ^= a >> 47
    b = _u64((v ^ a) * _KMUL)
    b ^= b >> 47
    b = _u64(b * _KMUL)
    return b


def _hash_len_16(u: int, v: int, mul: int) -> int:
    a = _u64((u ^ v) * mul)
    a ^= a >> 47
    b = _u64((v ^ a) * mul)
    b ^= b >> 47
    b = _u64(b * mul)
    return b


def _hash_len_0_to_16(s: bytes | bytearray | memoryview, n: int) -> int:
    if n >= 8:
        mul = _u64(_K2 + n * 2)
        a = _u64(_fetch64(s, 0) + _K2)
        b = _fetch64(s, n - 8)
        c = _u64(_rotr(b, 37) * mul + a)
        d = _u64((_rotr(a, 25) + b) * mul)
        return _hash_len_16(c, d, mul)
    if n >= 4:
        mul = _u64(_K2 + n * 2)
        a = _fetch32(s, 0)
        return _hash_len_16(_u64(n + (a << 3)), _fetch32(s, n - 4), mul)
    if n > 0:
        a = s[0]
        b = s[n >> 1]
        c = s[n - 1]
        y = (a + (b << 8)) & 0xFFFFFFFF
        z = (n + (c << 2)) & 0xFFFFFFFF
        return _u64(_shift_mix(_u64(y * _K2) ^ _u64(z * _K0)) * _K2)
    return _K2


def _hash_len_17_to_32(s: bytes | bytearray | memoryview, n: int) -> int:
    mul = _u64(_K2 + n * 2)
    a = _u64(_fetch64(s, 0) * _K1)
    b = _fetch64(s, 8)
    c = _u64(_fetch64(s, n - 8) * mul)
    d = _u64(_fetch64(s, n - 16) * _K2)
    return _hash_len_16(
        _u64(_rotr(_u64(a + b), 43) + _rotr(c, 30) + d),
        _u64(a + _rotr(_u64(b + _K2), 18) + c),
        mul,
    )


def _weak_hash_len_32_with_seeds(
    w: int, x: int, y: int, z: int, a: int, b: int
) -> tuple[int, int]:
    a = _u64(a + w)
    b = _rotr(_u64(b + a + z), 21)
    c = a
    a = _u64(a + x + y)
    b = _u64(b + _rotr(a, 44))
    return _u64(a + z), _u64(b + c)


def _weak_hash_len_32_with_seeds_buf(
    s: bytes | bytearray | memoryview, off: int, a: int, b: int
) -> tuple[int, int]:
    return _weak_hash_len_32_with_seeds(
        _fetch64(s, off),
        _fetch64(s, off + 8),
        _fetch64(s, off + 16),
        _fetch64(s, off + 24),
        a,
        b,
    )


def _hash_len_33_to_64(s: bytes | bytearray | memoryview, n: int) -> int:
    mul = _u64(_K2 + n * 2)
    a = _u64(_fetch64(s, 0) * _K2)
    b = _fetch64(s, 8)
    c = _fetch64(s, n - 24)
    d = _fetch64(s, n - 32)
    e = _u64(_fetch64(s, 16) * _K2)
    f = _u64(_fetch64(s, 24) * 9)
    g = _fetch64(s, n - 8)
    h = _u64(_fetch64(s, n - 16) * mul)
    u = _u64(_rotr(_u64(a + g), 43) + (_rotr(b, 30) + c) * 9)
    v = _u64(((a + g) ^ d) + f + 1)
    w = _u64(struct.unpack("<Q", struct.pack(">Q", _u64(_u64(u + v) * mul)))[0] + h)
    x = _u64(_rotr(_u64(e + f), 42) + c)
    y = _u64((struct.unpack("<Q", struct.pack(">Q", _u64(_u64(v + w) * mul)))[0] + g) * mul)
    z = _u64(e + f + c)
    a = _u64(struct.unpack("<Q", struct.pack(">Q", _u64(_u64(x + z) * mul + y)))[0] + b)
    b = _u64(_shift_mix(_u64(_u64(z + a) * mul + d + h)) * mul)
    return _u64(b + x)


def cityhash64(data: bytes | bytearray | str) -> int:
    """Compute unsigned 64-bit CityHash64 matching the C `cityhash` package."""
    if isinstance(data, str):
        buf = data.encode("utf-8")
    else:
        buf = data
    n = len(buf)
    if n <= 16:
        return _hash_len_0_to_16(buf, n)
    if n <= 32:
        return _hash_len_17_to_32(buf, n)
    if n <= 64:
        return _hash_len_33_to_64(buf, n)

    x = _fetch64(buf, n - 40)
    y = _u64(_fetch64(buf, n - 16) + _fetch64(buf, n - 56))
    z = _hash_128_to_64(_u64(_fetch64(buf, n - 48) + n), _fetch64(buf, n - 24))
    v = _weak_hash_len_32_with_seeds_buf(buf, n - 64, n, z)
    w = _weak_hash_len_32_with_seeds_buf(buf, n - 32, _u64(y + _K1), x)
    x = _u64(x * _K1 + _fetch64(buf, 0))

    length = (n - 1) & ~63
    pos = 0
    while True:
        x = _u64(_rotr(_u64(x + y + v[0] + _fetch64(buf, pos + 8)), 37) * _K1)
        y = _u64(_rotr(_u64(y + v[1] + _fetch64(buf, pos + 48)), 42) * _K1)
        x ^= w[1]
        y = _u64(y + v[0] + _fetch64(buf, pos + 40))
        z = _u64(_rotr(_u64(z + w[0]), 33) * _K1)
        v = _weak_hash_len_32_with_seeds_buf(buf, pos, _u64(v[1] * _K1), _u64(x + w[0]))
        w = _weak_hash_len_32_with_seeds_buf(buf, pos + 32, _u64(z + w[1]), _u64(y + _fetch64(buf, pos + 16)))
        z, x = x, z
        pos += 64
        length -= 64
        if length == 0:
            break

    return _hash_128_to_64(
        _u64(_hash_128_to_64(v[0], w[0]) + _shift_mix(y) * _K1 + z),
        _u64(_hash_128_to_64(v[1], w[1]) + x),
    )
