#!/usr/bin/env python3
"""Build the 13-language Hualv (华旅) Concierge static site (SEO + GEO)."""
import base64
import html
import io
import json
import re
import urllib.parse
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).parent
CFG = json.loads((ROOT / 'data/config.json').read_text(encoding='utf-8'))
CONTENT = json.loads((ROOT / 'data/content.json').read_text(encoding='utf-8'))
SIGHTS_I18N = json.loads((ROOT / 'data/sights_i18n.json').read_text(encoding='utf-8'))
OPT = json.loads((ROOT / 'data/optimize_i18n.json').read_text(encoding='utf-8'))
COUNTRY_ZH = json.loads((ROOT / 'data/countries_zh.json').read_text(encoding='utf-8'))
LANGS = {p.stem: json.loads(p.read_text(encoding='utf-8'))
         for p in sorted((ROOT / 'data/langs').glob('*.json'))}
CODES = [x['code'] for x in CFG['languages']]
LANG_BY = {x['code']: x for x in CFG['languages']}
BASE = CFG['domain_base'].rstrip('/')
NOW = CFG['updated']
# Inline assets so every page is self-contained (works in single-file preview too).
CSS_INLINE = (ROOT / 'assets/style.css').read_text(encoding='utf-8')
JS_INLINE = (ROOT / 'assets/app.js').read_text(encoding='utf-8')
ICON_SVG = (ROOT / 'assets/hualv-icon.svg').read_text(encoding='utf-8').strip()
def _icon_ids(svg, suffix):
    """Namespace SVG ids so multiple inline instances never collide."""
    for token in ('hlBg', 'hlSun', 'hlGold', 'hlClip'):
        svg = svg.replace(token, 'h' + suffix + token[2:])
    return svg
ICON_SVG_HERO = _icon_ids(ICON_SVG, 'a')
ICON_SVG_FOOT = _icon_ids(ICON_SVG, 'b')
FAVICON_URI = 'data:image/svg+xml,' + urllib.parse.quote(ICON_SVG)


def _b64_image(path, max_w, quality):
    """Compress a photo and return an inline WebP data URI (smaller than JPEG at equal quality)."""
    im = Image.open(path).convert('RGB')
    if im.width > max_w:
        im = im.resize((max_w, max(1, int(im.height * max_w / im.width))), Image.LANCZOS)
    buf = io.BytesIO()
    try:
        im.save(buf, 'WEBP', quality=quality, method=6)
        return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')
    except Exception:
        im.save(buf, 'JPEG', quality=quality, optimize=True, progressive=True)
        return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')


def _load_photos():
    """sight id -> inline data URI. Real photos first, bundled SVG art as fallback."""
    photos = {}
    for p in sorted((ROOT / 'assets/photo').glob('*.jpg')):
        hero = p.stem == 'hero'
        photos[p.stem] = _b64_image(p, 1400 if hero else 760, 74 if hero else 72)
    for p in sorted((ROOT / 'assets/art').glob('*.svg')):
        if p.stem not in photos:
            photos[p.stem] = 'data:image/svg+xml,' + urllib.parse.quote(
                p.read_text(encoding='utf-8'))
    return photos


PHOTOS = _load_photos()


def photo_uri(sight_id):
    return PHOTOS.get(sight_id) or PHOTOS.get('hero', '')


def inline_photos(html_str):
    return re.sub(r'__PHOTO_([a-z0-9-]+)__', lambda m: photo_uri(m.group(1)), html_str)


def e(s):
    return html.escape(str(s), quote=True)


def safe_json(obj):
    return json.dumps(obj, ensure_ascii=False).replace('</', '<\\/')


def href_for(code, prefix):
    """Link to a language homepage. Explicit index.html works on both file:// and HTTP."""
    if code == 'en':
        return './index.html' if prefix == '' else prefix + 'index.html'
    return prefix + code + '/index.html'


def hreflangs():
    out = []
    for code in CODES:
        hl = LANG_BY[code].get('hreflang', code)
        url = BASE + '/' if code == 'en' else BASE + '/' + code + '/'
        out.append('<link rel="alternate" hreflang="%s" href="%s">' % (e(hl), e(url)))
    out.append('<link rel="alternate" hreflang="x-default" href="%s/">' % e(BASE))
    return '\n  '.join(out)


def lang_options(code, prefix):
    """Rendered client-side from window.LANG_OPTIONS to keep opening copy clean."""
    return ''


def lang_options_data(code, prefix):
    out = []
    for tier in (1, 2, 3):
        opts = [x for x in CFG['languages'] if x['tier'] == tier]
        if not opts:
            continue
        out.append('<div class="lang-group">%s</div>' % e(OPT[code]['tier'][tier - 1]))
        for x in opts:
            active = ' active' if x['code'] == code else ''
            out.append('<a class="lang-opt%s" href="%s" hreflang="%s" data-lang="%s">'
                       '<span class="flag">%s</span><span>%s</span><span class="native">%s</span></a>'
                       % (active, e(href_for(x['code'], prefix)), e(x.get('hreflang', x['code'])),
                          e(x['code']), e(x['flag']), e(x['name']), e(x['native'])))
    return ''.join(out)


def channel_defs():
    ch = CFG['channels']
    return [
        ('whatsapp', 'WhatsApp', '💬', ch.get('whatsapp', '')),
        ('kakao', 'KakaoTalk', '🟡', ''),
        ('telegram', 'Telegram', '✈️', ch.get('telegram', '')),
        ('line', 'LINE', '🟢', ''),
        ('zalo', 'Zalo', '🔵', ''),
        ('wechat', 'WeChat', '🟩', ch.get('wechat', '')),
        ('email', 'Email', '✉️', CFG['support_email']),
    ]


