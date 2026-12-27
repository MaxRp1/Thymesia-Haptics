"""Read UE 4.27 Kismet tokens used in AttackTarget. Translate archive to VM addresses."""

import struct

from .pak import Reader


class VM:
    def __init__(self, body, ns):
        self.ns = ns
        self.r = Reader(body)
        self.pc = 0
        self.instructions = {}
        self.dest = []
        self.skips = []
        self.expressions = {}
        while self.r.tell() < len(body):
            ip = self.pc
            expr = self.expr()
            self.instructions[ip] = (expr, self.pc)
        assert expr == (83,)
        assert all(t in self.instructions for t in self.dest), (
            self.pc,
            [t for t in self.dest if t not in self.instructions],
            list(self.instructions)[-45:],
        )

    def take(self, n, vm=None):
        raw = self.r.read(n)
        assert len(raw) == n
        self.pc += n if vm is None else vm
        return raw

    def num(self, n=4, size=None):
        return int.from_bytes(self.take(n, size), "little", signed=n == 4)

    def prop(self):
        n = self.num(4, 0)
        assert n in (0, 1)
        v = [self.name(0) for _ in range(n)]
        return (self.num(4, 8), *v)

    def name(self, size=12):
        return (self.ns[self.num(4, size)], self.num(4, 0))

    def target(self):
        x = self.num()
        self.dest.append(x)
        return x

    def expr(self):
        start = self.pc
        pos = self.r.tell()
        op = self.num(1)
        seq = [op]
        if op in (0, 1, 72):
            seq.append(self.prop())
        else:
            if op in (11, 22, 23, 37, 38, 39, 40, 42, 45, 48, 77, 83):
                pass
            elif op in (4, 79, 81):
                seq.append(self.expr())
            elif op in (6, 76):
                seq.append(self.target())
            elif op == 7:
                seq.extend([self.target(), self.expr()])
            elif op == 100:
                seq.extend([self.prop(), self.expr()])
            elif op == 15:
                seq.extend([self.prop(), self.expr(), self.expr()])
            elif op in (20, 95, 96):
                seq.extend([self.expr(), self.expr()])
            elif op in (25, 26):
                seq.append(self.expr())
                skip = self.num()
                seq.append(self.prop())
                at = self.pc
                seq.append(self.expr())
                assert self.pc - at == skip, (pos, at, skip, self.pc - at)
            elif op in (27, 28, 69, 70, 99, 104):
                seq.append(self.name() if op in (27, 69) else self.num(4, 8))
                if op == 99:
                    seq.append(self.expr())
                while True:
                    item = self.expr()
                    if item == (22,):
                        break
                    seq.append(item)
            elif op == 41:
                assert self.num(1) == 2 and self.num(1) == 31
                seq.append(
                    self.take(
                        self.r.getvalue().index(bytes(1), self.r.tell())
                        - self.r.tell()
                        + 1
                    )[:-1].decode("ascii")
                )
            elif op == 29:
                seq.append(self.num())
            elif op == 30:
                seq.append(struct.unpack("<f", self.take(4))[0])
            elif op == 32:
                seq.append(self.num(4, 8))
            elif op == 33:
                seq.append(self.name())
            elif op in (34, 35):
                seq.append(self.take(12))
            elif op in (36, 44):
                seq.append(self.num(1))
            elif op in (46, 54, 82, 84, 85):
                seq.extend([self.num(4, 8), self.expr()])
            elif op == 66:
                seq.extend([self.prop(), self.expr()])
            elif op == 56:
                seq.extend([self.num(1), self.expr()])
            elif op == 105:
                count = self.num(2)
                stop = self.num()
                seq.append(self.expr())
                for j in range(count):
                    seq.append(self.expr())
                    nxt = self.num()
                    seq.append(self.expr())
                    assert self.pc == nxt
                seq.append(self.expr())
                assert self.pc == stop
            else:
                raise ValueError(
                    (pos, start, hex(op), self.r.getvalue()[pos : pos + 20].hex())
                )
        self.expressions[start] = (pos, self.pc, tuple(seq))
        return tuple(seq)
