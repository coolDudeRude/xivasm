document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".listing").forEach((listing) => {
    const toggle = listing.querySelector('[data-action="output"]');
    const fold = listing.querySelector('[data-action="fold"]');
    const blocks = [...listing.querySelectorAll("details.block")];
    const lines = [...listing.querySelectorAll('.listing-source span[id^="src-"]')];

    const show = (shown) => {
      listing.classList.toggle("source-only", !shown);
      toggle.setAttribute("aria-pressed", shown);
      toggle.textContent = `${shown ? "Hide" : "Show"} assembled program`;
      fold.hidden = !shown || blocks.length === 0;
      if (!shown) mark();
    };

    const mark = (start, end) => {
      lines.forEach((line, i) => line.classList.toggle("marked", i + 1 >= start && i + 1 <= end));
      blocks.forEach((block) =>
        block.classList.toggle("marked", Number(block.dataset.start) === start)
      );
    };

    const find = (number) =>
      blocks.find((b) => number >= b.dataset.start && number <= +b.dataset.end);

    toggle.addEventListener("click", () => {
      show(listing.classList.contains("source-only"));
    });

    fold.addEventListener("click", () => {
      const open = blocks.every((b) => !b.open);
      blocks.forEach((b) => (b.open = open));
    });

    listing.addEventListener("toggle", () => {
      fold.textContent = blocks.every((b) => !b.open) ? "Unfold all" : "Fold all";
    }, true);

    blocks.forEach((block) => {
      block.addEventListener("mouseenter", () => mark(+block.dataset.start, +block.dataset.end));
      block.addEventListener("mouseleave", () => mark());
    });

    lines.forEach((line, i) => {
      line.addEventListener("mouseenter", () => {
        if (listing.classList.contains("source-only")) return;
        const block = find(i + 1);
        if (block) mark(+block.dataset.start, +block.dataset.end);
      });
      line.addEventListener("mouseleave", () => mark());
      line.addEventListener("click", () => {
        const block = find(i + 1);
        if (!block || listing.classList.contains("source-only")) return;
        block.open = true;
        block.scrollIntoView({ block: "nearest" });
      });
    });
  });
});
