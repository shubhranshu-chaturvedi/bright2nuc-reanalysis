# Compares a nucleus-level split with a whole-culture split on the same data
# and the same model. Needs the joined table written by notebooks/01_data_audit.ipynb.
#
# usage: python split_comparison.py path/to/stemcell_project

import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import KFold
from sklearn.metrics import mean_absolute_error, r2_score

folder = sys.argv[1] if len(sys.argv) > 1 else 'stemcell_project'

data = pd.read_csv(folder + '/data/nuclei_table.csv')
features = pd.read_csv(folder + '/features_used.csv').feature.tolist()
X = data[features].values
y = data.TF_class.values
print(len(data), 'nuclei,', data.culture.nunique(), 'cultures')


def new_model(seed=0):
    return RandomForestRegressor(n_estimators=200, max_depth=10, max_features=0.33,
                                 random_state=seed, n_jobs=-1)


def predict_out_of_fold(folds, seed=0):
    pred = np.full(len(data), np.nan)
    for train_idx, test_idx in folds:
        m = new_model(seed).fit(X[train_idx], y[train_idx])
        pred[test_idx] = m.predict(X[test_idx])
    return np.clip(pred, 0, 1)


# split 1: random over nuclei, so nuclei of one culture land on both sides
nucleus_folds = list(KFold(5, shuffle=True, random_state=0).split(X))
by_nucleus = predict_out_of_fold(nucleus_folds)

# split 2: whole cultures kept together
cultures = np.array(sorted(data.culture.unique()))
fold_of_culture = {c: i % 5 for i, c in enumerate(cultures)}
fold = np.array([fold_of_culture[c] for c in data.culture])
culture_folds = [(np.where(fold != k)[0], np.where(fold == k)[0]) for k in range(5)]
by_culture = predict_out_of_fold(culture_folds)

results = {}
for name, pred in [('nucleus split', by_nucleus), ('culture split', by_culture)]:
    results[name] = (mean_absolute_error(y, pred), r2_score(y, pred))
    print(name, 'MAE %.3f  R2 %.3f' % results[name])

out = pd.DataFrame({'y': y, 'day': data.day, 'culture': data.culture,
                    'nucleus_split': by_nucleus, 'culture_split': by_culture})
out.to_csv('split_comparison.csv', index=False)

fig, axes = plt.subplots(1, 2, figsize=(6.6, 3.5), layout='constrained')
for ax, (name, pred) in zip(axes, [('Split by nucleus', by_nucleus),
                                   ('Split by whole culture', by_culture)]):
    ax.plot([0, 1], [0, 1], ls='--', lw=1, color='grey')
    ax.scatter(y, pred, s=2, alpha=0.05, linewidths=0)
    mae, r2 = results['nucleus split' if 'nucleus' in name else 'culture split']
    ax.text(0.97, 0.04, '$R^2$ = %.2f\nMAE = %.3f' % (r2, mae),
            transform=ax.transAxes, va='bottom', ha='right', fontsize=9)
    ax.set_xlabel('measured score')
    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(-0.05, 1.05)
    ax.set_title(name)
axes[0].set_ylabel('predicted score')
axes[1].set_yticklabels([])
fig.savefig('split_comparison.png', dpi=300)
print('wrote split_comparison.csv and split_comparison.png')
