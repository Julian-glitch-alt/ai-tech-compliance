// Landing page. Two small jobs:
// 1. Show a hairline under the sticky nav once the page scrolls.
// 2. Open the app on the module a link names, by setting the app's active-run key before navigating.

const ACTIVE_KEY = "evidence-check:active-run"; // must match ACTIVE_KEY in app.js

const nav = document.getElementById("nav");
const onScroll = () => nav.classList.toggle("is-scrolled", window.scrollY > 8);
onScroll();
window.addEventListener("scroll", onScroll, { passive: true });

document.querySelectorAll("[data-run]").forEach((a) =>
  a.addEventListener("click", () => {
    try {
      localStorage.setItem(ACTIVE_KEY, a.dataset.run);
    } catch {
      /* storage blocked: the app opens on its default module */
    }
  })
);
