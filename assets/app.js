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

  /* ---------- Language switcher ---------- */
  var langWrap = document.querySelector('.lang-wrap');
  if (langWrap) {
    var menu = langWrap.querySelector('.lang-menu');
    if (menu && window.LANG_MENU_HTML) menu.innerHTML = window.LANG_MENU_HTML;
    var btn = langWrap.querySelector('.lang-btn');
    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = langWrap.classList.toggle('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    document.addEventListener('click', function (e) {
      if (!langWrap.contains(e.target)) {
        langWrap.classList.remove('open');
        btn.setAttribute('aria-expanded', 'false');
      }
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        langWrap.classList.remove('open');
        btn.setAttribute('aria-expanded', 'false');
      }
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
      if (q) items = items.filter(function (c) { return c.toLowerCase().indexOf(q) !== -1; });
      list.innerHTML = '';
      items.forEach(function (c) {
        var d = document.createElement('div');
        d.className = 'country';
        var dot = document.createElement('span');
        dot.className = 'dot';
        d.appendChild(dot);
        d.appendChild(document.createTextNode(c));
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
