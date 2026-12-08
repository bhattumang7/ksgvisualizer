"""entries.json -> data/roses.json + data/breeders.json (HMF/links left empty)."""
import json
import re
import unicodedata
from pathlib import Path

from .parse import parse_entry

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# explicit multi/bi-colour wording wins; then the catalogue text; the linked HMF plant's colour only fills what the text can't decide
MULTI_RE = re.compile(r"multi-?colou?r|rainbow|colou?r[- ]changing|changing colou?r|tri-?colou?r")
BI_RE = re.compile(r"bi-?colou?r|two-?tone|picotee|striped|stripes|streak|splash|handpaint|hand-painted")
# Only direct colour names; a text naming more than one family is left undecided.
COLOUR_WORDS = [
    ("red", r"\b(?:red|crimson|scarlet|maroon|burgundy)\b"),
    ("pink", r"\b(?:pink|cerise)\b"),
    ("orange", r"\borange\b"),
    ("yellow", r"\b(?:yellow|golden|canary|lemon)\b"),
    ("white", r"\b(?:white|ivory)\b"),
    ("mauve", r"\b(?:mauve|lavender|lilac|purple|violet|blue)\b"),
]
FRAGRANCE_RE = re.compile(
    r"([^.,]*?\b(?:(?:very |mild |strong |light |spicy |sweet |rich |intense |delicious |fruity |lovely )*"
    r"(?:fragran(?:t|ce)|perfum(?:e|ed)|scent(?:ed)?))\b[^.,]*)", re.I)


# Well-known breeders only; anything not listed stays unset for manual curation. Confirmed by the user.
BREEDER_COUNTRY = {
    "Kordes": "DE", "Tantau": "DE", "Meilland": "FR", "Delbard": "FR", "Orard": "FR", "Sauvageot": "FR",
    "Gaujard": "FR", "Fryer": "GB", "Harkness": "GB", "Dickson": "GB", "Cocker": "GB", "Austin": "GB",
    "Carruth": "US", "Zary": "US", "Weeks": "US", "Warriner": "US", "Moore": "US", "Bedard": "US",
    "Armstrong": "US", "Christensen": "US", "J & P": "US", "Swim": "US", "Williams": "US",
    "McGredy": "NZ", "Barni": "IT", "Poulsen": "DK", "Interplant": "NL", "Dot": "ES",
    "Teranishi": "JP", "Keisei": "JP", "Suzuki": "JP",
    "IARI": "IN", "G.Kasturi Rangan": "IN", "M.S.Viraraghavan": "IN", "M.S. Viraraghavan": "IN",
    "Dr.N.V.Shastri": "IN", "Kasturi & Sriram": "IN", "Kasturi & Sriram(KSG Son)": "IN",
    "G.Kasturi Rangan(KSG Son)": "IN",
    "Sanjoy Mukherjee": "IN",
}


