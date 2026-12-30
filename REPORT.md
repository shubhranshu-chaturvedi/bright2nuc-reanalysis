# How the train/test split changes a published differentiation-state result

Reproducibility check on the Bright2Nuc dataset (Zenodo 7014598, CC BY 4.0), published with
Atwell S, Waibel DJE, Shetab Boushehri S, Wiedenmann S, Marr C, Meier M, *Cell Reports Methods*
2023, doi:10.1016/j.crmeth.2023.100523.

All numbers below were computed from the public feature tables and image crops. The authors' code
was not inspected.

---

## 1. Data as received

Three CSV files were read out of `TF_prediction.zip` with HTTP range requests, so the 10.6 GB
archive was not downloaded. After joining on filename:

- 30,877 nuclei, 48 cultures, 120 features (63 morphology, 56 bright-field texture, plus
  `boarder_distance`)
- no missing values, no duplicate rows, 5 exactly duplicated morphology columns
- the label spans 0 to 1

| group | cultures | nuclei | mean label |
|---|---|---|---|
| Day00 | 4 | 1,204 | 0.062 |
| Day01 | 6 | 1,999 | 0.076 |
| Day02 | 6 | 4,336 | 0.828 |
| Day03 | 4 | 2,194 | 0.867 |
| Day04 | 5 | 3,601 | 0.952 |
| EndPoint | 23 | 17,543 | 0.526 |

Baselines any model must be judged against: the culture mean alone explains R² = 0.880 of the
label, and the day-group mean explains R² = 0.968 within the Day files.

The paper analyses 26,213 nuclei from 49 cultures at four time points (0, 24, 48, 72 h). This table
holds 30,877 from 48 cultures under five day labels plus EndPoint. The word EndPoint does not appear
in the paper. The day labels therefore cannot be mapped onto the published time points, and 57% of
the nuclei here belong to cultures the paper does not describe.

## 2. The label reconstructs from the raw images

The published label is DL = 1 / (1 + 2·OCT4 / (FOXA2 + SOX17)). For 200 randomly chosen nuclei the
per-channel means were taken from the stain crops (`SingleNucleiTF`, 16×64×64×3) and the formula
recomputed under each channel assignment:

| assumed OCT4 channel | r with the table's label | mean absolute difference |
|---|---|---|
| 0 | 0.952 | 0.093 |
| 1 | −0.829 | 0.456 |
| 2 | −0.846 | 0.483 |

Channel 0 is OCT4. This confirms the label column is the published formula and that the
bright-field and stain crops are paired to the same nucleus. The match is not exact because the
paper normalises each stain to its 1st and 99th percentiles and measures inside the segmented
nucleus; a plain mean over the bounding box was used here.

## 3. The split

The paper's Results section says training and test sets were split at the level of whole cell
cultures. The Methods section says the data were split into five random folds at an 80/20 ratio,
with 20% of the nuclei held out each time so that every nucleus is tested once. These are different
procedures.

Same recipe throughout: random forest, 200 trees, depth 10, one third of features per split, on all
48 cultures, five-fold round robin.

| split | MAE | R² |
|---|---|---|
| random over nuclei | 0.195 | 0.459 |
| whole cultures kept together | 0.240 | 0.224 |
| published | 0.19 | 0.48 |

Repeated with three fold assignments at 100 trees:

| split | R² mean | R² range | MAE mean | MAE range |
|---|---|---|---|---|
| nucleus | 0.459 | 0.459 – 0.459 | 0.195 | 0.195 – 0.195 |
| culture | 0.224 | 0.198 – 0.257 | 0.240 | 0.234 – 0.245 |

The published figure reproduces under the nucleus split and roughly halves under the culture split.
The reported performance is consistent with the procedure described in the Methods.

**Independent check.** The AI4S Open Innovation entry `SabOuch/bright2nuc-label-free` reports
nucleus-level R² = 0.249, MAE = 0.234 for a random forest on the same handcrafted features under a
five-fold culture-wise protocol. That falls inside the range above, from separate code.

## 4. Why the dataset makes this easy to get wrong

Composition by score band:

