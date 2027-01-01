"""Read the local UE4.27 IoStore and build a per-profile index and data tail."""
from hashlib import sha1
from pathlib import Path
import struct
import zlib

PREFIX = "Carrot4/Content/Carrot4/"
BASE = "Carrot4-Switch"
NONE = 0xffffffff


def little(data):
    return int.from_bytes(data, "little")


class Store:
    def __init__(self, romfs):
        self.paks = Path(romfs) / "Carrot4/Content/Paks"
        self.data = self.paks / (BASE + ".ucas")
        self.size = self.data.stat().st_size
        self.toc = toc = (self.paks / (BASE + ".utoc")).read_bytes()
        version, header, n, blocks, stride, methods, width, size, length = struct.unpack_from("<9I", toc, 16)
        if (toc[:16] != b"-==--==--==--==-" or (version, header, stride, methods, width, size, toc[80]) !=
                (2, 144, 12, 1, 32, 65536, 9)):
            raise ValueError("RomFS incompatible con el randomizador para Pikmin 4 v2.0.0.")
        self.n, self.blocks, self.block_size = n, blocks, size
        self.entries = header + n * 12
        self.start = self.entries + n * 10
        self.end = self.start + blocks * stride
        directory = self.end + methods * width
        self.meta = directory + length
        if toc[self.end:self.end+5] != b"Zlib\0" or len(toc) != self.meta + 33*n or toc[155] != 10:
            raise ValueError("Formato de paquetes incompatible.")
        self.files = self._paths(memoryview(toc)[directory:self.meta])

    @staticmethod
    def _paths(buf):
        offset = 0

        def read(fmt):
            nonlocal offset
            value = struct.unpack_from(fmt, buf, offset)
            offset += struct.calcsize(fmt)
            return value

        def name():
            nonlocal offset
            size, = read("<i")
            offset += size if size >= 0 else -2*size
            return bytes(buf[offset-size:offset-1]).decode() if size > 0 else bytes(
                buf[offset+2*size:offset-2]).decode("utf-16-le")

        if name() != "../../../":
            raise ValueError("Punto de montaje de Pikmin 4 desconocido.")
        dirs = [read("<4I") for _ in range(read("<I")[0])]
        files = [read("<3I") for _ in range(read("<I")[0])]
        names = [name() for _ in range(read("<I")[0])]
        output = {}
        stack = [(0, "")]
        while stack:
            node, parent = stack.pop()
            label, child, sibling, file = dirs[node]
            directory = parent + (names[label] + "/" if label != NONE else "")
            if sibling != NONE:
                stack.append((sibling, parent))
            if child != NONE:
                stack.append((child, directory))
            while file != NONE:
                label, file, idx = files[file]
                path = directory + names[label]
                if path.startswith(PREFIX):
                    output[path[len(PREFIX):]] = idx
        return output

    def bounds(self, idx):
        at = self.entries + 10*idx
        return tuple(int.from_bytes(self.toc[i:i+5], "big") for i in (at, at+5))

    def read(self, idx):
        offset, length = self.bounds(idx)
        chunk = bytearray()
        with self.data.open("rb") as stream:
            for block in range(offset // self.block_size, (offset+length-1) // self.block_size+1):
                i = self.start + block*12
                entry = self.toc[i:i+12]
                stream.seek(little(entry[:5]))
                data = stream.read(little(entry[5:8]))
                chunk.extend(zlib.decompress(data) if entry[11] else data)
        skip = offset % self.block_size
        chunk = chunk[skip:skip+length]
        meta = self.meta + 33*idx
        if len(chunk) != length or sha1(chunk).digest() != self.toc[meta:meta+20]:
            raise ValueError(f"El paquete {idx} no coincide con el índice instalado.")
        return chunk

    def write_patch(self, output, changes):
        """Point changed chunks at new blocks after the original UCAS, including package sizes."""
        toc = bytearray(self.toc)
        header = self.read(0)
        count, = struct.unpack_from("<I", header, 8)
        if header[:8] != toc[56:64] or little(header[28:32]) != count:
            raise ValueError("Cabecera de paquetes incompatible.")
        entries = {bytes(header[p:p+8]): 36 + 8*count + 32*i
                   for i, p in enumerate(range(32, 32 + 8*count, 8))}
        blocks = bytearray()
        with (output / "maps.ucas").open("wb") as stream:
            def put(idx, data):
                start = (self.blocks + len(blocks)//12) * self.block_size
                pos = self.entries + idx*10
                toc[pos:pos+10] = start.to_bytes(5, "big") + len(data).to_bytes(5, "big")
                meta = self.meta + 33*idx
                toc[meta:meta+33] = sha1(data).digest() + bytes(12) + b"\x01"
                for offset in range(0, len(data), self.block_size):
                    raw = data[offset:offset+self.block_size]
                    encoded = zlib.compress(raw, 3)
                    method = int(len(encoded) < len(raw))
                    if not method:
                        encoded = raw
                    blocks.extend((self.size + stream.tell()).to_bytes(5, "little"))
                    blocks.extend(len(encoded).to_bytes(3, "little"))
                    blocks.extend(len(raw).to_bytes(3, "little"))
                    blocks.append(method)
                    stream.write(encoded)
                    stream.write(bytes(-len(encoded) % 16))

            for path, data in changes:
                idx = self.files[path]
                pos = 144 + idx*12
                entry = entries[bytes(toc[pos:pos+8])]
                old_len = self.bounds(idx)[1]
                export_count = little(header[entry+8:entry+12])
                if (toc[pos+11] != 2 or little(header[entry:entry+8]) != old_len
                        or (export_count != 1 and len(data) != old_len)):
                    raise ValueError(f"Paquete incompatible con el randomizador ({path}).")
                struct.pack_into("<Q", header, entry, len(data))
                put(idx, data)
            put(0, header)
            stream.write(bytes(-(self.size+stream.tell()) % self.block_size))
        struct.pack_into("<I", toc, 28, self.blocks + len(blocks)//12)
        toc[self.end:self.end] = blocks
        (output / "maps.utoc").write_bytes(toc)
