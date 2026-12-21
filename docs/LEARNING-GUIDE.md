# AquaSense learning guide

## 1. Follow one prediction

1. Open the dashboard and select Prediction lab.
2. The form is generated from the feature definitions in `aquasense/schema.py`, exported to `web/model.json`.
3. The browser converts the input strings into numbers in the submit handler in `web/app.js`.
4. The portable model compares the standardized sample with support vectors and combines their signed contributions.
5. The result appears with the score and a class at the 0.42 threshold. A browser record is saved in local storage.
6. In the full-stack version, `POST /api/predict` validates the values again, runs the same model and saves a record in SQLite. Open `/docs` to try the API.

## 2. Understand the files

| File | Responsibility |
| --- | --- |
| aquasense/schema.py | Feature names, display units and input validation |
| aquasense/train.py | Download, split, preprocess, train, compare and export |
| aquasense/selection.py | Cross-validation, model selection and threshold search |
| web/score.js | JavaScript implementation of the RBF model |
| aquasense/inference.py | Portable inference without loading a pickle |
| aquasense/store.py | Parameterized SQL for saved API runs |
| aquasense/api.py | HTTP routes, error responses and static assets |
| web/index.html | Page shell, navigation and information dialog |
| web/style.css | Layout, colour, responsive breakpoints |
| web/app.js | Navigation, charts, form handling and CSV processing |
| web/model.json | Exported model, evaluation metrics and example observations |
| tests/test_workspace.py | Validation, metrics, API and persistence tests |
| .github/workflows/check.yml | Test, build and publish the static dashboard |

## 3. Read the schema line by line

Open [schema.py](../aquasense/schema.py).

- The dataclass groups a key, label, unit and input bounds into one immutable definition.
- FEATURES lists the nine measurements in the same order used during training and inference.
- KEYS extracts the exact dataset column names.
- validate_sample checks the shape, converts each value to a float and rejects non-finite or out-of-range values.
- Bounds are interface validation limits. They do not represent drinking-water standards.

Change the default for one input, retrain and inspect the exported JSON. Run the tests and explain why feature order matters.

## 4. Read training in execution order

Open [train.py](../aquasense/train.py).

1. `load_data` checks the SHA-256 digest of the downloaded CSV and reads the ordered feature columns. Row order matters because we split by index.
2. `train_test_split` reserves 656 rows with the same labels and ordering used in v1. Only the remaining 2,620 rows enter [selection.py](../aquasense/selection.py).
3. `candidates` builds a pipeline for each configuration. The median fills missing measurements. StandardScaler centers and scales each column. Clipping limits the effect of extreme values without dropping observations.
4. `StratifiedKFold` keeps class proportions similar in five folds. Each iteration fits on 2,096 rows and predicts the other 524. `cross_val_predict` puts each prediction back in its original position.
5. `metrics` counts correct and incorrect predictions for each cutoff. A lower cutoff usually finds more positive examples while producing more false positives.
6. `select` requires 45% positive recall on pooled validation predictions, then ranks candidates by accuracy, F1 and ROC AUC. The recall requirement is a development choice and gives no guarantee on new data.
7. `train` refits the winner on the full development set. `export_model` saves scaling parameters, support vectors, coefficients, the intercept and cutoff. Only an RBF SVM has a portable exporter. If a different family wins in future, add its scorer before releasing it.
8. Predictions from the saved representation must agree with the fitted model on all test rows. The earlier Random Forest is refitted with its original settings to compare both releases on the same examples.

### Read the confusion matrix

The upper row contains 321 correct negatives and 79 false positives. The lower row contains 151 missed positives and 105 correct positives.

- Accuracy = (321 + 105) / 656 = 64.9%.
- Recall = 105 / (105 + 151) = 41.0%. This asks how many actual positives were found.
- Precision = 105 / (105 + 79) = 57.1%. This asks how many predicted positives were correct.
- F1 = 210 / (210 + 79 + 151) = 0.477.

Compared with v1, there are 74 more correct positives and 69 fewer correct negatives. Explain this trade-off before making any claim about improvement.

## 5. Read inference and the browser

Open [inference.py](../aquasense/inference.py) beside [score.js](../web/score.js) and [app.js](../web/app.js).

- The Python function validates inputs and orders values using KEYS.
- Subtract the training mean, divide by the training standard deviation and clip each result to the range −3 to 3. The last four columns have less influence because validation selected a multiplier of 0.2.
- For each support vector, sum the squared differences from the input. Multiply that distance by −0.2 and exponentiate. A closer sample contributes a larger similarity.
- Multiply each similarity by its signed coefficient, sum and add the intercept. This is the decision margin.
- The sigmoid maps that margin to a bounded score. The name `probability` remains in the API for compatibility. Treat the value as an uncalibrated score.
- `scoreSample` runs these calculations for single predictions and CSV rows. Run `node tests/check_scores.cjs` to compare the browser calculation against the Python export.
- `parseCSV` checks column names, row counts and numeric bounds. Batch export uses a temporary browser object URL.
- `render` builds the current view. Hash changes provide navigation without a server router.

## 6. Read the API and SQL

Open [api.py](../aquasense/api.py) and [store.py](../aquasense/store.py).

- FastAPI binds JSON to a dictionary. Validation errors become HTTP 422 responses.
- `save` creates an ID and UTC timestamp, then inserts a row with SQL parameters.
- `history` reads up to 200 rows ordered by creation time.
- The SQLite file belongs to the local server. The static demo keeps its history in the visitor's browser.
- The server has no authentication. Keep it on localhost until access controls and deployment protections are implemented.

## 7. Practice independently

1. Add a test for an empty input and one for a boundary value.
2. Add a filter to the dataset explorer and test both classes.
3. Compare the best class-weighted forest with the selected SVM in the validation table. Keep the test data out of tuning.
4. Explain false positives and false negatives from the confusion matrix.
5. Commit each change with a description of what you tested.

## Interview questions

- Why does preprocessing belong inside the training pipeline?
- Why can accuracy mislead on an imbalanced dataset?
- How does the kernel convert distance into similarity?
- Why is a model score insufficient to certify drinking-water safety?
- What changes would you make to store private user data securely?
