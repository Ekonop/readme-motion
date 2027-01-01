const DIAGRAMS = {
  pipeline: {
    desc: "Parsed from <code>examples/pipeline.motion</code> — column layout, animated packets, dual themes.",
    alt: "readme-motion pipeline diagram"
  },
  arch: {
    desc: "Parsed from <code>examples/arch.motion</code> — edge gateway architecture over HTTPS and private mTLS.",
    alt: "Edge gateway architecture diagram"
  },
  size: {
    desc: "Parsed from <code>examples/size.motion</code> — animated bar comparison showing tiny SVG footprint.",
    alt: "SVG size comparison chart"
  }
};

let currentTheme = "dark";
let currentDiagram = "pipeline";

const root = document.documentElement;
const themeToggle = document.getElementById("theme-toggle");
const heroSvg = document.getElementById("hero-svg");
const gallerySvg = document.getElementById("gallery-svg");
const galleryDesc = document.getElementById("gallery-desc");
const galleryFile = document.getElementById("gallery-file");
const tabButtons = document.querySelectorAll(".tab-btn");

function syncView() {
  root.dataset.theme = currentTheme;
  themeToggle.textContent = currentTheme === "dark" ? "Light mode" : "Dark mode";
  heroSvg.src = `assets/pipeline-${currentTheme}.svg`;

  const file = `assets/${currentDiagram}-${currentTheme}.svg`;
  gallerySvg.src = file;
  gallerySvg.alt = DIAGRAMS[currentDiagram].alt;
  galleryDesc.innerHTML = DIAGRAMS[currentDiagram].desc;
  galleryFile.innerHTML = `<code>docs/${file}</code>`;

  tabButtons.forEach((btn) => {
    const active = btn.dataset.diagram === currentDiagram;
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-selected", String(active));
  });
}

themeToggle.addEventListener("click", () => {
  currentTheme = currentTheme === "dark" ? "light" : "dark";
  syncView();
});

tabButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    currentDiagram = btn.dataset.diagram;
    syncView();
  });
});

document.querySelectorAll(".copy-btn").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const el = document.getElementById(btn.dataset.copy);
    if (!el) return;
    try {
      await navigator.clipboard.writeText(el.innerText);
      const prev = btn.textContent;
      btn.textContent = "Copied";
      setTimeout(() => (btn.textContent = prev), 1400);
    } catch {
      btn.textContent = "Select";
    }
  });
});

syncView();
