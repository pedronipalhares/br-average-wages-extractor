# Brazil · Average wages

Macro and credit · Python data pipeline for equity research

**Research use** — Compare the series with company reporting periods. Separate changes in prices, activity and financing conditions when building revenue or cost assumptions.

**Sources** — `apisidra.ibge.gov.br`

## Run locally

Use Python 3.11 from the repository root.

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
```

No API key is configured for this source.

```sh
python run.py --check
python run.py
```

The first command prints the download plan without making requests. The second runs `br_average_wages.py`. It checks for populated files and reports how many were written. A first run may need to backfill historical data.

## Output

Tables go to `datasets/` and maps to `assets/`. The list below includes selected columns where available. Some files depend on source coverage.

- `BR_AVERAGE_WAGES.csv` — Date, Year, Month, Quarter_Code, Quarter_Description, Average_Wage_BRL

## Reproducibility

Review the [source code](extractors/br_average_wages.py) for transformations and the [download plan](source.json) for required files. Preserve a dated local copy when comparing vintages. Source revisions can change prior periods. Generated files, caches and credentials are excluded from Git. Check the provider’s terms before redistributing data.

[Explore the research data portfolio](https://github.com/pedronipalhares/equity-research-data)
