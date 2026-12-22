# Lab 6 — Reguły i analiza

Moduł [rules.py](../project/app/rules.py) sprawdza dostępność SKU-A (5) i
SKU-B (2). Przekroczenie limitu lub nieznany SKU daje REJECTED.
Scenariusz transient_once przerywa pierwszą próbę workera.

Z katalogu `project` uruchom `python analyze.py --out ../lab6/analysis-local.json`.
Skrypt nadaje osobne UUID i łączy wyniki z 12 wierszami CSV. W lokalnej
symulacji grupa standard ma 1/4 odrzuceń (25%), limit 3/4 (75%), retry 0/4 (0%).
W grupie limit O06 przekracza dostępność SKU-A, O07 przekracza dostępność
SKU-B, a O08 ma nieznany kod.

Po wdrożeniu AWS uruchom `analyze.py` z opcjami `--api-url`, `--region`,
`--bucket`, `--key` i `--out` dla własnego pliku z Lab 3. Wymaga to uprawnień
do odczytu S3 i wywołania API. Zachowaj wynik i log kolejnych prób tego samego ID.
