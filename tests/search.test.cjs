const assert = require("node:assert/strict");
const fs = require("node:fs");
const test = require("node:test");
const vm = require("node:vm");

test("recipe search filters matching recipes and reports an empty result", () => {
  const control = { hidden: true };
  const input = {
    value: "",
    closest: () => control,
    addEventListener(event, handler) {
      assert.equal(event, "input");
      this.onInput = handler;
    },
  };
  const cards = [
    { hidden: false, dataset: { search: "roasted sweet potato quiche" } },
    { hidden: false, dataset: { search: "smoky butternut squash soup" } },
    { hidden: false, dataset: { search: "zucchini and feta quiche" } },
  ];
  const empty = { hidden: true };
  const document = {
    querySelector(selector) {
      return selector === "#recipe-search" ? input : empty;
    },
    querySelectorAll(selector) {
      assert.equal(selector, "[data-recipe]");
      return cards;
    },
  };

  vm.runInNewContext(fs.readFileSync("assets/search.js", "utf8"), { document });
  assert.equal(control.hidden, false);

  input.value = "BUTTERNUT";
  input.onInput();
  assert.deepEqual(cards.map((card) => card.hidden), [true, false, true]);
  assert.equal(empty.hidden, true);

  input.value = "no matching recipe";
  input.onInput();
  assert.deepEqual(cards.map((card) => card.hidden), [true, true, true]);
  assert.equal(empty.hidden, false);
});
