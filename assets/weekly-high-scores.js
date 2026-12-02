async function loadWeeklyStandings() {
  const coverage = document.getElementById("coverage");
  try {
    const response = await fetch("site_data/weekly_high_scores.json", { cache: "no-cache" });
    if (!response.ok) throw new Error("Scores unavailable");
    const { season, league_id, teams, weeks } = await response.json();
    const wins = new Map(Object.keys(teams).map(id => [id, 0]));
    const ledger = document.getElementById("weeks");
    for (const { week, score, winners } of [...weeks].reverse()) {
      const row = ledger.insertRow();
      const link = document.createElement("a");
      link.href = `https://football.fantasysports.yahoo.com/f1/${league_id}?matchup_week=${week}&module=matchups&lhst=matchups`;
      link.textContent = `Week ${week}`;
      row.insertCell().append(link);
      row.insertCell().textContent = winners.map(id => teams[id]).join(" / ");
      row.insertCell().textContent = score.toFixed(2);
      for (const id of winners) wins.set(id, wins.get(id) + 1);
    }
    const standings = [...wins].sort(([a, x], [b, y]) => y - x || teams[a].localeCompare(teams[b]));
    const ranks = document.getElementById("ranks");
    let rank = 0;
    standings.forEach(([id, count], index) => {
      if (!index || count !== standings[index - 1][1]) rank = index + 1;
      const row = ranks.insertRow();
      for (const value of [rank, teams[id], count]) row.insertCell().textContent = value;
    });
    coverage.textContent = weeks.length
      ? `${season} season · Final through Week ${weeks[weeks.length - 1].week}`
      : `${season} season · Awaiting Week 1 results`;
    document.getElementById("results").hidden = false;
  } catch {
    coverage.textContent = "Weekly standings could not load. Refresh the page to try again.";
  }
}

loadWeeklyStandings();
