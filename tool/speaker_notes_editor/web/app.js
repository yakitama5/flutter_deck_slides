'use strict';

const byId = (id) => document.getElementById(id);
const deckPicker = byId('deck');
const slideList = byId('slide-list');
const noteField = byId('note');
const saveButton = byId('save');
const cache = new Map();
const slideButtons = new Map();
let deck = null;
let selected = null;
let requestNumber = 0;

const deckPath = (id) => `/api/decks/${encodeURIComponent(id)}`;
const writeHeaders = {'Content-Type': 'application/json', 'X-Note-Editor': '1'};
const dirty = (entry) => entry.slide.note !== null && entry.draft !== entry.slide.note.text;
const shortcut = /Mac|iPhone|iPad/.test(navigator.platform) ? '⌘S' : 'Ctrl+S';
byId('save-shortcut').textContent = shortcut;
saveButton.title = `保存 (${shortcut})`;
saveButton.setAttribute('aria-keyshortcuts', 'Control+S Meta+S');

async function api(path, options) {
  const response = await fetch(path, {cache: 'no-store', ...options});
  const result = await response.json();
  if (!response.ok) {
    const error = new Error(result.error || `読み込みに失敗しました (HTTP ${response.status})`);
    error.status = response.status;
    throw error;
  }
  return result;
}

async function loadDeck(id) {
  if (!cache.has(id)) {
    const data = await api(deckPath(id));
    if (!cache.has(id)) {
      const entries = data.slides.map((slide) => ({
        slide, draft: slide.note?.text ?? '', pending: false, error: '', conflict: null,
      }));
      cache.set(id, {id, entries, selectedId: null});
    }
  }
  return cache.get(id);
}

function localUrl(value) {
  if (typeof value !== 'string' || !value || /^[a-z][\w+.-]*:|^[\/\\]{2}/i.test(value)) return null;
  try {
    const url = new URL(value, document.baseURI);
    return url.origin === location.origin && ['http:', 'https:'].includes(url.protocol) ? url.href : null;
  } catch {
    return null;
  }
}

function showMessage(message) {
  byId('workspace').hidden = true;
  byId('loading').hidden = false;
  byId('loading').textContent = message;
}

function renderList() {
  slideButtons.clear();
  const items = document.createDocumentFragment();
  deck.entries.forEach((entry, index) => {
    const {slide} = entry;
    const number = String(index + 1).padStart(2, '0');
    const item = document.createElement('li');
    const button = document.createElement('button');
    button.className = 'slide-item';
    button.addEventListener('click', () => selectSlide(entry));
    const thumb = document.createElement('span');
    thumb.className = 'thumbnail';
    thumb.setAttribute('aria-hidden', 'true');
    const imageUrl = localUrl(slide.imageUrl);
    if (imageUrl) {
      const image = document.createElement('img');
      image.alt = '';
      image.loading = 'lazy';
      image.addEventListener('error', () => image.remove(), {once: true});
      image.src = imageUrl;
      thumb.append(image);
    }
    const label = document.createElement('span');
    const indexLabel = document.createElement('span');
    indexLabel.className = 'slide-number';
    indexLabel.textContent = number;
    const title = document.createElement('span');
    title.className = 'slide-name';
    title.textContent = slide.title;
    label.append(indexLabel, title);
    button.append(thumb, label);
    item.append(button);
    items.append(item);
    slideButtons.set(entry, button);
    updateMarker(entry);
  });
  slideList.replaceChildren(items);
  byId('slide-count').textContent = `${deck.entries.length}枚`;
}

function updateMarker(entry) {
  const button = slideButtons.get(entry);
  if (!button) return;
  const unsaved = dirty(entry) || Boolean(entry.conflict);
  button.toggleAttribute('data-dirty', unsaved);
  button.title = `${entry.slide.title}${unsaved ? '（未保存）' : ''}`;
  button.setAttribute('aria-label', `${button.querySelector('.slide-number').textContent} ${button.title}`);
}

