# Lab 2 — Raport koszyków

Projekt do zadania: https://github.com/valdemarcz/UWB/blob/main/LAB2.md

## Stan

LocalStack uruchomiony; testy jednostkowe i HTTP zaliczone. Rzeczywiste wyniki
są zapisane w dowody/. Zrzuty ekranu dodano do raportu. Autor: Kamila Kostyliova. Pozostało opublikować repozytorium.

## Uruchomienie w Windows

1. Zainstaluj WSL 2 i Docker Desktop (Linux containers). Uruchom Docker Desktop.
2. Utwórz konto LocalStack: https://app.localstack.cloud/ i pobierz Auth Token.
3. Skopiuj `.env.example` do `.env` i wpisz token tylko w `.env`.
   Nie wysyłaj tokenu na GitHub ani do raportu.
4. Otwórz terminal w tym katalogu i uruchom:

```powershell
python -m unittest discover -s tests -v
python deploy.py
```

Skrypt używa AWS CLI (`awslocal`) wewnątrz kontenera. Nie wymaga instalacji AWS CLI
ani boto3 na Windows. Boto3 jest dostępne w środowisku Lambda Python.
Wszystkie operacje AWS trafiają do lokalnego emulatora.

Skrypt tworzy dwa buckety i funkcję, publikuje pierwszą wersję strony, aktualizuje ją,
sprawdza odpowiedzi HTTP, aktualizuje sam szablon bez ponownego wdrażania Lambdy
i zapisuje rzeczywiste wyniki w `dowody/`. Przy błędzie zatrzymuje się.
Ponowne uruchomienie aktualizuje zasoby tej laboratoryjnej aplikacji.
Obraz LocalStack używa `latest`; faktyczny obraz jest odnotowany przez `docker compose images`.

Po udanym uruchomieniu otwórz adresy z `dowody/urls.json`, zrób zrzuty ekranu
z widocznym paskiem adresu i uzupełnij `dowody/02-s3-lambda.md`.
Nie uruchamiaj `docker compose config` do publicznego logu — może ujawnić token.

Zatrzymanie: `docker compose down`. Dane emulatora nie są utrwalane: po usunięciu
kontenera odtwórz je przez `python deploy.py`.

## Pliki

- `www/`: strona statyczna z osobnym CSS.
- `template.html`: samodzielny szablon z CSS i `{{IMIE}}`.
- `function/handler.py`: funkcja czytająca szablon z prywatnego bucketu.
- `compose.yaml`: LocalStack, port ograniczony do localhost, socket Dockera dla Lambdy.
- `bucket-policy.json`: publiczny odczyt wyłącznie bucketu strony statycznej.
- `deploy.py`: wdrożenie, aktualizacje, testy integracyjne i zapis poleceń.

## Oddanie

Po wykonaniu wszystkich testów i dodaniu rzeczywistych zrzutów ekranu prześlij
projekt do swojego repozytorium GitHub. Prowadzącemu wyślij link do konkretnego
commita. Nie dodawaj `.env`, `build/`, ani katalogów środowiska Pythona.

## Dokumentacja

- https://docs.localstack.cloud/aws/getting-started/installation/
- https://docs.localstack.cloud/aws/services/lambda/
- https://docs.aws.amazon.com/lambda/latest/dg/urls-invocation.html

