"""Reconstruct 50%-stage timing and heat sums from public reports and Daymet.
No network at import; all writes occur after validation. Python 3.11+.
"""
from __future__ import annotations
import datetime as dt, hashlib, io, json, math, os, pathlib, urllib.request, urllib.parse, time
from collections import Counter
import pandas as pd

ROOT=pathlib.Path(__file__).resolve().parents[1]
START, END=1981,2016
DIST={'IANW':('nw',43.1,-95.4),'IANC':('nc',43.1,-93.4),'IANE':('ne',43.1,-91.7),
      'IACW':('wc',42.1,-95.3),'IAC':('c',42.1,-93.6),'IACE':('ec',42.1,-91.6),
      'IASW':('sw',41.1,-95.1),'IASC':('sc',41.1,-93.5),'IASE':('se',41.1,-91.5)}
STAGES=['Planting','Emergence','Tasseling','Silking','Milk','Dough','Dent','Maturity','Harvest']
INTERVALS={'p.h':('Planting','Harvest'),'p.s':('Planting','Silking'),'s.h':('Silking','Harvest'),
           's.d':('Silking','Dough'),'d.d':('Dough','Dent'),'d.m':('Dent','Maturity'),'m.h':('Maturity','Harvest')}
INDICES=['GDD1030','GDD834','KDD1030','KDD834','CHU','GTI']
DIST_METRICS={'corn planted':'Planting','corn emerged':'Emergence','corn tasseled':'Tasseling','corn silking':'Silking','corn milk':'Milk','corn dough':'Dough','corn dented':'Dent','corn mature':'Maturity','corn harvested for grain':'Harvest'}
STATE_METRICS={'CP':'Planting','CE':'Emergence','CS':'Silking','CMI':'Milk','CDO':'Dough','CD':'Dent','CMA':'Maturity','CH':'Harvest'}
IEM='https://mesonet.agron.iastate.edu/cgi-bin/request/nass_iowa.py'
STATE='https://www.mesonet.agron.iastate.edu/plotting/auto/plot/127/state:IA::short_desc:{}::w:last::threshold:50::cmap:jet::_r:t::dpi:100.csv'
DAYMET='https://daymet.ornl.gov/single-pixel/api/data'

def fetch(url, sources):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'IowaCornPhenologyPortfolio/1.0 (historical research)'}),timeout=90) as response:
                data=response.read()
            if not data: raise ValueError('Empty response')
            sources.append({'url':url,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'retrieved_utc':dt.datetime.now(dt.timezone.utc).isoformat()})
            return data
        except Exception:
            if attempt==2: raise
            time.sleep(2**attempt)

def crossing(points, qc):
    """Logit interpolation strictly within an observed <=14-day bracket; no extrapolation."""
    seen={}; valid_count=0
    for date,value in points:
        if not math.isfinite(value) or not 0<=value<=100:
            qc['invalid_progress']+=1; continue
        valid_count+=1
        seen.setdefault(date,set()).add(value)
    if any(len(v)>1 for v in seen.values()):
        qc['conflicting_stage_series']+=1; return None
    qc['identical_duplicates']+=valid_count-sum(len(v) for v in seen.values())
    seq=sorted((d,next(iter(v))) for d,v in seen.items())
    if any(b[1]<a[1] for a,b in zip(seq,seq[1:])): qc['nonmonotone_stage_series']+=1
    for i,(date,pct) in enumerate(seq):
        if pct==50:return date
        if i and seq[i-1][1]<50<pct:
            a,p=seq[i-1]; span=(date-a).days
            if not 0<span<=14: qc['wide_bracket']+=1; return None
            if p==0 or pct==100:
                # Logistic undefined at endpoints; documented linear interpolation.
                qc['endpoint_linear_interpolation']+=1; w=(50-p)/(pct-p)
            else:
                logit=lambda x:math.log(x/(100-x))
                w=-logit(p)/(logit(pct)-logit(p))
            return a+dt.timedelta(days=round(w*span))
    qc['unbracketed_stage']+=1; return None