async function checkPreviewBuild(owner, startBuild = false) {
  const build = owner.previewBuild ??= {};
  if (build.checking) return;
  build.checking = true;
  if (startBuild) build.state = 'building';
  function redraw() {
    if (deck === owner && selected && (build.state === 'ready' || byId('preview').querySelector('.preview-fallback'))) {
      drawPreview(selected.slide);
    }
  }
  try {
    if (startBuild) redraw();
    const status = await api(`${deckPath(owner.id)}/preview`, startBuild
      ? {method: 'POST', headers: writeHeaders, body: '{}'} : undefined);
    build.state = status.state;
    build.message = status.message;
    if (status.state === 'building') {
      window.setTimeout(() => checkPreviewBuild(owner), 2000);
    } else if (status.state === 'ready') {
      const current = await api(deckPath(owner.id));
      const slides = new Map(current.slides.map((slide) => [slide.id, slide]));
      for (const {slide} of owner.entries) {
        const fresh = slides.get(slide.id);
        if (fresh) {
          slide.previewUrl = fresh.previewUrl;
          slide.previewBuildable = fresh.previewBuildable;
          slide.previewMessage = fresh.previewMessage;
        }
      }
    }
  } catch (error) {
    build.state = 'error';
    build.message = error.message;
  } finally {
    build.checking = false;
    redraw();
  }
}

function showBuildControl(slide, preview) {
  const owner = deck;
  if (!owner.previewBuild) checkPreviewBuild(owner);
  const build = owner.previewBuild;
  const wrapper = document.createElement('div');
  wrapper.className = 'preview-fallback';
  const message = document.createElement('p');
  message.setAttribute('role', 'status');
  message.textContent = slide.previewMessage || 'このスライドのプレビューを生成できます。';
  wrapper.append(message);
  if (build.state === 'building') {
    message.textContent = build.message || 'Flutter のプレビューを生成しています…';
  } else if (build.state !== 'ready') {
    if (build.state === 'error') message.textContent = build.message || 'プレビューを生成できませんでした。';
    const button = document.createElement('button');
    button.type = 'button';
    button.disabled = build.checking;
    button.textContent = build.state === 'error' ? 'プレビューの生成を再試行' : 'プレビューを生成';
    button.addEventListener('click', () => checkPreviewBuild(owner, true));
    wrapper.append(button);
  }
  preview.replaceChildren(wrapper);
}

function drawPreview(slide) {
  const preview = byId('preview');
  const url = localUrl(slide.previewUrl);
  const link = byId('open-preview');
  link.hidden = !url;
  if (url) link.href = url;
  else link.removeAttribute('href');
  function showFallback() {
    if (selected?.slide !== slide) return;
    if (url) {
      const frame = document.createElement('iframe');
      frame.title = `${slide.title}のスライドプレビュー`;
      frame.tabIndex = -1;
      frame.inert = true;
      frame.src = url;
      preview.replaceChildren(frame);
    } else if (slide.previewBuildable) {
      showBuildControl(slide, preview);
    } else {
      const message = document.createElement('p');
      message.textContent = slide.previewMessage || 'このスライドのプレビューはありません。';
      preview.replaceChildren(message);
    }
  }
  const imageUrl = localUrl(slide.imageUrl);
  if (!imageUrl) return showFallback();
  const image = document.createElement('img');
  image.alt = `${slide.title}のスライド画像`;
  image.addEventListener('error', showFallback, {once: true});
  image.src = imageUrl;
  preview.replaceChildren(image);
}

