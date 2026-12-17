"""Data analysis (workflow §11 "Data analysis", MS §5.12). Every number is computed here with pandas and SciPy,
never by a model; each result carries the Python that reproduces it.

Fixed analyses instead of model-written code (owner decision in the thread): profile and validation, descriptive
statistics, correlations with p-values, outliers (IQR), trend over a date column, and Welch's t-test or a chi-square
test between chosen columns. Assumption checks are reported next to each test.
"""
import csv
import json
import math
import re as _re
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

MAX_ROWS = 1_000_000
MAX_COLUMNS = 200
PREVIEW_ROWS = 20


class DataError(Exception):
    """A user-facing reason the dataset can't be read or analysed."""


def detect_kind(filename: str) -> str | None:
    ext = filename.lower().rsplit(".", 1)[-1]
    return {"csv": "csv", "tsv": "csv", "xlsx": "xlsx", "json": "json"}.get(ext)


def load(path: str | Path, kind: str) -> pd.DataFrame:
    path = Path(path)
    try:
        if kind == "csv":
            df = pd.read_csv(path, sep=None, engine="python", nrows=MAX_ROWS + 1)  # sniffs , ; tab
        elif kind == "xlsx":
            df = pd.read_excel(path, nrows=MAX_ROWS + 1)  # first sheet
        else:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):  # {"rows": [...]} or a single record
                data = next((v for v in data.values() if isinstance(v, list)), [data])
            df = pd.json_normalize(data)
    except (ValueError, UnicodeDecodeError, csv.Error, pd.errors.ParserError) as e:
        raise DataError(f"Could not read the file as {kind.upper()}: {str(e)[:200]}") from e
    if df.empty or not len(df.columns):
        raise DataError("The file has no rows or no columns.")
    if len(df) > MAX_ROWS:
        raise DataError(f"More than {MAX_ROWS:,} rows. Sample the data first.")
    if len(df.columns) > MAX_COLUMNS:
        raise DataError(f"More than {MAX_COLUMNS} columns.")
    df.columns = [str(c).strip() or f"column_{i + 1}" for i, c in enumerate(df.columns)]
    return _coerce(df)


def _coerce(df: pd.DataFrame) -> pd.DataFrame:
    """Turn text columns that are really numbers or dates into those types (only when nearly every value parses)."""
    for c in df.columns:
        s = df[c]
        if s.dtype != object and not pd.api.types.is_string_dtype(s):
            continue
        filled = s.dropna().astype(str).str.strip()
        if filled.empty:
            continue
        num = pd.to_numeric(filled.str.replace(",", "", regex=False), errors="coerce")
        if num.notna().mean() >= 0.95:
            df[c] = pd.to_numeric(s.astype(str).str.replace(",", "", regex=False).str.strip(), errors="coerce")
            continue
        if filled.str.contains(r"\d{4}|\d{1,2}[/-]\d{1,2}", regex=True).mean() >= 0.95:
            dates = pd.to_datetime(filled, errors="coerce", format="mixed")
            if dates.notna().mean() >= 0.95:
                df[c] = pd.to_datetime(s, errors="coerce", format="mixed")
    return df


