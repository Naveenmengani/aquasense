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
        if hashlib.file_digest(stream, "sha256").hexdigest() != "54f02930ca6801514390ac758c52293084393e24931fe1bddffd05bac54eaeae":
            raise ValueError("Check archive revision")
    return ZipFile(path)


def inspect(z, group):
    counts, readings, signs = Counter(), {}, Counter()
    with z.open(f"{group}_RES_2025.txt") as f:
        rows = csv.reader(io.TextIOWrapper(f, encoding="utf-8-sig"))
        header = next(rows)
        print(group, header)
        indices = [header.index(k) for k in ("cdparametre","cdparametresiseeaux","cdunitereferencesiseeaux","cdunitereference")]
        j, k, l = [header.index(col) for col in ("rqana", "rssigne", "rsana")]
        for i, row in enumerate(rows):
            if i >= 700000:
                break
            key = tuple(row[t] for t in indices)
            counts[key] += 1
            if re.search("^(TH|TAC|SO4|PH|CDT25|TURB|COT|TOC|CL2|RES|CHLORAM|TTHM|TDS|MINER|CARBO|SULF|TRIHA|SEC|DUR|SOLID)",key[1]):
                readings.setdefault(key, (row[j],row[k],row[l]))
                signs[(key[1],row[k])] += 1
    print(group, "fields")
    for key, count in counts.most_common():
        if key in readings:
            print(key, count, readings[key])
    print(group, "signs", signs.most_common(40))
    with z.open(f"{group}_PLV_2025.txt") as f:
        rows = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))
        print(group, rows.fieldnames)
        flags = Counter()
        dates = Counter()
        for row in rows:
            flags[(row["plvconformitebacterio"], row["plvconformitechimique"], row["plvcomplet"])] += 1
            dates[row["dateprel"][:4]] += 1
        print(group, flags.most_common(20),dates.most_common(5))


if __name__ == "__main__":
    with archive() as z:
        for group in ["UDI", "TTP"]:
            inspect(z, group)
