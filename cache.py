import hashlib
import json
import os
import time
from pathlib import Path

CACHE_DIR = Path(os.environ["XDG_RUNTIME_DIR"]) / "torquetube"
MAX_AGE = 3600  # seconds

def purge():
    for path in CACHE_DIR.glob("*.json"):
        if time.time() - path.stat().st_mtime >= MAX_AGE:
            path.unlink(missing_ok=True)

def cached(key, fetch):
    CACHE_DIR.mkdir(mode=0o700, exist_ok=True)
    purge()
    path = CACHE_DIR / (hashlib.sha256(key.encode()).hexdigest() + ".json")
    if path.exists():
        return json.loads(path.read_text())
    data = fetch()
    path.write_text(json.dumps(data))
    return data
