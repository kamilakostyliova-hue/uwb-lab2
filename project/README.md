# Projekt AWS — zamówienia

Autor: Kamila Kostyliova. Wariant zamówień z syntetycznymi danymi.
Kod wspólny dla Lab 4–8. Instrukcje i stan dowodów są w katalogach lab4–lab8.

## Testy lokalne

W tym katalogu:

```powershell
python -m unittest discover -s tests -v
python analyze.py --out ../lab6/analysis-local.json
python -m app.local
```

W drugim terminalu można wykonać `python probe.py --url http://127.0.0.1:8080`.
Serwer lokalny korzysta z pamięci procesu i lokalnej kolejki. Restart usuwa stan.
Testy HTTP uruchamiają własny proces i kończą go po próbie.

## AWS

Wdrożenie wymaga AWS CLI, AWS SAM CLI, skonfigurowanej sesji i uzgodnionego
regionu. Zasoby mogą generować koszty, szczególnie ECR i logi. Sprawdź plan
Free/Paid oraz zasady prowadzącego przed wdrożeniem. Nie zapisuj kluczy w Git.
Przykłady używają profilu `lab` i regionu `us-east-1` po ich skonfigurowaniu.
Zmień wartości na uzgodnione. Potrzebne są uprawnienia do CloudFormation,
IAM, Lambda, API Gateway, SQS, DynamoDB, ECR i zasobów pakowania SAM.

```powershell
aws sts get-caller-identity --profile lab
sam validate --lint --template-file template.yaml --region us-east-1 --profile lab
sam build --template-file template.yaml
sam deploy --guided --profile lab
```

W kreatorze wybierz własną nazwę stosu, region i parametr `Stage=4`.
Zatwierdzenie tworzenia ról IAM jest wymagane przez SAM. Zachowaj konfigurację
wdrożenia bez sekretów. Kolejne etapy wdrażaj tym samym stosem, zmieniając
parametr Stage na 5, 6, 7 lub 8. Przykład po przygotowaniu artefaktów:

```powershell
sam build
sam deploy --stack-name uwb-kamila-orders --region us-east-1 --profile lab --capabilities CAPABILITY_IAM --parameter-overrides Stage=6 --resolve-s3
aws cloudformation describe-stacks --stack-name uwb-kamila-orders --region us-east-1 --profile lab --query "Stacks[0].Outputs"
```

API wymaga podpisu IAM. Tożsamość klienta musi mieć `execute-api:Invoke`
dla tras API. Użyj profilu AWS przez zmienną sesji i adresu z wyjścia ApiUrl.

```powershell
$env:AWS_PROFILE = "lab"
python -m pip install boto3
python probe.py --url URL_API --region us-east-1 --draft
```

Opcja `--draft` jest przeznaczona dla Stage=4. Dla Stage=5–8 pomiń ją.
Przed analizą w AWS pobierz własną próbkę z Lab 3.

```powershell
python analyze.py --api-url URL_API --region us-east-1 --bucket BUCKET --key kamila/input/orders.csv --out ../lab6/analysis-aws.json
```

Skrypt zapisuje mapowanie caseId, group i requestId. W logach Lambda wyszukaj
requestId ze scenariusza retry. Do dowodów dołącz tylko potrzebne dane.

## GitHub Actions i obrazy

Po wdrożeniu stosu skonfiguruj w AWS dostawcę OIDC
`https://token.actions.githubusercontent.com` z odbiorcą `sts.amazonaws.com`,
jeśli jeszcze go nie ma. Szablon `oidc-role.yaml` tworzy osobną rolę
wdrożeniową. Przekaż ARN dostawcy, ARN funkcji API i ARN repozytorium ECR
ze stosu aplikacji. Zaufanie ogranicza się do repozytorium i gałęzi main.
W ustawieniach GitHub Actions dodaj zmienne `AWS_ROLE_ARN`, `AWS_REGION`,
`API_FUNCTION_NAME`, `ECR_REPOSITORY_URI` z odpowiednich wyjść stosów.
Ustaw także `DEPLOY_ENABLED=true`, gdy wdrożenie jest uzgodnione.
Workflow wdraża po udanych testach na main, gdy ustawiono te zmienne.
Próba PR uruchamia testy bez dostępu do AWS.

Zmień `app/version.py` z v1 na v2 w kolejnym commicie. Zapisz odpowiedzi
tego samego ID przed wdrożeniem i po nim oraz tagi SHA obrazów w ECR.
Pamiętaj o synchronizacji kodu po zmianach stosu SAM, które mogą nadpisać
aktualizację wykonaną przez Actions.

Lokalny obraz można zbudować przez
`docker build --build-arg API_VERSION=v1 -t uwb-orders:v1 .`.
Drugi obraz zbuduj z `API_VERSION=v2`. Dla odbioru użyj obrazów powiązanych
z commitami z Lab 7. Udostępnij je lokalnemu klastrowi i wykonaj skrypt
z katalogu `k8s` zgodnie z Lab 8. Docker Desktop musi mieć włączony
Kubernetes i dostęp do obrazów z używanego magazynu.

## Sprzątanie

Po odbiorze zachowaj dowody. Zatrzymaj przyjmowanie zleceń i wyłącz
powiązanie SQS. Usuń własne zasoby zgodnie z ustaleniami kursu.
Przed usunięciem stosu sprawdź obrazy ECR i logi. Nie usuwaj współdzielonych
zasobów. Sprawdź rozliczenia AWS po sprzątaniu.
