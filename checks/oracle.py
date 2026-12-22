"""Independent, byte-for-byte reference model for Breakwater/CONTRACT.md.

Run with Python 3 for self-tests. Each (name, events) from traces() starts
with a fresh Station. The tab key and space are literal characters.
"""

from random import Random
import unittest


class Job:
    def __init__(self, length, notes, awake=True, phase=0):
        self.length = length
        self.notes = list(notes)
        self.awake = awake
        self.phase = phase

    def encode(self):
        return bytes([self.awake, self.length - 1, self.phase] + self.notes)


class Station:
    def __init__(self):
        self.focus = self.cursor = self.playing = 0
        self.period = 5
        self.elapsed = self.next_job = self.grant = self.pitch = 0
        self.quiet = self.view = 0
        self.jobs = [
            Job(8, [1, 0, 3, 0, 5, 0, 7, 0]),
            Job(7, [0, 5, 0, 3, 0, 6, 0, 2]),
            Job(5, [3, 0, 2, 0, 1, 0, 0, 0]),
        ]
        self.slot = self.state()

    def state(self):
        header = bytes([self.focus, self.cursor, self.playing, self.period,
                        self.elapsed, self.next_job, self.grant, self.pitch,
                        self.quiet, self.view])
        return header + b"".join(job.encode() for job in self.jobs)

    def _restore(self):
        (self.focus, self.cursor, self.playing, self.period, self.elapsed,
         self.next_job, self.grant, self.pitch, self.quiet, self.view) = self.slot[:10]
        self.jobs = [
            Job(self.slot[i + 1] + 1, self.slot[i + 3:i + 11],
                self.slot[i], self.slot[i + 2])
            for i in (10, 21, 32)
        ]

    def _arbitrate(self):
        self.grant = self.pitch = 0
        for delta in range(3):
            index = (self.next_job + delta) % 3
            job = self.jobs[index]
            if job.awake and job.notes[job.phase]:
                self.grant = index + 1
                self.pitch = job.notes[job.phase]
                self.next_job = (index + 1) % 3
                break

    def _advance(self):
        self.elapsed = 0
        for job in self.jobs:
            if job.awake:
                job.phase = (job.phase + 1) % job.length
        self._arbitrate()

    def step(self, char):
        """Consume exactly one event and return the display vector."""
        if not isinstance(char, str) or len(char) != 1:
            raise ValueError("expected one event character")
        job = self.jobs[self.focus]
        if char in "123":
            self.focus = int(char) - 1
        elif char == "\t":
            self.focus = (self.focus + 1) % 3
        elif char in "ad":
            self.cursor = (self.cursor + (1 if char == "d" else -1)) % 8
        elif char in "ws":
            delta = 1 if char == "w" else -1
            job.notes[self.cursor] = (job.notes[self.cursor] + delta) % 8
        elif char == "x":
            job.notes[self.cursor] = 0
        elif char == "m":
            job.awake = not job.awake
        elif char == "l":
            job.length = 3 if job.length == 8 else job.length + 1
            job.phase = 0
        elif char == "t":
            self.period = 2 if self.period == 7 else self.period + 1
            self.elapsed = 0
        elif char == "q":
            self.quiet = not self.quiet
        elif char == "v":
            self.view = not self.view
        elif char == " ":
            self.playing = not self.playing
            self.elapsed = 0
            if self.playing:
                self._arbitrate()
        elif char == "@":
            if self.playing:
                self.elapsed += 1
                if self.elapsed == self.period:
                    self._advance()
        elif char == "n":
            self._advance()
        elif char == "b":
            self.slot = self.state()
        elif char == "r":
            self._restore()
        return self.state()


# Rewrite all 24 notes, leaving the cursor at zero. Every job is ready on
# every phase, and the selected pitch identifies its owner unambiguously.
CHORD = "".join(str(k) + ("x" + "w" * k + "d") * 8 for k in (1, 2, 3))


