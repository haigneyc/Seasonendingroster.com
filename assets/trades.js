async function loadTrades() {
  const season = document.querySelector("#season");
  const franchise = document.querySelector("#franchise");
  const count = document.querySelector("#count");
  const deals = document.querySelector("#deals");
  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  }
  function tradeCard(trade) {
    const card = element("article", "", "card trade");
    card.append(element("h3", trade.date));
    const sides = element("div", "", "trade-sides");
    for (const receipt of trade.receivers) {
      const side = element("div", "", "trade-side");
      side.append(element("p", franchiseName(receipt.franchise), "mast-kicker"),
        element("h4", receipt.team + " received"));
      const assets = element("ul");
      for (const asset of [...receipt.players, ...receipt.picks]) assets.append(element("li", asset));
      side.append(assets);
      sides.append(side);
    }
    card.append(sides);
    return card;
  }
  try {
    const response = await fetch("site_data/trades.json");
    if (!response.ok) throw new Error("Trade archive unavailable");
    const archive = await response.json();
    const seasons = archive.seasons.sort((a, b) => b.season - a.season);
    for (const entry of seasons) season.add(new Option(entry.season, entry.season));
    const owners = new Set(seasons.flatMap(s => s.trades.flatMap(t => t.receivers.map(r => r.franchise))));
    for (const owner of [...owners].sort((a, b) => franchiseName(a).localeCompare(franchiseName(b)))) {
      franchise.add(new Option(franchiseName(owner), owner));
    }
    function render() {
      const content = document.createDocumentFragment();
      let total = 0;
      for (const entry of seasons) {
        if (season.value && String(entry.season) !== season.value) continue;
        const matches = entry.trades.filter(t => !franchise.value || t.receivers.some(r => r.franchise === franchise.value));
        if (!matches.length) continue;
        const section = element("section");
        const header = element("div", "", "section-heading");
        const source = element("a", "Yahoo transactions");
        source.href = entry.source;
        header.append(element("h2", String(entry.season)), source);
        section.append(header, ...matches.map(tradeCard));
        content.append(section);
        total += matches.length;
      }
      deals.replaceChildren(content);
      count.textContent = total ? total + (total === 1 ? " trade" : " trades") : "No trades match these filters.";
    }
    function readFilters() {
      const params = new URLSearchParams(location.search);
      for (const select of [season, franchise]) {
        const value = params.get(select.id);
        select.value = [...select.options].some(o => o.value === value) ? value : "";
      }
      render();
    }
    for (const select of [season, franchise]) {
      select.disabled = false;
      select.addEventListener("change", () => {
        const url = new URL(location.href);
        if (select.value) url.searchParams.set(select.id, select.value);
        else url.searchParams.delete(select.id);
        history.pushState(null, "", url);
        render();
      });
    }
    window.addEventListener("popstate", readFilters);
    readFilters();
  } catch {
    count.textContent = "The trade archive could not load. Refresh to try again.";
  }
}
loadTrades();
