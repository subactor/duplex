import argparse
import json

from duplex.log_check import inspect

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("jsonl")
    p.add_argument("--diagnostic", action="store_true")
    args = p.parse_args()
    print(json.dumps(inspect(args.jsonl, diagnostic=args.diagnostic), indent=2))
