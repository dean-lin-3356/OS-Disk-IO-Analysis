"""Clean the MSR Cambridge hm_1 trace for local analysis.
Usage: python clean_dataset.py hm_1.csv.gz hm_1_cleaned.csv
Requires: pandas
"""
import argparse
import hashlib
from pathlib import Path
import pandas as pd

EXPECTED_MD5 = '46322a1157bf1577678c7e6e123f423e'
COLUMNS = ['Timestamp', 'Hostname', 'DiskNumber', 'Type', 'Offset', 'Size', 'ResponseTime']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    with args.source.open('rb') as f:
        digest = hashlib.file_digest(f, 'md5').hexdigest()
    if digest != EXPECTED_MD5:
        raise ValueError('Source MD5 differs from the original hm_1.csv.gz; check the source file.')
    df = pd.read_csv(args.source, header=None, names=COLUMNS, dtype={
        'Timestamp': 'int64', 'Hostname': 'string', 'DiskNumber': 'int64',
        'Type': 'string', 'Offset': 'int64', 'Size': 'int64', 'ResponseTime': 'int64'})
    valid = (df.notna().all(axis=1) & df['Type'].isin(['Read', 'Write']) &
             df['Hostname'].eq('hm') & df['DiskNumber'].eq(1) &
             df['Timestamp'].gt(0) & df['Offset'].ge(0) & df['Size'].gt(0) &
             df['ResponseTime'].ge(0))
    cleaned = df.loc[valid].copy().sort_values('Timestamp', kind='stable')
    if cleaned.empty:
        raise ValueError('No valid rows.')
    # Exact repeats are retained: no request ID exists to prove duplication.
    print('Input rows:', len(df), 'Removed:', len(df)-len(cleaned))
    print('Identical subsequent rows retained:', cleaned.duplicated().sum())
    # Subtract integer FILETIME before dividing to avoid loss of precision.
    cleaned['Timestamp'] = (cleaned['Timestamp'] - cleaned['Timestamp'].iloc[0]) / 10_000_000
    cleaned['Size'] = cleaned['Size'] / 1024
    cleaned['ResponseTime'] = cleaned['ResponseTime'] / 10_000
    # Maintain original column names for compatibility. Units: seconds, KiB, ms.
    cleaned.to_csv(args.output, index=False, float_format='%.7f')
    print('Output rows:', len(cleaned))
    print(cleaned['Type'].value_counts().to_string())
    print('Timestamp: relative seconds; Size: KiB; ResponseTime: milliseconds')
    print(cleaned.groupby('Type')['ResponseTime'].agg(['count','mean','median','max']).to_string())

if __name__ == '__main__':
    main()
