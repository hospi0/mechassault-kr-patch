# -*- coding: utf-8 -*-
r"""엑스박스 램 덤프(물리 128MB) → 가상 주소 읽기 (2026-12-15). 페이지 디렉터리 = 물리 0xF000(엑스박스 고정)
  from xmem import Mem; m = Mem('work/ram_7.bin'); m.read(0x10000, 0x200)"""
import struct


class Mem:
    def __init__(self, path, pd=0xF000):
        self.r = open(path, 'rb').read(); self.pd = pd

    def phys(self, va):
        pde = struct.unpack_from('<I', self.r, self.pd + 4 * (va >> 22))[0]
        if not pde & 1: return None
        if pde & 0x80: return (pde & 0xFFC00000) | (va & 0x3FFFFF)
        pt = pde & 0xFFFFF000
        if pt + 4096 > len(self.r): return None
        pte = struct.unpack_from('<I', self.r, pt + 4 * ((va >> 12) & 0x3FF))[0]
        if not pte & 1: return None
        return (pte & 0xFFFFF000) | (va & 0xFFF)

    def read(self, va, n):
        out = bytearray()
        while n > 0:
            k = min(n, 4096 - (va & 0xFFF)); pa = self.phys(va)
            out += self.r[pa:pa + k] if pa is not None and pa + k <= len(self.r) else bytes(k)
            va += k; n -= k
        return bytes(out)

    def u32(self, va): return struct.unpack('<I', self.read(va, 4))[0]
