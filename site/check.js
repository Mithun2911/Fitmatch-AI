/* Wiring for the no-signup check on the static showcase site.
 *
 * The rules live in quick-fit.js and the chart rows in data/charts.json. This
 * file only reads the form, calls QuickFit.answer and renders the result. */

(function () {
  "use strict";

  var data = null;
  var unit = "in";
  var form = document.getElementById("qf-form");
  var resultBox = document.getElementById("qf-result");
  var chestInput = document.getElementById("qf-chest");
  var waistInput = document.getElementById("qf-waist");
  var brandSelect = document.getElementById("qf-brand");
  var categorySelect = document.getElementById("qf-category");

  if (!form || !resultBox) return;

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  function setUnit(next) {
    if (next === unit) return;
    [chestInput, waistInput].forEach(function (input) {
      var value = Number(input.value);
      if (!input.value.trim() || isNaN(value)) return;
      var converted = next === "cm" ? value * 2.54 : value / 2.54;
      input.value = String(Math.round(converted * 10) / 10);
    });
    unit = next;
    document.getElementById("qf-unit-1").textContent = unit;
    document.getElementById("qf-unit-2").textContent = unit;
    var limits = unit === "cm" ? { min: 50, max: 200 } : { min: 20, max: 80 };
    [chestInput, waistInput].forEach(function (input) {
      input.min = String(limits.min);
      input.max = String(limits.max);
      input.placeholder = input === chestInput ? (unit === "cm" ? "101.5" : "40") : unit === "cm" ? "86" : "34";
    });
    Array.prototype.forEach.call(document.querySelectorAll(".qf-unit button"), function (button) {
      button.setAttribute("aria-pressed", String(button.dataset.unit === unit));
    });
    resultBox.replaceChildren();
  }

  function badges(best) {
    var row = el("div", "qf-badges");
    row.append(el("span", "qf-tag", best.size));
    row.append(el("span", "qf-tag", best.fit_label));
    row.append(
      el(
        "span",
        "qf-tag " + (best.within_band ? "ok" : "warn"),
        best.within_band ? "Inside the band" : "Close call",
      ),
    );
    row.append(
      el(
        "span",
        "qf-tag sample",
        best.data_quality === "verified" ? "Verified source" : "Sample data",
      ),
    );
    return row;
  }

  function renderAnswer(answer) {
    var wrap = el("div", "qf-answer");
    wrap.append(
      el("p", "qf-kicker", answer.brand.name + " · " + answer.category.name),
    );
    wrap.append(el("p", "qf-headline", answer.headline));
    wrap.append(badges(answer.best));

    var list = el("ul", "qf-reasons");
    answer.reasons.forEach(function (line) {
      list.append(el("li", null, line));
    });
    wrap.append(list);

    if (answer.close_call) {
      var call = el("div", "qf-warn");
      call.append(el("strong", null, "Close call"));
      call.append(el("p", null, answer.close_call.note));
      wrap.append(call);
    } else if (answer.inputs_note) {
      wrap.append(el("p", "qf-basis", answer.inputs_note));
    }

    if (answer.other_fits.length) {
      wrap.append(el("h3", "qf-sub", "The same brand's other cuts"));
      var grid = el("div", "qf-others");
      answer.other_fits.forEach(function (entry) {
        var card = el("div", "qf-cut" + (entry.recommended ? " is-best" : ""));
        var head = el("div", "qf-cut-head");
        head.append(el("span", null, entry.fit_label));
        head.append(el("b", null, entry.matched ? entry.size : "no match"));
        card.append(head);
        card.append(
          el(
            "p",
            null,
            entry.matched
              ? entry.garment_chest + " chest · " + entry.room + " of room"
              : "No size on file sits close to your chest.",
          ),
        );
        grid.append(card);
      });
      wrap.append(grid);
    }

    wrap.append(
      el(
        "p",
        "qf-basis",
        "Based on " +
          answer.brand.name +
          "'s stored size-chart row for " +
          answer.best.fit_label +
          " size " +
          answer.best.size +
          " (row #" +
          answer.best.chart_row_id +
          "), which measures " +
          answer.best.garment_chest +
          " around the chest. " +
          (answer.best.data_quality === "verified"
            ? "That row is marked as verified."
            : "That row is illustrative sample data, not an official brand chart."),
      ),
    );
    return wrap;
  }

  function renderNoMatch(answer) {
    var wrap = el("div", "qf-answer");
    var warn = el("div", "qf-warn");
    warn.append(el("strong", null, "No size on file fits"));
    warn.append(el("p", null, answer.message));
    wrap.append(warn);
    if (answer.nearest) {
      wrap.append(
        el(
          "p",
          "qf-basis",
          "Nearest row: " +
            answer.nearest.fit_label +
            " size " +
            answer.nearest.size +
            " at " +
            answer.nearest.garment_chest +
            " around the chest (chart row #" +
            answer.nearest.chart_row_id +
            ").",
        ),
      );
    }
    return wrap;
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    if (!data) return;
    var chest = Number(chestInput.value);
    if (!chestInput.value.trim() || isNaN(chest)) {
      resultBox.replaceChildren(
        el(
          "div",
          "qf-warn",
          "Enter your chest in " + (unit === "cm" ? "centimetres" : "inches") + " to continue.",
        ),
      );
      return;
    }
    var waist = waistInput.value.trim() ? Number(waistInput.value) : null;
    var answer = QuickFit.answer(data, {
      brand: brandSelect.value,
      category: categorySelect.value,
      chest: chest,
      waist: waist,
      unit: unit,
    });
    resultBox.replaceChildren(
      answer.matched ? renderAnswer(answer) : renderNoMatch(answer),
    );
  });

  Array.prototype.forEach.call(document.querySelectorAll(".qf-unit button"), function (button) {
    button.addEventListener("click", function () {
      setUnit(button.dataset.unit);
    });
  });

  fetch("data/charts.json")
    .then(function (response) {
      if (!response.ok) throw new Error("HTTP " + response.status);
      return response.json();
    })
    .then(function (payload) {
      data = payload;
      payload.brands.forEach(function (brand) {
        var option = el("option", null, brand.name);
        option.value = brand.slug;
        brandSelect.append(option);
      });
      payload.categories.forEach(function (category) {
        var option = el("option", null, category.name);
        option.value = category.slug;
        categorySelect.append(option);
      });
      brandSelect.value = payload.brands.some(function (brand) { return brand.slug === "hm"; })
        ? "hm"
        : payload.brands[0].slug;
      categorySelect.value = "t-shirts";
    })
    .catch(function (error) {
      console.error("chart data failed to load:", error);
      resultBox.replaceChildren(
        el("p", "qf-basis", "The size charts could not be loaded. Open the page over HTTP and try again."),
      );
    });
})();
