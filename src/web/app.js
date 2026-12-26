// Tout texte venant des fichiers est inséré avec textContent, jamais en HTML.
const $ = (id) => document.getElementById(id);
let texts = {}, logNext = 0, logBase = 0, run = -1, logOpen = false;
const systemDark = () => matchMedia('(prefers-color-scheme: dark)').matches;

function link(label, url) {
  const a = document.createElement('a');
  a.textContent = label;
  a.onclick = () => pywebview.api.open_url(url);
  return a;
}

function addLog(line) {
  const box = $('log');
  line.split(/(https:\/\/(?:www\.beatport|open\.spotify)\.com\/\S+)/).forEach((part, i) =>
    box.append(i % 2 ? link(part, part) : document.createTextNode(part)));
  box.append('\n');
  box.scrollTop = box.scrollHeight;
}

// --- tableau : tri et modifications en attente d'enregistrement
const COLUMNS = ['artist', 'album', 'label', 'catalog', 'genre', 'source'];
const EDITABLE = new Set(['artist', 'album', 'label', 'catalog', 'genre']);
const pending = new Map();                 // id de ligne -> {champ: nouvelle valeur}
let results = [], sort = { key: '', direction: 1 }, drawn = '', editing = false, processing = false;
const collator = new Intl.Collator(undefined, { sensitivity: 'base', numeric: true });

function cellValue(result, key) {
  const edits = pending.get(result.id);
  if (edits && key in edits) return edits[key];
  if (key === 'source' && result.status !== 'found') return texts['gui.results.' + result.status];
  return result[key];
}

function setEdit(result, key, value) {
  const edits = pending.get(result.id) || {};
  if (value === result[key]) delete edits[key];
  else edits[key] = value;
  if (Object.keys(edits).length) pending.set(result.id, edits);
  else pending.delete(result.id);
}

function edit(cell, result, key) {
  if (processing || editing) return;
  editing = true;
  const input = document.createElement('input');
  input.type = 'text';
  input.value = cellValue(result, key);
  cell.textContent = '';
  cell.append(input);
  input.focus();
  input.select();
  const close = (keep) => {
    if (!editing) return;
    editing = false;
    if (keep) setEdit(result, key, input.value.trim());
    drawn = '';
    drawRows();
  };
  input.onblur = () => close(true);
  input.onkeydown = (e) => {
    e.stopPropagation();
    if (e.key === 'Enter') close(true);
    if (e.key === 'Escape') close(false);
  };
}

function addRow(result) {
  const row = $('rows').insertRow();
  row.className = result.status;
  for (const key of COLUMNS) {
    const cell = row.insertCell();
    const value = cellValue(result, key);
    cell.textContent = value;
    cell.title = value;
    if (key === 'album' && !value) {       // fichier sans album : on montre son titre
      cell.textContent = result.title;
      cell.classList.add('placeholder');
    }
    if (pending.get(result.id) && key in pending.get(result.id)) cell.classList.add('changed');
    if (EDITABLE.has(key)) {
      cell.classList.add('editable');
      cell.tabIndex = 0;
      cell.title = value ? `${value}\n${texts['gui.results.edit_hint']}` : texts['gui.results.edit_hint'];
      cell.ondblclick = () => edit(cell, result, key);
      cell.onkeydown = (e) => { if (e.key === 'Enter') { e.preventDefault(); edit(cell, result, key); } };
    }
  }
  row.insertCell().append(link('Beatport', result.beatport), ' · ', link('Spotify', result.spotify));
}

function drawRows() {
  const ordered = [...results];
  if (sort.key) {
    ordered.sort((a, b) => sort.direction *
      collator.compare(cellValue(a, sort.key), cellValue(b, sort.key)));
  }
  $('rows').textContent = '';
  ordered.forEach(addRow);
}

function setupTable() {
  document.querySelectorAll('th[data-sort]').forEach((th) => {
    const toggle = () => {
      const key = th.dataset.sort;           // croissant, décroissant, puis ordre d'origine
      if (sort.key !== key) sort = { key, direction: 1 };
      else if (sort.direction === 1) sort.direction = -1;
      else sort = { key: '', direction: 1 };
      document.querySelectorAll('th[data-sort]').forEach((other) => {
        if (other.dataset.sort !== sort.key) other.removeAttribute('aria-sort');
        else other.setAttribute('aria-sort', sort.direction === 1 ? 'ascending' : 'descending');
      });
      drawn = '';
      drawRows();
    };
    th.onclick = toggle;
    th.onkeydown = (e) => { if (e.key === 'Enter') toggle(); };
  });
  $('discard').onclick = () => { pending.clear(); drawn = ''; drawRows(); };
  $('save-edits').onclick = async () => {
    const answer = await pywebview.api.save_edits(Object.fromEntries(pending), run);
    answer.saved.forEach((id) => pending.delete(Number(id)));   // les échecs restent en attente
    if (answer.error) { logOpen = true; $('log').hidden = false; }
    drawn = '';
  };
}

