from check_c import groups, macro
from inputs import *
import re
from math import isclose

g=groups()
pdf=(HERE/'pdf.txt').read_text(encoding='utf8')
pages=re.split(r'(?m)^=== PDF \d+ ===\s*$',pdf)
tables={}
for p,body in enumerate(pages):
    for match in re.finditer(r'(?m)^\s*Bảng (\d+):',body):
        tail=body[match.end():]
        tables[int(match[1])]=(p,tail.split('Bảng ')[0].split('Ghi chú:')[0])
ledger=[]
def row(t,label,values):
    page,body=tables[t]
    pattern=r'^\s*'+re.escape(label).replace(r'\ ',r'\s+')+r'\s{2,}(.+)$'
    found=re.search(pattern,body,re.M)
    assert found,(t,label)
    tokens=found[1].split()
    assert len(tokens)==len(values),(t,label,tokens,values)
    for col,(token,v) in enumerate(zip(tokens,values),1):
        if isinstance(v,str):
            ok=token==v
        else:
            digits=len(token.rstrip('%').split(',')[1]) if ',' in token else 0
            num=float(token.rstrip('%').replace('.','').replace(',','.'))
            ok=abs(num-v)<=((.5*10**-digits+1e-10) if digits else 1e-10)
        ledger.append(dict(table=t,page=page,row=label,column=col,printed=token,computed=v,match=ok))
def mac(b,m,k='paired_mae',dim='overall',s='all'):
    return macro(g,b,dim,s,m,k)

labels={'all':'MC All-history','baseline':'Historical Mean',**{f'w{i}':f'MC Rolling {i}' for i in [4,8,12,16]}}
series=weekly()
repos=list(sorted(series))
repo_labels=['Matplotlib','NumPy','Pandas','Scikit-learn','SciPy','SymPy']
bs=(5,10,20)
aa=read(HERE/'A.json')
for label,v in [('Số repository',len(repos)),('Tổng số issue trong inventory',sum(r['inventory'] for r in aa['repo'].values())),('Issue được tạo trước năm 2023',aa['years']['pre']),('Issue được tạo trong năm 2023–2024',aa['years']['2023']+aa['years']['2024']),('Số tuần quan sát',104),('Số ô repository–tuần theo thiết kế',624)]:
    row(16,label,[v])
nweeks=sum(len(v) for v in series.values())
valid=sum(s['valid'] for s in aa['repo'].values())
for label,num in [('Ô repository–tuần đủ điều kiện sử dụng',valid),('Ô repository–tuần thiếu dữ liệu',nweeks-valid),('Tổng cộng',nweeks)]:
    row(18,label,[num,100*num/nweeks])
for repo,label in zip(repos,repo_labels):
    s=aa['repo'][repo]
    row(19,label,[len(grid),s['history'],100*s['history']/len(grid)])
    vals=[v for v in series[repo].values() if v is not None]
    row(20,label,[len(vals),sum(vals),mean(vals),median(vals),pstdev(vals),pstdev(vals)/mean(vals)])
row(19,'Tổng cộng',[120,70,100*70/120])
allrows=[r for _,rs in blocks() for r in rs if r['status']=='eligible']
cases=[r for r in allrows if r['method']=='all']
for b in bs:
    c=[r for r in cases if r['B']==b]
    actual=[r['actual'] for r in c if r['actual'] is not None]
    row(21,str(b),[len(c),len(actual),len(c)-len(actual),len(c)*6])
    row(36,str(b),[actual.count(1),len(actual),100*actual.count(1)/len(actual)])
row(21,'Tổng cộng',[len(cases),sum(r['actual'] is not None for r in cases),sum(r['actual'] is None for r in cases),len(allrows)])
for m in methods:
    label=labels[m]
    row(22,label,[mac(b,m) for b in bs])
    row(29,label,[mac(20,m,dim='cv',s=s) for s in ('low','mid')])
    row(30,label,[mac(20,m,dim='shift',s=s) for s in ('stable','up','down')])
    row(31,label,[mac(b,m,dim='stability',s='28_weeks') for b in bs])
    row(33,label,[mac(20,m,dim='year',s=s) for s in ('2023','2024')])
    if m!='baseline':
        for b in bs:
            row(23,f'{b} {label}',[100*mac(b,m,f'p{q}_common_coverage') for q in (50,80,90)])
            row(26,f'{b} {label}',[mac(b,m,f'p{q}_pinball') for q in (50,80,90)])
        row(27,label,[mac(b,m,'median_width') for b in bs])
    for table,repo,origin in [(34,'sympy/sympy','2023-09-25'),(35,'scikit-learn/scikit-learn','2024-12-16')]:
        r=next(r for r in allrows if (r['repo'],r['origin'],r['B'],r['method'])==(repo,origin,20,m))
        row(table,label,[r['point'],r.get('p80','–'),r.get('p90','–'),r['actual'] if r['actual'] is not None else '>'+str(r['observed'])])
for q in (50,80,90):
    vals=[100*mac(b,m,f'p{q}_calibration_gap') for b in bs for m in methods[1:]]
    row(24,f'P{q}',[min(vals),max(vals)])
for m,q in [('all',80),('w4',90)]:
    row(25,labels[m]+f' P{q}',[100*mac(20,m,f'p{q}_'+k) for k in ('known_coverage','lower','upper')])
for dim,names in [('cv',[('low','Thấp'),('mid','Trung bình'),('high','Cao'),('zero','Throughput bằng 0')]),('shift',[('stable','Ổn định'),('up','Tăng'),('down','Giảm'),('both_zero','Cả hai mức bằng 0'),('from_zero','Tăng từ 0')])]:
    for s,label in names:
        c=[r for r in cases if r['B']==20 and r['cv_group' if dim=='cv' else 'shift']==s]
        row(28,('CV' if dim=='cv' else 'Level Shift')+' '+label,[len(c),len(c)*100/70,len({r['repo'] for r in c})])
for t,settings in [(22,[(b,'overall','all') for b in bs]),(29,[(20,'cv',s) for s in ['low','mid']]),(30,[(20,'shift',s) for s in ['stable','up','down']]),(31,[(b,'stability','28_weeks') for b in bs]),(33,[(20,'year',s) for s in ['2023','2024']])]:
    subsets=[[v for (_,bb,dd,ss,mm),v in g.items() if (bb,dd,ss,mm)==(b,d,s,'all')] for b,d,s in settings]
    row(t,'Số trường hợp đánh giá',[str(sum(v['paired_n'] for v in group))+'/'+str(sum(v['total'] for v in group)) for group in subsets])
    row(t,'Số repository đóng góp',[sum(v['paired_n']>0 for v in group) for group in subsets])
for repo,label in zip(repos,repo_labels):
    vals=[g[repo,20,'overall','all',m] for m in ('all','w8','baseline')]
    row(32,label,[v['paired_mae'] for v in vals]+[f"{vals[0]['paired_n']}/{vals[0]['total']}"])
row(32,'Tổng hợp đều',[mac(20,m) for m in ('all','w8','baseline')]+['68/70'])
with (HERE/'D-cells.csv').open('w',encoding='utf-8-sig',newline='') as stream:
    out=csv.DictWriter(stream,fieldnames=list(ledger[0]))
    out.writeheader()
    out.writerows(ledger)
print(Counter(r['table'] for r in ledger),'cells',len(ledger),'failed',[r for r in ledger if not r['match']])
assert all(r['match'] for r in ledger)

