import ast, base64, datetime, hmac, json, math, operator, os, re, threading, time, urllib.error, urllib.parse, urllib.request, uuid
from collections import Counter, defaultdict, deque
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
KB_DIR = os.path.join(ROOT, "knowledge")
PERSONA_DIR = os.path.join(ROOT, "personas")
SANDBOX_AVATAR = "dd73ea75-1218-4ef3-92ce-606d5f7fbc0a"
UA = "pro-avatar/2.0"
MAX_BODY = 6 * 1024 * 1024


BOOT_ENV = {k: v for k, v in os.environ.items() if v.strip()}
_ENV_MTIME = None


def load_env():
    global _ENV_MTIME
    p = os.path.join(ROOT, ".env")
    if not os.path.exists(p):
        return
    try:
        mt = os.stat(p).st_mtime_ns
    except OSError:
        return
    if mt == _ENV_MTIME:
        return
    _ENV_MTIME = mt
    with open(p, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                if k.strip() not in BOOT_ENV:  # real environment variables (hosting, start-public.bat) win over .env
                    os.environ[k.strip()] = v.strip().strip('"').strip("'")


def env(name, default=""):
    return os.environ.get(name, default).strip() or default


def has_key(name):
    v = os.environ.get(name, "").strip()
    return bool(v) and not v.startswith("PASTE")


def flag(name, default="true"):
    return env(name, default).lower() != "false"


load_env()
PORT = int(os.environ.get("PORT", "8000"))
HOST = env("HOST", "127.0.0.1")
# Where runtime files (usage.json, feedback.jsonl, avatar.json) are written. Defaults to the app folder (start.bat);
# the Docker setup points it at a named volume so they survive rebuilds.
DATA_DIR = env("DATA_DIR", ROOT)
os.makedirs(DATA_DIR, exist_ok=True)


def pick_list(j):
    d = j.get("data", j) if isinstance(j, dict) else j
    if isinstance(d, list):
        return d
    if isinstance(d, dict):
        for k in ("results", "items", "avatars", "data"):
            if isinstance(d.get(k), list):
                return d[k]
    return []


def err_text(j):
    if isinstance(j, dict):
        if isinstance(j.get("error"), dict) and j["error"].get("message"):
            return str(j["error"]["message"])
        if j.get("message"):
            return str(j["message"])
        if j.get("detail"):
            return json.dumps(j["detail"])[:300]
    return json.dumps(j)[:300]


def http_json(method, url, headers=None, body=None, timeout=30):
    h = {"User-Agent": UA, "Content-Type": "application/json", **(headers or {})}
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except Exception:
            return e.code, {"error": {"message": str(e)}}
    except Exception as e:
        return 502, {"error": {"message": str(e)}}


# ------------------------------------------------------------------ knowledge base (BM25)
STOP = set("a an the is are was were be been am do does did of to in on at for and or but with by from as it its this that these those what which who whom how why when where can could would should will shall may might i you he she we they me my your our their about tell please give".split())


def tok(s):
    out = []
    for t in re.split(r"[\s\.,;:!?()\[\]{}\"'“”‘’।|/\\\-—–_*#>`]+", s.lower()):
        if len(t) > 1:
            if len(t) > 3 and t.endswith("s") and t.isascii():
                t = t[:-1]
            out.append(t)
    return out


class KB:
    def __init__(self):
        self.sig, self.chunks, self.df, self.avg = None, [], {}, 1.0
        self.lock = threading.Lock()

    def files(self):
        if not os.path.isdir(KB_DIR):
            return []
        return sorted(f for f in os.listdir(KB_DIR) if f.lower().endswith((".txt", ".md", ".pdf")))

    def read(self, name):
        p = os.path.join(KB_DIR, name)
        try:
            if name.lower().endswith(".pdf"):
                from pypdf import PdfReader
                return "\n\n".join((pg.extract_text() or "") for pg in PdfReader(p).pages)
            with open(p, encoding="utf-8", errors="replace") as f:
                return f.read()
        except Exception:
            return ""

    def split(self, text):
        paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        out, cur = [], ""
        for p in paras:
            while len(p) > 900:
                out.append(p[:800]); p = p[700:]
            if len(cur) + len(p) < 650:
                cur = (cur + "\n\n" + p).strip()
            else:
                if cur:
                    out.append(cur)
                cur = p
        if cur:
            out.append(cur)
        return out

    def refresh(self):
        with self.lock:
            sig = tuple((f, os.stat(os.path.join(KB_DIR, f)).st_mtime_ns) for f in self.files())
            if sig == self.sig:
                return
            self.sig, self.chunks, df = sig, [], Counter()
            for f in self.files():
                for c in self.split(self.read(f)):
                    t = tok(c)
                    self.chunks.append({"src": f, "text": c, "tf": Counter(t), "len": max(1, len(t))})
                    df.update(set(t))
            self.df = df
            self.avg = sum(c["len"] for c in self.chunks) / max(1, len(self.chunks))

    def docs(self):
        self.refresh()
        n = Counter(c["src"] for c in self.chunks)
        return [{"name": f, "chunks": n.get(f, 0)} for f in self.files()]

    def search(self, q, k=3, exclude=()):
        self.refresh()
        if not self.chunks:
            return []
        terms = [t for t in dict.fromkeys(tok(q)) if t not in STOP]
        if not terms:
            return []
        N, scored = len(self.chunks), []
        for c in self.chunks:
            if c["src"] in exclude:
                continue
            hit = [t for t in terms if t in c["tf"]]
            if not hit:
                continue
            need = 2 if len(terms) >= 4 else 1
            if len(hit) < need or len(hit) / len(terms) < 0.34:
                continue
            s = 0.0
            for t in hit:
                idf = math.log(1 + N / self.df[t])
                f = c["tf"][t]
                s += idf * f * 2.5 / (f + 1.5 * (0.25 + 0.75 * c["len"] / self.avg))
            scored.append((s, c))
        scored.sort(key=lambda x: -x[0])
        return [c for _, c in scored[:k]]

    def candidate_docs(self, exclude=("about-ava.md",), max_chars=2400):
        self.refresh()
        out, total = [], 0
        for c in self.chunks:
            if c["src"] in exclude:
                continue
            if total + len(c["text"]) > max_chars and out:
                break
            out.append(c)
            total += len(c["text"])
        return out


KBASE = KB()

# ------------------------------------------------------------------ tools
WMO = {0: "clear sky", 1: "mostly clear", 2: "partly cloudy", 3: "overcast", 45: "foggy", 48: "foggy", 51: "light drizzle",
       53: "drizzle", 55: "heavy drizzle", 61: "light rain", 63: "rain", 65: "heavy rain", 71: "light snow", 73: "snow",
       75: "heavy snow", 80: "rain showers", 81: "rain showers", 82: "violent rain showers", 95: "a thunderstorm",
       96: "a thunderstorm with hail", 99: "a thunderstorm with hail"}
TOOLS = [
    {"type": "function", "function": {"name": "get_weather", "description": "Get the current weather for a city.",
     "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}}},
    {"type": "function", "function": {"name": "get_time", "description": "Get the current date and time. Omit city for the user's local time.",
     "parameters": {"type": "object", "properties": {"city": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "calculate", "description": "Evaluate an arithmetic expression such as (12*7)/3.",
     "parameters": {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]}}},
]
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow,
       ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv, ast.USub: operator.neg, ast.UAdd: operator.pos}


def safe_eval(n):
    if isinstance(n, ast.Expression):
        return safe_eval(n.body)
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
        return n.value
    if isinstance(n, ast.BinOp) and type(n.op) in OPS:
        a, b = safe_eval(n.left), safe_eval(n.right)
        if isinstance(n.op, ast.Pow) and (abs(b) > 100 or abs(a) > 1e6):
            raise ValueError("too large")
        return OPS[type(n.op)](a, b)
    if isinstance(n, ast.UnaryOp) and type(n.op) in OPS:
        return OPS[type(n.op)](safe_eval(n.operand))
    raise ValueError("unsupported")


def geocode(city):
    base = env("OPENMETEO_GEO", "https://geocoding-api.open-meteo.com")
    code, j = http_json("GET", "%s/v1/search?name=%s&count=1&language=en&format=json" % (base, urllib.parse.quote(city)))
    r = (j.get("results") or [None])[0] if code == 200 and isinstance(j, dict) else None
    return r


def forecast(lat, lon, current):
    base = env("OPENMETEO_API", "https://api.open-meteo.com")
    code, j = http_json("GET", "%s/v1/forecast?latitude=%s&longitude=%s&current=%s&timezone=auto" % (base, lat, lon, current))
    return j if code == 200 else None


def run_tool(name, raw):
    try:
        a = json.loads(raw or "{}")
    except Exception:
        a = {}
    try:
        if name == "get_weather":
            g = geocode(str(a.get("city", ""))[:60])
            if not g:
                return {"error": "city not found"}, None
            f = forecast(g["latitude"], g["longitude"], "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m")
            c = (f or {}).get("current")
            if not c:
                return {"error": "weather service unavailable"}, None
            desc = WMO.get(c.get("weather_code"), "mixed conditions")
            place = g.get("name", "") + (", " + g["country"] if g.get("country") else "")
            body = "%s°C (feels like %s°C), %s, humidity %s%%, wind %s km/h" % (c.get("temperature_2m"), c.get("apparent_temperature"), desc, c.get("relative_humidity_2m"), c.get("wind_speed_10m"))
            return {"place": place, "summary": body}, {"icon": "🌤", "title": "Weather · " + place, "body": body}
        if name == "get_time":
            city = str(a.get("city", "") or "").strip()[:60]
            if city:
                g = geocode(city)
                f = forecast(g["latitude"], g["longitude"], "temperature_2m") if g else None
                if not f:
                    return {"error": "city not found"}, None
                dt = datetime.datetime.fromisoformat(f["current"]["time"])
                body = dt.strftime("%A %d %B %Y, %H:%M") + " (" + f.get("timezone", "local") + ")"
                title = "Time · " + g.get("name", city)
            else:
                body = datetime.datetime.now().astimezone().strftime("%A %d %B %Y, %H:%M (%Z)")
                title = "Time · your computer"
            return {"time": body}, {"icon": "🕒", "title": title, "body": body}
        if name == "calculate":
            expr = str(a.get("expression", ""))[:100]
            val = safe_eval(ast.parse(expr, mode="eval"))
            val = round(val, 10) if isinstance(val, float) else val
            return {"result": val}, {"icon": "🧮", "title": "Calculator", "body": "%s = %s" % (expr, val)}
    except Exception as e:
        return {"error": str(e)[:120]}, None
    return {"error": "unknown tool"}, None


# ------------------------------------------------------------------ usage cap
ULOCK = threading.Lock()
UFILE = os.path.join(DATA_DIR, "usage.json")


def used_today():
    try:
        with open(UFILE, encoding="utf-8") as f:
            return float(json.load(f).get(datetime.date.today().isoformat(), 0))
    except Exception:
        return 0.0


def add_usage(sec):
    with ULOCK:
        try:
            with open(UFILE, encoding="utf-8") as f:
                d = json.load(f)
        except Exception:
            d = {}
        k = datetime.date.today().isoformat()
        d = {k: float(d.get(k, 0)) + sec}
        with open(UFILE, "w", encoding="utf-8") as f:
            json.dump(d, f)
        return d[k]


def cap_seconds():
    try:
        return float(env("DAILY_MINUTES", "60")) * 60
    except ValueError:
        return 0.0


HITS = defaultdict(deque)


def multipart(fields, fname, ctype, data):
    b = uuid.uuid4().hex
    parts = [('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n' % (b, k, v)).encode() for k, v in fields.items()]
    parts.append(('--%s\r\nContent-Disposition: form-data; name="file"; filename="%s"\r\nContent-Type: %s\r\n\r\n' % (b, fname, ctype)).encode() + data + b"\r\n")
    parts.append(("--%s--\r\n" % b).encode())
    return b"".join(parts), "multipart/form-data; boundary=" + b


VOICES = {"t": 0, "list": []}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    # ---- plumbing
    def reply(self, code, data):
        b = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def err(self, code, msg):
        self.reply(code, {"error": {"message": msg}})

    def authed(self):
        pw = env("ACCESS_PASSWORD")
        if not pw:
            return True
        h = self.headers.get("Authorization", "")
        if h.startswith("Basic "):
            try:
                p = base64.b64decode(h[6:]).decode("utf-8", "replace").partition(":")[2]
                return hmac.compare_digest(p.encode(), pw.encode())
            except Exception:
                return False
        return False

    def deny(self):
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Ava"')
        self.send_header("Content-Length", "0")
        self.end_headers()

    def client_ip(self):
        # Behind the nginx gateway every request comes from the gateway's IP, so trust X-Real-IP, but only when asked to.
        if flag("TRUST_PROXY", "false") and self.headers.get("X-Real-IP"):
            return self.headers["X-Real-IP"].strip()[:64]
        return self.client_address[0]

    def limited(self, key, limit):
        q, now = HITS[(self.client_ip(), key)], time.time()
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= limit:
            return True
        q.append(now)
        return False

    def la(self):
        return env("LIVEAVATAR_BASE", "https://api.liveavatar.com")

    def sandbox(self):
        return env("LIVEAVATAR_SANDBOX", "true").lower() != "false"

    def all_voices(self):
        if VOICES["list"] and time.time() - VOICES["t"] < 600:
            return VOICES["list"]
        out = []
        for page in range(1, 6):
            code, j = http_json("GET", "%s/v1/voices?page=%d&page_size=100&voice_type=public" % (self.la(), page), {"X-API-KEY": env("LIVEAVATAR_API_KEY")})
            if code != 200:
                break
            items = [v for v in pick_list(j) if isinstance(v, dict)]
            out += items
            if len(items) < 100:
                break
        VOICES["t"], VOICES["list"] = time.time(), out
        return out

    def voice_for(self, code, name):
        c, n = code.lower(), name.lower()
        hits = []
        for v in self.all_voices():
            l = str(v.get("language", "")).lower()
            if v.get("id") and (l == c or l.startswith(c + "-") or l.startswith(c + "_") or (n and n in l)):
                hits.append(v)
        for v in hits:
            if str(v.get("gender", "")).lower() == "female":
                return str(v["id"])
        return str(hits[0]["id"]) if hits else ""

    def fixed_avatar(self, refresh=False):
        """One fixed human avatar: a female public video avatar, chosen once and remembered in avatar.json."""
        f = os.path.join(DATA_DIR, "avatar.json")
        if not refresh:
            try:
                with open(f, encoding="utf-8") as fp:
                    d = json.load(fp)
                if d.get("id"):
                    return d["id"], d.get("name", "")
            except Exception:
                pass
        items = []
        for page in range(1, 6):
            code, j = http_json("GET", "%s/v1/avatars/public?page=%d&page_size=100" % (self.la(), page), {"X-API-KEY": env("LIVEAVATAR_API_KEY")})
            if code != 200:
                break
            got = [a for a in pick_list(j) if isinstance(a, dict)]
            items += got
            if len(got) < 100:
                break
        gender = {str(v["id"]): str(v.get("gender", "")).lower() for v in self.all_voices() if v.get("id")}
        out = []
        for a in items:
            aid = a.get("id") or a.get("avatar_id")
            if not aid or str(a.get("type", "VIDEO")).upper() == "IMAGE" or a.get("is_expired"):
                continue
            if str(a.get("status", "ACTIVE")).upper() != "ACTIVE":
                continue
            dv = a.get("default_voice") if isinstance(a.get("default_voice"), dict) else {}
            out.append({"id": str(aid), "name": str(a.get("name") or aid), "female": gender.get(str(dv.get("id", "")), "") == "female"})
        out.sort(key=lambda x: (0 if x["female"] else 1, x["name"].lower()))
        if not out:
            return "", ""
        pick = out[0]
        try:
            with open(f, "w", encoding="utf-8") as fp:
                json.dump({"id": pick["id"], "name": pick["name"], "female": pick["female"]}, fp)
        except Exception:
            pass
        return pick["id"], pick["name"]

    def personas(self):
        out = []
        if os.path.isdir(PERSONA_DIR):
            for f in sorted(os.listdir(PERSONA_DIR)):
                if f.endswith(".txt"):
                    with open(os.path.join(PERSONA_DIR, f), encoding="utf-8") as fp:
                        first = fp.readline()
                    nm = first.split(":", 1)[1].strip() if first.upper().startswith("NAME:") else f[:-4]
                    out.append({"id": f[:-4], "name": nm})
        return out

    # ---- GET
    def do_GET(self):
        # Health probe for Docker: answered before the password check so the container can report "healthy".
        if self.path.split("?")[0] == "/api/health":
            return self.reply(200, {"status": "ok"})
        if not self.authed():
            return self.deny()
        load_env()
        u = urllib.parse.urlparse(self.path)
        p = u.path.lower()
        if p == "/api/auth-check":
            # Used by the nginx gateway (auth_request) so the Mock Interview pages obey the same ACCESS_PASSWORD.
            self.send_response(204)
            self.send_header("Content-Length", "0")
            return self.end_headers()
        if p == "/api/config":
            try:
                idle = float(env("IDLE_MINUTES", "15"))
            except ValueError:
                idle = 15.0
            return self.reply(200, {"idle_minutes": idle, "sandbox": self.sandbox(), "cap_seconds": cap_seconds(),
                                    "used_seconds": used_today(), "credits_per_min": float(env("CREDITS_PER_MINUTE", "2")),
                                    "whisper": has_key("GROQ_API_KEY"), "roles": self.personas(),
                                    "live_interview": flag("LIVE_INTERVIEW", "false")})
        if p == "/api/persona":
            pid = re.sub(r"[^a-z0-9-]", "", urllib.parse.parse_qs(u.query).get("id", [""])[0].lower())
            f = os.path.join(PERSONA_DIR, pid + ".txt")
            if not pid or not os.path.exists(f):
                return self.err(404, "unknown role")
            with open(f, encoding="utf-8") as fp:
                b = fp.read().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            return self.wfile.write(b)
        if p == "/api/kb":
            return self.reply(200, {"docs": KBASE.docs()})
        blocked = ("/.", "/node_modules", "/src", "/package", "/knowledge", "/personas", "/usage.json", "/feedback.jsonl", "/avatar.json", "/dockerfile")
        if p.startswith(blocked) or p.endswith((".py", ".bat", ".sh")):
            return self.send_error(403)
        super().do_GET()

    # ---- chat (streaming, tools, knowledge base)
    def chat_events(self, req):
        key, model = env("GROQ_API_KEY"), env("GROQ_MODEL", "openai/gpt-oss-120b")
        messages = [dict(m) for m in req.get("messages", []) if isinstance(m, dict)]
        if flag("KB_ENABLED") and messages:
            q = next((m.get("content", "") for m in reversed(messages) if m.get("role") == "user"), "")
            interview_mode = bool(req.get("interview_mode"))
            excl = ("about-ava.md",) if interview_mode else ()
            hits = KBASE.search(str(q), exclude=excl)
            if not hits and interview_mode:
                hits = KBASE.candidate_docs(exclude=excl)
            if hits:
                ctx = "\n\n".join("[%d] (from %s)\n%s" % (i + 1, h["src"], h["text"]) for i, h in enumerate(hits))
                note = ("\n\nCandidate uploaded documents (resume / job description / notes). Use these to ask specific, probing interview questions about the candidate's claims and fit. Do not read out file names.\n"
                        if interview_mode else
                        "\n\nKnowledge base excerpts. Use them when relevant and answer from them; if they do not contain the answer, say you do not have that information. Do not read out file names.\n")
                if messages[0].get("role") == "system":
                    messages[0]["content"] = str(messages[0].get("content", "")) + note + ctx
                else:
                    messages.insert(0, {"role": "system", "content": note.strip() + "\n" + ctx})
                yield {"t": "sources", "v": sorted({h["src"] for h in hits})}
        use_tools = flag("TOOLS_ENABLED")
        base = {"model": model, "temperature": req.get("temperature", 0.6), "max_tokens": min(int(req.get("max_tokens", 700)), 1500), "stream": True}
        if model.startswith("openai/gpt-oss"):
            base["reasoning_effort"] = req.get("reasoning_effort", "low")
        url = env("GROQ_BASE", "https://api.groq.com") + "/openai/v1/chat/completions"
        rounds = 0
        while rounds < 4:
            rounds += 1
            payload = dict(base, messages=messages)
            if use_tools:
                payload.update(tools=TOOLS, tool_choice="auto")
            rq = urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST",
                                        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key, "User-Agent": UA})
            try:
                resp = urllib.request.urlopen(rq, timeout=60)
            except urllib.error.HTTPError as e:
                try:
                    msg = err_text(json.loads(e.read()))
                except Exception:
                    msg = str(e)
                if use_tools and e.code == 400 and ("tool" in msg.lower() or "function" in msg.lower()):
                    use_tools, rounds = False, rounds - 1
                    continue
                low = msg.lower()
                if "decommission" in low or "model_not_found" in low or "does not exist" in low:
                    msg += "  (Groq retired this model. Set GROQ_MODEL in .env, e.g. openai/gpt-oss-120b)"
                yield {"t": "error", "v": msg}
                return
            except Exception as e:
                yield {"t": "error", "v": str(e)}
                return
            text, calls = "", {}
            with resp:
                for raw in resp:
                    line = raw.decode("utf-8", "replace").strip()
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        d = (json.loads(data).get("choices") or [{}])[0].get("delta") or {}
                    except Exception:
                        continue
                    if d.get("content"):
                        text += d["content"]
                        yield {"t": "delta", "v": d["content"]}
                    for tc in d.get("tool_calls") or []:
                        c = calls.setdefault(tc.get("index", 0), {"id": "", "name": "", "args": ""})
                        c["id"] = tc.get("id") or c["id"]
                        f = tc.get("function") or {}
                        c["name"] += f.get("name") or ""
                        c["args"] += f.get("arguments") or ""
            if not calls:
                break
            items = sorted(calls.items())
            messages.append({"role": "assistant", "content": text, "tool_calls": [
                {"id": c["id"] or "call_%d" % i, "type": "function", "function": {"name": c["name"], "arguments": c["args"] or "{}"}} for i, c in items]})
            for i, c in items:
                result, card = run_tool(c["name"], c["args"])
                if card:
                    yield {"t": "card", "v": card}
                messages.append({"role": "tool", "tool_call_id": c["id"] or "call_%d" % i, "content": json.dumps(result)})
        yield {"t": "done"}

    # ---- POST
    def do_POST(self):
        if not self.authed():
            return self.deny()
        load_env()
        try:
            n = int(self.headers.get("Content-Length", 0))
        except ValueError:
            n = 0
        if n < 0 or n > MAX_BODY:
            return self.err(413, "Upload too large")
        body = self.rfile.read(n) if n else b""
        u = urllib.parse.urlparse(self.path)
        path = u.path

        def jbody():
            try:
                return json.loads(body or b"{}")
            except Exception:
                return {}

        if path == "/api/chat":
            if not has_key("GROQ_API_KEY"):
                return self.err(400, "No Groq key yet. Open .env and paste it after GROQ_API_KEY=")
            if self.limited("chat", int(env("RATE_LIMIT", "60"))):
                return self.err(429, "Too many requests. Please slow down.")
            req = jbody()
            if req.get("stream"):
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Accel-Buffering", "no")
                self.end_headers()
                try:
                    for ev in self.chat_events(req):
                        self.wfile.write(("data: " + json.dumps(ev) + "\n\n").encode())
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass
                return
            text, cards, sources = "", [], []
            for ev in self.chat_events(req):
                if ev["t"] == "error":
                    return self.err(502, ev["v"])
                if ev["t"] == "delta":
                    text += ev["v"]
                elif ev["t"] == "card":
                    cards.append(ev["v"])
                elif ev["t"] == "sources":
                    sources = ev["v"]
            return self.reply(200, {"choices": [{"message": {"content": text}}], "cards": cards, "sources": sources})

        if path == "/api/stt":
            if not has_key("GROQ_API_KEY"):
                return self.err(400, "No Groq key yet.")
            if self.limited("chat", int(env("RATE_LIMIT", "60"))):
                return self.err(429, "Too many requests. Please slow down.")
            ctype = (self.headers.get("Content-Type", "audio/webm").split(";")[0].strip() or "audio/webm")
            ext = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/wav": "wav", "audio/mpeg": "mp3"}.get(ctype, "webm")
            lang = urllib.parse.parse_qs(u.query).get("lang", [""])[0].lower()
            fields = {"model": env("STT_MODEL", "whisper-large-v3-turbo"), "response_format": "json", "temperature": "0"}
            if re.fullmatch(r"[a-z]{2,3}", lang):
                fields["language"] = lang
            data, ct = multipart(fields, "audio." + ext, ctype, body)
            rq = urllib.request.Request(env("GROQ_BASE", "https://api.groq.com") + "/openai/v1/audio/transcriptions", data=data, method="POST",
                                        headers={"Content-Type": ct, "Authorization": "Bearer " + env("GROQ_API_KEY"), "User-Agent": UA})
            try:
                with urllib.request.urlopen(rq, timeout=60) as r:
                    return self.reply(200, {"text": str(json.loads(r.read()).get("text", "")).strip()})
            except urllib.error.HTTPError as e:
                try:
                    return self.err(e.code, err_text(json.loads(e.read())))
                except Exception:
                    return self.err(e.code, str(e))
            except Exception as e:
                return self.err(502, str(e))

        if path == "/api/usage":
            try:
                sec = max(0.0, min(120.0, float(jbody().get("seconds", 0))))
            except (TypeError, ValueError):
                sec = 0.0
            return self.reply(200, {"used_seconds": add_usage(sec), "cap_seconds": cap_seconds()})

        if path == "/api/feedback":
            b = jbody()
            rec = {"time": datetime.datetime.now().isoformat(timespec="seconds"), "rating": "up" if b.get("rating") == "up" else "down",
                   "question": str(b.get("question", ""))[:500], "answer": str(b.get("answer", ""))[:1500], "role": str(b.get("role", ""))[:60]}
            with open(os.path.join(DATA_DIR, "feedback.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            return self.reply(200, {"ok": True})

        if path == "/api/kb/upload":
            b = jbody()
            name = os.path.basename(str(b.get("name", "")))
            name = re.sub(r"[^A-Za-z0-9._ -]", "_", name)
            if not name.lower().endswith((".txt", ".md", ".pdf")):
                return self.err(400, "Only .txt, .md and .pdf files are supported")
            os.makedirs(KB_DIR, exist_ok=True)
            try:
                data = base64.b64decode(b["b64"]) if b.get("b64") else str(b.get("text", "")).encode("utf-8")
            except Exception:
                return self.err(400, "Could not read the file")
            if name.lower().endswith(".pdf"):
                try:
                    import pypdf  # noqa: F401
                except ImportError:
                    return self.err(400, "PDF support needs one extra step: run  pip install pypdf  then restart. Or save the PDF as .txt")
            with open(os.path.join(KB_DIR, name), "wb") as f:
                f.write(data)
            return self.reply(200, {"docs": KBASE.docs()})

        if path == "/api/kb/delete":
            name = os.path.basename(str(jbody().get("name", "")))
            f = os.path.join(KB_DIR, name)
            if name in KBASE.files() and os.path.isfile(f):
                os.remove(f)
            return self.reply(200, {"docs": KBASE.docs()})

        if path == "/api/session":
            if not has_key("LIVEAVATAR_API_KEY"):
                return self.err(400, "No LiveAvatar key yet. Open .env and paste it after LIVEAVATAR_API_KEY=")
            rq = jbody()
            sandbox = self.sandbox() or bool(rq.get("sandbox") is True)
            cap = cap_seconds()
            if not sandbox and cap > 0 and used_today() >= cap:
                return self.err(429, "Daily limit of %g minutes reached. Raise DAILY_MINUTES in .env to continue." % (cap / 60))
            if self.limited("session", int(env("SESSION_RATE_LIMIT", "20"))):
                return self.err(429, "Too many session starts. Please wait a minute.")
            lang = str(rq.get("language", "")).strip().lower()
            if not re.fullmatch(r"[a-z]{2,3}", lang):
                lang = env("LIVEAVATAR_LANGUAGE", "en").lower()
            lname = re.sub(r"[^A-Za-z ]", "", str(rq.get("language_name", "")))[:30]
            override_avatar = env("LIVEAVATAR_AVATAR_ID")
            aname = ""
            if sandbox:
                avatar = SANDBOX_AVATAR
            elif override_avatar:
                avatar = override_avatar
            else:
                avatar, aname = self.fixed_avatar()
            if not avatar:
                return self.err(400, "Could not find a female avatar automatically. Set LIVEAVATAR_AVATAR_ID in .env (from app.liveavatar.com).")
            persona, note = {"language": lang}, ""
            override = env("LIVEAVATAR_VOICE_ID_" + lang.upper())
            if override:
                persona["voice_id"] = override
            elif lang == "en":
                if env("LIVEAVATAR_VOICE_ID"):
                    persona["voice_id"] = env("LIVEAVATAR_VOICE_ID")
            elif sandbox:
                note = "Sandbox mode uses a test voice. Set LIVEAVATAR_SANDBOX=false in .env to get a native voice for this language."
            else:
                vid = self.voice_for(lang, lname)
                if vid:
                    persona["voice_id"] = vid
                else:
                    note = "HeyGen has no voice listed for %s, so Ava will use her default voice and may sound off." % (lname or lang)
            if env("LIVEAVATAR_CONTEXT_ID"):
                persona["context_id"] = env("LIVEAVATAR_CONTEXT_ID")
            for attempt in (0, 1):
                cfg = {"mode": "FULL", "avatar_id": avatar, "is_sandbox": sandbox, "avatar_persona": persona}
                code, j = http_json("POST", self.la() + "/v1/sessions/token", {"X-API-KEY": env("LIVEAVATAR_API_KEY")}, json.dumps(cfg).encode())
                d = j.get("data", j) if isinstance(j, dict) else {}
                if code == 200 and isinstance(d, dict) and d.get("session_token"):
                    return self.reply(200, {"session_token": d["session_token"], "session_id": d.get("session_id"), "voice_note": note, "avatar_name": aname, "sandbox": sandbox})
                if attempt == 0 and not sandbox and not override_avatar and "avatar" in err_text(j).lower():
                    try:
                        os.remove(os.path.join(DATA_DIR, "avatar.json"))
                    except OSError:
                        pass
                    avatar, aname = self.fixed_avatar(refresh=True)
                    if avatar:
                        continue
                break
            msg = err_text(j)
            if "context" in msg.lower():
                msg += "  (Create a context at app.liveavatar.com, then paste its ID after LIVEAVATAR_CONTEXT_ID= in .env)"
            return self.err(code if code != 200 else 502, "LiveAvatar: " + msg)

        self.send_error(404)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
