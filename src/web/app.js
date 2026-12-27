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
  line.split(/(https:\/\/(?:www\.beatport\.com|open\.spotify\.com|musicbrainz\.org|www\.discogs\.com|music\.apple\.com)\/\S+)/).forEach((part, i) =>
    box.append(i % 2 ? link(part, part) : document.createTextNode(part)));
  box.append('\n');
  box.scrollTop = box.scrollHeight;
}

// logos des services (tracés de Simple Icons, licence CC0 ; marques de leurs propriétaires)
const ICONS = {
  Beatport: 'M21.429 17.055a7.114 7.114 0 0 1-.794 3.246 6.917 6.917 0 0 1-2.181 2.492 6.698 6.698 0 0 1-3.063 1.163 6.653 6.653 0 0 1-3.239-.434 6.796 6.796 0 0 1-2.668-1.932 7.03 7.03 0 0 1-1.481-2.983 7.124 7.124 0 0 1 .049-3.345 7.015 7.015 0 0 1 1.566-2.937l-4.626 4.73-2.421-2.479 5.201-5.265a3.791 3.791 0 0 0 1.066-2.675V0h3.41v6.613a7.172 7.172 0 0 1-.519 2.794 7.02 7.02 0 0 1-1.559 2.353l-.153.156a6.768 6.768 0 0 1 3.49-1.725 6.687 6.687 0 0 1 3.845.5 6.873 6.873 0 0 1 2.959 2.564 7.118 7.118 0 0 1 1.118 3.8Zm-3.089 0a3.89 3.89 0 0 0-.611-2.133 3.752 3.752 0 0 0-1.666-1.424 3.65 3.65 0 0 0-2.158-.233 3.704 3.704 0 0 0-1.92 1.037 3.852 3.852 0 0 0-1.031 1.955 3.908 3.908 0 0 0 .205 2.213c.282.7.76 1.299 1.374 1.721a3.672 3.672 0 0 0 2.076.647 3.637 3.637 0 0 0 2.635-1.096c.347-.351.622-.77.81-1.231.188-.461.285-.956.286-1.456Z',
  Spotify: 'M12 0C5.4 0 0 5.4 0 12s5.4 12 12 12 12-5.4 12-12S18.66 0 12 0zm5.521 17.34c-.24.359-.66.48-1.021.24-2.82-1.74-6.36-2.101-10.561-1.141-.418.122-.779-.179-.899-.539-.12-.421.18-.78.54-.9 4.56-1.021 8.52-.6 11.64 1.32.42.18.479.659.301 1.02zm1.44-3.3c-.301.42-.841.6-1.262.3-3.239-1.98-8.159-2.58-11.939-1.38-.479.12-1.02-.12-1.14-.6-.12-.48.12-1.021.6-1.141C9.6 9.9 15 10.561 18.72 12.84c.361.181.54.78.241 1.2zm.12-3.36C15.24 8.4 8.82 8.16 5.16 9.301c-.6.179-1.2-.181-1.38-.721-.18-.601.18-1.2.72-1.381 4.26-1.26 11.28-1.02 15.721 1.621.539.3.719 1.02.419 1.56-.299.421-1.02.599-1.559.3z',
  MusicBrainz: 'M11.582 0L1.418 5.832v12.336L11.582 24V10.01L7.1 12.668v3.664c.01.111.01.225 0 .336-.103.435-.54.804-1 1.111-.802.537-1.752.509-2.166-.111-.413-.62-.141-1.631.666-2.168.384-.28.863-.399 1.334-.332V6.619c0-.154.134-.252.226-.308L11.582 3zm.836 0v6.162c.574.03 1.14.16 1.668.387a2.225 2.225 0 0 0 1.656-.717 1.02 1.02 0 1 1 1.832-.803l.004.006a1.022 1.022 0 0 1-1.295 1.197c-.34.403-.792.698-1.297.85.34.263.641.576.891.928a1.04 1.04 0 0 1 .777.125c.768.486.568 1.657-.318 1.857-.886.2-1.574-.77-1.09-1.539.02-.03.042-.06.065-.09a3.598 3.598 0 0 0-1.436-1.166 4.142 4.142 0 0 0-1.457-.369v4.01c.855.06 1.256.493 1.555.834.227.256.356.39.578.402.323.018.568.008.806 0a5.44 5.44 0 0 1 .895.022c.94-.017 1.272-.226 1.605-.446a2.533 2.533 0 0 1 1.131-.463 1.027 1.027 0 0 1 .12-.263 1.04 1.04 0 0 1 .105-.137c.023-.025.047-.044.07-.066a4.775 4.775 0 0 1 0-2.405l-.012-.01a1.02 1.02 0 1 1 .692.272h-.057a4.288 4.288 0 0 0 0 1.877h.063a1.02 1.02 0 1 1-.545 1.883l-.047-.033a1 1 0 0 1-.352-.442 1.885 1.885 0 0 0-.814.354 3.03 3.03 0 0 1-.703.365c.757.555 1.772 1.6 2.199 2.299a1.03 1.03 0 0 1 .256-.033 1.02 1.02 0 1 1-.545 1.88l-.047-.03a1.017 1.017 0 0 1-.27-1.376.72.72 0 0 1 .051-.072c-.445-.775-2.026-2.28-2.46-2.387a4.037 4.037 0 0 0-1.31-.117c-.24.008-.513.018-.866 0-.515-.027-.783-.333-1.043-.629-.26-.296-.51-.56-1.055-.611V18.5a1.877 1.877 0 0 0 .426-.135.333.333 0 0 1 .058-.027c.56-.267 1.421-.91 2.096-2.447a1.02 1.02 0 0 1-.27-1.344 1.02 1.02 0 1 1 .915 1.54 6.273 6.273 0 0 1-1.432 2.136 1.785 1.785 0 0 1 .691.306.667.667 0 0 0 .37.168 3.31 3.31 0 0 0 .888-.222 1.02 1.02 0 0 1 1.787-.79v-.005a1.02 1.02 0 0 1-.773 1.683 1.022 1.022 0 0 1-.719-.287 3.935 3.935 0 0 1-1.168.287h-.05a1.313 1.313 0 0 1-.71-.275c-.262-.177-.51-.345-1.402-.12a2.098 2.098 0 0 1-.707.2V24l10.164-5.832V5.832zm4.154 4.904a.352.352 0 0 0-.197.639l.018.01c.163.1.378.053.484-.108v-.002a.352.352 0 0 0-.303-.539zm-4.99 1.928L7.082 9.5v2l4.5-2.668zm8.385.38a.352.352 0 0 0-.295.165v.002a.35.35 0 0 0 .096.473l.013.01a.357.357 0 0 0 .487-.108.352.352 0 0 0-.301-.541zM16.09 8.647a.352.352 0 0 0-.277.163.355.355 0 0 0 .296.54c.482 0 .463-.73-.02-.703zm3.877 2.477a.352.352 0 0 0-.295.164.35.35 0 0 0 .094.475l.015.01a.357.357 0 0 0 .485-.11.352.352 0 0 0-.3-.539zm-4.375 3.594a.352.352 0 0 0-.291.172.35.35 0 0 0-.04.265.352.352 0 1 0 .33-.437zm4.375.789a.352.352 0 0 0-.295.164v.002a.352.352 0 0 0 .094.473l.015.01a.357.357 0 0 0 .485-.108.352.352 0 0 0-.3-.54zm-2.803 2.488v.002a.347.347 0 0 0-.223.084.352.352 0 0 0 .23.62.347.347 0 0 0 .23-.085.348.348 0 0 0 .12-.24.353.353 0 0 0-.35-.38.347.347 0 0 0-.007 0Z',
  Discogs: 'M1.7422 11.982c0-5.6682 4.61-10.2782 10.2758-10.2782 1.8238 0 3.5372.48 5.0251 1.3175l.8135-1.4879C16.1768.588 14.2474.036 12.1908.0024h-.1944C5.4091.0144.072 5.3107 0 11.886v.1152c.0072 3.4389 1.4567 6.5345 3.7748 8.7207l1.1855-1.2814c-1.9798-1.8743-3.218-4.526-3.218-7.4585zM20.362 3.4053l-1.1543 1.2406c1.903 1.867 3.0885 4.4636 3.0885 7.3361 0 5.6658-4.61 10.2758-10.2758 10.2758-1.783 0-3.4605-.456-4.922-1.2575l-.8542 1.5214c1.7086.9384 3.6692 1.4735 5.7546 1.4759C18.6245 23.9976 24 18.6246 24 11.9988c-.0048-3.3717-1.399-6.4146-3.638-8.5935zM1.963 11.982c0 2.8701 1.2119 5.4619 3.146 7.2953l1.1808-1.2767c-1.591-1.5166-2.587-3.6524-2.587-6.0186 0-4.586 3.7293-8.3152 8.3152-8.3152 1.483 0 2.875.3912 4.082 1.0751l.8351-1.5262C15.481 2.395 13.8034 1.927 12.018 1.927 6.4746 1.9246 1.963 6.4362 1.963 11.982zm18.3702 0c0 4.586-3.7293 8.3152-8.3152 8.3152-1.4327 0-2.7837-.3648-3.962-1.0055l-.852 1.5166c1.4303.7823 3.0718 1.2287 4.814 1.2287 5.5434 0 10.055-4.5116 10.055-10.055 0-2.8077-1.1567-5.3467-3.0165-7.1729l-1.183 1.2743c1.519 1.507 2.4597 3.5924 2.4597 5.8986zm-1.9486 0c0 3.5109-2.8558 6.3642-6.3642 6.3642a6.3286 6.3286 0 01-3.0069-.756l-.8471 1.507c1.147.624 2.4597.9768 3.854.9768 4.4636 0 8.0944-3.6308 8.0944-8.0944 0-2.239-.9143-4.2692-2.3902-5.7378l-1.1783 1.267c1.1351 1.152 1.8383 2.731 1.8383 4.4732zm-14.4586 0c0 2.3014.9671 4.382 2.515 5.8578l1.1734-1.2695c-1.207-1.159-1.9606-2.786-1.9606-4.5883 0-3.5108 2.8557-6.3642 6.3642-6.3642 1.1423 0 2.215.3048 3.1437.8352l.8303-1.5167c-1.1759-.6647-2.5317-1.0487-3.974-1.0487-4.4612 0-8.092 3.6308-8.092 8.0944zm12.5292 0c0 2.4502-1.987 4.4372-4.4372 4.4372a4.4192 4.4192 0 01-2.0614-.5088l-.8351 1.4879a6.1135 6.1135 0 002.8965.727c3.3885 0 6.1434-2.7548 6.1434-6.1433 0-1.6774-.6767-3.1989-1.7686-4.3076l-1.1615 1.2503c.7559.7967 1.2239 1.8718 1.2239 3.0573zm-10.5806 0c0 1.7374.7247 3.3069 1.8886 4.4252L8.92 15.1569l.0144.0144c-.8351-.8063-1.3559-1.9366-1.3559-3.1869 0-2.4502 1.9846-4.4372 4.4372-4.4372.8087 0 1.5646.2184 2.2174.5976l.8207-1.4975a6.097 6.097 0 00-3.0381-.8063c-3.3837-.0048-6.141 2.7525-6.141 6.141zm6.681 0c0 .2952-.2424.5351-.5376.5351-.2952 0-.5375-.24-.5375-.5351 0-.2976.24-.5375.5375-.5375.2952 0 .5375.24.5375.5375zm-3.9405 0c0-1.879 1.5239-3.4029 3.4005-3.4029 1.879 0 3.4005 1.5215 3.4005 3.4029 0 1.879-1.5239 3.4005-3.4005 3.4005S8.6151 13.861 8.6151 11.982zm.1488 0c.0048 1.7974 1.4567 3.2493 3.2517 3.2517 1.795 0 3.254-1.4567 3.254-3.2517-.0023-1.7974-1.4566-3.2517-3.254-3.254-1.795 0-3.2517 1.4566-3.2517 3.254Z',
  iTunes: 'M23.994 6.124a9.23 9.23 0 00-.24-2.19c-.317-1.31-1.062-2.31-2.18-3.043a5.022 5.022 0 00-1.877-.726 10.496 10.496 0 00-1.564-.15c-.04-.003-.083-.01-.124-.013H5.986c-.152.01-.303.017-.455.026-.747.043-1.49.123-2.193.4-1.336.53-2.3 1.452-2.865 2.78-.192.448-.292.925-.363 1.408-.056.392-.088.785-.1 1.18 0 .032-.007.062-.01.093v12.223c.01.14.017.283.027.424.05.815.154 1.624.497 2.373.65 1.42 1.738 2.353 3.234 2.801.42.127.856.187 1.293.228.555.053 1.11.06 1.667.06h11.03a12.5 12.5 0 001.57-.1c.822-.106 1.596-.35 2.295-.81a5.046 5.046 0 001.88-2.207c.186-.42.293-.87.37-1.324.113-.675.138-1.358.137-2.04-.002-3.8 0-7.595-.003-11.393zm-6.423 3.99v5.712c0 .417-.058.827-.244 1.206-.29.59-.76.962-1.388 1.14-.35.1-.706.157-1.07.173-.95.045-1.773-.6-1.943-1.536a1.88 1.88 0 011.038-2.022c.323-.16.67-.25 1.018-.324.378-.082.758-.153 1.134-.24.274-.063.457-.23.51-.516a.904.904 0 00.02-.193c0-1.815 0-3.63-.002-5.443a.725.725 0 00-.026-.185c-.04-.15-.15-.243-.304-.234-.16.01-.318.035-.475.066-.76.15-1.52.303-2.28.456l-2.325.47-1.374.278c-.016.003-.032.01-.048.013-.277.077-.377.203-.39.49-.002.042 0 .086 0 .13-.002 2.602 0 5.204-.003 7.805 0 .42-.047.836-.215 1.227-.278.64-.77 1.04-1.434 1.233-.35.1-.71.16-1.075.172-.96.036-1.755-.6-1.92-1.544-.14-.812.23-1.685 1.154-2.075.357-.15.73-.232 1.108-.31.287-.06.575-.116.86-.177.383-.083.583-.323.6-.714v-.15c0-2.96 0-5.922.002-8.882 0-.123.013-.25.042-.37.07-.285.273-.448.546-.518.255-.066.515-.112.774-.165.733-.15 1.466-.296 2.2-.444l2.27-.46c.67-.134 1.34-.27 2.01-.403.22-.043.442-.088.663-.106.31-.025.523.17.554.482.008.073.012.148.012.223.002 1.91.002 3.822 0 5.732z',
};

