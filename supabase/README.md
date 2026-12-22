# Cursusresultaten in Supabase

De cursussen (GIS & Remote Sensing, FME en MOVE3) slaan de resultaten van deelnemers op in een Supabase-database.

- **Deelnemers** kiezen bij de start: *met naam* (uniek, e-mail optioneel, met certificaat) of *anoniem testen* (zonder certificaat). Ook anonieme resultaten worden opgeslagen.
- **Mijn resultaten** (`#resultaten` in elke cursus) toont de scores per module, de eindtoets en het certificaat.
- **Beheer**: `cursussen/beheer.html`, inloggen met e-mail en wachtwoord. Daar zie je alle resultaten, kun je zoeken, exporteren naar CSV en deelnemers verwijderen.
- **Certificaat controleren**: `cursussen/certificaat.html?code=XXXX-XXXX` (openbaar).

Zolang `cursussen/supabase-config.js` leeg is, werken de cursussen gewoon, alleen zonder database en certificaat.

## Eenmalig instellen (ongeveer 10 minuten)

1. **Project maken.** Ga naar <https://supabase.com>, log in en kies *New project*. Kies als regio **Europe (Frankfurt of Amsterdam/Ireland)**. Het gratis plan is genoeg.
2. **Database aanmaken.** Open in je project *SQL Editor* → *New query*, plak de hele inhoud van [`schema.sql`](schema.sql) en klik *Run*.
3. **Jezelf beheerder maken.** Voer in de SQL Editor uit (met je eigen e-mailadres):
   ```sql
   insert into public.beheerders (email) values ('jouw@email.nl');
   ```
4. **Inlogaccount maken.** Ga naar *Authentication* → *Users* → *Add user* → *Create new user*. Vul hetzelfde e-mailadres en een sterk wachtwoord in en vink *Auto Confirm User* aan.
5. **Nieuwe aanmeldingen uitzetten.** *Authentication* → *Sign In / Providers*: zet *Allow new users to sign up* **uit**. Zo kan niemand anders een account maken. (Ook met een account ziet alleen een e-mailadres uit de tabel `beheerders` resultaten.)
6. **Sleutels invullen.** *Project Settings* → *API Keys*. Kopieer de **Project URL** en de **publishable key** (begint met `sb_publishable_`) naar `cursussen/supabase-config.js`:
   ```js
   window.SB = {
     url: "https://abcdefgh.supabase.co",
     key: "sb_publishable_..."
   };
   ```
   Gebruik **nooit** de *secret* key of de *service_role* key in de website.
7. Zet de wijziging online en open een cursus: je krijgt nu de keuze *met naam* of *anoniem*. Open daarna `cursussen/beheer.html` en log in.

## Hoe het beveiligd is

- Bezoekers (rol `anon`) kunnen de tabellen **niet** lezen of rechtstreeks beschrijven. Ze kunnen alleen een paar functies aanroepen: zich aanmelden, hun eigen voortgang opslaan, een certificaat aanvragen, een code controleren en hun eigen gegevens verwijderen.
- Elke deelnemer krijgt een geheime sleutel die alleen in zijn eigen browser staat. Zonder die sleutel kan niemand andermans resultaten wijzigen.
- Alleen ingelogde beheerders (e-mail in `beheerders`) kunnen alle resultaten lezen en deelnemers verwijderen. De geheime sleutels van deelnemers zijn ook voor de beheerder onleesbaar.
- Een certificaat krijg je alleen met een naam en een score van 70% of meer: de eindtoets bij FME en MOVE3, en alle modules af met 70% van de quizvragen goed bij GIS.

Let op: de scores worden in de browser berekend. Iemand met technische kennis kan dus een hoge score insturen. Voor een gratis cursus is dat acceptabel; het certificaat is een bewijs van deelname, geen officieel diploma.

## Privacy (AVG)

- Opgeslagen worden: naam (of niets bij anoniem), e-mail als die is ingevuld, en de cursusresultaten. Deelnemers geven vooraf toestemming met een vinkje.
- Deelnemers kunnen hun gegevens zelf verwijderen via *Mijn resultaten* → *Mijn gegevens uit de database verwijderen*. Als beheerder kun je een deelnemer verwijderen in `beheer.html`.
- Kies een EU-regio voor je Supabase-project.

## Nog een beheerder toevoegen

Herhaal stap 3 en 4 met het e-mailadres van de nieuwe beheerder.

## Opnieuw uitvoeren

`schema.sql` kun je veilig opnieuw draaien (bijvoorbeeld na een update); bestaande gegevens blijven staan.
