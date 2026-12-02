const franchiseNames = Object.freeze({
  "altman": "Matt Altman",
  "haigney": "Chris Haigney",
  "ian": "Ian Lane",
  "johnny": "John Condon",
  "kratz": "Kratz & Corey",
  "matty": "Matt Condon",
  "ml": "Mike Lane",
  "ott": "Peter Ott",
  "slater": "Dave Slater",
  "sterbank": "Mike Sterbank",
  "trendo": "Joe Trendowski",
  "vern": "Matt Verone",
  "winter": "Matt Winter",
  "z": "Greg Cupelo"
});

function franchiseName(key) {
  return franchiseNames[key] || key;
}
