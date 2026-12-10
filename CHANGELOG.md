# Historia zmian

Gdy zmieniasz zasady eksperymentu, sposób pomiaru lub publikacji, dodaj wpis w tym samym PR. Podaj datę i link do PR, opisz różnicę względem poprzedniej wersji, jej skutek dla osoby prowadzącej badanie oraz powód decyzji. Przy zmianach specyfikacji zaznacz, które wymagania egzekwuje już kod.

## 2026-12-10 · Specyfikacja pipeline’u · [PR #128](https://github.com/slayerlabs/slayer/pull/128)

- **Co się zmienia?** Standard ewaluacji zyskał [specyfikację techniczną](docs/eval-pipeline-spec.md). Określa ona m.in. sposób sprawdzania tożsamości modelu, ponownego oceniania odpowiedzi i wyliczania przedziałów ufności. Wymagania czekają na implementację.
- **Jak to wpływa na pomiar?** Wcześniejsza instrukcja mówiła ogólnie o ponowieniu brakujących ID. Teraz ponawia się tylko etap, który zawiódł. Po awarii sędziego ocenia się zachowaną odpowiedź. Po wyczerpaniu prób pozycja pozostaje w mianowniku jako błędna, z oznaczeniem `unscorable` i ID przy wyniku.
- **Dlaczego?** Ponowne wygenerowanie poprawnie odebranej odpowiedzi dałoby modelowi dodatkową próbę. Ujawnienie nierozstrzygniętych pozycji pozwala zobaczyć, ile awarii wpłynęło na wynik.

## 2026-12-10 · Nowy protokół badań · [PR #127](https://github.com/slayerlabs/slayer/pull/127)

- **Co się zmieniło?** Z gałęzi głównej usunięto poprzednią aplikację, leaderboard i kod pomiarowy. W ich miejsce dodano zasady badań oraz [kartę eksperymentu](experiment.md). Kod i wyniki sprzed zmiany są dostępne w [ostatniej rewizji przed zmianą](https://github.com/slayerlabs/slayer/tree/8b9f4cdee259a4b5346afdb12b64ad75f24bfb6e).
- **Jak to wpływa na badanie?** Przed startem autor zapisuje baseline, minimalny opłacalny efekt i kryterium decyzji. Po pomiarze dopisuje dowody, koszt oraz decyzję, także przy wyniku nierozstrzygającym. Publikacja nowej tabeli wymaga pełnych przebiegów i ponownego przeliczenia przez CI.
- **Dlaczego?** Próg ustalony z góry pozwala ocenić, czy zysk uzasadnia koszt. Powiązanie liczby z rekordem przebiegu pozwala innej osobie sprawdzić, skąd pochodzi wynik.
