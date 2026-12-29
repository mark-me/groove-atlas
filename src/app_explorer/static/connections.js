// Draws the network of everyone with Cytoscape. A first tap on an artist lights up its ties, a
// second one opens the network around it. The kinds of tie that are on come from the server.
(function () {
  const box = document.getElementById("connections-network");
  const find = (name) => document.querySelector(`[data-${name}]`);
  const info = find("info");
  const loading = find("loading");
  const legend = find("legend");
  const frame = document.getElementById("connections-frame");
  const HINT = "Tap an artist to see its ties; tap it again to put it in the middle.";
  const FAILED = "The network could not be drawn.";
  const MAX_FIT_ZOOM = 1.25;
  let network = null;
  let cy = null;
  let selected = null;

  const active = box.dataset.ties.split(",");
  const tieName = (tie) => document.getElementById(`tie-${tie}`).textContent.trim();
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  // Turning by the golden angle keeps the colours of communities that follow each other apart
  const colour = (community) =>
    community === null ? "hsl(0, 0%, 55%)" : `hsl(${Math.round((community * 137.508) % 360)}, 60%, ${[62, 50, 74][community % 3]}%)`;

  const centreUrl = (id) => `${box.dataset.page}?artist=${id}${box.dataset.kept === undefined ? "" : `&ties=${box.dataset.kept}`}`;

  function elements() {
    const links = network.links
      .map((link) => ({ ...link, ties: link.ties.filter((tie) => active.includes(tie)) }))
      .filter((link) => link.ties.length);
    const tied = new Set(links.flatMap((link) => [link.one, link.other]));
    const nodes = network.artists
      .filter((artist) => tied.has(artist.id))
      .map((artist) => ({
        data: {
          ...artist,
          id: String(artist.id),
          colour: colour(artist.community),
          size: Math.min(14 + 6 * Math.sqrt(artist.records), 64),
        },
        classes: artist.owned ? "" : "outside",
      }));
    const edges = links.map((link) => ({
      data: {
        id: `${link.one}-${link.other}`,
        source: String(link.one),
        target: String(link.other),
        ties: link.ties,
        records: link.records.filter((record) => active.includes(record.tie)),
      },
      classes: link.ties[0],
    }));
    return nodes.concat(edges);
  }

  function style() {
    const text = css("--bs-body-color");
    const ground = css("--bs-tertiary-bg");
    // As the lines in connections.css
    const line = (tie, kind, dashes) => ({
      selector: `edge.${tie}`,
      style: { "line-color": css(`--tie-${tie}`), "line-style": kind, ...(dashes && { "line-dash-pattern": dashes }) },
    });
    return [
      {
        selector: "node",
        style: {
          "background-color": "data(colour)",
          width: "data(size)",
          height: "data(size)",
          label: "data(name)",
          color: text,
          "font-size": 11,
          "text-valign": "bottom",
          "text-margin-y": 4,
          "text-wrap": "wrap",
          "text-max-width": 110,
          "text-outline-color": ground,
          "text-outline-width": 2,
          // The names come when zoomed in, or they hide the lines
          "min-zoomed-font-size": 9,
        },
      },
      { selector: "node.outside", style: { shape: "diamond" } },
      { selector: "edge", style: { width: 2, "curve-style": "straight", opacity: 0.8 } },
      line("name", "dotted"),
      line("member", "solid"),
      line("together", "dashed", [12, 4, 2, 4]),
      line("credit", "dashed", [6, 4]),
      { selector: "node.lit", style: { "min-zoomed-font-size": 0, "z-index": 9 } },
      { selector: ".faded", style: { opacity: 0.12, "text-opacity": 0 } },
    ];
  }

  function say(text, artist) {
    info.textContent = text;
    const toCentre = find("to-centre");
    const toPage = find("to-page");
    toCentre.hidden = !artist;
    toPage.hidden = !artist || !artist.owned;
    if (artist) {
      toCentre.href = centreUrl(artist.id);
      toPage.href = `/artist/${artist.id}`;
    }
  }

  const communityName = (id) => (network.communities.find((community) => community.id === id) || {}).name;

  function describe(artist) {
    const records = artist.owned ? `${artist.records} ${artist.records === 1 ? "record" : "records"}` : "no records of their own";
    return [artist.name, records, communityName(artist.community)].filter(Boolean).join(" · ");
  }

  function describeLine(edge) {
    const { source, target, ties, records } = edge.data();
    const names = [source, target].map((id) => cy.getElementById(id).data("name")).join(" — ");
    const shown = records.slice(0, 4).map((record) => (record.detail ? `${record.title} (${record.detail})` : record.title));
    if (records.length > 4) shown.push("…");
    return [`${names}: ${ties.map(tieName).join(", ")}`, ...shown].join(" · ");
  }

  // Lights up a part of the network and fades the rest; without a part, lights up everything
  function light(part, pressed) {
    selected = null;
    legend.querySelectorAll("button").forEach((button) => button.setAttribute("aria-pressed", String(button === pressed)));
    cy.batch(() => {
      cy.elements().removeClass("faded lit");
      if (!part) return;
      cy.elements().not(part).addClass("faded");
      part.addClass("lit");
    });
    if (part) fit(part);
  }

  function fit(part) {
    cy.fit(part, 40);
    if (cy.zoom() > MAX_FIT_ZOOM) {
      cy.zoom(MAX_FIT_ZOOM);
      cy.center(part);
    }
  }

  function fillLegend() {
    const shown = new Set(cy.nodes().map((node) => node.data("community")));
    const buttons = network.communities
      .filter((community) => shown.has(community.id))
      .map((community) => {
        const button = document.createElement("button");
        const dot = document.createElement("span");
        button.type = "button";
        button.dataset.community = community.id;
        button.setAttribute("aria-pressed", "false");
        dot.className = "connections-dot";
        dot.style.background = colour(community.id);
        button.append(dot, community.name);
        button.addEventListener("click", () => {
          if (button.getAttribute("aria-pressed") === "true") {
            light(null);
            say(HINT);
            return;
          }
          const members = cy.nodes().filter((node) => node.data("community") === community.id);
          light(members.union(members.edgesWith(members)), button);
          say(`${community.name} · ${members.length} ${members.length === 1 ? "artist" : "artists"}`);
        });
        return button;
      });
    legend.replaceChildren(...buttons);
    find("legend-box").hidden = !buttons.length;
  }

  function start() {
    cy = cytoscape({ container: box, style: style(), minZoom: 0.05, maxZoom: 4 });
    // For whoever wants to look into the network from outside: a test, the console
    box.cy = cy;
    cy.on("tap", "node", (event) => {
      const node = event.target;
      if (selected === node.id()) {
        window.location.href = centreUrl(node.id());
        return;
      }
      light(node.closedNeighborhood());
      selected = node.id();
      say(describe(node.data()), node.data());
    });
    cy.on("tap", "edge", (event) => {
      light(event.target.union(event.target.connectedNodes()));
      say(describeLine(event.target));
    });
    cy.on("tap", (event) => {
      if (event.target !== cy) return;
      light(null);
      say(HINT);
    });
  }

  function place() {
    if (!cy) start();
    selected = null;
    cy.elements().remove();
    cy.add(elements());
    fillLegend();
    // The load has worked out the places
    cy.layout({ name: "preset", animate: false, positions: (node) => ({ x: node.data("x"), y: node.data("y") }) }).run();
    fit();
    say(cy.edges().length ? HINT : "No ties of these kinds.");
    loading.hidden = true;
    box.dataset.placed = "1";
    legend.querySelector(`[data-community="${box.dataset.community}"]`)?.click();
  }

  function failed(error) {
    console.error(error);
    loading.hidden = true;
    say(FAILED);
  }

  // Placing the artists holds up the page, so "Drawing" has to be painted first
  function draw() {
    loading.hidden = false;
    delete box.dataset.placed;
    requestAnimationFrame(() =>
      setTimeout(() => {
        try {
          place();
        } catch (error) {
          failed(error);
        }
      })
    );
  }

  function full(on) {
    const button = find("full");
    frame.classList.toggle("connections-full", on);
    button.textContent = on ? "Close full screen" : "Full screen";
    button.setAttribute("aria-pressed", String(on));
    if (!cy) return;
    cy.resize();
    fit();
  }

  find("fit").addEventListener("click", () => cy && fit());
  find("full").addEventListener("click", () => full(!frame.classList.contains("connections-full")));
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && frame.classList.contains("connections-full")) full(false);
  });

  fetch(box.dataset.url)
    .then((response) => {
      if (!response.ok) throw new Error(response.statusText);
      return response.json();
    })
    .then((data) => {
      network = data;
      draw();
    })
    .catch(failed);
})();
