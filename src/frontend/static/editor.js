const editor = document.querySelector('#content');
const preview = document.querySelector('#preview');
const status = document.querySelector('#preview-status');
const count = document.querySelector('#character-count');
const token = document.querySelector('input[name="csrf_token"]').value;
let timer;
let controller;
async function updatePreview() {
  if (controller) controller.abort();
  controller = new AbortController();
  const signal = controller.signal;
  count.textContent = editor.value.length + ' / 10000';
  if (!editor.value.trim()) {
    preview.innerHTML = '<span class="preview-empty">Здесь появится отформатированный текст.</span>';
    status.textContent = '';
    return;
  }
  status.textContent = 'Обновление…';
  try {
    const data = new URLSearchParams({content: editor.value, csrf_token: token});
    const res = await fetch('/preview', {method: 'POST', body: data, signal});
    if (!res.ok || res.redirected) throw new Error('Preview unavailable');
    const html = await res.text();
    if (!signal.aborted) {
      preview.innerHTML = html;
      status.textContent = 'Актуально';
    }
  } catch (e) {
    if (!signal.aborted) status.textContent = 'Не удалось обновить';
  }
}
editor.addEventListener('input', () => {
  count.textContent = editor.value.length + ' / 10000';
  clearTimeout(timer);
  if (controller) controller.abort();
  status.textContent = 'Обновление…';
  timer = setTimeout(updatePreview, 230);
});
document.querySelectorAll('[data-mark]').forEach(button => {
  button.addEventListener('click', () => {
    const start = editor.selectionStart, end = editor.selectionEnd;
    const text = editor.value.slice(start, end);
    const mark = button.dataset.mark;
    const inserts = {
      bold: '**' + (text || 'текст') + '**',
      italic: '*' + (text || 'текст') + '*',
      heading: '\n## ' + (text || 'Заголовок'),
      list: '\n\n- ' + (text || 'Пункт'),
      quote: '\n> ' + (text || 'Цитата'),
      code: '\n```\n' + (text || 'код') + '\n```\n',
      link: '[' + (text || 'ссылка') + '](https://)'
    };
    const insert = inserts[mark];
    if (editor.value.length - (end - start) + insert.length > 10000) return;
    editor.setRangeText(insert, start, end, 'end');
    editor.focus();
    updatePreview();
  });
});
updatePreview();

// Не теряем уже введённый текст при случайном уходе со страницы.
const composeForm = document.querySelector('.compose-form');
const titleInput = composeForm.querySelector('input[name="title"]');
const topicInput = composeForm.querySelector('select[name="topic_id"]');
const initial = [titleInput.value, topicInput.value, editor.value];
let submitting = false;
composeForm.addEventListener('submit', () => { submitting = true; });
window.addEventListener('beforeunload', event => {
  if (!submitting && [titleInput.value, topicInput.value, editor.value].some((v, i) => v !== initial[i])) {
    event.preventDefault();
    event.returnValue = '';
  }
});
