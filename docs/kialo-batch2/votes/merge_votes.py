"""Join one voter's two halves into its one votes file, and check it against all the ballots.

    python3 merge_votes.py BALLOTS_JSON OUT_JSON HALF1_JSON HALF2_JSON

The two halves must name the same voter and the same pins, and must not both vote on a claim.
"""
import json
import os
import sys
sys.dont_write_bytecode = True  # no __pycache__ beside check_votes.py: the tree stays clean

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # check_votes.py beside it, also under python3 -I
import check_votes  # noqa: E402


def main(bpath, out, *halves):
    docs = [json.load(open(h, encoding='utf-8')) for h in halves]
    first = docs[0]
    for d in docs[1:]:
        if d.get('voter') != first.get('voter'):
            raise SystemExit('the halves name different voters')
        if d.get('pins') != first.get('pins'):
            raise SystemExit('the halves were made on different packages')
    merged = {'format': 'wag-votes/1', 'voter': first['voter'], 'pins': first['pins'],
              'items': [it for d in docs for it in d.get('items') or []]}
    ballots = json.load(open(bpath, encoding='utf-8'))
    errors, counts = check_votes.check(ballots, merged, os.path.dirname(os.path.abspath(bpath)))
    if errors:
        print('\n'.join(errors[:200]))
        raise SystemExit(f'{len(errors)} error(s); nothing written')
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(merged, fh, indent=1, ensure_ascii=False)
    print(f"{out}: {merged['voter']['name']}, {sum(counts.values())} votes: "
          + ', '.join(f'{k} {n}' for k, n in counts.items()))


if __name__ == '__main__':
    main(*sys.argv[1:])