def traces():
    """Deterministic named event strings, with a reset between strings."""
    yield "navigation", "aadd" + "d" * 8 + "a" * 8 + "123\t\t\t2\t1\t3"
    yield "edit-wrap", "3axsw" + "w" * 8 + "s" * 9 + "d2axw1dsx"
    yield "hidden-slot", "3axwddll" + "n" * 9 + "l" + "n" * 9
    yield "unknown", "z04?WQ@ r@@zZ09!@n?br"
    yield "paused-manual", "@@@n@@nnn@@" + "n" * 280
    yield "start-stop", " @@@ @@@@@@  @@@@n@@ @@@  n  "
    yield "sleep-resume", " nn1mnn2mnn3mn@@@@@1mn2mn3mn"
    yield "sleep-length", "nnnnnn2mlnnlllnnmnnnnn"
    yield "midbeat", " @@xmsvql@@@2mxq@@@@@qvn  "
    yield "mute-latch", "q @qq@@q@@q@@@ @qnnq @@@@@qq"
    yield "rewind-boot", "r @@@3awmvqt2ldnrrnrr"
    yield "rewind-live", " @@@@1xm3avqwlb@nnnn 2ttllmmqvrr@r@r n"
    yield "overwrite-slot", "nbnrb @q2awmb@3ltxnvr@rbnnrr"
    yield "round-robin", CHORD + " " + "n" * 84
    yield "restart-priority", CHORD + " " * 19
    yield "all-asleep", CHORD + " 1m2m3mnnn2mn3mn1mn"
    clear = "".join(digit + "xd" * 8 for digit in "123")
    yield "all-rest", CHORD + " " + clear + "n  1dw2dw  "
    yield "period-boundaries", " " + "".join(
        "@" * (p - 1) + "@" * p + "@t" for p in (5, 6, 7, 2, 3, 4)
    )
    yield "tempo-cancel", " @@@@t@@@@@t@@@@@@t@t@@t@@@t@@@@n@"
    yield "length-boundaries", "".join(
        digit + ("n" * 9 + "l") * 6 for digit in "123"
    )
    # All eight readiness masks at each possible value of next. Start on
    # phase zero and stop before putting selected jobs to sleep.
    for start in range(3):
        prefix = CHORD + "  " * start
        for mask in range(8):
            sleep = "".join(str(j + 1) + "m" for j in range(3)
                            if not mask & (1 << j))
            yield f"ready-{start}-{mask}", prefix + sleep + " nnn"
    rng = Random(0xB4EA)
    alphabet = "@@@@@@@@@@@@    nnnn123\taaddwwssxmmlttqqvbbrrz?"
    yield "random-3000", "".join(rng.choice(alphabet) for _ in range(3000))


