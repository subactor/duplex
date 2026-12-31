"""Synthetic switch and PCM tests. The optional media test uses the local image."""
import json
import os
import unittest

from duplex.booking_voice import BookingVoice, Dialog
from duplex.contract import Fault
from studio.speech import CHUNK

LOCAL = "sip:101@pbx.invalid"
PEER = "sip:102@pbx.invalid"
CALL = Dialog("call-1", "request-1", "inbound", LOCAL, PEER)
PACKET = (1).to_bytes(4, "big") + bytes(CHUNK)


class Recognizer:
    def __init__(self, text="jutro po południu"):
        self.text = text

    def AcceptWaveform(self, pcm):
        return True

    def Result(self):
        return json.dumps({"text": self.text})

    def FinalResult(self):
        return self.Result()


def session(dialog=CALL, **options):
    return BookingVoice(dialog, **{
        "local_uri": LOCAL,
        "authorized": lambda d, purpose: True,
        "recognizer": Recognizer,
    } | options)


def start(s):
    intro = s.invite(from_uri=PEER, to_uri=LOCAL)
    s.announced()
    return intro


class VoiceTests(unittest.TestCase):
    def test_incoming_call(self):
        s = session()
        intro = start(s)
        self.assertIn("automatyczny", intro["text"])
        self.assertIn("człowiekiem", intro["text"])
        event = s.audio(1, PACKET)
        self.assertEqual(event["kind"], "transcript")
        self.assertEqual(event["channel"], "VOICE")
        self.assertFalse(event["verified"])
        self.assertFalse(event["execution_authority"])
        self.assertNotIn("pbx.invalid", str(event))

    def test_callback_needs_specific_grant_for_bound_peer(self):
        d = Dialog("out-1", "request-2", "callback", LOCAL, PEER)
        for permission in (False, None, 1, "allow"):
            with self.assertRaises(PermissionError):
                session(d, authorized=lambda *_: permission).invite(from_uri=LOCAL, to_uri=PEER)
        grants = [(d, "callback")]
        s = session(d, authorized=lambda *args: args == grants.pop())
        self.assertEqual(s.invite(from_uri=LOCAL, to_uri=PEER)["kind"], "announce")
        with self.assertRaises(ValueError):
            s.invite(from_uri=LOCAL, to_uri=PEER)
        self.assertFalse(grants)

    def test_spoofing_rejected_before_authorization(self):
        with self.assertRaises(ValueError):
            session(local_uri=PEER)
        with self.assertRaises(ValueError):
            session(authorized=lambda *_: self.fail()).invite(from_uri=LOCAL, to_uri=PEER)
        for peer in (LOCAL, "sip:103@pbx.invalid\r\nFrom: other", "http://example.org"):
            with self.assertRaises(ValueError):
                Dialog("call", "request", "inbound", LOCAL, peer)

    def test_audio_requires_announcement_and_live_consent(self):
        s = session()
        with self.assertRaises(ValueError):
            s.audio(1, PACKET)
        ok = True
        s = session(authorized=lambda *_: ok)
        start(s)
        ok = False
        with self.assertRaises(PermissionError):
            s.finish_turn()
        ok = True
        with self.assertRaises(ValueError):
            s.audio(1, PACKET)

    def test_interrupt_and_human_handoff_discard_pending_audio(self):
        for command, kind in (("Przerwij!", "stopped"), ("człowiek", "handoff")):
            s = session(recognizer=lambda: Recognizer(command))
            start(s)
            self.assertEqual(s.audio(1, PACKET)["kind"], kind)
            with self.assertRaises(ValueError):
                s.finish_turn()
        s = session()
        start(s)
        s.stop()
        with self.assertRaises(ValueError):
            s.audio(1, PACKET)

    def test_timeout_and_sequence(self):
        now = 0
        s = session(clock=lambda: now)
        start(s)
        now += 300
        with self.assertRaises(ValueError):
            s.finish_turn()
        s = session()
        start(s)
        s.audio(1, PACKET)
        with self.assertRaises(Fault):
            s.audio(1, PACKET)
        with self.assertRaises(ValueError):
            s.finish_turn()

    def test_two_clarifications_then_handoff(self):
        s = session(recognizer=lambda: Recognizer(""))
        start(s)
        for epoch in (2, 3):
            self.assertEqual(s.finish_turn()["kind"], "unclear")
            self.assertEqual(s.clarify()["epoch"], epoch)
            s.announced()
        s.finish_turn()
        self.assertEqual(s.clarify()["kind"], "handoff")

    def test_stale_audio_is_rejected(self):
        s = session()
        start(s)
        s.finish_turn()
        s.clarify()
        s.announced()
        with self.assertRaises(ValueError):
            s.audio(1, PACKET)

    @unittest.skipUnless(os.environ.get("DUPLEX_MEDIA") == "1", "requires local media image")
    def test_polish_fixture(self):
        import subprocess
        import time
        from studio.speech import offline, RATE, WORD_BYTES
        s = session(recognizer=offline)
        start(s)
        pcm = subprocess.check_output([
            "ffmpeg", "-v", "error", "-i", "/opt/duplex-fixtures/speech.wav",
            "-ar", "16000", "-ac", "1", "-f", "s16le", "-",
        ])
        self.assertTrue(pcm)
        parts = []
        start_time = time.monotonic()
        for n, offset in enumerate(range(0, len(pcm), CHUNK), 1):
            due = start_time + offset / (RATE * WORD_BYTES)
            time.sleep(max(0, due - time.monotonic()))
            packet = n.to_bytes(4, "big") + pcm[offset:offset+CHUNK].ljust(CHUNK, b"\0")
            parts.append(s.audio(1, packet).get("text", ""))
        parts.append(s.finish_turn().get("text", ""))
        self.assertTrue({"dobry", "test", "jeden", "dwa", "trzy"} & set(" ".join(parts).split()))
