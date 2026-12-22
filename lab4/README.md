# Lab 4 — HTTP API i DynamoDB

Wariant zamówień. Wspólna implementacja znajduje się w [project](../project/).
Walidacja sprawdza UUID, scenariusz i pola zamówienia. Warunkowy zapis
DynamoDB chroni identyfikator przed nadpisaniem. Odczyt jest silnie spójny.

## Sprawdzenie lokalne

W katalogu `project` uruchom `python -m unittest discover -s tests -v`.
Test `test_draft_and_conflict` sprawdza 201, DRAFT, 200 i 409.
Nie jest to wdrożenie AWS.

## AWS

Po uzgodnieniu konta i regionu użyj instrukcji [wdrożenia](../project/README.md).
Wdróż z parametrem `Stage=4`. Uruchom podpisaną próbę
`python probe.py --url URL_API --region REGION --draft` z katalogu `project`.
Zachowaj odpowiedzi i wpis CloudWatch z identyfikatorem.
