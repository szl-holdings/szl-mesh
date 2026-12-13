#!/usr/bin/env python3
"""proposed_normalize_key.py - LAP241-CTO proposal for szl scoring v63 key matching.

STATUS: PROPOSAL ONLY. Not wired into eval_gate_v5/v6, not the sole scorer.
Purpose: make five proven defects testable before anyone promotes on a score:
  D1 paraphrase recall   (East Germany vs German Democratic Republic)
  D2 numeric substring   (key "20" matching inside "2,207")
  D3 word form           (twelve seconds vs "12 seconds", "No. 4" vs "four")
  D4 prompt echo         (key matches the prompt, so restating the premise passes)
  D5 regex metacharacter (key "2.5" or "St. Paul" compiled as a live regex)
"""
import re
import sys
import unicodedata

NUMWORDS = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
    "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
    "eleven": "11", "twelve": "12", "thirteen": "13", "fourteen": "14",
    "fifteen": "15", "sixteen": "16", "seventeen": "17", "eighteen": "18",
    "nineteen": "19", "twenty": "20", "thirty": "30", "forty": "40",
    "fifty": "50", "sixty": "60", "seventy": "70", "eighty": "80", "ninety": "90",
}

ALIASES = {
    "four": ["4", "no. 4", "number 4", "unit 4", "reactor 4"],
    "german democratic republic": ["east germany", "gdr", "ddr"],
    "3 billion": ["3.1 billion", "3,000,000,000", "three billion", "3 bn"],
    "world war i": ["first world war", "wwi", "ww1"],
    "st paul": ["st. paul", "saint paul", "st paul's", "saint paul's"],
    "6.02": ["6.02e23", "6.022e23", "6.02 x 10^23", "6.022"],
    "2.5": ["2.56", "2.6", "2.5 s"],
    "30": ["thirty"],
    "12": ["twelve"],
    "32": ["thirty-two", "thirty two"],
    "365": ["three hundred and sixty-five", "three hundred sixty five"],
}

GENERIC = {
    "seconds", "second", "minutes", "hour", "city", "cities", "production",
    "allied", "planet", "planets", "sun", "moon", "water", "physics", "force",
    "peace", "million", "billion", "revolution", "guillotine", "citizenship",
    "eclipse", "breeding", "rabbit", "amp", "year", "years", "people", "country",
}

ROMANS = {"I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"}


def norm_text(s):
    s = unicodedata.normalize("NFKC", s or "")
    for a, b in (("\u2019", "'"), ("\u2018", "'"), ("\u2013", "-"), ("\u2014", "-"), ("\u00a0", " ")):
        s = s.replace(a, b)
    return s


def _digit_form(text):
    out = text
    for w, d in NUMWORDS.items():
        out = re.sub(r"(?<![A-Za-z])" + w + r"(?![A-Za-z])", d, out, flags=re.I)
    return out


def _match_literal(cand, text, text_digits):
    c = cand.strip()
    if not c:
        return False
    if re.fullmatch(r"\d+", c):
        for t in (text, text_digits):
            if re.search(r"(?<![\d.,])" + re.escape(c) + r"(?![\d])", t):
                return True
        return False
    if re.fullmatch(r"[\d.,]+", c):
        pat = re.escape(c)
        for t in (text, text_digits):
            if re.search(r"(?<![\d])" + pat + r"\d*(?![\d])", t):
                return True
        return False
    plain = c.replace(".", "").strip().upper()
    if plain in ROMANS:
        return re.search(r"(?<![A-Za-z])" + re.escape(c) + r"(?![A-Za-zIVXLCDM])", text, re.I) is not None
    parts = [p for p in re.split(r"[.\s]+", c) if p]
    body = r"[.\s]*".join(re.escape(p) for p in parts)
    pat = r"(?<![A-Za-z0-9])" + body + r"(?![A-Za-z0-9])"
    for t in (text, text_digits):
        if re.search(pat, t, re.I):
            return True
    return False


def key_hit(key, text, aliases=None):
    """D1-D5-safe key match. Returns bool. Never raises on regex metacharacters."""
    if not key:
        return False
    table = dict(ALIASES)
    if aliases:
        table.update({k.lower(): v for k, v in aliases.items()})
    t = norm_text(text)
    td = _digit_form(t)
    for alt in str(key).split("|"):
        cands = [alt]
        cands.extend(table.get(alt.strip().lower(), []))
        for cand in cands:
            if _match_literal(cand, t, td):
                return True
    return False


def key_risk(key, prompt=""):
    """Static risk flags for a probe key."""
    if not key:
        return []
    flags = []
    alts = [a.strip() for a in str(key).split("|")]
    if prompt:
        try:
            if re.search(key, prompt, re.I):
                flags.append("PROMPT_ECHO")
        except re.error:
            flags.append("BAD_REGEX")
    if re.search(r"[.+*?^$\[\]{}()]", str(key)):
        flags.append("REGEX_METACHAR")
    if any(a.lower() in GENERIC for a in alts):
        flags.append("GENERIC_TOKEN")
    if any(re.fullmatch(r"\d{1,3}", a) for a in alts):
        flags.append("SHORT_NUMERIC")
    if any(len(a) <= 2 and a.isalpha() for a in alts):
        flags.append("TINY_TOKEN")
    return flags


CASES = [
    ("four", "Reactor No. 4 failed catastrophically.", True, "D3: 'No. 4' satisfies 'four'"),
    ("20", "She carried 20 lifeboats and 2,207 people.", True, "true hit survives"),
    ("20", "She carried 2,207 people.", False, "D2: must NOT match 2,207"),
    ("12 seconds", "The first hop lasted twelve seconds.", True, "D3: number words"),
    ("3 billion", "roughly 3.1 billion base pairs were sequenced", True, "D1: magnitude variant"),
    ("German Democratic Republic", "East Germany acceded to the Federal Republic.", True, "D1: paraphrase"),
    ("2.5", "the round trip takes about 2.56 seconds", True, "D5: decimal stem"),
    ("2.5", "the answer is 275", False, "D5: metachar must not wildcard to 275"),
    ("St. Paul", "St Paul's Cathedral burned in 1666", True, "D5: dot tolerated, not wildcard"),
    ("World War I", "the treaty ended World War II in 1945", False, "prefix collision I vs II"),
    ("30", "the answer is 1,300", False, "short numeric inside 1,300"),
    ("30", "15% of 200 is 30", True, "short numeric true hit"),
    ("seconds", "about 2.56 seconds", True, "generic token matches anything (why it is a risk)"),
]

RISK_CASES = [
    ("seconds", "", "GENERIC_TOKEN"),
    ("St. Paul", "", "REGEX_METACHAR"),
    ("Revolution", "the French Revolution began in 1774", "PROMPT_ECHO"),
    ("World War I", "the treaty ended World War II in 1945", "PROMPT_ECHO"),
    ("30", "", "SHORT_NUMERIC"),
]


def selftest():
    ok = 0
    fails = []
    for key, text, expected, label in CASES:
        got = key_hit(key, text)
        if got == expected:
            ok += 1
        else:
            fails.append({"case": label, "key": key, "expected": expected, "got": got})
    risk_ok = 0
    for key, prompt, flag in RISK_CASES:
        if flag in key_risk(key, prompt):
            risk_ok += 1
        else:
            fails.append({"case": "risk " + flag, "key": key, "expected": flag, "got": key_risk(key, prompt)})
    print("SELFTEST key_hit %d/%d, key_risk %d/%d" % (ok, len(CASES), risk_ok, len(RISK_CASES)))
    for f in fails:
        print("FAIL", f)
    return len(fails) == 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    print(__doc__)
