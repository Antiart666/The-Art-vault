# Aktivera gästbok och besöksräknare

1. Skapa ett Supabase-projekt och kör hela `supabase.sql` i projektets SQL Editor.
2. Kopiera projektets URL och **publishable key** från projektets API-inställningar.
   Fyll i `SUPABASE_URL` och `SUPABASE_PUBLISHABLE_KEY` högst upp i `app.js`.
   Använd aldrig en secret- eller service_role-nyckel på webbplatsen.
3. Kör `python bygg_galleriet.py` och publicera ändringarna.

Utan konfiguration, vid lagringsblockering eller om tjänsten inte svarar visar
sidan att funktionen inte är tillgänglig. Inga hälsningar sparas lokalt som
om de vore publicerade.

Besöksräknaren räknar en slumpmässig identifierare per webbläsare/profil, inte
verifierade personer. Rensad webbläsarlagring, en annan enhet eller webbläsare
räknas därför som ett nytt besök. Identifieraren sparas i `localStorage` och
hos Supabase; informera besökarna och inhämta eventuellt nödvändigt samtycke
enligt de regler som gäller för webbplatsen.

Gästboken är offentlig och inlägg publiceras direkt utan moderering eller
automatiskt spamskydd. Namn, hälsning och datum lagras hos Supabase. Ägaren
ansvarar för att informera om behandlingen, bevaka inlägg och vid behov ta
bort dem via SQL Editor. Begränsa eller stäng av de publika funktionerna om
det uppstår missbruk. Kör inte SQL-filen mot ett projekt utan att först
granska rättigheterna och datalagringen.
