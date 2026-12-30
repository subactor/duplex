import json
import pytest
from studio import documents
from studio.score011 import score,evaluate
from studio.speech import Stream


class RecognitionFixture:
    def AcceptWaveform(self,raw):
        assert len(raw)==6400
        return True

    def Result(self):
        return json.dumps({"text":"test","result":[{"conf":0.9},{"conf":0.5}]})

    def FinalResult(self):
        return json.dumps({"text":"koniec"})


def test_metrics():
    assert score("Dzień, dobry!", "DZIEŃ DOBRY")["wer"]==0
    assert score("a b", "a x")["wer"]==.5
    assert score("a b","a b c")["wer"]==.5
    assert score("a b","a")["wer"]==.5
    assert score("a b","")["wer"]==1
    with pytest.raises(ValueError):
        score("","b")
    result=evaluate(bytes(6402),"test test koniec",RecognitionFixture(),lambda _:None)
    assert result["wer"]==0 and result["windows"]==2
    assert "koniec" not in json.dumps(result)
    assert not result["execution_authority"] and not result["verified"]


def test_confidence():
    s=Stream(1,RecognitionFixture())
    r=s.push((1).to_bytes(4,"big")+bytes(6400))
    assert r["words"]==2 and r["confidence"]==.7
    assert s.finish()["confidence"] is None
    r=s.recognized("segment",'{"text":"x","result":[{"conf":2}]}')
    assert r["confidence"] is None


def test_busy():
    with documents.BUSY:
        with pytest.raises(documents.DocumentError,match="BUSY"):
            documents.analyze(b"not-a-frame","image/jpeg")
        with pytest.raises(documents.DocumentError,match="BUSY"):
            documents.analyze(b"not-a-document","application/pdf",wait=.001)