def schema_for(code, prefix):
    L = LANGS[code]
    ui = L['ui']
    tdk = L['tdk']
    url = BASE + '/' if code == 'en' else BASE + '/' + code + '/'
    canonical = url
    org = {
        '@type': 'Organization',
        '@id': BASE + '/#organization',
        'name': CFG['brand'],
        'url': BASE + '/',
        'description': ui['hero']['lead'],
        'contactPoint': {'@type': 'ContactPoint', 'email': CFG['support_email'],
                         'contactType': 'customer service', 'availableLanguage': CODES}
    }
    how = OPT[code]['howto']
    service = {
        '@type': ['TravelAgency', 'Service'],
        '@id': canonical + '#service',
        'name': CFG['brand'],
        'url': canonical,
        'description': tdk['description'],
        'serviceType': ['Foreigner-friendly hotel booking', 'Licensed private tour guide',
                        '1-on-1 travel concierge'],
        'areaServed': ['China', 'Worldwide'],
        'inLanguage': LANG_BY[code].get('hreflang', code),
        'provider': {'@id': BASE + '/#organization'},
        'availableChannel': {'@type': 'ServiceChannel', 'serviceUrl': canonical}
    }
    howto = {
        '@type': 'HowTo',
        '@id': canonical + '#howto',
        'name': how['h2'],
        'description': how['lead'],
        'inLanguage': LANG_BY[code].get('hreflang', code),
        'step': [{'@type': 'HowToStep', 'position': i + 1,
                  'name': st['t'], 'text': st['d']}
                 for i, st in enumerate(how['steps'])]
    }
    vf = CONTENT['visa_free']
    dataset = {
        '@type': 'Dataset',
        '@id': canonical + '#visa-dataset',
        'name': 'China visa-free entry policies (' + NOW + ')',
        'description': OPT[code]['definition'],
        'inLanguage': LANG_BY[code].get('hreflang', code),
        'dateModified': NOW,
        'license': 'https://creativecommons.org/licenses/by/4.0/',
        'source': [{'@type': 'CreativeWork', 'name': x['name'], 'url': x['url']}
                   for x in CONTENT['sources']],
        'keywords': ['China visa-free', '240-hour transit visa-free', 'Hainan visa-free'],
        'distribution': {'@type': 'DataDownload',
                         'contentUrl': BASE + '/sitemap.xml', 'encodingFormat': 'application/xml'}
    }
    faq = {
        '@type': 'FAQPage',
        'mainEntity': [{'@type': 'Question', 'name': q['q'],
                        'acceptedAnswer': {'@type': 'Answer', 'text': q['a']}}
                       for q in ui['faq']['items']]
    }
    items = []
    for a in CONTENT['attractions'][:6]:
        a = sight_i18n(a, code)
        items.append({'@type': 'ListItem', 'position': len(items) + 1,
                      'name': '%s, %s' % (a['name'], a['city']),
                      'description': a['desc']})
    itemlist = {'@type': 'ItemList', 'name': 'Notable China attractions', 'itemListElement': items}
    crumb = {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': CFG['brand'], 'item': BASE + '/'}
    ]}
    site = {'@type': 'WebSite', 'name': CFG['brand'], 'url': BASE + '/',
            'inLanguage': LANG_BY[code].get('hreflang', code)}
    return '\n  '.join('<script type="application/ld+json">%s</script>' % safe_json(x)
                       for x in (org, service, howto, dataset, faq, itemlist, crumb, site))


def head(code, title, desc, keywords, canonical, prefix, extra_schema='', article_meta=''):
    L = LANGS[code]
    d = L.get('dir', 'ltr')
    og_img = BASE + '/assets/og-cover.jpg'
    og_locale = {'en': 'en_US', 'zh': 'zh_CN', 'ko': 'ko_KR', 'ja': 'ja_JP',
                 'ru': 'ru_RU', 'fr': 'fr_FR', 'es': 'es_ES', 'de': 'de_DE',
                 'th': 'th_TH', 'vi': 'vi_VN', 'ar': 'ar_SA', 'pt': 'pt_BR',
                 'it': 'it_IT'}.get(code, 'en_US')
    og = ('<meta property="og:type" content="%s">'
          '<meta property="og:site_name" content="%s">'
          '<meta property="og:title" content="%s">'
          '<meta property="og:description" content="%s">'
          '<meta property="og:url" content="%s">'
          '<meta property="og:image" content="%s">'
          '<meta property="og:image:width" content="1200">'
          '<meta property="og:image:height" content="630">'
          '<meta property="og:image:alt" content="China travel scenery curated by Hualv">'
          '<meta property="og:locale" content="%s">'
          '<meta name="twitter:card" content="summary_large_image">'
          '<meta name="twitter:title" content="%s">'
          '<meta name="twitter:description" content="%s">'
          '<meta name="twitter:image" content="%s">'
          '<meta name="author" content="%s">'
          % ('article' if article_meta else 'website', e(CFG['brand']), e(title), e(desc),
             e(canonical), e(og_img), og_locale, e(title), e(desc), e(og_img),
             e(CFG['brand'])))
    html_out = '''<!DOCTYPE html>
<html lang="%s" dir="%s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
<meta name="keywords" content="%s">
<link rel="canonical" href="%s">
  %s
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="theme-color" content="#fbfbfd">
<link rel="icon" type="image/svg+xml" href="__FAVICON_URI__">
%s
%s
<style>/*__INLINE_CSS__*/</style>
%s
</head>''' % (e(LANG_BY[code].get('hreflang', code)), e(d), e(title), e(desc), e(keywords),
              e(canonical), hreflangs(), og, extra_schema, article_meta)
    return html_out.replace('__FAVICON_URI__', FAVICON_URI).replace('/*__INLINE_CSS__*/', CSS_INLINE)


