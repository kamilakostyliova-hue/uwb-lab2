# Lab 2 — Jedna strona, dwa sposoby udostępnienia

**Status: LocalStack działa, testy HTTP zaliczone 27.11.2026. Zrzuty S3 i Lambda kompletne.**

Autor: Kamila Kostyliova
Data wykonania: 27.11.2026

## Środowisko i zasoby

- Docker Compose + LocalStack, region `us-east-1`.
- Bucket strony: `uwb-raport-static`.
- Bucket szablonu (bez publicznej polityki): `uwb-raport-templates`.
- Obiekt szablonu: `template.html`.
- Funkcja Python: `uwb-raport`.
- Polecenia wdrożenia: w `commands.txt`.
- Odpowiedzi HTTP: w `http.txt`.

## S3 Website

Strona S3 została otwarta pod adresem `s3` z `urls.json`. Zrzuty pokazują adres, styl CSS oraz zdanie zmienione po publikacji: „Aktualizacja: raport uwzględnia najnowsze koszyki.”

![S3 Website — adres, nagłówek i CSS](screenshots/s3.png)

![S3 Website — adres i zdanie po aktualizacji](screenshots/s3-updated.png)

## Lambda Function URL

Funkcja zwróciła nagłówki „Raport dla Ola” i „Raport dla Jan” zależnie od parametru `imie`. Po pierwszym wywołaniu podmieniono obiekt `s3://uwb-raport-templates/template.html`, dodając zdanie o aktualizacji. Kolejne wywołania pobrały nową treść bez ponownego wdrażania funkcji; kolejność operacji zapisano w `commands.txt`.

![Lambda — Ola](screenshots/lambda-ola.png)

![Lambda — Jan](screenshots/lambda-jan.png)

![Lambda — Ola, adres i zdanie po aktualizacji](screenshots/lambda-ola-updated.png)

## HTTP i źródło

W pliku [http.txt](http.txt) zapisano rzeczywiste odpowiedzi:

| Żądanie | Wynik |
| --- | --- |
| S3 przed i po aktualizacji | HTTP 200 |
| Lambda `?imie=Ola` i `?imie=Jan` | HTTP 200, `Content-Type: text/html; charset=utf-8` |
| Lambda bez parametru lub `?imie=` | HTTP 400, komunikat z przykładem `?imie=Ola` |
| Imię zawierające znaczniki HTML | Znaki `<` i `>` zakodowane jako tekst |

Fragment obiektu pobranego z S3 ([template-from-s3.html](template-from-s3.html)):

```html
<h1 id="page-title">Raport dla {{IMIE}}</h1>
```

## Wniosek

W wariancie statycznym S3 zwraca zapisany plik HTML. To wystarcza, gdy wszyscy
odbiorcy mają otrzymać tę samą treść. W drugim wariancie Lambda odczytuje parametr
żądania, pobiera szablon z S3 i generuje odpowiedź HTML dla konkretnego imienia.
Oddzielenie szablonu od kodu pozwala zmieniać treść strony bez ponownego wdrażania
funkcji. Funkcja nie zapisuje spersonalizowanego HTML do S3: oryginalny szablon
zachowuje znacznik `{{IMIE}}`.

## Wyniki wykonanych testów

Potwierdzono HTTP 200 dla S3 i Lambdy (Ola, Jan), HTTP 400 bez imienia i dla pustego imienia, bezpieczne wyświetlanie znaczników HTML oraz aktualizację szablonu bez ponownego wdrażania funkcji. Odczytany obiekt S3 zachował `{{IMIE}}`. Dowody: `http.txt`, `commands.txt`, `template-from-s3.html`; adresy: `urls.json`.
