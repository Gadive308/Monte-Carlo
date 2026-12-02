from pathlib import Path
import csv, json, hashlib
from datetime import date, timedelta
from collections import Counter, defaultdict
from statistics import mean, median, pstdev

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RESULT = ROOT/'results'
ID = '54ccb9effc2747128bf2525942516725'
W = RESULT/'graphql-weekly'/ID
F = RESULT/'graphql-full'/ID
P = RESULT/'graphql-pilot'/ID
QA = RESULT/'graphql-qa'/'9a8c5afa89c041be89be4f14d701c11c'
ROB = RESULT/'graphql-robustness'/'bed594cf7fdf455cbd029a73a4b2ff6c'
WEEK = timedelta(weeks=1)
first = date(2023,1,2)
grid = [date(2023,7,3)+4*i*WEEK for i in range(20)]
methods = ['baseline','all','w4','w8','w12','w16']

def csvrows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))

def read(path):
    return json.loads(path.read_bytes())

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def save(name,obj):
    (HERE/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf8')

def weekly():
    result = defaultdict(dict)
    for row in csvrows(W/'weekly.csv'):
        d = date.fromisoformat(row['monday'])
        assert d not in result[row['repo']]
        result[row['repo']][d] = int(row['throughput']) if row['throughput'] else None
    return result

def blocks(folder=F):
    return [(p,read(p)['rows']) for p in sorted(folder.glob('*-????-??-??.json'))]

