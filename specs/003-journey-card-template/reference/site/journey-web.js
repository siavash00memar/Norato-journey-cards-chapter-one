const viewer = document.querySelector('.image-viewer');
const viewerImage = viewer.querySelector('img');
const viewerTitle = viewer.querySelector('h2');
let previousOverflow = '';
if (typeof viewer.showModal === 'function') {
  document.querySelectorAll('.screen-card a, .hero-preview > a').forEach(link => {
    link.removeAttribute('target');
    link.setAttribute('aria-haspopup', 'dialog');
    const image = link.querySelector('img');
    link.setAttribute('aria-label', `بزرگ‌نمایی: ${image.alt}`);
    const hint = link.closest('figure').querySelector('figcaption span');
    hint.classList.add('touch-hint');
    hint.innerHTML = '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M9 13V6a2 2 0 0 1 4 0v5l1-1a2 2 0 0 1 3 1l.7.1a2 2 0 0 1 1.8 2.2l-.5 4.1a4 4 0 0 1-4 3.6h-2a4 4 0 0 1-3.1-1.5L5.5 14a1.7 1.7 0 0 1 2.5-2.2L9 13ZM5 6H3m3-3L5 2m11 2 1-1" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg><span>برای بزرگ‌نمایی تصویر، لمس کنید</span>';
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      viewerImage.src = image.src;
      viewerImage.alt = image.alt;
      viewerTitle.textContent = link.closest('figure').querySelector('figcaption').firstChild.textContent.trim();
      previousOverflow = document.body.style.overflow;
      document.body.style.overflow = 'hidden';
      viewer.showModal();
    });
  });
  viewer.querySelector('.viewer-close').addEventListener('click', () => viewer.close());
  viewer.addEventListener('click', event => {
    const bounds = viewer.getBoundingClientRect();
    if (event.target === viewer && (event.clientX < bounds.left || event.clientX > bounds.right || event.clientY < bounds.top || event.clientY > bounds.bottom)) viewer.close();
  });
  viewer.addEventListener('close', () => { document.body.style.overflow = previousOverflow; });
}
const navigation = document.querySelector('.section-nav');
const links = [...navigation.querySelectorAll('a')];
let scheduled = false;
let requestedSection = null;
const updateSection = () => {
  const threshold = navigation.getBoundingClientRect().bottom + 80;
  let current = links[0];
  for (const link of links) {
    if (document.querySelector(link.hash).getBoundingClientRect().top <= threshold) current = link;
  }
  if (requestedSection) current = requestedSection;
  links.forEach(link => link === current ? link.setAttribute('aria-current', 'location') : link.removeAttribute('aria-current'));
  scheduled = false;
};
links.forEach(link => link.addEventListener('click', event => {
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  const target = document.querySelector(link.hash);
  if (!target) return;
  event.preventDefault();
  requestedSection = link;
  updateSection();
  if (window.location.hash !== link.hash) history.pushState(null, '', link.hash);
  target.scrollIntoView({
    behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
    block: 'start',
  });
}));
const followScroll = () => { requestedSection = null; };
window.addEventListener('wheel', followScroll, { passive: true });
window.addEventListener('touchmove', followScroll, { passive: true });
window.addEventListener('keydown', event => {
  if (['ArrowDown', 'ArrowUp', 'PageDown', 'PageUp', 'Home', 'End', ' '].includes(event.key)) followScroll();
});
window.addEventListener('pointerdown', event => { if (!navigation.contains(event.target)) followScroll(); }, { passive: true });
window.addEventListener('scroll', () => {
  if (!scheduled) { scheduled = true; requestAnimationFrame(updateSection); }
}, { passive: true });
updateSection();