// Les mêmes boutons servent aux deux affichages : on les déplace.
const PLACES = {
  table: { toolbar: ['browse', '.grow', 'genres', 'settings', 'language', 'help', 'theme'],
           'top-services': ['pills', 'refresh', '.grow', 'view'], options: ['keep-label'] },
  sidebar: { 'side-services': ['pills', 'refresh'], 'side-tools': ['genres', 'settings'],
             corner: ['view', 'language', 'help', 'theme'], dropzone: ['browse'], options: ['keep-label'] },
};
let view = '';

function setView(name) {
  if (name === view) return;
  view = name;
  document.body.dataset.view = name;
  for (const [slot, ids] of Object.entries(PLACES[name]))
    for (const id of ids)
      $(slot).append(id === '.grow' ? $(slot).querySelector('.grow') : $(id));
  document.querySelectorAll('#view button').forEach((b) =>
    b.classList.toggle('selected', b.dataset.view === name));
}

// --- éditeur de genres : les saisies restent dans `rules` jusqu'à « Sauvegarder »
let rules = null, tab = 'genres';
const HEADS = { genres: ['gui.genre_editor.columns.source_genre', 'gui.genre_editor.columns.mapped_genre'],
                labels: ['gui.results.label', 'gui.results.genre'],
                artists: ['gui.results.artist', 'gui.results.genre'] };

function showTab(name) {
  tab = name;
  document.querySelectorAll('#tabs button').forEach((b) =>
    b.classList.toggle('selected', b.dataset.tab === name));
  $('head-source').textContent = texts[HEADS[name][0]];
  $('head-mapped').textContent = texts[HEADS[name][1]];
  $('rules').textContent = '';
  rules[name].forEach(addRuleRow);
}

function addRuleRow(rule) {
  const row = document.createElement('div');
  row.className = 'rule';
  [0, 1].forEach((i) => {
    const input = document.createElement('input');
    input.type = 'text';
    input.value = rule[i];
    input.oninput = () => { rule[i] = input.value; $('editor-message').textContent = ''; };
    row.append(input);
  });
  const remove = document.createElement('button');
  remove.textContent = texts['gui.genre_editor.buttons.delete'];
  remove.onclick = () => { rules[tab].splice(rules[tab].indexOf(rule), 1); row.remove(); };
  row.append(remove);
  $('rules').append(row);
}

async function openEditor() {
  const data = await pywebview.api.get_genres();
  rules = data.rules || { genres: [], labels: [], artists: [] };
  $('editor-message').textContent = data.error || '';
  $('editor-save').disabled = Boolean(data.error);
  showTab('genres');
  $('editor').showModal();
}

function setupEditor() {
  $('genres').onclick = openEditor;
  $('editor-close').onclick = () => $('editor').close();
  document.querySelectorAll('#tabs button').forEach((b) => { b.onclick = () => showTab(b.dataset.tab); });
  $('rule-add').onclick = () => {
    const rule = ['', ''];
    rules[tab].push(rule);
    addRuleRow(rule);
    $('rules').lastChild.firstChild.focus();
  };
  $('editor-save').onclick = async () => {
    const error = await pywebview.api.save_genres(rules);
    $('editor-message').textContent = error || texts['gui.genre_editor.saved'];
  };
}

// --- textes et langue
let language = '';
async function applyLanguage(code) {
  language = code;
  texts = await pywebview.api.get_texts();
  document.querySelectorAll('[data-t]').forEach((el) => { el.textContent = texts[el.dataset.t]; });
  document.title = texts['gui.app_title'];
  // boutons à icône : le libellé reste en info-bulle et pour VoiceOver
  const name = (el, label) => { el.title = label; el.setAttribute('aria-label', label); };
  document.querySelectorAll('[data-label]').forEach((el) => name(el, texts[el.dataset.label]));
  const refreshLabel = texts['gui.buttons.refresh'].replace('↻', '').trim();
  name($('refresh'), refreshLabel);
  $('refresh').querySelector('span').textContent = refreshLabel;   // visible en barre latérale
  document.documentElement.lang = code;
  $('language').value = code;
  drawn = '';                // les lignes du tableau sont redessinées
}

// --- réglages des API
const discogsInputs = () => document.querySelectorAll('#prefs input[data-key]');
const discogsKeys = () => Object.fromEntries([...discogsInputs()].map((i) => [i.dataset.key, i.value]));
const fillDiscogs = (keys) => discogsInputs().forEach((input) => {
  if (input.dataset.key in keys) input.value = keys[input.dataset.key];
});

