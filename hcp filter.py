from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, Union

import pandas as pd

PERIOD_PATTERN = re.compile(r"^\s*(\d{4})(T[1-4])?\s*$")


def _clean_header_cell(value) -> str:
    if value is None:
        return ""
    return str(value).replace("\xa0", " ").strip()


def _find_header_row(raw: pd.DataFrame) -> int:
    for i, row in raw.iterrows():
        for cell in row:
            if PERIOD_PATTERN.match(_clean_header_cell(cell)):
                return i
    raise ValueError("Impossible de localiser la ligne d'en-tête (aucune "
                      "colonne période détectée).")


def _to_number(value):
    if value is None:
        return pd.NA
    s = str(value).strip()
    if s in ("", "-", "..", "n.d", "nd", "N/A"):
        return pd.NA
    s = s.replace("\xa0", "").replace(" ", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return pd.NA


def load_hcp_metadata(path: Union[str, Path]) -> dict:
    meta_df = pd.read_excel(path, sheet_name="Metadata", header=None)
    meta = {}
    for _, row in meta_df.iterrows():
        if pd.notna(row[0]):
            meta[str(row[0]).strip()] = row[1] if pd.notna(row[1]) else None
    return meta


def load_hcp_indicator(
    path: Union[str, Path],
    sheet_name: str = "Data",
    value_name: str = "valeur",
    period_name: str = "periode",
) -> tuple[pd.DataFrame, dict]:
    path = Path(path)
    raw = pd.read_excel(path, sheet_name=sheet_name, header=None)

    header_row_idx = _find_header_row(raw)
    headers = [_clean_header_cell(c) for c in raw.iloc[header_row_idx]]

    data = raw.iloc[header_row_idx + 1:].copy()
    data.columns = headers
    data = data.dropna(how="all")

    dim_cols = [h for h in headers if h and not PERIOD_PATTERN.match(h)]
    period_cols = [h for h in headers if h and PERIOD_PATTERN.match(h)]

    for col in dim_cols:
        data[col] = data[col].astype(str).str.replace("\xa0", " ", regex=False).str.strip()

    long_df = data.melt(
        id_vars=dim_cols,
        value_vars=period_cols,
        var_name=period_name,
        value_name=value_name,
    )
    long_df[period_name] = long_df[period_name].str.strip()
    long_df[value_name] = long_df[value_name].apply(_to_number)
    long_df = long_df.dropna(subset=[value_name]).reset_index(drop=True)

    meta = load_hcp_metadata(path)
    return long_df, meta


def filter_indicator(
    df: pd.DataFrame,
    period_col: str = "periode",
    annee_min: int | None = None,
    annee_max: int | None = None,
    trimestre: str | None = None,
    **dimension_filters: Union[str, Iterable[str]],
) -> pd.DataFrame:
    out = df.copy()
    for col, wanted in dimension_filters.items():
        if col not in out.columns:
            raise KeyError(
                f"Colonne '{col}' introuvable. Colonnes disponibles : "
                f"{list(out.columns)}"
            )
        if isinstance(wanted, str):
            wanted = [wanted]
        wanted_norm = {w.strip().lower() for w in wanted}
        out = out[out[col].str.strip().str.lower().isin(wanted_norm)]

    years = out[period_col].str.extract(r"^(\d{4})")[0].astype(int)
    if annee_min is not None:
        out = out[years >= annee_min]
        years = years[out.index]
    if annee_max is not None:
        out = out[years <= annee_max]

    if trimestre is not None:
        out = out[out[period_col].str.contains(trimestre, case=False, na=False)]

    return out.sort_values(period_col).reset_index(drop=True)


def combine_indicators(files: dict[str, Union[str, Path]]) -> pd.DataFrame:
    frames = []
    for label, path in files.items():
        df, meta = load_hcp_indicator(path)
        df.insert(0, "indicateur", label)
        df["unite"] = meta.get("Unité")
        frames.append(df)
    return pd.concat(frames, ignore_index=True, sort=False)


if __name__ == "__main__":
    df1, meta1 = load_hcp_indicator("i_1.3.xlsx")
    print(meta1.get("L'indicateur"), "->", df1.shape)
    print(df1.head())

    exemple = filter_indicator(
        df1,
        Régions="Rabat-Salé-Kénitra",
        Sexe="Feminin",
        annee_min=2010,
        annee_max=2014,
    )
    print(exemple)

    df2, meta2 = load_hcp_indicator("i_1.26.xlsx")
    print(meta2.get("L'indicateur"), "->", df2.shape)

    exemple2 = filter_indicator(
        df2,
        Milieu="National",
        trimestre="T1",
        annee_min=2020,
    )
    print(exemple2)

import sqlite3


def save_to_sqlite(
    df: pd.DataFrame,
    table_name: str,
    db_path: Union[str, Path] = "mre_dashboard.db",
    if_exists: str = "replace",
) -> None:
    with sqlite3.connect(db_path) as conn:
        df.to_sql(table_name, conn, if_exists=if_exists, index=False)
    print(f"-> {len(df)} lignes écrites dans la table '{table_name}' de {db_path}")


def load_from_sqlite(
    table_name: str,
    db_path: Union[str, Path] = "mre_dashboard.db",
) -> pd.DataFrame:
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql(f"SELECT * FROM {table_name}", conn)