# Weryfikacja w AWS

Region: `eu-north-1`. Stos CloudFormation: `uwb-kamila-orders`.
Utworzenie zakończyło się `CREATE_COMPLETE` przy `Stage=4`, a aktualizacja
do `Stage=5` zakończyła się `UPDATE_COMPLETE`.

W konsoli testowej Lambda wywołano bezpośrednio handler API z syntetycznym
zdarzeniem POST. Dla identyfikatora `a5fb18ee-dfb5-47c6-819e-ec4a4716f312`
odpowiedź w etapie 4 miała `statusCode=201` i `status=DRAFT`.
Po zmianie etapu ponowiono POST z tymi samymi danymi. Odpowiedź miała
`statusCode=202`. Następny test GET zwrócił `statusCode=200`,
`status=COMPLETED`, `decision=APPROVED` i `apiVersion=v1`.
Oznacza to, że zapis, wysyłka do SQS i przetworzenie przez worker zadziałały.

Testy wykonano w konsoli Lambda. Podpisane wywołanie przez API Gateway,
osobny test odpowiedzi PENDING i korelacja logów CloudWatch pozostają do sprawdzenia.
Zasoby pozostają aktywne i mogą generować koszty.
