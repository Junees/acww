const MONTHS = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
];


let fishData = [];
let bugsData = [];
let activeMonth = new Date().getMonth() + 1; // 1-12

async function loadData() {
  const [fishRes, bugsRes] = await Promise.all([
    fetch("data/fish.json"),
    fetch("data/bugs.json"),
  ]);
  fishData = await fishRes.json();
  bugsData = await bugsRes.json();
}

function buildTabs() {
  const nav = document.getElementById("month-tabs");
  MONTHS.forEach((name, i) => {
    const month = i + 1;
    const btn = document.createElement("button");
    btn.textContent = name;
    btn.setAttribute("role", "tab");
    btn.setAttribute("aria-selected", month === activeMonth ? "true" : "false");
    btn.setAttribute("data-month", month);
    if (month === activeMonth) btn.classList.add("active");
    btn.addEventListener("click", () => {
      activeMonth = month;
      document.querySelectorAll("#month-tabs button").forEach(b => {
        const active = parseInt(b.dataset.month) === month;
        b.classList.toggle("active", active);
        b.setAttribute("aria-selected", active ? "true" : "false");
      });
      renderMonth(month);
    });
    nav.appendChild(btn);
  });
}

function isNew(critter, month) {
  const prev = month === 1 ? 12 : month - 1;
  return critter.months.includes(month) && !critter.months.includes(prev);
}

function formatBells(price) {
  if (!price) return "";
  return price.toLocaleString() + " Bells";
}

function renderList(containerId, critters, month) {
  const container = document.getElementById(containerId);
  container.innerHTML = "";

  const available = critters.filter(c => c.months.includes(month));
  available.sort((a, b) => {
    // New critters first, then alphabetical
    const aNew = isNew(a, month);
    const bNew = isNew(b, month);
    if (aNew !== bNew) return aNew ? -1 : 1;
    return a.name.localeCompare(b.name);
  });

  if (available.length === 0) {
    const msg = document.createElement("p");
    msg.className = "empty-msg";
    msg.textContent = "None available this month.";
    container.appendChild(msg);
    return;
  }

  available.forEach(critter => {
    const card = document.createElement("div");
    card.className = "critter-card";
    const newFlag = isNew(critter, month);
    if (newFlag) card.classList.add("is-new");

    // Icon
    if (critter.icon) {
      const img = document.createElement("img");
      img.className = "card-icon";
      img.src = critter.icon;
      img.alt = critter.name;
      img.loading = "lazy";
      card.appendChild(img);
    } else {
      const placeholder = document.createElement("div");
      placeholder.className = "card-icon-placeholder";
      card.appendChild(placeholder);
    }

    const nameLine = document.createElement("div");
    nameLine.className = "card-name";
    nameLine.textContent = critter.name;
    if (newFlag) {
      const badge = document.createElement("span");
      badge.className = "badge-new";
      badge.textContent = "NEW!";
      nameLine.appendChild(badge);
    }

    const priceLine = document.createElement("div");
    priceLine.className = "card-price";
    priceLine.textContent = formatBells(critter.sell_price);

    const metaLine = document.createElement("div");
    metaLine.className = "card-meta";

    const timePart = document.createElement("span");
    timePart.textContent = critter.times || "All day";

    const locPart = document.createElement("span");
    locPart.textContent = critter.location || "";

    metaLine.appendChild(timePart);
    if (critter.location) metaLine.appendChild(locPart);

    if (critter.shadow_size) {
      const shadowPart = document.createElement("span");
      shadowPart.textContent = critter.shadow_size + " shadow";
      metaLine.appendChild(shadowPart);
    }

    card.appendChild(nameLine);
    card.appendChild(priceLine);
    card.appendChild(metaLine);
    container.appendChild(card);
  });
}

function renderMonth(month) {
  renderList("fish-list", fishData, month);
  renderList("bugs-list", bugsData, month);
}

async function init() {
  buildTabs();
  await loadData();
  renderMonth(activeMonth);
}

init().catch(err => {
  console.error("Failed to load critter data:", err);
  document.querySelector("main").innerHTML =
    "<p style='padding:2rem;color:red'>Failed to load data. " +
    "If opening locally, try a local server (e.g. <code>python3 -m http.server</code> in the site/ folder).</p>";
});
