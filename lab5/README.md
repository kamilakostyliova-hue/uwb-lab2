# Lab 5 — SQS i Lambda

Kod API zapisuje PENDING i wysyła do SQS komunikat z `requestId`.
Po potwierdzeniu wysyłki zwraca 202. Brak potwierdzenia daje 503.
Ponowienie z tym samym ID umożliwia wysłanie komunikatu. Worker zapisuje
COMPLETED warunkowo, dzięki czemu duplikat nie nadpisuje wyniku.

Test `test_retry_and_duplicate` w [project](../project/) sprawdza błąd wysyłki,
ponowienie i zachowanie wyniku. Test HTTP uruchamia lokalny serwer.

W AWS wdróż `Stage=5`. Wyłącz powiązanie SQS z workerem, poczekaj na stan
Disabled, wyślij nowe żądanie i zapisz 202 oraz GET PENDING. Wznów powiązanie,
odczytaj COMPLETED i znajdź ID w CloudWatch. Powtórz POST i sprawdź wynik.
Test duplikatu workera jest w `test_retry_and_duplicate`.
Dowody AWS wymagają rzeczywistego uruchomienia.
