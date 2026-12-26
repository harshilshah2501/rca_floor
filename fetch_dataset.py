"""Pull selected files out of OpenRCA's zipped dataset without downloading the whole zips.

  python3 fetch_dataset.py --list          show what is inside, with sizes
  python3 fetch_dataset.py                 fetch query.csv and record.csv for every system
  python3 fetch_dataset.py --metrics Telecom   fetch one system's metric CSVs

Uses HTTP range requests against the Google Drive folder linked from the OpenRCA README.
"""
import argparse
import io
import urllib.request
import zipfile
from pathlib import Path

ZIPS = {
    "Bank": "1enBrdPT3wLG94ITGbSOwUFg9fkLR-16R",
    "Market": "1aDbqFHhYGgywLDfq54O7Ln8wgiv-BqGJ",
    "Telecom": "1cyOKpqyAP4fy-QiJ6a_cKuwR7D46zyVe",
}
URL = "https://drive.usercontent.google.com/download?id={}&export=download&confirm=t"


class RemoteFile(io.RawIOBase):
    def __init__(self, url):
        self.url, self.pos = url, 0
        with self._get(0, 0) as r:
            self.size = int(r.headers["Content-Range"].rsplit("/", 1)[1])

    def _get(self, first, last):
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={first}-{last}"})
        r = urllib.request.urlopen(req, timeout=120)
        if r.status != 206:
            raise OSError(f"server ignored the range request (HTTP {r.status})")
        return r

    def readable(self):
        return True

    def seekable(self):
        return True

    def seek(self, offset, whence=0):
        self.pos = offset + (0, self.pos, self.size)[whence]
        return self.pos

    def tell(self):
        return self.pos

    def readinto(self, buf):
        if self.pos >= self.size:
            return 0
        with self._get(self.pos, min(self.pos + len(buf), self.size) - 1) as r:
            data = r.read()
        buf[: len(data)] = data
        self.pos += len(data)
        return len(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--metrics", choices=sorted(ZIPS))
    args = ap.parse_args()
    out = Path(__file__).parent / "data" / "dataset"
    for name, file_id in ZIPS.items():
        if args.metrics and name != args.metrics:
            continue
        remote = RemoteFile(URL.format(file_id))
        with zipfile.ZipFile(io.BufferedReader(remote, 1 << 20)) as z:
            infos = [i for i in z.infolist() if not i.is_dir()]
            print(f"{name}.zip: {remote.size / 1e9:.2f} GB zipped, "
                  f"{sum(i.file_size for i in infos) / 1e9:.2f} GB unpacked, {len(infos)} files")
            for info in infos:
                parts = Path(info.filename).parts
                if args.metrics:
                    wanted = "metric" in parts and parts[-1].endswith(".csv")
                else:
                    wanted = parts[-1] in ("query.csv", "record.csv")
                if not wanted or "__MACOSX" in parts or ".." in parts or parts[-1].startswith("._"):
                    continue
                rel = Path(*parts[parts.index(name):])
                print(f"  {rel}  {info.file_size} bytes")
                if not args.list:
                    (out / rel).parent.mkdir(parents=True, exist_ok=True)
                    (out / rel).write_bytes(z.read(info))


if __name__ == "__main__":
    main()
