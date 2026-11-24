"""Search the reviewed Indian banking corpus, with explicit bank and topic boundaries."""
import hashlib
import json
import math
import re
from collections import Counter
from directory import BANKS, BANK_BY_NAME, REGISTRIES, DATA, extract, named_banks
from urllib.parse import urlsplit

REVIEWED = "2026-11-24"
GENERAL = json.loads((DATA / "processes.json").read_text(encoding="utf-8"))
STOP = set("a an and are as at bank banking banks be by can could do does for from have how i in india indian is it me my of on or please process should steps tell that the their them there this to want what which with would you your about explain some any need needed required requirements particular".split())
GENERIC = set("account document application eligibility fee charge rate interest detail time take much long list open apply check next step current".split())
ALIASES = {"documents":"document", "documentation":"document", "charges":"charge", "fees":"fee", "rates":"rate", "savings":"saving", "accounts":"account", "loans":"loan", "deposits":"deposit", "opening":"open", "payments":"payment", "transfers":"transfer", "housing":"home", "house":"home", "mortgage":"home", "vkyc":"kyc", "identification":"identity", "withdrawals":"withdrawal", "applying":"apply", "eligibile":"eligibility", "eligible":"eligibility", "creditcard":"credit card", "netbanking":"internet banking", "fixed":"fixed", "fd":"fixed deposit", "salary":"salaried", "proofs":"document", "papers":"document", "kyc":"kyc"}

def tokens(value):
    value = re.sub(r"\b(?:net|online|e)[ -]?banking\b", "internet banking", value, flags=re.I)
    words = re.findall(r"[a-z0-9]+", value.lower())
    return [term for word in words if word not in STOP for term in ALIASES.get(word, word).split()]

def issuer(url):
    host = urlsplit(url).hostname or ""
    return next((b["name"] for b in BANKS if b.get("domain") and (host == b["domain"].removeprefix("www.") or host.endswith("." + b["domain"].removeprefix("www.")))), "")

DOCS = []
for item in GENERAL:
    DOCS.append(dict(item, bank=issuer(item["url"]), shared=True))
for bank in BANKS:
    for guide in bank["guides"]:
        DOCS.append(dict(guide, bank=bank["name"], shared=False))
for doc in DOCS:
    key = doc["bank"] + "|" + doc["title"] + "|" + doc["category"]
    doc["id"] = hashlib.sha256(key.encode()).hexdigest()[:16]
    doc["publisher"] = doc["bank"] or (urlsplit(doc["url"]).hostname or "").removeprefix("www.")
    doc["heading"] = set(tokens(doc["title"] + " " + doc["terms"]))
    doc["title_terms"] = set(tokens(doc["title"]))
    doc["words"] = Counter(tokens(doc["body"]) + list(doc["heading"]) * 4)
frequencies = Counter(term for doc in DOCS for term in doc["words"])
IDF = {term: math.log(1 + (len(DOCS) - freq + 0.5) / (freq + 0.5)) for term, freq in frequencies.items()}
BY_ID = {d["id"]:d for d in DOCS}
FACETS = GENERIC | set("also then those instead other same there its cost bring paperwork one more now else why ready does prepare get long take provide need submit online offline branch can minimum maximum age me tell if my and next happen happens required necessary needed will would show details after before day days when long takes many available time how timeline turnaround only any charge fees cost costs price interest amount balance threshold please provide exactly specific who qualify qualifies followup".split())
STOP.update("set up go here get some just through should using use like would know able have new".split())

def source(doc):
    return {k: doc[k] for k in ("title", "url", "publisher")}

def public_catalog():
    return {"reviewed": REVIEWED, "registries": REGISTRIES, "banks": [{k:v for k,v in b.items() if k != "guides"} for b in BANKS],
            "guides": [dict({k:d[k] for k in ("id","title","category","body","url","publisher","bank","shared","terms")}, groups=d.get("groups", [])) for d in DOCS]}

def without_bank(query, banks):
    return extract(query)[1] if banks else query

def retrieve(query, history, selected=None):
    explicit = named_banks(query)
    previous = history[-1] if history else {}
    banks = explicit or ([selected] if selected else [] if selected is not None else previous.get("banks", []))
    clean = without_bank(query, banks)
    terms = set(tokens(clean))
    previous_topic = next((turn for turn in reversed(history) if turn.get("sources")), {})
    prior = [BY_ID[i] for i in previous_topic.get("docs", []) if i in BY_ID]
    if not prior:
        previous_sources = previous_topic.get("sources", [])
        prior = [d for s in previous_sources for d in DOCS if d["title"] == s["title"] and d["url"] == s["url"]]
    followup = not (terms - FACETS) or bool(re.search(r"\b(it|that|these|those|same|instead)\b", clean, re.I) and len(terms)<6)
    if prior and followup:
        terms |= set(tokens(prior[0]["title"]))
    if not terms and banks:
        terms = {"open", "saving", "account"}
    # A word such as "loan" cannot substantiate an answer about a different product.
    product_terms = terms & {"personal","gold","education","student","car","vehicle","home","agricultural","mudra"} if "loan" in terms else set()
    if product_terms & {"student","education"}:
        product_terms.update(("student","education"))
    if product_terms & {"car","vehicle"}:
        product_terms.update(("car","vehicle","auto"))
    rails = terms & {"upi","imps","neft","rtgs","fastag","aeps","nach","ppf","scss","nro","nre","fcnr"}
    ranked = []
    for doc in DOCS:
        if doc.get("groups") and banks and not all(BANK_BY_NAME[b]["group"] in doc["groups"] for b in banks):
            continue
        if doc["bank"] and banks and doc["bank"] not in banks:
            continue
        if not banks and not doc["shared"]:
            continue
        if product_terms and not product_terms.intersection(doc["heading"]):
            continue
        if rails and not rails.intersection(doc["heading"]):
            continue
        hits = terms & doc["heading"]
        if not hits or (not hits - GENERIC and len(hits)<2):
            continue
        score = sum(IDF[t] * (1 + math.log1p(doc["words"][t])) for t in terms & doc["words"].keys())
        score += sum(1.7 * IDF[t] for t in hits) + sum(3 * IDF[t] for t in terms & doc["title_terms"])
        score *= (0.5 + len(hits) / max(1, len(terms)))
        if banks and doc["bank"] in banks:
            score *= 1.6
        ranked.append((score,doc))
    ranked.sort(key=lambda x:-x[0])
    best = [d for s,d in ranked if s >= ranked[0][0]*0.74][:4]
    if len(banks)>1:
        # Give each requested issuer a place in a comparison when evidence matches.
        best = [next((d for _,d in ranked if d["bank"]==b),None) for b in banks] + best
        best = list({d["id"]:d for d in best if d}.values())[:6]
    return banks,best
