"""Verify submission inputs and count forecast cases directly from the published artifacts."""
import csv
import hashlib
import json
import sqlite3
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(stream):
    return hashlib.file_digest(stream,'sha256').hexdigest()


def read(name):
    return json.loads((ROOT/name).read_bytes())


def main():
    for name,expected in read('verification/copied-sha256.json').items():
        p=ROOT/name
        if name.endswith('/backup.sqlite'):
            with zipfile.ZipFile(p.with_suffix('.sqlite.zip')) as z, z.open('backup.sqlite') as stream:
                actual=digest(stream)
        else:
            with p.open('rb') as stream:
                actual=digest(stream)
        if actual!=expected:
            raise ValueError(f'SHA-256 mismatch: {name}')
    ref=read('config/step8-graphql-1.1.json')['input']
    weekly=list(csv.DictReader((ROOT/ref/'weekly.csv').open(encoding='utf-8-sig')))
    counts=dict(repositories=len({r['repo'] for r in weekly}),weeks=len(weekly),
                usable=sum(r['throughput']!='' for r in weekly),
                candidates=sum(int(r['observed_candidates']) for r in weekly))
    qa=read('results/final-audit/20261129-final-01/A.json')
    counts['inventory']=sum(r['inventory'] for r in qa['repo'].values())
    rows=[]
    full=ROOT/'results/graphql-full'/Path(ref).name
    files=sorted(full.glob('*-????-??-??.json'))
    for p in files:
        block=json.loads(p.read_bytes())
        if hashlib.sha256(json.dumps(block['rows'],sort_keys=True).encode()).hexdigest()!=block['sha256']:
            raise ValueError(p.name)
        rows.extend(r for r in block['rows'] if r['status']=='eligible')
    methods={r['method'] for r in rows}
    cases={(r['repo'],r['origin'],r['B'],r['actual']) for r in rows}
    keys={(r['repo'],r['origin'],r['B'],r['method']) for r in rows}
    counts.update(checkpoints=len(files),eligible=len({(r['repo'],r['origin']) for r in rows}),
                  cases=len(cases),observed=sum(c[-1] is not None for c in cases),
                  censored=sum(c[-1] is None for c in cases),rows=len(rows),methods=len(methods))
    expected=dict(repositories=6,weeks=624,usable=567,candidates=9324,inventory=85965,checkpoints=120,
                  eligible=70,cases=210,observed=206,censored=4,rows=1260,methods=6)
    if counts!=expected or len(keys)!=len(rows) or methods!={'all','w4','w8','w12','w16','baseline'}:
        raise ValueError(counts)
    print(json.dumps(counts,indent=2))


if __name__=='__main__':
    main()
