"""The six voted fields' one normaliser: how a value of scheme, fit, role, polarity, cq or target is compared with the
gold's, for every tool that compares them (the external findings' E5, 5 December 2026: the vote calibration had
normalised targets its own way). consensus.py loads it by its path, as the batch's scripts load gojson.py.

    fields.same_value(field, mine, gold, readings=())

A value is the gold's when its normal form (norm) is the gold's, or that of one of the gold's accepted readings
(D115):
- a target by its claim, with any instance ("#...") removed, since the blind pass shows no instance, and its part; a
  value that is not a record with a claim is no target, ('-',);
- a cq of None, "", "-" or "none" is no question, "";
- any other value by its text, stripped; None stays None.

NORMALISER names this version. A change to what counts as the same value is a new version, and a figure computed
with a version names it.
"""

NORMALISER = 'wag-six-fields/1'
FIELDS = ('scheme', 'fit', 'role', 'polarity', 'cq', 'target')
NO_QUESTION = (None, '', '-', 'none')


def norm(field, value):
    """The value of a field as it is compared."""
    if field == 'target':
        if not isinstance(value, dict) or not value.get('claim'):
            return ('-',)
        return (str(value['claim']).split('#')[0].strip(), str(value.get('part') or '').strip())
    if field == 'cq':
        return '' if value in NO_QUESTION else str(value).strip()
    return None if value is None else str(value).strip()


def same_value(field, mine, gold, readings=()):
    """Whether a value is the gold's, or one of the gold's accepted readings."""
    m = norm(field, mine)
    return m == norm(field, gold) or m in [norm(field, r) for r in readings]
