// Ссылки и история остаются нативными. Двигаем только содержимое и линию
// активной вкладки, не блокируя следующую навигацию.
function enterSection() {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const from = window.navigation?.activation?.from?.url || document.referrer;
  if (!from) return;
  const previous = new URL(from);
  if (previous.origin !== location.origin || previous.pathname === location.pathname) return;
  const tabs = [...document.querySelectorAll('.nav-link')];
  const active = tabs.find(tab => tab.hasAttribute('aria-current'));
  const origin = tabs.find(tab => tab.pathname === previous.pathname);
  const main = document.querySelector('.main');
  const options = { duration: 280, easing: 'cubic-bezier(.22, 1, .36, 1)' };
  let shift = 'translateY(10px)';
  if (origin && active && origin !== active) {
    const start = origin.getBoundingClientRect();
    const end = active.getBoundingClientRect();
    const delta = start.left - end.left;
    const distance = Math.min(32, main.getBoundingClientRect().left);
    shift = `translateX(${delta < 0 ? distance : -distance}px)`;
    active.querySelector('.tab-line').animate([
      { transform: `translateX(${delta}px) scaleX(${start.width / end.width})` },
      { transform: 'none' }
    ], options);
  }
  main.animate([{ opacity: 0.15, transform: shift }, { opacity: 1, transform: 'none' }], options);
}
if (Element.prototype.animate) enterSection();

document.querySelectorAll('[data-autosubmit]').forEach(select => {
  select.addEventListener('change', () => select.form.requestSubmit());
});
document.querySelectorAll('.delete-form').forEach(form => {
  form.addEventListener('submit', event => {
    if (!window.confirm('Удалить запись? Восстановить её не получится.')) event.preventDefault();
  });
});
const search = document.querySelector('.hero-search input[type="search"]');
if (search) {
  const compact = matchMedia('(max-width: 540px), (min-width: 741px) and (max-width: 850px)');
  const fullHint = search.placeholder;
  const resizeHint = () => { search.placeholder = compact.matches ? 'Предмет или тема…' : fullHint; };
  compact.addEventListener('change', resizeHint);
  resizeHint();
}
const toast = document.querySelector('.toast');
let hideToast;
function announce(text) {
  clearTimeout(hideToast);
  toast.textContent = text;
  toast.classList.add('visible');
  hideToast = setTimeout(() => toast.classList.remove('visible'), 2300);
}

// Записываем изменения по очереди: сервер возвращает одну cookie для всей подборки.
let pending = Promise.resolve();
async function save(form) {
  const button = form.querySelector('button');
  try {
    const response = await fetch(form.action, {
      method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' }
    });
    if (response.status === 413) {
      announce('Закладки заполнены. Уберите одну из старых записей.');
      return;
    }
    if (!response.ok) throw new Error('Save failed');
    const { saved } = await response.json();
    const label = saved ? 'Убрать из закладок' : 'Добавить в закладки';
    form.elements.save.value = saved ? '0' : '1';
    button.setAttribute('aria-pressed', String(saved));
    button.setAttribute('aria-label', label);
    button.title = label;
    button.classList.toggle('just-saved', saved);
    if (!saved && document.body.classList.contains('page-bookmarks')) {
      const post = form.closest('.post');
      const neighbor = post.nextElementSibling || post.previousElementSibling;
      if (!neighbor) {
        location.reload();
        return;
      }
      neighbor.querySelector('.save-button').focus({ preventScroll: true });
      post.remove();
    }
    announce(saved ? 'Запись в закладках' : 'Запись убрана из закладок');
  } catch {
    announce('Не удалось изменить закладки. Обновите страницу.');
  } finally {
    button.removeAttribute('aria-disabled');
  }
}

document.querySelectorAll('.save-form').forEach(form => {
  form.addEventListener('submit', event => {
    event.preventDefault();
    const button = form.querySelector('button');
    if (button.hasAttribute('aria-disabled')) return;
    button.setAttribute('aria-disabled', 'true');
    pending = pending.then(() => save(form));
  });
});
window.addEventListener('pageshow', event => {
  if (event.persisted && (document.querySelector('.save-form') || document.body.classList.contains('page-bookmarks'))) {
    location.reload();
  }
});