function serviceIcon(service) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  const path = document.createElementNS(svg.namespaceURI, 'path');
  path.setAttribute('d', ICONS[service]);
  svg.append(path);
  return svg;
}

function iconLink(service, name, url, hint) {
  const a = link('', url);
  a.append(serviceIcon(service));
  a.className = 'service';
  a.title = hint ? `${name}\n${hint}` : name;
  a.setAttribute('aria-label', name);
  a.tabIndex = 0;
  a.onkeydown = (e) => { if (e.key === 'Enter') a.onclick(); };
  return a;
}

// --- tableau : tri et modifications en attente d'enregistrement
const COLUMNS = ['verified', 'mark', 'artist', 'track', 'title', 'album', 'label', 'catalog', 'genre', 'source'];
const EDITABLE = new Set(['artist', 'title', 'album', 'label', 'catalog', 'genre']);
const pending = new Map();                 // id de ligne -> {champ: nouvelle valeur}
let results = [], seen = '', sort = { key: '', direction: 1 }, drawn = '', editing = false, processing = false;
const collator = new Intl.Collator(undefined, { sensitivity: 'base', numeric: true });

function cellValue(result, key) {
  const edits = pending.get(result.id);
  if (edits && key in edits) return edits[key];
  if (key === 'verified') return result.verified ? '☑' : '☐';
  if (key === 'mark') {                    // vu : catalogue connu ; croix : à compléter
    if (result.busy) return '';
    if (result.status === 'pending') return '';
    return ['found', 'complete'].includes(result.status) && result.catalog ? '✓' : '✗';
  }
  if (key === 'source') {
    if (result.status === 'pending') return '';
    if (result.sources.length) return result.sources.map((s) => s.name).join(' · ');
    return result.status === 'found' ? '' : texts['gui.results.' + result.status];
  }
  if (key === 'track') {                     // « disque.piste/total »
    const [disc, discs] = numbers(result.disc), track = result.track || '';
    return track && (discs > 1 || disc > 1) ? `${disc}.${track}` : track;
  }
  return result[key];
}