function setupSettings() {
  $('settings').onclick = async () => {
    fillDiscogs((await pywebview.api.get_settings()).discogs);
    $('prefs-message').textContent = '';
    document.querySelectorAll('.test span').forEach((s) => { s.textContent = ''; });
    $('prefs').showModal();
  };
  document.querySelectorAll('#prefs fieldset').forEach((box) => {
    box.querySelector('.run').onclick = async () => {
      const result = box.querySelector('.test span');
      result.textContent = texts['gui.settings.testing'];
      const error = await pywebview.api.test_service(box.dataset.service, discogsKeys());
      result.textContent = error ? '❌ ' + error : texts['gui.settings.ok'];
    };
  });
  document.querySelectorAll('#prefs a').forEach((a) => {
    a.onclick = () => pywebview.api.open_url(a.dataset.url);
  });
  $('prefs-load').onclick = async () => {
    const loaded = await pywebview.api.load_keys_file();
    $('prefs-message').textContent = loaded.error || '';
    fillDiscogs(loaded.discogs || {});
  };
  $('prefs-close').onclick = () => $('prefs').close();
  $('prefs-save').onclick = async () => {
    const error = await pywebview.api.save_settings({ discogs: discogsKeys() });
    if (error) $('prefs-message').textContent = error;
    else $('prefs').close();
  };
}

// --- aide : relue à chaque ouverture, donc toujours dans la langue choisie
function setupHelp() {
  $('help').onclick = async () => {
    const body = $('guide-body');
    body.textContent = '';
    for (const [title, text] of await pywebview.api.get_help()) {
      const heading = document.createElement('h3');
      heading.textContent = title;
      const paragraph = document.createElement('p');
      paragraph.textContent = text;
      body.append(heading, paragraph);
    }
    $('guide').showModal();
    body.scrollTop = 0;
  };
  $('guide-close').onclick = () => $('guide').close();
}

function render(state) {
  setView(state.view);
  for (const [name, value] of Object.entries(state.stats)) $('stat-' + name).textContent = value;
  const dark = state.theme ? state.theme === 'dark' : systemDark();
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  $('theme').textContent = dark ? '☀' : '☾';
  const busy = state.processing || state.connecting;

  for (const [name, value] of Object.entries(state.states)) {
    let pill = $('pill-' + name);
    if (!pill) {
      pill = document.createElement('button');
      pill.id = 'pill-' + name;
      pill.className = 'pill';
      pill.append(document.createElement('i'), document.createElement('span'), document.createElement('b'));
      pill.onclick = () => pywebview.api.toggle_service(name);
      $('pills').append(pill);
    }
    pill.style.setProperty('--state', `var(--${value})`);
    pill.children[1].textContent = { musicbrainz: 'MusicBrainz', discogs: 'Discogs', itunes: 'iTunes' }[name];
    pill.children[2].textContent = texts['gui.state.' + value];
    pill.disabled = busy;
  }

  if (state.log_base !== logBase) { logBase = state.log_base; $('log').textContent = ''; }
  state.log.forEach(addLog);
  logNext = state.log_next;
  if (state.run !== run) { run = state.run; pending.clear(); editing = false; drawn = ''; }
  results = state.results;
  processing = state.processing;
  const signature = `${run}:${state.revision}:${results.length}`;
  if (signature !== drawn && !editing) { drawn = signature; drawRows(); }

  $('empty').hidden = results.length > 0;
  $('folder').textContent = state.directory;
  $('keep').checked = state.keep_existing;
  $('status').textContent = state.status || texts['gui.status.waiting'];
  $('percent').textContent = Math.round(state.percent) + ' %';
  $('bar').value = state.percent;
  $('start').disabled = busy || !state.directory || pending.size > 0;
  $('clear').disabled = pending.size > 0;   // ne pas perdre des saisies non enregistrées
  $('discard').hidden = $('save-edits').hidden = !pending.size;
  $('save-edits').textContent = `${texts['gui.results.save']} (${pending.size})`;
  $('cancel').disabled = !state.processing;
  $('refresh').disabled = busy;
  $('browse').disabled = state.processing;
  $('toggle-log').textContent = texts[logOpen ? 'gui.buttons.hide_log' : 'gui.buttons.show_log'];
}

async function poll() {
  try {
    const state = await pywebview.api.get_state(logNext);
    if (state.language !== language) {
      await applyLanguage(state.language);
    }
    render(state);
  } finally {
    setTimeout(poll, 250);
  }
}

window.addEventListener('pywebviewready', async () => {
  for (const code of Object.keys(await pywebview.api.get_languages()))
    $('language').add(new Option(code.toUpperCase(), code));
  $('language').onchange = (e) => pywebview.api.set_language(e.target.value);
  setupSettings();
  setupHelp();
  setupTable();
  for (const id of ['browse', 'start', 'cancel', 'refresh', 'clear'])
    $(id).onclick = () => pywebview.api[id]();
  $('export').onclick = () => {
    pywebview.api.export_logs();
    logOpen = true;              // pour voir où les fichiers ont été écrits
    $('log').hidden = false;
  };
  $('theme').onclick = () => pywebview.api.set_theme(
    document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');
  setupEditor();
  document.querySelectorAll('#view button').forEach((b) => {
    b.onclick = () => pywebview.api.set_view(b.dataset.view);
  });
  $('keep').onchange = (e) => pywebview.api.set_keep_existing(e.target.checked);
  $('toggle-log').onclick = () => { logOpen = !logOpen; $('log').hidden = !logOpen; };
  document.addEventListener('dragenter', () => document.body.classList.add('dragging'));
  document.addEventListener('drop', () => document.body.classList.remove('dragging'));
  poll();
});