| group | stem (<0.3) | middle | endoderm (>0.7) |
|---|---|---|---|
| Day00 | 99.3% | 0.6% | 0.2% |
| Day01 | 98.5% | 1.4% | 0.2% |
| Day02 | 0.0% | 2.5% | 97.4% |
| Day03 | 0.3% | 1.8% | 97.9% |
| Day04 | 0.1% | 0.6% | 99.3% |
| EndPoint | 30.8% | 25.9% | 43.3% |

Spread between cultures within a group, as the SD of culture means: 0.007 to 0.021 for Day00 to
Day04, and 0.312 for EndPoint.

The Day cultures are near-identical replicates. Splitting by nucleus leaves a held-out nucleus with
siblings from its own dish in the training set, and those siblings effectively carry the label.
EndPoint is the only group with real between-culture variation.

## 5. Uncertainty

Cultures were split once into 28 training, 10 calibration and 10 test, stratified by day group, and
the split was saved. Model choices were made by GroupKFold cross-validation inside the training
cultures only. Split conformal prediction with a 90% target; the calibration cultures set the
interval width.

| | single calibration | calibrated per regime |
|---|---|---|
| coverage | 0.870 | 0.868 |
| mean interval width | 0.744 | 0.518 |
| MAE | 0.270 | 0.191 |

Per group, with separate calibration for the Day cultures and the EndPoint cultures:

| group | coverage | width | MAE | single calibration: coverage / MAE |
|---|---|---|---|---|
| Day00 | 0.947 | 0.121 | 0.040 | 0.428 / 0.733 |
| Day01 | 0.911 | 0.121 | 0.033 | 0.631 / 0.544 |
| Day02 | 0.817 | 0.121 | 0.041 | 0.998 / 0.121 |
| Day03 | 0.837 | 0.121 | 0.044 | 0.992 / 0.084 |
| Day04 | 0.967 | 0.121 | 0.038 | 0.992 / 0.199 |
| EndPoint | 0.850 | 0.775 | 0.289 | 0.870 / 0.265 |

Overall coverage is the same either way, which is what conformal prediction guarantees. What
changes is that coverage stops swinging between 43% and 100% across groups. Conditioning on the
regime is necessary here because the two kinds of culture are not exchangeable. Per-culture coverage
inside EndPoint still ranges from 0.572 to 0.927, with only 10 calibration cultures.

## 6. Model variants, and what did not hold

Cross-validated inside the 28 training cultures:

| model | MAE | R² |
|---|---|---|
| day mean for Day groups, group-weighted forest for EndPoint | 0.156 | 0.499 |
| day-group mean (baseline) | 0.198 | 0.285 |
| forest with day one-hot | 0.203 | 0.270 |
| forest with group weights | 0.245 | 0.106 |
| plain forest | 0.252 | 0.084 |

The plain forest is worse than the day-group average. The regime-split model is better in
cross-validation, but two caveats remove most of the claim:

- In five of six groups it is the day-group average and performs no image prediction at all.
- Its EndPoint advantage did not replicate on the held-out cultures: 0.289 against 0.265 for the
  plain forest, with five test cultures whose individual errors range from 0.159 to 0.508.

So this is reported as a negative result. Handcrafted features plus a random forest do not beat
knowing the elapsed time.

## 7. What this does not show

- **Not that bright-field lacks the signal.** Everything here uses the 120 published features. The
  AI4S entry reaches R² ≈ 0.69 culture-wise with a multitask ConvNeXt trained on the raw crops and
  supervised on the three stains separately. The features are the bottleneck.
- **No novelty in method.** Group-aware splitting is standard, and conformal prediction is
  off-the-shelf.
- **Nothing about cell-type composition.** One lineage only. The score also cannot distinguish
  differentiation from loss of pluripotency: as OCT4 goes to zero the formula goes to 1 whatever the
  endoderm markers do.
- **The test set was scored twice**, so the second figure is not a clean single-use estimate.
- Conformal coverage assumes exchangeability. Nuclei within a culture are related and there are 10
  calibration cultures, so per-culture coverage varies much more than the overall number suggests.
- The medium changes daily during the protocol, and nothing about it is recorded in the feature
  table beyond the day in the filename.

## 8. Reproducing

`notebooks/01_data_audit.ipynb`, then `02_train_state_model.ipynb`, then
`03_uncertainty.ipynb`, then `scripts/split_comparison.py`. Seeds are fixed and the culture split is
written once and reused.
