"""JSON read as WAG's Go code reads it (checkedJSON, wag/internal/annotate/json_check.go), for the batch's
scripts: validate.py reads items.json and the annotation file it checks with it, agreement.py and to_wag.py
the files they are given (docs/annotation-records.md §1; cases SC15, SC16, SC21, SC22 and AN2 of
docs/d086-first-gold.md §6).

Refused, each with its reason: a file that is not UTF-8; one that is not JSON (NaN and Infinity are not, nor
is any character outside its strings that is not ASCII); a member given twice in one object; nesting deeper
than Go reads, 10,000 levels. Read: a number of any length, and a lone surrogate escape as U+FFFD, as Go
reads it, so that two names, or two ids, that differ only there are one name, or one id, given twice.

The scripts load it by its path, from their own folder, without writing bytecode there (case GJ1)."""
import itertools
import json
import json.scanner
import math
import re
import sys

LONE_SURROGATE = re.compile('[\ud800-\udfff]')
# The whitespace Go's strings.TrimSpace and strings.Fields take out (unicode.IsSpace), as in validate.py,
# agreement.py and to_wag.py (their copies are tested equal to Go's set).
GO_SPACE = "\t\n\v\f\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"
GO_DEPTH = 10000  # the nesting encoding/json reads (its maxNestingDepth)
STRING = re.compile(r'"(?:[^"\\]|\\.)*"', re.DOTALL)
NOT_ASCII = re.compile('[^\x00-\x7f]')


def outside_strings(text):
    """The text outside its strings, read once from left to right (case SC22: a regular expression over
    the whole text took a time that grew with the square of an unterminated string of escaped quotes). A
    string runs from its quote to the next quote that no backslash escapes; an unterminated one ends the
    text, and the reader then says that the file is not JSON."""
    out, i = [], 0
    while True:
        j = text.find('"', i)
        if j < 0:
            out.append(text[i:])
            break
        out.append(text[i:j])
        m = STRING.match(text, j)
        if m is None:
            break
        i = m.end()
    return ''.join(out)


def go_json(raw):
    """raw (bytes) read as Go reads it; ValueError with the reason where Go refuses it. Python's C reader
    stops short of Go's depth, how short by version (994 levels in 3.11, about 9,997 in 3.12 and 9,998 in
    3.13: found by CI's Python 3.12), so deeper files are read by its pure-Python reader, with room for
    Go's depth. That reader reads a number with any Unicode digit in 3.11 and 3.12 (1٢ as 12), so a
    character that is not ASCII outside the strings is refused first, as Go refuses it (case SC21)."""
    def once(pairs):
        obj = {}
        for k, v in pairs:
            k = LONE_SURROGATE.sub('�', k)
            if k in obj:
                raise ValueError(f'gives the member {k!r} twice in one object')
            obj[k] = v
        return obj

    def no_constant(name):
        raise ValueError(f'is not JSON ({name} is not a JSON value)')

    def fffd(doc):
        """The strings the object hook does not see, values and those in lists, walked without
        recursion: a file nested as deep as Go reads is read, not refused with a traceback."""
        if isinstance(doc, str):
            return LONE_SURROGATE.sub('�', doc)
        stack = [doc] if isinstance(doc, (dict, list)) else []
        while stack:
            v = stack.pop()
            for k, x in list(v.items() if isinstance(v, dict) else enumerate(v)):
                if isinstance(x, str):
                    v[k] = LONE_SURROGATE.sub('�', x)
                elif isinstance(x, (dict, list)):
                    stack.append(x)
        return doc
    try:
        text = raw.decode('utf-8')
    except UnicodeDecodeError:
        raise ValueError('is not UTF-8')
    outside = outside_strings(text)
    m = NOT_ASCII.search(outside)
    if m:
        raise ValueError(f'is not JSON (U+{ord(m.group()):04X} outside a string)')
    s = re.sub(r'[^\[\]{}]', '', outside)
    if max(itertools.accumulate(1 if c in '[{' else -1 for c in s), default=0) > GO_DEPTH:
        raise ValueError(f'is nested deeper than Go reads, {GO_DEPTH:,} levels')
    kw = dict(object_pairs_hook=once, parse_constant=no_constant,
              parse_int=lambda t: int(t) if len(t) <= 4000 else float(t))
    try:
        try:
            doc = json.loads(text, **kw)
        except RecursionError:
            dec = json.JSONDecoder(**kw)
            dec.scan_once = json.scanner.py_make_scanner(dec)
            limit = sys.getrecursionlimit()
            sys.setrecursionlimit(limit + 3 * GO_DEPTH)
            try:
                doc = dec.decode(text)
            finally:
                sys.setrecursionlimit(limit)
    except json.JSONDecodeError as e:
        raise ValueError(f'is not JSON ({e})')
    except RecursionError:
        raise ValueError('is nested deeper than it can be read')
    return fffd(doc)


