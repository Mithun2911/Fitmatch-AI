/* The no-signup size check for the static showcase site.
 *
 * It runs the same rule as backend/app/services/quick_fit.py against the same
 * exported chart rows (site/data/charts.json) and the same ease bands, which are
 * also exported from the backend rather than copied by hand.
 *
 * Parity is enforced by scripts/check_site_quick_fit.mjs: it replays recorded
 * API answers through this file and fails on any difference. If the Python rule
 * changes, that check fails until this one is updated.
 *
 * UMD-ish so the same file runs in the browser and under Node for that check.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.QuickFit = factory();
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var CM_PER_INCH = 2.54;
  var CHEST_MARGIN_CM = 3.0;

  var FIT_REASON = {
    skinny: "Skinny Fit is the closest cut on the chart.",
    slim: "Slim Fit runs close to the body, so it needs a size with only a little room at the chest.",
    athletic: "Athletic Fit leaves room across the chest and tapers at the waist.",
    regular: "Regular Fit is the balanced cut, so it takes the size whose chest sits a little above yours.",
    straight: "Straight Fit keeps the same width from chest to hem.",
    relaxed: "Relaxed Fit is cut roomy, so it hangs away from the body by design.",
    boxy: "Boxy Fit is wide and short, so it needs width at the chest and a shorter body.",
    oversized: "Oversized Fit is meant to look big, so it leaves the most room of any cut.",
  };

  function toCm(value, unit) {
    return unit === "cm" ? Number(value) : Number(value) * CM_PER_INCH;
  }

  function measure(cm, unit) {
    if (cm === null || cm === undefined) return "—";
    var value = unit === "cm" ? cm : cm / CM_PER_INCH;
    var digits = Math.round(value * 10) / 10;
    return digits + (unit === "cm" ? " cm" : " in");
  }

  function bodyWord(cm, unit) {
    var value = unit === "cm" ? cm : cm / CM_PER_INCH;
    return Math.round(value * 10) / 10 + (unit === "cm" ? " cm" : " inch");
  }

  function shifted(band, offset) {
    return { lo: band[0] + offset, ideal: band[1] + offset, hi: band[2] + offset };
  }

  function outside(band, value) {
    if (value >= band.lo && value <= band.hi) return 0;
    var distance = value < band.lo ? band.lo - value : value - band.hi;
    return Math.round(distance * 100) / 100;
  }

  function rowsFor(data, brand, category) {
    return data.rows.filter(function (row) {
      return row.b === brand && row.c === category;
    });
  }

  function scoreRow(data, row, chestCm, waistCm) {
    var fit = data.fits[row.f] || data.fits.regular;
    var category = null;
    for (var i = 0; i < data.categories.length; i += 1) {
      if (data.categories[i].slug === row.c) category = data.categories[i];
    }
    var offset = category ? category.chest_offset || 0 : 0;
    var chestBand = shifted(fit.chest, offset);
    var waistBand = shifted(fit.waist, offset);
    var chestEase = row.chest !== null ? Math.round((row.chest - chestCm) * 100) / 100 : null;
    var waistEase = row.waist !== null && waistCm !== null ? Math.round((row.waist - waistCm) * 100) / 100 : null;
    return {
      row: row,
      fit: row.f,
      label: fit.label,
      chestEase: chestEase,
      waistEase: waistEase,
      chestBand: chestBand,
      waistBand: waistBand,
      chestMargin: chestEase === null ? 999 : outside(chestBand, chestEase),
      waistMargin: waistEase === null ? 999 : outside(waistBand, waistEase),
      order: row.o || 0,
    };
  }

  /* Smallest size that clears the cut's minimum room, else the closest row. */
  function pick(items, marginKey) {
    var usable = items.filter(function (item) {
      return item.chestEase !== null;
    });
    if (!usable.length) return null;
    var inside = usable
      .filter(function (item) {
        return item[marginKey] === 0;
      })
      .sort(function (a, b) {
        return a.order - b.order;
      });
    if (inside.length) return inside[0];
    return usable.slice().sort(function (a, b) {
      return a[marginKey] - b[marginKey] || a.order - b.order;
    })[0];
  }

  function accepted(item) {
    return item.chestEase !== null && item.chestMargin <= CHEST_MARGIN_CM;
  }

  function describe(item, unit, recommended) {
    return {
      fit: item.fit,
      fit_label: item.label,
      size: item.row.s,
      recommended: !!recommended,
      matched: accepted(item),
      garment_chest: measure(item.row.chest, unit),
      chest_cm: item.row.chest,
      room: item.chestEase === null ? null : measure(item.chestEase, unit),
      waist_ease_cm: item.waistEase,
      within_band: item.chestMargin === 0,
      minimum_room: measure(item.chestBand.lo, unit),
      chart_row_id: item.row.id,
      data_quality: item.row.q,
      reason: FIT_REASON[item.fit] || "This is how the cut is described on file.",
      note: accepted(item) ? "" : "No size on file for this cut sits close to your chest.",
    };
  }

  /**
   * Answer one check.
   * @param {object} data charts.json
   * @param {{brand:string, category:string, chest:number, waist?:number|null, unit?:string}} input
   */
  function answer(data, input) {
    var unit = input.unit === "cm" ? "cm" : "in";
    var chestCm = Math.round(toCm(input.chest, unit) * 100) / 100;
    var waistCm =
      input.waist === null || input.waist === undefined || input.waist === ""
        ? null
        : Math.round(toCm(input.waist, unit) * 100) / 100;

    var brand = null;
    data.brands.forEach(function (entry) {
      if (entry.slug === input.brand) brand = entry;
    });
    var category = null;
    data.categories.forEach(function (entry) {
      if (entry.slug === input.category) category = entry;
    });
    if (!brand || !category) return { matched: false, message: "Unknown brand or category." };

    var rows = rowsFor(data, brand.slug, category.slug);
    var base = {
      brand: brand,
      category: category,
      matched: false,
      headline: null,
      close_call: null,
      inputs_note: "",
      other_fits: [],
      request: { chest: input.chest, waist: input.waist ?? null, unit: unit, chest_cm: chestCm },
    };

    if (!rows.length) {
      return Object.assign(base, {
        message:
          brand.name + " has no stored " + category.name.toLowerCase() +
          " measurements to compare yet. Nothing was guessed.",
      });
    }

    var scored = rows.map(function (row) {
      return scoreRow(data, row, chestCm, waistCm);
    });

    var families = {};
    var order = [];
    scored.forEach(function (item) {
      if (!families[item.fit]) {
        families[item.fit] = [];
        order.push(item.fit);
      }
      families[item.fit].push(item);
    });

    var picks = order.map(function (fit) {
      return { fit: fit, item: pick(families[fit], "chestMargin") };
    });
    var winners = picks
      .filter(function (entry) {
        return entry.item && accepted(entry.item);
      })
      .sort(function (a, b) {
        return a.item.chestEase - b.item.chestEase || a.item.chestMargin - b.item.chestMargin;
      });

    if (!winners.length) {
      var nearest = scored.slice().sort(function (a, b) {
        return a.chestMargin - b.chestMargin;
      })[0];
      var span = rows.map(function (row) {
        return row.chest;
      });
      return Object.assign(base, {
        message:
          "No stored " + brand.name + " " + category.name.toLowerCase() +
          " size sits close to a " + bodyWord(chestCm, unit) + " chest: its " +
          order.length + " cuts run from " + measure(Math.min.apply(null, span), unit) +
          " to " + measure(Math.max.apply(null, span), unit) + " at the chest. The nearest is " +
          nearest.label + " size " + nearest.row.s + " at " + measure(nearest.row.chest, unit) +
          ", about " + measure(nearest.chestMargin, unit) + " too " +
          (nearest.chestEase < 0 ? "small" : "large") +
          ". Nothing was guessed — from the data on file, this brand is not where that chest should buy.",
        nearest: describe(nearest, unit, false),
        other_fits: picks
          .filter(function (entry) {
            return entry.item;
          })
          .map(function (entry) {
            return describe(entry.item, unit, false);
          }),
      });
    }

    var best = winners[0].item;
    var payload = describe(best, unit, true);
    var chestLabel = bodyWord(chestCm, unit);
    var reasons = [FIT_REASON[best.fit] || "This is how the cut is described on file."];

    reasons.push(
      "Size " + best.row.s + " measures " + measure(best.row.chest, unit) +
        " around the chest. Your chest is " + measure(chestCm, unit) +
        ", so that leaves " + measure(best.chestEase, unit) + " of room.",
    );
    if (best.chestMargin === 0) {
      reasons.push(
        best.label + " is designed to leave at least " + measure(best.chestBand.lo, unit) +
          " of room at the chest, and size " + best.row.s +
          " is the smallest size on file that clears it.",
      );
    } else {
      reasons.push(
        best.label + " is designed to leave at least " + measure(best.chestBand.lo, unit) +
          " of room at the chest. No size on file reaches that for you; size " + best.row.s +
          " comes within " + measure(best.chestMargin, unit) +
          " of it, so this is a close call.",
      );
    }
    if (best.waistEase !== null) {
      reasons.push(
        best.waistEase >= 0
          ? "At the waist it leaves " + measure(best.waistEase, unit) + "."
          : "The waist is " + measure(Math.abs(best.waistEase), unit) +
              " narrower than yours, so it relies on the fabric's stretch.",
      );
    }

    // The waist is a cross-check, not a second vote: flag it only when the size
    // chosen would be narrow at the middle for the waist given.
    var family = families[best.fit].slice().sort(function (a, b) {
      return a.order - b.order;
    });
    var closeCall = null;
    var inputsNote = "Add a waist measurement to double-check the size at the middle.";
    if (waistCm !== null && best.waistEase !== null) {
      var larger = null;
      for (var f = 0; f < family.length; f += 1) {
        if (family[f].order > best.order) {
          larger = family[f];
          break;
        }
      }
      if (best.waistEase < best.waistBand.lo) {
        closeCall = {
          chest_size: best.row.s,
          waist_size: larger ? larger.row.s : best.row.s,
          note:
            "Close call: the chest points to " + best.row.s + ", but at the waist this " +
            best.label + " measures " + measure(Math.abs(best.waistEase), unit) +
            " narrower than your " + measure(waistCm, unit) + " measurement." +
            (larger
              ? " Take " + larger.row.s + " if your waist is the priority; it adds room at the chest as well."
              : " There is no larger size on this chart to move up to."),
        };
        inputsNote = closeCall.note;
      } else if (best.waistEase > best.waistBand.hi) {
        inputsNote =
          "Your waist leaves " + measure(best.waistEase, unit) + " of room — more than this cut usually leaves (" +
          measure(best.waistBand.hi, unit) + "), which is normal for " + best.label +
          ". The chest still decides the size.";
      } else {
        inputsNote = "Your chest and waist both sit inside this size's ranges.";
      }
    }

    var others = picks
      .filter(function (entry) {
        return entry.item;
      })
      .map(function (entry) {
        return describe(entry.item, unit, entry.item === best);
      })
      .sort(function (a, b) {
        return Number(b.recommended) - Number(a.recommended) || Number(b.matched) - Number(a.matched);
      });

    return Object.assign(base, {
      matched: true,
      headline:
        brand.name + " size " + best.row.s + " in " + best.label +
        " suits a " + chestLabel + " chest.",
      best: payload,
      reasons: reasons,
      reason: reasons.join(" "),
      close_call: closeCall,
      inputs_note: inputsNote,
      other_fits: others,
      basis: {
        chart_row_id: best.row.id,
        data_quality: best.row.q,
        rows_compared: scored.length,
        fits_compared: order.length,
      },
    });
  }

  return { answer: answer, toCm: toCm, measure: measure, CHEST_MARGIN_CM: CHEST_MARGIN_CM };
});
