# Coat Route

Campus coat drives need to move donated clothing from several drop points to one distribution desk. Coat Route gives volunteers a shared pickup board. An approved volunteer claims a bundle in their zone, receives the collection instructions, and marks it collected. Other volunteers see the bundle's status and public details.

## Run the demo

Requires Python 3.11 or later.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:8823. Try claiming Cedar Residence as Isha. Switch to Dev to see the claimed status and the public summary. Switch back to Isha and mark it collected. Noor's approval is pending, so Cedar denies a claim even in her own zone.

## Where AWS fits

The backend uses the open-source [Cedar authorization engine](https://github.com/cedar-policy/cedar) through [cedarpy](https://pypi.org/project/cedarpy/), licensed under Apache-2.0. The policy in [pickups.cedar](pickups.cedar) governs claim, release, collection, and access to collection details. The backend serializes check-and-update operations so two simultaneous claims cannot both succeed. The app runs locally without AWS credentials.

The three volunteer profiles, locations, and collection instructions are synthetic. The profile switcher makes it easy to demonstrate different policy decisions. In-memory state resets when the server restarts. A real drive would need verified volunteer identities and persistent storage before processing real pickup data.

## AI disclosure

Codex assisted with project design, implementation, documentation, and testing during the Winter Hacks build window.
