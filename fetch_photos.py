#!/usr/bin/env python3
"""Fetch real sight photos from Wikimedia Commons (open licenses) and compress them
for inlining into the Hualv static site. Retry + lenient filtering."""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).parent / 'assets' / 'photo'
OUT.mkdir(parents=True, exist_ok=True)
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15) HualvSiteBuilder/1.0'

SIGHTS = [
    ('hero', ['Guilin Li River', 'Li River karst landscape', 'Yangshuo karst mountains']),
    ('forbidden-city', ['Forbidden City', 'Meridian Gate Forbidden City', 'Forbidden City hall']),
    ('great-wall', ['Great Wall Mutianyu', 'Great Wall of China', 'Badaling Great Wall']),
    ('the-bund', ['Shanghai Pudong skyline', 'The Bund Shanghai', 'Oriental Pearl Tower night']),
    ('terracotta-army', ['Terracotta Army', 'Terracotta Army pit 1', 'Terracotta warriors']),
    ('west-lake', ['West Lake Hangzhou', 'Leifeng Pagoda', 'West Lake pagoda']),
    ('panda-base', ['Giant panda bamboo', 'Giant panda Chengdu', 'Ailuropoda melanoleuca']),
    ('zhangjiajie', ['Zhangjiajie', 'Zhangjiajie national forest', 'Tianzi Mountains']),
    ('yu-garden', ['Yuyuan Garden', 'Yu Garden Shanghai', 'Yuyuan Shanghai']),
    ('harbin-ice', ['Harbin Ice Festival', 'Harbin ice sculpture', 'Ice and Snow World Harbin']),
    ('datang-everbright', ['Giant Wild Goose Pagoda', 'Dayan Pagoda night', "Xi'an Big Wild Goose Pagoda"]),
    ('hongyadong', ['Hongya Cave', 'Hongyadong', 'Chongqing Hongya cave night']),
    ('tianmen-glass', ['Tianmen Mountain', 'Tianmenshan', 'Tianmen cave Zhangjiajie']),
    ('zhangye-danxia', ['Zhangye Danxia', 'Danxia landform Zhangye', 'Rainbow mountains China']),
    ('dali-erhai', ['Erhai Lake', 'Erhai Dali', 'Dali Erhai Lake Yunnan']),
]


def fetch(url, timeout=90, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as ex:
            last = ex
            time.sleep(2 * (i + 1))
    raise last


def pick_and_download(key, queries):
    raw = OUT / (key + '.jpg')
    if raw.exists():
        return raw
    for q in queries:
        try:
            data = json.loads(fetch('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode({
                'action': 'query', 'format': 'json',
                'generator': 'search', 'gsrsearch': 'filetype:bitmap ' + q,
                'gsrlimit': 10, 'gsrnamespace': 6,
                'prop': 'imageinfo', 'iiprop': 'url|size|mime',
                'iiurlwidth': 1280,
            })).decode('utf-8'))
        except Exception as ex:
            print('   api fail for %s: %s' % (q, ex))
            continue
        pages = (data.get('query') or {}).get('pages') or {}
        best = None
        for p in pages.values():
            ii = (p.get('imageinfo') or [{}])[0]
            if ii.get('mime') not in ('image/jpeg', 'image/png'):
                continue
            w, h = ii.get('width', 0), ii.get('height', 0)
            if w < 700:
                continue
            landscape_bonus = 400 if w >= h else 0
            score = min(w, 4000) + min(h, 3000) / 5 + landscape_bonus
            if best is None or score > best[0]:
                best = (score, ii.get('thumburl') or ii.get('url'))
        if best:
            try:
                blob = fetch(best[1])
                raw.write_bytes(blob)
                return raw
            except Exception as ex:
                print('   dl fail for %s: %s' % (q, ex))
    return None


def main():
    ok, fail = 0, []
    for key, queries in SIGHTS:
        path = pick_and_download(key, queries)
        if path:
            print('[ok] %-18s %6.1f KB' % (key, path.stat().st_size / 1024))
            ok += 1
        else:
            print('[miss] %s' % key)
            fail.append(key)
    print('downloaded %d/%d; failed: %s' % (ok, len(SIGHTS), fail))
    return fail


if __name__ == '__main__':
    main()
