"""Non-dialing Booking Bridge adapter for authenticated PBX events and PCM audio.

The PBX supplies the authenticated dialog identity, not raw SIP From headers.
The consent lookup is local and trusted. It must bind the request, direction,
endpoint and lifetime, and consume a callback authorization on first use.
No action returned here grants authority to place a call or book a visit.
"""

from dataclasses import dataclass
import re
from time import monotonic

from studio.speech import Stream, offline


@dataclass(frozen=True)
class Dialog:
    call_id: str
    request_id: str
    direction: str
    local_uri: str
    peer_uri: str

    def __post_init__(self):
        if self.direction not in ("inbound", "callback"):
            raise ValueError("unsupported direction")
        for value in (self.call_id, self.request_id):
            if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
                raise ValueError("invalid correlation identifier")
        for value in (self.local_uri, self.peer_uri):
            if not isinstance(value, str) or not re.fullmatch(
                r"sips?:[+]?[0-9]{2,15}@[a-z0-9]+(?:[.-][a-z0-9]+)*", value
            ):
                raise ValueError("expected a canonical numeric SIP endpoint")
        if self.local_uri.split(":", 1)[1] == self.peer_uri.split(":", 1)[1]:
            raise ValueError("loopback dialog")


INTRO = ("Tu automatyczny asystent rezerwacji. Możesz przerwać rozmowę "
         "lub poprosić o rozmowę z człowiekiem.")


class BookingVoice:
    """One dialog per instance. The switch serializes events for each dialog.

    The grant reader is called with (dialog, purpose). Opening a callback
    requires a separate 'callback' decision. 'audio' is rechecked on every
    audio event including the final flush. An interruption discards pending
    recognition and never flushes the old microphone buffer.
    """

    def __init__(self, dialog, *, local_uri, authorized, recognizer=offline, clock=monotonic):
        if not isinstance(dialog, Dialog) or dialog.local_uri != local_uri:
            raise ValueError("unexpected PBX identity")
        self.dialog = dialog
        self._authorized = authorized
        self._recognizer = recognizer
        self._clock = clock
        self._deadline = clock() + 300
        self._state = "new"
        self._stream = None
        self._rounds = 0

    def _event(self, kind, **fields):
        return dict(kind=kind, request_id=self.dialog.request_id,
                    channel="VOICE", execution_authority=False, **fields)

    def stop(self, *, human=False):
        """Handle BYE, CANCEL, barge-in, loss of grant or operator handoff."""
        self._stream = None
        self._state = "closed"
        return self._event("handoff" if human else "stopped")

    def _require(self, state, purpose):
        if self._state != state or self._clock() >= self._deadline:
            self.stop()
            raise ValueError("out of order or expired dialog")
        try:
            if self._authorized(self.dialog, purpose) is not True:
                raise PermissionError("missing or withdrawn consent")
        except Exception:
            self.stop()
            raise

    def invite(self, *, from_uri, to_uri):
        """Accept only the configured identity pair in its allowed direction."""
        pair = (self.dialog.local_uri, self.dialog.peer_uri)
        if self.dialog.direction == "inbound":
            pair = pair[::-1]
        if (from_uri, to_uri) != pair:
            self.stop()
            raise ValueError("SIP endpoint mismatch")
        self._require("new", self.dialog.direction)
        self._state = "announcing"
        return self._event("announce", text=INTRO)

    def announced(self):
        """Start speech recognition only after the PBX reports announcement completion."""
        self._require("announcing", "audio")
        try:
            self._stream = Stream(self._rounds + 1, self._recognizer())
        except Exception:
            self.stop()
            raise
        self._state = "listening"

    def audio(self, epoch, packet):
        """Consume speech.Stream frames (sequence followed by 16 kHz mono PCM)."""
        self._require("listening", "audio")
        if type(epoch) is not int or epoch != self._stream.epoch:
            self.stop()
            raise ValueError("stale audio")
        try:
            result = self._stream.push(packet)
        except Exception:
            self.stop()
            raise
        if result["kind"] == "partial":
            return self._event("listening")
        return self._recognized(result)

    def _recognized(self, result):
        text = result["text"].strip()
        command = text.casefold().strip(" .!?")
        if command in {"stop", "przerwij", "koniec", "rozłącz"}:
            return self.stop()
        if command in {"człowiek", "konsultant", "poproszę człowieka"}:
            return self.stop(human=True)
        return self._event("transcript" if text else "unclear", text=text,
                           verified=False, confidence=result["confidence"])

    def finish_turn(self):
        self._require("listening", "audio")
        try:
            result = self._stream.finish()
        except Exception:
            self.stop()
            raise
        self._stream = None
        self._state = "waiting"
        return self._recognized(result)

    def clarify(self):
        self._require("waiting", "audio")
        if self._rounds == 2:
            return self.stop(human=True)
        self._rounds += 1
        self._state = "announcing"
        return self._event("clarify", epoch=self._rounds + 1)