// « 3/12 » -> [3, 12] ; 0 quand la valeur manque
function numbers(text) {
  const [n, total] = String(text || '').split('/').map((v) => parseInt(v, 10) || 0);
  return [n || 0, total || 0];
}

// les singles après les pistes de l'album : leur numéro appartient à une autre sortie
const position = (r) => (r.single ? 1e6 : 0) + numbers(r.disc)[0] * 1000 + numbers(r.track)[0];

// nombre de pistes annoncé par les tags, par disque ; les singles ne comptent pas
function trackTotals(members) {
  const discs = new Map();
  for (const r of members) {
    const total = numbers(r.track)[1];
    if (r.single || !total) continue;
    const disc = numbers(r.disc)[0] || 1;
    if (!discs.has(disc)) discs.set(disc, new Set());
    discs.get(disc).add(total);
  }
  return discs;
}

function badge(text, kind = '') {
  const span = document.createElement('span');
  span.className = 'badge ' + kind;
  span.textContent = text;
  return span;
}

function checkbox(checked, change) {
  const box = document.createElement('input');
  box.type = 'checkbox';
  box.checked = checked;
  box.setAttribute('aria-label', texts['gui.results.verified']);
  box.onchange = () => change(box.checked);
  return box;
}

function setVerified(ids, value) {
  pywebview.api.set_verified(ids, value, run);
}

