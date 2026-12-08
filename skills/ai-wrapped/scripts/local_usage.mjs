#!/usr/bin/env node
// local_usage.mjs - counts your local AI-agent use and writes ONLY numbers to a JSON file.
// No prompt text, no code, no file paths, no network. Read the file before you share it.
// Works on macOS, Windows and Linux with Node.js 18+.
// Usage: node local_usage.mjs [machine-name] [year] [path to Gemini Takeout MyActivity.json]
//   e.g. node local_usage.mjs work-pc 2026
//   e.g. node local_usage.mjs laptop 2026 "Takeout/My Activity/Gemini Apps/MyActivity.html"  (HTML or JSON)
import { createReadStream, existsSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { basename, join } from 'node:path';
import { createInterface } from 'node:readline';

const label = (process.argv[2] || 'pc').replace(/[^\w-]/g, '').slice(0, 30) || 'pc';
const YEAR = Number(process.argv[3] || new Date().getFullYear());
const claudeDir = process.env.CLAUDE_CONFIG_DIR || join(homedir(), '.claude');
const codexDir = join(homedir(), '.codex');
const geminiDir = join(homedir(), '.gemini');
const takeoutPath = process.argv[4];

const inc = (obj, key, n = 1) => { obj[key] = (obj[key] || 0) + n; };
const top = (obj, n = 15) => Object.fromEntries(Object.entries(obj).sort((a, b) => b[1] - a[1]).slice(0, n));
const pad = (n) => String(n).padStart(2, '0');
const dayKey = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
// Names that look like secrets or paths are not counted.
const safeName = (s) => typeof s === 'string' && /^[\w:.\- ]{1,60}$/.test(s) && !/[A-Za-z0-9]{32,}/.test(s);

async function* lines(file) {
  const rl = createInterface({ input: createReadStream(file, { encoding: 'utf8' }), crlfDelay: Infinity });
  for await (const line of rl) {
    if (!line.trim()) continue;
    let v; try { v = JSON.parse(line); } catch { continue; /* broken line, skip */ }
    if (v && typeof v === 'object' && !Array.isArray(v)) yield v;
  }
}

function walk(dir, out = []) {
  if (!existsSync(dir)) return out;
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    let st; try { st = statSync(p); } catch { continue; }
    if (st.isDirectory()) walk(p, out); else if (name.endsWith('.jsonl')) out.push(p);
  }
  return out;
}

const r = {
  machine: label, year: YEAR, generated: new Date().toISOString(),
  note: 'Only numbers and names of tools, skills and project folders. Delete anything you do not want to share.',
  claudeCode: {
    promptsTyped: 0, sessions: 0, activeDays: 0, longestStreakDays: 0,
    promptsByMonth: {}, promptsByHour: {}, promptsByWeekday: {}, busiestDay: null,
    slashCommands: {}, promptsByProjectFolder: {}, avgPromptChars: 0,
    saidThanks: 0, saidPlease: 0, interruptedAgent: 0,
    tools: {}, skills: {}, mcpServers: {}, models: {}, subagentCalls: 0,
    tokens: { input: 0, output: 0, cacheWrite: 0, cacheRead: 0 },
    tokensByMonth: {}, outputTokensByMonth: {}, outputTokensByModel: {}, busiestTokenDay: null,
    longestActiveSessionHours: 0,
  },
  codex: { sessions: 0, sessionsByMonth: {}, tokens: { input: 0, cachedInput: 0, output: 0, reasoning: 0 }, tokensByMonth: {}, compressedSessionsSkipped: 0 },
  antigravity: { conversations: 0, conversationsByMonth: {}, folders: [] },
  geminiCli: { prompts: 0, promptsByMonth: {} },
  geminiApp: { source: 'not given', prompts: 0, promptsByMonth: {}, promptsByHour: {}, promptsByWeekday: {}, activeDays: 0 },
};
const cc = r.claudeCode;
const WEEKDAYS = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'];
const days = {};
let lenSum = 0;

