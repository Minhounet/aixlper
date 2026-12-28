// The big shouts over the page. Only decoration: they never take a click,
// screen readers don't read them, and the plain style doesn't show them.

const ANIMALS = { hedgehog: "160 20 180 152", fox: "474 20 180 152" };  // where each one is in the drawing
const waiting = [];  // one shout at a time

export function shout(text, animal) {
  waiting.push([text, animal]);
  if (waiting.length === 1) next();
}

function next() {
  const box = document.getElementById("yell");
  if (!waiting.length) {
    box.className = "";
    return;
  }
  const [text, animal] = waiting[0];
  const burst = document.createElement("span");
  burst.className = "burst";
  burst.textContent = text;
  box.replaceChildren(burst);
  box.className = animal ? "on animal " + animal : "on";
  if (animal) box.prepend(portrait(animal));
  setTimeout(() => { waiting.shift(); next(); }, animal ? 1800 : 900);
}

// A big copy of the animal of index.html, with its mouth open.
function portrait(animal) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const copy = document.getElementById(animal).cloneNode(true);
  copy.removeAttribute("id");
  copy.querySelectorAll(".rest, .calm").forEach(part => part.remove());
  svg.setAttribute("viewBox", ANIMALS[animal]);
  svg.append(copy);
  return svg;
}

// An animal shouts for what is new: a chat that waits for you, a review that starts.
// It holds back while the page is hidden or you are typing. After an answer of
// yours it stays quiet a moment: you are already looking.
let heard = [], answered = -Infinity;

export function justAnswered() {
  answered = performance.now();
}

export function shoutNews(waits, reviews) {
  if (document.hidden || /^(TEXTAREA|INPUT)$/.test(document.activeElement.tagName)) return;
  const isNew = key => !heard.includes(key);
  if (waits.some(isNew) && performance.now() - answered > 10000) shout("NOT SO FAST!", "hedgehog");
  if (reviews.some(isNew)) shout("OBJECTION!", "fox");
  heard = [...waits, ...reviews];
}