// en-tête d'un album : nombre de titres, avancement, numéros de catalogue différents
function addGroupRow(members, visible) {
  const row = $('rows').insertRow();
  row.className = 'group';
  const done = members.filter((r) => r.verified).length;
  const box = row.insertCell();
  box.className = 'verified';
  const all = checkbox(done === members.length,
    (checked) => setVerified(visible.map((r) => r.id), checked));   // lignes affichées seulement
  all.indeterminate = done > 0 && done < members.length;
  box.append(all);
  const cell = row.insertCell();
  cell.colSpan = COLUMNS.length;              // toutes les colonnes restantes
  const name = document.createElement('b');
  // le titre sans « - Single » s'il existe dans le groupe
  name.textContent = cellValue(members.find((r) => !r.single) || members[0], 'album');
  const discs = trackTotals(members);
  const conflicts = [...discs.values()].filter((totals) => totals.size > 1);
  // « 7 sur 12 titres » seulement si le total est sans ambiguïté
  const expected = discs.size === 1 && !conflicts.length && !members.some((r) => r.single)
    ? ` ${texts['gui.results.of']} ${[...discs.values()][0].values().next().value}` : '';
  if (conflicts.length) {
    const totals = [...conflicts[0]].sort((a, b) => a - b).join(' / ');
    cell.dataset.editions = `${texts['gui.results.editions']} : ${totals}`;
  }
  cell.append(name, ` · ${members.length}${expected} ${texts['gui.results.tracks']} · ${done}/${members.length} ${texts['gui.results.verified_count']}`);
  const catalogs = members.map((r) => cellValue(r, 'catalog'));
  const distinct = [...new Set(catalogs.filter(Boolean))];
  if (distinct.length > 1)
    cell.append(badge(`${texts['gui.results.mixed_catalog']} : ${distinct.join(', ')}`, 'warn'));
  else if (distinct.length) cell.append(badge(distinct[0]));
  if (distinct.length && catalogs.some((c) => !c))
    cell.append(badge(texts['gui.results.partial_catalog'], 'warn'));
  if (cell.dataset.editions) cell.append(badge(cell.dataset.editions, 'warn'));
}

