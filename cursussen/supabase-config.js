// Koppeling met de resultatendatabase (Supabase).
// Vul hier de Project URL en de *publishable* key in (Project Settings → API Keys).
// De publishable key mag openbaar zijn: de database laat anonieme bezoekers
// alleen hun eigen resultaat opslaan. Zet hier NOOIT een secret/service_role key.
// Leeg laten = de cursussen werken gewoon, alleen zonder database en certificaat.
window.SB = {
  url: "",
  key: ""
};
