/* China Bridge Concierge — interaction layer
   Principles: feedback at the point of action, one selection drives multiple
   linked changes, unified easing, no backend required. */
(function () {
  'use strict';
  var CFG = window.SITE_CONFIG || {};
  var UI = window.UI_TEXT || {};
  var VISA = window.VISA_DATA || {};

  /* ---------- Ripple feedback on every .btn ---------- */
  document.addEventListener('pointerdown', function (e) {
    var btn = e.target.closest('.btn');
    if (!btn) return;
    var r = btn.getBoundingClientRect();
    var s = Math.max(r.width, r.height);
    var span = document.createElement('span');
    span.className = 'ripple';
    span.style.width = span.style.height = s + 'px';
    span.style.left = (e.clientX - r.left - s / 2) + 'px';
    span.style.top = (e.clientY - r.top - s / 2) + 'px';
    btn.appendChild(span);
    setTimeout(function () { span.remove(); }, 620);
  });

  /* ---------- Language menu (client-side to keep first 300 chars clean for GEO) ---------- */
  var langMenu = document.querySelector('.lang-menu');
  if (langMenu && window.LANG_MENU_HTML) langMenu.innerHTML = window.LANG_MENU_HTML;

  /* ---------- Lightweight conversion analytics hook ---------- */
  function track(name, payload) {
    try {
      window.dataLayer = window.dataLayer || [];
      window.dataLayer.push(Object.assign({ event: name }, payload || {}));
      if (typeof window.gtag === 'function') window.gtag('event', name, payload || {});
      if (window.hualvTrack) window.hualvTrack(name, payload || {});
    } catch (err) {}
  }
  window.hualvTrackEvent = track;

  /* ---------- Language switcher (native <details>, progressive enhancement) ---------- */
  var langWrap = document.querySelector('.lang-wrap');
  if (langWrap && langWrap.tagName === 'DETAILS') {
    document.addEventListener('click', function (e) {
      if (langWrap.open && !langWrap.contains(e.target)) langWrap.open = false;
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && langWrap.open) langWrap.open = false;
    });
    langWrap.querySelectorAll('.lang-opt').forEach(function (a) {
      a.addEventListener('click', function () { langWrap.open = false; });
    });
  }

  /* ---------- Mobile menu ---------- */
  var nav = document.querySelector('.nav');
  var mToggle = document.querySelector('.mobile-toggle');
  if (mToggle && nav) {
    mToggle.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      mToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  /* ---------- Reveal on scroll ---------- */
  var reveals = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && reveals.length) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en, i) {
        if (en.isIntersecting) {
          setTimeout(function () { en.target.classList.add('in'); }, Math.min(i, 4) * 60);
          io.unobserve(en.target);
        }
      });
    }, { threshold: 0.08, rootMargin: '0px 0px -30px 0px' });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add('in'); });
  }

  /* ---------- Visa-free interactive module ---------- */
  var visaRoot = document.getElementById('visa-module');
  if (visaRoot && VISA && VISA.unilateral_30d) {
    var activeTab = 'unilateral_30d';
    var query = '';
    var tabs = visaRoot.querySelectorAll('.tab');
    var input = visaRoot.querySelector('.search-box input');
    var list = visaRoot.querySelector('.countries');
    var count = visaRoot.querySelector('[data-count]');
    var rule = visaRoot.querySelector('[data-rule]');
    var empty = visaRoot.querySelector('.visa-empty');

    function render() {
      var data = VISA[activeTab];
      var q = query.trim().toLowerCase();
      var items = (data.countries || []).concat(data.extra || []);
      var cmap = window.COUNTRY_MAP || {};
      if (q) items = items.filter(function (c) {
        return c.toLowerCase().indexOf(q) !== -1 || (cmap[c] || '').indexOf(q) !== -1;
      });
      list.innerHTML = '';
      items.forEach(function (c) {
        var d = document.createElement('div');
        d.className = 'country';
        var dot = document.createElement('span');
        dot.className = 'dot';
        d.appendChild(dot);
        d.appendChild(document.createTextNode(cmap[c] || c));
        list.appendChild(d);
      });
      count.textContent = String(items.length);
      rule.innerHTML = '<b>' + (data.days + (UI.days || '-day')) + '</b> · ' + data.rule;
      empty.hidden = items.length > 0;
    }
    tabs.forEach(function (t) {
      t.addEventListener('click', function () {
        tabs.forEach(function (x) { x.classList.remove('active'); x.setAttribute('aria-selected', 'false'); });
        t.classList.add('active');
        t.setAttribute('aria-selected', 'true');
        activeTab = t.getAttribute('data-tab');
        render();
      });
    });
    if (input) input.addEventListener('input', function (e) { query = e.target.value; render(); });
    render();
  }

  /* ---------- Zero-backend consultation composer ---------- */
  var form = document.getElementById('inquiry-form');
  if (form) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var v = function (name) {
        var el = form.querySelector('[name="' + name + '"]');
        return el ? el.value.trim() : '';
      };
      var parts = [
        (UI.msgHead || 'Hello, I would like to plan a trip to China:'),
        (UI.msgService || 'Service') + ': ' + (v('service') || '-'),
        (UI.msgCities || 'Cities') + ': ' + (v('cities') || '-'),
        (UI.msgDates || 'Dates') + ': ' + (v('dates') || '-'),
        (UI.msgPeople || 'Travelers') + ': ' + (v('people') || '-'),
        (UI.msgNotes || 'Notes') + ': ' + (v('notes') || '-')
      ];
      var message = parts.join('\n');
      track('inquiry_submit', { service: v('service'), cities: v('cities'), channel: CFG.primary || 'whatsapp' });
      var channel = CFG.primary || 'whatsapp';
      var ch = CFG.channels || {};
      var encoded = encodeURIComponent(message);
      var url = '';
      var needsCopy = false;

      if (channel === 'whatsapp') {
        url = 'https://wa.me/' + (ch.whatsapp || '') + '?text=' + encoded;
      } else if (channel === 'telegram') {
        url = 'https://t.me/' + (ch.telegram || '') + '?text=' + encoded;
      } else if (channel === 'line') {
        url = 'https://line.me/R/ti/p/' + (ch.line || ''); needsCopy = true;
      } else if (channel === 'kakao') {
        url = ch.kakao || '#'; needsCopy = true;
      } else if (channel === 'zalo') {
        url = ch.zalo || '#'; needsCopy = true;
      } else if (channel === 'wechat') {
        url = ''; needsCopy = true;
      } else {
        url = 'mailto:' + (CFG.email || '') + '?subject=' + encodeURIComponent('China trip inquiry') + '&body=' + encoded;
      }

      if (needsCopy && navigator.clipboard) {
        navigator.clipboard.writeText(message).catch(function () {});
        toast(UI.copied || 'Message copied — paste it into the chat.');
      }
      if (url) {
        window.open(url, '_blank', 'noopener');
      } else if (channel === 'wechat') {
        toast((UI.wechatId || 'WeChat') + ': ' + (ch.wechat || '') + ' — ' + (UI.copied || 'Message copied.'));
      }
    });

    /* Direct channel buttons */
    document.querySelectorAll('[data-channel]').forEach(function (el) {
      el.addEventListener('click', function () {
        var key = el.getAttribute('data-channel');
        track('contact_channel_click', { channel: key, location: el.closest('section') ? el.closest('section').id : 'nav' });
        var ch = CFG.channels || {};
        var url = '';
        if (key === 'whatsapp') url = 'https://wa.me/' + (ch.whatsapp || '');
        else if (key === 'telegram') url = 'https://t.me/' + (ch.telegram || '');
        else if (key === 'line') url = 'https://line.me/R/ti/p/' + (ch.line || '');
        else if (key === 'kakao') url = ch.kakao || '#';
        else if (key === 'zalo') url = ch.zalo || '#';
        else if (key === 'email') url = 'mailto:' + (CFG.email || '');
        else if (key === 'wechat') {
          if (navigator.clipboard) navigator.clipboard.writeText(ch.wechat || '').catch(function () {});
          toast((UI.wechatId || 'WeChat ID') + ': ' + (ch.wechat || ''));
          return;
        }
        if (url && url !== '#') window.open(url, '_blank', 'noopener');
      });
    });
  }

  function toast(msg) {
    var t = document.getElementById('toast');
    if (!t) {
      t = document.createElement('div');
      t.id = 'toast';
      t.style.cssText = 'position:fixed;bottom:24px;left:50%;transform:translateX(-50%);background:#1d1d1f;color:#fff;padding:12px 20px;border-radius:999px;font-size:.85rem;z-index:99;box-shadow:0 12px 32px rgba(0,0,0,.2);max-width:90vw;text-align:center';
      document.body.appendChild(t);
    }
    t.textContent = msg;
    t.style.opacity = '1';
    clearTimeout(t._timer);
    t._timer = setTimeout(function () { t.style.opacity = '0'; t.style.transition = 'opacity .4s'; }, 3800);
  }
})();