def nav_bar(code, prefix, ui):
    n = ui['nav']
    cur = LANG_BY[code]
    links = [('#services', n['services']), ('#attractions', n['attractions']),
             ('#visa', n['visa']), ('#updates', n['updates']), ('#contact', n['contact'])]
    out = '''<header class="topbar">
  <div class="wrap nav">
    <a class="brand" href="%s"><span class="brand-mark">__ICON_SVG__</span><span class="txt">%s</span></a>
    <nav class="nav-links" aria-label="Primary">
      %s
    </nav>
    <div class="nav-actions">
      <details class="lang-wrap">
        <summary class="lang-btn" aria-label="%s">
          <span class="flag">%s</span><span>%s</span>
          <svg class="chev" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M2 4l4 4 4-4"/></svg>
        </summary>
        <div class="lang-menu" role="menu">__LANG_MENU__</div>
      </details>
      <a class="btn btn-primary btn-sm" href="#contact">%s <span class="arrow">→</span></a>
      <button class="mobile-toggle" type="button" aria-label="%s" aria-expanded="false">
        <svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M2 5h14M2 9h14M2 13h14"/></svg>
      </button>
    </div>
  </div>
</header>''' % (e(href_for('en', prefix)), e(CFG['brand']),
                '\n      '.join('<a href="%s">%s</a>' % (h, e(t)) for h, t in links),
                e(ui['lang']['aria']), e(cur['flag']), e(cur['native']),
                e(n['chat']), e(ui['misc']['menu']))
    return out.replace('__ICON_SVG__', ICON_SVG).replace('__LANG_MENU__', '')


def footer(code, prefix, ui):
    f = ui['footer']
    n = ui['nav']
    links = [('#services', n['services']), ('#attractions', n['attractions']),
             ('#viral', n['viral']), ('#visa', n['visa']),
             ('#updates', n['updates']), ('#faq', n['faq']), ('#contact', n['contact']),
             (prefix + 'journal/index.html', ui['updates']['all'])]
    out = '''<footer>
  <div class="wrap">
    <div class="footer-grid">
      <div>
        <div class="brand"><span class="brand-mark">__ICON_SVG__</span><span class="txt">%s</span></div>
        <p style="margin-top:16px">%s</p>
        <p style="margin-top:12px">%s</p>
        <p style="margin-top:12px">%s</p>
      </div>
      <div>
        <h4>%s</h4>
        <div class="footer-links">%s</div>
      </div>
    </div>
    <div class="footer-bottom">
      <span>© %s %s. %s</span>
      <span>%s: %s</span>
    </div>
  </div>
</footer>''' % (e(CFG['brand']), e(f['about']), e(f['note']), e(f['links']),
                '\n        '.join('<a href="%s">%s</a>' % (h, e(t)) for h, t in links),
                '2026', e(CFG['brand']), e(f['rights']), e(ui['misc']['updated']), e(NOW),
                e(OPT[code]['eeat']['editorial']))
    return out.replace('__ICON_SVG__', ICON_SVG_FOOT)


def scripts(code, prefix):
    L = LANGS[code]
    ui = L['ui']
    cfg = {'primary': LANG_BY[code]['primary'], 'email': CFG['support_email'],
           'channels': CFG['channels']}
    ui_text = {'days': '-day', 'msgHead': 'Hello, I would like to plan a trip to China:',
               'msgService': 'Service', 'msgCities': 'Cities', 'msgDates': 'Dates',
               'msgPeople': 'Travelers', 'msgNotes': 'Notes',
               'copied': 'Message copied — paste it into the chat.',
               'wechatId': 'WeChat ID'}
    # Localize core composer labels where available
    ui_text['msgService'] = ui['contact']['fields']['service']
    ui_text['msgCities'] = ui['contact']['fields']['cities']
    ui_text['msgDates'] = ui['contact']['fields']['dates']
    ui_text['msgPeople'] = ui['contact']['fields']['people']
    ui_text['msgNotes'] = ui['contact']['fields']['notes']
    if code == 'zh':
        ui_text.update({'days': '天', 'msgHead': '你好，我想咨询赴华行程：',
                        'copied': '消息已复制，请粘贴到聊天窗口发送。', 'wechatId': '微信号'})
    elif code == 'ko':
        ui_text.update({'days': '일', 'msgHead': '안녕하세요, 중국 여행 상담을 요청합니다:',
                        'copied': '메시지가 복사되었습니다. 채팅에 붙여넣어 주세요.', 'wechatId': '위챗 ID'})
    elif code == 'ja':
        ui_text.update({'days': '日', 'msgHead': 'こんにちは、中国旅行について相談したいです:',
                        'copied': 'メッセージをコピーしました。チャットに貼り付けてください。', 'wechatId': 'WeChat ID'})
    elif code == 'ru':
        ui_text.update({'days': 'дн.', 'msgHead': 'Здравствуйте, хочу спланировать поездку в Китай:',
                        'copied': 'Сообщение скопировано — вставьте его в чат.', 'wechatId': 'WeChat ID'})
    elif code == 'fr':
        ui_text.update({'days': 'j', 'msgHead': 'Bonjour, je souhaite préparer un voyage en Chine :',
                        'copied': 'Message copié — collez-le dans le chat.', 'wechatId': 'ID WeChat'})
    out = ('<script>window.SITE_CONFIG=%s;window.UI_TEXT=%s;window.VISA_DATA=%s;'
           'window.LANG_MENU_HTML=%s;window.COUNTRY_MAP=%s;</script>\n'
           '<script>/*__INLINE_JS__*/</script>'
           % (safe_json(cfg), safe_json(ui_text), safe_json(CONTENT['visa_free']),
              safe_json(lang_options_data(code, prefix)),
              safe_json(COUNTRY_ZH if code == 'zh' else {})))
    return out.replace('/*__INLINE_JS__*/', JS_INLINE)


