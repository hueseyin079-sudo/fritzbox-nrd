#!/usr/bin/env python3
"""Baut eine NRD-Sperrliste (neu registrierte Domains der letzten N Tage) fuer die FRITZ!Box.
Quelle: WhoisDS.com (kostenloser NRD-Feed, frei nutzbar). Bekannte Top-Seiten (Tranco Top 1M)
und Hosting-Plattformen werden nie gesperrt."""
import base64, datetime, io, sys, urllib.request, zipfile, csv
DAYS = int(sys.argv[2]) if len(sys.argv) > 2 else 7
UA = {"User-Agent": "Mozilla/5.0 (fritzbox-nrd list builder)"}
def fetch(url, t=120):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t).read()
today = datetime.datetime.now(datetime.timezone.utc).date()
doms, ok = set(), []
for i in range(1, DAYS + 1):
    d = (today - datetime.timedelta(days=i)).isoformat()
    key = base64.b64encode(f"{d}.zip".encode()).decode()
    try:
        z = zipfile.ZipFile(io.BytesIO(fetch(f"https://www.whoisds.com//whois-database/newly-registered-domains/{key}/nrd")))
        n = 0
        for name in z.namelist():
            for line in z.read(name).decode("utf-8", "ignore").splitlines():
                line = line.strip().lower()
                if line and "." in line and " " not in line:
                    doms.add(line); n += 1
        ok.append(f"{d}:{n}"); print("OK", d, n)
    except Exception as e:
        print("FEHLER", d, e)
if len(ok) < max(3, DAYS // 2):
    sys.exit(f"Zu wenige Tage geladen ({len(ok)}), alte Liste bleibt bestehen")
top = set()
try:
    zz = zipfile.ZipFile(io.BytesIO(fetch("https://tranco-list.eu/top-1m.csv.zip")))
    for row in csv.reader(io.StringIO(zz.read(zz.namelist()[0]).decode())):
        top.add(row[1].lower())
    print("Tranco:", len(top))
except Exception as e:
    print("Tranco nicht geladen:", e)
PLATFORMS = ("github.io","vercel.app","netlify.app","pages.dev","web.app","firebaseapp.com","herokuapp.com","blogspot.com","wixsite.com","workers.dev")
out = sorted(d for d in doms if d not in top and not d.endswith(PLATFORMS))
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
with open(sys.argv[1] if len(sys.argv) > 1 else "nrd.txt", "w") as f:
    f.write(f"[Adblock Plus]\n! Title: Neu registrierte Domains (letzte {DAYS} Tage)\n! Updated: {now}\n"
            f"! Days: {', '.join(ok)}\n! Entries: {len(out)}\n! Source: WhoisDS.com free NRD feed\n")
    f.writelines(f"||{d}^\n" for d in out)
print("Eintraege:", len(out))