def stage_series(sources,qc):
    rows=[]; errors=[]
    try:
        df=pd.read_excel(io.BytesIO(fetch(IEM,sources)))
        df.columns=[str(c).strip().lower() for c in df.columns]
        if not {'valid','metric',*(v[0] for v in DIST.values())}<=set(df.columns):raise ValueError(f'Unexpected IEM columns: {list(df.columns)}')
        for rec in df.to_dict('records'):
            stage=DIST_METRICS.get(str(rec['metric']).strip().lower())
            date=pd.to_datetime(rec['valid'],errors='coerce')
            if stage is None or pd.isna(date) or not START<=date.year<=END:continue
            for district,(col,*_) in DIST.items():
                val=pd.to_numeric(rec[col],errors='coerce')
                if pd.notna(val):rows.append((district,date.date(),stage,float(val)))
                else:qc['missing_progress']+=1
    except Exception as e: errors.append(f'District source: {e}')
    for code,stage in STATE_METRICS.items():
        try:
            df=pd.read_csv(io.BytesIO(fetch(STATE.format(code),sources)))
            if not {'year','week_ending','num_value'}<=set(df.columns):raise ValueError('Unexpected state schema')
            df=df[df.year.between(START,END)].copy()
            df['week_ending']=pd.to_datetime(df.week_ending,errors='coerce')
            df['num_value']=pd.to_numeric(df.num_value,errors='coerce')
            # IEM may append a 100% endpoint; remove all terminal 100s conservatively.
            for year,g in df.groupby('year'):
                g=g.sort_values('week_ending').dropna(subset=['week_ending','num_value'])
                while len(g) and g.iloc[-1].num_value==100:
                    g=g.iloc[:-1];qc['state_terminal_100_removed']+=1
                for r in g.itertuples():rows.append(('IA',r.week_ending.date(),stage,float(r.num_value)))
        except Exception as e:errors.append(f'State {stage}: {e}')
    return rows,errors

def thermal(lo,hi,reproductive):
    if not all(math.isfinite(t) for t in (lo,hi)) or not -80<lo<=hi<65:raise ValueError('Invalid temperature')
    g=lambda a,b:max(0,(min(b,max(a,lo))+min(b,max(a,hi)))/2-a)
    k=max(hi-30,0); m=(lo+hi)/2; t=max(hi-10,0)
    chu=(1.8*max(lo-4.4,0)+max(0,3.33*t-0.084*t*t))/2
    gti=5.3581+0.011178*m*m if reproductive else 0.043177*m*m-0.000894*m**3
    return [g(10,30),g(8,34),g(10,30)-k,g(8,34)-k,chu,gti]

def weather(loc, sources):
    _,lat,lon=DIST.get(loc,('iowa',42.1,-93.6))
    url=DAYMET+'?'+urllib.parse.urlencode({'lat':lat,'lon':lon,'vars':'tmin,tmax','start':f'{START}-01-01','end':f'{END}-12-31'})
    data=fetch(url,sources).decode('utf-8-sig').splitlines()
    ix=next(i for i,l in enumerate(data) if l.lower().startswith('year,yday'))
    df=pd.read_csv(io.StringIO('\n'.join(data[ix:])))
    df.columns=[c.strip() for c in df.columns]
    low=next(c for c in df if c.startswith('tmin'));high=next(c for c in df if c.startswith('tmax'))
    out={}
    for y,d,lo,hi in df[['year','yday',low,high]].itertuples(index=False,name=None):
        date=dt.date(int(y),1,1)+dt.timedelta(days=int(d)-1)
        if date in out:raise ValueError('Duplicate Daymet date')
        if math.isfinite(lo) and math.isfinite(hi) and -80<lo<=hi<65:out[date]=(lo,hi)
    return out

def normalized_doy(date):
    # Use a common non-leap calendar for risk thresholds and comparison.
    return (dt.date(2001,date.month,date.day)-dt.date(2001,1,1)).days+1 if (date.month,date.day)!=(2,29) else 59

