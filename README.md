# Slayer

Otwarte laboratorium polskich modeli językowych. Sprawdzamy, które zmiany w danych i treningu dają poprawę wartą swojego kosztu.

## Jak zacząć

Skopiuj [kartę eksperymentu](experiment.md) do zgłoszenia. Zapisz plan przed pierwszym pomiarem. Po zakończeniu dopisz wynik do tego samego zgłoszenia, również gdy próba się nie powiedzie.

1. **Nazwij decyzję.** Co zrobisz inaczej po wyniku dodatnim, ujemnym i nierozstrzygającym? Wybierz własny, zmierzony baseline i zmień jedną rzecz. Zapisz, co zamrażasz i co stroisz osobno dla każdego wariantu.
2. **Ustal próg przed startem.** Wybierz jedną główną metrykę, minimalny zysk uzasadniający koszt, test parowany i dopuszczalne regresje. Oszacuj szum między pytaniami, grupami, checkpointami i seedami tam, gdzie ma zastosowanie. Sprawdź, czy budżet pozwoli wykryć potrzebny efekt.
3. **Porównuj na tych samych warunkach.** Przypnij rewizje wag, danych, harnessu i karty benchmarku, precyzję, prompt, dekodowanie oraz wersję sędziego. Oba warianty oceń na tych samych identyfikatorach. Sprawdź pokrycie danych treningowych i uruchom kontrolę z oczekiwanym sukcesem i porażką.
4. **Zachowaj dowody.** Runner zapisuje konfigurację, koszt i dla każdego ID skrót żądania, odpowiedź, wywołania narzędzi, werdykt albo przyczynę błędu. Awaria infrastruktury oznacza niepełny przebieg. Ponów tylko etap, który zawiódł. Jeśli zawiódł sędzia, oceń ponownie zachowaną odpowiedź. Po wyczerpaniu prób oznacz pozycję jako unscorable, policz ją jako błędną i podaj jej ID przy wyniku. Zachowaj wszystkie próby i obejrzyj surowe odpowiedzi obu wariantów.
5. **Podejmij zapisaną decyzję.** Podaj liczebność, różnicę w parach, przedział 95%, koszt i regresje. Tani test wybiera kandydatów. Zmiana trafia do receptury po potwierdzeniu w docelowej skali według ustalonej reguły. Przy wyniku nierozstrzygającym zachowaj baseline.
6. **Publikuj liczby z pipeline’u.** Porównanie wymaga pełnego przebiegu report z kolejki, wyniku przeliczonego przez CI i tabeli wygenerowanej z rekordów. Pokaż średnią i liczbę wszystkich kwalifikujących się przebiegów. Oznaczenie Reproduced wymaga niezależnego powtórzenia w tolerancji karty. Wyniki wydawców mają osobną kolumnę ze źródłem.

## Status

To początek nowej serii eksperymentów. Repozytorium zawiera zasady i formularz. Kolejka, runner i generator tabel wymagają wdrożenia przed publikacją pierwszego wyniku. Trial służy diagnostyce, zwalidowany fast proxy selekcji wewnętrznej, a calibration sprawdzeniu zgodności z protokołem wydawcy.

[Standard ewaluacji](docs/evaluation.md) · [Specyfikacja pipeline’u i progi kontroli](docs/eval-pipeline-spec.md) · [Metoda eksperymentalna i przykład decyzji](docs/science.md)

[Historia zmian i uzasadnienia](CHANGELOG.md)

[Poprzedni kod, pomiary i historia projektu](https://github.com/slayerlabs/slayer/tree/8b9f4cdee259a4b5346afdb12b64ad75f24bfb6e)