class ContractTests(unittest.TestCase):
    def replay(self, events):
        station = Station()
        for char in events:
            station.step(char)
        return station

    def test_initial_bytes(self):
        initial = bytes(map(int, "0005000000" "17010305070" "16005030602" "14030201000"))
        station = Station()
        self.assertEqual(station.state(), initial)
        self.assertEqual(station.slot, initial)
        self.assertEqual(self.replay(" nn3ddswqvmlltr").state(), initial)

    def test_different_lengths(self):
        station = Station()
        # Hand-calculated first ten grants, including two job wraps.
        for char, expected in zip(" " + "n" * 9,
                                  ("111", "225", "032", "223", "031",
                                   "226", "117", "032", "111", "031")):
            self.assertEqual(station.step(char)[5:8], bytes(map(int, expected)))
        self.assertEqual(station.state()[12::11], bytes([1, 2, 4]))

    def test_mute_and_suspension(self):
        station = self.replay(" @@xmqv@@")
        self.assertEqual(station.state()[:10], bytes([0, 0, 1, 5, 4, 1, 1, 1, 1, 1]))
        frame = station.step("@")
        self.assertEqual(frame[4:10], bytes([0, 2, 2, 5, 1, 1]))
        self.assertEqual(frame[12::11], bytes([0, 1, 1]))
        paused = station.step(" ")
        self.assertEqual(paused[2:8], bytes([0, 5, 0, 2, 2, 5]))
        self.assertEqual(station.step("@"), paused)
        self.assertEqual(station.step("q"), paused[:8] + bytes([0]) + paused[9:])

    def test_periods(self):
        station = self.replay(" ")
        for period in (5, 6, 7, 2, 3, 4):
            self.assertEqual(station.state()[3:5], bytes([period, 0]))
            phase = station.state()[12]
            for elapsed in range(1, period):
                frame = station.step("@")
                self.assertEqual(frame[4], elapsed)
                self.assertEqual(frame[12], phase)
            frame = station.step("@")
            self.assertEqual(frame[4], 0)
            self.assertEqual(frame[12], phase + 1)
            station.step("@")
            self.assertEqual(station.step("t")[4], 0)
        self.assertEqual(station.state()[3], 5)

    def test_hidden_note(self):
        station = self.replay("1m2m3axsn")
        self.assertEqual(station.state()[-1], 7)
        self.assertEqual(station.state()[6:8], bytes(2))
        for char in "lll" + "n" * 7:
            frame = station.step(char)
        self.assertEqual(frame[6:8], bytes([3, 7]))
        self.assertEqual(station.step("n")[6:8], bytes([3, 3]))

    def test_save_restore(self):
        station = self.replay(" @@@@1xm3avqwl")
        saved = station.state()
        station.step("b")
        tick = station.step("@")
        for char in "nn 2ttllmmqv":
            station.step(char)
        self.assertEqual(station.slot, saved)
        self.assertEqual(station.step("r"), saved)
        self.assertEqual(station.step("@"), tick)
        self.assertEqual(station.step("r"), saved)
        self.assertEqual(station.step("n"), tick)
        self.assertEqual(station.step("b"), tick)
        self.assertEqual(station.slot, tick)

    def test_competition(self):
        station = self.replay(CHORD)
        for i in range(90):
            frame = station.step(" " if i == 0 else "n")
            self.assertEqual(frame[5:8], bytes([(i + 1) % 3, i % 3 + 1, i % 3 + 1]))
        station = self.replay(CHORD + " 1m2m3mnnn")
        self.assertEqual(station.state()[5:8], bytes([1, 0, 0]))
        for char in "1m3mn":
            frame = station.step(char)
        self.assertEqual(frame[5:8], bytes([0, 3, 3]))

    def test_readiness_matrix(self):
        # Columns are masks 0..7, least significant bit = first job.
        winners = ("01213121", "01223322", "01213333")
        cases = 0
        for name, events in traces():
            if name.startswith("ready-"):
                _, first, mask = name.split("-")
                grant = int(winners[int(first)][int(mask)])
                station = self.replay(events[:-3])
                next_job = grant % 3 if grant else int(first)
                self.assertEqual(station.state()[5:8], bytes([next_job, grant, grant]), name)
                cases += 1
        self.assertEqual(cases, 24)

    def test_no_winner_after_edit(self):
        station = self.replay(" 1x3x")
        self.assertEqual(station.state()[5:8], bytes([1, 1, 1]))
        station.step(" ")
        self.assertEqual(station.step(" ")[5:8], bytes([1, 0, 0]))
        self.assertEqual(station.step("n")[5:8], bytes([2, 2, 5]))

    def test_trace_invariants(self):
        for name, events in traces():
            with self.subTest(trace=name):
                station = Station()
                self.assertTrue(events.isascii())
                for char in events:
                    prior, saved = station.state(), station.slot
                    frame = station.step(char)
                    self.assertEqual(frame, station.state())
                    self.assertEqual(len(frame), 43)
                    self.assertLess(max(frame), 8)
                    self.assertLess(frame[0], 3)
                    self.assertLess(frame[5], 3)
                    self.assertLessEqual(frame[6], 3)
                    self.assertEqual(bool(frame[6]), bool(frame[7]))
                    self.assertGreaterEqual(frame[3], 2)
                    self.assertLess(frame[4], frame[3])
                    if not frame[2]:
                        self.assertEqual(frame[4], 0)
                    for i in (2, 8, 9, 10, 21, 32):
                        self.assertIn(frame[i], (0, 1))
                    for i in (11, 22, 33):
                        self.assertGreaterEqual(frame[i], 2)
                        self.assertLessEqual(frame[i + 1], frame[i])
                    self.assertEqual(station.slot, prior if char == "b" else saved)
                    if char == "r":
                        self.assertEqual(frame, saved)
                    elif char not in "123\tadwsxmltqv @n" or (char == "@" and not prior[2]):
                        self.assertEqual(frame, prior)


if __name__ == "__main__":
    unittest.main()
