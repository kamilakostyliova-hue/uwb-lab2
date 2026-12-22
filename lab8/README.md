# Lab 8 — Kubernetes i odbiór

Manifest [deployment.yaml](../project/k8s/deployment.yaml) definiuje Deployment
i Service. Skrypt [rollback.ps1](../project/k8s/rollback.ps1) wykonuje rollout,
wywołuje HTTP w podzie, zmienia obraz i przywraca poprzednią rewizję.
Oczekiwana sekwencja wersji to v1 → v2 → v1 z tą samą decyzją.

Przy działającym lokalnym klastrze przygotuj dwa obrazy z Lab 7 i udostępnij
je klastrowi. W katalogu `project` uruchom
`./k8s/rollback.ps1 -Context docker-desktop -ImageV1 OBRAZ1 -ImageV2 OBRAZ2`.
Podaj rzeczywiste tagi lub digesty. Sprawdź kontekst i dostępność obrazów
przed uruchomieniem. Zapisz odpowiedzi oraz historię rewizji.

W AWS wykonaj próbę `probe.py`, sprawdź ID w logach workera i wersję API.
Do odbioru dołącz commit, przebieg Actions i dowody z Lab 6.
Po odbiorze usuń własne zasoby zgodnie z ustaleniami z prowadzącym.
