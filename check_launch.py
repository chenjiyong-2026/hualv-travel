#!/usr/bin/env python3
"""Pre-launch readiness check: placeholder contacts, assets, SEO/GEO essentials."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent
cfg = json.loads((ROOT / 'data/config.json').read_text(encoding='utf-8'))
issues, ok = [], []


def check(cond, good, bad):
    (ok if cond else issues).append(good if cond else bad)


ch = cfg['channels']
placeholders = ['your_', '0000000', 'yourdomain', 'example.com', 'hello@']
for key, val in [('whatsapp', ch.get('whatsapp', '')), ('telegram', ch.get('telegram', '')),
                 ('line', ch.get('line', '')), ('kakao', ch.get('kakao', '')),
                 ('zalo', ch.get('zalo', '')), ('wechat', ch.get('wechat', '')),
                 ('support_email', cfg.get('support_email', ''))]:
    bad = any(p in str(val) for p in placeholders) or not val
    check(not bad, 'contact.%s configured' % key, 'contact.%s is still a placeholder: %s' % (key, val))

check((ROOT / 'assets/og-cover.jpg').exists(), 'OG cover exists', 'OG cover missing')
check((ROOT / 'sitemap.xml').exists() and 'xhtml:link' in (ROOT / 'sitemap.xml').read_text(encoding='utf-8'),
      'sitemap has hreflang alternates', 'sitemap missing hreflang alternates')
check((ROOT / 'llms.txt').exists(), 'llms.txt exists', 'llms.txt missing')

home = (ROOT / 'index.html').read_text(encoding='utf-8')
for token, label in [('rel="canonical"', 'canonical'), ('hreflang="x-default"', 'hreflang'),
                     ('"@type": ["TravelAgency", "Service"]', 'Service schema'),
                     ('"@type": "HowTo"', 'HowTo schema'), ('"@type": "Dataset"', 'Dataset schema'),
                     ('og:image" content="https://', 'OG image URL'), ('hero-def', 'GEO definition'),
                     ('data:image/webp;base64,', 'inlined WebP photos')]:
    check(token in home, label + ' present', label + ' missing')

check('__PHOTO_' not in home and '__ICON_SVG__' not in home, 'no unresolved placeholders',
      'unresolved template placeholders in HTML')
zh_home = (ROOT / 'zh' / 'index.html').read_text(encoding='utf-8')
check(not re.search(r'Tier \d|Verified sources|Service scope|Unilateral visa-free|Editorial desk', zh_home),
      'no hardcoded leftovers in zh page', 'hardcoded localization leftovers in zh/index.html')

print('PASS %d | FAIL %d' % (len(ok), len(issues)))
for i in ok:
    print('  [OK]  ' + i)
for i in issues:
    print('  [FIX] ' + i)
sys.exit(1 if issues else 0)
