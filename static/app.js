(function () {
  "use strict";

  const listEl = document.getElementById("items");
  const totalEl = document.getElementById("total");
  const errorEl = document.getElementById("error");
  const DARK_KEY = "darkMode";
  let items = [];
  let pending = 0; // votes still waiting for the server's reply

  /* ---------- dark mode ---------- */
  const darkToggle = document.getElementById("dark-toggle");
  function applyDark(on) {
    document.body.classList.toggle("dark", on);
    darkToggle.textContent = on ? "Light mode" : "Dark mode";
  }
  try { applyDark(JSON.parse(localStorage.getItem(DARK_KEY)) === true); } catch (e) { applyDark(false); }
  darkToggle.addEventListener("click", function () {
    const on = !document.body.classList.contains("dark");
    applyDark(on);
    try { localStorage.setItem(DARK_KEY, JSON.stringify(on)); } catch (e) { /* ignore */ }
  });

  /* ---------- messages ---------- */
  function showError(message) {
    errorEl.textContent = message; // textContent: shown as plain text
    errorEl.classList.remove("d-none");
  }
  function hideError() {
    errorEl.textContent = "";
    errorEl.classList.add("d-none");
  }

  /* ---------- rendering ---------- */
  function render() {
    items.sort(function (a, b) { return b.votes - a.votes || a.id - b.id; });
    const total = items.reduce(function (sum, i) { return sum + i.votes; }, 0);
    const top = items.length ? items[0].votes : 0;
    totalEl.textContent = total;
    listEl.innerHTML = "";

    items.forEach(function (item) {
      const isLeader = top > 0 && item.votes === top;

      const li = document.createElement("li");
      li.className = "list-group-item coffee-item d-flex align-items-center" +
        (isLeader ? " leader" : "");

      const info = document.createElement("div");
      info.className = "flex-grow-1 mr-3";

      const name = document.createElement("span");
      name.className = "coffee-name";
      name.textContent = item.name;
      info.appendChild(name);

      if (isLeader) {
        const badge = document.createElement("span");
        badge.className = "badge badge-warning ml-2";
        badge.textContent = "Leader";
        info.appendChild(badge);
      }

      const bar = document.createElement("div");
      bar.className = "progress share-bar";
      const fill = document.createElement("div");
      fill.className = "progress-bar bg-warning";
      fill.style.width = (total ? Math.round((item.votes / total) * 100) : 0) + "%";
      bar.appendChild(fill);
      info.appendChild(bar);

      const count = document.createElement("span");
      count.className = "badge badge-dark badge-pill vote-count mr-3";
      count.textContent = item.votes;

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-sm btn-primary";
      btn.textContent = "Vote";
      btn.addEventListener("click", function () { vote(item.id); });

      li.appendChild(info);
      li.appendChild(count);
      li.appendChild(btn);
      listEl.appendChild(li);
    });
  }

  /* ---------- server calls ---------- */
  async function load() {
    const res = await fetch("/items");
    if (!res.ok) { throw new Error("load failed"); }
    items = await res.json(); // the server's saved counts
    render();
  }

  async function vote(id) {
    pending++;
    try {
      const res = await fetch("/items/" + id + "/vote", { method: "POST" });
      const data = await res.json().catch(function () { return {}; });
      if (res.status === 404) {
        showError(data.error || "Item not found.");
        await load();
        return;
      }
      if (!res.ok) {
        showError(data.error || "Could not save your vote.");
        return;
      }
      hideError();
      // Update the count from the server's reply (never go backwards when
      // several fast replies arrive out of order).
      const current = items.find(function (i) { return i.id === data.id; });
      if (current) {
        current.votes = Math.max(current.votes, data.votes);
      } else {
        items.push(data);
      }
      render();
    } catch (e) {
      showError("Could not reach the server.");
    } finally {
      pending--;
    }
  }

  load().catch(function () { showError("Could not load the coffees."); });

  // Pick up votes from other people every few seconds
  setInterval(function () {
    if (pending === 0) { load().catch(function () { /* ignore */ }); }
  }, 5000);
})();
