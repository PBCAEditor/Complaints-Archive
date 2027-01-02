/* Counts a few things readers do, through GoatCounter, which is already on every page.
   No cookies, no storage, nothing about the reader, and nothing typed into the page.
   The event names are explained in build/README.md section 18. */
(function () {
  'use strict';

  function nameOf(pathname) {
    var parts = pathname.split('/').filter(Boolean);
    var last = parts.pop() || 'home';
    if (last === 'index.html') last = parts.pop() || 'home';
    return last.replace(/\.html$/, '');
  }

  var page = nameOf(location.pathname);

  function heading() {
    var h = document.querySelector('h1');
    return h ? h.textContent.trim() : document.title;
  }

  function count(path, title) {
    try {
      if (window.goatcounter && window.goatcounter.count) {
        window.goatcounter.count({ path: path, title: title, event: true });
        return true;
      }
    } catch (e) {}
    return false;
  }

  /* Reading: halfway and near the end of an article, once each, and only after the page has
     been on screen for 15 seconds. The method and sources at the end are not counted as text. */
  var article = document.querySelector('article.post');
  if (article) {
    var seconds = 0, marks = [50, 90], clock;
    var reached = function () {
      var box = article.getBoundingClientRect();
      var end = article.querySelector('.read-next.end, .appendix, .notes, .further');
      var height = end ? end.getBoundingClientRect().top - box.top : box.height;
      return height > 0 ? (window.innerHeight - box.top) / height * 100 : 0;
    };
    var look = function () {
      if (seconds < 15 || document.visibilityState !== 'visible') return;
      var now = reached();
      marks = marks.filter(function (m) {
        return !(now >= m && count('article-scroll-' + m + '/' + page, heading()));
      });
      if (!marks.length) {
        clearInterval(clock);
        removeEventListener('scroll', look);
      }
    };
    clock = setInterval(function () {
      if (document.visibilityState === 'visible') { seconds += 1; look(); }
    }, 1000);
    addEventListener('scroll', look, { passive: true });
  }

  /* Presses on links and share buttons. */
  function routeOf(host) {
    if (/facebook/.test(host)) return 'facebook';
    if (/wa\.me|whatsapp/.test(host)) return 'whatsapp';
    if (/linkedin/.test(host)) return 'linkedin';
    if (/(^|\.)(x|twitter)\.com$/.test(host)) return 'x';
    return host;
  }

  function press(e) {
    if (e.type === 'auxclick' && e.button !== 1) return;
    var el = e.target.closest && e.target.closest('a[href], button.copy-link');
    /* links with their own GoatCounter label are already counted */
    if (!el || el.hasAttribute('data-goatcounter-click')) return;

    if (el.closest('.share')) {
      var route = el.classList.contains('copy-link') ? 'copy' : routeOf(el.hostname);
      count('share-click/' + route + '/' + page, heading());
      return;
    }
    if (!el.href || !/^https?:$/.test(el.protocol) || !el.closest('article, main, .rail, .read-next')) return;

    var internal = el.hostname === location.hostname || /(^|\.)peabodytrust\.co\.uk$/.test(el.hostname);
    var to = el.pathname;

    if (!internal) {
      var site = el.hostname.replace(/^www\./, '');
      if (site !== 'buttondown.com') count('source-link-click/' + page + '/' + site, heading());
    } else if (/\.(docx|xlsx|csv|zip|pdf|txt)$/i.test(to)) {
      count('download-research/' + to.split('/').pop(), heading());
    } else if (/^\/evidence\//.test(to) && !/^\/evidence\//.test(location.pathname)) {
      count('download-research/evidence' + (el.hash ? '/' + el.hash.slice(1) : ''), heading());
    } else if (/^\/data\//.test(to) && !/^\/data\//.test(location.pathname)) {
      count('download-research/data-page/' + nameOf(to), heading());
    } else if (el.closest('.read-next, .rail .next, .related') && /^\/(posts|roundup)\//.test(to)) {
      var part = el.closest('.read-next.part');
      var where = el.closest('.rail') ? 'side' : part
        ? 'middle-' + (Array.prototype.indexOf.call(document.querySelectorAll('.read-next.part'), part) + 1)
        : 'end';
      count('related-article-click/' + where + '/' + page + '/' + nameOf(to), el.textContent.trim());
    }
  }

  document.addEventListener('click', press, true);
  document.addEventListener('auxclick', press, true);
})();
