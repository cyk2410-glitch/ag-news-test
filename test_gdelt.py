import json
import time
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

BRANDS = ['현대자동차','기아','제네시스','BMW','벤츠','테슬라','아우디','포르쉐','BYD','볼보','토요타','폭스바겐']
QUERY = '(' + ' OR '.join('"'+b+'"' for b in BRANDS) + ') sourcecountry:southkorea'
PARAMS = dict(query=QUERY, mode='artlist', format='json', timespan='7d', maxrecords=100, sort='datedesc')
URL = 'https://api.gdeltproject.org/api/v2/doc/doc?' + urllib.parse.urlencode(PARAMS)

def retry_delay(value):
    if not value:
        return 60
    try:
        return max(60, int(value))
    except ValueError:
        try:
            return max(60, int((parsedate_to_datetime(value)-datetime.now(timezone.utc)).total_seconds())+1)
        except (ValueError, TypeError, OverflowError):
            return 60

def main():
    report = dict(version=2, query=QUERY, attempts=[], articles=[], brand_title_matches={}, status='error')
    for attempt in range(1,3):
        print(f'Combined query: attempt {attempt}/2', flush=True)
        try:
            req = urllib.request.Request(URL, headers={'User-Agent':'AG-news-feasibility-test/2.0','Accept':'application/json'})
            with urllib.request.urlopen(req, timeout=30) as response:
                data = json.load(response)
            articles = data.get('articles', [])
            if not isinstance(articles,list):
                raise ValueError('Unexpected articles format')
            report['articles'] = [{k:a.get(k) for k in ('title','url','domain','language','sourcecountry','seendate')} for a in articles if isinstance(a,dict)]
            report['attempts'].append(dict(attempt=attempt,status='ok',count=len(report['articles'])))
            report['status'] = 'ok' if report['articles'] else 'empty'
            break
        except urllib.error.HTTPError as exc:
            delay = retry_delay(exc.headers.get('Retry-After')) if exc.code == 429 else None
            report['attempts'].append(dict(attempt=attempt,status='error',http_status=exc.code,retry_after=exc.headers.get('Retry-After'),error=str(exc)))
            print(str(exc), flush=True)
            if exc.code == 429 and attempt == 1 and delay <= 120:
                print(f'Waiting {delay}s before one retry', flush=True)
                time.sleep(delay)
                continue
            break
        except Exception as exc:
            report['attempts'].append(dict(attempt=attempt,status='error',error=str(exc)))
            print(str(exc), flush=True)
            break
    for brand in BRANDS:
        report['brand_title_matches'][brand] = sum(brand.casefold() in str(a.get('title') or '').casefold() for a in report['articles'])
    Path('gdelt-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Result:',report['status'],'articles:',len(report['articles']),flush=True)
    print('Title matches (not verified relevance):',report['brand_title_matches'],flush=True)
    return 0 if report['status']=='ok' else 1

if __name__ == '__main__':
    raise SystemExit(main())