def load(path):
    """The file at path, read by go_json; ValueError with the reason where Go refuses it."""
    with open(path, 'rb') as fh:
        return go_json(fh.read())


def go_fold(key, name):
    """Whether Go's strings.EqualFold matches key with name: rune by rune, an ASCII letter in either case,
    and K (U+212A) and ſ (U+017F), the only other runes Go folds to an ASCII letter (not ß to ss, as
    casefold does)."""
    return len(key) == len(name) and all(
        {'K': 'k', 'ſ': 's'}.get(c, c.lower() if 'A' <= c <= 'Z' else c) == n
        for c, n in zip(key, name))


def spellings(obj, names):
    """Two spellings of one of these members in one object, as Go's canonicalNames refuses them (cases
    SC12, SC17, AN1): the one written as named would be read, the other not. None if there are none."""
    for name in names:
        spelt = sorted(k for k in obj if go_fold(k, name))
        if len(spelt) > 1:
            return f'member {spelt[0] if spelt[0] != name else spelt[1]!r} is another spelling of {name!r}'
    return None


def beyond_float64(v):
    """Whether v holds a number beyond float64's range, which Go refuses where it decodes numbers as
    float64s, an annotation file's items (case AN3): a number Python reads as infinite (1e400, or an
    integer longer than go_json reads as an integer), or an integer whose float would be. Rounded to
    the largest float, or to 0, a number is read, as Go reads it. Walked without recursion."""
    stack = [v]
    while stack:
        x = stack.pop()
        if isinstance(x, bool):
            continue
        if isinstance(x, float):
            if math.isinf(x):
                return True
        elif isinstance(x, int):
            try:
                float(x)
            except OverflowError:
                return True
        elif isinstance(x, dict):
            stack.extend(x.values())
        elif isinstance(x, list):
            stack.extend(x)
    return False


def annotation_items(doc):
    """An annotation file's items by claim, as Go's parseAnnotationFile reads them (cases AN1-AN4): its
    items and format by their names as written, two spellings refused; its format absent, null,
    wag-annotation/1 or wag-annotation/2; its items a list (null is none), each an object whose numbers
    are within float64's range, with a claim id Go's TrimSpace leaves something of, given once.
    ValueError otherwise."""
    if not isinstance(doc, dict):
        raise ValueError('is not an object')
    two = spellings(doc, ('items', 'format'))
    if two:
        raise ValueError(two)
    if doc.get('format') not in (None, 'wag-annotation/1', 'wag-annotation/2'):
        raise ValueError(f"its format {doc.get('format')!r} is not wag-annotation/1 or wag-annotation/2")
    if 'items' not in doc:
        raise ValueError('requires an items array')
    its = doc['items'] if doc['items'] is not None else []
    if not isinstance(its, list) or not all(isinstance(i, dict) for i in its):
        raise ValueError('its items are not a list of objects')
    for n, it in enumerate(its, 1):
        if beyond_float64(it):
            raise ValueError(f"item {n} holds a number beyond float64's range, which Go refuses there")
    out = {}
    for n, it in enumerate(its, 1):
        cid = it.get('kialo_claim_id')
        if not isinstance(cid, str) or cid.strip(GO_SPACE) == '':
            raise ValueError(f'item {n} needs a nonempty textual kialo_claim_id')
        if cid in out:
            raise ValueError(f'two items are {cid}')
        out[cid] = it
    return out