// état d'une ligne, dans l'ordre voulu au tri : en cours, à compléter, en attente, complet
const STATES = ['busy', 'todo', 'waiting', 'done'];
function stateOf(result) {
  if (result.busy) return 'busy';
  if (result.status === 'pending') return 'waiting';
  return cellValue(result, 'mark') === '✓' ? 'done' : 'todo';
}

function shown(result) {
  const wanted = $('filter').value;
  if (wanted === 'all' || pending.has(result.id)) return true;   // ne pas cacher une saisie
  return wanted === 'unverified' ? !result.verified : stateOf(result) === wanted;
}

// libellés et nombre de lignes de chaque choix
function labelFilter() {
  for (const option of $('filter').options) {
    const key = option.value;
    const count = results.filter((r) => key === 'all'
      || (key === 'unverified' ? !r.verified : stateOf(r) === key)).length;
    const label = `${texts['gui.filter.' + key]} (${count})`;
    if (option.textContent !== label) option.textContent = label;
  }
}

function setEdit(result, key, value) {
  const edits = pending.get(result.id) || {};
  if (value === result[key]) delete edits[key];
  else edits[key] = value;
  if (Object.keys(edits).length) pending.set(result.id, edits);
  else pending.delete(result.id);
}

function edit(cell, result, key) {
  if (editing) return;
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

// une icône par service consulté ; au survol, les données reprises de sa fiche
function showSources(cell, sources) {
  cell.textContent = cell.title = '';
  for (const source of sources) {
    const hint = source.fields.length
      ? texts['gui.results.source_used'] + ' ' + source.fields.map((f) => texts['gui.results.' + f]).join(', ')
      : texts['gui.results.source_checked'];
    const name = source.name === 'iTunes' ? 'Apple Music' : source.name;
    if (source.url && ICONS[source.name]) cell.append(iconLink(source.name, name, source.url, hint));
    else cell.append(name);
  }
}

function addRow(result) {
  const row = $('rows').insertRow();
  row.className = result.status;
  row.classList.toggle('working', Boolean(result.busy));
  row.classList.toggle('checked', result.verified);
  for (const key of COLUMNS) {
    const cell = row.insertCell();
    if (key === 'verified') {
      cell.className = 'verified';
      cell.append(checkbox(result.verified, (checked) => setVerified([result.id], checked)));
      continue;
    }
    const value = cellValue(result, key);
    cell.textContent = value;
    cell.title = value;
    if (key === 'track') cell.className = 'track';
    if (key === 'album' && result.single) cell.prepend(badge(texts['gui.results.single']));
    if (key === 'source' && result.status !== 'pending' && result.sources.length) {
      showSources(cell, result.sources);
    }
    if (key === 'mark') {
      cell.className = value === '✓' ? 'mark ok' : 'mark ko';
      cell.title = value ? texts['gui.results.' + (value === '✓' ? 'complete' : result.status === 'found'
        ? 'nocatalog' : result.status)] : '';
      if (result.busy) {
        cell.className = 'mark busy';
        cell.title = texts['gui.results.busy'];
        const spinner = document.createElement('i');
        spinner.setAttribute('role', 'img');
        spinner.setAttribute('aria-label', cell.title);
        spinner.style.setProperty('--spin', `-${performance.now() % 800}ms`);
        cell.append(spinner);
      }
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
  // pour chercher à la main : les services qui ne sont pas déjà cités dans « Source »
  const used = new Set(result.sources.map((s) => s.name));
  const others = row.insertCell();
  others.className = 'links';
  for (const [name, service, url] of [['Beatport', 'Beatport', result.beatport], ['Spotify', 'Spotify', result.spotify],
    ['MusicBrainz', 'MusicBrainz', result.musicbrainz], ['Discogs', 'Discogs', result.discogs],
    ['Apple Music', 'iTunes', result.itunes]]) {
    if (!used.has(service)) others.append(iconLink(service, name, url));
  }
}

function drawRows() {
  const ordered = results.filter(shown);
  if (sort.key) {
    const compare = sort.key === 'mark'
      ? (a, b) => STATES.indexOf(stateOf(a)) - STATES.indexOf(stateOf(b))
      : (a, b) => collator.compare(cellValue(a, sort.key), cellValue(b, sort.key));
    ordered.sort((a, b) => sort.direction * compare(a, b));
  }
  $('rows').textContent = '';
  if (!$('grouped').checked) { ordered.forEach(addRow); return; }
  const groups = new Map();                  // l'ordre du tri est conservé
  for (const result of ordered) {
    const key = result.group || `#${result.id}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(result);
  }
  for (const members of groups.values()) {
    if (!sort.key) members.sort((a, b) => position(a) - position(b));
    // l'en-tête résume tout l'album, même si le filtre cache certaines lignes
    const whole = members[0].group ? results.filter((r) => r.group === members[0].group) : members;
    if (whole.length > 1) addGroupRow(whole, members);
    for (const result of members) {
      addRow(result);
      if (whole.length > 1) $('rows').lastChild.classList.add('member');
    }
  }
}

function setupTable() {
  $('grouped').onchange = $('filter').onchange = () => { drawn = ''; drawRows(); };
  $('resume').onclick = () => pywebview.api.resume_session();
  let armed = 0;                             // deux clics : les marques « vérifié » sont effacées
  $('new-session').onclick = () => {
    const button = $('new-session');
    if (!armed) {
      button.textContent = texts['gui.session.confirm'];
      armed = setTimeout(() => { armed = 0; button.textContent = texts['gui.session.new']; }, 4000);
      return;
    }
    clearTimeout(armed);
    armed = 0;
    button.textContent = texts['gui.session.new'];
    pending.clear();
    pywebview.api.new_session();
  };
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
    seen = drawn = '';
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
  countRules();
}

const countRules = () => { $('rule-count').textContent = rules[tab].length; };

function trashIcon() {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  const path = document.createElementNS(svg.namespaceURI, 'path');
  path.setAttribute('d', 'M4 7h16M10 4h4M6 7l1 13h10l1-13M10 11v5M14 11v5');
  svg.append(path);
  return svg;
}

function addRuleRow(rule) {
  const row = document.createElement('div');
  row.className = 'rule';
  const mark = (className, text = '') => {
    const span = document.createElement('span');
    span.className = className;
    span.textContent = text;
    return span;
  };
  row.append(mark('number'));
  [0, 1].forEach((i) => {
    if (i) row.append(mark('arrow', '→'));
    const input = document.createElement('input');
    input.type = 'text';
    input.value = rule[i];
    input.oninput = () => { rule[i] = input.value; $('editor-message').textContent = ''; };
    row.append(input);
  });
  const remove = document.createElement('button');
  remove.className = 'trash';
  remove.title = texts['gui.genre_editor.buttons.delete'];
  remove.setAttribute('aria-label', remove.title);
  remove.append(trashIcon());
  remove.onclick = () => { rules[tab].splice(rules[tab].indexOf(rule), 1); row.remove(); countRules(); };
  row.append(remove);
  $('rules').append(row);
}

async function openEditor() {
  const data = await pywebview.api.get_genres();
  rules = data.rules || { genres: [], labels: [], artists: [] };
  $('editor-message').textContent = data.error || '';
  for (const id of ['editor-save', 'rule-import', 'rule-export-json', 'rule-export-xml'])
    $(id).disabled = Boolean(data.error);
  showTab('genres');
  $('editor').showModal();
}

function setupEditor() {
  $('genres').onclick = openEditor;
  $('editor-close').onclick = () => $('editor').close();
  $('editor-expand').onclick = () =>
    $('editor-expand').setAttribute('aria-pressed', $('editor').classList.toggle('full'));
  document.querySelectorAll('#tabs button').forEach((b) => { b.onclick = () => showTab(b.dataset.tab); });
  $('rule-add').onclick = () => {
    const rule = ['', ''];
    rules[tab].push(rule);
    addRuleRow(rule);
    countRules();
    $('rules').lastChild.querySelector('input').focus();     // fait défiler jusqu'à la nouvelle ligne
  };
  $('rule-import').onclick = async () => {
    const result = await pywebview.api.import_genres(rules);
    if (result.rules) { rules = result.rules; showTab(tab); }
    $('editor-message').textContent = result.error || result.message || '';
  };
  for (const format of ['json', 'xml'])
    $('rule-export-' + format).onclick = async () => {
      $('editor-message').textContent = await pywebview.api.export_genres(rules, format);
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
const musicbrainzKeys = () => ({ contact: $('mb-contact').value });
const fillDiscogs = (keys) => discogsInputs().forEach((input) => {
  if (input.dataset.key in keys) input.value = keys[input.dataset.key];
});

// œil des champs secrets : masqués par défaut, et de nouveau à chaque ouverture
function showSecret(button, visible) {
  button.previousElementSibling.type = visible ? 'text' : 'password';
  button.setAttribute('aria-pressed', visible);
  button.title = texts[visible ? 'gui.settings.hide_secret' : 'gui.settings.show_secret'];
  button.setAttribute('aria-label', button.title);
}

function addEye(input) {
  const box = document.createElement('span');
  box.className = 'secret';
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'eye';
  button.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7-10-7-10-7z"/><circle cx="12" cy="12" r="3"/><path class="slash" d="M4 20 20 4"/></svg>';
  input.replaceWith(box);
  box.append(input, button);
  button.onclick = () => showSecret(button, input.type === 'password');
}

function setupSettings() {
  document.querySelectorAll('#prefs input[type="password"]').forEach(addEye);
  $('settings').onclick = async () => {
    document.querySelectorAll('#prefs .eye').forEach((button) => showSecret(button, false));
    const saved = await pywebview.api.get_settings();
    fillDiscogs(saved.discogs);
    $('mb-contact').value = saved.musicbrainz.contact;
    $('prefs-message').textContent = '';
    document.querySelectorAll('.test span').forEach((s) => { s.textContent = ''; });
    $('prefs').showModal();
  };
  document.querySelectorAll('#prefs fieldset').forEach((box) => {
    box.querySelector('.run').onclick = async () => {
      const result = box.querySelector('.test span');
      result.textContent = texts['gui.settings.testing'];
      const error = await pywebview.api.test_service(box.dataset.service,
        box.dataset.service === 'musicbrainz' ? musicbrainzKeys() : discogsKeys());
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
    const error = await pywebview.api.save_settings(
      { discogs: discogsKeys(), musicbrainz: musicbrainzKeys() });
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

let wantedTheme = '';      // choix cliqué, pas encore confirmé par Python
function showTheme(theme) {
  if (document.documentElement.dataset.theme === theme) return;
  document.documentElement.dataset.theme = theme;
  $('theme').textContent = theme === 'dark' ? '☀' : '☾';
}

function render(state) {
  setView(state.view);
  for (const [name, value] of Object.entries(state.stats)) $('stat-' + name).textContent = value;
  if (state.theme === wantedTheme) wantedTheme = '';        // Python a enregistré le choix
  showTheme(wantedTheme || state.theme || (systemDark() ? 'dark' : 'light'));
  const busy = state.processing || state.connecting;

  for (const [name, value] of Object.entries(state.states)) {
    let pill = $('pill-' + name);
    if (!pill) {
      pill = document.createElement('button');
      pill.id = 'pill-' + name;
      pill.className = 'pill';
      pill.append(document.createElement('i'), document.createElement('span'), document.createElement('b'));
      pill.firstChild.after(serviceIcon({ musicbrainz: 'MusicBrainz', discogs: 'Discogs', itunes: 'iTunes' }[name]));
      pill.onclick = () => pywebview.api.toggle_service(name);
      $('pills').append(pill);
    }
    pill.style.setProperty('--state', `var(--${value})`);
    pill.children[2].textContent = { musicbrainz: 'MusicBrainz', discogs: 'Discogs', itunes: 'iTunes' }[name];
    pill.children[3].textContent = texts['gui.state.' + value];
    pill.disabled = busy;
  }

  if (state.log_base !== logBase) { logBase = state.log_base; $('log').textContent = ''; }
  state.log.forEach(addLog);
  logNext = state.log_next;
  if (state.run !== run) { run = state.run; pending.clear(); editing = false; drawn = ''; }
  if (state.results) { results = state.results; seen = `${state.run}:${state.revision}`; }
  processing = state.processing;
  const signature = `${run}:${state.revision}`;
  if (signature !== drawn && !editing) { drawn = signature; drawRows(); }

  $('empty').hidden = results.length > 0;
  $('session').hidden = !state.resume;
  if (state.resume) {
    $('session-text').textContent = `${texts['gui.session.found']} ${state.resume.directory} · `
      + `${state.resume.total} ${texts['gui.results.tracks']} · ${state.resume.verified} ${texts['gui.results.verified_count']}`;
  }
  $('verified-count').textContent = results.length
    ? `${results.filter((r) => r.verified).length}/${results.length} ${texts['gui.results.verified_count']}` : '';
  $('new-session').disabled = state.processing;
  labelFilter();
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
    const state = await pywebview.api.get_state(logNext, seen);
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
  $('theme').onclick = () => {
    wantedTheme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    showTheme(wantedTheme);      // la page change tout de suite, l'enregistrement suit
    pywebview.api.set_theme(wantedTheme);
  };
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
