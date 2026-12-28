"""Runs the real server loop: idle time must not lock a session, and key identity must not be stored."""
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import numpy as np
from fastapi.testclient import TestClient

from inference import inference_engine, main

SESSION = "idle_test"


def mouse_events(count, start_ms,):
    # Vary the speed: the model cannot learn a feature that never changes
    window_step = 6.0 * np.random.uniform(0.7, 1.3)
    angles = np.random.uniform(-np.pi, np.pi, count)
    steps = np.abs(np.random.normal(window_step, window_step * 0.3, count))
    return [
        {"type": "mouse", "timestamp_ms": start_ms + i * 40,
         "dx": float(r * np.cos(a)), "dy": float(r * np.sin(a))}
        for i, (a, r) in enumerate(zip(angles, steps))
    ]


def send(ws, events):
    ws.send_json({"events": events})


def run():
    np.random.seed(42)
    # Shorten the 5-second wait so the test is quick
    real_sleep = main.asyncio.sleep
    main.asyncio.sleep = lambda s: real_sleep(0.3 if s == 5.0 else s)
    now = int(time.time() * 1000)

    with TestClient(main.app) as client, \
            client.websocket_connect(f"/ws/collect/{SESSION}") as collect, \
            client.websocket_connect(f"/ws/trust/{SESSION}") as trust:

        # An old collector that still sends key codes
        send(collect, [{"type": "key", "timestamp_ms": now, "key": "KeyP", "flight_time_ms": 80}])
        time.sleep(0.2)
        assert main.buffers[SESSION], "event was not buffered"
        assert all("key" not in e for e in main.buffers[SESSION]), "key identity was stored"

        # One keypress is not enough to enroll, and must not be lost
        assert client.post(f"/enroll/{SESSION}").json()["status"] == "error"
        assert len(main.buffers[SESSION]) == 1

        for w in range(36):
            send(collect, mouse_events(100, now + 10_000 + w * 5000))
        time.sleep(0.3)
        enrolled = client.post(f"/enroll/{SESSION}").json()
        assert enrolled["status"] == "enrolled", enrolled

        # Idle: several windows pass, none scored, never locked
        for _ in range(4):
            msg = trust.receive_json()
            assert msg["idle"] and not msg["locked"] and "trust_score" not in msg, msg

        # A stray nudge is still idle
        send(collect, mouse_events(2, now))
        msg = trust.receive_json()
        assert msg["idle"] and not msg["locked"], msg

        # Two bad windows still lock, and going idle afterwards does not unlock.
        # The score is fixed here: this checks the lock logic, not the model.
        main.score = lambda *_: {"trust_score": 10, "shap_features": {}, "top_anomaly": "test"}
        scored = []
        while len(scored) < 2:
            send(collect, mouse_events(100, now))
            msg = trust.receive_json()
            if not msg["idle"]:
                scored.append(msg)
        assert [m["locked"] for m in scored] == [False, True], scored
        while not (msg := trust.receive_json())["idle"]:
            pass
        assert msg["locked"], "going idle unlocked the session"

    print("PASS")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main.PROFILES_DIR = inference_engine.PROFILES_DIR = tmp
        run()