def sight_i18n(x, code):
    """Override sight fields with per-language translations when available."""
    o = (SIGHTS_I18N.get(code) or {}).get('sights', {}).get(x['id'])
    if not o:
        return x
    y = dict(x)
    for k, src in (('name', 'n'), ('city', 'c'), ('tag', 't'), ('desc', 'd'),
                   ('duration', 'dur'), ('tip', 'tip'), ('why', 'why'), ('best', 'best')):
        if o.get(src):
            y[k] = o[src]
    return y


def render_home(code):
    L = LANGS[code]
    ui, tdk = L['ui'], L['tdk']
    prefix = '' if code == 'en' else '../'
    canonical = BASE + '/' if code == 'en' else BASE + '/' + code + '/'
    parts = [head(code, tdk['title'], tdk['description'], tdk['keywords'], canonical, prefix,
                  '  ' + schema_for(code, prefix))]
    parts.append('<body>')
    parts.append('<a class="skip" href="#main">%s</a>' % e(ui['misc']['skip']))
    parts.append(nav_bar(code, prefix, ui))
    parts.append('<main id="main">')

    # HERO
    h = dict(ui['hero'])
    h.update({k: v for k, v in (SIGHTS_I18N.get(code) or {}).get('hero', {}).items() if v})
    parts.append('''<section class="hero">
  <div class="wrap hero-grid">
    <div class="reveal">
      <div class="eyebrow">%s</div>
      <p class="hero-def">%s</p>
      <h1>%s</h1>
      <p class="lead">%s</p>
      <div class="badge-pill"><span class="dot"></span>%s</div>
      <div class="hero-cta">
        <button class="btn btn-primary" type="button" data-channel="%s">%s <span class="arrow">→</span></button>
        <a class="btn btn-ghost" href="#contact">%s</a>
      </div>
      <div class="trust-row">%s</div>
    </div>
    <div class="hero-art reveal">
      <img src="__PHOTO_hero__" alt="Real photo of China scenery at golden hour, curated for a premium travel experience">
      <div class="hero-float"><span class="pulse"></span>%s</div>
      <div class="hero-card">
        <span class="ico">__ICON_SVG__</span>
        <div><strong>%s</strong><small>%s</small></div>
      </div>
    </div>
  </div>
      </section>''' % (e(h['eyebrow']), e(OPT[code]['definition']), e(h['h1']), e(h['lead']), e(h['badge']),
                 e(LANG_BY[code]['primary']), e(h['cta_primary']), e(h['cta_secondary']),
                 ''.join('<span><span class="tick">✓</span>%s</span>' % e(t) for t in h['trust']),
                 e(ui['contact']['response']),
                 e(CFG['brand']), e(ui['nav']['chat'])))

    # HIGHLIGHTS CAROUSEL (photos reused from already-inlined card images)
    ca = (SIGHTS_I18N.get(code) or {}).get('carousel') or {
        'eyebrow': 'Highlights', 'h2': 'A taste of the journey', 'sub': ''}
    parts.append('''<section id="highlights" class="carousel-sec">
  <div class="wrap">
    <div class="sec-head reveal"><div class="eyebrow">%s</div><h2>%s</h2><p class="lead">%s</p></div>
    <div class="carousel reveal" id="heroCarousel" data-ids="great-wall,forbidden-city,zhangjiajie,the-bund,hongyadong,panda-base">
      <div class="car-track"></div>
      <button class="car-btn prev" type="button" aria-label="Previous slide">&lsaquo;</button>
      <button class="car-btn next" type="button" aria-label="Next slide">&rsaquo;</button>
      <div class="car-dots"></div>
    </div>
  </div>
</section>''' % (e(ca['eyebrow']), e(ca['h2']), e(ca.get('sub', ''))))

    # SERVICES
    s = ui['services']
    cards = []
    for c in s['cards']:
        cards.append('''<article class="card service-card reveal">
      <span class="tag">%s</span>
      <h3>%s</h3>
      <p class="desc">%s</p>
      <ul class="bullets">%s</ul>
      <div class="card-foot"><a class="link-arrow" href="#contact">%s <span class="arrow">→</span></a></div>
    </article>''' % (e(c['tag']), e(c['title']), e(c['desc']),
                     ''.join('<li>%s</li>' % e(b) for b in c['bullets']), e(c['cta'])))
    parts.append('''<section id="services">
  <div class="wrap">
    <div class="sec-head reveal"><div class="eyebrow">%s</div><h2>%s</h2><p class="lead">%s</p></div>
    <div class="bento">%s</div>
  </div>
</section>''' % (e(s['eyebrow']), e(s['h2']), e(s['lead']), '\n    '.join(cards)))

    # HOW IT WORKS (3-step service flow)
    how = OPT[code]['howto']
    steps_html = ''.join('<div class="step reveal"><span class="step-num">0%d</span><h3>%s</h3><p>%s</p></div>' % (i + 1, e(st['t']), e(st['d']))
                         for i, st in enumerate(how['steps']))
    parts.append('''<section id="howto" class="tint">
  <div class="wrap">
    <div class="sec-head reveal"><div class="eyebrow">%s</div><h2>%s</h2><p class="lead">%s</p></div>
    <div class="steps">%s</div>
  </div>
</section>''' % (e(how['eyebrow']), e(how['h2']), e(how['lead']), steps_html))

    # ATTRACTIONS
    a = ui['attractions']
    acards = []
    for x in CONTENT['attractions']:
        x = sight_i18n(x, code)
        card = '''<article class="place reveal" data-sight="__SID__">
      <div class="place-media"><img src="__PHOTO_PLACE__" alt="%s in %s, China" loading="lazy"><span class="pill">%s</span></div>
      <div class="place-body">
        <div class="place-city">%s</div>
        <h3>%s</h3>
        <p>%s</p>
        <div class="meta-line"><span><b>%s</b> %s</span><span>%s</span></div>
        <a class="link-arrow" href="#contact">%s <span class="arrow">→</span></a>
      </div>
    </article>''' % (e(x['name']), e(x['city']), e(x['tag']),
                     e(x['city']), e(x['name']), e(x['desc']),
                     e(a['duration']), e(x['duration']), e(a['tip']), e(a['cta']))
        acards.append(card.replace('__PHOTO_PLACE__', '__PHOTO_' + x['id'] + '__').replace('__SID__', x['id']))
    parts.append('''<section id="attractions" class="tint">
  <div class="wrap">
    <div class="sec-head reveal"><div class="eyebrow">%s</div><h2>%s</h2><p class="lead">%s</p></div>
    <div class="grid-4">%s</div>
  </div>
</section>''' % (e(a['eyebrow']), e(a['h2']), e(a['lead']), '\n    '.join(acards)))

    # VIRAL SPOTS
    v = ui['viral']
    vcards = []
    for x in CONTENT['viral_spots']:
        x = sight_i18n(x, code)
        vcard = '''<article class="place reveal" data-sight="__SID__">
      <div class="place-media"><img src="__PHOTO_PLACE__" alt="%s in %s, China" loading="lazy"><span class="pill">%s</span></div>
      <div class="place-body">
        <div class="place-city">%s</div>
        <h3>%s</h3>
        <p><b>%s:</b> %s</p>
        <div class="meta-line"><span><b>%s</b> %s</span><span><b>%s</b> %s</span></div>
        <a class="link-arrow" href="#contact">%s <span class="arrow">→</span></a>
      </div>
    </article>''' % (e(x['name']), e(x['city']), e(x['tag']),
                     e(x['city']), e(x['name']), e(v['why']), e(x['why']),
                     e(v['best']), e(x['best']), e(v['tip']), e(x['tip']), e(v['cta']))
        vcards.append(vcard.replace('__PHOTO_PLACE__', '__PHOTO_' + x['id'] + '__').replace('__SID__', x['id']))
    parts.append('''<section id="viral">
  <div class="wrap">
    <div class="sec-head reveal"><div class="eyebrow">%s</div><h2>%s</h2><p class="lead">%s</p></div>
    <div class="grid-3">%s</div>
  </div>
</section>''' % (e(v['eyebrow']), e(v['h2']), e(v['lead']), '\n    '.join(vcards)))

    # VISA-FREE MODULE
    vt = OPT[code]['visa']
    ee = OPT[code]['eeat']
    def _td(txt, last=False):
        b = '' if last else 'border-bottom:1px solid rgba(0,0,0,.06);'
        return '<td style="padding:10px 8px;%s">%s</td>' % (b, e(txt))
    _vrows = [(vt['p'][0], '50', '30', vt['c'][0]),
              (vt['p'][1], '57', '10', vt['c'][1]),
              (vt['p'][2], '61', '30', vt['c'][2])]
    visa_table_html = (
        '<table style="width:100%;border-collapse:collapse;margin-top:28px;font-size:.86rem" aria-label="Visa-free policy comparison">'
        '<thead><tr style="text-align:start;border-bottom:1px solid rgba(0,0,0,.1)">'
        + ''.join('<th style="padding:10px 8px;text-align:start">%s</th>' % e(x) for x in vt['h'])
        + '</tr></thead><tbody>'
        + ''.join('<tr>' + ''.join(_td(v, j == 3) for j, v in enumerate(row)) + '</tr>' for row in _vrows)
        + '</tbody></table>')
    vi = ui['visa']
    vf = CONTENT['visa_free']
    tabs = [('unilateral_30d', vi['tabs']['unilateral'], len(vf['unilateral_30d']['countries'])),
            ('transit_240h', vi['tabs']['transit'],
             len(vf['transit_240h']['countries']) if 'countries' in vf['transit_240h'] else 0),
            ('hainan_30d', vi['tabs']['hainan'], 0)]
    tab_html = ''.join('<button class="tab%s" type="button" data-tab="%s" aria-selected="%s">%s</button>'
                       % (' active' if i == 0 else '', t, 'true' if i == 0 else 'false', e(label))
                       for i, (t, label, _) in enumerate(tabs))
    srcs = ''.join('<a href="%s" target="_blank" rel="noopener">%s</a>' % (e(s['url']), e(s['name']))
                   for s in CONTENT['sources'])
    eeat_html = (
        '<div class="eeat-item"><b>%s</b><span>%s · %s %s</span></div>'
        '<div class="eeat-item"><b>%s</b><span>%s</span></div>'
        '<div class="eeat-item"><b>%s</b><span>%s</span></div>'
        % (ee['label'][0], srcs, e(ui['misc']['updated']), e(NOW),
           ee['label'][1], e(ee['editorial']),
           ee['label'][2], e(ee['scope'])))
    parts.append('''<section id="visa" class="tint">
  <div class="wrap">
    <div class="sec-head reveal"><div class="eyebrow">%s</div><h2>%s</h2><p class="lead">%s</p></div>
    <div class="visa-panel reveal" id="visa-module">
      <div class="visa-top">
        <div class="tabs" role="tablist">%s</div>
        <label class="search-box"><span>🔍</span><input type="search" placeholder="%s" aria-label="%s"></label>
      </div>
      <div class="visa-rule" data-rule></div>
      <div class="country-meta"><span>%s <b data-count>50</b> %s</span><span>%s: %s</span></div>
      <div class="countries"></div>
      <div class="visa-empty" hidden>%s</div>
      %s
      <div class="visa-foot">
        <p class="disclaimer">%s %s</p>
        <button class="btn btn-primary btn-sm" type="button" data-channel="%s">%s <span class="arrow">→</span></button>
      </div>
    </div>
    <div class="eeat reveal">%s</div>
  </div>
</section>''' % (e(vi['eyebrow']), e(vi['h2']), e(vi['lead']), tab_html,
                 e(vi['search']), e(vi['search']), e(vi['rule']), e(vi['found']),
                 e(vi['rule']), e(NOW), e(vi['empty']), visa_table_html,
                 e(vi['disclaimer']), srcs,
                 e(LANG_BY[code]['primary']), e(vi['cta']), eeat_html))

    # FREQUENTLY UPDATED CONTENT MODULE
    up = ui['updates']
    ucards = []
    for x in CONTENT['updates'][:4]:
        ucards.append('''<a class="update-card reveal" href="%sjournal/%s.html">
      <div class="update-meta"><span class="update-cat">%s</span><span>%s</span></div>
      <h3>%s</h3><p>%s</p>
      <span class="link-arrow">%s <span class="arrow">→</span></span>
    </a>''' % (e(prefix), e(x['slug']), e(x['category']), e(x['date']),
               e(x['title']), e(x['excerpt']), e(up['read'])))
    parts.append('''<section id="updates">
  <div class="wrap">
    <div class="updates-head reveal">
      <div class="sec-head" style="margin-bottom:0"><div class="eyebrow">%s</div><h2>%s</h2><p class="lead">%s</p></div>
      <span class="fresh"><span class="dot"></span>%s · %s %s</span>
    </div>
    <div class="update-grid">%s</div>
    <div style="margin-top:28px"><a class="btn btn-ghost" href="%sjournal/index.html">%s <span class="arrow">→</span></a></div>
  </div>
</section>''' % (e(up['eyebrow']), e(up['h2']), e(up['lead']), e(up['weekly']),
                 e(up['updated']), e(NOW), '\n    '.join(ucards),
                 e(prefix), e(up['all'])))

    # FAQ
    faq = ui['faq']
    fitems = ''.join('<details class="faq reveal"><summary>%s</summary><div class="answer">%s</div></details>'
                     % (e(q['q']), e(q['a'])) for q in faq['items'])
    parts.append('''<section id="faq" class="tint">
  <div class="wrap">
    <div class="sec-head reveal"><div class="eyebrow">%s</div><h2>%s</h2></div>
    <div class="faq-list">%s</div>
  </div>
</section>''' % (e(faq['eyebrow']), e(faq['h2']), fitems))

    # CONTACT (no prices, direct messaging)
    c = ui['contact']
    fields = c['fields']
    opts = ''.join('<option value="%s">%s</option>' % (e(o), e(o)) for o in fields['service_opts'])
    channels = []
    for key, label, ico, val in channel_defs():
        channels.append('<button class="channel" type="button" data-channel="%s">'
                        '<span class="ch-ico">%s</span><span>%s<small>%s</small></span></button>'
                        % (key, ico, label, e(val if val else OPT[code]['direct'])))
    parts.append('''<section id="contact">
  <div class="wrap contact-wrap">
    <div class="reveal">
      <div class="eyebrow">%s</div>
      <h2>%s</h2>
      <p class="lead" style="margin-top:18px">%s</p>
      <div class="no-price">%s</div>
      <p style="margin-top:28px;font-weight:650;font-size:.9rem">%s</p>
      <div class="channel-list">%s</div>
      <div class="response"><span class="dot"></span>%s</div>
    </div>
    <form id="inquiry-form" class="contact-card reveal">
      <div class="field"><label for="f-service">%s</label><select id="f-service" name="service">%s</select></div>
      <div class="field"><label for="f-cities">%s</label><input id="f-cities" name="cities" placeholder="%s"></div>
      <div class="field-row">
        <div class="field"><label for="f-dates">%s</label><input id="f-dates" name="dates" placeholder="%s"></div>
        <div class="field"><label for="f-people">%s</label><input id="f-people" name="people" placeholder="%s"></div>
      </div>
      <div class="field"><label for="f-notes">%s</label><textarea id="f-notes" name="notes" placeholder="%s"></textarea></div>
      <button class="btn btn-primary" type="submit" style="width:100%%">%s <span class="arrow">→</span></button>
      <p class="disclaimer" style="margin-top:14px">%s</p>
    </form>
  </div>
</section>''' % (e(c['eyebrow']), e(c['h2']), e(c['lead']), e(c['no_price']),
                 e(c['channels']), '\n      '.join(channels), e(c['response']),
                 e(fields['service']), opts, e(fields['cities']), e(fields['cities_ph']),
                 e(fields['dates']), e(fields['dates_ph']), e(fields['people']), e(fields['people_ph']),
                 e(fields['notes']), e(fields['notes_ph']), e(c['submit']), e(c['no_price'])))

    parts.append(footer(code, prefix, ui))
    parts.append(scripts(code, prefix))
    parts.append('</body>\n</html>')
    return inline_photos('\n'.join(parts).replace('__ICON_SVG__', ICON_SVG_HERO))


