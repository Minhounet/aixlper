// The data of the page, and the talks with the server (court_live.py).
// Change something in `board`, and Vue redraws what uses it.
import { reactive } from "./vue.js";

export const board = reactive({
  state: null,       // the last answer of GET /state: sessions, cases, budget, costs
  now: 0,            // the server's time, in seconds: moves the clocks
  link: "Connecting…",
  lost: false,
  tab: "chats",      // or "workshop"
  open: load("court-live-open", []),   // ids of the unfolded chats
  colours: load("court-live-hues", {}),  // id of a chat -> its place in COLOURS
  seenPuns: load("court-live-puns", []),  // ids of the puns voted for or closed
});

let offset = 0;  // between the server's clock and this one

// ---- Talking to the server. The secret is in the page's link, after the #.

function call(path, options = {}) {
  const headers = { "X-Court-Token": location.hash.slice(1), "Content-Type": "application/json" };
  return fetch(path, { ...options, headers });
}

// Gives the HTTP status: 200 is good, 409 means too late, 0 means no server.
export async function post(path, body) {
  try {
    return (await call(path, { method: "POST", body: JSON.stringify(body) })).status;
  } catch {
    return 0;
  }
}

export async function get(path) {
  const reply = await call(path, { signal: AbortSignal.timeout(8000) });
  if (reply.status === 401) throw new Error("link");
  if (!reply.ok) throw new Error(reply.status);
  return reply.json();
}

// Asks for news, every second.
export async function refresh() {
  try {
    const state = await get("/state");
    offset = state.now - Date.now() / 1000;
    giveColours(state.sessions);
    board.state = state;
    board.lost = false;
    board.link = (state.answers ? "● Live" : "● Live, read-only") + (state.version ? " · v" + state.version : "");
  } catch (error) {
    board.lost = true;
    board.link = error.message === "link"
      ? "✕ Open the full link printed by the server: it changes at each start."
      : "✕ Connection lost: what you see is old. Is the server still running?";
  }
  board.now = Date.now() / 1000 + offset;
  setTimeout(refresh, 1000);
}

// ---- What the browser remembers. Without storage, it is only forgotten.

function load(name, otherwise) {
  try {
    return JSON.parse(localStorage.getItem(name)) || otherwise;
  } catch {
    return otherwise;
  }
}

function save(name, value) {
  try {
    localStorage.setItem(name, JSON.stringify(value));
  } catch { /* forgotten at the next visit */ }
}

export function unfold(ids, open) {
  const others = board.open.filter(id => !ids.includes(id));
  board.open = open ? [...others, ...ids].slice(-50) : others;
  save("court-live-open", board.open);
}

export function sawPun(id) {
  board.seenPuns = [...board.seenPuns, id].slice(-200);
  save("court-live-puns", board.seenPuns);
}

// ---- One colour per chat, the least used one first.
// Blue, orange, pink, light blue, violet, plum: checked for colour blindness, and not a state's colour.

export const COLOURS = ["#1f4fc4", "#b85000", "#c2338f", "#0077a8", "#9b4fd8", "#8f1d5c"];

function giveColours(sessions) {
  const given = {};
  for (const s of sessions) if (s.id in board.colours) given[s.id] = board.colours[s.id];
  for (const s of [...sessions].sort((a, b) => a.start - b.start)) {
    if (s.id in given) continue;
    const uses = COLOURS.map((_, i) => Object.values(given).filter(c => c === i).length);
    given[s.id] = uses.indexOf(Math.min(...uses));
  }
  if (JSON.stringify(given) === JSON.stringify(board.colours)) return;
  board.colours = given;
  save("court-live-hues", given);
}
