// Sorteringsspelet: tio saker, inget tidskrav, förklaring efter varje svar.
const $ = (id) => document.getElementById(id);
const questions = JSON.parse($("game").dataset.questions);
const ROUND = 10;
let round, index, missed;

function shuffle(list) {
  const a = [...list];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

// Minst en sak per kärl och tre som inte ska i kärlen. Resten slumpas.
function pick() {
  const all = shuffle(questions);
  const bins = [...new Set(all.map((q) => q.bin).filter(Boolean))];
  const must = [...bins.map((b) => all.find((q) => q.bin === b)), ...all.filter((q) => !q.bin).slice(0, 3)];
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
  show("ask", "item");
}

function start() {
  round = pick();
  index = 0;
  missed = [];
  ask();
}

document.querySelector(".choices").addEventListener("click", (ev) => {
  const button = ev.target.closest("button");
  if (!button) return;
  const q = round[index];
  const ok = button.dataset.bin === (q.bin ?? "");
  if (!ok) missed.push(q);
  $("verdict").textContent = ok ? "Rätt!" : "Inte riktigt";
  $("answer").className = ok ? "ok" : "miss";
  const right = document.querySelector(`.choices button[data-bin="${q.bin ?? ""}"]`).firstElementChild.cloneNode(true);
  const text = document.createElement("p");
  text.append(`${q.item}: `, Object.assign(document.createElement("strong"), { textContent: q.to }));
  $("right").replaceChildren(right, text);
  $("why").textContent = q.why;
  $("go").textContent = index + 1 < ROUND ? "Nästa" : "Se resultatet";
  show("answer", "verdict");
});

$("go").addEventListener("click", () => {
  if (++index < ROUND) return ask();
  const points = ROUND - missed.length;
  $("score").textContent = `${points} av ${ROUND} rätt`;
  $("cheer").textContent = missed.length ? "Det här kan du titta på en gång till:" : "Alla rätt. Snyggt!";
  $("missed").replaceChildren(...missed.map((q) => Object.assign(document.createElement("li"), { textContent: `${q.item}: ${q.to}` })));
  show("done", "score");
});
$("again").addEventListener("click", start);
$("game").hidden = false;
start();
