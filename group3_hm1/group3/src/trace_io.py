"""Load MSR Cambridge block I/O traces into a clean pandas DataFrame.

Raw format (no header, 7 columns):
    Timestamp, Hostname, DiskNumber, Type, Offset, Size, ResponseTime
- Timestamp:    Windows FILETIME (100 ns ticks since 1601-01-01 UTC)
- Type:         "Read" or "Write"
- Offset, Size: bytes (logical byte address on the volume, NOT a physical cylinder)
- ResponseTime: Windows filetime units (100 ns ticks), per the cacheMon/cache_dataset README

Group 1's cleaned file (with a header, converted units) is also accepted;
see load_trace below.
"""
from __future__ import annotations

import pandas as pd

COLUMNS = ["Timestamp", "Hostname", "DiskNumber", "Type", "Offset", "Size", "ResponseTime"]
FILETIME_TICKS_PER_SEC = 10_000_000      # 100 ns ticks
FILETIME_UNIX_EPOCH = 116_444_736_000_000_000  # ticks between 1601-01-01 and 1970-01-01


def load_trace(path: str, max_rows: int | None = None, origin_filetime: int | None = None) -> pd.DataFrame:
    """Read a raw MSR trace or Group 1's cleaned CSV and add derived columns.

    Two input formats are accepted:
    - raw MSR (no header): Timestamp/ResponseTime in 100 ns ticks, Offset/Size in bytes
    - Group 1 cleaned (header): Timestamp in relative seconds, Size in KiB,
      ResponseTime in ms, Offset in bytes (see group1/README_cleaning.md)

    Added columns (same meaning for both formats):
        t_sec        seconds since the first request in the file
        latency_ms   response time in milliseconds
        Size         converted to BYTES in both cases
        end          Offset + Size (byte just after the request)
        offset_gib   Offset in GiB (for plotting)
    """
    with open(path, "rb") as fh:
        head = fh.read(2)
    compression = "gzip" if head == b"\x1f\x8b" else ("zip" if head == b"PK" else None)
    first = pd.read_csv(path, nrows=1, header=None, compression=compression)
    has_header = str(first.iloc[0, 0]).strip() == "Timestamp"

    df = pd.read_csv(
        path,
        header=0 if has_header else None,
        names=None if has_header else COLUMNS,
        nrows=max_rows,
        compression=compression,
    )
    df["Type"] = df["Type"].astype(str).str.strip().str.capitalize()
    df["row_id"] = range(len(df))  # 0-based row number in the input file (join key for other groups)
    # Group 1's cleaned file stores Timestamp in seconds (small numbers);
    # raw FILETIME values are around 1.28e17.
    cleaned_format = has_header and float(df["Timestamp"].max()) < 1e12

    n_raw = len(df)
    df = df.dropna(subset=["Timestamp", "Type", "Offset", "Size"])
    df = df[df["Type"].isin(["Read", "Write"]) & (df["Size"] > 0) & (df["Offset"] >= 0)]
    df = df.sort_values("Timestamp", kind="stable").reset_index(drop=True)

    if cleaned_format:
        df["Size"] = (df["Size"] * 1024).round().astype("int64")   # KiB -> bytes
        df["t_sec"] = df["Timestamp"] - df["Timestamp"].iloc[0]
        df["latency_ms"] = df["ResponseTime"].astype(float)
        if origin_filetime is not None:
            df["datetime"] = pd.to_datetime(
                (origin_filetime - FILETIME_UNIX_EPOCH) // 10, unit="us", utc=True
            ) + pd.to_timedelta(df["t_sec"], unit="s")
    else:
        df = df.astype({"Timestamp": "int64", "Size": "int64"})
        df["t_sec"] = (df["Timestamp"] - df["Timestamp"].iloc[0]) / FILETIME_TICKS_PER_SEC
        df["datetime"] = pd.to_datetime(
            (df["Timestamp"] - FILETIME_UNIX_EPOCH) // 10, unit="us", utc=True
        )
        df["latency_ms"] = df["ResponseTime"] / 10_000  # 100 ns -> ms
    df["Offset"] = df["Offset"].astype("int64")
    df["end"] = df["Offset"] + df["Size"]
    df["offset_gib"] = df["Offset"] / 2**30
    df.attrs["n_raw"] = n_raw
    df.attrs["n_dropped"] = n_raw - len(df)
    df.attrs["format"] = "group1-cleaned" if cleaned_format else "raw-msr"
    return df
