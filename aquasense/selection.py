"""Development data only. Each row is scored by a model fitted on other folds."""
from itertools import product

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler, PolynomialFeatures
from sklearn.svm import SVC

SEED = 42
FOLDS = 5
MIN_RECALL = .45
CLIP = 3.0


def transform(x, weights):
    return np.clip(x, -CLIP, CLIP) * weights


def candidates():
    """Return model labels and pipelines. The first five columns follow schema.KEYS."""
    def pipeline(model, weight=1.0):
        weights = [1.] * 5 + [weight] * 4
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                             FunctionTransformer(transform, kw_args={"weights": weights}), model)

    yield "Logistic regression", pipeline(LogisticRegression(max_iter=1000))
    yield "Quartic logistic", pipeline(make_pipeline(
        PolynomialFeatures(4, include_bias=False), StandardScaler(),
        LogisticRegression(C=.1, max_iter=1500)), weight=.2)
    for depth, leaf, balance in [(6, 5, None), (12, 3, "balanced"), (None, 1, "balanced")]:
        yield f"Forest · depth {depth or 'full'}", pipeline(RandomForestClassifier(
            n_estimators=120, max_depth=depth, min_samples_leaf=leaf,
            class_weight=balance, random_state=SEED))
    for depth, rate in [(2, .1), (3, .05), (4, .05)]:
        yield f"Boosting · depth {depth}", pipeline(GradientBoostingClassifier(
            n_estimators=100, max_depth=depth, learning_rate=rate, random_state=SEED))
    for weight, gamma, c in product([1., .4, .2], [.2, .3], [1, 3, 6]):
        yield f"RBF SVM · C {c} · γ {gamma} · w {weight}", pipeline(
            SVC(kernel="rbf", C=c, gamma=gamma), weight)


def sigmoid(margin):
    # Bounded display score only. No probability calibration is implied.
    return 1 / (1 + np.exp(-np.clip(margin, -700, 700)))


def metrics(y, score, threshold):
    pred = score >= threshold
    positive = y == 1
    tp = int((positive & pred).sum())
    fp = int(pred.sum()) - tp
    fn = int(positive.sum()) - tp
    tn = len(y) - tp - fp - fn
    return dict(threshold=threshold, accuracy=(tp + tn) / len(y),
                precision=tp / max(tp + fp, 1), recall=tp / max(tp + fn, 1),
                f1=2 * tp / max(2 * tp + fp + fn, 1), confusion=[[tn, fp], [fn, tp]])


def rank(row):
    return row["accuracy"], row["f1"], row["auc"]


def select(x, y):
    cv = StratifiedKFold(FOLDS, shuffle=True, random_state=SEED)
    models = dict(candidates())
    rows = []
    for name, pipeline in models.items():
        svm = isinstance(pipeline.steps[-1][1], SVC)
        method = "decision_function" if svm else "predict_proba"
        raw = cross_val_predict(pipeline, x, y, cv=cv, method=method)
        scores = sigmoid(raw) if svm else raw[:, 1]
        options = [metrics(y, scores, t / 100) for t in range(20, 71)]
        eligible = [r for r in options if r["recall"] >= MIN_RECALL]
        if not eligible:
            raise ValueError(f"No eligible operating point for {name}")
        best = max(eligible, key=lambda row: (row["accuracy"], row["f1"]))
        rows.append(dict(name=name, auc=float(roc_auc_score(y, scores)), **best))
    rows.sort(key=rank, reverse=True)
    return models[rows[0]["name"]], rows
