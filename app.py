import json
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit

from cedarpy import Decision, PolicySet, is_authorized


ROOT = Path(__file__).parent
POLICIES = PolicySet.from_str((ROOT / "pickups.cedar").read_text())
PROFILES = {
    "isha": {"name": "Isha", "zone": "North campus", "approved": True},
    "dev": {"name": "Dev", "zone": "East campus", "approved": True},
    "noor": {"name": "Noor", "zone": "North campus", "approved": False},
}
SAMPLE = {
    "cedar": {
        "name": "Cedar Residence", "zone": "North campus", "items": "6 coats",
        "window": "4:30–5:30 PM", "desk": "Residence desk · locker C",
        "note": "Ask for the blue bag labelled COAT ROUTE.", "status": "available", "owner": "",
    },
    "library": {
        "name": "Old Library", "zone": "North campus", "items": "4 blankets",
        "window": "5:00–6:00 PM", "desk": "Side entrance · returns counter",
        "note": "The bundle is in a sealed cardboard box.", "status": "available", "owner": "",
    },
    "studio": {
        "name": "Arts Studio", "zone": "East campus", "items": "8 sweaters",
        "window": "5:30–6:30 PM", "desk": "Studio lobby · reception shelf",
        "note": "There are two bags. Take both together.", "status": "available", "owner": "",
    },
}
PICKUPS = deepcopy(SAMPLE)
LOCK = Lock()
STATIC = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css")}
PUBLIC_FIELDS = ("name", "zone", "items", "window", "status")


def uid(kind, identifier):
    return {"type": kind, "id": identifier}


def allowed(actor, action, pickup_id, pickup):
    volunteer = uid("Volunteer", actor)
    resource = uid("Pickup", pickup_id)
    profile = PROFILES[actor]
    entities = [
        {"uid": volunteer, "attrs": {"zone": profile["zone"], "approved": profile["approved"]}, "parents": []},
        {
            "uid": resource,
            "attrs": {
                "zone": pickup["zone"], "status": pickup["status"],
                "claimedBy": {"__entity": uid("Volunteer", pickup["owner"])},
            },
            "parents": [],
        },
    ]
    request = {"principal": volunteer, "action": uid("Action", action), "resource": resource}
    result = is_authorized(request, POLICIES, json.dumps(entities))
    return result.decision == Decision.Allow


def board(actor):
    records = []
    for pickup_id, pickup in PICKUPS.items():
        summary = {"id": pickup_id, **{key: pickup[key] for key in PUBLIC_FIELDS}}
        summary["mine"] = pickup["owner"] == actor and pickup["status"] == "claimed"
        if allowed(actor, "details", pickup_id, pickup):
            summary.update(desk=pickup["desk"], note=pickup["note"])
        records.append(summary)
    return {"profiles": PROFILES, "pickups": records}


class Handler(BaseHTTPRequestHandler):
    def send_content(self, status, data, mime):
        self.send_response(status)
        self.send_header("Content-Type", f"{mime}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def json(self, status, data):
        self.send_content(status, json.dumps(data).encode(), "application/json")

    def do_GET(self):
        url = urlsplit(self.path).path
        if url in STATIC:
            filename, mime = STATIC[url]
            self.send_content(200, (ROOT / filename).read_bytes(), mime)
            return
        if url == "/app.js":
            self.send_content(200, (ROOT / "app.js").read_bytes(), "text/javascript")
            return
        if url == "/api/board":
            actor = self.headers.get("X-Demo-Profile", "isha")
            if actor in PROFILES:
                with LOCK:
                    snapshot = board(actor)
                self.json(200, snapshot)
                return
            self.json(400, {"error": "Choose a sample volunteer profile."})
            return
        self.json(404, {"error": "That page could not be found."})

    def do_POST(self):
        if urlsplit(self.path).path != "/api/action":
            self.json(404, {"error": "That page could not be found."})
            return
        actor = self.headers.get("X-Demo-Profile")
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 2048:
                raise ValueError
            payload = json.loads(self.rfile.read(length))
            pickup_id, action = payload["pickup"], payload["action"]
            if not isinstance(pickup_id, str) or not isinstance(action, str):
                raise ValueError
        except (ValueError, TypeError, KeyError):
            self.json(400, {"error": "Choose a pickup and an action."})
            return
        if actor not in PROFILES or action not in {"claim", "release", "collect"}:
            self.json(400, {"error": "Choose a valid profile and action."})
            return
        with LOCK:
            pickup = PICKUPS.get(pickup_id)
            if pickup is None:
                status, result = 404, {"error": "This pickup is no longer on the board."}
            elif not allowed(actor, action, pickup_id, pickup):
                status, result = 403, {"error": "Cedar denied this action for this volunteer and pickup."}
            else:
                states = {"claim": "claimed", "release": "available", "collect": "collected"}
                pickup.update(status=states[action], owner=actor if action == "claim" else "")
                status, result = 200, board(actor)
        self.json(status, result)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8823), Handler) as server:
        print("Coat Route · http://127.0.0.1:8823", flush=True)
        server.serve_forever()