// 1) Prompts you typed yourself (history.jsonl)
const hist = join(claudeDir, 'history.jsonl');
if (existsSync(hist)) {
  for await (const h of lines(hist)) {
    const d = new Date(h.timestamp);
    if (Number.isNaN(d.getTime()) || d.getFullYear() !== YEAR) continue;
    const text = typeof h.display === 'string' ? h.display : '';
    cc.promptsTyped++;
    lenSum += text.length;
    inc(cc.promptsByMonth, `${YEAR}-${pad(d.getMonth() + 1)}`);
    inc(cc.promptsByHour, String(d.getHours()));
    inc(cc.promptsByWeekday, WEEKDAYS[d.getDay()]);
    inc(days, dayKey(d));
    const slash = /^\/([\w:-]{1,40})(?=\s|$)/.exec(text.trim());
    if (slash && safeName(slash[1])) inc(cc.slashCommands, '/' + slash[1]);
    if (typeof h.project === 'string') inc(cc.promptsByProjectFolder, basename(h.project.replace(/[\\/]+$/, '')));
    if (/\b(tak|thanks?|thank you|danke|merci|gracias|takk|tack)\b/i.test(text)) cc.saidThanks++;
    if (/\b(please|pls|bitte|por favor)\b|vær sød/i.test(text)) cc.saidPlease++;
  }
}

