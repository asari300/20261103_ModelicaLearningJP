(() => {
  const slides = [...document.querySelectorAll('.slide')];
  const status = document.querySelector('#position');
  const notice = document.querySelector('#notice');
  const toc = document.querySelector('#toc');
  const tocButton = document.querySelector('#toc-button');
  function show() {
    let i = Number(location.hash.match(/^#slide-(\d+)$/)?.[1] || 1) - 1;
    i = Math.max(0, Math.min(slides.length - 1, i));
    slides.forEach((slide, n) => { slide.hidden = n !== i; });
    status.textContent = `${i + 1} / ${slides.length}`;
    toc.querySelectorAll('a[href^="#slide-"]').forEach(a => {
      if (a.getAttribute('href') === `#slide-${i + 1}`) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });
    toc.querySelectorAll('a:not([href^="#"])').forEach(a => {
      if (new URL(a.href).pathname === location.pathname) a.setAttribute('aria-current', 'location');
    });
    document.querySelector('#previous').disabled = i === 0;
    document.querySelector('#next').disabled = i === slides.length - 1;
  }
  function move(offset) {
    const i = slides.findIndex(s => !s.hidden);
    location.hash = `slide-${Math.max(1, Math.min(slides.length, i + 1 + offset))}`;
  }
  addEventListener('hashchange', show);
  document.querySelector('#previous').onclick = () => move(-1);
  document.querySelector('#next').onclick = () => move(1);
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && !toc.hidden) { toc.hidden = true; tocButton.setAttribute('aria-expanded', 'false'); tocButton.focus(); return; }
    if (e.target.matches('input,textarea,button,a,.mermaid') || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === 'ArrowRight') move(1);
    if (e.key === 'ArrowLeft') move(-1);
  });
  tocButton.onclick = () => { toc.hidden = !toc.hidden; tocButton.setAttribute('aria-expanded', String(!toc.hidden)); };
  toc.addEventListener('click', e => {
    const link = e.target.closest('a');
    if (!link) return;
    toc.hidden = true; tocButton.setAttribute('aria-expanded','false');
    if (link.getAttribute('href').startsWith('#')) {
      e.preventDefault();
      location.hash = link.hash;
      tocButton.focus();
    }
  });
  document.querySelectorAll('pre > code').forEach(code => {
    if (code.classList.contains('language-mermaid')) {
      const div = document.createElement('div'); div.className = 'mermaid'; div.tabIndex = 0; div.textContent = code.textContent;
      code.parentElement.replaceWith(div); return;
    }
    const button = document.createElement('button'); button.className = 'copy-code'; button.textContent = 'コードをコピー';
    button.onclick = async () => {
      try { if (!navigator.clipboard) throw Error('unavailable'); await navigator.clipboard.writeText(code.textContent); notice.textContent = 'コードをコピーしました'; }
      catch (_) { notice.textContent = 'コピー不可。コードを選択して Ctrl+C / ⌘C を使ってください。'; const range = document.createRange(); range.selectNodeContents(code); const selection = getSelection(); selection.removeAllRanges(); selection.addRange(range); }
    };
    code.parentElement.before(button);
  });
  show();
  if (window.mermaid) {
    mermaid.initialize({startOnLoad:false, securityLevel:'strict'});
    slides.forEach(slide => slide.classList.add('mermaid-rendering'));
    mermaid.run().catch(() => { notice.textContent = '図の描画に失敗しました。図の定義を確認してください。'; })
      .finally(() => slides.forEach(slide => slide.classList.remove('mermaid-rendering')));
  }
})();
