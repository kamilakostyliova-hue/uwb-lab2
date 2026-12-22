# Sprawozdanie z laboratoriów

Kamila Kostyliova

## Lab 2 — S3 i Lambda

Przygotowano stronę raportu koszyków w HTML i CSS. W LocalStack udostępniono
stronę statyczną z S3 oraz stronę generowaną przez Lambdę na podstawie szablonu.
Parametr adresu pozwala zmienić imię w nagłówku. Testy i dowody znajdują się
w katalogu lab2. Alternatywą dla hostingu S3 może być serwer HTTP w kontenerze.

## Lab 3 — IAM i S3

Przygotowano syntetyczną próbkę zamówień, obiekt kontrolny oraz politykę
odczytu ograniczoną do własnego prefiksu. Próba lokalna nie wykazała oczekiwanej
odmowy dostępu. Wynik i ograniczenie opisano w lab3. Weryfikacja na AWS pozostaje
do wykonania. Alternatywą dla bezpośrednio przypisanej polityki roli jest
zarządzanie dostępem przez politykę bucketu, zależnie od zasad konta.

## Lab 4 — HTTP API

Przygotowano trasy POST i GET, walidację danych, zapis DRAFT i odczyt stanu.
Testy lokalne obejmują powtórzenie i konflikt 409. Szablon SAM definiuje
API Gateway, Lambdę i DynamoDB. Alternatywą dla DynamoDB jest relacyjna baza
danych, gdy potrzebne są zapytania łączące wiele tabel.

## Lab 5 — SQS i Lambda

Przygotowano wysyłkę do kolejki, stan PENDING i worker zapisujący COMPLETED.
Warunkowy zapis chroni wynik przed duplikatem. Test obejmuje błąd wysyłki,
ponowienie i ponowne przetworzenie. Alternatywą dla SQS może być EventBridge,
gdy ważniejsze jest rozsyłanie zdarzeń do wielu odbiorców.

## Lab 6 — Reguły i analiza

Wydzielono funkcję decyzji dla dostępności produktów. Lokalna analiza 12
syntetycznych przypadków dała 1/4 odrzuceń w standard, 3/4 w limit i 0/4
w retry. O06 i O07 przekraczają limity, a O08 zawiera nieznany SKU.
Wyniki zapisano w lab6/analysis-local.json. Alternatywą dla skryptu jest
analiza danych w arkuszu lub Amazon Athena.

## Lab 7 — Docker i CI/CD

Przygotowano Dockerfile, interfejs HTTP oraz workflow testujące zmiany.
Konfiguracja wdrożenia używa OIDC, aktualizuje funkcję API i publikuje obraz
w ECR po skonfigurowaniu roli. Test HTTP wykonano lokalnie bez kontenera.
Wdrożenie i publikacja obrazu wymagają weryfikacji. Alternatywą dla GitHub
Actions jest AWS CodePipeline.

## Lab 8 — Kubernetes

Przygotowano Deployment, Service i skrypt aktualizacji oraz rollbacku.
Skrypt sprawdza odpowiedź HTTP po każdej zmianie obrazu. Próba w klastrze
lokalnym i demonstracja AWS pozostają do wykonania. Alternatywą dla lokalnego
klastra jest zarządzany EKS, który może generować dodatkowe koszty.

## Weryfikacja

Testy jednostkowe i lokalny test HTTP projektu przeszły. Szablony CloudFormation
sprawdzono przez cfn-lint. Dowody z AWS, Actions i Kubernetes należy uzupełnić
po rzeczywistym uruchomieniu zgodnie z instrukcjami w katalogach lab4–lab8.
