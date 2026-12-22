# Lab 7 — Docker i GitHub Actions

[Dockerfile](../project/Dockerfile) uruchamia HTTP na porcie 8080.
`POST /decision` przyjmuje np. `{"sku":"SKU-A","quantity":2}` i zwraca decyzję
oraz wersję. Kontener korzysta z tego samego modułu reguł co worker.

Workflow [orders.yml](../.github/workflows/orders.yml) uruchamia testy dla PR
i main. Ręczne uruchomienie z simulate_failure pokazuje zablokowanie testów.
Po poprawnym push do main skonfigurowany workflow aktualizuje istniejącą
Lambdę i publikuje obraz w ECR z tagiem SHA commita.

Konfiguracja AWS i zmienne repozytorium są opisane w [project/README.md](../project/README.md).
Wersję zmienia plik `project/app/version.py`. Przed zmianą i po niej odczytaj
to samo ID z API i porównaj apiVersion. Zachowaj link do przebiegu Actions,
tagi obu obrazów i odpowiedzi. Publikacja wymaga konfiguracji OIDC.
