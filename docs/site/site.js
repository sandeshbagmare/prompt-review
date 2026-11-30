(() => {
  "use strict";
  const finder = document.getElementById("page-finder");
  const status = document.getElementById("search-status");
  const items = Array.from(document.querySelectorAll(".sidebar .page-links li"));
  finder?.addEventListener("input", () => {
    const query = finder.value.trim().toLocaleLowerCase();
    let visible = 0;
    for (const item of items) {
      const matches = item.textContent.toLocaleLowerCase().includes(query);
      item.hidden = !matches;
      if (matches) visible += 1;
    }
    status.textContent = query ? `${visible} page${visible === 1 ? "" : "s"} found.` : "";
  });
})();
