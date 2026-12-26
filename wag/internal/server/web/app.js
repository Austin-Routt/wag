// WAG browser interface. Everything shown comes from the Go engine through
// the JSON API (/api/...): the browser renders the State and posts moves,
// which the engine validates and evaluates. No game logic lives here.
'use strict';

const $ = (sel, root = document) => root.querySelector(sel);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const short = (s, n = 90) => { s = String(s ?? ''); return s.length > n ? s.slice(0, n - 1) + '…' : s; };
// plain drops the URL of Markdown links, for one-line displays.
const plain = s => String(s ?? '').replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '$1');
// rich escapes text and turns Markdown links [text](url), as in Kialo claims, into links.
const rich = s => esc(s).replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');

let META = null;           // schemes, critical questions, modes
const SEATS = [['human', 'Human (this browser)'], ['llm', 'Language model (copy and paste)'],
  ['greedy', 'Rule bot: greedy'], ['random', 'Rule bot: random']];
// seatOptions: the seat kinds, with one per model profile the server offers
// (value model:NAME); a seat's value in the select.
const seatOptions = () => [...SEATS.slice(0, 2), ...(META.models || []).map(m => [`model:${m.name}`, `${m.name} (${m.provider} API)`]), ...SEATS.slice(2)];
const seatValue = x => x.kind === 'model' ? `model:${x.model}` : x.kind === 'claude' ? 'model:claude' : x.kind;
let SCHEME = {}, CQ = {};  // by ID
let G = null;              // the current game's State
const ui = {
  tab: 'play', gameId: null, focus: null, crumbs: [], openCQ: null, moderator: false, autoplay: true,
  open: new Set(), c: null, cKey: '', previewSeq: 0, setup: null, aiTimer: null, busy: false,
  view: 'dialogue',      // dialogue (the moves, in order) or board (one claim, its pros and cons)
  respond: null,         // the log entry whose questions are shown
  details: new Set(),    // log entries shown with their argument's parts
  flag: null,            // the log entry (or 'game') a note is being written on
  lastLog: 0,
};

// ---------------------------------------------------------------------------
// API
// ---------------------------------------------------------------------------
// Keys (the server's access.go): a page on another computer, opened from a
// link the owner shared (#game=ID&key=KEY), sends that game's key with its
// requests. The key is kept for this tab only, and leaves the address bar.
const KEYS = {};
function rememberKey(id, key) { KEYS[id] = key; try { sessionStorage.setItem('wag-key-' + id, key); } catch (e) { /* kept in memory */ } }
function keyFor(id) {
  if (!id) return '';
  if (KEYS[id]) return KEYS[id];
  try { return sessionStorage.getItem('wag-key-' + id) || ''; } catch (e) { return ''; }
}
function keyHeader(path) {
  const m = path.match(/^\/api\/games\/(\w+)/);
  const k = keyFor(m ? m[1] : ui.gameId);
  return k ? { 'X-WAG-Key': k } : {};
}
async function api(path, body, raw) {
  const headers = keyHeader(path);
  const opt = body === undefined ? { headers } : { method: 'POST', headers: { ...headers, 'Content-Type': 'application/json' }, body: raw ? body : JSON.stringify(body) };
  const r = await fetch(path, opt);
  const j = await r.json().catch(() => ({ error: r.statusText }));
  if (!r.ok) throw Object.assign(new Error(j.error || r.statusText), { body: j });
  return j;
}
function toast(msg, ms = 3500) {
  const t = $('#toast'); t.textContent = msg; t.hidden = false;
  clearTimeout(toast.t); toast.t = setTimeout(() => (t.hidden = true), ms);
}

