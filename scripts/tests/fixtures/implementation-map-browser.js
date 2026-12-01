(() => {
  const failures = [];
  let checks = 0;
  const check = (condition, message) => {
    checks += 1;
    if (!condition) failures.push(message);
  };
  const root = document.getElementById("weight-ios-map");
  const data = JSON.parse(document.getElementById("weight-ios-map-data").textContent);
  const text = (scope, selector) => scope.querySelector(selector)?.textContent || "";
  const stateLabel = (state) => state.replaceAll("_", " ").replace(/^./, (first) => first.toUpperCase());
  const fields = (scope) => [...scope.children]
    .filter((node) => node.classList.contains("audit-fields"))
    .map((node) => node.firstElementChild.textContent);
  const summaries = (scope) => [...scope.children]
    .filter((node) => node.tagName === "DETAILS")
    .map((node) => text(node, "summary"));

  const heading = root.querySelector("[data-phase-heading]");
  const phaseDetail = root.querySelector("[data-phase-detail]");
  const phasePicker = root.querySelector(".phase-picker");
  check(text(root, "[data-summary]") === data.summary, "summary matches source");
  check(text(heading, "h2").startsWith(data.activePhase + " · "), "initial phase matches source");
  check(phasePicker.children.length === data.phases.length, "phase picker count");

  data.phases.forEach((phase, index) => {
    phasePicker.children[index]?.click();
    check(text(heading, "h2") === phase.id + " · " + phase.title, phase.id + " phase heading");
    const pressed = [...phasePicker.querySelectorAll('[aria-pressed="true"]')];
    check(pressed.length === 1 && pressed[0] === phasePicker.children[index], phase.id + " pressed phase");
    const verified = phase.packages.filter((id) => data.packages[id].state === "verified").length;
    check(text(heading, "p") === stateLabel(phase.state) + " · " + verified + "/" + phase.packages.length + " packages verified",
      phase.id + " verified count and readable state");
    check([...phaseDetail.querySelectorAll(".audit-journey li")].map((node) => node.textContent).join("\n") === phase.journey.join("\n"),
      phase.id + " journey steps");
    check(fields(phaseDetail).includes("Integration dependencies") === Boolean(phase.dependencies.length),
      phase.id + " integration dependencies visibility");

    const rows = [...phaseDetail.children].filter((node) => node.tagName === "DETAILS");
    check(rows.length === phase.packages.length, phase.id + " package count");
    phase.packages.forEach((id, rowIndex) => {
      const record = data.packages[id];
      const row = rows[rowIndex];
      check(Boolean(row), id + " package row");
      if (!row) return;
      const title = id + " · " + record.title + " · " + stateLabel(record.state);
      check(text(row, "summary") === title + (record.mandatory ? "" : " · Optional"), id + " package title and optional state");
      const stack = row.querySelector(".audit-stack");
      const labels = fields(stack);
      check(labels.includes("Requires") === Boolean(record.dependencies.length), id + " dependencies visibility");
      check(labels.includes("Blocker") === Boolean(record.blocker), id + " blocker visibility");
      record.dependencies.forEach((dependency) => {
        const name = data.packages[dependency];
        const expected = name ? dependency + " · " + name.title : dependency;
        check(stack.textContent.includes(expected), id + " readable dependency");
      });
      const nested = summaries(stack);
      for (const [key, label] of [
        ["requirements", "Requirements"], ["qa", "QA cases"], ["tests", "Security cases"],
        ["controls", "Security controls"], ["evidence", "Recorded package evidence"],
      ]) {
        check(nested.some((summary) => summary === label || summary.startsWith(label + " (")) === Boolean(record[key].length),
          id + " " + label + " visibility");
      }
    });
  });

  for (const button of root.querySelectorAll("[data-view]")) {
    button.click();
    const shown = [...root.querySelectorAll("[data-panel]")].filter((panel) => !panel.hidden);
    const pressed = [...root.querySelectorAll('[data-view][aria-pressed="true"]')];
    check(shown.length === 1 && shown[0].dataset.panel === button.dataset.view, button.dataset.view + " visible panel");
    check(pressed.length === 1 && pressed[0] === button, button.dataset.view + " pressed tab");
  }

  const screen = root.querySelector('[data-panel="screen"]');
  const gaps = root.querySelector('[data-panel="gap"]');
  check(summaries(screen).length === data.screens.length, "screen ownership groups");
  check(gaps.children.length === data.gaps.length, "gap items");

  const select = root.querySelector("[data-security-select]");
  const securityDetail = root.querySelector("[data-security-detail]");
  const expectedIds = Object.keys(data.registry).filter((id) => /^(SEC|ST)-/.test(id));
  check([...select.options].map((option) => option.value).join("\n") === expectedIds.join("\n"), "security-only selectable items");
  expectedIds.forEach((id) => {
    select.value = id;
    select.dispatchEvent(new Event("change"));
    const entry = data.registry[id];
    check(text(securityDetail, "h3") === id + " · " + entry.title, id + " visible selected heading");
    check(fields(securityDetail).includes(id.startsWith("SEC-") ? "Control" : "Passing evidence"), id + " evidence label");
    check(securityDetail.textContent.includes(entry.body), id + " full evidence");
  });

  document.getElementById("map-browser-evidence").textContent = JSON.stringify({
    checks, failures, viewerErrors: window.mapViewerErrors,
  });
})();
