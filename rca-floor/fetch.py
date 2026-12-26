"""Download the archived RCA-agent results (about 220 KB) from microsoft/OpenRCA."""
import urllib.request
from pathlib import Path

from rcafloor.candidates import CANDIDATES

BASE = "https://raw.githubusercontent.com/microsoft/OpenRCA/2a481ae63cb045c3eadbeca9eddaa10ec1151979/rca/archive/"
out = Path(__file__).parent / "data" / "archive"
out.mkdir(parents=True, exist_ok=True)
for split in CANDIDATES:
    name = f"agent-{split}.csv"
    urllib.request.urlretrieve(BASE + name, out / name)
    print("fetched", name)
