# Lab 3 — IAM i prywatne dane S3

Autor: Kamila Kostyliova

Instrukcja: https://github.com/valdemarcz/UWB/blob/main/lab-03-iam-s3.md

## Status

Przygotowano dane, politykę i skrypt weryfikacyjny. Próba lokalna nie spełnia
jeszcze kryterium zaliczenia: LocalStack zaakceptował odczyt kontrolny, mimo
`ENFORCE_IAM=1`. Nie uzyskano `AccessDenied`. Wynik zapisano w
[dowody/result.json](dowody/result.json). Nie jest to dowód wykonania w AWS.

## Wybór projektu

- Wariant: zamówienia, wyłącznie dane syntetyczne, 12 rekordów.
- Region roboczy lokalny: `us-east-1` (region AWS wymaga uzgodnienia).
- Prefiks nazw: `uwb-kamila-`.
- Prywatny bucket lokalny: `uwb-kamila-lab3`.
- Własny plik: `kamila/input/orders.csv`.
- Istniejący plik kontrolny: `control/input/control.csv`.
- Rola odczytująca: `uwb-kamila-input-reader`.

Rola ma tylko `s3:GetObject` dla własnego prefiksu. `s3:ListBucket` nie jest
potrzebne: znamy pełny klucz pliku. Przygotowanie wykonuje administrator;
oba odczyty wykonuje ta sama sesja STS roli odczytującej. Skrypt najpierw
potwierdza istnienie pliku kontrolnego jako administrator.

## Powtórzenie lokalne

Z tego katalogu, przy uruchomionym Docker Desktop:

```powershell
docker compose --env-file ../.env up -d --wait
docker compose --env-file ../.env exec -T localstack /opt/code/localstack/.venv/bin/python /workspace/verify.py
```

Port hosta to `127.0.0.1:4567`; Lab 2 na porcie 4566 pozostaje niezależne.
Token jest czytany z ignorowanego pliku `../.env`. Nie publikuj go.
Test ma zakończyć się błędem, jeśli kontrolny odczyt jest dozwolony.
Nie należy zastępować prawdziwej odmowy sztucznym komunikatem.

## Uruchomienie AWS — dopiero po uzgodnieniu z prowadzącym

Trzeba ustalić konto/profil, region, własny bucket albo prefiks kursowy oraz
uprawnienia do tworzenia roli i wykonania `sts:AssumeRole`.

Skrypt obsługuje przygotowanie NOWEGO, własnego bucketu, nie bucket kursowy.
Nie uruchamia się w AWS domyślnie. Przykładowy sposób uruchomienia po uzgodnieniu:

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install boto3
.venv/Scripts/python verify.py --aws --profile PROFIL_KURSOWY --region UZGODNIONY_REGION --bucket NOWA_UNIKALNA_NAZWA --prefix UZGODNIONY_PREFIKS
```

Nazwy wielkimi literami trzeba zastąpić uzgodnionymi wartościami. Skrypt tworzy
bucket, ustawia Block Public Access, przesyła dwa syntetyczne pliki i konfiguruje
rolę. Dla istniejącego bucketu zatrzymuje się; wariant bucketu kursowego wymaga
dostosowania do uprawnień nadanych przez prowadzącego. Próby AWS nie wykonano.

Po poprawnym uruchomieniu oba wyniki znajdują się razem w `dowody/result.json`.
Przed publikacją dowodu z AWS zanonimizuj rzeczywisty numer konta, zachowując
identyczne oznaczenie roli w obu próbach. Nie publikuj kluczy ani tokenów STS.
Zachowaj dane na kolejne laboratoria; zasoby usuń dopiero po ustaleniu z prowadzącym.

## Dokumentacja

- https://docs.localstack.cloud/aws/developer-tools/security-testing/iam-policy-enforcement/
- https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-policy-language-overview.html
