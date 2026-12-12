(() => {
  for (const table of document.querySelectorAll("table[data-tk-sortable-table]:not([data-tk-sort-ready])")) {
    const body = table.tBodies[0];
    if (!body) continue;
    table.setAttribute("data-tk-sort-ready", "");
    const headers = [...table.querySelectorAll("thead th[data-sort]")];
    function setSort(column, direction) {
      const key = column.dataset.sort;
      const kind = column.dataset.sortType;
      const rows = [...body.rows].sort((a, b) => {
        const left = a.dataset[key], right = b.dataset[key];
        if (!left || !right) return Number(!left) - Number(!right);
        return direction * (kind === "text" ? left.localeCompare(right) : Number(left) - Number(right));
      });
      body.append(...rows);
      for (const header of headers) {
        const active = header === column;
        if (active) header.setAttribute("aria-sort", direction === 1 ? "ascending" : "descending");
        else header.removeAttribute("aria-sort");
        header.querySelector("[aria-hidden=true]").textContent = active ? (direction === 1 ? "▲" : "▼") : "↕";
      }
    }
    for (const header of headers) {
      const button = document.createElement("button");
      button.type = "button";
      button.setAttribute("data-tk-comparison-sort", "");
      button.textContent = header.textContent.trim() + " ";
      const icon = document.createElement("span");
      icon.setAttribute("aria-hidden", "true");
      const order = header.getAttribute("aria-sort");
      icon.textContent = order === "ascending" ? "▲" : order === "descending" ? "▼" : "↕";
      button.append(icon);
      button.addEventListener("click", () => {
        const previous = header.getAttribute("aria-sort");
        setSort(header, previous === "ascending" || (!previous && header.dataset.sortDefault === "desc") ? -1 : 1);
      });
      header.replaceChildren(button);
    }
  }
})();
