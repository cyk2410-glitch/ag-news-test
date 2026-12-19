import json, time, urllib.request, urllib.parse
from pathlib import Path
brands=['현대자동차','기아','제네시스','BMW','벤츠','테슬라','아우디','포르쉐','BYD','볼보','토요타','폭스바겐']
results=[]
for brand in brands:
    query=f'"{brand}" (출시 OR 가격 OR 신차 OR 보조금) sourcecountry:southkorea'
    params=dict(query=query,mode='artlist',format='json',timespan='7d',maxrecords=20,sort='datedesc')
    url='https://api.gdeltproject.org/api/v2/doc/doc?'+urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'AG-news-feasibility-test/1.0'}),timeout=30) as r:
            data=json.load(r)
        articles=data.get('articles',[])
        if not isinstance(articles,list): raise ValueError('Unexpected articles format')
        result={'brand':brand,'status':'ok','count':len(articles),'articles':[{k:a.get(k) for k in ('title','url','domain','language','sourcecountry','seendate')} for a in articles]}
    except Exception as e:
        result={'brand':brand,'status':'error','error':str(e)}
    results.append(result)
    print(brand,result['status'],result.get('count',result.get('error')),flush=True)
    time.sleep(6)
Path('gdelt-report.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
if not any(r['status']=='ok' and r['count'] for r in results): raise SystemExit('No usable results; inspect report')
