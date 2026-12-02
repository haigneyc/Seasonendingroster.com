const element = id => document.getElementById(id);
const rosterURL = (owner, season) => "rosters.html?" + new URLSearchParams({owner, season});
async function loadJSON(path) {
  const response = await fetch(path, {cache: "no-cache"});
  if (!response.ok) throw new Error("Cannot load " + path);
  return response.json();
}

function playerKey(name) {
  return name.normalize("NFKD").toLowerCase().replace(/[\u0300-\u036f.'’\s-]/g, "");
}

function renderStreaks(body, runs) {
  body.replaceChildren();
  let rank = 0, previousLength = 0;
  for (const [index, run] of runs.entries()) {
    const length = run.end - run.start + 1;
    if (length !== previousLength) rank = index + 1;
    previousLength = length;
    const row = body.insertRow();
    row.insertCell().textContent = rank;
    const player = row.insertCell();
    player.textContent = run.player;
    const ownerName = document.createElement("small");
    ownerName.textContent = franchiseName(run.owner);
    player.append(ownerName);
    row.insertCell().textContent = length;
    row.insertCell().textContent = run.teams.join(" · ");
    const link = document.createElement("a");
    link.href = rosterURL(run.owner, run.end);
    link.textContent = run.start + "–" + run.end;
    row.insertCell().append(link);
  }
}

async function openArchive() {
  const {franchises, snapshots, streak_leaders, franchise_streak_leaders} = await loadJSON("site_data/roster_archive.json");
  const query = new URLSearchParams(location.search);
  const owners = Object.keys(franchises).sort((a, b) => franchiseName(a).localeCompare(franchiseName(b)));
  const owner = owners.includes(query.get("owner")) ? query.get("owner") : owners[0];
  const selector = element("streak-owner");
  for (const key of owners) selector.add(new Option(franchiseName(key), key, false, key === owner));
  renderStreaks(element("streak-rows"), streak_leaders);
  const renderFranchise = () => renderStreaks(element("franchise-streak-rows"), franchise_streak_leaders[selector.value] || []);
  selector.addEventListener("change", renderFranchise);
  renderFranchise();
  const entries = franchises[owner];
  const entry = entries.find(row => String(row.season) === query.get("season")) || entries[0];
  for (const key of owners) element("owner").add(new Option(franchiseName(key), key, false, key === owner));
  for (const row of entries) element("season").add(new Option(row.season, row.season, false, row === entry));
  element("owner").onchange = event => location.assign(rosterURL(event.target.value, entry.season));
  element("season").onchange = event => location.assign(rosterURL(owner, event.target.value));

  for (const [id, offset, arrow] of [["older", 1, "← "], ["newer", -1, "→ "]]) {
    const next = entries[entries.indexOf(entry) + offset];
    if (next) {
      const link = element(id);
      link.hidden = false;
      link.textContent = arrow + next.season;
      link.href = rosterURL(owner, next.season);
    }
  }
  element("seasonPage").hidden = false;
  element("seasonPage").href = "seasons/" + entry.season + ".html";
  element("edition").textContent = franchiseName(owner) + " / " + entry.season + " / Week " + entry.week;
  element("team").textContent = entry.team;
  element("roster-avatar").src = "assets/mascots/" + encodeURIComponent(owner) + ".webp";
  element("roster-avatar").hidden = false;
  const lineup = element("lineup");
  if (snapshots.includes(entry.season)) {
    const lastYear = entry.season - 1;
    const canCompare = snapshots.includes(lastYear) && entries.some(row => row.season === lastYear);
    const [teams, priorTeams] = await Promise.all([
      loadJSON("site_data/rosters_" + entry.season + ".json"),
      canCompare ? loadJSON("site_data/rosters_" + lastYear + ".json").catch(() => []) : [],
    ]);
    const team = teams.find(team => team.owner === owner);
    if (team?.players?.length) {
      const priorPlayers = priorTeams.find(row => row.owner === owner)?.players;
      const priorNames = new Set((priorPlayers || []).map(player => playerKey(player.name)));
      const streaks = new Map();
      for (const player of team.players) {
        const key = playerKey(player.name);
        if (priorNames.has(key)) streaks.set(key, 2);
      }
      let continuing = [...streaks.keys()];
      const minimumOnly = new Set();
      for (let year = lastYear - 1; continuing.length && entries.some(row => row.season === year); year--) {
        const history = snapshots.includes(year)
          ? await loadJSON("site_data/rosters_" + year + ".json").catch(() => [])
          : [];
        const players = history.find(row => row.owner === owner)?.players;
        if (!players?.length) {
          for (const key of continuing) minimumOnly.add(key);
          break;
        }
        const names = new Set(players.map(player => playerKey(player.name)));
        continuing = continuing.filter(key => names.has(key));
        for (const key of continuing) streaks.set(key, entry.season - year + 1);
      }
      let returning = 0;
      const table = document.createElement("table");
      table.className = "roster-table";
      table.innerHTML = "<thead><tr><th>Position</th><th>Player</th></tr></thead><tbody></tbody>";
      for (const player of team.players) {
        const row = table.tBodies[0].insertRow();
        row.insertCell().textContent = player.position;
        const nameCell = row.insertCell();
        nameCell.textContent = player.name;
        const key = playerKey(player.name);
        if (streaks.has(key)) {
          returning++;
          row.classList.add("returning-player");
          const label = document.createElement("span");
          label.className = "returning-label";
          label.textContent = "Returning · " + (minimumOnly.has(key) ? "at least " : "") + streaks.get(key) + " years";
          nameCell.append(" ", label);
        }
      }
      if (priorPlayers?.length || canCompare) {
        const caption = table.createCaption();
        caption.textContent = priorPlayers?.length
          ? returning + (returning === 1 ? " player" : " players") + " from the " + lastYear + " final roster"
          : "Comparison with the " + lastYear + " roster is unavailable.";
      }
      lineup.append(table);
      return;
    }
  }
  const [, league, teamId] = entry.key.match(/\.l\.(\d+)\.t\.(\d+)$/);
  const link = document.createElement("a");
  link.href = "https://football.fantasysports.yahoo.com/" + entry.season + (entry.season === 2007 || entry.season === 2008 ? "/f2/" : "/f1/") + league + "/" + teamId + "?week=" + entry.week;
  link.textContent = "View final week on Yahoo ↗";
  const note = document.createElement("p");
  note.textContent = "The player list for this season hasn’t been imported. Yahoo may require a league sign-in.";
  lineup.append(note, link);
}
openArchive().catch(() => { element("lineup").textContent = "Roster data could not be loaded. Reload to try again."; if (element("team").textContent === "Loading rosters…") element("team").textContent = "Archive unavailable"; });