function updateControls() {
  const entry = selected;
  if (!entry) return;
  const {note} = entry.slide;
  const {conflict} = entry;
  noteField.disabled = !note;
  noteField.readOnly = !note?.writable;
  noteField.placeholder = note?.writable ? 'このスライドで話す内容を入力…' : '';
  saveButton.disabled = !note?.writable || !dirty(entry) || entry.pending || Boolean(conflict);
  saveButton.textContent = entry.pending ? '保存中…' : '保存';
  let state = '保存済み';
  let tone = '';
  if (!note) state = 'このスライドには発表者ノートがありません。';
  else if (!note.writable) state = note.reason || 'このノートは読み取り専用です。';
  else if (entry.error) { state = entry.error; tone = 'error'; }
  else if (entry.pending) state = 'ファイルに保存しています…';
  else if (conflict) { state = '保存が競合しました'; tone = 'error'; }
  else if (dirty(entry)) { state = '未保存の変更'; tone = 'dirty'; }
  const status = byId('note-state');
  if (status.textContent !== state) status.textContent = state;
  status.dataset.tone = tone;
  byId('conflict').hidden = !conflict;
  if (conflict) {
    byId('conflict-message').textContent = conflict.message;
    byId('comparison').hidden = !conflict.latest;
    byId('refresh-conflict').hidden = conflict.loading || Boolean(conflict.latest);
    if (conflict.latest) {
      byId('latest-text').textContent = conflict.latest.text || '（空のノート）';
      byId('use-draft').hidden = !conflict.latest.writable;
    }
  }
  updateMarker(entry);
}

function revealListItem(button) {
  const mobile = window.matchMedia('(max-width: 740px)').matches;
  const scroller = mobile ? slideList : document.querySelector('.sidebar');
  const bounds = scroller.getBoundingClientRect();
  const item = button.getBoundingClientRect();
  if (mobile && item.left < bounds.left) scroller.scrollLeft += item.left - bounds.left - 8;
  if (mobile && item.right > bounds.right) scroller.scrollLeft += item.right - bounds.right + 8;
  if (!mobile && item.top < bounds.top) scroller.scrollTop += item.top - bounds.top - 8;
  if (!mobile && item.bottom > bounds.bottom) scroller.scrollTop += item.bottom - bounds.bottom + 8;
}

function selectSlide(entry) {
  if (selected) slideButtons.get(selected)?.removeAttribute('aria-current');
  selected = entry;
  deck.selectedId = entry.slide.id;
  const slide = entry.slide;
  const index = deck.entries.indexOf(entry);
  const button = slideButtons.get(entry);
  button.setAttribute('aria-current', 'true');
  revealListItem(button);
  byId('loading').hidden = true;
  byId('workspace').hidden = false;
  byId('position').textContent = `スライド ${index + 1} / ${deck.entries.length}`;
  byId('slide-title').textContent = slide.title;
  byId('previous').disabled = index === 0;
  byId('next').disabled = index === deck.entries.length - 1;
  drawPreview(slide);
  noteField.value = entry.draft;
  updateControls();
  const url = new URL(location.href);
  url.searchParams.set('deck', deck.id);
  url.searchParams.set('slide', slide.id);
  history.replaceState(null, '', url);
}

function displayDeck(data, slideId) {
  deck = data;
  selected = null;
  deckPicker.value = deck.id;
  renderList();
  const first = deck.entries.find(({slide}) => slide.id === (slideId ?? deck.selectedId))
    ?? deck.entries.find(({slide}) => slide.note?.writable && (slide.imageUrl || slide.previewUrl))
    ?? deck.entries.find(({slide}) => slide.note?.writable)
    ?? deck.entries[0];
  if (first) selectSlide(first);
  else showMessage('このデッキにはスライドがありません。');
}

async function openDeck(id) {
  const request = ++requestNumber;
  selected = null;
  slideList.replaceChildren();
  slideButtons.clear();
  byId('slide-count').textContent = '';
  showMessage('スライドを読み込んでいます…');
  try {
    const data = await loadDeck(id);
    if (request === requestNumber) displayDeck(data);
  } catch (error) {
    if (request === requestNumber) showMessage(`デッキを読み込めませんでした。${error.message}`);
  }
}

