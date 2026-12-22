"""Audit SISE-Eaux distribution samples. Report only aggregate metadata."""
from pathlib import Path
from urllib.request import urlretrieve
from zipfile import ZipFile
import hashlib
import csv
import io
from collections import Counter
import re

SOURCE = "https://www.data.gouv.fr/api/1/datasets/r/49a07550-3963-4389-827c-789758720341"


def archive():
    path = Path("data/eaurob-2025.zip")
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        urlretrieve(SOURCE, path)
    with path.open('rb') as stream:
        print("Archive digest", hashlib.file_digest(stream, "sha256").hexdigest())
    return ZipFile(path)


def inspect(z):
    for name in z.namelist()[:30]:
        print(name, z.getinfo(name).file_size)
        if "UDI" not in name.upper() or z.getinfo(name).is_dir():
            continue
        with z.open(name) as f:
            header = f.readline().decode("latin1").strip()
            print(header)
            sep = max([";", ",", "\t","|"], key=header.count)
            columns = [k.strip('"').lower() for k in header.split(sep)]
            rows = csv.reader(io.TextIOWrapper(f, encoding="latin1"), delimiter=sep)
            fields = [i for i, k in enumerate(columns) if re.search("conform|limitequal|referencequal", k)]
            parameters = [i for i, k in enumerate(columns) if re.search("param|unite", k)]
            labels = Counter()
            measures = Counter()
            for i, row in enumerate(rows):
                if i >= 250000 or len(row) != len(columns):
                    break
                if fields:
                    labels[tuple(row[j] for j in fields)] += 1
                if parameters:
                    measures[tuple(row[j] for j in parameters)] += 1
            print("Flags", labels.most_common(12))
            print("Measurements", measures.most_common(18))
            for key, count in measures.items():
                if re.search('hydrog|carbon|duret|titre hydro|conductiv|sulfate|chloramine|trihalo|turbid|solides|sidu sec|chlore combin', str(key), re.I):
                    print(key, count)


if __name__ == "__main__":
    with archive() as z:
        inspect(z)
