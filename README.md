# SetuCare
Rural referral tracking with a support agent that remembers. HackwithHyderabad 4.0, Operations & Support.

**Problem:** rural patients get lost between referrals, and clinic staff have to explain the same software faults again and again.

## Features
- Referral flow: village clinic, laboratory, reception, specialist and follow-up
- Patient QR pass, 14-day follow-up date and call logs
- Support agent with Hindsight memory, failed-fix blocking and human handoff
- A fix that worked for one staff member is suggested first to others

## Run
```
pip install -r requirements.txt
cp .env.example .env
uvicorn app:app --reload --port 5050
```
Add your keys to `.env`. Open http://localhost:5050/setucare

## How Hindsight is used
- One memory bank per staff member, plus a shared bank for working fixes
- `retain` stores tickets and outcomes; `recall` brings them into the reply
- A local file holds the profile, frustration level and failed fixes, which are filtered in code

## Status
A working prototype with synthetic data. Logins, a production database, offline sync and ABHA integration are planned.