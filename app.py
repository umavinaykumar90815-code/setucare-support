import json, os, pathlib
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

load_dotenv()
ROOT = pathlib.Path(__file__).parent
STATE = ROOT / "state.json"
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
hs = llm = None
if os.getenv("HINDSIGHT_API_KEY"):
    from hindsight_client import Hindsight
    hs = Hindsight(base_url=os.getenv("HINDSIGHT_URL", "https://api.hindsight.vectorize.io"),
                   api_key=os.environ["HINDSIGHT_API_KEY"])
if os.getenv("GROQ_API_KEY"):
    from groq import AsyncGroq
    llm = AsyncGroq()

DATA = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
app = FastAPI(title="SetuCare Support")

def load():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"customers": json.loads(json.dumps(DATA["customers"])), "seeded": []}

def save(s): STATE.write_text(json.dumps(s, indent=1))

def customer(s, cid):
    if cid not in s["customers"]:
        raise HTTPException(404, "Unknown customer")
    return s["customers"][cid]

async def retain(cid, c, text):
    c["notes"].append(text)
    if hs:
        await hs.aretain(bank_id=f"setucare-{cid}", content=text)

async def recall(cid, c, query):
    if hs:
        r = await hs.arecall(bank_id=f"setucare-{cid}", query=query)
        import re
        return list(dict.fromkeys(re.sub(r' on \d{4}-\d\d-\d\d|\.$', '', m.text.split(' | ')[0].rstrip('.')) for m in r.results))[:6]
    return c["notes"][-6:]  # local fallback, clearly labelled in the UI

async def seed(s, cid):
    c = s["customers"][cid]
    if hs and cid not in s["seeded"]:
        for note in c["notes"]:
            await hs.aretain(bank_id=f"setucare-{cid}", content=note)
        s["seeded"].append(cid)
        save(s)

async def ask_llm(message, c, memories, fix, use_memory, history):
    context = {"suggest_only_this_fix": fix["text"] if fix else None}
    if use_memory:
        context |= {"name": c["name"], "environment": c["env"], "memories": memories,
                    "failed_before": [DATA["fixes"][f]["title"] for f in c["failed"]],
                    "frustration_0_to_10": c["frustration"]}
    system = ("You support staff who use SetuCare, a rural referral platform. Never give medical advice "
              "or ask for patient details. Offer only suggest_only_this_fix; if it is null, say a human will take over. "
              "If memory is given, start your reply with one sentence naming the user, their device and the fixes in failed_before, then give the fix. Do not re-ask known facts. "
              'Write reply in the language of the user message (English, Telugu or Hindi). Reply as JSON: {"reply": str, "frustration": int 0-10, "new_env": {key: value}}. '
              "new_env holds only environment facts stated in this message. Context: " + json.dumps(context))
    r = await llm.chat.completions.create(
        model=MODEL, response_format={"type": "json_object"},
        messages=[{"role": "system", "content": system}, *history[-8:], {"role": "user", "content": message}])
    return json.loads(r.choices[0].message.content)

class Chat(BaseModel):
    customer_id: str
    message: str
    use_memory: bool = True
    history: list[dict] = []

class Feedback(BaseModel):
    customer_id: str
    fix_id: str
    worked: bool

def view(s, cid, memories=()):
    c = customer(s, cid)
    return {**c, "failed": [DATA["fixes"][f]["title"] for f in c["failed"]],
            "recalled": list(memories), "avoided": s.get("avoided", 0), "backend": "Hindsight" if hs else "Local fallback (not Hindsight)"}

@app.get("/")
def home(): return FileResponse(ROOT / "static/index.html")

@app.get("/api/customers/{cid}")
def get_customer(cid: str): return view(load(), cid)