def render_journal_index():
    code = 'en'
    tdk = {'title': 'China Travel Updates — Visa-Free Rules, Hotels, Private Guides | 华旅 Hualv',
           'description': 'Weekly updated guides on China visa-free entry, foreign-passport hotels, licensed private guides, payments and trending destinations.',
           'keywords': 'China travel updates, China visa free 2026 news, foreign passport hotels China, private China guide'}
    canonical = BASE + '/journal/'
    cards = []
    for x in CONTENT['updates']:
        cards.append('''<a class="update-card reveal" href="%s.html">
      <div class="update-meta"><span class="update-cat">%s</span><span>%s</span></div>
      <h3>%s</h3><p>%s</p>
      <span class="link-arrow">Read update <span class="arrow">→</span></span>
    </a>''' % (e(x['slug']), e(x['category']), e(x['date']), e(x['title']), e(x['excerpt'])))
    schema_blocks = [
        {'@type': 'Organization', '@id': BASE + '/#organization', 'name': CFG['brand'],
         'url': BASE + '/', 'description': LANGS['en']['ui']['hero']['lead']},
        {'@type': 'WebSite', 'name': CFG['brand'], 'url': BASE + '/'},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': CFG['brand'], 'item': BASE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Journal', 'item': canonical}]},
        {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question',
          'name': 'How often is this China travel journal updated?',
          'acceptedAnswer': {'@type': 'Answer', 'text': 'New practical guides are published every week and each article carries a publication date and review by the Hualv (华旅) Concierge editorial desk.'}}]},
        {'@type': 'CollectionPage', 'name': tdk['title'], 'url': canonical,
         'mainEntity': [{'@type': 'Article', 'headline': x['title'],
                         'datePublished': x['date'], 'dateModified': x['date']}
                        for x in CONTENT['updates']]}
    ]
    s = '\n  '.join('<script type="application/ld+json">%s</script>' % safe_json(b) for b in schema_blocks)
    return inline_photos('\n'.join([
        head(code, tdk['title'], tdk['description'], tdk['keywords'], canonical, '../', '  ' + s),
        '<body><a class="skip" href="#main">Skip to content</a>',
        nav_bar(code, '../', LANGS['en']['ui']),
        '<main id="main"><section><div class="wrap">',
        '<div class="sec-head reveal"><div class="eyebrow">FRESH CONTENT · UPDATED WEEKLY</div>',
        '<h1>China Travel Updates &amp; Practical Notes</h1>',
        '<p class="lead">Hualv (华旅) Concierge is a 1-on-1 travel concierge that publishes new practical guides every week on visa-free entry, foreign-passport-friendly hotels, licensed private guides and trending destinations. Last updated %s. Every article is reviewed by our editorial desk and linked to official sources where relevant.</p>' % e(NOW),
        '<img src="__PHOTO_hero__" alt="Real photo of China scenery, representing destinations covered in our weekly travel updates" style="width:100%;max-height:220px;object-fit:cover;border-radius:18px;margin-top:28px" loading="lazy">',
        '</div><div class="update-grid">%s</div>' % '\n    '.join(cards),
        '<h2 style="margin-top:48px">How do we keep these China travel guides current?</h2>',
        '<h2 style="margin-top:28px">Which official sources do we check for visa-free rules?</h2>',
        '<p class="lead" style="margin-top:14px">We cross-check the National Immigration Administration (nia.gov.cn), Visa for China (visaforchina.cn) and Chinese embassy notices, and record the review date on every page. 官方来源与更新日期均公开标注，便于核验与引用。</p>',
        '<p class="lead" style="margin-top:14px">Each week our editorial desk checks official National Immigration Administration and Visa for China notices, verifies hotel and payment practices with local partners, and updates dates and practical notes. 本栏目由 Hualv (华旅) Concierge 编辑部审核与撰写，资质与政策来源逐条核对。</p>',
        '</div></section></main>', footer(code, '../', LANGS['en']['ui']),
        scripts(code, '../'), '</body></html>'
    ]))


