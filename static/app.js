// Shared behaviour: "Saved" messages, delete confirmation, rating buttons.
(() => {
  const $ = id => document.getElementById(id);

  // Written after load, because screen readers announce changes to a status area, not its first content.
  const toast = $("toast");
  let toastT;
  window.showToast = text => {
    toast.textContent = text;
    clearTimeout(toastT);
    toastT = setTimeout(() => { toast.textContent = ""; }, 8000);
  };
  if (toast.dataset.messages) setTimeout(() => showToast(toast.dataset.messages), 100);

  // <form data-confirm="question"> asks first
  const dlg = $("confirm");
  let pending = null;
  document.addEventListener("submit", e => {
    if (!e.target.dataset.confirm) return;
    e.preventDefault();
    pending = e.target;
    $("confirm-text").textContent = pending.dataset.confirm;
    dlg.showModal();
  });
  $("confirm-no").onclick = () => dlg.close();
  $("confirm-yes").onclick = () => { $("confirm-yes").disabled = true; pending.submit(); };

  // a table wider than the screen scrolls in its own box, so the keyboard must be able to reach it
  const reach = root => root.querySelectorAll(".prose table, .table-wrap").forEach(t => { if (t.scrollWidth > t.clientWidth) t.tabIndex = 0; });
  reach(document);
  document.querySelectorAll("details").forEach(d => d.addEventListener("toggle", () => { if (d.open) reach(d); }));   // no width while closed

  // a link to a heading opens the section it is in
  const openTarget = () => {
    const el = document.getElementById(decodeURIComponent(location.hash.slice(1))), fold = el && el.closest("details");
    if (fold && !fold.open) { fold.open = true; el.scrollIntoView(); }
  };
  addEventListener("hashchange", openTarget); openTarget();

  // rating groups (templates/_macros.html)
  document.querySelectorAll(".rating").forEach(group => {
    const error = document.createElement("span");
    error.className = "error small"; error.setAttribute("role", "alert");
    group.after(error);
    group.addEventListener("click", async e => {
      const b = e.target.closest("button");
      if (!b) return;
      const clear = b.getAttribute("aria-pressed") === "true";
      const body = new FormData();
      if (group.dataset.key) body.append("key", group.dataset.key);
      body.append("confidence", clear ? "" : b.dataset.v);
      error.textContent = "";
      try {
        const r = await fetch(group.dataset.url, { method: "POST", body });
        if (!r.ok) throw new Error(r.status);
        const data = await r.json();
        group.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x === b && !clear));
        if (data.note && $("rating-note")) $("rating-note").textContent = data.note;
      } catch {
        error.textContent = "Not saved. Check that the app is still running, then choose the rating again.";
      }
    });
  });
})();
