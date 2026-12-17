
# SetuCare

**Every Referral Connected.**  
Rural referral tracking paired with a memory-enabled customer support agent powered by **Hindsight**.  
Built by **Team HelixVanguard** for **HackwithHyderabad 4.0** (Operations & Support).

**Problem:** Rural patients get lost between referrals, and clinic staff have to explain the same software faults again and again.

## Live Demo
- **SetuCare Referral Platform:** https://setucare-support.onrender.com/setucare
- **Support Agent (Memory Demo):** https://setucare-support.onrender.com/

*(Note: Free Render instances sleep after 15 minutes of inactivity—allow ~30–60 seconds to wake on first load.)*

## Features
- **Closed-loop referral flow:** Village clinic → Laboratory (risk scoring & doctor approval) → Hospital reception → Specialist → Follow-up
- **Patient QR pass:** Instant priority pass with one-tap WhatsApp sharing, 14-day follow-up deadline, and barrier call logs
- **Multilingual & accessible:** Built-in **English, Telugu, and Hindi** switching, plus a role-aware AI Help chat for patients, ASHA workers, nurses, and receptionists
- **Hindsight-powered Support Agent:**
  - Remembers each staff member's device and ticket history (no-repeat greetings)
  - Blocks previously failed fixes **in code** before the LLM sees them
  - Shares working fixes across staff so one nurse's solution helps the next clinic
  - Tracks frustration levels and generates a structured human handoff brief when escalation is needed

## Run Locally
```bash
pip install -r requirements.txt
cp .env.example .env
uvicorn app:app --reload --port 5050

```

Add your `HINDSIGHT_API_KEY` and `GROQ_API_KEY` to `.env`, then open `http://localhost:5050/setucare`.

## How Hindsight Is Used

* One memory bank per staff member (`setucare-<id>`), plus a shared bank for working fixes
* `retain` stores tickets and worked/failed outcomes; `recall` brings them into the reply and live memory panel
* A local file (`state.json`) holds the structured profile, frustration level, and failed-fix IDs, which are filtered in code

## Team — HelixVanguard

* Uma Vinay Kumar Kandimalla
* Kada Gyana Charan
* Maganti Sathwik Surya
* Mungamuri Sriman Reddy
* Pallavi Telaprolu
* Mungamuri Neha Namitha

## Status

A working hackathon prototype using synthetic demo data. Staff logins, a production database, offline sync, and ABHA integration are planned next.

