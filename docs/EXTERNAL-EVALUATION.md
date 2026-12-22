# How well does AquaSense transfer to new water samples?

**The model transferred poorly to the French compliance task.** AquaSense v2 agreed with the recorded flags on 55.6% of treatment and transport records and 44.5% of distribution records. Calling every sample compliant would produce higher raw agreement, although it would miss every noncompliant sample.

This is a partial-input stress test. A separate evaluation with all nine measurements and independent potability labels is still needed. The original 64.9% test accuracy measures a different outcome.

[Dashboard](https://naveenmengani.github.io/aquasense/#models) · [Aggregate results](../web/external.json) · [Analysis code](../benchmarks/france.py) · [First run](https://github.com/Naveenmengani/aquasense/actions/runs/51128164965)

## Source and sample selection

The [French Ministry of Health SISE-Eaux archive](https://www.data.gouv.fr/datasets/resultats-du-controle-sanitaire-de-leau-du-robinet?resource_id=49a07550-3963-4389-827c-789758720341) contains official water sampling and laboratory results. This analysis uses the 2025 annual release under [Open Licence 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/). The archive and model checksums are in the aggregate results.

The analysis keeps the two sample groups separate. A sample reference may represent the same installation as other samples. Counts refer to records, not unique water systems or independent populations.

| Filter | Treatment and transport (TTP) | Distribution (UDI) |
| --- | ---: | ---: |
| Sample records in annual archive | 76,911 | 246,894 |
| Dated 2025, complete, unique and definitive flags | 58,427 | 206,942 |
| At least the five required measurements | 42,840 | 308 |
| Of those, all six mapped measurements | 10,204 | 69 |

Within each group, join laboratory results to the sample by `referenceprel`. Require `plvcomplet=O` and C or N in both `plvconformitebacterio` and `plvconformitechimique`. Exclude repeated eligible references. Two C flags mean compliant for this comparison. Either N means noncompliant. Other codes are excluded. Regulatory compliance and the training dataset's Potability label differ. The comparison does not establish safety.

## Measurement mapping

| SISE field | Model input | Handling |
| --- | --- | --- |
| PH | pH | Required |
| TH | Hardness | Required, multiply French degrees by 10 for mg/L as CaCO₃ |
| SO4 | Sulfate | Required, mg/L |
| CDT25 | Conductivity | Required, µS/cm at 25 °C |
| COT | Organic carbon | Required, total organic carbon in mg C/L |
| THM4 | Trihalomethanes | Optional, four-compound sum in µg/L |

See the [Sandre hardness definition](https://id.eaufrance.fr/par/1345). These correspondences are assumptions about the original feature definitions. No conversion was assumed between NFU and NTU turbidity. Free, total and combined chlorine were excluded as substitutes for chloramines. Conductivity was not converted into dissolved solids.

Only uncensored, finite results with the expected parameter and unit codes inside the application bounds are retained. Replicate values within a sample use their median. The scoring pipeline fills dissolved solids, chloramines, turbidity and any absent THM4 with the frozen development medians. This substitution limits interpretation. No model parameters, feature weights or thresholds were tuned on these records.

## What went wrong?

| Group | Both negative | Positive despite noncompliance | Negative despite compliance | Both positive |
| --- | ---: | ---: | ---: | ---: |
| TTP | 2,810 | 914 | 18,113 | 21,003 |
| UDI | 11 | 5 | 166 | 126 |

| Group | Agreement | Always compliant | Balanced agreement |
| --- | ---: | ---: | ---: |
| TTP | 55.6% | 91.3% | 64.6% |
| UDI | 44.5% | 94.8% | 56.0% |

Balanced agreement averages the two class-specific agreement rates. The constant prediction scores 50% on that measure. In TTP the model identified 2,810 of 3,724 noncompliant samples, but also assigned a negative label to 18,113 compliant ones. UDI had only 16 noncompliant samples and very few records met the measurement requirements. Selection bias and repeated sites limit generalization.

In TTP, 42,756 sulfate readings and 42,751 organic carbon readings fell outside the model's three-standard-deviation clipping limits. Beyond those limits, the model cannot distinguish more extreme values in the same direction. The dashboard flags this condition for manual and batch input. These limits describe the training distribution and have no regulatory meaning.

A [Kenyan sensor dataset](https://doi.org/10.17632/575ctg3nnr.2) was screened separately. It assigns labels by source type and shares only three model measurements. It was excluded from scoring.

## Reproduce the analysis

From the repository root, install the README dependencies. Then run the following commands.

```bash
python -m benchmarks.france
python -m pytest -q
node tests/check_scores.cjs
```

The first command downloads the annual archive (about 203 MB), verifies its checksum, reads the two groups without extracting the archive and compares the resulting aggregates with the published report. Only aggregate statistics are published. The [external audit workflow](../.github/workflows/external.yml) can repeat this check independently of the main build.

## Evaluate a fully matched dataset

Use a separate CSV with this header and the same units as [the schema](../aquasense/schema.py).

```csv
sample_id,ph,Hardness,Solids,Chloramines,Sulfate,Conductivity,Organic_carbon,Trihalomethanes,Turbidity,Potability
```

Verify the sampling design, units, independent label protocol and provenance first. Keep the CSV outside the repository. Supply the original release CSV for overlap screening. The score cutoff remains 0.42.

```bash
python -m benchmarks.potability /path/to/samples.csv --source "Collection and label protocol" --original data/water_potability.csv
```

The evaluator requires complete rows, unique sample IDs, both binary labels, and no repeated or overlapping feature vectors after rounding to six decimal places. Those checks cannot rule out transformed duplicates or shared sources. The output includes accuracy, balanced accuracy, class errors, a majority baseline and the model and dataset digests.
