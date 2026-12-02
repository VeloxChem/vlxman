"use strict";

// Click (or Enter/Space on) any table header to sort by that column; click again to reverse.
// The sort is reapplied whenever a renderer replaces the table body.
(() => {
  const EMPTY = new Set(["", "—", "–", "-", "n/a"]);

  function cellKey(row, index) {
    const text = (row.cells[index]?.textContent || "").trim();
    if (EMPTY.has(text)) return { empty: true };
    const match = text.replace(/\u2212/g, "-").match(/^[-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?/i);
    return match ? { number: Number(match[0]), text } : { text };
  }

  function compare(a, b) {
    if (a.empty || b.empty) return Number(Boolean(a.empty)) - Number(Boolean(b.empty));
    if (a.number !== undefined && b.number !== undefined && a.number !== b.number) return a.number - b.number;
    if ((a.number !== undefined) !== (b.number !== undefined)) return a.number !== undefined ? -1 : 1;
    return a.text.localeCompare(b.text, undefined, { numeric: true, sensitivity: "base" });
  }

  function sortBody(table) {
    const index = Number(table.dataset.sortColumn);
    const body = table.tBodies[0];
    if (!body || Number.isNaN(index) || table.dataset.sortColumn === undefined) return;
    const rows = [...body.rows];
    if (rows.length < 2 || rows.some((row) => row.cells.length === 1 && row.cells[0].colSpan > 1)) return;
    const direction = table.dataset.sortDirection === "desc" ? -1 : 1;
    const keyed = rows.map((row, order) => ({ row, order, key: cellKey(row, index) }));
    keyed.sort((x, y) => {
      if (x.key.empty || y.key.empty) return compare(x.key, y.key) || x.order - y.order;
      return direction * compare(x.key, y.key) || x.order - y.order;
    });
    if (keyed.every((item, position) => item.row === rows[position])) return;
    table.sortObserver.disconnect();
    body.append(...keyed.map((item) => item.row));
    table.sortObserver.observe(body, { childList: true });
  }

  function updateHeaders(table) {
    [...table.tHead.rows[0].cells].forEach((cell, index) => {
      const active = String(index) === table.dataset.sortColumn;
      cell.setAttribute("aria-sort", active
        ? (table.dataset.sortDirection === "desc" ? "descending" : "ascending") : "none");
    });
  }

  function activate(table, index) {
    const same = table.dataset.sortColumn === String(index);
    table.dataset.sortDirection = same && table.dataset.sortDirection === "asc" ? "desc" : "asc";
    table.dataset.sortColumn = String(index);
    updateHeaders(table);
    sortBody(table);
  }

  for (const table of document.querySelectorAll("table")) {
    if (!table.tHead || !table.tBodies[0]) continue;
    table.sortObserver = new MutationObserver(() => sortBody(table));
    table.sortObserver.observe(table.tBodies[0], { childList: true });
    [...table.tHead.rows[0].cells].forEach((cell, index) => {
      cell.classList.add("sortable");
      cell.tabIndex = 0;
      cell.title = "Sort by this column";
      cell.setAttribute("aria-sort", "none");
      cell.addEventListener("click", () => activate(table, index));
      cell.addEventListener("keydown", (event) => {
        if (event.key !== "Enter" && event.key !== " ") return;
        event.preventDefault();
        activate(table, index);
      });
    });
  }
})();
