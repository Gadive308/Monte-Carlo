"""Redraw descriptive figures from the saved weekly series (standard-library SVG)."""
import csv
from datetime import date
from math import floor
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reproduced' / 'figures'


def quantile(values, p):
    index = (len(values)-1)*p
    i = floor(index)
    return values[i] + (index-i)*(values[min(i+1,len(values)-1)]-values[i])


def label(x,y,text):
    return f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="13">{escape(str(text))}</text>'


def line(x,y,x2,y2,color='black'):
    return f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{color}"/>'


def save(name, height, items):
    (OUT/name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 {height}">' +
                          '<rect width="100%" height="100%" fill="white"/>' + ''.join(items) + '</svg>', encoding='utf-8')


def main():
    series = {}
    with (ROOT/'results/report-eda/weekly_throughput.csv').open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            v = int(r['throughput']) if r['throughput'] else None
            series.setdefault(r['repository'], []).append((date.fromisoformat(r['week_start_utc']), v))
    OUT.mkdir(parents=True,exist_ok=True)
    box = [label(20,22,'Throughput (completed issues/week)')]
    time = [label(20,22,'Weekly throughput (issues/week); red marks = missing weeks')]
    maximum = max(v for rows in series.values() for _,v in rows if v is not None)
    def x(v): return 180 + 620*v/maximum
    for i,(repo,rows) in enumerate(sorted(series.items())):
        rows.sort()
        values=sorted(v for _,v in rows if v is not None)
        q1,mid,q3=[quantile(values,p) for p in (.25,.5,.75)]
        gap=1.5*(q3-q1)
        inside=[v for v in values if q1-gap<=v<=q3+gap]
        y=55+i*44
        box.extend([label(8,y+4,repo),line(x(inside[0]),y,x(inside[-1]),y),
                    f'<rect x="{x(q1)}" y="{y-9}" width="{x(q3)-x(q1)}" height="18" fill="#b8daea" stroke="black"/>',
                    line(x(mid),y-9,x(mid),y+9)])
        for v in (inside[0],inside[-1]): box.append(line(x(v),y-5,x(v),y+5))
        for v in values:
            if v<inside[0] or v>inside[-1]: box.append(f'<circle cx="{x(v)}" cy="{y}" r="2"/>')
        bottom=155+i*145
        time.extend([label(10,bottom-98,repo),label(106,bottom-72,max(values)),label(126,bottom,0),
                     line(150,bottom,800,bottom),label(148,bottom+17,rows[0][0]),label(727,bottom+17,rows[-1][0])])
        prev=None
        for j,(_,v) in enumerate(rows):
            xx=150+j*650/(len(rows)-1)
            if v is None:
                time.append(line(xx,bottom+2,xx,bottom+6,'red'))
                prev=None
            else:
                yy=bottom-v*85/max(values)
                if prev: time.append(line(*prev,xx,yy,'#186183'))
                time.append(f'<circle cx="{xx}" cy="{yy}" r="1.2" fill="#186183"/>')
                prev=(xx,yy)
    for tick in range(0,maximum+1,10):box.append(label(x(tick),320,tick))
    save('boxplot.svg',340,box)
    save('timeseries.svg',910,time)


if __name__=='__main__':
    main()