// 2) Transcripts (~/.claude/projects): sessions, tools, models, tokens
const seenMsg = new Set();
const tokenDays = {};
const monthKey = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}`;
const sessions = {};
for (const file of walk(join(claudeDir, 'projects'))) {
  for await (const e of lines(file)) {
    const d = new Date(e.timestamp);
    if (Number.isNaN(d.getTime()) || d.getFullYear() !== YEAR) continue;
    if (e.sessionId && !e.isSidechain) {
      const s = sessions[e.sessionId] || (sessions[e.sessionId] = { min: d, max: d, last: d, active: 0 });
      if (d < s.min) s.min = d; if (d > s.max) s.max = d;
      const gap = d - s.last;
      if (gap > 0 && gap < 30 * 60e3) s.active += gap;
      if (d > s.last) s.last = d;
    }
    const content = e.message?.content;
    if (e.type === 'user') {
      const txt = typeof content === 'string' ? content : Array.isArray(content) ? content.map((b) => b?.text || '').join(' ') : '';
      if (txt.includes('[Request interrupted by user')) cc.interruptedAgent++;
    }
    if (e.type !== 'assistant' || !e.message) continue;
    const id = e.message.id;
    const firstTime = !id || !seenMsg.has(id);
    if (id) seenMsg.add(id);
    if (firstTime) {
      const m = e.message.model;
      if (typeof m === 'string' && m !== '<synthetic>') inc(cc.models, /^claude-[\w.-]+$/.test(m) ? m : 'other');
      const u = e.message.usage || {};
      cc.tokens.input += u.input_tokens || 0;
      cc.tokens.output += u.output_tokens || 0;
      cc.tokens.cacheWrite += u.cache_creation_input_tokens || 0;
      cc.tokens.cacheRead += u.cache_read_input_tokens || 0;
      const all = (u.input_tokens || 0) + (u.output_tokens || 0) + (u.cache_creation_input_tokens || 0) + (u.cache_read_input_tokens || 0);
      inc(cc.tokensByMonth, monthKey(d), all);
      inc(cc.outputTokensByMonth, monthKey(d), u.output_tokens || 0);
      inc(tokenDays, dayKey(d), all);
      if (typeof m === 'string' && m !== '<synthetic>') inc(cc.outputTokensByModel, /^claude-[\w.-]+$/.test(m) ? m : 'other', u.output_tokens || 0);
    }
    if (!Array.isArray(content)) continue;
    for (const b of content) {
      if (b?.type !== 'tool_use' || typeof b.name !== 'string') continue;
      const mcp = /^mcp__([^_]+(?:_[^_]+)*)__/.exec(b.name);
      if (mcp) { if (safeName(mcp[1])) inc(cc.mcpServers, mcp[1]); inc(cc.tools, 'MCP calls'); continue; }
      if (safeName(b.name)) inc(cc.tools, b.name);
      if (b.name === 'Skill' && safeName(b.input?.skill)) inc(cc.skills, b.input.skill);
      if (b.name === 'Task' || b.name === 'Agent') cc.subagentCalls++;
    }
  }
}
cc.sessions = Object.keys(sessions).length;
// Active time only: gaps over 30 minutes (a resumed session days later) don't count.
cc.longestActiveSessionHours = Math.round(Math.max(0, ...Object.values(sessions).map((s) => s.active / 36e5)) * 10) / 10;

const bt = Object.entries(tokenDays).sort((a, b) => b[1] - a[1])[0];
cc.busiestTokenDay = bt ? { date: bt[0], tokens: bt[1] } : null;

// Days, streak and busiest day
const dayList = Object.keys(days).sort();
cc.activeDays = dayList.length;
let streak = 0, best = 0, prev = null;
for (const k of dayList) {
  const t = new Date(k + 'T12:00:00');
  streak = prev && (t - prev) / 864e5 < 1.5 ? streak + 1 : 1;
  best = Math.max(best, streak); prev = t;
}
cc.longestStreakDays = best;
const busiest = Object.entries(days).sort((a, b) => b[1] - a[1])[0];
cc.busiestDay = busiest ? { date: busiest[0], prompts: busiest[1] } : null;
cc.avgPromptChars = cc.promptsTyped ? Math.round(lenSum / cc.promptsTyped) : 0;
for (const k of ['slashCommands', 'tools', 'skills', 'mcpServers', 'models']) cc[k] = top(cc[k]);
cc.promptsByProjectFolder = top(cc.promptsByProjectFolder, 20);
cc.promptsByHour = Object.fromEntries(Object.entries(cc.promptsByHour).sort());

// 3) Codex (only sessions per month, from the date in the file name)
for (const f of [...walk(join(codexDir, 'sessions')), ...walk(join(codexDir, 'archived_sessions'))]) {
  const m = /rollout-(\d{4})-(\d{2})-\d{2}T/.exec(basename(f));
  if (!m || Number(m[1]) !== YEAR) continue;
  r.codex.sessions++; inc(r.codex.sessionsByMonth, `${m[1]}-${m[2]}`);
  if (!f.endsWith('.jsonl')) { r.codex.compressedSessionsSkipped++; continue; }
  // Each token_count record holds the running total of the session; keep the largest one.
  let best = null;
  for await (const e of lines(f)) {
    const info = (e.type === 'token_count' ? e : e.payload?.type === 'token_count' ? e.payload : null)?.info;
    const t = info?.total_token_usage;
    const tot = (x) => (x.input_tokens || 0) + (x.output_tokens || 0);
    if (t && (!best || tot(t) >= tot(best))) best = t;
  }
  if (best) {
    const ct = r.codex.tokens;
    ct.input += Math.max(0, (best.input_tokens || 0) - (best.cached_input_tokens || 0));
    ct.cachedInput += best.cached_input_tokens || 0;
    ct.output += best.output_tokens || 0;
    ct.reasoning += best.reasoning_output_tokens || 0;
    inc(r.codex.tokensByMonth, `${m[1]}-${m[2]}`, (best.input_tokens || 0) + (best.output_tokens || 0));
  }
}

// 4) Antigravity: one conversation = one file in conversations/ or one folder in brain/. Only counts and dates.
const toDate = (v) => { if (v == null) return null; const d = new Date(typeof v === 'string' && /^\d+$/.test(v) ? Number(v) : v); return Number.isNaN(d.getTime()) ? null : d; };
const listDir = (dir) => { try { return readdirSync(dir); } catch { return []; } };
for (const variant of ['antigravity', 'antigravity-ide', 'antigravity-cli']) {
  const base = join(geminiDir, variant);
  if (!existsSync(base)) continue;
  r.antigravity.folders.push(variant);
  const seen = new Set();
  const count = (id, d) => { if (!d || d.getFullYear() !== YEAR || seen.has(id)) return; seen.add(id); r.antigravity.conversations++; inc(r.antigravity.conversationsByMonth, monthKey(d)); };
  for (const name of listDir(join(base, 'conversations'))) {
    let st; try { st = statSync(join(base, 'conversations', name)); } catch { continue; }
    count(name.replace(/\.(pb|db)$/, ''), st.birthtimeMs ? new Date(st.birthtimeMs) : st.mtime);
  }
  for (const name of listDir(join(base, 'brain'))) {
    let st; try { st = statSync(join(base, 'brain', name)); } catch { continue; }
    if (st.isDirectory()) count(name, st.birthtimeMs ? new Date(st.birthtimeMs) : st.mtime);
  }
}

// 5) Gemini CLI: ~/.gemini/tmp/<project>/logs.json has one entry per prompt with a timestamp.
for (const proj of listDir(join(geminiDir, 'tmp'))) {
  const f = join(geminiDir, 'tmp', proj, 'logs.json');
  if (!existsSync(f)) continue;
  let arr; try { arr = JSON.parse(readFileSync(f, 'utf8')); } catch { continue; }
  if (!Array.isArray(arr)) continue;
  for (const e of arr) {
    const d = toDate(e?.timestamp);
    if (!d || d.getFullYear() !== YEAR || (e?.type && e.type !== 'user')) continue;
    r.geminiCli.prompts++; inc(r.geminiCli.promptsByMonth, monthKey(d));
  }
}

// 6) The Gemini app via Google Takeout (My Activity > Gemini Apps). JSON or HTML; each activity is nearly
//    always a prompt. Only the timestamp of each activity is read, never its text.
const MONTHS = { jan: 0, feb: 1, mar: 2, apr: 3, may: 4, maj: 4, jun: 5, jul: 6, aug: 7, sep: 8, oct: 9, okt: 9, nov: 10, dec: 11,
  mrz: 2, mär: 2, mai: 4, dez: 11, janv: 0, févr: 1, mars: 2, avr: 3, juin: 5, juil: 6, août: 7, sept: 8, déc: 11, mei: 4, mrt: 2 };
// The HTML prints local wall-clock times in the account's language, e.g. "Dec 7, 2026, 3:21:45 PM CET",
// "7. dec. 2026, 15.21.45 CET", "7 Dec 2026, 15:21:45 CET" or "07.12.2026, 15:21:45".
function takeoutHtmlDates(html) {
  const plain = (t) => t.replace(/<[^>]*>/g, ' ').replace(/&nbsp;|&#160;| | /g, ' ').replace(/\s+/g, ' ');
  const month = (m) => MONTHS[m.toLowerCase().replace(/\.$/, '').slice(0, 4)] ?? MONTHS[m.toLowerCase().replace(/\.$/, '').slice(0, 3)];
  const at = (y, mo, d, h, mi, ap) => {
    let H = Number(h);
    if (ap) { const pm = /p/i.test(ap); if (H === 12) H = pm ? 12 : 0; else if (pm) H += 12; }
    const dt = new Date(Number(y), mo, Number(d), H, Number(mi));
    return Number.isNaN(dt.getTime()) || mo === undefined ? null : dt;
  };
  // SEC is "(?:[:.]\d{2})" in loose mode and required in strict mode: the activity timestamp always has
  // seconds, a date someone typed in a prompt almost never does, so strict matches are tried first.
  const build = (SEC) => [
    [new RegExp(`\\b([A-Za-zéû]{3,5})\\.? (\\d{1,2}), (\\d{4}),? (\\d{1,2})[:.](\\d{2})${SEC} ?([AaPp]\\.?[Mm]\\.?)?`), (m) => at(m[3], month(m[1]), m[2], m[4], m[5], m[6])],
    [new RegExp(`\\b(\\d{1,2})\\.? ([A-Za-zæøåéûä]{3,5})\\.? (\\d{4}),? (?:kl\\. |um |à )?(\\d{1,2})[:.](\\d{2})${SEC} ?([AaPp]\\.?[Mm]\\.?)?`), (m) => at(m[3], month(m[2]), m[1], m[4], m[5], m[6])],
    [new RegExp(`\\b(\\d{1,2})[./-](\\d{1,2})[./-](\\d{4}),? (\\d{1,2})[:.](\\d{2})${SEC}`), (m) => at(m[3], Number(m[2]) - 1, m[1], m[4], m[5])],
    [new RegExp(`\\b(\\d{4})-(\\d{2})-(\\d{2})[ T](\\d{2}):(\\d{2})${SEC}`), (m) => at(m[1], Number(m[2]) - 1, m[3], m[4], m[5])],
  ];
  const pats = [...build('[:.]\\d{2}'), ...build('(?:[:.]\\d{2})?')];
  // One activity per "outer-cell" block; older exports only have "content-cell" blocks.
  let blocks = html.split(/class="outer-cell/).slice(1);
  if (!blocks.length) blocks = html.split(/class="content-cell/).slice(1);
  const out = [];
  for (const b of blocks) {
    const t = plain(b.split(/class="outer-cell/)[0]);
    for (const [re, mk] of pats) { const m = re.exec(t); if (m) { const d = mk(m); if (d) { out.push(d); break; } } }
  }
  return { dates: out, blocks: blocks.length };
}
if (takeoutPath) {
  const g = r.geminiApp;
  g.source = 'Google Takeout';
  let raw = null;
  try { raw = readFileSync(takeoutPath, 'utf8'); } catch (e) { g.source = 'Takeout file could not be read'; console.log(`Could not read ${takeoutPath}. Check the path; drag the file into the window to paste it.`); }
  let dates = [];
  if (raw !== null) {
    if (/^\s*[\[{]/.test(raw)) {
      let arr = null; try { arr = JSON.parse(raw); } catch { /* not JSON */ }
      if (Array.isArray(arr)) dates = arr.filter((e) => e && typeof e === 'object').map((e) => toDate(e.time)).filter(Boolean);
      g.format = 'json';
    } else {
      const res = takeoutHtmlDates(raw);
      dates = res.dates; g.format = 'html';
      g.htmlActivities = res.blocks; g.htmlDatesRead = res.dates.length;
      if (res.blocks && res.dates.length < res.blocks * 0.9) console.log(`Note: read dates for ${res.dates.length} of ${res.blocks} activities. Send this number along; the date format may need a tweak.`);
      if (!res.blocks) console.log('No activities found in the HTML. Is it the MyActivity file from the Gemini Apps folder?');
    }
  }
  const gdays = {};
  for (const d of dates) {
    if (d.getFullYear() !== YEAR) continue;
    g.prompts++;
    inc(g.promptsByMonth, monthKey(d)); inc(g.promptsByHour, String(d.getHours())); inc(g.promptsByWeekday, WEEKDAYS[d.getDay()]); inc(gdays, dayKey(d));
  }
  g.activeDays = Object.keys(gdays).length;
}

const outFile = `ai-usage-${label}-${YEAR}.json`;
writeFileSync(outFile, JSON.stringify(r, null, 2) + '\n');
console.log(`Done: ${outFile}`);
console.log(`Claude Code: ${cc.promptsTyped} prompts, ${cc.sessions} sessions, ${cc.activeDays} active days in ${YEAR}.`);
console.log(`Antigravity: ${r.antigravity.conversations} conversations. Gemini CLI: ${r.geminiCli.prompts} prompts. Gemini app: ${r.geminiApp.prompts} prompts.`);
if (!existsSync(hist)) console.log(`No ${hist} found. Has Claude Code been used on this machine?`);