def slug(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


# any word that shows a sentence is talking about colour (wider than the families above)
COLOUR_HINT_RE = re.compile(
    r"\b(?:red|crimson|scarlet|maroon|burgundy|vermill?ion|pink|rose|cerise|carmine|magenta|coral|salmon|orange|apricot|"
    r"peach|copper|tangerine|yellow|gold|golden|lemon|canary|amber|white|ivory|cream|creamy|mauve|lavender|lilac|purple|"
    r"violet|plum|blue|brown|bronze|russet|black|green|bi-?colou?r|multi-?colou?r\w*|blend\w*|striped?)\b", re.I)


def colour_text(desc: str) -> str:
    """The first sentence that names a colour (entries often open with "Grandiflora." or "Japanese.")."""
    sentences = [s.strip() for s in re.split(r"(?<=[a-z)])\.(?=[A-Z\s]|$)", desc) if s.strip(" .")]
    first = next((s for s in sentences if COLOUR_HINT_RE.search(s)), sentences[0] if sentences else desc)
    return first.rstrip(" .")


# HMF / ARS colour words -> filter group. The last one in the leading phrase wins ("orange-pink" is a pink).
HMF_WORDS = {
    "red": "red", "crimson": "red", "scarlet": "red", "pink": "pink", "carmine": "pink", "orange": "orange",
    "apricot": "orange", "peach": "orange", "russet": "orange", "vermilion": "orange", "coral": "pink",
    "salmon": "pink", "yellow": "yellow", "white": "white", "cream": "white", "mauve": "mauve",
    "purple": "mauve", "lavender": "mauve", "lilac": "mauve",
}


def hmf_colour_group(colour: str | None) -> str | None:
    """Group of an HMF bloom colour such as "Deep pink, lighter reverse."."""
    t = (colour or "").lower()
    lead = re.split(r"[,.\[]", t, maxsplit=1)[0]
    if re.search(r"stripes|striped", t.split(".")[0]):
        return "bicolour"
    if re.search(r"\borange[- ]red\b", lead):
        return "red"
    found = [HMF_WORDS[w] for w in re.findall(r"[a-z]+", lead) if w in HMF_WORDS]
    return found[-1] if found else None


def hmf_colour(hmf: dict) -> str | None:
    """Saved HMF colour of a confirmed link, or None."""
    if hmf.get("match_confidence") not in ("exact", "manual"):
        return None
    m = re.search(r"[?&]l=(2\.\d+)", hmf.get("url") or "")
    key = hmf.get("id") or (m[1] if m else None)
    path = DATA / "hmf" / f"{key}.json"
    return json.loads(path.read_text()).get("colour") if key and path.exists() else None


def hmf_opened_url(hmf: dict) -> str | None:
    """A bare l.php link means name .0, which some plants lack: use the url the saved snapshot was opened with."""
    m = re.search(r"/l\.php\?l=(2\.\d+)$", hmf.get("url") or "")
    path = DATA / "hmf" / f"{m[1]}.json" if m else None
    opened = json.loads(path.read_text()).get("sourceUrl") if path and path.exists() else None
    return opened if opened and opened.startswith(f"{hmf['url']}.") else hmf.get("url")


def colour_group(text: str) -> str | None:
    t = text.lower()
    if MULTI_RE.search(t):
        return "multicolour"
    if BI_RE.search(t):
        return "bicolour"
    # the colour of the eye or centre is not the colour of the bloom ("blue with a white eye")
    t = re.sub(r"\bwith (?:a )?(?:white|yellow|golden) (?:eye|cent(?:re|er))\b", "", t)
    found = [g for g, pat in COLOUR_WORDS if re.search(pat, t)]
    return found[0] if len(found) == 1 else None


def award_obj(a: str) -> dict:
    m = re.search(r"(?:'|’)(\d{2})\b|\b((?:18|19|20)\d{2})\b", a)
    year = None
    if m:
        year = (1900 + int(m[1]) if int(m[1]) > 26 else 2000 + int(m[1])) if m[1] else int(m[2])
    return {"name": re.sub(r"\s*(?:'|’)?\d{2,4}\s*$", "", a).strip() or a, "year": year}


def breeder_record(b: str, sample_by_name: dict) -> dict:
    s = sample_by_name.get(b)
    if s:
        return dict(s)
    country = BREEDER_COUNTRY.get(b)
    return {"id": slug(b), "ksg_name": b, "name": b, "country": country,
            "indian": True if country == "IN" else (False if country else None)}


def additions() -> list[dict]:
    """Roses KSG sells that are not in the PDF (data/additions.json, hand-curated), as full rose records."""
    path = DATA / "additions.json"
    out = []
    for a in json.loads(path.read_text()) if path.exists() else []:
        out.append({
            "id": a["id"], "ksg_name": a["ksg_name"], "canonical_name": a["ksg_name"],
            "is_new": True, "class": a["class"], "breeder_raw": a["breeder_raw"], "breeder_id": None,
            "year_raw": None, "year": a["year"], "awards": [],
            "colour_text": a["colour_text"], "colour_group": colour_group(a["colour_text"]),
            "fragrance": a["fragrance"], "description": a["description"], "price_inr": a["price_inr"], "ksg_page": None,
            "hmf": dict(a["hmf"]), "links": {"wikidata": None, "breeder_url": None, "ars": None},
        })
    return out


def build():
    entries = json.loads((DATA / "raw" / "entries.json").read_text())
    first = [parse_entry(e["raw_text"], e["price_raw"]) for e in entries]
    known = {p["breeder_raw"] for p in first if p.get("year_raw") and p["breeder_raw"]}
    sample = json.loads((DATA / "sample" / "breeders.json").read_text())
    known |= {b["ksg_name"] for b in sample}
    known = frozenset(known)

    sample_by_name = {b["ksg_name"]: b for b in sample}
    breeders, roses, seen, review = {}, [], {}, []
    for e in entries:
        p = parse_entry(e["raw_text"], e["price_raw"], known)
        if "class" not in p:
            review.append({"page": e["page"], "issue": "unparsed", "raw": e["raw_text"]})
            continue
        base = slug(p["ksg_name"]) or "rose"
        seen[base] = seen.get(base, 0) + 1
        rid = base if seen[base] == 1 else f"{base}-{seen[base]}"
        b = p["breeder_raw"]
        bid = None
        if b:
            bid = slug(b)
            if bid not in breeders:
                breeders[bid] = breeder_record(b, sample_by_name)
            bid = breeders[bid]["id"]
        ctext = colour_text(p["description"])
        group = colour_group(ctext)
        frag = FRAGRANCE_RE.search(p["description"])
        for w in p["parse_warnings"]:
            review.append({"page": e["page"], "id": rid, "issue": w})
        roses.append({
            "id": rid, "ksg_name": p["ksg_name"], "canonical_name": p["ksg_name"],
            "is_new": p["is_new"], "class": p["class"], "breeder_raw": b or None, "breeder_id": bid,
            "year_raw": p["year_raw"], "year": p["year"], "awards": [award_obj(a) for a in p["awards"]],
            "colour_text": ctext, "colour_group": group,
            "fragrance": frag.group(1).strip().lower() if frag else None,
            "description": p["description"], "price_inr": p["price_inr"], "ksg_page": e["page"],
            "hmf": {"id": None, "url": None, "match_confidence": "none"},
            "links": {"wikidata": None, "breeder_url": None, "ars": None},
        })

    for r in additions():
        if r["id"] in {x["id"] for x in roses}:
            raise ValueError(f"data/additions.json repeats rose id {r['id']}")
        b = r["breeder_raw"]
        if b:
            bid = slug(b)
            breeders.setdefault(bid, breeder_record(b, sample_by_name))
            r["breeder_id"] = breeders[bid]["id"]
        roses.append(r)

    hm_path = DATA / "hmf-matches.json"
    hmf_matches = json.loads(hm_path.read_text()) if hm_path.exists() else {}
    for r in roses:
        m = hmf_matches.get(r["id"])
        if m and m["url"]:
            r["hmf"] = {"id": m["id"], "url": m["url"], "match_confidence": m["match_confidence"]}

    ov_path = DATA / "overrides.json"
    if not ov_path.exists():
        ov_path.write_text("{}\n")
    overrides = json.loads(ov_path.read_text() or "{}")
    for r in roses:
        o = overrides.get(r["id"], {})
        r.update(o)
        if r["hmf"].get("url"):
            r["hmf"] = {**r["hmf"], "url": hmf_opened_url(r["hmf"])}
        # after the overrides, because they decide which HMF plant the rose is
        if "colour_group" not in o and r["colour_group"] is None:
            r["colour_group"] = hmf_colour_group(hmf_colour(r["hmf"]))
    # `merge_into` marks a catalogue entry as a repeat of another one (same rose listed under two classes): only the target is kept.
    roses = [r for r in roses if not r.pop("merge_into", None)]

    (DATA / "roses.json").write_text(json.dumps(roses, ensure_ascii=False, indent=1) + "\n")
    (DATA / "breeders.json").write_text(json.dumps(sorted(breeders.values(), key=lambda b: b["id"]), ensure_ascii=False, indent=1) + "\n")
    return roses, review
