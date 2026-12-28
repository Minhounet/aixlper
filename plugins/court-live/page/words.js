// Small functions that turn data into words. No Vue here: each takes a value and gives a text.

export const STATES = {
  working: "▶ Working",
  waiting: "❗ Waiting for you",
  your_turn: "✋ Your turn",
  error: "⚠ Stopped on an error",
  idle: "○ Not started",
};

// 5s, 2m 5s, 1h 20m, 3d: for the clocks that count.
export function age(seconds) {
  const s = Math.max(0, Math.floor(seconds));
  if (s < 60) return s + "s";
  if (s < 3600) return Math.floor(s / 60) + "m " + (s % 60) + "s";
  if (s < 86400) return Math.floor(s / 3600) + "h " + Math.floor((s % 3600) / 60) + "m";
  return Math.floor(s / 86400) + "d";
}

// 5s, 2 min, 1h 20m: for how long something took.
export function length(seconds) {
  if (seconds < 60) return Math.round(seconds) + "s";
  if (seconds < 3600) return Math.round(seconds / 60) + " min";
  return Math.floor(seconds / 3600) + "h " + Math.round((seconds % 3600) / 60) + "m";
}

export function dollars(cost) {
  const amount = cost.usd < 0.01 ? "under $0.01" : "about $" + cost.usd.toFixed(2);
  return amount + (cost.unknown ? ", plus a model with no known price" : "");
}

// count(1, "chat") is "1 chat", count(2, "chat") is "2 chats".
export function count(n, word) {
  return n + " " + word + (n === 1 ? "" : "s");
}

export function withVersion(name, version) {
  return version ? name + " (" + version + ")" : name;
}

export function asText(value) {
  return typeof value === "string" ? value : JSON.stringify(value, null, 2);
}

// What a chat is about. The first line that matches wins: the subjects first, then the kinds of work.
const EMOJIS = [
  ["💶", /invoice|billing|payment|price|discount|refund|factur|paiement|prix|remise/],
  ["🔐", /\blog ?in|password|security|permission|\bauth|connexion|mot de passe|s[ée]curit/],
  ["✉️", /e-?mail|notif|courriel/],
  ["🗄️", /database|\bsql\b|\bdql\b|postgres|migration|base de donn/],
  ["🚀", /deploy|docker|podman|release|pipeline|d[ée]ploi/],
  ["⚡", /\bslow|performance|\bfaster|\blent\b|lenteur|optimi[sz]/],
  ["🎨", /\bbutton|\bcss\b|\bui\b|\bpage\b|screen|colou?r|dashboard|bouton|\b[ée]cran|couleur/],
  ["🔢", /number|numeral|\bcalcul|fizz ?buzz|\bcount|\bsum\b|nombre|chiffre/],
  ["📄", /document|nuxeo|\bpdf\b|\bfile|fichier/],
  ["🐛", /\bbug|\bfix|error|fail|broken|wrong|exception|crash|erreur|corrige|cass[ée]/],
  ["🧹", /refactor|clean|rename|nettoy|renomm/],
  ["🧪", /\btest/],
  ["📝", /\bdocs?\b|readme|\bwrite-?up|r[ée]dig/],
  ["💡", /\bidea|think|design|explain|opinion|r[ée]fl[ée]chi|expliq/],
  ["🏗️", /build|create|\badd\b|\bnew\b|feature|cr[ée]e|ajout/],
];

export function emoji(...texts) {
  for (const text of texts) {
    const found = EMOJIS.find(([, words]) => words.test((text || "").toLowerCase()));
    if (found) return found[0];
  }
  return "💬";
}