// ---------------------------------------------------------------------------
// Start
// ---------------------------------------------------------------------------
async function init() {
  META = await api('/api/meta');
  for (const s of META.schemes) SCHEME[s.id] = s;
  for (const q of META.cqs) CQ[q.id] = q;
  $('#tabs').addEventListener('click', e => {
    const b = e.target.closest('button[data-tab]'); if (!b) return;
    ui.tab = b.dataset.tab;
    for (const x of $('#tabs').children) x.classList.toggle('active', x === b);
    render();
  });
  const m = location.hash.match(/game=(\w+)/);
  const k = location.hash.match(/[#&]key=([A-Za-z0-9]+)/);
  if (m && k) rememberKey(m[1], k[1]);
  if (m) await loadGame(m[1]);
  render();
  setInterval(poll, 1500);
}

async function loadGame(id) {
  try {
    const st = await api('/api/games/' + id);
    ui.gameId = id; ui.role = null; setState(st);
  } catch (e) { toast(e.message); ui.gameId = null; G = null; }
}

// whoAmI asks the server who this page is in the game: the owner (this
// computer), the moderator, or a seat (a key from another computer).
async function whoAmI() {
  const id = G && G.id;
  try {
    const r = await api(`/api/games/${id}/role`);
    if (!G || G.id !== id) return;
    ui.role = r;
    if (r.role === 'moderator') ui.moderator = true;
    if (r.role === 'seat') ui.moderator = false;
    renderGamebar(); if (ui.tab === 'play') renderPlay();
  } catch (e) { /* the state's own request said what is wrong */ }
}
const remoteRole = () => ui.role && ui.role.role !== 'owner';

function setState(st) {
  for (const k of ['roots', 'questions', 'log', 'players']) st[k] = st[k] || [];
  const firstLoad = !G || G.id !== st.id;
  G = st;
  location.hash = 'game=' + G.id;
  if (firstLoad || !ui.role) { ui.role = null; whoAmI(); }
  if (firstLoad) { ui.focus = G.roots[0] || Object.keys(G.statements)[0] || null; ui.crumbs = ui.focus ? [ui.focus] : []; ui.c = null; }
  if (ui.focus && !G.statements[ui.focus]) ui.focus = G.roots[0] || null;
  if (!ui.focus && G.roots.length) { ui.focus = G.roots[0]; ui.crumbs = [ui.focus]; }
  const key = [G.id, G.round, G.active, G.log.length, !!G.pending, G.over].join('|');
  if (key !== ui.cKey) { ui.cKey = key; ui.c = null; ui.manual = false; }
  renderGamebar();
  if (ui.tab === 'play') renderPlay();
  scheduleAI();
}

async function poll() {
  if (!G || ui.busy) return;
  try {
    const st = await api(`/api/games/${G.id}?since=${G.version}`);
    if (!st.unchanged) setState(st);
  } catch (e) { /* the server may be restarting */ }
}

function scheduleAI() {
  clearTimeout(ui.aiTimer);
  if (!G || G.over || G.inspect || G.pending || !G.active_ai || !ui.autoplay || G.thinking) return;
  if (G.unsaved && G.active_ai === 'model') return; // the model waits until the game is saved
  ui.aiTimer = setTimeout(aiStep, G.active_ai === 'model' ? 300 : 900);
}
async function aiStep() {
  if (!G || ui.busy || G.thinking) return;
  ui.busy = G.active_ai !== 'model'; // a model's move takes a while: keep polling meanwhile
  if (G.active_ai === 'model') { G.thinking = true; renderPlay(); }
  try { const r = await api(`/api/games/${G.id}/ai`, {}); setState(r.state); }
  catch (e) {
    // A turn that failed is not tried again by itself: a failing model would
    // be asked again and again. "Let it move now" tries once more.
    ui.autoplay = false;
    toast(e.message + ' Automatic play is paused: “Let it move now” tries again.', 10000);
    poll();
  }
  finally { ui.busy = false; }
}

// ---------------------------------------------------------------------------
// Top-level render
// ---------------------------------------------------------------------------
function render() {
  renderGamebar();
  if (ui.tab === 'nascq') return renderNASCQ();
  if (ui.tab === 'rules') return renderRules();
  if (ui.tab === 'models') return renderModels();
  if (ui.tab === 'annotate') return renderAnnotate();
  if (!G) return renderSetup();
  renderPlay();
}

// pointsNote says, in a claim game, that its points do not decide it
// (docs/game-rules.md §4): the claim's label decides which side wins a
// debate, unless a player forfeits (§5), and is a solo game's or an
// inquiry's result; points only name the winning side's player with the most
// points. '' in a game played on points.
function pointsNote() {
  if (!G || G.config.objective !== 'claim') return '';
  if (G.config.mode === 'inquiry' || G.players.length < 2) return 'Points do not decide this game: its result is the claim’s label.';
  return 'Points do not decide this game: the claim’s label when it ends decides which side wins, unless a player forfeits' +
    (G.players.length > 2 ? '; points only name the winning side’s player with the most points.' : '.');
}

function renderGamebar() {
  const bar = $('#gamebar');
  if (!G) { bar.innerHTML = ''; return; }
  const pts = pointsNote();
  const players = G.players.map(p => {
    const cls = ['pill', p.id === G.active && !G.over ? 'active' : '', p.side].join(' ');
    const kind = p.kind === 'human' ? '' : ` <span class="muted">(${esc({ llm: 'language model', claude: 'Claude', model: p.model, greedy: 'rule bot', random: 'rule bot' }[p.kind] || p.kind)})</span>`;
    return `<span class="${cls}" title="${esc([p.side, pts && `${p.score.toFixed(1)} points. ${pts}`].filter(Boolean).join(' · '))}">${esc(p.id)}${kind} <b>${p.score.toFixed(1)}</b>${p.resigned ? ' ✗' : ''}</span>`;
  }).join('');
  const verdict = G.config.objective === 'claim'
    ? `<span class="pill">Claim <span class="lbl ${(G.verdict || 'out').toLowerCase()}">${esc(G.verdict || 'Out')}</span></span>
       <span class="pill small ptsnote" title="${esc(pts)}">points do not decide</span>` : '';
  const role = ui.role || { role: 'owner' };
  const mod = G.config.moderated && role.role === 'owner' ? `<label class="inline small"><input type="checkbox" id="modtoggle" ${ui.moderator ? 'checked' : ''}> I am the moderator</label>` : '';
  const you = role.role === 'seat' ? `<span class="pill" title="This page plays with the key its owner shared">You: ${esc(role.seat)}</span>`
    : role.role === 'moderator' ? '<span class="pill" title="This page plays with the key its owner shared">You: the moderator</span>' : '';
  // Downloads send the key when the page has one; plain links do not.
  const dl = (what, label, tip) => keyFor(G.id) ? `<button class="small link" data-dl="${what}" title="${tip}">${label}</button>`
    : `<a class="small" href="/api/games/${G.id}/${what}" target="_blank" title="${tip}">${label}</a>`;
  const saved = G.save_error ? `<span class="warn small" title="${esc(G.save_error)}">Not saved: ${esc(short(G.save_error, 70))}. Model seats wait.</span> <button class="small" id="savenow">Save now</button>`
    : G.unsaved ? '<span class="warn small">Not saved: the model seats wait until the owner saves the game.</span>'
    : G.saved_rel ? `<button class="small ghost" data-open="${esc(G.saved_rel)}" title="Saved after every move in ${esc(G.saved_to)}: trace.jsonl and export.json. Click to open the folder.">Saved ✓</button>`
    : role.role === 'owner' ? '<button class="small" id="savenow" title="Save this game and keep saving later moves, including human and pasted chatbot seats">Save game</button>' : '';
  const views = ui.tab === 'play' ? `<span class="seg small viewseg">${[['dialogue', 'Dialogue'], ['board', 'Board']].map(([k, l]) => `<button data-view="${k}" class="${ui.view === k ? 'on' : ''}" title="${k === 'dialogue' ? 'The moves in order, each with what it answers and what it changed' : 'One claim at a time, with the arguments for and against it'}">${l}</button>`).join('')}</span>` : '';
  bar.innerHTML = `${views}
    <span class="pill" title="${esc(G.title)}">${esc(short(G.title, 38))}</span>
    <span class="pill">${esc(G.config.mode)} · round ${G.round}${G.config.max_rounds ? ' / ' + G.config.max_rounds : ''}</span>
    ${players}${verdict}${mod}${you}
    <button class="small" id="gamenote" title="Write a note on the game: it goes into the export">Note</button>
    <button class="small" id="newgame">New game</button>
    ${dl('export', 'Export', 'Download the game as JSON: moves, notes, what you tried, and the build')}
    ${dl('traces', 'Traces', "Download the game's trace file (wag-trace/2): every model call with the whole conversation, every decision, the reasons given, predictions checked, alternatives tried")}
    ${role.role === 'owner' && ui.role ? '<button class="small" id="share" title="Links for other computers: one for each seat a person plays, and one for the moderator">Share</button>' : ''}
    ${saved}`;
  const vs = bar.querySelector('.viewseg'); if (vs) vs.onclick = e => { const b = e.target.closest('[data-view]'); if (b) { ui.view = b.dataset.view; renderGamebar(); renderPlay(); } };
  $('#gamenote').onclick = () => { ui.view = 'dialogue'; ui.flag = 'game'; renderGamebar(); renderPlay(); };
  $('#newgame').onclick = () => { G = null; ui.gameId = null; location.hash = ''; ui.tab = 'play'; render(); };
  const mt = $('#modtoggle'); if (mt) mt.onchange = () => { ui.moderator = mt.checked; renderPlay(); };
  const sv = $('#savenow'); if (sv) sv.onclick = async () => {
    try { const r = await api(`/api/games/${G.id}/save`, {}); setState(r.state); toast('Saved.'); } catch (e) { toast(e.message, 8000); }
  };
  const sh = $('#share'); if (sh) sh.onclick = share;
  for (const b of bar.querySelectorAll('[data-dl]')) b.onclick = () => download(`/api/games/${G.id}/${b.dataset.dl}`, `wag-game-${G.id}-${b.dataset.dl}.${b.dataset.dl === 'traces' ? 'jsonl' : 'json'}`);
}

// download saves what a path returns, sending the page's key.
async function download(path, name) {
  try {
    const r = await fetch(path, { headers: keyHeader(path) });
    if (!r.ok) { const j = await r.json().catch(() => ({})); throw new Error(j.error || r.statusText); }
    const url = URL.createObjectURL(await r.blob());
    const a = document.createElement('a'); a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch (e) { toast(e.message, 6000); }
}

// share shows the owner a link for each seat a person plays and for the
// moderator. A link is the game's page with its key; whoever opens it acts
// in the game as that seat, or as the moderator.
async function share() {
  let k;
  try { k = await api(`/api/games/${G.id}/keys`); } catch (e) { return toast(e.message, 6000); }
  const old = $('#sharebox'); if (old) old.remove();
  const box = document.createElement('div'); box.id = 'sharebox'; box.className = 'panel sharebox';
  const rows = [...k.seats.map(x => [x.name, x.key]), ...(G.config.moderated ? [['the moderator', k.moderator]] : [])];
  const draw = host => {
    const link = key => `${location.protocol}//${host}/#game=${G.id}&key=${key}`;
    box.querySelector('#sharelinks').innerHTML = rows.length ? rows.map(([who, key]) => `<li><b>${esc(who)}</b>: <input class="mono small" readonly value="${esc(link(key))}" onclick="this.select()"></li>`).join('')
      : '<li class="muted">No seat here is played by a person.</li>';
  };
  box.innerHTML = `<h2>Share the game</h2>
    <p class="small">Each link lets whoever opens it act in this game: a seat's link moves for that seat on its turn; the moderator's link moderates. Anyone with a link can read the game. On this computer no link is needed.</p>
    <p class="small">Another computer reaches this one only if the server listens on the network (<span class="mono">--addr 0.0.0.0:8080</span>), at this computer's address there: <input id="sharehost" class="small" value="${esc(ui.shareHost || location.host)}"></p>
    <p class="small muted">The keys travel unencrypted over plain HTTP: use a network you trust.</p>
    <ul id="sharelinks"></ul><p><button class="small" id="shareclose">Close</button></p>`;
  document.body.appendChild(box);
  draw(ui.shareHost || location.host);
  box.querySelector('#sharehost').oninput = e => { ui.shareHost = e.target.value.trim() || location.host; draw(ui.shareHost); };
  box.querySelector('#shareclose').onclick = () => box.remove();
}

// ---------------------------------------------------------------------------
// Setup
// ---------------------------------------------------------------------------
function renderSetup() {
  const s = ui.setup || (ui.setup = {
    mode: 'debate', seats: [{ name: 'Alice', kind: 'human' }, { name: 'Bob', kind: 'greedy' }],
    allow_other: true, any_premise: true, moderated: false, require_evidence: false, title: '', claim: '', standard: 'PE', context: 'everyday',
    scoring: '', max_rounds: '', answer_within: '', target: '', agent: '', situation: '', caseText: '', caseName: '',
  });
  const modes = META.modes.map(m => `<div class="mode ${m.Name === s.mode ? 'on' : ''}" data-mode="${m.Name}"><b>${esc(m.Name)}</b><span class="small muted">${esc(m.Description)}</span></div>`).join('');
  const seats = s.seats.map((x, i) => `<div class="seat">
      <input type="text" data-seat="${i}" data-f="name" value="${esc(x.name)}" placeholder="Name">
      <select data-seat="${i}" data-f="kind">${seatOptions().map(([k, l]) => `<option value="${esc(k)}" ${seatValue(x) === k ? 'selected' : ''}>${esc(l)}</option>`).join('')}</select>
      <button class="small" data-del="${i}" title="Remove">✕</button></div>`).join('');
  $('#main').innerHTML = `<div class="setup">
    <div class="panel"><h2>New game</h2>
      <h3>Mode</h3><div class="modes">${modes}</div>
      <div class="grid2">
        <div><h3>Players</h3><div class="seats">${seats}</div>
          <button class="small" id="addseat" ${s.mode === 'solo' ? 'disabled' : ''}>Add a player</button>
          <p class="small muted">Debates: even seats argue for the claim (pro), odd seats against it (con). Human seats play in this browser; other tabs can watch or moderate.</p>
          <p class="small muted"><b>Language model</b>: you copy the seat's prompt into any chatbot and paste its reply back. <b>Rule bots</b> play legal moves with placeholder words: they test the rules, they do not understand the topic.${(META.models || []).length ? ` <b>Model seats</b> (${(META.models).map(m => esc(m.name + ': ' + m.model)).join(', ')}) play through their provider's API, with the same prompt a language-model seat gets; calls may cost credits, and every call is in the game's traces.` : ' To have a model play, add it as a player in the <b>Models</b> tab (choose the service, paste your key, pick a model).'}</p></div>
        <div><h3>Context</h3>
          <select id="o_ctx">${(META.contexts || []).map(c => `<option value="${esc(c.id)}" ${s.context === c.id ? 'selected' : ''}>${esc(c.name)}</option>`).join('')}</select>
          <p class="small muted" id="ctxdesc">${esc(((META.contexts || []).find(c => c.id === s.context) || {}).description || '')}</p>
          ${weightsEditor(s)}
          <h3>Options</h3>
          <label class="inline"><input type="checkbox" id="o_other" ${s.allow_other ? 'checked' : ''}> Allow the “Other” scheme (your own premises and conclusion)</label>
          <label class="inline"><input type="checkbox" id="o_anyp" ${s.any_premise ? 'checked' : ''}> Any premise can be questioned (not only those a scheme's critical questions are about)</label>
          ${META.extended ? `<label class="inline"><input type="checkbox" id="o_ext" ${s.extended ? 'checked' : ''}> Also the extended schemes: the walton.yml schemes the game does not play, generated with their critical questions, not yet verified</label>` : ''}
          <label class="inline"><input type="checkbox" id="o_mod" ${s.moderated ? 'checked' : ''}> Moderator: every move waits for approval</label>
          <label class="inline"><input type="checkbox" id="o_ev" ${s.require_evidence ? 'checked' : ''}> Require sources for schemes that need evidence</label>
          <div class="grid2">
            <div><label>Claim (debates; empty: pro's first argument states it). A recommendation is argued with every recommendation scheme only as a formula; a sentence only with the schemes that conclude any statement</label><input type="text" id="o_claim" value="${esc(s.claim)}" placeholder="e.g. should_be_performed(tax_meat), or a sentence: Eating less meat lowers emissions."></div>
            <div><label>Proof standard of the claim</label><select id="o_std">${['PE', 'CCE', 'BRD'].map(x => `<option ${s.standard === x ? 'selected' : ''}>${x}</option>`).join('')}</select></div>
          </div>
          <div id="o_claimhint">${claimHintHTML(s)}</div>
          <div class="grid3">
            <div><label>Max rounds (blank: mode's)</label><input type="number" id="o_rounds" min="0" value="${esc(s.max_rounds)}"></div>
            <div><label>Answer questions within (turns)</label><input type="number" id="o_within" min="0" value="${esc(s.answer_within)}"></div>
            <div><label>Scoring</label><select id="o_scoring"><option value="">mode's</option><option value="move" ${s.scoring === 'move' ? 'selected' : ''}>once per move</option><option value="live" ${s.scoring === 'live' ? 'selected' : ''}>live</option></select></div>
          </div>
          <label>Title</label><input type="text" id="o_title" value="${esc(s.title)}" placeholder="WAG — ${esc(s.mode)}">
          <h3>Who decides</h3>
          <div class="grid2">
            <div><label>The agent who decides</label><input type="text" id="o_agent" value="${esc(s.agent)}" placeholder="decider" ${s.caseText ? 'disabled' : ''}></div>
            <div><label>The situation compared</label><input type="text" id="o_situation" value="${esc(s.situation)}" placeholder="the present one" ${s.caseText ? 'disabled' : ''}></div>
          </div>
          <label>Or a case record (wag-case/1): its agent, actions and situation</label><input type="file" id="o_case" accept=".json,application/json">
          ${s.caseName ? `<p class="small">Case record: <b>${esc(s.caseName)}</b> <button class="small" id="o_nocase">Remove</button></p>` : ''}
          <p class="small muted">A recommendation (“A should be done”) is addressed to the agent: the actions argued about are the agent's, and a move that first names an action declares it.</p>
        </div>
      </div>
      <p><button class="primary" id="start">Start the game</button></p>
    </div>
    <div class="grid2" style="margin-top:12px">
      <div class="panel"><h2>Import a Kialo discussion</h2>
        <p class="small muted">A captured discussion (<span class="mono">data/&lt;id&gt;/graph.json</span> of the Kialo research visualizer) becomes a debate on its thesis: every pro and con is an argument of the “Other” scheme, weighted by its impact votes, ready to be questioned, answered and re-classified.</p>
        <div id="kialolist" class="small muted">${META.kialo ? 'Loading…' : 'Start the server with <span class="mono">--kialo-dir</span> to list captured discussions here, or choose a graph.json:'}</div>
        <label>graph.json</label><input type="file" id="kfile" accept=".json,application/json">
        <label>Depth limit (0: everything)</label><input type="number" id="kdepth" value="0" min="0">
        <p><button id="kimport">Import the file</button></p>
      </div>
      <div class="panel"><h2>Games on this server</h2><ul class="games" id="gamelist"><li class="muted">Loading…</li></ul>
        <div id="savedgames" hidden><h3>Saved in your data folder</h3>
          <p class="small muted">A game with a model seat is saved here after every change. <b>Resume</b> goes on with it, its record included: a reply the model gave that the game had not played yet is played, not asked for again.</p>
          <ul class="games" id="savedlist"></ul></div>
        <h3>Load an exported game</h3>
        <p class="small muted">A file saved with <b>Export</b>: the game is replayed move by move, so you can look at it again or play on.</p>
        <input type="file" id="lfile" accept=".json,application/json"> <button id="lload">Load</button></div>
    </div></div>`;
  $('#main').onclick = e => {
    const m = e.target.closest('[data-mode]');
    if (m) { s.mode = m.dataset.mode; if (s.mode === 'solo') s.seats = s.seats.slice(0, 1); renderSetup(); }
    const d = e.target.closest('[data-del]');
    if (d && s.seats.length > 1) { s.seats.splice(+d.dataset.del, 1); renderSetup(); }
  };
  $('#main').oninput = e => {
    const t = e.target;
    if (t.dataset.seat !== undefined) {
      const seat = s.seats[+t.dataset.seat];
      if (t.dataset.f === 'kind' && t.value.startsWith('model:')) { seat.kind = 'model'; seat.model = t.value.slice(6); }
      else { seat[t.dataset.f] = t.value; if (t.dataset.f === 'kind') delete seat.model; }
    }
  };
  $('#main').onchange = $('#main').oninput;
  const keepForm = () => { s.allow_other = $('#o_other').checked; s.any_premise = $('#o_anyp').checked; s.claim = $('#o_claim').value; s.title = $('#o_title').value; if ($('#o_ext')) s.extended = $('#o_ext').checked; };
  const useContext = c => {
    s.context = c.id; s.standard = c.standard || 'PE'; s.require_evidence = !!c.require_evidence; s.moderated = !!c.moderated;
    s.weights = contextWeights(c);
  };
  const ctx = $('#o_ctx');
  if (ctx) ctx.onchange = () => {
    const c = (META.contexts || []).find(x => x.id === ctx.value); if (!c) return;
    useContext(c); keepForm(); renderSetup();
  };
  $('#wtable').oninput = e => { const t = e.target.closest('[data-w]'); if (t) { s.weights[t.dataset.w] = +t.value; $('#wstate').textContent = weightsState(s); } };
  $('#wreset').onclick = () => { const c = (META.contexts || []).find(x => x.id === s.context); if (c) { s.weights = contextWeights(c); keepForm(); renderSetup(); } };
  $('#wsave').onclick = () => {
    const name = prompt('Name of the preset (e.g. "Medical ethics board")', ''); if (!name) return;
    const id = name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'preset';
    const preset = { id, name, description: prompt('Describe the audience and the discussion it suits (optional)', '') || '', standard: $('#o_std').value,
      require_evidence: $('#o_ev').checked, moderated: $('#o_mod').checked, weights: { ...s.weights } };
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([JSON.stringify(preset, null, 2)], { type: 'application/json' }));
    a.download = `wag-preset-${id}.json`; a.click(); URL.revokeObjectURL(a.href);
    toast('Saved. Load it here, or start the server with --contexts on the file to offer it to everyone.', 7000);
  };
  $('#wload').onchange = async e => {
    const f = e.target.files[0]; if (!f) return;
    try {
      const j = JSON.parse(await f.text());
      const list = Array.isArray(j.contexts) ? j.contexts : [j];
      for (const c of list) {
        if (!c.id || typeof c.weights !== 'object') throw new Error('not a preset: it needs an id and weights');
        for (const [k, v] of Object.entries(c.weights)) if (!(v > 0 && v <= 1)) throw new Error(`${c.id}: ${k} weighs ${v} (want 0 < w <= 1)`);
        c.local = !(META.contexts || []).some(x => x.id === c.id && !x.local);
        META.contexts = [...(META.contexts || []).filter(x => x.id !== c.id), c];
      }
      useContext(list[0]); keepForm(); renderSetup(); toast(`Loaded ${list.length} preset(s).`);
    } catch (err) { toast(err.message, 7000); }
  };
  $('#addseat').onclick = () => { s.seats.push({ name: `Player${s.seats.length + 1}`, kind: 'human' }); renderSetup(); };
  $('#o_case').onchange = async e => {
    const f = e.target.files[0]; if (!f) return;
    s.caseText = await f.text(); s.caseName = f.name; keepForm(); renderSetup();
  };
  const nocase = $('#o_nocase'); if (nocase) nocase.onclick = () => { s.caseText = ''; s.caseName = ''; keepForm(); renderSetup(); };
  // The claim's hint follows what is typed (a sentence that recommends is
  // offered its formula), and the form keeps the claim and the agent typed.
  $('#o_claim').addEventListener('input', () => { s.claim = $('#o_claim').value; s.claimMadeFormula = ''; drawClaimHint(s); });
  $('#o_agent').addEventListener('input', () => { s.agent = $('#o_agent').value; drawClaimHint(s); });
  wireClaimHint(s);
  $('#start').onclick = async () => {
    const num = id => { const v = $(id).value.trim(); return v === '' ? undefined : +v; };
    s.allow_other = $('#o_other').checked; s.any_premise = $('#o_anyp').checked; s.moderated = $('#o_mod').checked; s.require_evidence = $('#o_ev').checked;
    s.extended = !!($('#o_ext') && $('#o_ext').checked);
    s.claim = $('#o_claim').value; s.standard = $('#o_std').value; s.title = $('#o_title').value; s.claimMadeFormula = '';
    s.max_rounds = $('#o_rounds').value; s.answer_within = $('#o_within').value; s.scoring = $('#o_scoring').value;
    s.agent = $('#o_agent').value; s.situation = $('#o_situation').value;
    const known = (META.contexts || []).find(c => c.id === s.context && !c.local);
    const req = {
      title: s.title, mode: s.mode, seats: s.seats, allow_other: s.allow_other, any_premise: s.any_premise, moderated: s.moderated, extended: s.extended || undefined,
      context: known ? s.context : undefined, weights: { ...s.weights },
      require_evidence: s.require_evidence, claim: s.claim, standard: s.standard, scoring: s.scoring || undefined,
      max_rounds: num('#o_rounds'), answer_within: num('#o_within'),
    };
    // The game's profile (D094 (b)): the case record's, or the agent and
    // situation typed here; neither, the server's default.
    try {
      if (s.caseText) req.case = JSON.parse(s.caseText);
      else if (s.agent.trim() || s.situation.trim()) {
        const agent = s.agent.trim() || 'decider';
        req.profile = { agent, actors: [{ id: agent }], situation: s.situation.trim() || 'the present one' };
      }
    } catch (e) { return toast('The case record is not JSON: ' + e.message); }
    try { const st = await api('/api/games', req); ui.gameId = st.id; G = null; setState(st); ui.moderator = s.moderated; render(); }
    catch (e) { toast(e.message); }
  };
  $('#lload').onclick = async () => {
    const f = $('#lfile').files[0]; if (!f) return toast('Choose an exported game first.');
    const text = await f.text();
    const open = async inspect => {
      const st = await api('/api/load' + (inspect ? '?inspect=1' : ''), text, true); G = null; setState(st);
      toast(`Loaded “${st.title}”: ${st.log.length} moves replayed${inspect ? ', read-only' : ''}${st.legacy ? ', a legacy record (its export names no scheme data)' : ''}.`); render();
    };
    try { await open(false); }
    catch (e) {
      // A game played with other scheme data: it can still be looked at.
      if (!(e.body && e.body.inspect && confirm(e.message + '\n\nOpen it read-only, with this server\'s data?'))) return toast(e.message, 8000);
      try { await open(true); } catch (e2) { toast(e2.message, 8000); }
    }
  };
  $('#kimport').onclick = async () => {
    const f = $('#kfile').files[0]; if (!f) return toast('Choose a graph.json first.');
    toast('Importing…', 10000);
    try { const r = await api('/api/kialo/import?depth=' + (+$('#kdepth').value || 0), await f.text(), true); afterImport(r); }
    catch (e) { toast(e.message); }
  };
  api('/api/games').then(list => {
    if (!$('#gamelist')) return;
    $('#gamelist').innerHTML = (list || []).map(g => `<li><a href="#game=${g.ID}" data-load="${g.ID}">${esc(g.Title)}</a> <span class="muted small">${esc(g.Mode)} · round ${g.Round}${g.Over ? ' · over' : ''}</span></li>`).join('') || '<li class="muted">None yet.</li>';
    $('#gamelist').onclick = async e => { const a = e.target.closest('[data-load]'); if (!a) return; e.preventDefault(); await loadGame(a.dataset.load); render(); };
  }).catch(() => { /* the server may be restarting */ });
  // The data folder's games, on this computer only (another gets no list).
  api('/api/store').then(st => {
    const games = ((st && st.games) || []).filter(g => (g.files || []).includes('trace.jsonl') && (g.files || []).includes('export.json'));
    if (!games.length || !$('#savedlist')) return;
    $('#savedgames').hidden = false;
    $('#savedlist').innerHTML = games.map(g => `<li><button class="small" data-resume="${esc(g.path)}">Resume</button> <span class="mono small">${esc(g.title)}</span> <span class="muted small">saved ${esc(new Date(g.modified).toLocaleString())}</span></li>`).join('');
    $('#savedlist').onclick = async e => {
      const b = e.target.closest('[data-resume]'); if (!b) return;
      try { const r = await api('/api/store/resume', { path: b.dataset.resume }); await loadGame(r.id); render(); }
      catch (err) { toast(err.message, 10000); }
    };
  }).catch(() => { /* not this computer, or no data folder */ });
  // Another computer gets no list: discussions are imported where the server runs.
  if (META.kialo) api('/api/kialo').catch(e => { const k = $('#kialolist'); if (k) k.textContent = e.message; return null; }).then(list => {
    if (!list) return;
    if (!$('#kialolist')) return;
    $('#kialolist').innerHTML = list.length ? '<ul>' + list.map(d => `<li><button class="link" data-k="${esc(d.id)}">${esc(d.title)}</button> <span class="muted">(${(d.size / 1e6).toFixed(1)} MB)</span></li>`).join('') + '</ul>' : 'No graph.json found.';
    $('#kialolist').onclick = async e => {
      const b = e.target.closest('[data-k]'); if (!b) return;
      toast('Importing…', 10000);
      try { afterImport(await api(`/api/kialo/import?id=${encodeURIComponent(b.dataset.k)}&depth=${+$('#kdepth').value || 0}`, {})); }
      catch (err) { toast(err.message); }
    };
  });
}
// contextWeights are the weight of every scheme under a context preset: its
// own, its "*", or the scheme's default.
function contextWeights(c) {
  const w = {};
  for (const sc of META.schemes.filter(x => !x.extended)) w[sc.id] = (c.weights || {})[sc.id] ?? (c.weights || {})['*'] ?? sc.base_weight;
  return w;
}
function weightsState(s) {
  const c = (META.contexts || []).find(x => x.id === s.context);
  const base = c ? contextWeights(c) : {};
  const changed = Object.keys(s.weights).filter(k => Math.abs(s.weights[k] - base[k]) > 1e-9).length;
  return changed ? `${changed} changed from the preset` : 'as the preset sets them';
}
// weightsEditor lets the players set how much each scheme weighs for this
// game, starting from the context preset, and save or load presets.
function weightsEditor(s) {
  if (!s.weights) { const c = (META.contexts || []).find(x => x.id === s.context); s.weights = c ? contextWeights(c) : contextWeights({}); }
  const rows = META.schemes.filter(sc => !sc.extended).map(sc => `<tr><td>${esc(sc.name)}</td><td class="muted small">${esc(sc.semantic_type)}</td>
    <td><input type="number" data-w="${esc(sc.id)}" min="0.05" max="1" step="0.05" value="${(+s.weights[sc.id]).toFixed(2)}" style="width:5em"></td></tr>`).join('');
  return `<details class="weights"><summary>Scheme weights: <span id="wstate">${weightsState(s)}</span></summary>
    <p class="small muted">How much an audience gives each kind of argument (Carneades reads a weight as the audience's assessment). They decide issues under the proof standard. They are relative to the discussion and the people in it: set them for this game, or save them as a preset.</p>
    <table class="wtable" id="wtable">${rows}</table>
    <p class="small"><button class="small" id="wreset">Reset to the preset</button> <button class="small" id="wsave">Save as a preset…</button>
    <label class="small inline">Load a preset… <input type="file" id="wload" accept=".json,application/json"></label></p></details>`;
}

// recommendationOf reads a claim written as a sentence as a recommendation,
// when it reads as one: a modal of what should be done ("should", "ought
// to", "must", ...). It gives the words after the modal, up to a clause of
// reasons, as the action ("The city should build bike lanes." gives "build
// bike lanes"), whether the sentence advises against it ("should not"), and
// the words before the modal as its subject, when they read as one. A guess,
// which the player edits before using it; null for a formula (the game reads
// a formula as written) or for a sentence with no such modal.
const RECOMMENDS = /^(.*?)\b(should|ought|must|shall|has to|have to|needs? to|had better)(n['’]t)?\b(\s+not\b)?(?:\s+to\b)?\s*(.*?)[\s.!?;:]*$/i;
function recommendationOf(text) {
  const t = String(text || '').trim();
  if (!t || /^[¬\s]*[A-Za-z_][A-Za-z0-9_]*\s*\(/.test(t)) return null;
  const m = t.match(RECOMMENDS);
  if (!m) return null;
  let subject = m[1].trim().replace(/[,;:]+$/, '').trim();
  let action = m[5].split(/[,;]|\b(?:because|since|so that|in order to|if|unless|as long as|given that|which)\b/i)[0].trim();
  const passive = /^be\s/i.test(action); // "X should be banned": the action is the player's to name
  if (passive) action = (subject + ' ' + action.replace(/^be\s+/i, '')).trim();
  if (passive || subject.split(/\s+/).length > 4 || /\b(that|if|when|because|whether|why)\b|[,;:]/i.test(subject) || /^(it|there|this|that|one)$/i.test(subject)) subject = '';
  return { action, negative: !!(m[3] || m[4]), subject: atomOf(subject.replace(/^(the|a|an)\s+/i, '')) };
}
// claimFormula is the recommendation's formula with the action named, or ''.
function claimFormula(r, action) { const a = atomOf(action); return a ? `${r.negative ? '¬' : ''}should_be_performed(${a})` : ''; }
// claimHintHTML warns, under the new game's claim, when a sentence reads as a
// recommendation: as free text it is argued by none of the practical schemes,
// and D103's rule does not reach it (docs/game-rules.md §2, P5). It offers the
// formula, with the action the player names, and, when no agent is given, the
// sentence's subject as the agent who decides.
function claimHintHTML(s) {
  if (s.claimMadeFormula) return `<div class="claimhint ok small">The claim is now the formula <span class="mono">${esc(s.claimMadeFormula)}</span>: practical reasoning, the consequence schemes and the bridges can argue for or against it, and D103's rule applies to it: sign concludes what should be done by no route.</div>`;
  const r = recommendationOf(s.claim);
  if (!r) return '';
  if (s.hintFor !== s.claim) { s.hintFor = s.claim; s.hintAction = r.action; }
  const agentFree = r.subject && !s.caseText && !String(s.agent || '').trim();
  return `<div class="claimhint small"><b>This claim reads as a recommendation.</b> As a sentence it is free text to the game: only Other and the schemes that conclude any statement (expert opinion, position to know, sign, analogy) can argue for or against it, not practical reasoning or the consequence schemes, and D103's rule, by which sign concludes no recommendation, does not reach it. Written as the formula <span class="mono">${r.negative ? '¬' : ''}should_be_performed(<i>action</i>)</span>, every recommendation scheme can argue it.
    <label for="o_hintaction">The action it ${r.negative ? 'advises against' : 'recommends'}, in a few words (edit it if need be)</label>
    <input type="text" id="o_hintaction" value="${esc(s.hintAction)}" placeholder="e.g. build bike lanes">
    ${agentFree ? `<label class="small"><input type="checkbox" id="o_hintagent" ${s.hintAgent === false ? '' : 'checked'}> and make <span class="mono">${esc(r.subject)}</span> the agent who decides (<i>Who decides</i>, below)</label>` : ''}
    <p><button class="small" id="o_hintuse">Use <span class="mono" id="o_hintformula"></span></button></p></div>`;
}
function wireClaimHint(s) {
  const use = $('#o_hintuse'); if (!use) return;
  const r = recommendationOf(s.claim), act = $('#o_hintaction'), ag = $('#o_hintagent');
  const show = () => { const f = claimFormula(r, s.hintAction); $('#o_hintformula').textContent = f || '(name the action first)'; use.disabled = !f; };
  act.oninput = () => { s.hintAction = act.value; show(); };
  if (ag) ag.onchange = () => { s.hintAgent = ag.checked; };
  use.onclick = () => {
    const f = claimFormula(r, s.hintAction); if (!f) return;
    if (ag && ag.checked) { s.agent = r.subject; $('#o_agent').value = r.subject; }
    s.claim = f; $('#o_claim').value = f; s.claimMadeFormula = f; drawClaimHint(s);
  };
  show();
}
function drawClaimHint(s) { const h = $('#o_claimhint'); if (h) { h.innerHTML = claimHintHTML(s); wireClaimHint(s); } }

function afterImport(r) {
  const p = r.report;
  toast(`Imported “${p.title}”: ${p.arguments} arguments (${p.pros} pros, ${p.cons} cons; ${p.voted} with votes), ${p.cycles} left out as cycles.`, 8000);
  G = null; setState(r.state); render();
}

// ---------------------------------------------------------------------------
// Play
// ---------------------------------------------------------------------------
function renderPlay() {
  if (ui.tab !== 'play') return;
  if (!G) return renderSetup();
  const play = $('#play');
  if (!play || play.dataset.view !== ui.view) {
    $('#main').innerHTML = ui.view === 'dialogue'
      ? `<div class="play dialogue-view" id="play" data-view="dialogue">
          <section id="dialogue"></section>
          <aside><div class="sticky" id="side"></div></aside></div>`
      : `<div class="play" id="play" data-view="board">
          <aside><div class="panel sticky" id="mappanel"></div></aside>
          <section id="board"></section>
          <aside><div class="sticky" id="side"></div></aside></div>`;
  }
  if (ui.view === 'dialogue') renderDialogue(); else { renderMap(); renderBoard(); }
  renderSide();
}

// ---------------------------------------------------------------------------
// The dialogue: the moves in order. Each says what it answers, what it
// argues, with which scheme, and what it changed; a reply is indented under
// the move it answers.
// ---------------------------------------------------------------------------
const KIND = {
  argue: ['argues', 'pro'], attack: ['attacks', 'con'], defend: ['defends', 'pro'], question: ['asks', 'q'],
  for: ['argues for a statement', 'pro'], against: ['argues against a statement', 'con'],
  pass: ['passes', ''], resign: ['resigns', ''], decide: ['rules', 'mod'], rejected: ['tried a move that was rejected', 'rej'], timeout: ['ran out of time', ''],
  evidence: ['acts on evidence', 'ev'],
  assert: ['asserts', ''], concede: ['concedes', ''], reveal: ['reveals a premise', ''],
};
function deltasText(d) {
  if (!d || !Object.keys(d).length) return '';
  return Object.entries(d).map(([k, v]) => `${esc(k)} ${v > 0 ? '+' : ''}${v.toFixed(1)}`).join(' · ');
}
function claimHead() {
  const turn = G.inspect ? '<b>Read-only:</b> played with other scheme data.' : G.over ? '<b>Game over.</b>' : G.thinking ? `<b>${esc(G.active)}</b> (Claude) is thinking…` : `<b>${esc(G.active)}</b> to move.`;
  if (!G.claim || !G.statements[G.claim]) return `<div class="panel claimhead"><div class="small muted">${turn}</div></div>`;
  const c = G.statements[G.claim];
  return `<div class="panel claimhead ${c.label}">
    <div class="small muted">The claim · ${turn}</div>
    <div class="claimtext">${lbl(c.label)} ${rich(c.text)}</div>
    <div class="small muted">${esc(c.explain)}</div>${stmtActs(G.claim)}</div>`;
}
function renderDialogue() {
  const box = $('#dialogue'); if (!box) return;
  const depth = [];
  const items = G.log.map((l, i) => {
    const t = (l.target || l.parent) && G.arguments[l.target || l.parent];
    const parent = t && t.move >= 0 && t.move < i ? t.move : -1;
    depth[i] = parent >= 0 ? Math.min(depth[parent] + 1, 5) : 0;
    return entryCard(l, i, depth[i], parent);
  }).join('');
  const gameNotes = (G.notes || []).filter(n => !n.target).map(noteHTML).join('');
  box.innerHTML = claimHead()
    + (G.log.length ? `<ol class="dialogue">${items}</ol>` : `<div class="panel"><h2>No moves yet</h2><p>Put forward the first argument with the panel on the right: say it in your own words, choose the scheme it fits, and fill in the scheme's parts. ${G.config.mode === 'inquiry' ? 'In an inquiry, the first argument states the claim.' : G.config.objective === 'claim' ? 'In a debate, pro’s first argument states the claim.' : ''}</p></div>`)
    + (gameNotes || ui.flag === 'game' ? `<div class="panel"><h2>Notes on the game</h2>${gameNotes}${ui.flag === 'game' ? noteForm('') : ''}</div>` : '');
  box.onclick = dialogueClick;
  if (G.log.length !== ui.lastLog) { ui.lastLog = G.log.length; const last = box.querySelector('.entry:last-child'); if (last) last.scrollIntoView({ block: 'nearest' }); }
}
function entryCard(l, i, depth, parent) {
  const [verb, cls] = KIND[l.kind] || [l.kind, ''];
  const main = l.args && l.args.length ? G.arguments[l.args[0]] : null;
  const t = l.target ? G.arguments[l.target] : null;
  const pa = l.parent ? G.arguments[l.parent] : null;
  const head = `<div class="ehead"><span class="num">#${i + 1}</span><span class="muted">round ${l.round}</span><b>${esc(l.player === 'moderator' ? 'The moderator' : l.player)}</b> <span class="kind ${cls}">${esc(verb)}</span>
    <span class="grow"></span><span class="small muted"${pointsNote() ? ` title="${esc(pointsNote())}"` : ''}>${deltasText(l.deltas)}</span></div>`;
  let body = '';
  if (l.kind === 'rejected') {
    body = `<div class="small">${esc(l.reason || 'The move was not legal.')}</div><div class="small muted">A rejected move costs points; the same player moves again.</div>`;
  } else if (l.kind === 'pass' || l.kind === 'resign' || l.kind === 'timeout' || l.kind === 'decide' || l.kind === 'evidence' ||
      l.kind === 'assert' || l.kind === 'concede' || l.kind === 'reveal') {
    // A move about statements that makes no argument reads as its line of the log.
    body = l.kind === 'pass' || l.kind === 'resign' || l.kind === 'timeout' ? '' : `<div>${esc(l.text)}</div>`;
  } else {
    if (t) body += `<div class="replyto">↳ ${l.cq_name ? `the <b>${esc(l.cq_name.replace(/ Question$/, ''))}</b> question` : 'a direct reply'} about <button class="link" data-entry="${parent}">${esc(t.owner)}'s ${esc(t.id)}</button>${l.about ? ` (${esc(l.about)})` : ''}</div>`;
    if (l.stmt) body += `<div class="replyto">↳ ${l.kind === 'for' ? 'for' : 'against'} “${rich(l.stmt_text.replace(/\.$/, ''))}”${pa ? `, part of <button class="link" data-entry="${parent}">${esc(pa.owner)}'s ${esc(pa.id)}</button>` : ''}</div>`;
    if (l.question) body += `<div class="qline"><span class="tag">Q</span> ${esc(l.question)}</div>`;
    if (l.answer) {
      const st = main ? G.statements[main.conclusion] : null;
      body += `<div class="aline"><span class="tag">${{ argue: 'Claim', for: 'For', against: 'Against' }[l.kind] || 'A'}</span> ${rich(l.answer)} ${st ? lbl(st.label) : ''}</div>`;
    }
    if (l.nl) body += `<div class="nl">“${rich(l.nl)}” <span class="muted small">— ${esc(l.player)}'s words</span></div>`;
    if (main && l.kind !== 'question') {
      const open = ui.details.has(i);
      body += `<div class="because"><button class="link" data-details="${i}">${open ? '▾' : '▸'} because (${esc(l.scheme || main.scheme_name)}, ${esc(main.id)})</button>
        ${main.in_force ? '<span class="lbl in">holds</span>' : `<span class="lbl out" title="${esc(main.why_out)}">does not hold</span> <span class="small muted">${esc(main.why_out)}</span>`}</div>`;
      if (open) body += argParts(main);
    }
  }
  const eff = (l.effects || []).length ? `<ul class="effects">${l.effects.map(e => `<li>${esc(e)}</li>`).join('')}</ul>` : '';
  const notes = (G.notes || []).filter(n => n.target === 'move:' + (i + 1)).map(noteHTML).join('');
  const canRespond = main && main.role === 'main' && main.cqs && main.cqs.length && !G.over && !G.inspect;
  const actions = `<div class="eacts">${canRespond ? `<button class="small" data-respond="${i}">${ui.respond === i ? 'Hide the questions' : 'Respond…'}</button>` : ''}
    <button class="small ghost" data-flag="${i}" title="Note something wrong, confusing or good about this move: it goes into the export">⚑ Note</button>
    ${main ? `<button class="small ghost" data-board="${esc(main.conclusion)}" title="Show it on the board">Board</button>` : ''}</div>`;
  const respond = ui.respond === i && main ? `<div class="respond"><div class="small muted">The critical questions of ${esc(main.scheme_name)} about ${esc(main.id)}. Pick one to attack or defend with an argument, or to ask.</div>
    <div class="cqs">${cqChips(main)}</div>${ui.openCQ && ui.openCQ.arg === main.id ? cqPanel(main, ui.openCQ.cq) : ''}</div>` : '';
  return `<li class="entry ${cls} ${l.accepted ? '' : 'rej'}" style="--depth:${depth}" id="entry${i}">${head}${body}${eff}${notes}${ui.flag === i ? noteForm('move:' + (i + 1)) : ''}${actions}${respond}</li>`;
}
function argParts(a) {
  const prem = a.premises.map((p, k) => { const ps = G.statements[p]; return `<li><span class="dot ${ps ? ps.label : ''}"></span>${rich((a.premise_texts || [])[k] || (ps ? ps.text : p))}${stmtActs(p, a.id)}</li>`; }).join('');
  const exIn = (a.exceptions || []).map((e, k) => [e, (a.exception_texts || [])[k]]).filter(([e]) => G.statements[e] && G.statements[e].label === 'in');
  const ev = (a.evidence || []).map(x => /^https?:\/\//.test(x) ? `<a href="${esc(x)}" target="_blank" rel="noopener">${esc(x)}</a>` : esc(x)).join('; ');
  return `<div class="parts">${refsHTML(a)}<div class="small"><b>C</b> = ${rich(stmtText(a.conclusion))}${stmtActs(a.conclusion)}</div><ol>${prem}</ol>
    ${exIn.map(([e, tx]) => `<div class="warn small">⚡ exception that holds: ${rich(tx || stmtText(e))}</div>`).join('')}
    ${ev ? `<div class="ev">Sources: ${ev}</div>` : ''}
    <div class="small muted">${esc(a.scheme_name)} · weight ${a.base_weight.toFixed(2)} · by ${esc(a.owner)}</div></div>`;
}
// stmtActs are the moves about a statement: argue for it, argue against it,
// and, for a premise of argument arg, challenge it.
function stmtActs(id, arg) {
  if (!G.can_move || !(G.board_statements || []).includes(id) && !(G.board_statements || []).includes(id.replace(/^¬/, ''))) return '';
  const a = arg && G.arguments[arg];
  const ch = a && a.owner !== G.active && (a.cqs || []).some(c => c.locus === 'premise' && (c.stmts || []).includes(id));
  return `<span class="sacts"><button class="link small" data-sact="for" data-stmt="${esc(id)}" title="Argue for it with a scheme that can conclude it">for</button>
    <button class="link small" data-sact="against" data-stmt="${esc(id)}" title="Argue against it">against</button>${ch ? `
    <button class="link small" data-sact="challenge" data-stmt="${esc(id)}" data-arg="${esc(arg)}" title="Ask why it should be accepted: ${esc(a.owner)} must then argue for it">challenge</button>` : ''}</span>`;
}

// startStmt opens the composer on a move about a statement.
async function startStmt(dir, stmt, arg) {
  if (dir === 'challenge') {
    const a = G.arguments[arg]; const c = a && a.cqs.find(x => x.locus === 'premise' && (x.stmts || []).includes(stmt));
    if (!c) return toast('No question can be asked about it.');
    ui.c = newComposer('question'); ui.c.target = arg; ui.c.wantCQ = c.cq; ui.c.wantStmt = stmt;
  } else {
    ui.c = newComposer('stmt'); ui.c.stmt = stmt; ui.c.dir = dir;
  }
  renderComposer();
  $('#composer').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function noteHTML(n) {
  return `<div class="note ${esc(n.kind)}"><span class="tag">${esc(n.kind)}</span> ${esc(n.text)} <span class="muted small">— ${esc(n.by || 'tester')}, round ${n.round}</span></div>`;
}
function noteForm(target) {
  return `<div class="noteform" data-target="${esc(target)}">
    <select id="nkind">${['wrong', 'confusing', 'unreadable', 'good', 'idea', 'note'].map(k => `<option>${k}</option>`).join('')}</select>
    <input type="text" id="ntext" placeholder="What did you expect, and what happened?">
    <input type="text" id="nby" placeholder="Your name" value="${esc(ui.noteBy || '')}" style="max-width:9em">
    <button class="small primary" id="nsave">Save</button> <button class="small" id="ncancel">Cancel</button></div>`;
}
async function saveNote(target) {
  const text = $('#ntext').value.trim(), kind = $('#nkind').value; ui.noteBy = $('#nby').value.trim();
  if (!text && kind === 'note') return toast('Write the note first.');
  try { const r = await api(`/api/games/${G.id}/note`, { target, kind, text, by: ui.noteBy }); ui.flag = null; setState(r.state); toast('Noted. It will be in the export.'); }
  catch (e) { toast(e.message); }
}
function dialogueClick(e) {
  const x = sel => e.target.closest(sel);
  let b;
  if ((b = x('#nsave'))) return saveNote(b.closest('.noteform').dataset.target);
  if (x('#ncancel')) { ui.flag = null; return renderDialogue(); }
  if ((b = x('[data-flag]'))) { ui.flag = +b.dataset.flag; return renderDialogue(); }
  if ((b = x('[data-details]'))) { const i = +b.dataset.details; ui.details.has(i) ? ui.details.delete(i) : ui.details.add(i); return renderDialogue(); }
  if ((b = x('[data-respond]'))) { const i = +b.dataset.respond; ui.respond = ui.respond === i ? null : i; ui.openCQ = null; return renderDialogue(); }
  if ((b = x('[data-entry]'))) { const el = $('#entry' + b.dataset.entry); if (el) { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); el.classList.add('flash'); setTimeout(() => el.classList.remove('flash'), 1200); } return; }
  if ((b = x('[data-board]'))) { ui.view = 'board'; renderGamebar(); renderPlay(); return focusOn(b.dataset.board); }
  if ((b = x('[data-act]'))) return startTargeted(b.dataset.act, b.dataset.arg, b.dataset.cqid);
  if ((b = x('[data-sact]'))) return startStmt(b.dataset.sact, b.dataset.stmt, b.dataset.arg);
  if ((b = x('[data-cq]'))) { const k = { arg: b.dataset.arg, cq: b.dataset.cq }; ui.openCQ = ui.openCQ && ui.openCQ.arg === k.arg && ui.openCQ.cq === k.cq ? null : k; return renderDialogue(); }
}

function lbl(l) { return `<span class="lbl ${l}">${{ in: 'IN', out: 'OUT', undecided: 'UND' }[l] || l}</span>`; }
function stmtText(id) { const s = G.statements[id]; return s ? plain(s.text) : id; }
function argTitle(id) { const a = G.arguments[id]; if (!a) return id; return `${id} · ${a.scheme_name}${a.owner ? ' · ' + a.owner : ''}`; }

function focusOn(id, push = true) {
  if (!G.statements[id]) return;
  ui.focus = id; ui.openCQ = null;
  if (push) { const i = ui.crumbs.indexOf(id); ui.crumbs = i >= 0 ? ui.crumbs.slice(0, i + 1) : [...ui.crumbs, id].slice(-8); }
  renderMap(); renderBoard();
  $('#board').scrollIntoView({ block: 'nearest' });
}

// The map: an outline from the claim and the other roots.
function renderMap() {
  const p = $('#mappanel'); if (!p) return;
  const disputed = sid => { const s = G.statements[sid]; return s && (s.pro.length || s.questions.length || ((G.statements[s.opposite] || {}).pro || []).length); };
  const node = (sid, path, depth, tag) => {
    const s = G.statements[sid]; if (!s) return '';
    const key = path + '/' + sid;
    const kids = [...s.pro.map(a => ['pro', a]), ...((G.statements[s.opposite] || {}).pro || []).map(a => ['con', a]), ...s.questions.map(a => ['q', a])];
    const open = ui.open.has(key) || (depth < 1 && !ui.open.has('!' + key));
    const toggle = kids.length ? `<button class="toggle" data-tog="${esc(key)}" data-open="${open ? 1 : 0}">${open ? '▾' : '▸'}</button>` : '<span class="toggle"></span>';
    let html = `<li><div class="node ${sid === ui.focus ? 'focus' : ''}" data-focus="${esc(sid)}">${toggle}<span class="dot ${s.label}"></span><span class="t">${tag ? `<span class="tag">${tag}</span> ` : ''}${esc(plain(s.text))}</span></div>`;
    if (open && kids.length && depth < 12) {
      html += '<ul>' + kids.map(([side, aid]) => {
        const a = G.arguments[aid]; if (!a) return '';
        const sign = side === 'pro' ? '＋' : side === 'con' ? '−' : '?';
        const sub = (x, tag) => path.includes('/' + x + '/') ? '' : node(x, key + '/' + aid, depth + 1, tag);
        // Premises, then the exceptions and the undercutter once someone argues about them.
        const prem = a.premises.map(x => sub(x)).join('') +
          (a.exceptions || []).filter(disputed).map(x => sub(x, 'exception')).join('') +
          (a.undercutter && disputed(a.undercutter) ? sub(a.undercutter, 'inference') : '');
        return `<li><div class="arg"><span class="sign ${side}">${sign}</span><span>${esc(argTitle(aid))}${a.in_force ? '' : ' (out of force)'}</span></div>${prem ? '<ul>' + prem + '</ul>' : ''}</li>`;
      }).join('') + '</ul>';
    }
    return html + '</li>';
  };
  const roots = G.roots.length ? G.roots : Object.keys(G.statements).slice(0, 1);
  p.innerHTML = `<h2>Map</h2><div class="map"><ul>${roots.map(r => node(r, '', 0)).join('') || '<li class="muted">No arguments yet.</li>'}</ul></div>`;
  p.onclick = e => {
    const t = e.target.closest('[data-tog]');
    if (t) { const k = t.dataset.tog; if (t.dataset.open === '1') { ui.open.delete(k); ui.open.add('!' + k); } else { ui.open.add(k); ui.open.delete('!' + k); } renderMap(); return; }
    const f = e.target.closest('[data-focus]'); if (f) focusOn(f.dataset.focus);
  };
}

// The board: the focused statement, with the arguments for and against it.
function renderBoard() {
  const b = $('#board'); if (!b) return;
  if (!ui.focus || !G.statements[ui.focus]) {
    b.innerHTML = `<div class="panel"><h2>The board is empty</h2><p>Put forward the first argument with the composer on the right: write it in your own words, choose the scheme it fits, and fill in the scheme's parts.</p>${G.config.mode === 'inquiry' ? '<p class="muted">In an inquiry, the first argument states the claim.</p>' : G.config.objective === 'claim' ? '<p class="muted">In a debate, pro\'s first argument states the claim.</p>' : ''}</div>`;
    return;
  }
  const s = G.statements[ui.focus];
  const crumbs = ui.crumbs.map(id => `<button data-focus="${esc(id)}" title="${esc(stmtText(id))}">${esc(short(stmtText(id), 40))}</button>`).join(' › ');
  const badges = [];
  if (ui.focus === G.claim) badges.push('<span class="pill pro">the claim</span>');
  if (s.issue) badges.push(`<span class="pill">at issue · ${esc(s.standard)}</span>`);
  if (s.decision) {
    // A concession is the player's decision, not the moderator's (decided_by, from the server).
    const by = s.decided_by && s.decided_by !== 'moderator' ? s.decided_by : '';
    const text = !by ? `${s.decision} by the moderator`
      : s.decision === 'accepted' ? `conceded by ${by}` : `${s.decision}: ${by} conceded its opposite`;
    badges.push(`<span class="pill">${esc(text)}</span>`);
  }
  if (s.presumed_by.length) badges.push(`<span class="pill" title="Premises hold until attacked or questioned">presumed by ${esc(s.presumed_by.join(', '))}</span>`);
  if (s.exception_of.length) badges.push(`<span class="pill">exception of ${esc(s.exception_of.join(', '))}</span>`);
  const modbtns = G.config.moderated && ui.moderator && !G.over && !G.inspect ? `<div class="badges"><span class="small muted">Moderator:</span>
      <button class="small" data-decide="accepted">Accept</button><button class="small" data-decide="rejected">Reject</button><button class="small" data-decide="undecided">Clear</button></div>` : '';
  const opp = G.statements[s.opposite];
  // A question about a premise concludes the premise's opposite: it is against
  // the statement it asks about, and for that statement's opposite. It stays in
  // force once answered, so answered_by, not in_force, says it was answered.
  const forIds = s.pro, againstIds = opp ? opp.pro : [];
  const forQs = opp ? opp.questions : [], againstQs = s.questions;
  const qcards = (qids, side) => qids.map(qid => { const q = G.arguments[qid]; return q ? `<div class="argcard ${side}"><div class="head"><span class="scheme">Question</span> by ${esc(q.owner)} ${q.answered_by ? '· answered' : ''}</div><div class="small">${esc(questionTextFor(qid))}</div></div>` : ''; }).join('');
  const parents = s.premise_of.map(a => `<li>premise of <button class="link" data-focus="${esc(G.arguments[a]?.conclusion)}">${esc(argTitle(a))}</button>: ${esc(short(stmtText(G.arguments[a]?.conclusion), 80))}</li>`).join('');
  const exOf = s.exception_of.map(a => `<li>exception of <button class="link" data-focus="${esc(G.arguments[a]?.conclusion)}">${esc(argTitle(a))}</button></li>`).join('');
  b.innerHTML = `<div class="crumbs">${crumbs}</div>
    <div class="panel focus-card ${s.label}">
      <div>${lbl(s.label)} <span class="small muted mono">${esc(s.id)}</span></div>
      <div class="focus-text">${rich(s.text)}</div>
      <div class="explain">${esc(s.explain)}</div>
      <div class="badges">${badges.join('')}</div>${modbtns}
      ${G.can_move ? `<div class="row small">Argue ${stmtActs(s.id, s.premise_of.find(a => G.arguments[a] && G.arguments[a].owner !== G.active))}</div>` : ''}
      ${parents || exOf ? `<ul class="parents">${parents}${exOf}</ul>` : ''}
    </div>
    <div class="columns">
      <div><div class="col-head pro">For it (${forIds.length + forQs.length})</div>${forIds.map(a => argCard(a, 'pro')).join('') + qcards(forQs, 'pro') || '<div class="empty">No argument for it yet.</div>'}</div>
      <div><div class="col-head con">Against it (${againstIds.length + againstQs.length})</div>${againstIds.map(a => argCard(a, 'con')).join('')}${qcards(againstQs, 'con')}${againstIds.length + againstQs.length ? '' : '<div class="empty">Nothing against it yet.</div>'}</div>
    </div>`;
  b.onclick = boardClick;
}

function questionTextFor(qid) {
  for (const a of Object.values(G.arguments)) for (const c of a.cqs) if (c.asked_by && G.log.some(l => l.args && l.args.includes(qid))) {
    const entry = G.log.find(l => l.args && l.args.includes(qid)); return entry ? entry.text : '';
  }
  const entry = G.log.find(l => l.args && l.args.includes(qid)); return entry ? entry.text : '';
}

function argCard(id, side) {
  const a = G.arguments[id]; if (!a) return '';
  const status = a.in_force ? '<span class="lbl in">in force</span>' : `<span class="lbl out" title="${esc(a.why_out)}">out of force</span>`;
  const answers = a.answers ? `<div class="answers">${a.answers.positive ? 'Defends' : 'Attacks'} <button class="link" data-focus="${esc(G.arguments[a.answers.target]?.conclusion)}">${esc(a.answers.target)}</button> on the ${esc(a.answers.cq_name)} (${esc(a.answers.locus)})</div>` : '';
  const premises = a.premises.map((p, k) => { const ps = G.statements[p]; return `<div class="premise" data-focus="${esc(p)}"><span class="dot ${ps ? ps.label : ''}"></span><span class="ptxt">${rich((a.premise_texts || [])[k] || (ps ? ps.text : p))}</span>${stmtActs(p, a.id)}</div>`; }).join('');
  const exIn = (a.exceptions || []).filter(e => G.statements[e]?.label === 'in');
  const warn = !a.in_force && a.why_out ? `<div class="warn">✗ ${esc(a.why_out)}</div>` : '';
  const exc = exIn.map(e => {
    const by = (G.statements[e].pro || []).map(x => `${x} (${G.arguments[x] ? G.arguments[x].owner : ''})`).join(', ');
    return `<div class="warn" data-focus="${esc(e)}" style="cursor:pointer">⚡ exception holds: ${esc(stmtText(e))}${by ? ` — argued by ${esc(by)}` : ''}</div>`;
  }).join('');
  const ev = (a.evidence || []).map(x => /^https?:\/\//.test(x) ? `<a href="${esc(x)}" target="_blank" rel="noopener">${esc(x)}</a>` : esc(x)).join('<br>');
  const chips = cqChips(a);
  const panel = ui.openCQ && ui.openCQ.arg === id ? cqPanel(a, ui.openCQ.cq) : '';
  return `<div class="argcard ${side} ${a.in_force ? '' : 'outforce'}">
    <div class="head"><span class="scheme ${a.free ? 'free' : ''}">${esc(a.scheme_name)}</span><span class="muted">by ${esc(a.owner)} · w ${a.base_weight.toFixed(2)}</span>${status}<span class="muted mono">${esc(id)}</span>${a.moderation ? `<span class="pill small">${esc(a.moderation)}</span>` : ''}${a.kialo ? `<span class="pill small" title="Kialo location ${esc(a.kialo.location)}">Kialo</span>` : ''}</div>
    ${answers}
    ${a.text && !a.kialo ? `<div class="nl">“${rich(a.text)}”</div>` : ''}
    ${premises}
    <div class="therefore">∴ <b>C</b>: ${esc(short(stmtText(a.conclusion), 140))}</div>
    ${warn}${exc}
    ${ev ? `<div class="ev">Sources: ${ev}</div>` : ''}
    ${refsHTML(a)}
    ${chips ? `<div class="cqs">${chips}</div>` : ''}${panel}
  </div>`;
}

function cqChips(a) {
  return a.cqs.map(c => {
    const st = c.open ? 'asked' : c.attacks ? 'attacked' : c.defences ? 'defended' : '';
    const icons = (c.open ? ' ?' : '') + (c.attacks ? ` ⚔${c.attacks.length}` : '') + (c.defences ? ` 🛡${c.defences.length}` : '');
    return `<button class="cq ${st}" data-cq="${esc(c.cq)}" data-arg="${esc(a.id)}" title="${esc(c.question)}">${esc(c.name.replace(/ Question$/, ''))}${icons}</button>`;
  }).join('');
}

function cqPanel(a, cqid) {
  const c = a.cqs.find(x => x.cq === cqid); if (!c) return '';
  const stmts = (c.stmts || []).map(s => `<li><button class="link" data-focus="${esc(s)}">${esc(stmtText(s) || s)}</button></li>`).join('');
  const hist = [c.asked_by ? `asked by ${esc(c.asked_by)}${c.open ? ' (open)' : ''}` : '',
    c.attacks ? 'attacked by ' + c.attacks.map(x => `<button class="link" data-goarg="${esc(x)}">${esc(x)}</button>`).join(', ') : '',
    c.defences ? 'defended by ' + c.defences.map(x => `<button class="link" data-goarg="${esc(x)}">${esc(x)}</button>`).join(', ') : ''].filter(Boolean).join('; ');
  const can = k => k !== 'question' || c.locus === 'premise' || c.locus === 'argument';
  const says = (CQ[cqid] && CQ[cqid].answer_en) || { against: 'no', for: 'yes' };
  const btn = (k, label, tip) => `<button class="small" data-act="${k}" data-arg="${esc(a.id)}" data-cqid="${esc(cqid)}" ${G.can_move && can(k) ? '' : 'disabled'} title="${can(k) ? tip : 'Raise an exception or a counterclaim with an argument: whoever raises it must prove it'}">${label}</button>`;
  const about = { premise: 'a premise: its author must defend it', exception: 'an exception: whoever raises it must argue it', conclusion: 'the conclusion: a counterargument', argument: 'the inference: do the reasons support the conclusion?' }[c.locus] || c.locus;
  // A finished or read-only game takes no move: its panel says so, and offers none.
  const closed = G.over ? '<div class="small muted"><b>Game over.</b> No move can ask or answer this question now.</div>'
    : G.inspect ? '<div class="small muted"><b>Read-only.</b> This game takes no move.</div>' : '';
  return `<div class="cqpanel"><b>${esc(c.name)}</b> <span class="muted small">— about ${esc(about)}</span><div>${esc(c.question)}</div>
    ${stmts ? `<ul class="small">${stmts}</ul>` : ''}${hist ? `<div class="small muted">${hist}</div>` : ''}
    ${closed || `<div class="row">${btn('attack', `Attack: answer “${esc(says.against)}”`, 'Answer the question against the argument, with an argument of your own')}${btn('defend', `Defend: answer “${esc(says.for)}”`, 'Answer the question in favour of the argument, with an argument of your own')}${btn('question', 'Just ask', 'Ask without answering: the argument stops counting until its author answers, unless what you ask about is already backed by an argument in force; the question stays open until answered')}</div>
    ${G.can_move ? '' : '<div class="small muted">Wait for your turn to act on it.</div>'}`}</div>`;
}

function boardClick(e) {
  const act = e.target.closest('[data-act]');
  if (act) { startTargeted(act.dataset.act, act.dataset.arg, act.dataset.cqid); return; }
  const sa = e.target.closest('[data-sact]');
  if (sa) { startStmt(sa.dataset.sact, sa.dataset.stmt, sa.dataset.arg); return; }
  const cq = e.target.closest('[data-cq]');
  if (cq) { const k = { arg: cq.dataset.arg, cq: cq.dataset.cq }; ui.openCQ = ui.openCQ && ui.openCQ.arg === k.arg && ui.openCQ.cq === k.cq ? null : k; renderBoard(); return; }
  const ga = e.target.closest('[data-goarg]');
  if (ga) { const a = G.arguments[ga.dataset.goarg]; if (a) focusOn(a.conclusion); return; }
  const d = e.target.closest('[data-decide]');
  if (d) { decide(d.dataset.decide); return; }
  const f = e.target.closest('[data-focus]');
  if (f && f.dataset.focus) focusOn(f.dataset.focus);
}

async function decide(decision) {
  const note = decision === 'undecided' ? '' : prompt(`Why is it ${decision}? (optional note)`) || '';
  try { const r = await api(`/api/games/${G.id}/decide`, { statement: ui.focus, decision, note }); setState(r.state); }
  catch (e) { toast(e.message); }
}

// ---------------------------------------------------------------------------
// Side: outcome, moderator, composer, questions, log
// ---------------------------------------------------------------------------
function renderSide() {
  const side = $('#side'); if (!side) return;
  const parts = [];
  if (G.inspect) parts.push(inspectPanel());
  if (G.legacy) parts.push(legacyPanel());
  if (G.over) parts.push(outcomePanel());
  if (G.pending) parts.push(pendingPanel());
  if (!G.over && !G.inspect) parts.push('<div class="panel" id="composer"></div>');
  if (G.profile) parts.push(profilePanel());
  if (G.evidence) parts.push(evidencePanel());
  if (G.questions && G.questions.length) parts.push(`<div class="panel"><h2>Open questions</h2><ul class="small">${G.questions.map(q => `<li><b>${esc(q.asker)}</b> asks <b>${esc(q.owner)}</b> about <button class="link" data-goarg="${esc(q.target)}">${esc(q.target)}</button>: ${esc(q.question)}${q.turns_left ? ` <span class="req">(${q.turns_left} turn(s) left)</span>` : ''}</li>`).join('')}</ul></div>`);
  if (ui.view === 'board') parts.push(`<div class="panel"><h2>History</h2><div class="log"><ol>${G.log.map(l => `<li class="${l.accepted ? '' : 'rej'}"><span class="r">${l.round}.</span> ${esc(l.text)}${l.deltas && Object.keys(l.deltas).length ? ' <span class="muted">(' + Object.entries(l.deltas).map(([k, v]) => `${esc(k)} ${v > 0 ? '+' : ''}${v.toFixed(1)}`).join(', ') + ')</span>' : ''}${l.nl ? `<div class="muted small">“${esc(short(l.nl, 160))}”</div>` : ''}</li>`).join('') || '<li class="muted">No moves yet.</li>'}</ol></div></div>`);
  side.innerHTML = parts.join('');
  side.onclick = e => {
    const ga = e.target.closest('[data-goarg]'); if (ga) { const a = G.arguments[ga.dataset.goarg]; if (a) focusOn(a.conclusion); }
    const ea = e.target.closest('[data-evact]'); if (ea) submit({ type: ea.dataset.evact, binding_id: ea.dataset.binding, revision: ea.dataset.rev });
  };
  if (G.pending) wirePending();
  if (!G.over && !G.inspect) renderComposer();
  const log = $('.log', side); if (log) log.scrollTop = log.scrollHeight;
}

// profilePanel shows who decides and the actions argued about (D094 (b)).
function profilePanel() {
  const p = G.profile;
  const actor = id => ((p.actors || []).find(a => a.id === id) || {});
  const acts = (p.actions || []).map(a => `<li><span class="mono">${esc(a.id)}</span>${(a.aliases || []).length ? ' <span class="muted">(also ' + a.aliases.map(esc).join(', ') + ')</span>' : ''}${a.actor !== p.agent ? ' <span class="muted">— ' + esc(a.actor) + '\'s</span>' : ''}</li>`).join('');
  return `<div class="panel"><h2>Who decides</h2><p class="small"><b>${esc(p.agent)}</b>${actor(p.agent).text ? ' — ' + esc(actor(p.agent).text) : ''}. The situation: ${esc(p.situation)}.</p>
    <p class="small muted">A recommendation is the agent's: argue about the agent's actions. A move that first names an action declares it.</p>
    ${acts ? `<ul class="small">${acts}</ul>` : '<p class="small muted">No action declared yet.</p>'}</div>`;
}

// atomOf is a name as the game compares names (carneades.TextToAtom): in
// lower case, its words of letters and digits joined by "_", so that "tax
// meat", "Tax-Meat" and tax_meat are one action. "" when it has no word.
function atomOf(s) {
  let out = String(s || '').toLowerCase().split(/[^\p{L}\p{Nd}]+/u).filter(Boolean).join('_');
  if (!out) return '';
  if (/^\p{Nd}/u.test(out)) out = 'x_' + out;
  if (out === 'true' || out === 'false') out = 'val_' + out;
  return out;
}

// profileNames are the names the profile knows an action by, ids and
// aliases, as atoms.
function profileNames() {
  const out = new Set();
  for (const a of ((G.profile || {}).actions || [])) { out.add(atomOf(a.id)); for (const x of (a.aliases || [])) out.add(atomOf(x)); }
  return out;
}

// withProfile completes a move for the profile: the agent's place is the
// game's to fill, and an action not yet declared is declared, with the
// actor chosen for it (actors, by variable), the agent's by default.
function withProfile(move, sc, actors) {
  if (!move || !sc || !G.profile || sc.free) return move;
  const known = profileNames(), declare = [], seen = new Set();
  for (const v of sc.variable_order || []) {
    const t = (sc.variables[v] || {}).type, x = (move.variable_bindings || {})[v], at = atomOf(x);
    if (t === 'agent') delete move.variable_bindings[v];
    else if (t === 'action' && at && !known.has(at) && !seen.has(at)) {
      seen.add(at);
      declare.push({ id: x, actor: (actors || {})[v] || G.profile.agent });
    }
  }
  if (declare.length) move.declare = declare;
  return move;
}

function inspectPanel() {
  const i = G.inspect;
  return `<div class="panel"><h2>Read-only</h2><p class="small">The game was played with scheme data ${esc(i.played_with)}; its moves were replayed with this server's, ${esc(i.replayed_with)}, so what the board shows may differ from what the players saw. It takes no move. To replay it exactly, start the server with <code>--data</code> on the data it was played with. Notes can still be added, and its export keeps the data it was played with.</p></div>`;
}

function legacyPanel() {
  const l = G.legacy;
  return `<div class="panel"><h2>A legacy record</h2><p class="small">The export this game was loaded from names no scheme data for its first ${l.moves} move(s) (exports made before 13 October 2026 named none). They were replayed with this server's data, ${esc(l.replayed_with)}, so what the board shows may differ from what the players saw, and its export names no data for them either. Moves played after them are recorded with the data they were played with.</p></div>`;
}

function outcomePanel() {
  const o = G.outcome || {};
  const side = o.winning_side && G.players.length > 2 ? ` (the ${esc(o.winning_side)} side)` : '';
  const win = G.config.mode === 'inquiry' ? 'An inquiry: no one wins; the result is the claim\'s label'
    : o.winner ? `<b>${esc(o.winner)}</b> wins${side}`
    : o.winning_side ? `The <b>${esc(o.winning_side)}</b> side wins; its players tie on points, so none is named its winner`
    : (o.draw ? 'A draw' : (G.players.length === 1 ? 'Solo game' : 'No winner'));
  const vs = (G.verdicts || []).length > 1 ? `<p class="small">The same dispute under other weights: ${G.verdicts.map(v => `${esc(v.context === 'this game' ? 'this game' : v.name)} ${lbl(v.claim)}`).join(' · ')}</p>` : '';
  const pts = pointsNote() ? `<p class="small muted">${esc(pointsNote())} Points: ${G.players.map(p => `${esc(p.id)} ${p.score.toFixed(1)}`).join(' · ')}.</p>` : '';
  return `<div class="panel outcome"><h2>Game over</h2><p>${win}. ${esc(o.reason || '')}</p>${o.claim ? `<p>Claim: ${esc(stmtText(o.claim))} — ${lbl((o.verdict || 'out').toLowerCase())}</p>` : ''}${vs}${pts}</div>`;
}

function pendingPanel() {
  const p = G.pending, a = p.action;
  const sc = SCHEME[a.scheme_id];
  const can = ui.moderator && !G.inspect;
  return `<div class="panel moderator"><h2>Awaiting the moderator</h2>
    <p><b>${esc(p.player)}</b>: ${esc(p.description || a.type)}</p>
    ${a.text ? `<p class="muted">“${esc(a.text)}”</p>` : ''}
    ${a.evidence && a.evidence.length ? `<p class="small">Sources: ${a.evidence.map(esc).join('; ')}</p>` : '<p class="small muted">No sources cited.</p>'}
    ${can ? `<label>Weight (the scheme's is ${p.weight.toFixed(2)})</label><input type="number" id="mweight" min="0.05" max="1" step="0.05" value="${p.weight || 0.5}">
    <label>Note</label><input type="text" id="mnote" placeholder="Reason (shown in the history)">
    <p><button class="primary" id="mapprove">Approve</button> <button id="mreject">Reject</button></p>`
      : `<p class="small muted">Tick “I am the moderator” at the top to decide${sc ? '' : ''}. Another browser tab on this game can act as the moderator.</p>`}</div>`;
}
function wirePending() {
  const ap = $('#mapprove'); if (!ap) return;
  const go = async approve => {
    try { const r = await api(`/api/games/${G.id}/moderate`, { approve, weight: +$('#mweight').value || 0, note: $('#mnote').value }); setState(r.state); }
    catch (e) { toast(e.message); }
  };
  ap.onclick = () => go(true); $('#mreject').onclick = () => go(false);
}

// ---------------------------------------------------------------------------
// Composer
// ---------------------------------------------------------------------------
function newComposer(kind) {
  return { kind, scheme: '', text: '', vars: {}, evidence: '', target: '', opt: '', nP: 2, suggestions: null, preview: null };
}

function startTargeted(kind, arg, cqid) {
  ui.c = newComposer(kind === 'defend' ? 'defend' : kind);
  ui.c.target = arg; ui.c.wantCQ = cqid;
  renderComposer();
  $('#composer').scrollIntoView({ behavior: 'smooth', block: 'start' });
}
const optKey = o => o.cq + '|' + (o.stmt || '');

function renderComposer() {
  const box = $('#composer'); if (!box) return;
  const me = G.players.find(p => p.id === G.active);
  if (G.pending) { box.innerHTML = `<h2>${esc(G.active)}</h2><p class="muted">The move waits for the moderator.</p>`; return; }
  // A page with another computer's key moves for its own seat only.
  if (remoteRole() && !G.active_ai && !(ui.role.role === 'seat' && ui.role.seat === G.active)) {
    box.innerHTML = `<h2>${esc(G.active)}</h2><p class="muted">${ui.role.role === 'seat' ? `It is ${esc(G.active)}'s turn; this page plays ${esc(ui.role.seat)}.` : 'The moderator moves for no seat.'}</p>`;
    return;
  }
  if (G.active_ai) {
    const model = G.active_ai === 'model', name = me && (me.kind === 'claude' ? 'claude' : me.model);
    box.innerHTML = `<div class="who">${esc(G.active)} <span class="muted">(${model ? 'model ' + esc(name || '') : 'rule bot, ' + esc(G.active_ai)})</span> is to move</div>
      <p class="small muted">${model ? (G.thinking ? '<b>Thinking…</b> The model reads the same prompt a language-model seat gets (the rules, the board, the legal questions and the schemes) and replies with a move. Every call and reply is in the game\'s traces.' : 'The model reads the same prompt a language-model seat gets and replies with a move; calls may cost credits.')
        : 'A rule bot plays legal moves with placeholder words (“an expert”, “the subject at hand”) or words already on the board. It tests the rules; it does not understand the topic.'}</p>
      <label class="inline"><input type="checkbox" id="autoplay" ${ui.autoplay ? 'checked' : ''}> Play automatically</label>
      <p><button id="aistep" ${G.thinking ? 'disabled' : ''}>Let it move now</button></p>`;
    $('#autoplay').onchange = e => { ui.autoplay = e.target.checked; scheduleAI(); };
    $('#aistep').onclick = aiStep;
    return;
  }
  if (G.seat_kind === 'llm' && !ui.manual) return composeLLM(box);
  const c = ui.c || (ui.c = newComposer('argue'));
  const kinds = [['argue', 'New argument'], ['stmt', 'For / against'], ['attack', 'Attack'], ['defend', 'Defend'], ['question', 'Ask'], ...(G.evidence ? [['evidence', 'Offer evidence']] : []), ['pass', 'Pass'], ['resign', 'Resign']];
  const owes = (G.questions || []).filter(q => q.owner === G.active);
  box.innerHTML = `<div class="who">${esc(G.active)} to move${me && me.side ? ` <span class="pill ${me.side}">${me.side}</span>` : ''}</div>
    ${G.last_rejection ? `<div class="warn">Last move rejected: ${esc(G.last_rejection)}</div>` : ''}
    ${owes.length ? `<div class="warn">You owe an answer: ${owes.map(q => `${esc(q.question)} (about ${esc(q.target)})`).join('; ')}</div>` : ''}
    <div class="seg">${kinds.map(([k, l]) => `<button data-kind="${k}" class="${c.kind === k ? 'on' : ''}" title="${esc(KIND_HELP[k])}">${l}</button>`).join('')}</div>
    <div class="small muted kindhelp">${esc(KIND_HELP[c.kind])}</div>
    ${G.seat_kind === 'llm' ? '<p class="small"><button class="link" id="tollm">Back to the language-model prompt</button></p>' : ''}
    <div id="cbody"></div>`;
  const tl = $('#tollm'); if (tl) tl.onclick = () => { ui.manual = false; renderComposer(); };
  box.querySelector('.seg').onclick = e => { const b = e.target.closest('[data-kind]'); if (!b) return; ui.c = newComposer(b.dataset.kind); renderComposer(); };
  const body = $('#cbody');
  if (c.kind === 'argue') return composeArgue(body, c);
  if (c.kind === 'stmt') return composeStmt(body, c);
  if (c.kind === 'evidence') return composeOffer(body, c);
  if (c.kind === 'pass') return composeSimple(body, G.config.mode === 'inquiry' ? 'Pass this turn. The inquiry ends when both players pass in the same round.' : 'Pass this turn. In a debate, passing while the verdict is against your side concedes.', { type: 'abstain' }, 'Pass');
  if (c.kind === 'resign') return composeSimple(body, G.config.mode === 'inquiry' ? 'Resign: the inquiry ends, with the claim\'s label as its result.' : 'Resign: you lose the game (with three or more players on points, the others play on).', { type: 'resign' }, 'Resign');
  return composeTargeted(body, c);
}

const KIND_HELP = {
  argue: 'Put forward a new argument: say it in your own words, pick the scheme it fits, fill in its parts.',
  stmt: 'Argue for or against any statement on the board (the claim, a premise, a conclusion), as for the claim. Only schemes that can conclude it are offered.',
  attack: 'Answer one of an argument’s critical questions against it, backed by an argument of your own.',
  defend: 'Answer one of an argument’s critical questions in its favour, backed by an argument of your own.',
  question: 'Ask a critical question, or challenge a premise, without arguing: the argument stops counting until its author answers, unless the premise is already backed by an argument in force. Either way the question stays open until answered.',
  pass: 'Pass the turn.', resign: 'Give up the game.',
  evidence: 'Offer a claim of the record set for a statement of an argument on the board: your offer is your consent; the other player\'s consent admits it for consideration. To consent or withdraw, use the buttons of the evidence panel.',
};

// composeLLM is the composer of a language-model seat: the prompt to copy
// into any chatbot, and a box for its reply (the text protocol).
function composeLLM(box) {
  const c = ui.llm && ui.llm.key === ui.cKey ? ui.llm : (ui.llm = { key: ui.cKey, prompt: '', reply: '' });
  // A parse refusal changes no game move. Refresh its prompt when feedback
  // changes while retaining the pasted draft for correction.
  if (c.feedback !== (G.last_rejection || '')) { c.feedback = G.last_rejection || ''; c.prompt = ''; }
  box.innerHTML = `<div class="who">${esc(G.active)} <span class="muted">(language model)</span> to move</div>
    ${G.last_rejection ? `<div class="warn">Last move rejected: ${esc(G.last_rejection)}</div>` : ''}
    <p class="small">1. Copy this prompt into a language model (any chatbot).</p>
    <textarea id="llmprompt" readonly class="mono small" rows="7" placeholder="Loading the prompt…">${esc(c.prompt)}</textarea>
    <p><button id="llmcopy">Copy the prompt</button> ${keyFor(G.id) ? '' : `<a class="small" href="/api/games/${G.id}/prompt" target="_blank">open as text</a>`}</p>
    <p class="small">2. Paste its whole reply here. The move is the JSON object at the end.</p>
    <textarea id="llmreply" rows="6" placeholder="The model's reply">${esc(c.reply)}</textarea>
    <p><button class="primary" id="llmplay">Play the reply</button> <button class="link small" id="llmmanual">or make the move yourself</button></p>`;
  if (!c.prompt) fetch(`/api/games/${G.id}/prompt`, { headers: keyHeader(`/api/games/${G.id}/prompt`) }).then(r => r.text()).then(t => { c.prompt = t; const el = $('#llmprompt'); if (el && ui.llm === c) el.value = t; });
  $('#llmcopy').onclick = async () => { const t = $('#llmprompt'); try { await navigator.clipboard.writeText(t.value); toast('Copied.'); } catch (e) { t.select(); document.execCommand('copy'); toast('Copied.'); } };
  $('#llmreply').oninput = e => { c.reply = e.target.value; };
  $('#llmmanual').onclick = () => { ui.manual = true; renderComposer(); };
  $('#llmplay').onclick = async () => {
    if (ui.busy) return; ui.busy = true;
    const gameID = G.id;
    try {
      const r = await api(`/api/games/${G.id}/reply`, { reply: c.reply });
      const res = r.result || {};
      toast(res.accepted || res.abstained ? 'Played.' : res.pending ? 'Sent to the moderator.' : 'Rejected: ' + (res.error || '') + ' Copy the prompt again: it says why.', 8000);
      setState(r.state);
    } catch (e) {
      toast(e.message, 8000);
      // HTTP 400 parser errors still change the recorded repair feedback.
      // Read it now instead of leaving the cached prompt without the error.
      if (G && G.id === gameID) {
        try { const st = await api(`/api/games/${gameID}`); if (G && G.id === gameID) setState(st); } catch (_) { /* poll will retry */ }
      }
    }
    finally { ui.busy = false; }
  };
}

function composeSimple(body, text, action, label) {
  body.innerHTML = `<p>${esc(text)}</p><button class="primary" id="play1">${label}</button>`;
  $('#play1').onclick = () => submit(action);
}

// moveWeight is the weight a move made with a scheme takes in this game
// (refinement (4) of D094): an answer's is the argument's it answers; a
// modal variant's or a bridge's is the weight of the scheme it weighs as,
// as this game sets it; any other scheme's, its own.
function moveWeight(id) {
  let sc = SCHEME[id];
  if (sc.role === 'answer') return 'as the argument it answers';
  for (const seen = new Set([id]); sc.weighs_as && SCHEME[sc.weighs_as] && !seen.has(sc.weighs_as); sc = SCHEME[sc.weighs_as]) seen.add(sc.weighs_as);
  const w = ((G && G.config && G.config.weights) || {});
  return (w[sc.id] ?? w['*'] ?? sc.base_weight).toFixed(2);
}

function schemeOptions(ids, selected) {
  const official = ids.filter(i => !SCHEME[i].free), other = ids.filter(i => SCHEME[i].free);
  const opt = i => `<option value="${esc(i)}" ${i === selected ? 'selected' : ''}>${esc(SCHEME[i].name)} (${moveWeight(i)})</option>`;
  return `<option value="">— choose a scheme —</option><optgroup label="Walton schemes (NASCQ)">${official.map(opt).join('')}</optgroup>${other.length ? `<optgroup label="Other">${other.map(opt).join('')}</optgroup>` : ''}`;
}

function templateHTML(t) { return esc(t).replace(/\{(\w+)\}/g, '<span class="var">$1</span>'); }

function schemeTmpl(sc) {
  const rd = sc.carneades && sc.carneades.reads;
  return rd
    ? `<div class="tmpl">${rd.premises.map(p => '<div>' + templateHTML(p) + '</div>').join('')}
        ${(rd.assumptions || []).length ? '<div class="muted small">assumed: ' + rd.assumptions.map(templateHTML).join('; ') + '</div>' : ''}
        <div>∴ ${templateHTML(rd.conclusion)}</div>
        ${(rd.exceptions || []).length ? '<div class="muted small">unless: ' + rd.exceptions.map(templateHTML).join('; ') + '</div>' : ''}</div>`
    : `<div class="tmpl">${sc.premise_templates_en.filter((p, i) => !sc.free || i < 2).map(p => '<div>' + templateHTML(p) + '</div>').join('')}<div>∴ ${templateHTML(sc.conclusion_template_en)}</div></div>`;
}

function schemeCard(sc, cq) {
  const tmpl = schemeTmpl(sc);
  let why = '';
  if (cq) {
    const linked = (CQ[cq].backed_by || []).includes(sc.id);
    why = `<div class="small">${linked ? '🔗 linked in the NASCQ: this scheme backs answers to this question' : sc.thesis_independent ? '◎ thesis-independent: it can back an answer to any question' : ''}
      · semantic types: question <b>${esc(CQ[cq].semantic_type)}</b>, scheme <b>${esc(sc.semantic_type)}</b>${CQ[cq].semantic_type === sc.semantic_type ? ' ✓' : ''}</div>`;
  }
  // A scheme's evidence "required" is required only where the game requires
  // sources (GameConfig.RequireEvidence); elsewhere a source is recommended.
  const required = sc.evidence === 'required' && !!(G && G.config && G.config.require_evidence);
  const ev = sc.evidence ? `<div class="small">${required ? '<span class="req">Evidence required</span>'
    : sc.evidence === 'required' ? 'Evidence recommended (required only in a game that requires sources)' : 'Evidence recommended'}: ${esc(sc.evidence_note_en)}</div>` : '';
  return `<div class="schemecard"><b>${esc(sc.name)}</b> <span class="muted small">${esc(sc.id)} · ${esc(sc.semantic_type)}${sc.thesis_independent ? ' · thesis-independent' : ''}</span>
    <div class="small">${esc(sc.description_en || '')}</div>${tmpl}${why}${ev}</div>`;
}

function varInputs(sc, c, answerVar, fixedText) {
  if (!sc) return '';
  fixedText = fixedText || {};
  if (sc.free) {
    let h = '';
    for (let i = 1; i <= c.nP; i++) h += `<label>Premise ${i}</label><input type="text" data-var="P${i}" value="${esc(c.vars['P' + i] || '')}" placeholder="In your own words" list="stmtlist">`;
    if (c.nP < 6) h += '<button class="small" id="addp">Add a premise</button>';
    if (!answerVar) h += `<label>Conclusion</label><input type="text" data-var="C" value="${esc(c.vars.C || '')}" placeholder="What follows" list="stmtlist">`;
    return h + stmtDatalist();
  }
  const known = profileNames();
  const inputs = sc.variable_order.filter(v => v !== answerVar).map(v => {
    const spec = sc.variables[v];
    if (fixedText[v]) return `<label><span class="var">${esc(v)}</span> ${esc(spec.description)}</label><input type="text" disabled value="${esc(fixedText[v])}" title="The statement fixes it">`;
    if (G.profile && spec.type === 'agent') return `<label><span class="var">${esc(v)}</span> ${esc(spec.description)}</label><input type="text" disabled value="${esc(G.profile.agent)}" title="The game's agent (who decides)">`;
    const list = G.profile && spec.type === 'action' ? ' list="actionlist"' : '';
    const actor = (c.actors || {})[v] || (G.profile || {}).agent;
    const fresh = list && atomOf(c.vars[v]) && !known.has(atomOf(c.vars[v])) ? `<span class="small muted">A new action: the move declares it as ${esc(actor)}'s.</span>` : '';
    const actors = (G.profile || {}).actors || [];
    const whose = list && actors.length > 1 ? `<label class="small muted">If it is a new action, whose is it?</label><select data-actor="${esc(v)}">${actors.map(a => `<option value="${esc(a.id)}" ${actor === a.id ? 'selected' : ''}>${esc(a.id)}${a.id === G.profile.agent ? ' (the agent)' : ''}</option>`).join('')}</select>` : '';
    return `<label><span class="var">${esc(v)}</span> ${esc(spec.description)}</label><input type="text" data-var="${esc(v)}" value="${esc(c.vars[v] || '')}" placeholder="${spec.example_en ? 'e.g. ' + esc(spec.example_en) : esc(spec.type)}"${list}>${fresh}${whose}`;
  }).join('');
  const actions = G.profile ? `<datalist id="actionlist">${(G.profile.actions || []).filter(a => a.actor === G.profile.agent).map(a => `<option value="${esc(a.id)}">`).join('')}</datalist>` : '';
  const cmp = sc.comparison ? `<label>How is the alternative better?</label><select data-cmp="1">${['', 'surely', 'sooner', 'cheaper'].map(x => `<option value="${x}" ${c.comparison === x ? 'selected' : ''}>${x ? { surely: 'more surely', sooner: 'sooner', cheaper: 'at lower cost' }[x] : 'choose'}</option>`).join('')}</select>` : '';
  return inputs + actions + cmp;
}
function stmtDatalist() {
  return `<datalist id="stmtlist">${Object.values(G.statements).filter(s => !s.id.startsWith('undercut(')).slice(0, 300).map(s => `<option value="${esc(s.id.startsWith('text_') ? s.text : s.id)}">${esc(short(s.text, 80))}</option>`).join('')}</datalist>`;
}

function composeArgue(body, c) {
  const ids = META.schemes.filter(s => (!s.free || G.config.allow_other) && (!s.extended || G.config.extended)).map(s => s.id);
  const sc = SCHEME[c.scheme];
  body.innerHTML = `
    <label>1. Say it in your own words</label>
    <textarea id="nl" placeholder="e.g. According to the IPCC, the climate experts, human activity is warming the planet.">${esc(c.text)}</textarea>
    <button class="small" id="suggest">Which scheme fits?</button>
    <div class="suggest" id="sugg">${(c.suggestions || []).map(s => `<button class="small" data-pick="${esc(s.scheme_id)}" title="matched: ${esc(s.matched.join(', '))}">${esc(s.name)}</button>`).join('') || (c.suggestions ? '<span class="small muted">No cue words matched: choose a scheme yourself' + (G.config.allow_other ? ', or “Other”' : '') + '.</span>' : '')}</div>
    <label>2. Pick the scheme it fits</label>
    <select id="scheme">${schemeOptions(ids, c.scheme)}</select>
    ${sc ? schemeCard(sc) : ''}
    ${sc ? '<label>3. Fill in its parts: short phrases, as in the examples</label>' + varInputs(sc, c, '') : ''}
    ${sc ? evidenceInput(sc, c) : ''}
    ${whyInput(c)}
    <div id="preview"></div>
    <p><button class="primary" id="play1" disabled>Put forward this argument</button></p>`;
  wireComposer(body, c, () => buildArgue(c));
  $('#suggest').onclick = async () => {
    c.text = $('#nl').value;
    try { c.suggestions = (await api('/api/suggest', { text: c.text })).suggestions || []; renderComposer(); }
    catch (e) { toast(e.message); }
  };
  body.querySelector('#sugg').onclick = e => { const b = e.target.closest('[data-pick]'); if (b) { c.scheme = b.dataset.pick; renderComposer(); } };
}

// whyInput is the player's optional note on why they make the move; it is
// kept with the move's trace, as a human's counterpart of a language
// model's stated reasons.
function whyInput(c) {
  return `<label class="small muted">Why this move? (optional: kept with the move, for studying the game)</label><input type="text" id="why" value="${esc(c.why || '')}" placeholder="e.g. the tax is not feasible this year, so the argument falls">`;
}

function evidenceInput(sc, c) {
  const req = sc.evidence === 'required' && G.config.require_evidence;
  return `<label>Sources ${req ? '<span class="req">(required)</span>' : '(optional)'}: one per line</label><textarea id="ev" placeholder="${esc(sc.evidence_note_en || 'A citation or a link')}">${esc(c.evidence)}</textarea>${citeInput(c)}`;
}

function buildArgue(c) {
  if (!c.scheme) return null;
  return withProfile({ type: 'support', scheme_id: c.scheme, variable_bindings: { ...c.vars }, text: c.text, evidence: c.evidence.split('\n').map(x => x.trim()).filter(Boolean), evidence_refs: (c.refs || []).length ? c.refs : undefined }, SCHEME[c.scheme], c.actors);
}

// stmtOptions fetches (once per game version) the moves about a statement.
async function stmtOptions(stmt) {
  const key = G.id + '|' + G.version + '|s|' + stmt;
  ui.opts = ui.opts || {};
  if (!ui.opts[key]) ui.opts[key] = await api(`/api/games/${G.id}/stmt?id=${encodeURIComponent(stmt)}`);
  return ui.opts[key];
}

// composeStmt is the composer of an argument for or against a statement.
function composeStmt(body, c) {
  const list = G.board_statements || [];
  if (!list.length) { body.innerHTML = '<p class="muted">Nothing on the board yet: put forward an argument first.</p>'; return; }
  if (!list.includes(c.stmt)) { const pos = (c.stmt || '').replace(/^¬/, ''); c.stmt = list.includes(pos) ? pos : list.includes(G.claim) ? G.claim : list[0]; }
  c.dir = c.dir || 'for';
  const key = G.id + '|' + G.version + '|s|' + c.stmt;
  if (!(ui.opts && ui.opts[key])) {
    body.innerHTML = '<p class="muted">Loading the schemes that fit…</p>';
    stmtOptions(c.stmt).then(() => { if (ui.c === c) renderComposer(); }).catch(e => toast(e.message));
    return;
  }
  const sm = ui.opts[key];
  const opts = c.dir === 'for' ? sm.for : sm.against;
  const schemes = opts.map(o => o.scheme).filter(i => !SCHEME[i].free || G.config.allow_other);
  if (!schemes.includes(c.scheme)) c.scheme = '';
  const o = opts.find(x => x.scheme === c.scheme);
  const sc = SCHEME[c.scheme];
  const label = id => (id === G.claim ? 'The claim: ' : '') + short(stmtText(id), 90);
  const ch = (sm.challenges || []).filter(x => x.owner !== G.active);
  body.innerHTML = `
    <label>1. The statement</label>
    <select id="stmt">${list.map(id => `<option value="${esc(id)}" ${id === c.stmt ? 'selected' : ''}>${esc(label(id))}</option>`).join('')}</select>
    <div class="seg small" id="dir"><button data-dir="for" class="${c.dir === 'for' ? 'on' : ''}">For it</button><button data-dir="against" class="${c.dir === 'against' ? 'on' : ''}">Against it</button></div>
    <div class="answerbox">You argue that <b>${rich((c.dir === 'for' ? sm.text : sm.opposite_text || '').replace(/\.$/, ''))}</b>.
      ${ch.length ? `<div class="small">Or, without an argument: ${ch.map(x => `<button class="link" data-chal="${esc(x.arg)}|${esc(x.cq)}">${esc(x.name === 'Challenge' ? 'challenge it' : 'ask the ' + x.name.replace(/ Question$/, ''))} (${esc(x.owner)}'s ${esc(x.arg)})</button>`).join(', ')}: ${esc(ch[0].owner)} must then argue for it.</div>` : ''}</div>
    <label>2. The scheme (only those whose conclusion can be this statement)</label>
    <select id="scheme">${schemeOptions(schemes, c.scheme)}</select>
    ${sc ? schemeCard(sc) : ''}
    ${sc ? `<label>3. In your own words (optional)</label><textarea id="nl">${esc(c.text)}</textarea>` : ''}
    ${sc ? '<label>4. Fill in its other parts' + (sc.answer_variable ? ` (<span class="var">${esc(sc.answer_variable)}</span> is the statement, filled in for you)` : o && o.fixed ? ' (the statement fixes ' + Object.keys(o.fixed).map(v => `<span class="var">${esc(v)}</span>`).join(', ') + ')' : '') + '</label>' + varInputs(sc, c, sc.answer_variable, o && o.fixed_text) : ''}
    ${sc ? evidenceInput(sc, c) : ''}
    ${whyInput(c)}
    <div id="preview"></div>
    <p><button class="primary" id="play1" disabled>Argue ${c.dir === 'for' ? 'for' : 'against'} it</button></p>`;
  $('#stmt').onchange = e => { c.stmt = e.target.value; c.scheme = ''; c.vars = {}; renderComposer(); };
  $('#dir').onclick = e => { const b = e.target.closest('[data-dir]'); if (b) { c.dir = b.dataset.dir; c.scheme = ''; c.vars = {}; renderComposer(); } };
  body.querySelectorAll('[data-chal]').forEach(b => b.onclick = () => { const [arg, cq] = b.dataset.chal.split('|'); ui.c = newComposer('question'); ui.c.target = arg; ui.c.wantCQ = cq; ui.c.wantStmt = c.stmt; renderComposer(); });
  wireComposer(body, c, () => buildStmt(c, o));
}

function buildStmt(c, o) {
  if (!c.scheme) return null;
  const vars = { ...c.vars };
  for (const v of Object.keys((o && o.fixed) || {})) delete vars[v];
  return withProfile({ type: c.dir === 'for' ? 'support' : 'attack', target_stmt_id: c.stmt, scheme_id: c.scheme, variable_bindings: vars, text: c.text, evidence: c.evidence.split('\n').map(x => x.trim()).filter(Boolean), evidence_refs: (c.refs || []).length ? c.refs : undefined }, SCHEME[c.scheme], c.actors);
}

// moveOptions fetches (once per game version) the critical questions the
// player to move can raise or answer about an argument.
async function moveOptions(target) {
  const key = G.id + '|' + G.version + '|' + target;
  ui.opts = ui.opts || {};
  if (!ui.opts[key]) ui.opts[key] = await api(`/api/games/${G.id}/moves?target=${encodeURIComponent(target)}`);
  return ui.opts[key];
}

function composeTargeted(body, c) {
  const kind = c.kind; // attack, defend, question
  const fits = o => kind === 'question' ? o.question : o.schemes.length > 0;
  const tlist = Object.values(G.arguments).filter(a => a.role === 'main' && a.cqs.length).map(a => a.id)
    .sort((x, y) => (+x.slice(1)) - (+y.slice(1)));
  if (!tlist.length) { body.innerHTML = `<p class="muted">Nothing to ${kind} yet: put forward an argument first.</p>`; return; }
  if (!tlist.includes(c.target)) { c.target = tlist[tlist.length - 1]; c.opt = ''; }
  const key = G.id + '|' + G.version + '|' + c.target;
  if (!(ui.opts && ui.opts[key])) {
    body.innerHTML = '<p class="muted">Loading the critical questions…</p>';
    moveOptions(c.target).then(() => { if (ui.c === c) renderComposer(); }).catch(e => toast(e.message));
    return;
  }
  const opts = ui.opts[key].filter(fits);
  if (!opts.length) {
    body.innerHTML = `<label>1. The argument</label><select id="target">${tlist.map(t => `<option value="${esc(t)}" ${t === c.target ? 'selected' : ''}>${esc(argTitle(t))}: ${esc(short(stmtText(G.arguments[t].conclusion), 60))}</option>`).join('')}</select>
      <p class="muted">No critical question about ${esc(c.target)} can be ${kind === 'question' ? 'asked alone (exceptions and counterclaims need an argument)' : 'answered'} now.</p>`;
    $('#target').onchange = e => { c.target = e.target.value; c.opt = ''; renderComposer(); };
    return;
  }
  if (c.wantCQ) { const w = opts.find(x => x.cq === c.wantCQ && (!c.wantStmt || x.stmt === c.wantStmt)) || opts.find(x => x.cq === c.wantCQ); if (w) c.opt = optKey(w); c.wantCQ = c.wantStmt = ''; }
  if (!opts.some(o => optKey(o) === c.opt)) c.opt = optKey(opts[0]);
  const o = opts.find(x => optKey(x) === c.opt);
  const q = CQ[o.cq];
  const a = G.arguments[c.target];
  const answer = kind === 'question' ? '' : kind === 'attack' ? o.attack_text : o.defence_text;
  const schemes = o.schemes;
  if (kind !== 'question' && !schemes.includes(c.scheme)) c.scheme = '';
  const sc = SCHEME[c.scheme];
  const what = { attack: 'an answer against it (a negative answer)', defend: 'an answer in its favour (a positive answer)', question: 'the question alone: the proponent must answer it' }[kind];
  body.innerHTML = `
    <label>1. The argument</label>
    <select id="target">${tlist.map(t => `<option value="${esc(t)}" ${t === c.target ? 'selected' : ''}>${esc(argTitle(t))}: ${esc(short(stmtText(G.arguments[t].conclusion), 60))}</option>`).join('')}</select>
    <div class="small muted">∴ ${esc(stmtText(a.conclusion))}</div>
    <label>2. The critical question</label>
    <select id="opt">${opts.map(x => `<option value="${esc(optKey(x))}" ${optKey(x) === c.opt ? 'selected' : ''}>${esc(CQ[x.cq].name.replace(/ Question$/, ''))}${x.stmt ? ': ' + esc(short(stmtText(x.stmt), 60)) : ''}</option>`).join('')}</select>
    <div class="answerbox"><b>${esc(questionOf(a, o.cq))}</b><div class="small muted">You give ${what}.</div>
      ${answer ? `<div>Your answer: <b>${esc(plain(answer))}</b></div>` : ''}</div>
    ${kind === 'question' ? '' : `
      <label>3. The scheme that backs your answer (from the NASCQ links)</label>
      <select id="scheme">${schemeOptions(schemes, c.scheme)}</select>
      ${sc ? schemeCard(sc, o.cq) : ''}
      ${sc ? `<label>4. In your own words (optional)</label><textarea id="nl">${esc(c.text)}</textarea>` : ''}
      ${sc ? '<label>5. Fill in its other parts' + (sc.answer_variable ? ` (<span class="var">${esc(sc.answer_variable)}</span> is your answer, filled in for you)` : fixedOf(o, kind, c.scheme) ? ' (the answer fixes ' + Object.keys(fixedOf(o, kind, c.scheme)).map(v => `<span class="var">${esc(v)}</span>`).join(', ') + ')' : '') + '</label>' + varInputs(sc, c, sc.answer_variable, fixedOf(o, kind, c.scheme)) : ''}
      ${sc ? evidenceInput(sc, c) : ''}`}
    ${whyInput(c)}
    <div id="preview"></div>
    <p><button class="primary" id="play1" disabled>${{ attack: 'Attack', defend: 'Defend', question: 'Ask' }[kind]}</button></p>`;
  $('#target').onchange = e => { c.target = e.target.value; c.opt = ''; renderComposer(); };
  $('#opt').onchange = e => { c.opt = e.target.value; renderComposer(); };
  wireComposer(body, c, () => buildTargeted(c, o));
}

// fixedOf are the parts an answer of the given kind with the scheme fixes
// (variable -> words), or null.
function fixedOf(o, kind, scheme) {
  const f = o && o.fixed && o.fixed[kind === 'defend' ? 'support' : kind];
  return f && f[scheme] ? f[scheme] : null;
}

function questionOf(a, cqid) { const x = a.cqs.find(y => y.cq === cqid); return x ? x.question : CQ[cqid].question_template_en; }

function buildTargeted(c, o) {
  const base = { answers_cq_id: o.cq, target_arg_id: c.target, target_premise_id: o.locus === 'premise' ? o.stmt : '' };
  if (c.kind === 'question') return { type: 'question', ...base };
  if (!c.scheme) return null;
  const vars = { ...c.vars };
  for (const v of Object.keys(fixedOf(o, c.kind, c.scheme) || {})) delete vars[v];
  return withProfile({ type: c.kind === 'defend' ? 'support' : 'attack', scheme_id: c.scheme, ...base, variable_bindings: vars, text: c.text, evidence: c.evidence.split('\n').map(x => x.trim()).filter(Boolean), evidence_refs: (c.refs || []).length ? c.refs : undefined, comparison: c.comparison || undefined }, SCHEME[c.scheme], c.actors);
}

function wireComposer(body, c, build) {
  const sel = $('#scheme', body);
  if (sel) sel.onchange = e => { c.scheme = e.target.value; c.vars = {}; renderComposer(); };
  const nl = $('#nl', body); if (nl) nl.oninput = () => { c.text = nl.value; };
  const why = $('#why', body); if (why) why.oninput = () => { c.why = why.value; };
  const ev = $('#ev', body); if (ev) ev.oninput = () => { c.evidence = ev.value; schedulePreview(c, build); };
  body.querySelectorAll('[data-cite]').forEach(x => x.onchange = () => { c.refs = [...body.querySelectorAll('[data-cite]:checked')].map(y => y.dataset.cite); schedulePreview(c, build); });
  body.querySelectorAll('[data-var]').forEach(inp => inp.oninput = () => { c.vars[inp.dataset.var] = inp.value; schedulePreview(c, build); });
  const cmp = body.querySelector('[data-cmp]'); if (cmp) cmp.onchange = () => { c.comparison = cmp.value; schedulePreview(c, build); };
  body.querySelectorAll('[data-actor]').forEach(sel => sel.onchange = () => { (c.actors = c.actors || {})[sel.dataset.actor] = sel.value; schedulePreview(c, build); });
  const addp = $('#addp', body); if (addp) addp.onclick = () => { c.nP++; renderComposer(); };
  $('#play1', body).onclick = () => { const a = build(); if (a) submit(a); };
  schedulePreview(c, build, 0);
}

function schedulePreview(c, build, delay = 350) {
  clearTimeout(schedulePreview.t);
  schedulePreview.t = setTimeout(async () => {
    const a = build(); const box = $('#preview'); const btn = $('#play1');
    if (!box) return;
    if (!a) { box.innerHTML = ''; btn.disabled = true; return; }
    const seq = ++ui.previewSeq;
    let p;
    try { p = await api(`/api/games/${G.id}/preview`, { action: a }); } catch (e) { p = { ok: false, error: e.message }; }
    if (seq !== ui.previewSeq || !$('#preview')) return;
    const changes = (p.changes || []).slice(0, 8).map(x => `<div class="chg">${lbl(x.before === 'new' ? 'undecided' : x.before)} → ${lbl(x.after)} ${esc(short(x.text, 70))}</div>`).join('');
    const deltas = p.deltas && Object.keys(p.deltas).length ? `<div class="small">${pointsNote() ? '<span title="' + esc(pointsNote()) + '">Points (they do not decide this game)</span>' : 'Scores'}: ${Object.entries(p.deltas).map(([k, v]) => `${esc(k)} ${v > 0 ? '+' : ''}${v.toFixed(1)}`).join(', ')}</div>` : '';
    box.innerHTML = `<div class="preview ${p.ok ? 'ok' : 'bad'}">
      ${p.conclusion ? `<div>You argue that <b>C</b>: ${rich(p.conclusion)}</div>` : ''}
      ${p.premises && p.premises.length ? '<div class="small">because</div><ol>' + p.premises.map(x => `<li>${rich(x)}</li>`).join('') + '</ol>' : ''}
      ${p.effect && (a.target_arg_id || a.target_stmt_id) ? `<div>∴ <b>${rich(p.effect)}</b></div>` : ''}
      ${p.ok ? `<div class="small" style="margin-top:6px">${changes ? 'What changes:' : 'Legal move.'}</div>${changes}${deltas}` : `<div class="warn">${esc(p.error)}</div>`}</div>`;
    btn.disabled = !p.ok;
  }, delay);
}

async function submit(action) {
  if (ui.busy) return;
  ui.busy = true;
  try {
    const r = await api(`/api/games/${G.id}/move`, { action, why: (ui.c && ui.c.why) || '' });
    const res = r.result || {};
    if (res.pending) toast('Sent to the moderator.');
    else if (!res.accepted) toast('Rejected: ' + (res.error || ''), 6000);
    else if (res.arg_ids && res.arg_ids.length) {
      const a = r.state.arguments[res.arg_ids[0]];
      if (a) { ui.focus = a.conclusion; ui.crumbs = [...ui.crumbs, a.conclusion].slice(-8); }
    }
    if (res.accepted) ui.c = null;
    setState(r.state);
  } catch (e) { toast(e.message, 6000); }
  finally { ui.busy = false; }
}

// ---------------------------------------------------------------------------
// The NASCQ: schemes, critical questions and their links
// ---------------------------------------------------------------------------
function renderNASCQ() {
  const sel = ui.nsel || (ui.nsel = { kind: 'scheme', id: META.schemes[0].id });
  const list = (items, kind) => items.map(x => `<button class="${sel.kind === kind && sel.id === x.id ? 'on' : ''}" data-n="${kind}" data-id="${esc(x.id)}">${esc(x.name)}${x.optional ? ' <span class="muted small">(optional)</span>' : ''}</button>`).join('');
  $('#main').innerHTML = `<div class="nascq">
    <div><div class="panel"><h2>Schemes</h2><div class="list">${list(META.schemes, 'scheme')}</div>
      <h2 style="margin-top:14px">Critical questions</h2><div class="list">${list(META.cqs, 'cq')}</div></div></div>
    <div><div class="panel"><h2>The network</h2>${networkSVG(sel)}
      <div class="legend small"><span><i class="locus-premise" style="background:#3157d5"></i>asks about a premise</span><span><i style="background:#c4302b"></i>an exception</span><span><i style="background:#9a6700"></i>the conclusion</span><span><i style="background:#8250df"></i>the inference</span><span><i style="border-top:2px dashed #1a7f37;height:0"></i>backs answers (link)</span></div>
      <p class="small muted">Thesis-independent schemes back every question; their links are not drawn. Click a node to see it.</p></div>
      <div class="panel">${sel.kind === 'scheme' ? schemeDetail(SCHEME[sel.id]) : cqDetail(CQ[sel.id])}</div></div></div>`;
  $('#main').onclick = e => {
    const b = e.target.closest('[data-n]');
    if (b) { ui.nsel = { kind: b.dataset.n, id: b.dataset.id }; renderNASCQ(); }
  };
}

function networkSVG(sel) {
  const S = META.schemes, Q = META.cqs;
  const rowH = 26, h = Math.max(S.length, Q.length) * rowH + 20, w = 760, xs = 190, xq = 560;
  const ys = {}, yq = {};
  S.forEach((s, i) => (ys[s.id] = 20 + i * (h - 40) / Math.max(1, S.length - 1)));
  Q.forEach((q, i) => (yq[q.id] = 14 + i * rowH));
  const hot = (s, q) => (sel.kind === 'scheme' && sel.id === s) || (sel.kind === 'cq' && sel.id === q);
  let edges = '';
  for (const q of Q) for (const a of q.asked_of) {
    const cls = `edge locus-${a.locus} ${hot(a.scheme, q.id) ? 'hot' : 'dim'}`;
    edges += `<path class="${cls}" d="M${xs + 6},${ys[a.scheme]} C${xs + 160},${ys[a.scheme]} ${xq - 160},${yq[q.id]} ${xq - 6},${yq[q.id]}"><title>${esc(q.name)} asked of ${esc(SCHEME[a.scheme].name)} (${esc(a.locus)}${a.pattern ? ': ' + esc(a.pattern) : ''})</title></path>`;
  }
  for (const q of Q) for (const sid of q.backed_by) {
    const cls = `edge backup ${hot(sid, q.id) ? 'hot' : 'dim'}`;
    edges += `<path class="${cls}" d="M${xs + 6},${ys[sid] + 4} C${xs + 200},${ys[sid] + 40} ${xq - 200},${yq[q.id] + 30} ${xq - 6},${yq[q.id] + 3}"><title>${esc(SCHEME[sid].name)} backs answers to ${esc(q.name)}</title></path>`;
  }
  const nodes = S.map(s => `<g data-n="scheme" data-id="${esc(s.id)}" style="cursor:pointer"><circle cx="${xs}" cy="${ys[s.id]}" r="5" fill="${s.thesis_independent ? '#1a7f37' : '#3157d5'}"></circle><text x="${xs - 10}" y="${ys[s.id] + 4}" text-anchor="end" font-weight="${sel.id === s.id ? 700 : 400}">${esc(short(s.name.replace(/^Argument from /, ''), 26))}</text></g>`).join('')
    + Q.map(q => `<g data-n="cq" data-id="${esc(q.id)}" style="cursor:pointer"><rect x="${xq - 4}" y="${yq[q.id] - 4}" width="8" height="8" fill="#8250df"></rect><text x="${xq + 10}" y="${yq[q.id] + 4}" font-weight="${sel.id === q.id ? 700 : 400}">${esc(short(q.name.replace(/ Question$/, ''), 28))}</text></g>`).join('');
  return `<div class="netwrap"><svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${edges}${nodes}</svg></div>`;
}

function schemeDetail(s) {
  if (!s) return '';
  const vars = [...s.variable_order, ...(s.answer_variable && !s.variable_order.includes(s.answer_variable) ? [s.answer_variable] : [])].map(v => `<tr><td><span class="var">${esc(v)}</span></td><td>${esc(s.variables[v].type)}</td><td>${esc(s.variables[v].description)}${v === s.answer_variable ? ' <span class="muted">(the answer, when it answers a question)</span>' : ''}</td><td class="muted">${s.variables[v].example_en ? 'e.g. ' + esc(s.variables[v].example_en) : ''}</td></tr>`).join('');
  const asked = s.asked.map(a => `<tr><td><button class="link" data-n="cq" data-id="${esc(a.cq)}">${esc(CQ[a.cq].name)}</button></td><td>${esc(a.locus)}</td><td class="mono">${esc(a.pattern || '')}</td><td>${esc(CQ[a.cq].question_template_en)}</td></tr>`).join('');
  const cn = s.carneades;
  return `<h2>${esc(s.name)} <span class="muted small mono">${esc(s.id)}</span></h2>
    <p>${esc(s.description_en || '')}</p>
    <p class="small">Semantic type <b>${esc(s.semantic_type)}</b> · weight ${s.base_weight.toFixed(2)}${s.thesis_independent ? ' · thesis-independent (backs every question)' : ''}${s.answer_variable ? ` · answer variable <span class="var">${esc(s.answer_variable)}</span>` : ''}${s.evidence ? ` · evidence ${esc(s.evidence)}: ${esc(s.evidence_note_en)}` : ''}</p>
    <div class="schemecard">${schemeTmpl(s)}</div>
    <h3>Variables</h3><table>${vars}</table>
    <h3>Critical questions asked of it</h3><table><tr><th>Question</th><th>About</th><th>Formula</th><th>Text</th></tr>${asked || '<tr><td colspan=4 class="muted">None</td></tr>'}</table>
    <h3>Backs answers to</h3><p>${s.thesis_independent ? 'every question (thesis-independent)' : s.backs.map(q => `<button class="link" data-n="cq" data-id="${esc(q)}">${esc(CQ[q].name)}</button>`).join(', ') || 'no question yet'}</p>
    ${cn ? `<h3>Carneades scheme ${esc(cn.id)}</h3><table>
      <tr><th>Premises</th><td class="mono">${(cn.premises || []).map(esc).join('<br>')}</td></tr>
      <tr><th>Assumptions</th><td class="mono">${(cn.assumptions || []).map(esc).join('<br>') || '—'}</td></tr>
      <tr><th>Exceptions</th><td class="mono">${(cn.exceptions || []).map(esc).join('<br>') || '—'}</td></tr>
      <tr><th>Conclusion</th><td class="mono">${(cn.conclusions || []).map(esc).join('<br>')}</td></tr></table>` : ''}
    ${s.cues_en && s.cues_en.length ? `<h3>Cue words (scheme suggestions)</h3><p class="small">${s.cues_en.map(esc).join(', ')}</p>` : ''}`;
}

function cqDetail(q) {
  if (!q) return '';
  const asked = q.asked_of.map(a => `<tr><td><button class="link" data-n="scheme" data-id="${esc(a.scheme)}">${esc(SCHEME[a.scheme].name)}</button></td><td>${esc(a.locus)}</td><td class="mono">${esc(a.pattern || '')}</td></tr>`).join('');
  const ti = META.schemes.filter(s => s.thesis_independent).map(s => s.name);
  return `<h2>${esc(q.name)} <span class="muted small mono">${esc(q.id)}</span></h2>
    <p><b>${esc(q.question_template_en)}</b></p>
    <p class="small">Semantic type <b>${esc(q.semantic_type)}</b>. A negative answer ${esc(q.caes_mapping.negative_answer_type)}s; a positive answer supports.</p>
    <h3>Asked of</h3><table><tr><th>Scheme</th><th>About</th><th>Formula</th></tr>${asked}</table>
    <h3>Answers backed by</h3><p>${q.backed_by.map(s => `<button class="link" data-n="scheme" data-id="${esc(s)}">${esc(SCHEME[s].name)}</button> (linked)`).join(', ')}${q.backed_by.length ? ', and ' : ''}the thesis-independent schemes: ${ti.map(esc).join(', ')}.</p>`;
}

// ---------------------------------------------------------------------------
// How it works
// ---------------------------------------------------------------------------
function renderRules() {
  $('#main').innerHTML = `<div class="rules panel">
  <h2>How WAG works</h2>
  <p><b>Arguments are built from Walton's argumentation schemes.</b> You may write your argument in your own words first; then you choose the scheme it fits from the official list (the NASCQ) and break your words into the scheme's parts, its variables. The engine instantiates the scheme in Carneades: its premises, its assumptions and its exceptions become statements on the board, and every statement is labelled IN, OUT or UNDECIDED after every move.</p>
  <p><b>Every scheme has critical questions, and each question is linked to the schemes that can back an answer to it.</b> The NASCQ (Pyon &amp; Ri 2022) records both links: <i>ask</i> edges (which questions apply to an argument made with a scheme, and which part of it each is about) and <i>backup</i> edges (which schemes can support an answer). Thesis-independent schemes (expert opinion and position to know) can back an answer to any question. Analogy is not one: in its two-case form (decision D001, since change 6 (a)), its links (D057) let it back an answer to every question of the core game asked at a premise, an assumption or an exception, and to its own other-case question, with a counter-analogy; it answers neither rebuttal question at a conclusion (side effects, opposite consequences), which a consequence argument answers, nor the bridges' finding-out-first question. An extended scheme's questions are answered by the thesis-independent schemes and Other only. The schemes and questions tab shows the whole network.</p>
  <p><b>A critical question is about one part of the argument</b> (Gordon, Prakken &amp; Walton 2007):</p>
  <ul>
    <li>a <b>premise</b> (or assumption): it holds by presumption; asking the question makes it OUT until the proponent answers; arguing the negative answer undermines it;</li>
    <li>an <b>exception</b>: it does not hold unless someone argues it, so whoever raises it must argue for it; if it holds, the argument is undercut;</li>
    <li>the <b>conclusion</b>: the negative answer is a rebuttal, decided by weight under the proof standard;</li>
    <li>the <b>inference</b>: the negative answer undercuts the argument.</li>
  </ul>
  <p><b>Answers are arguments too.</b> A negative answer attacks, a positive answer defends, and either one is a new instance of a scheme with its own critical questions. So a dispute deepens: each answer protects the part above it until it is knocked out.</p>
  <p><b>Moves:</b> New argument · For / against (argue for or against any statement on the board, the claim included) · Attack (answer a question against an argument) · Defend (answer it in the argument's favour) · Ask (a question without an answer: the proponent must answer) · Pass · Resign.</p>
  <p><b>Any premise can be challenged.</b> Walton's critical questions point at the typical weak spots of a scheme, which are often its exceptions and its conclusion; practical reasoning, for example, has five, and only one (possibility) is about one of its premises. With the option <i>Any premise can be questioned</i> (on by default), the generic <i>Premise Acceptability</i> question is asked of every premise that no question of the scheme is about.</p>
  <p><b>How to read the English.</b> The players' own words appear in ‘single quotes’; a statement inside another statement in “double quotes”, and one nested deeper in [brackets], shortened. On an argument, its conclusion is called C, so its premises read “‘The IPCC’ says that C” rather than repeating it.</p>
  <p><b>Who plays.</b> A seat is a person in this browser; a <i>language model</i> (you copy the seat's prompt into any chatbot and paste its reply back: the text protocol, <span class="mono">docs/protocol.md</span>); a model through its provider's API (Gemini, Claude, OpenAI, DeepSeek, a local server: when the server runs with <span class="mono">--model</span>, <span class="mono">--models</span> or <span class="mono">--claude</span>; docs/llm.md); or a <i>rule bot</i>, which plays legal moves with placeholder words and tests the rules, not the arguments.</p>
  <p><b>Options:</b> the <i>Other</i> scheme lets players write premises and a conclusion freely when no listed scheme fits (it has generic questions, and its arguments are exported for mining new schemes); a <i>moderator</i> approves or rejects each move, may set its weight, and may accept or reject statements (Gordon &amp; Walton 2006); <i>evidence</i> can be required for schemes such as expert opinion.</p>
  <p><b>Winning</b> depends on the mode: points (once per move, or kept live), a debate on a claim (pro carries the burden of proof; the verdict decides), a critical-question duel (an unanswered question loses), solo belief revision, and more. See <span class="mono">docs/game-rules.md</span>.</p>
  </div>`;
}

init().catch(e => { document.body.innerHTML = '<p style="padding:20px">Cannot reach the WAG server: ' + esc(e.message) + '</p>'; });

// ---------------------------------------------------------------------------
// Evidence (docs/e1-evidence.md): the record set, the bindings, the acts
// ---------------------------------------------------------------------------

// evidencePanel shows a game's record set and the bindings its players made
// (choice 12): every part a binding's revision covers, its full revision
// and who has consented. Excerpts, claims, labels and references are data:
// shown as text (esc), never through rich, never as a link.
function evidencePanel() {
  const e = G.evidence;
  const byId = (list, id) => (list || []).find(x => x.id === id) || {};
  const src = id => byId(e.sources, id);
  const rep = id => byId(e.representations, id);
  const art = id => byId(e.artifacts, id);
  const claim = id => byId(e.claims, id);
  const mover = !G.over && !G.inspect && G.can_move ? G.active : '';
  const sources = (e.sources || []).map(s => `<li><b>${esc(s.label)}</b> <span class="muted">(${esc(s.kind)}, ${esc(s.id)})</span><div class="mono small">${esc(s.reference)}</div></li>`).join('');
  const claims = (e.claims || []).map(c => {
    const r = rep(c.representation_id), a = art(r.artifact_id);
    return `<li><span class="mono">${esc(c.id)}</span>: ${esc(c.mode)}, from ${esc(src(c.attributed_to).label || c.attributed_to)} <span class="muted">(${esc(r.kind)} ${esc(c.representation_id)} of ${esc(a.revision)}, ${esc(a.capture_status)})</span><blockquote class="small">${esc(c.text)}</blockquote><div class="small muted">Scope: ${esc(c.scope)}</div></li>`;
  }).join('');
  const deps = (e.dependencies || []).map(d => `<li><span class="mono">${esc(d.id)}</span>: ${esc(d.relation)}, ${(d.artifact_ids || []).map(esc).join(' and ')}${d.rationale ? ' — ' + esc(d.rationale) : ''}</li>`).join('');
  const bindings = (e.bindings || []).map(b => {
    const t = b.target || {}, c = claim(b.claim_id), mine = (b.consents || []).includes(mover);
    const state = b.admitted ? '<b>admitted for consideration</b>' : b.withdrawn ? 'not admitted: a consent was withdrawn' : 'offered, not admitted';
    const act = !mover ? '' : mine ? `<button class="small" data-evact="evidence_withdraw" data-binding="${esc(b.id)}" data-rev="${esc(b.revision)}">Withdraw ${esc(mover)}'s consent</button>`
      : `<button class="small primary" data-evact="evidence_consent" data-binding="${esc(b.id)}" data-rev="${esc(b.revision)}">Consent as ${esc(mover)}</button>`;
    return `<li><span class="mono">${esc(b.id)}</span> (${state}): ${esc(b.role)} at <span class="mono">${esc(t.argument_id)}</span>'s ${esc(t.kind)} <span class="mono">${esc(t.proposition)}</span>
      <div class="small">Claim <span class="mono">${esc(b.claim_id)}</span>: “${esc(c.text || '')}”</div>
      <div class="small">Interpretation: ${esc(b.interpretation)}</div>
      <div class="small">Warrant: ${esc(b.warrant)}</div>
      <div class="small muted">Offered by ${esc(b.offered_by)}; consents: ${(b.consents || []).map(esc).join(', ') || 'none'}; the argument's revision <span class="mono">${esc(t.argument_revision)}</span></div>
      <div class="small muted">Revision <span class="mono">${esc(b.revision)}</span></div>${act}</li>`;
  }).join('');
  return `<div class="panel evidence"><h2>Evidence: ${esc(e.name)}</h2>
    <p class="small muted">Material for consideration only (D076): a binding is admitted when both players consent to its exact revision; admission sets no label, weight or assumption. Context ${esc(e.context)}, policy ${esc(e.policy)}; the record set's SHA-256 <span class="mono">${esc(e.sha256)}</span>.</p>
    <h3>Sources</h3><ul class="small">${sources || '<li class="muted">None.</li>'}</ul>
    <h3>Claims</h3><ul class="small">${claims || '<li class="muted">None.</li>'}</ul>
    ${deps ? `<h3>Dependencies</h3><ul class="small">${deps}</ul>` : ''}
    <h3>Bindings</h3><ul class="small">${bindings || '<li class="muted">None offered yet.</li>'}</ul></div>`;
}

// refsHTML shows the bindings an argument cites, each admitted or
// withdrawn, and the mark of an argument no longer grounded by admitted
// evidence (choice 8), which changes no label.
function refsHTML(a) {
  if (!(a.evidence_refs || []).length) return '';
  const refs = a.evidence_refs.map(r => `<span class="mono">${esc(r.binding)}</span> ${r.admitted ? '(admitted)' : '<span class="muted">(withdrawn)</span>'}`).join('; ');
  return `<div class="ev">Bindings cited: ${refs}</div>${a.ungrounded ? '<div class="warn small">No longer grounded by admitted evidence: each binding it cites was withdrawn. It stands on its scheme and questions as before.</div>' : ''}`;
}

// citeInput offers the admitted bindings for a move to cite.
function citeInput(c) {
  const admitted = ((G.evidence || {}).bindings || []).filter(b => b.admitted);
  if (!admitted.length) return '';
  return `<label>Cite admitted bindings (support or oppose, agreeing with what the move concludes)</label>${admitted.map(b => `<label class="inline small"><input type="checkbox" data-cite="${esc(b.id)}" ${(c.refs || []).includes(b.id) ? 'checked' : ''}> <span class="mono">${esc(b.id)}</span>: ${esc(b.role)} at ${esc((b.target || {}).argument_id)}'s ${esc((b.target || {}).kind)} ${esc((b.target || {}).proposition)}</label>`).join('')}`;
}

// composeOffer is the form of an offer: a claim of the record set for a
// statement of an argument on the board, with a role, an interpretation
// and a warrant.
function composeOffer(body, c) {
  const e = G.evidence;
  const args = Object.values(G.arguments).filter(a => a.role === 'main' && a.move >= 0).map(a => a.id);
  c.offer = c.offer || { claim_id: ((e.claims || [])[0] || {}).id || '', argument_id: args[0] || '', kind: 'premise', statement: '', role: 'support', interpretation: '', warrant: '' };
  const o = c.offer, a = G.arguments[o.argument_id] || {};
  // An argument's assumptions are offered as kind assumption, its other
  // premises as kind premise; its inference is undercut(A), made or not.
  const assumed = a.assumptions || [];
  const stmts = { premise: (a.premises || []).filter(p => !assumed.includes(p)), assumption: assumed, exception: a.exceptions || [], conclusion: a.conclusion ? [a.conclusion] : [], inference: a.id ? [a.undercutter || `undercut(${a.id})`] : [] }[o.kind] || [];
  if (!stmts.includes(o.statement)) o.statement = stmts[0] || '';
  const opt = (v, cur, label) => `<option value="${esc(v)}" ${v === cur ? 'selected' : ''}>${esc(label || v)}</option>`;
  body.innerHTML = `<label>Claim of the record set</label><select id="oclaim">${(e.claims || []).map(x => opt(x.id, o.claim_id, x.id + ': ' + short(x.text, 60))).join('')}</select>
    <label>Argument</label><select id="oarg">${args.map(x => opt(x, o.argument_id)).join('')}</select>
    <label>Its part</label><select id="okind">${['premise', 'assumption', 'exception', 'conclusion', 'inference'].map(x => opt(x, o.kind)).join('')}</select>
    <label>Statement</label><select id="ostmt">${stmts.map(x => opt(x, o.statement, x)).join('')}</select>
    <label>Role</label><select id="orole">${['support', 'oppose', 'context', 'definition'].map(x => opt(x, o.role)).join('')}</select>
    <label>Interpretation: what the claim is offered as showing</label><textarea id="ointerp">${esc(o.interpretation)}</textarea>
    <label>Warrant: why it would bear on the statement</label><textarea id="owarrant">${esc(o.warrant)}</textarea>
    <p><button class="primary" id="ooffer">Offer</button></p>`;
  const on = (id, k, again) => { const el = $(id, body); el.onchange = el.oninput = () => { o[k] = el.value; if (again) composeOffer(body, c); }; };
  on('#oclaim', 'claim_id'); on('#oarg', 'argument_id', true); on('#okind', 'kind', true); on('#ostmt', 'statement'); on('#orole', 'role');
  on('#ointerp', 'interpretation'); on('#owarrant', 'warrant');
  $('#ooffer', body).onclick = () => submit({ type: 'evidence_offer', offer: { ...o } });
}
