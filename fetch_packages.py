#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKINDU STORE - package price builder  (needs only Python 3, no extra libraries)

Reads the package lists of every game from  Baasil Topup  (and, best effort, from  Codashop LK),
prices them, and writes  baasil-packages.json  -> then use  Admin > Games > "Import Packages".

PRICE RULE (per package)
   Baasil only / Baasil is the cheapest  ->  Baasil price  x 1.20
   Codashop is cheaper than Baasil       ->  Codashop price x 1.25
   (a package that only exists on Codashop uses Codashop x 1.25)
Games / packages that are already in your store are skipped by the Admin importer (matched by package name).

USAGE (run it inside the website folder, next to app.js):
   python fetch_packages.py                 all games  (about 150 pages, ~5 minutes - it waits 1.2 s between pages)
   python fetch_packages.py pubgm 8-ball-pool     only these store slugs
   python fetch_packages.py --no-codashop   Baasil only
"""
import json, re, sys, time, urllib.request, urllib.error
from html.parser import HTMLParser

BAASIL_MARKUP, CODA_MARKUP, DELAY = 1.20, 1.25, 1.2
UA = "Mozilla/5.0 (compatible; SakinduStorePriceCheck/1.0)"

# store game slug -> Baasil game page slug (checked against baasiltopup.com/games)
BAASIL_SLUG = {
 "8-ball-pool": "8-ball-pool",
 "ace-racer": "ace-racer",
 "acecraft": "acecraft",
 "afk-journey": "afk-journey",
 "age-of-empires-mobile": "age-of-empires-mobile",
 "aniimo": "aniimo",
 "arena-breakout": "arena-breakout",
 "arena-of-valor-rov": "arena-of-valor-rov",
 "arknight-endfield": "arknight-endfield",
 "asphalt9": "asphalt-9-legends",
 "astra-knights-of-veda": "astra-knights-of-veda",
 "astral-guardians-cyber-fate": "astral-guardians-cyber-fantasy",
 "azur-lane": "azur-lane",
 "be-the-king": "be-the-king",
 "black-clover-m-asia": "black-clover-m-asia",
 "bleach-soul-resonance": "bleach-soul-resonance",
 "blockman-go": "blockman-go",
 "bloodstrike": "blood-strike",
 "cats-crash-arena-turbo-stars": "cats-crash-arena-turbo-stars",
 "chamet": "chamet",
 "civilization-eras-allies": "civilization-eras-and-allies",
 "codm": "call-of-duty-mobile-garena",
 "cooking-adventure": "cooking-adventure",
 "crossfire-legend": "crossfire-legend",
 "crossout-mobile": "crossout-mobile",
 "crystal-of-atlan": "crystal-of-atlan",
 "delta-force-garena": "delta-force-garena",
 "delta-force-pc": "delta-force-pc",
 "destiny-rising": "destiny-rising",
 "dragon-nest-m-classic": "dragon-nest-m-classic",
 "dragon-raja": "dragon-raja",
 "dragonheir-silent-gods": "dragonheir-silent-gods",
 "duet-night-abyss": "duet-night-abyss",
 "dunk-city-dynasty": "dunk-city-dynasty",
 "dynasty-heroes-legend-samkok": "dynasty-heroes-legend-samkok",
 "ea-sports-fc-mobile": "ea-sports-fc-mobile",
 "echocalypse-scarlet-covenant": "echocalypse-scarlet-covenant",
 "eggy-party": "eggy-party",
 "enhypen": "enhypen",
 "etheria-restart": "etheria-restart",
 "eve-echoes": "eve-echoes",
 "farlight84": "farlight-84",
 "football-master-2": "football-master-2",
 "gangstar-mirage-city": "gangstar-mirage-city",
 "garena-delta-force": "garena-delta-force",
 "garena-undown": "garena-undawn",
 "genshin-impact": "genshin-impact",
 "ghost-story-love-destiny": "ghost-story-love-destiny",
 "goddess-of-victory-nikke": "goddess-of-victory-nikke",
 "golden-spatula": "golden-spatula",
 "growtopia": "growtopia",
 "hago": "hago",
 "haikyu-fly-high": "haikyu-fly-high",
 "harry-potter-magic-awakened": "harry-potter-magic-awakened",
 "hatsune-miku": "hatsune-miku",
 "heartopia": "heartopia",
 "heaven-burns-red": "heaven-burns-red",
 "hero-clash": "hero-clash",
 "higgs-games-island": "higgs-games-island",
 "honkai-impact-3rd": "honkai-impact-3rd",
 "honkai-star-rail": "honkai-star-rail",
 "honor-of-kings": "honor-of-king",
 "identity-v": "identity-v",
 "king-of-avalon": "king-of-avalon",
 "kings-choice": "kings-choice",
 "kingshot": "kingshot",
 "kurokos-basketball-sr": "kurokos-basketball-sr",
 "last-hunter-k-seoul": "last-hunter-k-seoul",
 "league-of-legends-pc": "league-of-legends-pc",
 "league-of-legends-wild-rift": "league-of-legends-wild-rift",
 "life-makeover": "life-makeover",
 "lifeafter": "lifeafter",
 "light-of-thel-new-era": "light-of-thel-new-era",
 "likee": "likee",
 "lineage-w": "lineage-w",
 "lita": "lita",
 "livu": "livu",
 "love-and-deepspace": "love-and-deepspace",
 "love-nikki": "love-nikki",
 "magic-chess": "magic-chess",
 "maplestory-m": "maplestory-m",
 "marvel-duel": "marvel-duel",
 "marvel-mystic-mayhem": "marvel-mystic-mayhem",
 "marvel-rivals": "marvel-rival",
 "mecha-break": "mecha-break",
 "metal-slug-awakening": "metal-slug-awakening",
 "mobile-legend-2": "mobile-legend-2",
 "mobile-legend-special": "mobile-legend-special",
 "mobile-legends": "mobile-legend",
 "mobile-legends-adventure": "mobile-legends-adventure",
 "modern-strike-online": "modern-strike-online",
 "modern-warships-naval-battle": "modern-warships-naval-battles",
 "mongil-star-dive": "mongil-star-dive",
 "monster-hunter-outlanders": "monster-hunter-outlanders",
 "moonlight-blade-m": "moonlight-blade-m",
 "mu-origin-2": "mu-origin-2",
 "mu-origin-3": "mu-origin-3",
 "my-singing-monsters": "my-singing-monsters",
 "neverness-to-everness": "neverness-to-everness",
 "once-human": "once-human",
 "one-punch-man-the-strongest": "one-punch-man-the-strongest",
 "onmyoji-arena": "onmyoji-arena",
 "overmortal-idle": "overmortal-idle",
 "oxide-survival-island": "oxide-survival-island",
 "path-to-nowhere": "path-to-nowhere",
 "pixel-gun-3d": "pixel-gun-3d",
 "pokemon-unite": "pokemon-unite",
 "project-entropy": "project-entropy",
 "pubgm": "pubg-mobile",
 "punishing-gray-raven": "punishing-gray-raven",
 "puzzles-and-survival": "puzzles-and-survival",
 "racing-master": "racing-master",
 "racing-master-latam": "racing-master-latam",
 "ragnarok-idle-adventure": "ragnarok-idle-adventure-plus",
 "ragnarok-m-classic": "ragnarok-m-classic",
 "ragnarok-origin": "ragnarok-origin",
 "ragnarok-x-next-generation": "ragnarok-x-next-generation",
 "rainbow-six-mobile": "rainbow-six-mobile",
 "rememento-white-shadows": "rememento-white-shadows",
 "revelation-infinite-journey": "revelation-infinite-journey",
 "rotaeno": "rotaeno",
 "saint-seiya-awakening": "saint-seiya-awakening",
 "shining-nikki": "shining-nikki",
 "silver-and-blood": "silver-and-blood",
 "sky-children-of-the-light": "sky-children-of-the-light",
 "snowbreak-containment-zone": "snowbreak-containment-zone",
 "soul-land-new-world": "soul-land-new-world",
 "soulchill": "soulchill",
 "spring-valley-farm-adventure": "spring-valley-farm-adventures",
 "star-resonance": "star-resonance",
 "starfall-fantasy-neverland": "starfall-fantasy-neverland",
 "starmaker": "starmaker",
 "state-of-survival": "state-of-survival",
 "stella-sora": "stella-sora",
 "stormshot": "stormshot",
 "stumble-guys": "stumble-guys",
 "super-sus": "super-sus",
 "sword-of-justice": "sword-of-justice",
 "t3-arena": "t3-arena",
 "tarisland": "tarisland",
 "teamfight-tactics": "teamfight-tactics",
 "teen-patti-gold": "teen-patti-gold",
 "the-ants": "the-ants",
 "the-division-resurgence": "the-division-resurgence",
 "tom-and-jerry-chase": "tom-and-jerry-chase",
 "tomb-busters": "tomb-busters",
 "tower-of-fantasy": "tower-of-fantasy",
 "valorant-sg-pc": "valorant-pc",
 "warspear": "warspear",
 "watcher-of-realms": "watcher-of-realms",
 "where-winds-meet": "where-wind-meet",
 "whiteout-survival": "whiteout-survival",
 "wuthering-waves": "wuthering-wave",
 "zenless-zone-zero": "zenless-zone-zero",
 "zepeto": "zepeto",
 "zing-card": "zing-card"
}
# store game slug -> Codashop LK slug. Unknown ones are tried with the Baasil slug / store slug; a 404 is simply skipped.
CODA_SLUG = {"mobile-legends": "mobile-legends", "ea-sports-fc-mobile": "ea-sports-fc-mobile", "pubgm": "pubg-mobile",
             "genshin-impact": "genshin-impact", "honkai-star-rail": "honkai-star-rail", "zenless-zone-zero": "zenless-zone-zero",
             "valorant-sg-pc": "valorant", "wuthering-waves": "wuthering-waves", "honor-of-kings": "honor-of-kings",
             "league-of-legends-wild-rift": "league-of-legends-wild-rift", "magic-chess": "magic-chess-gogo", "codm": "call-of-duty-mobile"}

def get(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (404, 410): return None
            time.sleep(2 * (attempt + 1))
        except Exception:
            time.sleep(2 * (attempt + 1))
    return None

class Lines(HTMLParser):
    """page -> a list of visible text lines (every block element starts a new line)"""
    BLOCK = {"p","div","li","tr","td","th","h1","h2","h3","h4","h5","h6","section","article","button","a","span","br","img","table","ul","ol","label"}
    def __init__(self):
        super().__init__(); self.out = []; self.cur = []; self.skip = 0
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"): self.skip += 1
        if tag in self.BLOCK: self.flush()
    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self.skip: self.skip -= 1
        if tag in self.BLOCK: self.flush()
    def handle_data(self, d):
        if not self.skip: self.cur.append(d)
    def flush(self):
        t = re.sub(r"\s+", " ", "".join(self.cur)).strip()
        if t: self.out.append(t)
        self.cur = []

def lines_of(html):
    p = Lines(); p.feed(html); p.flush(); return p.out

PRICE = re.compile(r"^(?:Rs\.?|LKR)\s*([\d,]+(?:\.\d+)?)$", re.I)
NOISE = {"details", "add to cart", "from", "buy now", "select", "new", "hot", "sold out", "your cart", "package", "price (lkr)", "price"}

def parse_packages(html):
    """label line followed by a price line ('Rs.390.00' / 'Rs. 390' / 'From' + 'Rs. 310')  ->  [(label, price)]"""
    L = lines_of(html); out = {}; i = 0
    for i, line in enumerate(L):
        m = PRICE.match(line)
        if not m: continue
        price = float(m.group(1).replace(",", ""))
        j = i - 1
        while j >= 0 and (L[j].lower() in NOISE or PRICE.match(L[j])): j -= 1
        if j < 0 or price <= 0: continue
        label = L[j]
        if len(label) > 70 or label.lower() in NOISE or label.endswith(":"): continue
        if label.isupper() and len(label) > 3:      # "100 FC POINTS" -> "100 FC Points" (short words like UC / FC / VP stay capital)
            label = " ".join(w if (not w.isalpha() or len(w) <= 3) else w.capitalize() for w in label.split())
        out.setdefault(label.lower(), (label, price))
    return list(out.values())

WORDS_DROP = {"extra", "bonus", "top", "up", "first", "pack", "the", "of"}
def key(label):
    """same product on two sites: numbers added up + unit words ('57 + 3 Extra UC' == '60 UC')"""
    nums = [int(n.replace(",", "")) for n in re.findall(r"\d[\d,]*", label.replace(" 000", "000"))]
    words = tuple(sorted(w.rstrip("s") for w in re.findall(r"[a-z]+", label.lower()) if w not in WORDS_DROP))
    return (sum(nums), words) if nums else (0, words)

def store_games():
    s = open("app.js", encoding="utf-8").read()
    i = s.index("const defaultGames"); j = s.index("];", i)
    return re.findall(r"\{\s*slug:'([^']+)',\s*name:'([^']*)'", s[i:j])

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    use_coda = "--no-codashop" not in sys.argv
    games = [(s, n.strip()) for s, n in store_games() if s in BAASIL_SLUG and (not args or s in args)]
    result = {"source": "baasiltopup.com (+ codashop.com/en-lk when cheaper)", "markup": BAASIL_MARKUP,
              "note": "price = Baasil x 1.20, or Codashop x 1.25 when Codashop is cheaper", "games": []}
    skipped = []
    for n, (slug, name) in enumerate(games, 1):
        bs = BAASIL_SLUG[slug]
        html = get("https://baasiltopup.com/games/" + bs); time.sleep(DELAY)
        base = parse_packages(html) if html else []
        coda = []
        if use_coda:
            for cs in dict.fromkeys([CODA_SLUG.get(slug), bs, slug]):
                if not cs: continue
                h2 = get("https://www.codashop.com/en-lk/" + cs); time.sleep(DELAY)
                if h2:
                    coda = parse_packages(h2)
                    if coda: break
        cheaper = {}
        for lab, p in coda: cheaper.setdefault(key(lab), (lab, p))
        pk, used = [], set()
        for lab, p in base:
            k = key(lab); c = cheaper.get(k)
            if c and c[1] < p: pk.append({"label": lab, "price": round(c[1] * CODA_MARKUP), "base": c[1], "src": "codashop"})
            else: pk.append({"label": lab, "price": round(p * BAASIL_MARKUP), "base": p, "src": "baasil"})
            used.add(k)
        for k, (lab, p) in cheaper.items():
            if k not in used and k[0]: pk.append({"label": lab, "price": round(p * CODA_MARKUP), "base": p, "src": "codashop"})
        pk.sort(key=lambda x: x["price"])
        print("[%d/%d] %-34s baasil %-3d codashop %-3d -> %d packages" % (n, len(games), name[:34], len(base), len(coda), len(pk)))
        if pk: result["games"].append({"name": name, "match": [slug, name], "packages": pk})
        else: skipped.append(name)
    json.dump(result, open("baasil-packages.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nDONE: %d games, %d packages -> baasil-packages.json" % (len(result["games"]), sum(len(g["packages"]) for g in result["games"])))
    if skipped: print("No packages found for:", ", ".join(skipped))
    print("Next: upload baasil-packages.json with the site, then Admin > Games > Import Packages > Preview > Import.")

if __name__ == "__main__":
    main()
