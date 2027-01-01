(() => {
  'use strict';
  const root = 'https://sudanz.site/';
  const publicCommentsSite = 'sudanz-site';
  const reactions = [['a', '👍', 'إعجاب'], ['b', '❤️', 'أحببته'], ['c', '👏', 'تصفيق']];
  const node = (tag, name, text) => {
    const element = document.createElement(tag);
    if (name) element.className = name;
    if (text) element.textContent = text;
    return element;
  };
  const urlForTopic = (value) => {
    if (typeof value !== 'string' || !value.trim() || value.length > 400) return null;
    try {
      const url = new URL(value, root);
      if (url.origin !== new URL(root).origin || url.username || url.password || url.pathname === '/support.html') return null;
      return `${url.origin}${url.pathname === '/index.html' ? '/' : url.pathname}${url.hash}`;
    } catch { return null; }
  };
  const reportLink = (topic) => {
    const link = node('a', 'sx-report', 'بلّغ عن الموضوع');
    link.href = `/support.html?${new URLSearchParams({topic})}`;
    return link;
  };
  const addVotes = (where, topic, key, lazy = false) => {
    const widgetId = `rcdc-sudanz-${key}`;
    // Reaction Count's form URL includes the widget ID as the fragment. Keep the ID stable across edits.
    const target = new URL(topic);
    target.hash = widgetId;
    const parameter = `url=${encodeURIComponent(target.href)}`;
    const form = node('form', 'sx-votes');
    form.id = widgetId;
    form.method = 'post';
    form.action = `https://api.reactioncount.com/api/reaction?${parameter}`;
    form.setAttribute('aria-label', 'التفاعل مع الموضوع');
    for (const [suffix, emoji, label] of reactions) {
      const btn = node('button', 'sx-vote');
      btn.type = 'submit';
      btn.name = 'reaction';
      btn.value = `${widgetId}-${suffix}`;
      const glyph = node('span', 'sx-emoji', emoji);
      glyph.setAttribute('aria-hidden', 'true');
      const count = node('span', 'rcdc-count');
      count.id = `${btn.value}-count`;
      count.setAttribute('aria-hidden', 'true');
      btn.append(glyph, node('span', '', label), count);
      form.append(btn);
    }
    const loadCounts = () => {
      if (form.dataset.countsLoaded) return;
      form.dataset.countsLoaded = '1';
      const style = document.createElement('link');
      style.rel = 'stylesheet';
      style.href = `https://api.reactioncount.com/api/counts.css?${parameter}`;
      style.referrerPolicy = 'no-referrer';
      // A missing count is not a confirmed zero.
      style.addEventListener('error', () => form.setAttribute('data-counts-unavailable', ''));
      document.head.append(style);
    };
    where.append(form);
    if (lazy) return loadCounts;
    loadCounts();
    return null;
  };
  const topicIds = /^[a-z0-9][a-z0-9_-]{0,95}$/;
  const countLoaders = new WeakMap();
  const countsObserver = typeof IntersectionObserver === 'function'
    ? new IntersectionObserver((entries, observer) => {
        for (const entry of entries) {
          if (!entry.isIntersecting) continue;
          const load = countLoaders.get(entry.target);
          if (load) {
            load();
            countLoaders.delete(entry.target);
          }
          observer.unobserve(entry.target);
        }
      }, {rootMargin: '200px 0px'})
    : null;
  document.querySelectorAll('#news article[id], #news article[data-topic-id]').forEach((card) => {
    const key = card.dataset.topicId || card.id;
    if (!topicIds.test(key) || !card.id) return;
    const topic = `${root}#${encodeURIComponent(card.id)}`;
    const actions = node('div', 'sx-card-actions');
    const load = addVotes(actions, topic, `news-${key}`, Boolean(countsObserver));
    actions.append(reportLink(topic));
    card.append(actions);
    if (countsObserver && load) {
      countLoaders.set(card, load);
      countsObserver.observe(card);
    }
  });
  document.querySelectorAll('[data-sx-article]').forEach((section) => {
    const key = section.dataset.sxArticle;
    const topic = urlForTopic(document.querySelector('link[rel="canonical"]')?.href || new URL(location.pathname, root).href);
    if (!topicIds.test(key) || !topic) return;
    const actions = node('div', 'sx-card-actions');
    addVotes(actions, topic, `article-${key}`);
    actions.append(reportLink(topic));
    section.querySelector('[data-sx-actions]')?.append(actions);
    const start = section.querySelector('[data-sx-comments]');
    const thread = section.querySelector('#graphcomment');
    if (!start || !thread || !/^[a-z0-9][a-z0-9_-]{0,60}$/i.test(publicCommentsSite) || publicCommentsSite.startsWith('__')) return;
    start.hidden = false;
    start.addEventListener('click', () => {
      start.disabled = true;
      thread.hidden = false;
      const feedback = section.querySelector('[data-sx-comment-status]');
      if (feedback) feedback.textContent = 'جارٍ تحميل التعليقات…';
      const gc = document.createElement('script');
      let wait;
      const fail = () => {
        clearTimeout(wait);
        if (feedback) feedback.textContent = 'تعذّر تحميل التعليقات الآن. حاول مرة أخرى.';
        thread.replaceChildren();
        thread.hidden = true;
        start.disabled = false;
        gc.remove();
      };
      window.__semio__onGcLoaded = () => {
        clearTimeout(wait);
        start.hidden = true;
        if (feedback) feedback.textContent = '';
        if (typeof window.__semio__gcSetLang === 'function') window.__semio__gcSetLang('ar');
      };
      gc.src = 'https://integration.graphcomment.com/gc_graphlogin.js';
      gc.async = true;
      gc.onload = () => {
        if (typeof window.__semio__gc_graphlogin !== 'function') return fail();
        try {
          window.__semio__gc_graphlogin({graphcommentId: publicCommentsSite, behaviour: {uid: key, url: topic}, statistics: {pageTitle: document.querySelector('h1')?.textContent || ''}});
        } catch { fail(); }
      };
      gc.onerror = fail;
      wait = setTimeout(fail, 20000);
      document.head.append(gc);
    });
  });
  const form = document.getElementById('sx-support-form');
  if (!form) return;
  const choice = form.elements.namedItem('type');
  const topic = form.elements.namedItem('article_url');
  const notice = document.getElementById('sx-status');
  const btn = form.querySelector('button[type="submit"]');
  const source = urlForTopic(new URLSearchParams(location.search).get('topic'));
  const setTopicRequired = () => {
    topic.required = choice.value === 'بلاغ أو تصحيح';
    document.getElementById('sx-source-required').textContent = topic.required ? 'مطلوب للبلاغ' : 'اختياري';
  };
  if (source) {
    topic.value = source;
    choice.value = 'بلاغ أو تصحيح';
  }
  setTopicRequired();
  choice.addEventListener('change', setTopicRequired);
  const show = (text, type) => {
    notice.textContent = text;
    notice.toggleAttribute('data-error', type === 'error');
    notice.toggleAttribute('data-ok', type === 'ok');
  };
  let lastSubmitAt = 0;
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (btn.disabled) return;
    if (Date.now() - lastSubmitAt < 30000) { show('أرسلت رسالة قبل قليل. انتظر قليلًا قبل إرسال أخرى.', 'error'); return; }
    const selectedTopic = urlForTopic(topic.value);
    if (topic.value.trim() && !selectedTopic) {
      show('أدخل رابطًا صالحًا لموضوع على سودانز.', 'error');
      topic.focus();
      return;
    }
    const data = new FormData(form);
    if (selectedTopic) data.set('article_url', selectedTopic);
    else data.delete('article_url');
    if (!data.get('email')) data.delete('email');
    if (!data.get('name')) data.delete('name');
    const captcha = form.querySelector('.h-captcha');
    if (captcha && !data.get('h-captcha-response')) {
      show('أكمل التحقق من أنك لست روبوتًا قبل الإرسال.', 'error');
      return;
    }
    btn.disabled = true;
    show('جارٍ إرسال الرسالة…', 'pending');
    try {
      const result = await fetch(form.action, {method: 'POST', headers: {Accept: 'application/json'}, body: data, credentials: 'omit', referrerPolicy: 'strict-origin-when-cross-origin', signal: AbortSignal.timeout(20000)});
      const response = await result.json();
      if (!result.ok || response.success !== true) throw Error('not accepted');
      show('تم إرسال رسالتك. شكرًا لتواصلك مع سودانز.', 'ok');
      form.reset();
      lastSubmitAt = Date.now();
      if (source) {
        topic.value = source;
        choice.value = 'بلاغ أو تصحيح';
      }
      setTopicRequired();
    } catch {
      show('لم نتمكن من تأكيد إرسال الرسالة. يمكنك المحاولة مرة أخرى بعد قليل.', 'error');
    } finally {
      btn.disabled = false;
      if (captcha && typeof window.hcaptcha?.reset === 'function') window.hcaptcha.reset();
    }
  });
})();