@app.post("/api/chat")
async def chat(q: Chat):
    s = load(); c = customer(s, q.customer_id)
    memories = []
    if q.use_memory:
        await seed(s, q.customer_id)
        memories = await recall(q.customer_id, c, q.message)
    # Failed fixes are removed in code, so the model is never offered them again.
    skip = c["failed"] if q.use_memory else []
    words = q.message.lower()
    topic = next((t for t, keys in DATA["topics"].items() if any(k in words for k in keys)), c.get("topic", "sync"))
    wins = s.get("wins", {}) if q.use_memory else {}
    options = [i for i, f in DATA["fixes"].items() if f["topic"] == topic and i not in skip]
    fix_id = max(options, key=lambda i: len(wins.get(i, [])), default=None)
    others = [n for n in wins.get(fix_id, []) if n != c["name"]]
    if q.use_memory:
        s["avoided"] = s.get("avoided", 0) + sum(DATA["fixes"][i]["topic"] == topic for i in skip)
    if others and hs:
        r = await hs.arecall(bank_id="setucare-shared", query=q.message)
        memories += ["Shared: " + m.text.split(" | ")[0] for m in r.results][:2]
    elif others:
        memories += ["Shared: this fix worked for " + ", ".join(others)]
    fix = DATA["fixes"].get(fix_id)
    out = None
    if llm:
        try:
            out = await ask_llm(q.message, c, memories, fix, q.use_memory, q.history)
        except Exception as e:
            print("LLM error:", e)
    if not out:
        hello = f"Hi {c['name']}, I have your {c['env'].get('device', 'device')} setup and past tickets. " if q.use_memory else "Hello. Which device and app version are you using? "
        out = {"reply": hello + (f"Please try this: {fix['text']}" if fix else "I am passing this to a human agent.")}
    if others:
        out["reply"] = "This fix already worked for a colleague. " + out["reply"]
    handoff = None
    if q.use_memory:
        c["topic"] = topic
        c["env"].update({str(k): str(v) for k, v in (out.get("new_env") or {}).items()})
        level = out.get("frustration")
        angry = any(w in words for w in ["again", "still", "frustrated", "urgent", "human"])
        c["frustration"] = max(0, min(10, int(level))) if isinstance(level, (int, float)) else min(10, c["frustration"] + angry)
        await retain(q.customer_id, c, f"{c['name']} reported: {q.message}. Suggested: {fix['title'] if fix else 'human escalation'}.")
        if not fix or c["frustration"] >= 8 or "human" in words:
            handoff = {"issue": q.message, "environment": c["env"], "frustration": c["frustration"],
                       "already_failed": [DATA["fixes"][f]["title"] for f in c["failed"]],
                       "history": memories}
        save(s)
    return {"reply": out["reply"], "fix_id": fix_id, "handoff": handoff, "memory": view(s, q.customer_id, memories)}

@app.post("/api/feedback")
async def feedback(f: Feedback):
    s = load(); c = customer(s, f.customer_id)
    if f.fix_id not in DATA["fixes"]:
        raise HTTPException(404, "Unknown fix")
    if not f.worked and f.fix_id not in c["failed"]:
        c["failed"].append(f.fix_id)
        c["frustration"] = min(10, c["frustration"] + 1)
    elif f.worked:
        c["frustration"] = max(0, c["frustration"] - 2)
    await retain(f.customer_id, c, f"For {c['name']}, the fix '{DATA['fixes'][f.fix_id]['title']}' {'worked' if f.worked else 'FAILED'}.")
    if f.worked:
        names = s.setdefault("wins", {}).setdefault(f.fix_id, [])
        if c["name"] not in names:
            names.append(c["name"])
        if hs:
            await hs.aretain(bank_id="setucare-shared", content=f"The fix '{DATA['fixes'][f.fix_id]['title']}' worked for {c['name']}.")
    save(s)
    return view(s, f.customer_id)

@app.get("/setucare")
def setucare(): return FileResponse(ROOT / "static/setucare.html")

REFS = ROOT / "referrals.json"

@app.get("/api/referrals")
def get_referrals():
    return json.loads(REFS.read_text(encoding="utf-8")) if REFS.exists() else []

@app.put("/api/referrals")
def put_referrals(items: list[dict]):
    REFS.write_text(json.dumps(items), encoding="utf-8")
    return {"saved": len(items)}

class Ask(BaseModel):
    role: str
    language: str
    message: str
    history: list[dict] = []

@app.post("/api/ask")
async def ask(q: Ask):
    if not llm:
        raise HTTPException(503, "AI is not configured")
    system = (f"You are the SetuCare help assistant. The user is: {q.role[:40]}. Answer briefly in {q.language[:20]}. "
              "SetuCare tracks rural referrals: clinic registration, lab results, doctor approval, hospital arrival by pass code, "
              "specialist consultation, follow-up. No diagnosis, prescriptions or invented appointments; send medical questions "
              "to a doctor, and for emergencies say to call 108. Do not ask for patient identifiers.")
    past = [{"role": "assistant" if m.get("role") == "assistant" else "user", "content": str(m.get("content", ""))[:600]} for m in q.history[-6:]]
    try:
        r = await llm.chat.completions.create(model=MODEL, messages=[{"role": "system", "content": system}, *past, {"role": "user", "content": q.message[:600]}])
    except Exception as e:
        print("LLM error:", e)
        raise HTTPException(502, "AI is busy")
    return {"reply": r.choices[0].message.content}
    @app.get("/logo.png")
def logo():
    return FileResponse(ROOT / "static/logo.png")

@app.get("/favicon.ico")
def favicon():
    return FileResponse(ROOT / "static/logo.png")