def build(rows, sources, qc, errors):
    series={}
    for loc,date,stage,pct in rows:series.setdefault((loc,date.year,stage),[]).append((date,pct))
    dates={}
    for (loc,year,stage),points in series.items():
        date=crossing(points,qc)
        if date:dates.setdefault((loc,year),{})[stage]=date
    output=[]
    for loc in sorted({l for l,y in dates}):
        try:temps=weather(loc,sources)
        except Exception as e:errors.append(f'Weather {loc}: {e}');temps={}
        for (l,year),st in sorted(dates.items()):
            if l!=loc:continue
            ordered=[st[s] for s in STAGES if s in st]
            if ordered!=sorted(ordered):qc['nonchronological_stage_rows']+=1;continue
            dur={};heat={}
            for key,(a,b) in INTERVALS.items():
                if a not in st or b not in st or st[b]<=st[a]:continue
                days=(st[b]-st[a]).days;dur[key]=days
                if 'Silking' not in st:continue
                vals=[]
                for n in range(days):
                    day=st[a]+dt.timedelta(days=n)
                    if day not in temps:break
                    vals.append(thermal(*temps[day],day>=st['Silking']))
                if len(vals)==days:heat[key]={k:round(sum(v[i] for v in vals),6) for i,k in enumerate(INDICES)}
                else:qc['incomplete_weather_intervals']+=1
            output.append({'district':loc,'year':year,'stages':{s:normalized_doy(d) for s,d in st.items()},'dates':{s:d.isoformat() for s,d in st.items()},'duration':dur,'heat':heat})
    return output

def validate(rows):
    if not rows:raise ValueError('No observed data produced')
    seen=set()
    for r in rows:
        k=(r['district'],r['year'])
        if k in seen:raise ValueError('Duplicate district/year')
        seen.add(k)
        if k[0] not in set(DIST)|{'IA'} or not START<=k[1]<=END:raise ValueError('Invalid key')
        for stage,doy in r['stages'].items():
            if stage not in STAGES or not 1<=doy<=365:raise ValueError('Invalid stage')
        for k,d in r['duration'].items():
            if k not in INTERVALS or not 0<d<=365:raise ValueError('Invalid duration')
        for k,vals in r['heat'].items():
            if k not in r['duration'] or set(vals)!=set(INDICES) or not all(math.isfinite(x) for x in vals.values()):raise ValueError('Invalid thermal data')
    for scope in ('district','state'):
        subset=[r for r in rows if (r['district']=='IA')==(scope=='state') and 'p.h' in r['heat']]
        years={r['year'] for r in subset}
        if END in years and len(years-{END})>=11:return
    raise ValueError('No geography has 11 training/CV years and a 2016 full-season thermal holdout')

def main():
    sources=[];qc=Counter();weekly,errors=stage_series(sources,qc)
    rows=build(weekly,sources,qc,errors);validate(rows)
    coverage={}
    for loc in sorted({r['district'] for r in rows}):
        group=[r for r in rows if r['district']==loc]
        coverage[loc]={'rows':len(group),'years':sorted(r['year'] for r in group),'stage_counts':{s:sum(s in r['stages'] for r in group) for s in STAGES},'interval_counts':{k:sum(k in r['heat'] for r in group) for k in INTERVALS}}
    payload={'schema':1,'method':'Reconstructed USDA-NASS/IEM stage dates and Daymet representative-point daily temperatures; not original thermal-times files','rows':rows,'provenance':{'sources':sources,'quality':dict(qc),'coverage':coverage,'warnings':errors,'weekly_values':len(weekly),'record_count':len(rows),'target_years':[START,END],'coordinates':DIST,'state_point':[42.1,-93.6]}}
    path=ROOT/'site'/'data.json';tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(payload,allow_nan=False,separators=(',',':')),encoding='utf-8');os.replace(tmp,path)
    print(json.dumps(payload['provenance'],indent=2));print(f'Validated {len(rows)} district/state-year records')
if __name__=='__main__':main()
