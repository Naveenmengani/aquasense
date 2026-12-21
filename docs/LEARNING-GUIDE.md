# AquaSense learning guide

## 1. Follow one prediction

1. Open the dashboard and select Prediction lab.
2. The form is generated from the feature definitions in `aquasense/schema.py`, exported to `web/model.json`.
3. The browser converts the input strings into numbers in the submit handler in `web/app.js`.
4. The portable model follows each tree's feature thresholds and averages the leaf scores.
5. The result appears with the score and a class at the 0.5 threshold. A browser record is saved in local storage.
6. In the full-stack version, `POST /api/predict` validates the values again, runs the same model and saves a record in SQLite. Open `/docs` to try the API.

## 2. Understand the files

| File | Responsibility |
| --- | --- |
| aquasense/schema.py | Feature names, display units and input validation |
| aquasense/train.py | Download, split, preprocess, train, compare and export |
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

- `read_csv` reads the labelled dataset. The column check catches incompatible files.
- The first stratified split holds back 20% for final testing. The second takes 25% of the remaining data for validation.
- Each pipeline fits its imputer on training data only. Logistic regression also scales features.
- Each candidate is fitted on the training subset. Validation F1 selects the candidate.
- The winner is refitted on training plus validation. Accuracy, F1, ROC AUC and the confusion matrix are calculated on the held-out test subset.
- `pack_tree` exports child indices, split features, thresholds and leaf probabilities. The browser can traverse these arrays.
- The JSON includes metadata and 40 held-out examples. The raw dataset is downloaded separately.

Try changing a tree depth in a local branch. Compare validation scores before inspecting the test set. Avoid tuning against the test set.

## 5. Read inference and the browser

Open [inference.py](../aquasense/inference.py) beside [app.js](../web/app.js).

- The Python function validates inputs and orders values using KEYS.
- For a tree, start at node zero. Compare the feature to the threshold and follow the left or right index until the node has no children.
- Average the scores from all trees. Logistic regression instead applies a sigmoid to the scaled linear score.
- The JavaScript `predict` function repeats the same calculation for the static site.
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
3. Add a fourth candidate to the training script. Compare validation F1 using the same split.
4. Explain false positives and false negatives from the confusion matrix.
5. Commit each change with a description of what you tested.

## Interview questions

- Why does preprocessing belong inside the training pipeline?
- Why can accuracy mislead on an imbalanced dataset?
- How does a random forest combine its trees?
- Why is a model score insufficient to certify drinking-water safety?
- What changes would you make to store private user data securely?