def _kind(s: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(s):
        return "categorical"
    if pd.api.types.is_numeric_dtype(s):
        return "numeric"
    if pd.api.types.is_datetime64_any_dtype(s):
        return "datetime"
    return "categorical" if s.nunique(dropna=True) <= max(20, len(s) // 20) else "text"


def _num(x):
    """JSON-safe number: NaN and infinities become None, numpy scalars become Python ones."""
    if x is None:
        return None
    if isinstance(x, (np.integer, int)):
        return int(x)
    try:
        f = float(x)
    except (TypeError, ValueError):
        return str(x)
    return None if math.isnan(f) or math.isinf(f) else round(f, 6)


def _cell(x):
    if pd.isna(x):
        return None
    if isinstance(x, pd.Timestamp):
        return x.date().isoformat() if x == x.normalize() else x.isoformat()
    return _num(x) if isinstance(x, (int, float, np.number)) else str(x)


def profile(df: pd.DataFrame) -> dict:
    """Schema and data-quality check: types, missing values, duplicates, and columns worth a second look."""
    cols, check = [], []
    for c in df.columns:
        s = df[c]
        kind = _kind(s)
        cols.append({"name": c, "dtype": str(s.dtype), "kind": kind, "missing": int(s.isna().sum()),
                     "unique": int(s.nunique(dropna=True)), "sample": [_cell(v) for v in s.dropna().head(3)]})
        if kind == "numeric" and pd.api.types.is_integer_dtype(s) and 1 < s.nunique() <= 10:
            check.append({"column": c, "issue": f"Whole numbers with only {s.nunique()} distinct values: is this a "
                                                "category code (e.g. 1 = yes) rather than a quantity?"})
        if kind == "text" and s.astype(str).str.match(r"^\s*-?[\d.,]+\s*$").mean() > 0.5:
            check.append({"column": c, "issue": "Mostly numbers mixed with text, so it was kept as text. Clean the "
                                                "non-numeric values to analyse it as numbers."})
        if s.isna().mean() > 0.3:
            check.append({"column": c, "issue": f"{s.isna().mean():.0%} of values are missing; results on it "
                                                "describe only the rows that have a value."})
    return {"rows": len(df), "columns": cols, "duplicate_rows": int(df.duplicated().sum()), "check": check,
            "preview": [{c: _cell(v) for c, v in row.items()} for row in df.head(PREVIEW_ROWS).to_dict("records")]}


def _numeric(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if _kind(df[c]) == "numeric"]


def describe(df: pd.DataFrame) -> dict:
    out = []
    for c in _numeric(df):
        s = df[c].dropna()
        d = s.describe()
        out.append({"column": c, "count": int(d["count"]), "missing": int(df[c].isna().sum()), "mean": _num(d["mean"]),
                    "std": _num(d.get("std")), "min": _num(d["min"]), "q1": _num(d["25%"]), "median": _num(d["50%"]),
                    "q3": _num(d["75%"]), "max": _num(d["max"])})
    cats = [{"column": c, "top": [{"value": _cell(k), "count": int(v)} for k, v in df[c].value_counts().head(8).items()]}
            for c in df.columns if _kind(df[c]) == "categorical"]
    return {"numeric": out, "categorical": cats,
            "code": "import pandas as pd\ndf = pd.read_csv(PATH)\ndf.describe()\n"
                    "for c in df.select_dtypes('object'):\n    print(df[c].value_counts().head(8))"}


def correlations(df: pd.DataFrame) -> dict:
    cols = _numeric(df)[:20]
    pairs = []
    for i, a in enumerate(cols):
        for b in cols[i + 1:]:
            both = df[[a, b]].dropna()
            if len(both) < 3 or both[a].nunique() < 2 or both[b].nunique() < 2:
                continue
            r, p = stats.pearsonr(both[a], both[b])
            pairs.append({"a": a, "b": b, "r": _num(r), "p": _num(p), "n": len(both)})
    pairs.sort(key=lambda x: -abs(x["r"] or 0))
    return {"columns": cols, "pairs": pairs,
            "note": "Pearson correlation on rows where both values are present. Correlation is not causation, and r "
                    "only measures straight-line relationships.",
            "code": "from scipy import stats\nboth = df[[A, B]].dropna()\nr, p = stats.pearsonr(both[A], both[B])"}


def outliers(df: pd.DataFrame) -> dict:
    out = []
    for c in _numeric(df):
        s = df[c].dropna()
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
        mask = (df[c] < lo) | (df[c] > hi)
        out.append({"column": c, "low": _num(lo), "high": _num(hi), "count": int(mask.sum()),
                    "rows": [int(i) for i in df.index[mask][:10]]})
    return {"columns": out, "code": "q1, q3 = df[C].quantile([.25, .75])\niqr = q3 - q1\n"
                                    "df[(df[C] < q1 - 1.5 * iqr) | (df[C] > q3 + 1.5 * iqr)]"}


def trend(df: pd.DataFrame, date: str, value: str) -> dict:
    _need(df, date, "datetime")
    _need(df, value, "numeric")
    d = df[[date, value]].dropna().sort_values(date)
    if len(d) < 3:
        raise DataError("Fewer than 3 rows have both a date and a value.")
    span = (d[date].max() - d[date].min()).days
    freq, label = ("YS", "year") if span > 3 * 365 else ("MS", "month") if span > 90 else ("D", "day")
    series = d.set_index(date)[value].resample(freq).mean().dropna()
    x = (d[date] - d[date].min()).dt.total_seconds() / 86400
    fit = stats.linregress(x, d[value])
    return {"date": date, "value": value, "period": label,
            "points": [{"t": t.isoformat()[:10], "mean": _num(v)} for t, v in series.items()],
            "slope_per_year": _num(fit.slope * 365.25), "r2": _num(fit.rvalue ** 2), "p": _num(fit.pvalue), "n": len(d),
            "code": f"d = df[[{date!r}, {value!r}]].dropna().sort_values({date!r})\n"
                    f"d.set_index({date!r})[{value!r}].resample({freq!r}).mean()\n"
                    f"x = (d[{date!r}] - d[{date!r}].min()).dt.days\nstats.linregress(x, d[{value!r}])"}


def test(df: pd.DataFrame, kind: str, column: str, group: str) -> dict:
    """ttest: numeric `column` between the two groups of `group` (Welch). chi2: independence of two categoricals."""
    warnings = []
    if kind == "ttest":
        _need(df, column, "numeric")
        d = df[[column, group]].dropna()
        groups = d[group].value_counts()
        if len(groups) != 2:
            raise DataError(f"A t-test needs exactly 2 groups in {group!r}; it has {len(groups)}.")
        a, b = (d.loc[d[group] == g, column] for g in groups.index)
        t, p = stats.ttest_ind(a, b, equal_var=False)
        if min(len(a), len(b)) < 30:
            warnings.append("A group has fewer than 30 rows, so the t-test relies on the values being roughly normal.")
            for name, s in zip(groups.index, (a, b)):
                if len(s) >= 3 and stats.shapiro(s).pvalue < 0.05:
                    warnings.append(f"Values in group {_cell(name)!r} don't look normal (Shapiro-Wilk p < 0.05); "
                                    "treat the result with caution.")
        return {"kind": "ttest", "column": column, "group": group, "t": _num(t), "p": _num(p),
                "groups": [{"group": _cell(g), "n": len(s), "mean": _num(s.mean()), "std": _num(s.std())}
                           for g, s in zip(groups.index, (a, b))], "warnings": warnings,
                "code": f"d = df[[{column!r}, {group!r}]].dropna()\na, b = (d.loc[d[{group!r}] == g, {column!r}] "
                        f"for g in d[{group!r}].unique())\nstats.ttest_ind(a, b, equal_var=False)"}
    if kind == "chi2":
        table = pd.crosstab(df[column], df[group])
        if table.shape[0] < 2 or table.shape[1] < 2:
            raise DataError("A chi-square test needs at least 2 values in each column.")
        chi2, p, dof, expected = stats.chi2_contingency(table)
        if (expected < 5).mean() > 0.2:
            warnings.append("More than 20% of expected counts are below 5, so the chi-square approximation is unreliable.")
        return {"kind": "chi2", "column": column, "group": group, "chi2": _num(chi2), "p": _num(p), "dof": int(dof),
                "table": {"rows": [_cell(i) for i in table.index], "cols": [_cell(c) for c in table.columns],
                          "counts": table.values.tolist()}, "warnings": warnings,
                "code": f"table = pd.crosstab(df[{column!r}], df[{group!r}])\nstats.chi2_contingency(table)"}
    raise DataError("Unknown test. Use ttest or chi2.")


def _need(df: pd.DataFrame, col: str, kind: str) -> None:
    if col not in df.columns:
        raise DataError(f"No column named {col!r}.")
    if _kind(df[col]) != kind:
        raise DataError(f"Column {col!r} is {_kind(df[col])}, not {kind}.")


def numbers(result) -> set[str]:
    """Every number in a computed result, rounded the ways a summary might write it (for checking a model summary)."""
    out: set[str] = set()

    def walk(x):
        if isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        elif isinstance(x, (int, float)) and not isinstance(x, bool):
            out.update({str(x), f"{x:.0f}", f"{x:.1f}", f"{x:.2f}", f"{x:.3f}"})
            if 0 <= x <= 1:
                out.update({f"{x * 100:.0f}", f"{x * 100:.1f}"})  # proportions written as percentages
    walk(result)
    return out


# ---------- SQL over the project's datasets (workflow §11: "run Python/SQL in isolated resource-limited sandbox") ----------

SQL_MAX_ROWS = 1000
SQL_MAX_STEPS = 50_000_000  # SQLite VM instructions, roughly a few seconds; the query is stopped past it
_ALLOWED = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}


def table_name(filename: str, taken: set[str]) -> str:
    """sales 2024.csv -> sales_2024; unique within the query."""
    base = _re.sub(r"\W+", "_", filename.rsplit(".", 1)[0].lower()).strip("_") or "data"
    base = "t_" + base if base[0].isdigit() else base
    name, n = base, 2
    while name in taken:
        name, n = f"{base}_{n}", n + 1
    return name


def run_sql(query: str, frames: dict[str, pd.DataFrame]) -> dict:
    """Run one read-only SELECT over the datasets loaded as tables of a private in-memory SQLite database.
    The authorizer allows only reading (no ATTACH, PRAGMA, writes or extensions), a step budget stops runaway
    queries, and at most SQL_MAX_ROWS rows come back."""
    q = query.strip().rstrip(";").strip()
    if not q:
        raise DataError("Write a SELECT query.")
    if ";" in _re.sub(r"'(?:[^']|'')*'", "", q):
        raise DataError("Run one statement at a time.")
    if not _re.match(r"(?is)^(select|with)\b", q):
        raise DataError("Only SELECT queries can run here; the datasets are read-only.")
    con = sqlite3.connect(":memory:", check_same_thread=False)
    try:
        for name, df in frames.items():
            df.to_sql(name, con, index=False)
        con.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in _ALLOWED else sqlite3.SQLITE_DENY)
        steps = {"n": 0}

        def budget():
            steps["n"] += 1
            return 1 if steps["n"] * 10_000 > SQL_MAX_STEPS else 0  # non-zero aborts the query
        con.set_progress_handler(budget, 10_000)
        try:
            cur = con.execute(q)
            rows = cur.fetchmany(SQL_MAX_ROWS + 1)
        except sqlite3.OperationalError as e:
            msg = str(e)
            if "interrupted" in msg:
                raise DataError("The query took too long and was stopped. Add a WHERE clause or a LIMIT.") from e
            if "not authorized" in msg:
                raise DataError("Only reading the dataset tables is allowed.") from e
            raise DataError(f"SQL error: {msg}") from e
        except sqlite3.DatabaseError as e:
            raise DataError(f"SQL error: {e}") from e
        cols = [d[0] for d in cur.description or []]
        return {"columns": cols, "rows": [[_cell(v) for v in r] for r in rows[:SQL_MAX_ROWS]],
                "truncated": len(rows) > SQL_MAX_ROWS, "query": q}
    finally:
        con.close()


def schema(frames: dict[str, pd.DataFrame]) -> str:
    """Table and column names with SQLite types, for writing a query. No cell values."""
    out = []
    for name, df in frames.items():
        cols = ", ".join(f'"{c}" {"REAL" if pd.api.types.is_numeric_dtype(df[c]) else "TEXT"}' for c in df.columns)
        out.append(f"{name}({cols})")
    return "\n".join(out)
