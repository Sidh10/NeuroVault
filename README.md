# NeuroVault

NeuroVault checks whether the person using a browser session is still the person who enrolled. It learns how someone moves the mouse, types and scrolls, then flags the session when that behaviour stops matching.

This is a prototype for learning about behavioural biometrics. It is not ready to protect real accounts (see [Limitations](#limitations)).

## How it works

```
Browser collector  ->  FastAPI server  ->  Isolation Forest  ->  React dashboard
(mouse, keys,          (12 features per     (trust score,         (score, graph,
 scroll events)         5-second window)     0 to 100)             reasons, lock)
```

1. **Collect:** `collector/collector.js` records mouse movement, key timing and scrolling, and sends them over a WebSocket every 100 ms. It never sends which key was pressed.
2. **Extract:** `inference/feature_extractor.py` turns each 5-second window into 12 features, such as mouse speed, direction changes, typing rhythm, scroll bursts and pauses.
3. **Enrol:** `inference/inference_engine.py` trains a scikit-learn Isolation Forest on that user's own windows. No data from other users is needed.
4. **Score:** each new window gets a trust score from 0 to 100. SHAP shows which feature lowered it most. Windows with fewer than five events count as idle and are not scored.
5. **Lock:** two windows in a row below 40 lock the dashboard.

## Run it

You need Python 3.11 or newer and Node.js 22.12 or newer. Run from the repo root.

**Server**

```
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS or Linux
pip install -r requirements.txt
python -m uvicorn inference.main:app --port 8000
```

**Dashboard**, in a second terminal

```
cd dashboard
npm ci
npm run dev
```

Open the address Vite prints, usually http://localhost:5173.

- **Enrol yourself:** use the page normally for about three minutes, then select **Complete Enrollment**.
- **Skip (Demo Mode):** loads a ready-made profile. It was trained on randomly generated numbers, so your own behaviour will probably look like an intruder.

## API

| Endpoint | Purpose |
|---|---|
| `WS /ws/collect/{session_id}` | Receives behaviour events |
| `WS /ws/trust/{session_id}` | Sends a score every 5 seconds |
| `POST /enroll/{session_id}` | Trains a profile from the buffered events |
| `POST /demo/load` | Loads the demo profile |
| `GET /health` | Server status |

## Tests

```
pip install httpx
python tests/test_intruder.py
python tests/test_idle_and_privacy.py
node tests/test_collector_privacy.js
```

The first enrols a synthetic user, then checks that 10 normal windows do not lock the session and that altered windows lock it within two or three. It shows that the logic works. **It does not measure accuracy**, because every window is generated. The other two check that idle time never locks a session and that key identity is never sent or stored.

## Limitations

- **No accuracy figures.** It has not been evaluated with real people, so false-accept and false-reject rates are unknown.
- **Very sparse activity is not checked.** Someone who makes fewer than five mouse, key or scroll events in 5 seconds is treated as idle, so the score does not change.
- **Key timing is still personal data.** Which key was pressed never leaves the browser, but the rhythm of typing does.
- **No authentication or encryption.** Anyone who can reach the server can enrol or read a session. It also accepts requests from any origin. Run it on your own machine only.
- **The lock is visual.** It covers the dashboard but does not end a real login session.
- **Profiles are joblib files.** Loading one from an untrusted source can run code.

## Next steps

Collect consented data from several people and report false-accept and false-reject rates.

## Built with

Python, FastAPI, scikit-learn, SHAP, NumPy, React, Vite, Recharts

## Author

Siddharth Raj ([Sidh10](https://github.com/Sidh10))
