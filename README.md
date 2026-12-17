# SetuCare Support
A memory-enabled support agent for the staff who use SetuCare (PHC nurses, hospital reception). HackwithHyderabad 4.0, Operations & Support.

**Problem:** a nurse on weak mobile data reports the same sync fault a third time and is asked to repeat everything, then told to try what already failed.

## Run
    pip install -r requirements.txt
    cp .env.example .env   # add your keys
    uvicorn app:app --reload
Open http://localhost:8000. Delete `state.json` to reset the local state (use a fresh Hindsight bank to reset cloud memory).

## How Hindsight is used
- One memory bank per customer (`setucare-<id>`).
- `retain`: seeded tickets, each new issue, and each worked/failed outcome.
- `recall`: on every message; results go into the prompt and the memory panel.
- A small structured profile (`state.json`) holds environment, frustration and failed-fix IDs. Failed fixes are filtered in code before the model is called.

Without a Hindsight key the app uses a local fallback and says so on screen. Use a real key for judging.
All personas and tickets are synthetic. No patient data is used.
