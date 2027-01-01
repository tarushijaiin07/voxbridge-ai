import os, csv, json, re, urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

URL = os.getenv("LLM_URL", "")      # full .../chat/completions address
KEY = os.getenv("LLM_KEY", "")
MODEL = os.getenv("LLM_MODEL", "")
csv.field_size_limit(10**7)
HERE = os.path.dirname(os.path.abspath(__file__))

def load_examples():
    """Read the dataset exported from Adaption (adapted.csv)."""
    if not os.path.exists(os.path.join(HERE, "adapted.csv")):
        return []
    with open(os.path.join(HERE, "adapted.csv"), encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return []
    def pick(words):
        cols = [c for c in rows[0] if any(w in c.lower() for w in words)]
        cols.sort(key=lambda c: "enhanced" not in c.lower())
        return cols[0] if cols else None
    q = pick(["prompt", "input", "instruction"])
    a = pick(["completion", "output", "response", "reply"])
    return [(r[q], r[a]) for r in rows if q and a and r[q] and r[a]]

EXAMPLES = load_examples()

# words that mean money or commitments: the owner must approve these
RISKY = re.compile(
    r"₹|%|\$|\brs\.?\s*\d|\brs\b|\brupee|\brupay|\brate\b|\brates\b|\bprice|\bpricing|"
    r"\bdiscount|\bcontract|\bquotation|\bquote\b|\badvance\b|\bpayment|\binvoice|\bgst\b|"
    r"\brefund|\bdaam\b|\bdam\b|\bkimat|\bpaisa|\bpaise|\blakh|\bcommission|\bagreement|\bpenalty",
    re.I)

def words(s):
    return set(re.findall(r"\w+", s.lower()))

def draft(text, channel):
    if not (URL and KEY and MODEL):
        raise RuntimeError("Server is missing LLM_URL, LLM_KEY or LLM_MODEL")
    best = sorted(EXAMPLES, key=lambda e: -len(words(e[0]) & words(text)))[:3]
    system = (f"You turn a business owner's Hindi/Hinglish/English voice note into a "
              f"professional English {channel} message. Never invent prices, dates or names. "
              "Return only the message.")
    if best:
        system += "\nStyle examples:\n" + "\n".join(f"Note: {q}\nReply: {a}" for q, a in best)
    body = {"model": MODEL, "messages": [{"role": "system", "content": system},
                                         {"role": "user", "content": text}]}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {
        "Content-Type": "application/json", "Authorization": "Bearer " + KEY,
        "User-Agent": "voxbridge"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["choices"][0]["message"]["content"]

class Handler(BaseHTTPRequestHandler):
    def send(self, code, data, kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        with open(os.path.join(HERE, "index.html"), "rb") as f:
            self.send(200, f.read(), "text/html")

    def do_POST(self):
        try:
            d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            reply = draft(d["text"], d["channel"])
            risky = bool(RISKY.search(d["text"] + " " + reply))
            out = {"reply": reply, "needs_approval": risky, "examples": len(EXAMPLES)}
            self.send(200, json.dumps(out).encode())
        except Exception as e:
            self.send(500, json.dumps({"error": str(e)}).encode())

if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    print(f"Running on port {port} with {len(EXAMPLES)} Adaption examples")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
