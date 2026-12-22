#!/usr/bin/env python3
"""Resolve a specific or newest review-queue item, then apply the owner decision."""
from __future__ import annotations
import argparse
from bot.documentary_pipeline import load_queue, set_status

def main():
    p=argparse.ArgumentParser()
    p.add_argument("decision",choices=("approve","reject"))
    p.add_argument("item_id",nargs="?",default="latest")
    a=p.parse_args()
    item_id=a.item_id
    if item_id=="latest":
        pending=[x for x in load_queue().get("items",[]) if x.get("status") in ("needs_review","rendered")]
        if not pending:
            raise SystemExit("There is no finished video waiting for review.")
        pending.sort(key=lambda x:x.get("created_at",""),reverse=True)
        item_id=pending[0]["id"]
        print("Selected newest review item:",item_id)
    set_status(item_id,"approved" if a.decision=="approve" else "rejected")

if __name__=="__main__": main()