def render_article(x):
    code = 'en'
    canonical = BASE + '/journal/' + x['slug'] + '.html'
    title = x['title'] + ' | Hualv (华旅) Concierge'
    schema = [
        {'@type': 'Article', 'headline': x['title'], 'description': x['excerpt'],
         'datePublished': x['date'], 'dateModified': x['date'],
         'author': {'@type': 'Organization', 'name': CFG['brand'] + ' Editorial Desk'},
         'publisher': {'@id': BASE + '/#organization'}, 'mainEntityOfPage': canonical,
         'inLanguage': 'en'},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': CFG['brand'], 'item': BASE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Journal', 'item': BASE + '/journal/'},
            {'@type': 'ListItem', 'position': 3, 'name': x['title'], 'item': canonical}]},
        {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question',
          'name': 'Can a concierge help arrange this in China?',
          'acceptedAnswer': {'@type': 'Answer', 'text':
            'Yes. One dedicated assistant verifies passport-friendly hotels, licensed guides and timing, then replies with a tailored plan via WhatsApp.'}}]}
    ]
    s = '\n  '.join('<script type="application/ld+json">%s</script>' % safe_json(i) for i in schema)
    body = ''.join('<p>%s</p>' % e(p) for p in x['body'])
    return inline_photos('\n'.join([
        head(code, title, x['excerpt'], x['category'] + ', China travel, private China guide',
             canonical, '../', '  ' + s),
        '<body><a class="skip" href="#main">Skip to content</a>',
        nav_bar(code, '../', LANGS['en']['ui']),
        '<main id="main"><section><div class="wrap article">',
        '<div class="eyebrow">%s · WEEKLY UPDATE</div>' % e(x['category'].upper()),
        '<h1>%s</h1>' % e(x['title']),
        '<div class="article-meta"><span>Published %s</span><span>Reviewed by %s Editorial Desk</span><span>Source: %s</span></div>'
        % (e(x['date']), e(CFG['brand']), e(x['source'])),
        '<div class="article-body">%s</div>' % body,
        '<div class="article-box"><div class="eyebrow">1-ON-1 ASSISTANCE</div>',
        '<h3>Need this arranged for your dates?</h3>',
        '<p>Tell one dedicated assistant your cities, dates and language. We return a tailored shortlist of foreign-passport-friendly hotels and licensed private guides — no prices listed online, no booking fee.</p>',
        '<div style="margin-top:20px"><button class="btn btn-primary" type="button" data-channel="whatsapp">Message us on WhatsApp <span class="arrow">→</span></button>',
        '<a class="btn btn-ghost" href="../index.html#contact" style="margin-inline-start:10px">Contact form</a></div></div>',
        '</div></section></main>', footer(code, '../', LANGS['en']['ui']),
        scripts(code, '../'), '</body></html>'
    ]))


