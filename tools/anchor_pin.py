"""Calculate the candidate pin of an independently stored history snapshot."""

import argparse

from duplex.contract import digest, encode, parse, wire
from duplex.proof import Anchor
from duplex.registry import load

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("file")
    print(digest(encode(wire(Anchor.model_validate(parse(load(p.parse_args().file)))))))
