# bright2nuc-reanalysis

Does the way data is split into training and test change a published result?

This is a check of one published model, using only the authors' own public data. It is not a new
method, and it does not try to beat anyone's score.

**Data:** Bright2Nuc, Zenodo record [7014598](https://doi.org/10.5281/zenodo.7014598), CC BY 4.0.
**Paper:** Atwell S, Waibel DJE, Shetab Boushehri S, Wiedenmann S, Marr C, Meier M.
Label-free imaging of 3D pluripotent stem cell differentiation dynamics on chip.
*Cell Reports Methods* 2023. doi:[10.1016/j.crmeth.2023.100523](https://doi.org/10.1016/j.crmeth.2023.100523)

---

## Words used here

- **Nucleus:** the centre of one cell. The data has one row per nucleus.
- **Culture:** one dish of cells. Many nuclei come from the same dish.
- **Differentiation score:** a number from 0 to 1. Low means a stem cell, high means it has turned
  into endoderm (a later cell type). The model tries to predict it.
- **Random forest:** a standard model that makes many small decision trees and averages them.
- **MAE:** the average size of the model's mistake. Lower is better.
- **R²:** how much of the variation in the score the model explains. 1 is perfect, 0 is no better
  than guessing the average. Higher is better.

---

## The main finding

The paper trains a random forest on 120 numbers per nucleus (its shape and the texture in the
bright-field image) to predict the differentiation score. It reports R² = 0.48 and MAE = 0.19.

The paper describes the train/test split in two different ways. The Results section says the split
was done by whole cultures. The Methods section says the data was split at random, 80% for training
and 20% for testing, with 20% of the *nuclei* held out each time. These are not the same thing. In
the second one, nuclei from the same dish can end up on both sides.

I ran the same model on the same 30,877 nuclei with both splits:

| split | MAE | R² |
|---|---|---|
| random over nuclei | 0.195 | 0.459 |
| whole cultures kept together | 0.240 | 0.224 |
| published | 0.19 | 0.48 |

![split comparison](figures/split_comparison.png)

*Five folds over all 48 cultures, 200 trees, depth 10. Every nucleus is predicted once while it is
held out.*

The published number comes back when nuclei are split at random. When whole cultures are kept
together, R² falls to about half. So on this data, the reported score fits the split in the Methods
section, where nuclei from one dish are on both sides.

This is something I saw in the public data. I did not look at the authors' own code, and the
mismatch between the two sections may just be a wording slip in the paper rather than a mistake in
the analysis.

### Does it change from run to run?

The random-nucleus split gives the same result every time to three decimals. The whole-culture
split moves a little depending on which cultures end up together, which is expected with only 48
cultures. Three repeats, 100 trees:

| split | R² mean | R² range | MAE mean | MAE range |
|---|---|---|---|---|
| nucleus | 0.459 | 0.459 – 0.459 | 0.195 | 0.195 – 0.195 |
| culture | 0.224 | 0.198 – 0.257 | 0.240 | 0.234 – 0.245 |

Another group's entry,
[SabOuch/bright2nuc-label-free](https://github.com/SabOuch/bright2nuc-label-free), reports R² = 0.249
for a random forest on the same features when whole cultures are kept apart. That is inside the
range above.

---

## Why this data makes the mistake easy

The 48 cultures are not alike. This table shows how the nuclei in each group are spread over the
score:

| group | cultures | nuclei | stem (<0.3) | middle | endoderm (>0.7) |
|---|---|---|---|---|---|
| Day00 | 4 | 1,204 | 99.3% | 0.6% | 0.2% |
| Day01 | 6 | 1,999 | 98.5% | 1.4% | 0.2% |
| Day02 | 6 | 4,336 | 0.0% | 2.5% | 97.4% |
| Day03 | 4 | 2,194 | 0.3% | 1.8% | 97.9% |
| Day04 | 5 | 3,601 | 0.1% | 0.6% | 99.3% |
| EndPoint | 23 | 17,543 | 30.8% | 25.9% | 43.3% |

Within the Day groups, the dishes look almost identical. The spread between dishes in a group is
only 0.007 to 0.021. For EndPoint it is 0.312.

So a nucleus taken out of a Day dish nearly always has neighbours from the same dish left in the
training data, and they carry the answer. Knowing only the day group already explains R² = 0.968 of
the score inside the Day files. Knowing only the culture explains R² = 0.880 across all files. A
model should be compared against those two numbers, not against zero.

---

## Checking the label

The score in the table was worked out from stains. The archive holds a stain image for each nucleus
(`SingleNucleiTF`, 16×64×64×3) and a bright-field image (`SingleNucleiBF`, 16×64×64). The paper
defines the score as:

```
DL = 1 / (1 + 2 * OCT4 / (FOXA2 + SOX17))
```

I took 200 random nuclei, took the average of each stain channel, and recomputed the score, trying
each of the three channels as OCT4:

| channel taken as OCT4 | r with the table's label | mean absolute difference |
|---|---|---|
| 0 | **0.952** | 0.093 |
| 1 | −0.829 | 0.456 |
| 2 | −0.846 | 0.483 |

Only one choice fits, so channel 0 is OCT4. This shows that the label column is the published
formula, and that the bright-field and stain images belong to the same nucleus. It is not an exact
match. The paper rescales each stain and measures inside the outline of the nucleus, while I took a
plain average over the whole square crop.

![example nuclei](figures/example_nuclei.png)

*Ten nuclei, bright-field on top and stain below. The cell state is clear in the stain and almost
invisible in bright-field.*

---

## How sure is the model?

I also gave each prediction a range using split conformal prediction. It is a standard way to say
"the true value is inside this range about 90% of the time". I used 28 cultures for training, 10
for calibration and 10 for testing. The split is saved once, so the same cultures are held out every
time.

Calibrating the early days and the EndPoint cultures separately matters, because they behave very
differently. With one shared calibration, the coverage in some groups drops as low as 43% and in
others reaches 100%.

| | one calibration | separate for each regime |
|---|---|---|
| coverage | 0.870 | 0.868 |
| mean width of the range | 0.744 | 0.518 |
| coverage across groups | 0.43 – 1.00 | 0.82 – 0.97 |

![model check](figures/model_check.png)

*Predictions and 90% ranges on the 10 test cultures.*

---

## What this does not show

- **Nothing about whether bright-field images carry the signal.** I only used the 120 numbers
  published with the data. The entry linked above reaches R² of about 0.69 with whole cultures kept
  apart, using a neural network on the raw images. So the 120 numbers are the limit, not the
  imaging.
- **No claim that this is new.** Keeping groups together when splitting is standard practice, and
  conformal prediction is an existing method.
- **Nothing about cell types.** The data covers one path, from stem cell to endoderm. The score also
  cannot tell "became endoderm" from "lost OCT4 and became something else". If OCT4 goes to zero,
  the formula goes to 1 whatever the other stains say.
- **The test set was used twice,** once with a plain forest and once with a model split by regime.
  The second number is therefore not a clean single-use estimate.
- **The EndPoint cultures are unclear.** The 23 EndPoint cultures have no day label in the table,
  and the word does not appear in the paper. The paper reports results at 0, 24, 48 and 72 hours
  after differentiation starts, and 26,213 nuclei in its prediction analysis, against 30,877 nuclei
  over 48 cultures here. From the public files alone, the day labels cannot be matched to the
  published time points, and the paper does not explain what the EndPoint cultures are.

---

## Files

```
notebooks/01_data_audit.ipynb        read the tables from Zenodo, join them, summarise
notebooks/02_train_state_model.ipynb split the cultures (saved once), train on training cultures only
notebooks/03_uncertainty.ipynb       prediction ranges on the held-out test cultures
scripts/split_comparison.py          the nucleus vs culture comparison above
figures/                             pictures used in this README
REPORT.md                            longer write-up with the full result tables
```

### Running it

```
pip install -r requirements.txt
jupyter notebook notebooks/01_data_audit.ipynb
```

Notebook 01 reads three CSV files out of `TF_prediction.zip` by asking for only the parts it needs,
so the 10.6 GB archive is not downloaded. It writes a joined table into `stemcell_project/`. Run
notebooks 02 and 03 next, then:

```
python scripts/split_comparison.py stemcell_project
```

The culture split is written once to `split.csv` and reused. Seeds are fixed, so the results repeat.

The data is not included here. Get it from the Zenodo record above (CC BY 4.0).

## Licence

Code is MIT, see LICENSE. The dataset belongs to its authors and is CC BY 4.0.
