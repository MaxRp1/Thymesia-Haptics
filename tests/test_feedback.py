import copy
import unittest
from unittest.mock import patch

from src.contacts import Code
from src.pak import i32
from src.profiles import config, profiles
from src.regression import simulate
from src.sequence import Emit
from src.vm import VM


class SyntheticTests(unittest.TestCase):
    def test_campaign_defaults(self):
        self.assertEqual(config()["parry"], [0.4, 1, 85])
        self.assertEqual(profiles()["pena"], [0.35, 0.6, 110])
        self.assertEqual(
            [
                profiles()[p]["impacto"][2] + profiles()[p]["intervalo_ms"]
                for p in ["comum", "chefe"]
            ],
            [360, 475],
        )

    def test_disable_and_invalid_profiles(self):
        data = profiles()
        for muted in [["pena"], ["comum.eco"], ["chefe"]]:
            with patch(
                "src.profiles.loadjson",
                return_value={**copy.deepcopy(data), "desativados": muted},
            ):
                actual = profiles()
                event = {
                    "pena": actual["pena"],
                    "comum.eco": actual["comum"]["eco"],
                    "chefe": actual["chefe"]["impacto"],
                }
                self.assertEqual(event[muted[0]][:2], [0, 0])
        for invalid in [[-1, 1, 30], [True, 0.3, 90], [1, 1, 0], [1, 2, 10]]:
            with (
                patch(
                    "src.profiles.loadjson",
                    return_value={**data, "desativados": [], "pena": invalid},
                ),
                self.assertRaises(AssertionError),
            ):
                profiles()

    def test_invalid_jump(self):
        with self.assertRaises(AssertionError):
            VM(b"\x06" + i32(2) + b"\x53", [])

    def test_jump_relocation(self):
        c = Code()
        c.start = c.pc = 0
        c.jump("stop", 6)
        c.mark("stop")
        raw, _ = c.done()
        self.assertEqual(VM(raw + b"\x53", []).dest, [5])

    def test_synthetic_feedback_call(self):
        class Fake:
            def __init__(self):
                self.ns = []

            def name(self, s):
                if s not in self.ns:
                    self.ns.append(s)
                return i32(self.ns.index(s)) + i32(0)

        for event in ([0.35, 0.6, 110], [0, 0, 110]):
            a = Fake()
            g = Emit(a, 68, 0)
            g.pulse(event)
            raw, _ = g.finish()
            vm = VM(raw + b"\x04\x0b\x53", a.ns)
            for manager in [True, False]:
                result = simulate(vm, True, True, True, True, manager, [], 0, 0, pc=0)
                self.assertEqual(
                    result, [(0.35, 0.6, 0.11)] if manager and event[0] else []
                )

    def test_deadlines_fire_once_or_expire(self):
        from src.profiles import DUE
        from src.sequence import emit_deadlines

        class SyntheticAsset:
            def __init__(self):
                self.ns = []

            def name(self, name):
                if name not in self.ns:
                    self.ns.append(name)
                return i32(self.ns.index(name)) + i32(0)

        asset = SyntheticAsset()
        code = Emit(asset, 32, 0, clock=-481)
        emit_deadlines(code, profiles())
        raw, _ = code.finish()
        vm = VM(raw + bytes([4, 11, 83]), asset.ns)
        for key, pulse in zip(DUE, [(0.85, 0.25, 0.2), (1, 0.45, 0.28)]):
            state = {key: 1.0}

            def tick(now, state=state):
                return simulate(
                    vm,
                    True,
                    True,
                    True,
                    True,
                    True,
                    [],
                    0,
                    0,
                    state=state,
                    pc=0,
                    now=now,
                )

            self.assertEqual(tick(0.99), [])
            self.assertEqual(tick(1.01), [pulse])
            self.assertEqual(tick(1.03), [])
            state[key] = 2.0
            self.assertEqual(tick(2.5), [])
            self.assertEqual(state[key], 0)
