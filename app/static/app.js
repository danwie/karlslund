// Förbättrar sidan: uppdaterar varje minut, markerar utan omladdning och söker i listan.
const msg = document.getElementById("msg");
let hide;
// quiet: resultatet syns redan i raden, så meddelandet behövs bara för skärmläsare.
function say(text, quiet = false) {
  msg.classList.toggle("vh", quiet);
  msg.textContent = text;
  clearTimeout(hide);
  hide = setTimeout(() => { if (!msg.dataset.offline) msg.textContent = ""; }, 6000);
}

function apply(html) {
  const doc = new DOMParser().parseFromString(html, "text/html");
  for (const el of document.querySelectorAll("[data-live]")) {
    const fresh = doc.getElementById(el.id);
    if (!fresh || fresh.innerHTML === el.dataset.src) continue;
    const first = el.dataset.src === undefined && fresh.innerHTML === el.innerHTML;
    el.dataset.src = fresh.innerHTML;
    if (first) continue;
    const active = el.contains(document.activeElement) ? document.activeElement : null;
    const open = el.querySelector("details")?.open;
    el.innerHTML = fresh.innerHTML;
    if (open) el.querySelector("details")?.setAttribute("open", "");
    if (active) (document.getElementById(active.id) || el.querySelector("button, summary, a") || el.closest("li")?.querySelector(".act button, .act a"))?.focus({ preventScroll: true });
  }
  return doc;
}

async function update() {
  if (document.hidden || ask.open) return;
  try {
    const res = await fetch("/", { cache: "no-store" });
    if (!res.ok) throw new Error(res.status);
    apply(await res.text());
    if (msg.dataset.offline) { msg.textContent = ""; delete msg.dataset.offline; }
  } catch {
    msg.classList.remove("vh");
    msg.textContent = "Sidan kunde inte uppdateras. Uppgifterna kan vara gamla.";
    msg.dataset.offline = "1";
  }
}
setInterval(update, 60000);
document.addEventListener("visibilitychange", update);

// Innan en markering sparas får man veta vad den betyder. Esc, Avbryt och klick utanför rutan sparar inget.
const ask = document.getElementById("ask");
function confirmed(button) {
  if (!button.dataset.ask) return Promise.resolve(true);
  document.getElementById("ask-title").textContent = button.dataset.ask;
  document.getElementById("ask-text").textContent = button.dataset.text;
  document.getElementById("ask-yes").textContent = button.dataset.yes;
  ask.returnValue = "";
  ask.showModal();
  return new Promise((done) => ask.addEventListener("close", () => done(ask.returnValue === "ja"), { once: true }));
}
document.getElementById("ask-yes").addEventListener("click", () => ask.close("ja"));
document.getElementById("ask-no").addEventListener("click", () => ask.close());
ask.addEventListener("click", (ev) => { if (ev.target === ask) ask.close(); });

document.addEventListener("submit", async (ev) => {
  const form = ev.target;
  if (!form.closest("[data-live]")) return;
  ev.preventDefault();
  const button = form.querySelector("button");
  if (button.getAttribute("aria-disabled")) return;
  if (!(await confirmed(button))) return;
  button.setAttribute("aria-disabled", "true");
  const name = button.dataset.name;
  const done = { fullt: `Tack! Du sa att det är fullt: ${name}.`, plats: `Tack! Du sa att det finns plats: ${name}.`, angra: `Du har ångrat dig: ${name}.` };
  try {
    const res = await fetch(form.action, { method: "POST" });
    if (!res.ok) throw new Error(res.status);
    apply(await res.text());
    const action = form.action.split("/").at(-2);
    say(done[action], action !== "angra");
  } catch {
    say("Det gick inte att spara. Försök igen om en stund.");
  }
  document.getElementById(button.id)?.removeAttribute("aria-disabled");
});

// Länkar till ett kärl eller en ruta öppnar den.
function openTarget() {
  const el = document.getElementById(location.hash.slice(1));
  if (!el) return;
  const box = el.tagName === "DETAILS" ? el : el.querySelector(":scope > details");
  if (box) { box.open = true; el.scrollIntoView(); }
}
addEventListener("hashchange", openTarget);
document.addEventListener("click", (ev) => { if (ev.target.closest('a[href^="#"]')) setTimeout(openTarget); });
openTarget();

// Kvarteret byts direkt när man väljer. Utan JavaScript finns knappen Visa.
const pick = document.getElementById("kvarter");
document.getElementById("pickbtn").hidden = true;
pick.addEventListener("change", async () => {
  try {
    const res = await fetch(`/?kvarter=${pick.value}`, { cache: "no-store" });
    if (!res.ok) throw new Error(res.status);
    apply(await res.text());
    say(pick.value === "0" ? "Visar alla kvarter." : `Visar kärlen för kvarter ${pick.value}.`);
  } catch {
    say("Det gick inte att byta kvarter. Försök igen om en stund.");
  }
});

const q = document.getElementById("q");
const rows = [...document.querySelectorAll("#items li")];
document.getElementById("searchbox").hidden = false;
q.addEventListener("input", () => {
  const words = q.value.toLowerCase().split(/\s+/).filter(Boolean);
  let n = 0;
  for (const li of rows) {
    li.hidden = !words.every((w) => li.dataset.s.includes(w));
    if (!li.hidden) n++;
  }
  document.getElementById("hits").textContent = !words.length ? ""
    : n ? `${n} ${n === 1 ? "träff" : "träffar"}`
    : "Inga träffar. Prova ett annat ord, eller sök i Sörabs sorteringsguide här nedanför.";
});

const copy = document.getElementById("copy");
if (navigator.clipboard) copy.hidden = false;
copy.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(document.getElementById("icsurl").textContent);
    say("Adressen är kopierad.");
  } catch {
    say("Det gick inte att kopiera. Markera adressen och kopiera den själv.");
  }
});

// Android och datorer kan erbjuda installation direkt. Annars räcker instruktionen på sidan.
const install = document.getElementById("install");
let offer;
addEventListener("beforeinstallprompt", (ev) => {
  ev.preventDefault();
  offer = ev;
  install.hidden = false;
});
install.addEventListener("click", async () => {
  await offer.prompt();
  install.hidden = true;
});
addEventListener("appinstalled", () => { install.hidden = true; say("Klart! Nu finns sidan bland dina appar."); });
