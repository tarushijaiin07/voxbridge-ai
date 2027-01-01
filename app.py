import os, csv, json, re, uuid, urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

URL = os.getenv("LLM_URL", "")
KEY = os.getenv("LLM_KEY", "")
MODEL = os.getenv("LLM_MODEL", "")
csv.field_size_limit(10**7)
HERE = os.path.dirname(os.path.abspath(__file__))
DRAFTS = {}  # kept in memory; cleared when the server restarts

# invented sample records, for the demo only
MEMORY = [("80", "paper", "80 GSM maplitho paper, last quote Rs 70/kg, 30% advance"),
          ("100", "kraft", "100 GSM kraft paper, last quote Rs 48/kg"),
          ("300", "board", "300 GSM duplex board, last order 2 tonnes")]

def load_examples():
    path = os.path.join(HERE, "adapted.csv")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return []
    def pick(names):
        cols = [c for c in rows[0] if any(n in c.lower() for n in names)]
        cols.sort(key=lambda c: "enhanced" not in c.lower())
        return cols[0] if cols else None
    q = pick(["prompt", "input", "instruction"])
    a = pick(["completion", "output", "response", "reply"])
    return [(r[q], r[a]) for r in rows if q and a and r[q] and r[a]]

EXAMPLES = load_examples()

# money or commitment words, in English, Hinglish and Hindi script
RISKY = re.compile(
    r"₹|%|\$|\brs\b\.?|\brupee\w*|\brupay\w*|\brate\w*|\bpric\w*|\bdiscount\w*|\bpayment\w*|"
    r"\badvance\b|\bcredit\b|\budh?aa?r\b|\bkam\b|\bda+m\b|\bbhav\b|\bkimat\b|\bpais[ae]\b|"
    r"\blakh\w*|\bquot\w*|\binvoice\w*|\bgst\b|\brefund\w*|\bcontract\w*|\bcommission\b|"
    r"\bconfirm\w*\W+(?:\w+\W+){0,3}order|\border\W+(?:\w+\W+){0,3}confirm\w*|"
    r"रुप|रेट|दाम|भाव|कीमत|छूट|डिस्काउंट|पेमेंट|भुगतान|एडवांस|उधार|पैस|लाख|कम कर|ऑर्डर कन्फर्म", re.I)

def reasons(*texts):
    return sorted({m.group(0).lower() for m in RISKY.finditer(" ".join(texts))})

def words(s):
    return set(re.findall(r"\w+", s.lower()))

def ask_model(text):
    if not (URL and KEY and MODEL):
        raise RuntimeError("Server is missing LLM_URL, LLM_KEY or LLM_MODEL")
    best = sorted(EXAMPLES, key=lambda e: -len(words(e[0]) & words(text)))[:3]
    system = (
        "You turn an Indian trader's Hindi, Hinglish or English voice note into professional "
        "English messages. Remove filler words. Never invent prices, dates, quantities or names. "
        "Return only JSON with keys: email (with a subject line), whatsapp (short), "
        "needs_approval (true if it commits to price, discount, payment, credit or an order), "
        "intent (object with string keys intent, language, commodity, gsm, grade, qty, price, "
        "terms, tone; empty string if not stated).")
    if best:
        system += "\nStyle examples only, do not copy facts:\n" + "\n".join(
            f"Note: {q}\nReply: {a}" for q, a in best)
    body = {"model": MODEL, "messages": [{"role": "system", "content": system},
                                         {"role": "user", "content": text}]}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {
        "Content-Type": "application/json", "Authorization": "Bearer " + KEY,
        "User-Agent": "voxbridge"})
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.load(r)["choices"][0]["message"]["content"]
    found = re.search(r"\{.*\}", out, re.S)
    if not found:
        raise RuntimeError("The model reply was not readable. Please try again.")
    return json.loads(found.group(0))

def state(d):
    return {"gate": d["gate"], "reasons": d["reasons"], "approved": d["approved"]}

def check(d, model_flag=False):
    found = reasons(d["note"], d["email"], d["whatsapp"])
    if model_flag:
        d["model_flag"] = True  # the model may raise to AMBER, never lower it
    if d["model_flag"]:
        found = found or ["flagged by the assistant"]
    d["reasons"] = found
    d["gate"] = "AMBER" if found else "GREEN"

def draft(text):
    m = ask_model(text)
    d = {"note": text, "email": str(m["email"]), "whatsapp": str(m["whatsapp"]),
         "approved": False, "model_flag": False}
    check(d, m.get("needs_approval") in (True, "true"))
    key = uuid.uuid4().hex
    DRAFTS[key] = d
    intent = m.get("intent") or {}
    low = (text + " " + str(intent.get("commodity", ""))).lower()
    memory = [note for gsm, item, note in MEMORY
              if re.search(rf"\b{gsm}\b", low) and item in low]
    return {"id": key, "email": d["email"], "whatsapp": d["whatsapp"],
            "intent": intent, "memory": memory, **state(d)}

def act(action, body):
    d = DRAFTS.get(body.get("id"))
    if not d:
        return 404, {"error": "Draft expired. Please create it again."}
    if (body["email"], body["whatsapp"]) != (d["email"], d["whatsapp"]):
        d.update(email=body["email"], whatsapp=body["whatsapp"], approved=False)
        check(d)
    if action == "approve":
        d["approved"] = True
    if action == "send":
        if d["gate"] == "AMBER" and not d["approved"]:
            return 403, {"error": "Approval is needed before sending."}
        return 200, {"sent": "simulated"}
    return 200, state(d)

class Handler(BaseHTTPRequestHandler):
    def reply(self, code, data, kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_GET(self):
        with open(os.path.join(HERE, "index.html"), "rb") as f:
            self.reply(200, f.read(), "text/html")

    do_HEAD = do_GET

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            action = self.path.strip("/")
            if action == "draft":
                code, out = 200, draft(body["text"])
            elif action in ("edit", "approve", "send"):
                code, out = act(action, body)
            else:
                code, out = 404, {"error": "Not found"}
        except Exception as e:
            code, out = 500, {"error": str(e)}
        self.reply(code, json.dumps(out).encode())

if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    print(f"Running on port {port} with {len(EXAMPLES)} Adaption examples")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
