"use strict";
// Two sliders, one winner. Every number comes from the results files in the block #data.
(() => {
  const data = JSON.parse(document.getElementById("data").textContent);
  const get = (id) => document.getElementById(id);
  const { sliders, hand } = data;
  const WINS = { thinker: "The thinker wins", player: "The quick bot wins", close: "Too close to call" };
  const PIPS = { thinker: "#heart", player: "#spade", close: "#diamond" };
  const COLOURS = { thinker: "thinker", player: "quick", close: "close" };
  const KIND_HELP = {
    simple: "It guesses the opponent's cards from how a trained player would have played, and plans against that.",
    resolving: "It may not promise any card of the opponent more than before. With enough steps, that cannot hurt.",
  };
  const HANDS = 100;
  const FULL_SIZE_AT = 8; // a loss this many times smaller gets the biggest mark
  const state = { row: 0, column: 0, kind: "simple" };

  const whole = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });
  const counted = (n, one, many) => `${whole.format(n)} ${n === 1 ? one : many}`;
  // chips lost in 100 hands: whole chips, or two digits if there are fewer than ten
  const shown = (loss) => {
    const lost = HANDS * loss;
    return lost >= 9.95 ? Math.round(lost) : Number(lost.toPrecision(2));
  };
  const chips = (loss) => String(shown(loss));
  // the difference of the numbers as they are shown, so that a reader gets the same
  const apart = (more, less) => chips((shown(more) - shown(less)) / HANDS);

  // ---- the map -------------------------------------------------------------------------------
  const SVG = "http://www.w3.org/2000/svg";
  const make = (name, attributes, parent) => {
    const node = document.createElementNS(SVG, name);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    if (parent) parent.append(node);
    return node;
  };
  const CELL = 26, LEFT = 42, TOP = 4, BELOW = 40;
  const columns = sliders.training.length, rows = sliders.steps.length;
  const x = (column) => LEFT + CELL * (column + 0.5);
  const y = (row) => TOP + CELL * (rows - row - 0.5);
  const field = get("field");
  const marks = [];

  function drawField() {
    field.setAttribute("viewBox", `0 0 ${LEFT + CELL * columns + 4} ${TOP + CELL * rows + BELOW}`);
    make("rect", { class: "band", id: "band-column", x: LEFT, y: TOP, width: CELL, height: CELL * rows, rx: 4 }, field);
    make("rect", { class: "band", id: "band-row", x: LEFT, y: TOP, width: CELL * columns, height: CELL, rx: 4 }, field);
    const label = (text, place, name = "") => {
      make("text", { ...place, class: name }, field).textContent = text;
    };
    sliders.training.forEach((rounds, column) => {
      if (Number.isInteger(Math.log2(rounds) / 2)) {
        label(whole.format(rounds), { x: x(column), y: TOP + CELL * rows + 16, "text-anchor": "middle" });
      }
    });
    sliders.steps.forEach((steps, row) => {
      if (row % 2 === 0) label(whole.format(steps), { x: LEFT - 7, y: y(row) + 4, "text-anchor": "end" });
    });
    label("more practice →", { x: LEFT + CELL * columns, y: TOP + CELL * rows + 34, "text-anchor": "end" }, "axis");
    label("↑ more thinking", { x: 0, y: TOP + CELL * rows + 34 }, "axis");
    for (let column = 0; column < columns; column += 1) {
      for (let row = 0; row < rows; row += 1) {
        marks.push({ column, row, node: make("use", {}, field) });
      }
    }
    make("rect", { class: "here", id: "here", x: LEFT, y: TOP, width: CELL, height: CELL, rx: 5 }, field);
  }

  function paintField() {
    const { winner, ratio } = sliders.kinds[state.kind];
    for (const { column, row, node } of marks) {
      const who = winner[column][row];
      const clear = Math.min(1, Math.abs(Math.log(ratio[column][row])) / Math.log(FULL_SIZE_AT));
      const size = who === "close" ? 5 : CELL * (0.42 + 0.44 * clear);
      node.setAttribute("href", PIPS[who]);
      node.setAttribute("class", COLOURS[who]);
      node.setAttribute("x", x(column) - size / 2);
      node.setAttribute("y", y(row) - size / 2);
      node.setAttribute("width", size);
      node.setAttribute("height", size);
    }
  }

  // ---- the duel ------------------------------------------------------------------------------
  function explain(who, quick, thinker) {
    if (who === "thinker") return `Thinking saves it ${apart(quick, thinker)} chips in ${HANDS} hands.`;
    if (who === "player") return `Thinking costs the thinker ${apart(thinker, quick)} more chips in ${HANDS} hands.`;
    return "The test bots disagree about who loses less.";
  }

  function show() {
    const { row, column, kind } = state;
    const found = sliders.kinds[kind];
    const quick = sliders.trained[column], thinker = found.loss[column][row];
    const who = found.winner[column][row];
    const most = Math.max(quick, thinker);
    get("verdict-words").textContent = WINS[who];
    get("verdict-pip").setAttribute("href", PIPS[who]);
    get("verdict").className = COLOURS[who];
    get("explain").textContent = explain(who, quick, thinker);
    for (const [name, loss] of [["quick", quick], ["thinker", thinker]]) {
      get(`${name}-chips`).textContent = chips(loss);
      get(`${name}-bar`).style.setProperty("--share", `${Math.max(1.2, (100 * loss) / most)}%`);
    }
    const rounds = counted(sliders.training[column], "round", "rounds");
    const steps = counted(sliders.steps[row], "step", "steps");
    const score = who === "close" ? `${chips(thinker)} and ${chips(quick)} chips lost` : `${chips(Math.min(quick, thinker))} chips lost against ${chips(most)}`;
    get("now").textContent = `${rounds}, ${steps}: ${WINS[who].toLowerCase()}, ${score}.`;
    get("training-value").textContent = rounds;
    get("steps-value").textContent = steps;
    for (const [id, place, count, words] of [["training", column, columns, rounds], ["steps", row, rows, steps]]) {
      const slider = get(id);
      slider.value = place;
      slider.setAttribute("aria-valuetext", words);
      slider.style.setProperty("--at", `${(100 * place) / (count - 1)}%`);
    }
    get("kind-help").textContent = KIND_HELP[kind];
    document.querySelector(`input[name=kind][value=${kind}]`).checked = true;
    get("band-column").style.transform = `translateX(${CELL * column}px)`;
    get("band-row").style.transform = `translateY(${CELL * (rows - 1 - row)}px)`;
    get("here").style.transform = `translate(${CELL * column}px, ${CELL * (rows - 1 - row)}px)`;
  }

  function move(change) {
    const repaint = change.kind && change.kind !== state.kind;
    Object.assign(state, change);
    if (repaint) paintField();
    show();
  }

  // ---- the hand ------------------------------------------------------------------------------
  const element = (name, className, text) => {
    const node = document.createElement(name);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const NAMES = { J: "jack", Q: "queen", K: "king", A: "ace" };

  function answerOf(calls) {
    if (calls > 0.995) return "It always calls.";
    if (calls < 0.005) return "It always folds.";
    return `It calls ${whole.format(HANDS * calls)} times in ${HANDS}.`;
  }

  function drawMind({ title, story, view }) {
    const mind = element("li", "mind");
    mind.append(element("h3", "", title), element("p", "what", "What it thinks the opponent holds, in percent"));
    const guess = element("div", "guess");
    guess.setAttribute("role", "img");
    guess.setAttribute("aria-label", hand.cards.map((card, i) => `${NAMES[card] || card}: ${whole.format(HANDS * view.believes[i])} percent`).join(", "));
    hand.cards.forEach((card, i) => {
      const column = element("div", card === hand.table ? "ace" : "");
      const pole = element("span", "pole", whole.format(HANDS * view.believes[i]));
      pole.style.setProperty("--share", `${HANDS * view.believes[i]}%`);
      column.append(pole, element("span", "mini", card));
      guess.append(column);
    });
    const raises = element("div", "raises");
    const which = hand.cards.filter((_, i) => view.raises[i]);
    raises.setAttribute("role", "img");
    raises.setAttribute("aria-label", which.length === hand.cards.length ? "every card" : which.map((card) => NAMES[card] || card).join(", "));
    hand.cards.forEach((card, i) => raises.append(element("span", view.raises[i] ? "mini" : "mini off", card)));
    mind.append(guess, element("p", "answer", answerOf(view.calls)), element("p", "", story),
      element("p", "what", "A perfect opponent now raises again with"), raises);
    return mind;
  }

  // ---- start ---------------------------------------------------------------------------------
  const indexOf = (list, value) => {
    const place = list.indexOf(Number(value));
    if (place < 0) throw new RangeError(`no such setting: ${value}`);
    return place;
  };
  drawField();
  get("training").max = columns - 1;
  get("steps").max = rows - 1;
  state.column = indexOf(sliders.training, sliders.begin.training);
  state.row = indexOf(sliders.steps, sliders.begin.steps);
  paintField();
  show();
  get("minds").append(...hand.minds.map(drawMind));

  get("training").addEventListener("input", (event) => move({ column: Number(event.target.value) }));
  get("steps").addEventListener("input", (event) => move({ row: Number(event.target.value) }));
  document.querySelectorAll("input[name=kind]").forEach((choice) => {
    choice.addEventListener("change", () => move({ kind: choice.value }));
  });
  document.querySelectorAll(".tries button").forEach((button) => {
    button.addEventListener("click", () => {
      move({
        column: indexOf(sliders.training, button.dataset.training),
        row: indexOf(sliders.steps, button.dataset.steps),
        kind: button.dataset.kind,
      });
      document.querySelector(".duel").scrollIntoView({ block: "nearest", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    });
  });
  field.addEventListener("click", (event) => {
    const box = field.getBoundingClientRect(), scale = field.viewBox.baseVal.width / box.width;
    const column = Math.floor(((event.clientX - box.left) * scale - LEFT) / CELL);
    const row = rows - 1 - Math.floor(((event.clientY - box.top) * scale - TOP) / CELL);
    if (column >= 0 && column < columns && row >= 0 && row < rows) move({ column, row });
  });
})();