async function start() {
  try {
    const {decks} = await api('/api/decks');
    deckPicker.replaceChildren(...decks.map(({title, id}) => new Option(title, id)));
    if (!decks.length) return showMessage('デッキが見つかりませんでした。');
    deckPicker.disabled = false;
    const params = new URLSearchParams(location.search);
    const requested = decks.find(({id}) => id === params.get('deck'));
    if (requested) {
      deckPicker.value = requested.id;
      const data = await loadDeck(requested.id);
      if (!requestNumber) displayDeck(data, params.get('slide'));
      return;
    }
    let fallback;
    let lastError;
    for (const {id} of decks) {
      if (requestNumber) return;
      try {
        const data = await loadDeck(id);
        if (requestNumber) return;
        fallback ??= data;
        if (data.entries.some(({slide}) => slide.note?.writable)) return displayDeck(data);
      } catch (error) {
        lastError = error;
      }
    }
    if (fallback) displayDeck(fallback);
    else throw lastError;
  } catch (error) {
    if (!requestNumber) showMessage(`デッキを読み込めませんでした。${error.message}`);
  }
}

async function getLatest(owner, entry) {
  const conflict = entry.conflict;
  conflict.loading = true;
  try {
    const current = await api(deckPath(owner.id));
    const currentNote = current.slides.find(({id}) => id === entry.slide.id)?.note;
    if (currentNote) {
      conflict.latest = currentNote;
      conflict.message = 'ファイルが別の場所で変更されました。下書きと最新版を確認してください。';
    } else {
      conflict.message = 'ファイル内にノートが見つかりません。入力した下書きはこの画面に残っています。';
    }
  } catch (error) {
    conflict.message = `最新版を取得できませんでした。下書きは保持されています。${error.message}`;
  } finally {
    conflict.loading = false;
    if (entry === selected) updateControls();
  }
}

async function save() {
  const owner = deck;
  const entry = selected;
  if (!entry || saveButton.disabled) return;
  entry.pending = true;
  entry.error = '';
  updateControls();
  try {
    const path = `${deckPath(owner.id)}/slides/${encodeURIComponent(entry.slide.id)}/note`;
    const text = entry.draft;
    const note = await api(path, {
      method: 'PUT', headers: writeHeaders,
      body: JSON.stringify({text, revision: entry.slide.note.revision}),
    });
    entry.slide.note = note;
    if (entry.draft === text) {
      entry.draft = note.text;
      if (entry === selected && noteField.value !== note.text) noteField.value = note.text;
    }
  } catch (error) {
    if (error.status === 409) {
      entry.conflict = {message: 'ファイルの最新版を取得しています…', latest: null, loading: true};
      await getLatest(owner, entry);
    } else {
      entry.error = `保存できませんでした。${error.message}`;
    }
  } finally {
    entry.pending = false;
    updateMarker(entry);
    if (entry === selected) updateControls();
  }
}

function resolveConflict(keepDraft) {
  const entry = selected;
  const latest = entry.conflict.latest;
  entry.slide.note = latest;
  if (!keepDraft) {
    entry.draft = latest.text;
    noteField.value = latest.text;
  }
  entry.conflict = null;
  entry.error = '';
  updateControls();
  noteField.focus();
}

noteField.addEventListener('input', () => {
  selected.draft = noteField.value;
  selected.error = '';
  updateControls();
});
saveButton.addEventListener('click', save);
byId('use-draft').addEventListener('click', () => resolveConflict(true));
byId('use-file').addEventListener('click', () => resolveConflict(false));
byId('refresh-conflict').addEventListener('click', () => getLatest(deck, selected));
deckPicker.addEventListener('change', () => openDeck(deckPicker.value));
byId('previous').addEventListener('click', () => selectSlide(deck.entries[deck.entries.indexOf(selected) - 1]));
byId('next').addEventListener('click', () => selectSlide(deck.entries[deck.entries.indexOf(selected) + 1]));
document.addEventListener('keydown', (event) => {
  if ((event.metaKey || event.ctrlKey) && !event.altKey && !event.shiftKey && event.key.toLowerCase() === 's') {
    event.preventDefault();
    save();
  }
});
window.addEventListener('beforeunload', (event) => {
  if ([...cache.values()].some(({entries}) => entries.some((entry) => dirty(entry) || entry.pending || entry.conflict))) {
    event.preventDefault();
    event.returnValue = '';
  }
});
start();
