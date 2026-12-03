/**
 * Filter the rendered recipe links without replacing the no-script listing.
 * The searchable text is supplied by each recipe card's data attribute.
 */
function enableRecipeSearch() {
  const input = document.querySelector("#recipe-search");
  if (!input) return;
  const control = input.closest(".search-control");
  const cards = [...document.querySelectorAll("[data-recipe]")];
  const empty = document.querySelector(".search-empty");
  control.hidden = false;
  input.addEventListener("input", () => {
    const query = input.value.trim().toLocaleLowerCase();
    let matches = 0;
    for (const card of cards) {
      card.hidden = !card.dataset.search.includes(query);
      if (!card.hidden) matches += 1;
    }
    empty.hidden = matches !== 0;
  });
}

enableRecipeSearch();
