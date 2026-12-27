// Draws the network of artists with Cytoscape: the whole of it, around one artist, or the way
// from one artist to another. The switches show and hide each kind of tie. A first tap on an
// artist lights up its ties, a second one puts it in the middle.
(function () {
  const box = document.getElementById("connections-network");
  const find = (name) => document.querySelector(`[data-${name}]`);
  const info = find("info");
  const loading = find("loading");
  const legend = find("legend");
  const frame = document.getElementById("connections-frame");
  const switches = Array.from(document.querySelectorAll("input[data-tie]"));
  const HINT = "Tap an artist to see its ties; tap it again to put it in the middle.";
  const FAILED = "The network could not be drawn.";
  const MAX_FIT_ZOOM = 1.25;
  const centre = box.dataset.centre ? Number(box.dataset.centre) : null;
  const way = box.dataset.way === undefined ? null : box.dataset.way.split(",").filter(Boolean).map(Number);
  const steps = Number(box.dataset.steps);
  let network = null;
  let cy = null;
  let selected = null;

  const active = () => switches.filter((input) => input.checked).map((input) => input.dataset.tie);
  const tieName = (tie) =>
    switches.find((input) => input.dataset.tie === tie).parentElement.querySelector("[data-tie-name]").textContent;
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  // Turning by the golden angle keeps the colours of communities that follow each other apart
  const colour = (community) =>
    community === null ? "hsl(0, 0%, 55%)" : `hsl(${Math.round((community * 137.508) % 360)}, 60%, ${[62, 50, 74][community % 3]}%)`;

  function withTies(href) {
    const url = new URL(href, window.location.href);
    if (new URL(window.location.href).searchParams.has("ties")) url.searchParams.set("ties", active().join(","));
    return url.pathname + url.search;
  }

  const centreUrl = (id) => withTies(`${box.dataset.page}?artist=${id}${steps === 2 ? "&steps=2" : ""}`);

  // How many steps each artist in view is from the middle; 0 for all in the whole network
  function depths(links) {
    if (way) return new Map(way.map((id, index) => [id, index]));
    if (centre === null) return new Map(links.flatMap((link) => [[link.one, 0], [link.other, 0]]));
    const depth = new Map([[centre, 0]]);
    for (let step = 1; step <= steps; step++) {
      const from = new Set(depth.keys());
      links.forEach(({ one, other }) => {
        if (from.has(one) && !depth.has(other)) depth.set(other, step);
        if (from.has(other) && !depth.has(one)) depth.set(one, step);
      });
    }
    return depth;
  }

  function elements() {
    const shown = active();
    const links = network.links
      .map((link) => ({ ...link, ties: link.ties.filter((tie) => shown.includes(tie)) }))
      .filter((link) => link.ties.length);
    const depth = depths(links);
    const nodes = network.artists
      .filter((artist) => depth.has(artist.id))
      .map((artist) => {
        // Over the whole collection pictures would be specks
        const picture = centre !== null && artist.picture;
        return {
          data: {
            ...artist,
            id: String(artist.id),
            colour: colour(artist.community),
            picture: picture || null,
            size: Math.min((picture ? 34 : 14) + 6 * Math.sqrt(artist.records), 64),
            depth: depth.get(artist.id),
          },
          classes: [picture ? "picture" : "", artist.owned ? "" : "outside", artist.id === centre ? "centre" : ""].join(" "),
        };
      });
    const edges = links
      .filter((link) => depth.has(link.one) && depth.has(link.other))
      .filter((link) => !way || Math.abs(depth.get(link.one) - depth.get(link.other)) === 1)
      .map((link) => ({
        data: {
          id: `${link.one}-${link.other}`,
          source: String(link.one),
          target: String(link.other),
          ties: link.ties,
          records: link.records.filter((record) => shown.includes(record.tie)),
        },
        classes: link.ties[0],
      }));
    return nodes.concat(edges);
  }

  function style() {
    const text = css("--bs-body-color");
    const ground = css("--bs-tertiary-bg");
    const line = (tie, kind) => ({ selector: `edge.${tie}`, style: { "line-color": css(`--tie-${tie}`), "line-style": kind } });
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
          // Over the whole collection the names come when zoomed in, or they hide the lines
          "min-zoomed-font-size": centre === null ? 9 : 0,
        },
      },
      {
        selector: "node.picture",
        style: {
          "background-image": "data(picture)",
          // The pictures are at Discogs, which does not say other sites may read them
          "background-image-crossorigin": "null",
          "background-fit": "cover",
          "border-width": 3,
          "border-color": "data(colour)",
        },
      },
      { selector: "node.outside", style: { shape: "diamond" } },
      { selector: "node.centre", style: { "border-width": 4, "border-color": text } },
      { selector: "edge", style: { width: 2, "curve-style": "straight", opacity: 0.8 } },
      line("name", "dotted"),
      line("member", "solid"),
      line("together", "solid"),
      line("credit", "dashed"),
      { selector: "node.lit", style: { "min-zoomed-font-size": 0, "z-index": 9 } },
      { selector: ".faded", style: { opacity: 0.12, "text-opacity": 0 } },
    ];
  }

  function layout() {
    const common = { animate: false, padding: 24 };
    if (way) return { ...common, name: "breadthfirst", roots: way.slice(0, 1).map(String), spacingFactor: 1.1 };
    if (centre !== null) {
      return { ...common, name: "concentric", concentric: (node) => -node.data("depth"), levelWidth: () => 1, minNodeSpacing: 50 };
    }
    // The load has worked out the places
    return { ...common, name: "preset", positions: (node) => ({ x: node.data("x"), y: node.data("y") }) };
  }

  function say(text, artist) {
    info.textContent = text;
    const toCentre = find("to-centre");
    const toPage = find("to-page");
    toCentre.hidden = !artist || Number(artist.id) === centre;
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
    if (part && centre === null) fit(part);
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
      if (selected === node.id() && Number(node.id()) !== centre) {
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
    cy.layout(layout()).run();
    fit();
    say(cy.edges().length ? HINT : "No ties of these kinds.");
    loading.hidden = true;
    box.dataset.placed = "1";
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

  function filterList() {
    const shown = active();
    document.querySelectorAll("[data-ties]").forEach((row) => {
      row.hidden = !row.dataset.ties.split(" ").some((tie) => shown.includes(tie));
    });
    document.querySelectorAll("[data-tie-badge], [data-tie-record]").forEach((part) => {
      part.hidden = !shown.includes(part.dataset.tieBadge || part.dataset.tieRecord);
    });
    document.querySelectorAll("[data-ties] details").forEach((details) => {
      details.hidden = !details.querySelector("li:not([hidden])");
    });
  }

  // The address, the links and the forms take the switches along
  function keepTies() {
    const url = new URL(window.location.href);
    url.searchParams.set("ties", active().join(","));
    window.history.replaceState(null, "", url);
    document.querySelectorAll("a[data-keep-ties]").forEach((link) => link.setAttribute("href", withTies(link.href)));
    document.querySelectorAll(`form[action="${box.dataset.page}"]`).forEach((form) => {
      let field = form.querySelector('input[name="ties"]');
      if (!field) {
        field = document.createElement("input");
        field.type = "hidden";
        field.name = "ties";
        form.append(field);
      }
      field.value = active().join(",");
    });
  }

  switches.forEach((input) =>
    input.addEventListener("change", () => {
      keepTies();
      filterList();
      // The server works out the way, along the ties that are on
      if (way) window.location.reload();
      else if (network) draw();
    })
  );
  filterList();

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