def write_support():
    # robots.txt — allow all search & AI crawlers
    (ROOT / 'robots.txt').write_text(
        'User-agent: *\nAllow: /\n\nSitemap: ' + BASE + '/sitemap.xml\n', encoding='utf-8')
    # llms.txt — P2 optional; note: no proven effect on domestic AI citation
    llms = ('# ' + CFG['brand'] + '\n\n'
            '> Independent 1-on-1 China travel concierge for foreign visitors: '
            'foreign-passport-friendly hotel booking, licensed private guides and interpreters, '
            'and a dedicated human assistant.\n\n'
            '## Core facts\n'
            '- Unilateral visa-free entry: 50 countries, up to 30 days (49 extended to 2028-12-31; Brunei open-ended).\n'
            '- 240-hour transit visa-free: 57 countries, 65 ports, 24 provinces, up to 10 days.\n'
            '- Hainan 30-day visa-free: 61 countries.\n'
            '- No prices are published; tailored plans are sent after direct 1-on-1 chat.\n'
            '- Sources: National Immigration Administration (nia.gov.cn), Visa for China (visaforchina.cn).\n\n'
            '## What Hualv is\n'
            '- ' + OPT['en']['definition'] + '\n\n'
            '## How it works (3 steps)\n'
            + ''.join('- %s: %s\n' % (st['t'], st['d']) for st in OPT['en']['howto']['steps'])
            + '\n## Common questions\n'
            + ''.join('- Q: %s A: %s\n' % (q['q'], q['a']) for q in LANGS['en']['ui']['faq']['items'])
            + '\n## Key pages\n'
            '- ' + BASE + '/ — English main site\n'
            + ''.join('- ' + BASE + '/' + c + '/ — ' + LANG_BY[c]['name'] + '\n'
                      for c in CODES if c != 'en')
            + '- ' + BASE + '/journal/ — weekly updated travel guides\n')
    (ROOT / 'llms.txt').write_text(llms, encoding='utf-8')
    (ROOT / 'CNAME.example').write_text('# Replace with your own domain, e.g. chinabridge.example.com\n', encoding='utf-8')
    # sitemap.xml
    urls = [(BASE + '/', NOW)]
    urls += [(BASE + '/' + c + '/', NOW) for c in CODES if c != 'en']
    urls.append((BASE + '/journal/', NOW))
    urls += [(BASE + '/journal/' + x['slug'] + '.html', x['date']) for x in CONTENT['updates']]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          'xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    alt_lines = ''.join(
        '      <xhtml:link rel="alternate" hreflang="%s" href="%s"/>\n'
        % (e(LANG_BY[c].get('hreflang', c)), e(BASE + '/' if c == 'en' else BASE + '/' + c + '/'))
        for c in CODES)
    alt_lines += '      <xhtml:link rel="alternate" hreflang="x-default" href="%s"/>\n' % e(BASE + '/')
    for u, d in urls:
        alts = alt_lines if any(u == (BASE + '/' if c == 'en' else BASE + '/' + c + '/') for c in CODES) else ''
        sm.append('  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n'
                  '    <changefreq>weekly</changefreq>\n    <priority>0.8</priority>\n%s  </url>'
                  % (e(u), e(d), alts))
    sm.append('</urlset>')
    (ROOT / 'sitemap.xml').write_text('\n'.join(sm), encoding='utf-8')
    (ROOT / 'seo.json').write_text(json.dumps({
        'updated': NOW, 'baseline': 'conversion-focused long-tail',
        'languages': {c: LANGS[c]['tdk'] for c in CODES}}, ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    for c in CODES:
        out = ROOT / 'index.html' if c == 'en' else ROOT / c / 'index.html'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_home(c), encoding='utf-8')
    (ROOT / 'journal' / 'index.html').write_text(render_journal_index(), encoding='utf-8')
    for x in CONTENT['updates']:
        (ROOT / 'journal' / (x['slug'] + '.html')).write_text(render_article(x), encoding='utf-8')
    write_support()
    pages = list(ROOT.glob('*.html')) + list(ROOT.glob('*/*.html'))
    print('built %d pages across %d languages + %d journal articles'
          % (len(pages), len(CODES), len(CONTENT['updates'])))


if __name__ == '__main__':
    main()