/* ---- Highlights carousel (photos reused from inlined card images) ---- */
(function () {
  var root = document.getElementById('heroCarousel');
  if (!root) return;
  var ids = (root.getAttribute('data-ids') || '').split(',').filter(Boolean);
  var slides = [];
  ids.forEach(function (id) {
    var art = document.querySelector('article[data-sight="' + id + '"]');
    if (!art) return;
    var img = art.querySelector('img');
    if (!img || !img.getAttribute('src')) return;
    var h3 = art.querySelector('h3'), city = art.querySelector('.place-city');
    slides.push({ src: img.getAttribute('src'), cap: h3 ? h3.textContent : '',
                  city: city ? city.textContent : '', alt: img.alt });
  });
  if (!slides.length) {
    var sec = root.closest('section');
    if (sec) sec.style.display = 'none';
    return;
  }
  var track = root.querySelector('.car-track');
  slides.forEach(function (s, i) {
    var d = document.createElement('div');
    d.className = 'car-slide' + (i === 0 ? ' active' : '');
    var im = new Image();
    im.src = s.src; im.alt = s.alt;
    if (i > 0) im.loading = 'lazy';
    d.appendChild(im);
    d.classList.add('car-clickable');
    d.title = s.city + ' · ' + s.cap;
    d.setAttribute('role', 'button');
    d.setAttribute('tabindex', '0');
    d.addEventListener('click', function () {
      var target = document.querySelector('article[data-sight="' + ids[i] + '"]');
      if (target) { target.scrollIntoView({ behavior: 'smooth', block: 'center' }); target.classList.add('flash'); setTimeout(function () { target.classList.remove('flash'); }, 1200); }
      track('carousel_slide_open', { sight: ids[i] });
    });
    d.addEventListener('keydown', function (ev) {
      if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); d.click(); }
    });
    var cap = document.createElement('div');
    cap.className = 'car-cap';
    var c1 = document.createElement('span'); c1.className = 'car-city'; c1.textContent = s.city;
    var c2 = document.createElement('strong'); c2.textContent = s.cap;
    cap.appendChild(c1); cap.appendChild(c2);
    d.appendChild(cap);
    track.appendChild(d);
  });
  var dots = root.querySelector('.car-dots');
  slides.forEach(function (_, i) {
    var b = document.createElement('button');
    b.type = 'button';
    b.setAttribute('aria-label', 'Slide ' + (i + 1));
    b.addEventListener('click', function () { go(i); reset(); });
    dots.appendChild(b);
  });
  var cur = 0, timer = null;
  function go(n) {
    cur = (n + slides.length) % slides.length;
    var sl = track.querySelectorAll('.car-slide');
    for (var i = 0; i < sl.length; i++) sl[i].classList.toggle('active', i === cur);
    var db = dots.querySelectorAll('button');
    for (var j = 0; j < db.length; j++) db[j].classList.toggle('on', j === cur);
  }
  function reset() {
    if (timer) clearInterval(timer);
    if (document.hidden) return;
    timer = setInterval(function () { go(cur + 1); }, 4600);
  }
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) { if (timer) clearInterval(timer); }
    else reset();
  });
  document.addEventListener('keydown', function (e) {
    if (!root.contains(document.activeElement) && !root.matches(':hover')) return;
    if (e.key === 'ArrowLeft') { go(cur - 1); reset(); }
    else if (e.key === 'ArrowRight') { go(cur + 1); reset(); }
  });
  root.querySelector('.prev').addEventListener('click', function () { go(cur - 1); reset(); });
  root.querySelector('.next').addEventListener('click', function () { go(cur + 1); reset(); });
  root.addEventListener('mouseenter', function () { if (timer) clearInterval(timer); });
  root.addEventListener('mouseleave', reset);
  var x0 = null;
  root.addEventListener('touchstart', function (e) { x0 = e.touches[0].clientX; }, { passive: true });
  root.addEventListener('touchend', function (e) {
    if (x0 === null) return;
    var dx = e.changedTouches[0].clientX - x0;
    if (Math.abs(dx) > 40) { go(cur + (dx < 0 ? 1 : -1)); reset(); }
    x0 = null;
  }, { passive: true });
  go(0); reset();
})();
