"""Every .json file in this folder is a service. Add a file to add a service.
The bundled files are SAMPLE DATA: verify them, then set "checked" to the date."""
import json
from pathlib import Path

SERVICES = {s["name"]: s for s in (
    json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(__file__).parent.glob("*.json")))}
