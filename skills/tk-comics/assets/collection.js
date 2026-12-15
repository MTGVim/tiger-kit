(() => {
  const shelf = document.querySelector(".strips");
  const choices = shelf.querySelectorAll("nav button");
  const articles = shelf.querySelectorAll("article");
  for (const button of choices) {
    button.addEventListener("click", () => {
      for (const item of choices) item.setAttribute("aria-pressed", String(item === button));
      for (const article of articles) article.hidden = article.id !== button.getAttribute("aria-controls");
      if (shelf.getBoundingClientRect().top < 0) shelf.scrollIntoView({ block: "start" });
    });
  }
  for (const [index, article] of articles.entries()) {
    const next = choices[(index + 1) % choices.length];
    const jump = article.querySelector("[data-next]");
    if (choices.length > 1) {
      jump.hidden = false;
      jump.textContent = (index + 1 === choices.length ? "처음으로 · " : "다음 만화 · ") + next.textContent;
      jump.addEventListener("click", () => {
        next.click();
        next.focus({ preventScroll: true });
      });
    }
    const image = article.querySelector("img");
    article.querySelector("[data-save]").addEventListener("click", () => {
      const link = document.createElement("a");
      link.href = image.src;
      const extension = image.src.startsWith("data:image/webp;") ? ".webp" : ".png";
      link.download = article.getAttribute("aria-label") + extension;
      link.click();
    });
  }
})();
