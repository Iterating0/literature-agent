"use strict";

const source = document.getElementById("history-source");
if (source) {
  for (const pdf of Object.values(JSON.parse(source.textContent).pdfs)) {
    const decoded = atob(pdf.data);
    const bytes = new Uint8Array(decoded.length);
    for (let i = 0; i < bytes.length; i++) bytes[i] = decoded.charCodeAt(i);
    const url = URL.createObjectURL(new Blob([bytes], {type: "application/pdf"}));
    for (const link of document.querySelectorAll(`a[href="#${pdf.id}"]`)) {
      link.href = url;
      link.target = "_blank";
      link.rel = "noopener";
    }
  }
}

const switches = [...document.querySelectorAll(".switch")];

function select(box, id) {
  for (const panel of box.querySelectorAll(".panel")) {
    panel.hidden = panel.id !== id;
  }
  for (const link of box.querySelectorAll(".picker a")) {
    if (link.hash === "#" + id) link.setAttribute("aria-current", "true");
    else link.removeAttribute("aria-current");
  }
  const current = box.querySelector('.picker [aria-current="true"]');
  if (current && box.classList.contains("reader")) {
    const list = current.parentElement;
    const item = current.getBoundingClientRect();
    const bounds = list.getBoundingClientRect();
    if (item.top < bounds.top) list.scrollTop += item.top - bounds.top;
    else if (item.bottom > bounds.bottom) list.scrollTop += item.bottom - bounds.bottom;
  }
}

for (const box of switches) {
  box.classList.add("enhanced");
  select(box, box.dataset.focus);
  for (const link of box.querySelectorAll(".picker a")) {
    link.addEventListener("click", event => {
      if (event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      const id = link.hash.slice(1);
      select(box, id);
      history.replaceState(null, "", link.hash);
      if (box.classList.contains("reader") && window.matchMedia("(max-width: 650px)").matches) {
        document.getElementById(id).focus();
      }
    });
  }
}

function showTarget(scroll) {
  const element = document.getElementById(location.hash.slice(1));
  if (!element) return;
  let parent = element;
  while (parent) {
    if (parent.tagName === "DETAILS") parent.open = true;
    parent = parent.parentElement;
  }
  const panel = element.closest(".panel");
  if (panel) {
    select(panel.closest(".switch"), panel.id);
    // A bibliographic citation leads to the synopsis even after a previous visit.
    const notes = panel.querySelector(".interpret");
    if (notes) notes.open = false;
  }
  if (scroll) requestAnimationFrame(() => {
    element.scrollIntoView({block:"start"});
    if (element.matches(".paper")) element.focus({preventScroll:true});
  });
}

window.addEventListener("hashchange", () => showTarget(true));
document.addEventListener("click", event => {
  const a = event.target.closest('a[href^="#"]');
  if (!event.defaultPrevented && a && location.hash === a.hash) showTarget(true);
});
for (const shelf of document.querySelectorAll(".shelf")) {
  shelf.addEventListener("toggle", () => {
    if (!shelf.open) shelf.querySelectorAll(".interpret[open]").forEach(el => { el.open = false; });
  });
}
showTarget(Boolean(location.hash));
