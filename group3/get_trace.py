#!/usr/bin/env python3
"""下載單一 MSR Cambridge trace (原始 CSV)，不需下載整個 5.4 GB 的 msr.zip。

資料來源: cacheMon/cache_dataset 提供的 S3 鏡像
  https://cache-datasets.s3.amazonaws.com/cache_dataset_txt/2008_msr/msr.zip
利用 HTTP Range request 只讀取 zip 目錄與指定檔案，只用 Python 標準函式庫。

用法:
  python group2/get_trace.py --list            # 列出所有 trace 與大小
  python group2/get_trace.py hm_0              # 下載到 data/raw/hm_0.csv
  python group2/get_trace.py hm_0 --outdir somewhere
"""
import argparse
import io
import shutil
import urllib.request
import zipfile
from pathlib import Path

URL = "https://cache-datasets.s3.amazonaws.com/cache_dataset_txt/2008_msr/msr.zip"


class RemoteFile(io.RawIOBase):
    """把遠端檔案包裝成可 seek 的檔案物件，讀取時才用 Range 下載需要的部分。"""

    def __init__(self, url):
        self.url, self.pos = url, 0
        head = urllib.request.urlopen(urllib.request.Request(url, method="HEAD"))
        self.size = int(head.headers["Content-Length"])

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = {0: offset, 1: self.pos + offset, 2: self.size + offset}[whence]
        return self.pos

    def readinto(self, buf):
        if self.pos >= self.size:
            return 0
        end = min(self.pos + len(buf), self.size) - 1
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{end}"})
        data = urllib.request.urlopen(req).read()
        buf[:len(data)] = data
        self.pos += len(data)
        return len(data)


def main():
    p = argparse.ArgumentParser(description="Download one MSR Cambridge trace CSV")
    p.add_argument("trace", nargs="?", help="trace 名稱，例如 hm_0")
    p.add_argument("--list", action="store_true", help="列出可用的 trace")
    p.add_argument("--outdir", default="data/raw")
    args = p.parse_args()

    z = zipfile.ZipFile(io.BufferedReader(RemoteFile(URL), buffer_size=4 << 20))
    if args.list or not args.trace:
        for i in sorted(z.infolist(), key=lambda i: i.filename):
            if i.filename.endswith(".csv"):
                print(f"{Path(i.filename).stem:<10} {i.file_size / 1e6:>9.1f} MB")
        return

    out = Path(args.outdir) / f"{args.trace}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with z.open(f"msr/{args.trace}.csv") as src, open(out, "wb") as dst:
        shutil.copyfileobj(src, dst, 4 << 20)
    print(f"已下載 {out} ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
