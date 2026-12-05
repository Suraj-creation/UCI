"""Guarded real preparer client with private, cwd-local process barriers.

Only the harness may write ``continue`` in the otherwise empty working
directory. No home, database, receiver key or native user token is inherited.
Receipt observations exclude draft content and all credentials.
"""

import argparse
import json
import os
import sys
import time


def report(event, **fields):
    print("EFFECTS_FIXTURE " + json.dumps(dict(event=event, pid=os.getpid(), **fields)), flush=True)


def receipt(event, value):
    report(event, **{key: item for key, item in value.items() if key != "draft"})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--intent")
    parser.add_argument("--claim-id")
    parser.add_argument("--proposal-id")
    parser.add_argument("--hold-after-claim", action="store_true")
    parser.add_argument("--receipt-only", action="store_true")
    args = parser.parse_args()
    from deeptutor.workers.synthetic_effect_preparer import guard

    workers = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "deeptutor",
        "workers",
    )
    number = int(os.environ["AVEN_LISTENER_PORT"])
    guard.install(number, [sys.base_prefix, sys.prefix, sys.base_exec_prefix, workers, os.getcwd()])
    from deeptutor.workers.synthetic_effect_preparer.client import Client

    client = Client(os.environ["AVEN_WORKER_ID"], os.environ["AVEN_WORKER_SECRET"], number)
    client.challenge_hello()
    report("hello", instance_id=client.instance_id, incarnation=client.incarnation)
    if args.receipt_only:
        receipt("original", client.result(args.claim_id) or {})
        return 0
    handles = client.discover()
    report("discover", handles=handles)
    if args.intent:
        handles = [{"intent_id": args.intent, "generation": 1}]
    for handle in handles:
        intent, generation = handle["intent_id"], handle["generation"]
        claim = client.claim(intent, generation, args.claim_id)
        receipt("claim", claim)
        if claim["outcome"] != "applied" or claim.get("draft") is None:
            continue
        if args.hold_after_claim:
            report(
                "held",
                intent_id=intent,
                preparation_no=claim["preparation_no"],
                fence=claim["fence"],
            )
            deadline = time.monotonic() + 90
            while not os.path.exists("continue"):
                if time.monotonic() >= deadline:
                    return 73
                time.sleep(0.05)
        proposed = client.propose(
            intent,
            generation,
            claim["preparation_no"],
            claim["fence"],
            claim["draft"],
            args.proposal_id,
            fixture_units=1,
        )
        receipt("propose", proposed)
        receipt("original", client.result(proposed["command_id"]) or {})
    return 0


if __name__ == "__main__":
    sys.exit(main())
