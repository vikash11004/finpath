"""Institution records and deterministic, source-backed directory lookups."""
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


def read_data(filename):
    return json.loads((DATA / filename).read_text(encoding="utf-8"))


directory = read_data("directory.json")
REGISTRIES = directory["sources"]
BANKS = read_data("banks.json") + directory["banks"] + read_data("cooperatives.json")
for bank in BANKS:
    bank.setdefault("registry", "RBI")
    bank.setdefault("guides", [])
    bank.setdefault("alias", bank["name"])
    bank.setdefault("states", [])
BANK_BY_NAME = {bank["name"]: bank for bank in BANKS}
STATES = {s for b in BANKS for s in b["states"]} | {"Lakshadweep"}


def normalized(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"\bco[\s.-]*(?:operative|op)\b", "cooperative", text.replace("&", " and "))
    text = re.sub(r"\b(?:grameen[a]?|gramin[a]?)\b", "gramin", text)
    text = re.sub(r"\b(?:ltd|limited)\b\.?", " ", text)
    return " ".join(re.findall(r"[a-z0-9]+", text))


state_keys = {normalized(s) for s in STATES}
by_alias = defaultdict(set)
for bank in BANKS:
    names = {bank["name"], bank["alias"], *bank.get("aliases", [])}
    if bank["name"] == "IDFC FIRST Bank":
        names.add("IDFC First")
    if bank["group"] == "Small finance":
        names.add(bank["name"].replace("Small Finance Bank", "SFB"))
    if bank["name"].endswith(" Grama Bank"):
        names.add(bank["name"].replace(" Grama Bank", " Gramin Bank"))
    for name in names:
        key = normalized(name)
        if key.startswith("the ") and key != "the urban cooperative bank":
            by_alias[key[4:]].add(bank["name"])
        if key and key not in state_keys:
            by_alias[key].add(bank["name"])
MAX_WORDS = max(len(k.split()) for k in by_alias)


def match_names(query):
    """Match the longest unambiguous name at each position and retain the rest."""
    words = normalized(query).split()
    found, remainder, ambiguous = [], [], []
    i = 0
    while i < len(words):
        for end in range(min(i + MAX_WORDS, len(words)), i, -1):
            candidates = by_alias.get(" ".join(words[i:end]))
            if candidates:
                if len(candidates) > 1:
                    ambiguous.extend(sorted(candidates))
                else:
                    name = next(iter(candidates))
                    if name not in found:
                        found.append(name)
                i = end
                break
        else:
            remainder.append(words[i])
            i += 1
    return found, " ".join(remainder), ambiguous


def extract(query):
    return match_names(query)[:2]


def named_banks(query):
    return extract(query)[0]


def registry_source(bank):
    publisher, url = REGISTRIES[bank["registry"]]
    return {"title": bank["name"] + " · Institution listing", "url": url, "publisher": publisher}


def profile(bank):
    parts = [f"{bank['name']} is listed as a {bank['group'].lower()} bank."]
    if bank["states"]:
        location = ([bank["city"]] if bank.get("city") else []) + bank["states"]
        parts.append("Listed location: " + ", ".join(location) + ".")
    if bank.get("hq"):
        parts.append("Head office: " + bank["hq"] + ".")
    if bank.get("sponsor"):
        parts.append("Sponsor bank: " + bank["sponsor"] + ".")
    return " ".join(parts)


GROUP_PATTERNS = [
    ("District central cooperative", r"district.*(?:cooperative|central)|\bdccb[s]?\b|district banks"),
    ("State cooperative", r"state.*cooperative|apex banks?"),
    ("Regional rural", r"regional rural|rural banks?|gramin|grama banks?|\brrbs?\b"),
    ("Local area", r"local area|\blabs\b"),
    ("Small finance", r"small finance|\bsfbs?\b"),
    ("Payments", r"payments? banks?"),
    ("Public", r"public sector|public banks?"),
    ("Private", r"private sector|private banks?"),
    ("Foreign", r"foreign banks?"),
    ("cooperatives", r"cooperative|sahakari"),
]


CITY_NAMES = {b["city"] for b in BANKS if b.get("city")}
LOCATION_NAMES = [(name, re.compile(r"\b" + re.escape(normalized(name)) + r"\b"))
                  for name in sorted(STATES | CITY_NAMES, key=len, reverse=True) if normalized(name)]


def directory_list(query, previous):
    q = normalized(query)
    places = [name for name, pattern in LOCATION_NAMES if pattern.search(q)]
    state = next((name for name in places if name in STATES), "")
    city = next((name for name in places if name in CITY_NAMES and name not in STATES), "")
    group = next((g for g, pat in GROUP_PATTERNS if re.search(pat, q)), "")
    continuing = previous.get("intent") == "directory_list"
    asking = bool(re.search(r"\b(list|which|show|find|name|names|all|many|any|directory|banks|rrbs|dccbs|sfbs)\b", q))
    if not asking and not (continuing and (state or city or group) and len(q.split()) <= 8):
        return None
    if not (state or city or group or re.search(r"\b(list|all|many|directory)\b.*\bbanks\b", q)):
        return None
    if not asking or (continuing and re.search(r"\b(and|instead|what about)\b", q)):
        group = group or previous.get("group", "")
        if not state and not city:
            state, city = previous.get("state", ""), previous.get("city", "")
    banks = [b for b in BANKS if (not state or state in b["states"]) and (not city or city == b.get("city")) and
             (not group or b["group"] == group or (group == "cooperatives" and "cooperative" in b["group"].lower()))]
    label = "cooperative" if group == "cooperatives" else group.lower()
    heading = f"The directory lists {len(banks)} {label + ' ' if label else ''}bank{'s' if len(banks) != 1 else ''}"
    if state or city:
        heading += " with a recorded location in " + ", ".join(p for p in (city, state) if p)
    shown = sorted(banks, key=lambda b: b["name"])[:12]
    content = heading + "."
    if shown:
        content += "\n\n" + "\n".join("• " + b["name"] for b in shown)
    if len(banks) > len(shown):
        content += "\n\nUse the bank directory filters to see the full list."
    if (state or city) and not group:
        content += "\n\nLocation filters use directory records. National branch networks are outside this index."
    sources = [{"title":"Institution directory", "publisher":REGISTRIES[r][0], "url":REGISTRIES[r][1]}
               for r in dict.fromkeys(b["registry"] for b in banks)]
    return dict(answer=content, sources=sources, banks=[], docs=[], mode="guide",
                intent="directory_list", state=state, city=city, group=group)
    if re.search(r"\b(loan|loans|deposit|deposits|documents|account|accounts|insured|insurance|kyc|sponsor|charges|rates|claims|transfer|scheme|complaint)\b", q):
        return None
