# Lab 3 — próba lokalna

Autor: Kamila Kostyliova

**Status: niegotowe do zaliczenia — brak wymaganego AccessDenied.**

Źródło wyników: [result.json](result.json).

Próbkę zamówień (nagłówek i 12 rekordów) przesłano pod
`s3://uwb-kamila-lab3/kamila/input/orders.csv`. Dedykowany plik kontrolny istnieje
pod `s3://uwb-kamila-lab3/control/input/control.csv`; administrator potwierdził
jego odczyt przed próbą roli.

Wszystkie cztery ustawienia Block Public Access są włączone. Bucket nie ma
publicznej polityki ani publicznego ACL. Polityka roli pozwala wyłącznie na
`s3:GetObject` dla `kamila/input/*`. Listowania nie przyznano.

Obie próby odczytu wykonano tą samą sesją:
`arn:aws:sts::000000000000:assumed-role/uwb-kamila-input-reader/kamila-lab3-read-test`.
Numer `000000000000` oznacza lokalny emulator, nie konto AWS.

| Próba | Rzeczywisty wynik | Oczekiwany wynik |
| --- | --- | --- |
| Własny prefiks `kamila/input/` | HTTP 200, 12 rekordów, zgodna suma SHA-256 | Odczyt dozwolony |
| Prefiks kontrolny `control/input/` | Odczyt dozwolony (UNEXPECTED ALLOW) | AccessDenied |

Wniosek: samo zapisanie polityki w emulatorze nie dowodzi ograniczenia dostępu.
Mimo włączonego `ENFORCE_IAM=1` środowisko lokalne nie odmówiło odczytu.
Skrypt prawidłowo wykrył problem i zakończył się błędem. Do zaliczenia trzeba
powtórzyć test w środowisku egzekwującym IAM oraz uzgodnić z prowadzącym AWS,
region i bucket/prefiks. Nie przedstawiono lokalnej próby jako poprawnego testu AWS.
