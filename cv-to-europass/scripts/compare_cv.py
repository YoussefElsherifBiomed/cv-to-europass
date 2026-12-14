"""Check that the Europass site kept everything we sent.

Compares the CV we generated (JSON, XML or PDF) with what the site exported after the
applicant imported it (the PDF downloaded from the site's Save step).

Usage: python compare_cv.py SENT.(json|xml|pdf) SITE_EXPORT.(pdf|xml)
Exit code 0 = nothing lost, 1 = something lost or changed.
"""
import json
import re
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from xml_to_json import convert, load_xml_text  # noqa: E402
from build_xml import lang_code  # noqa: E402


def load(path):
    if path.lower().endswith(".json"):
        return json.load(open(path, encoding="utf-8"))
    return convert(load_xml_text(path))


def norm(v):
    """Ignore differences the site introduces on purpose (full dates, code style, whitespace)."""
    if isinstance(v, dict):
        d = {k: norm(x) for k, x in v.items() if k not in ("_design", "order") and x not in (None, "", [], {})}
        if "end" in v and v["end"] in (None, "", "current") and v.get("start"):
            d["end"] = "present"
        return d
    if isinstance(v, list):
        return [norm(x) for x in v]
    if isinstance(v, str):
        s = re.sub(r"\s+", " ", v).strip()
        s = re.sub(r"^(\d{4})-01-01$", r"\1", s)        # 2026 -> 2026-01-01
        s = re.sub(r"^(\d{4}-\d{2})-01$", r"\1", s)     # 2025-07 -> 2025-07-01
        return s
    return v


def main(a, b):
    sent, site = norm(load(a)), norm(load(b))
    skills5 = ("listening", "reading", "spoken_interaction", "spoken_production", "writing")
    for cv in (sent, site):
        for l in cv.get("languages", []):
            l["code"] = lang_code(l.get("code"))
            if "level" in l:  # one level is shorthand for the same level in all five skills
                lvl = l.pop("level")
                for k in skills5:
                    l.setdefault(k, lvl)
        cv["mother_tongues"] = [lang_code(m) for m in cv.get("mother_tongues", [])]
    lost = 0
    keys = sorted(set(sent) | set(site))
    print(f"{'section':<18}{'sent':>6}{'kept':>6}  status")
    for k in keys:
        s, t = sent.get(k), site.get(k)
        if isinstance(s, list) or isinstance(t, list):
            ns, nt = len(s or []), len(t or [])
            status = "ok" if s == t else ("LOST ENTRIES" if nt < ns else "CHANGED")
            print(f"{k:<18}{ns:>6}{nt:>6}  {status}")
            if s != t:
                lost += 1
                for i, (x, y) in enumerate(zip(s or [], t or [])):
                    if x != y:
                        if isinstance(x, dict) and isinstance(y, dict):
                            miss = [f for f in x if f not in y]
                            diff = [f for f in x if f in y and x[f] != y[f]]
                            print(f"    entry {i+1} '{str(x.get('title') or x.get('degree') or '')[:50]}': "
                                  f"missing {miss or '-'}, changed {diff or '-'}")
                        else:
                            print(f"    entry {i+1}: {x!r} -> {y!r}")
        elif s != t:
            lost += 1
            print(f"{k:<18}{'':>12}  CHANGED")
            if isinstance(s, dict) and isinstance(t, dict):
                print("    missing", [f for f in s if f not in t], "changed", [f for f in s if f in t and s[f] != t[f]])
    print("\nRESULT:", "nothing lost" if not lost else f"{lost} section(s) differ")
    return 0 if not lost else 1


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
