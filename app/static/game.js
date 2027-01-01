// Sorteringsspelet: tio saker, inget tidskrav, förklaring efter varje svar.
const $ = (id) => document.getElementById(id);
const questions = JSON.parse($("game").dataset.questions);
const ROUND = 10;
const calm = matchMedia("(prefers-reduced-motion: reduce)");
let round, index, missed, streak, busy = false;

// Minns bästa resultat i den här webbläsaren. Går det inte att spara fungerar spelet ändå.
const memory = {
  get(key) { try { return localStorage.getItem(key); } catch { return null; } },
  set(key, value) { try { localStorage.setItem(key, value); } catch { /* privat läge */ } },
};

// Saken flyger till kärlet, som studsar till.
async function toss(button) {
  const from = $("item").getBoundingClientRect(), to = button.getBoundingClientRect();
  const fly = Object.assign(document.createElement("span"), { className: "fly", textContent: $("item").textContent });
  fly.setAttribute("aria-hidden", "true");
  fly.style.left = `${from.left}px`;
  fly.style.top = `${from.top}px`;
  document.body.append(fly);
  const x = to.left + to.width / 2 - from.left - fly.offsetWidth / 2, y = to.top + to.height / 2 - from.top - fly.offsetHeight / 2;
  $("item").style.opacity = 0;
  try {
    await fly.animate([
      { transform: "none" },
      { transform: `translate(${x / 2}px, ${y / 2 - 50}px) rotate(-12deg) scale(.9)`, offset: 0.5 },
      { transform: `translate(${x}px, ${y}px) rotate(10deg) scale(.25)`, opacity: 0.3 },
    ], { duration: 420, easing: "ease-in" }).finished;
  } finally {
    fly.remove();
    $("item").style.opacity = "";
  }
}
const move = (el, frames, duration = 350) => calm.matches || el.animate(frames, { duration, easing: "ease-out" });
const bounce = (el) => move(el, [{ transform: "scale(1)" }, { transform: "scale(1.18, .85)" }, { transform: "scale(.93, 1.1)" }, { transform: "scale(1)" }]);
const shake = (el) => move(el, [0, -9, 9, -6, 6, 0].map((x) => ({ transform: `translateX(${x}px)` })));

function confetti(pieces) {
  if (calm.matches) return;
  const box = Object.assign(document.createElement("div"), { className: "confetti" });
  box.setAttribute("aria-hidden", "true");
  document.body.append(box);
  const falls = Array.from({ length: pieces }, (_, i) => {
    const bit = document.createElement("i");
    bit.className = `c${i % 5}`;
    box.append(bit);
    const x = (Math.random() - 0.5) * Math.min(innerWidth, 700), up = 60 + Math.random() * 160;
    return bit.animate([
      { transform: "none", opacity: 1 },
      { transform: `translate(${x * 0.7}px, ${-up}px) rotate(${Math.random() * 360}deg)`, opacity: 1, offset: 0.35, easing: "ease-in" },
      { transform: `translate(${x}px, ${innerHeight * 0.6}px) rotate(${Math.random() * 1080}deg)`, opacity: 0 },
    ], { duration: 1100 + Math.random() * 700, easing: "ease-out" }).finished;
  });
  Promise.allSettled(falls).then(() => box.remove());
}

function shuffle(list) {
  const a = [...list];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

// Minst en sak för varje knapp. Resten slumpas.
function pick() {
  const all = shuffle(questions);
  const must = [...new Set(all.map((q) => q.ok[0]))].map((b) => all.find((q) => q.ok[0] === b));
  return shuffle([...must, ...all.filter((q) => !must.includes(q))].slice(0, ROUND));
}

function show(id, focus) {
  for (const part of ["ask", "answer", "done"]) $(part).hidden = part !== id;
  $(focus).focus({ preventScroll: true });
  scrollTo(0, 0);
}

function ask() {
  $("count").textContent = `Fråga ${index + 1} av ${ROUND}`;
  $("item").textContent = round[index].item;
  $("progress").children[index].className = "now";
  show("ask", "item");
  move($("item"), [{ transform: "translateY(-14px)", opacity: 0 }, { transform: "none", opacity: 1 }], 250);
}

function start() {
  round = pick();
  index = 0;
  missed = [];
  streak = 0;
  $("progress").replaceChildren(...round.map(() => document.createElement("i")));
  ask();
}

document.querySelector(".choices").addEventListener("click", async (ev) => {
  const button = ev.target.closest("button");
  if (!button || busy) return;
  const q = round[index];
  const ok = q.ok.includes(button.dataset.bin);
  if (!ok) missed.push(q);
  streak = ok ? streak + 1 : 0;
  if (!calm.matches) {
    busy = true;
    try {
      await toss(button);
      await (ok ? bounce : shake)(button).finished;
    } finally { busy = false; }
  }
  $("progress").children[index].className = ok ? "ok" : "miss";
  $("streak").textContent = streak >= 3 ? `${streak} rätt i rad!` : "";
  $("verdict").textContent = ok ? "Rätt!" : "Inte riktigt";
  $("answer").className = ok ? "ok" : "miss";
  const right = document.querySelector(`.choices button[data-bin="${q.ok[0]}"]`).firstElementChild.cloneNode(true);
  const text = document.createElement("p");
  text.append(`${q.item}: `, Object.assign(document.createElement("strong"), { textContent: q.to }));
  $("right").replaceChildren(right, text);
  $("why").textContent = q.why;
  $("go").textContent = index + 1 < ROUND ? "Nästa" : "Se resultatet";
  show("answer", "verdict");
  (ok ? bounce : shake)($("right").firstElementChild);
  if (ok) confetti(streak >= 3 ? 40 : 16);
});

$("go").addEventListener("click", () => {
  if (++index < ROUND) return ask();
  const points = ROUND - missed.length;
  $("score").textContent = `${points} av ${ROUND} rätt`;
  $("cheer").textContent = !missed.length ? "Alla rätt! Du är en riktig sorteringsmästare."
    : (points >= 7 ? "Bra jobbat! " : "Bra att du övar. ") + "Det här kan du titta på en gång till:";
  const before = Number(memory.get("rekord")) || 0;
  $("best").textContent = before && points > before ? `Nytt rekord! Förut hade du ${before}.` : before ? `Ditt rekord är ${before} av ${ROUND}.` : "";
  if (points > before) memory.set("rekord", points);
  $("missed").replaceChildren(...missed.map((q) => Object.assign(document.createElement("li"), { textContent: `${q.item}: ${q.to}` })));
  show("done", "score");
  bounce($("score"));
  if (points >= 7) confetti(points === ROUND ? 120 : 60);
});
$("again").addEventListener("click", start);
$("game").hidden = false;
start();
