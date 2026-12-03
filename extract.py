"""EXTRACT: baca file sumber apa adanya (belum dibersihkan)."""
import pandas as pd
from openpyxl import load_workbook
from config import WGC_SHEETS, WGC_HEADER_ROW, WGC_COUNTRY, EXPECTED_QUARTERS


class ExtractError(Exception):
    pass


def extract_antam(path):
    if not path.exists():
        raise ExtractError(f"File Antam tidak ditemukan: {path}")
    df = pd.read_csv(path)
    needed = {"Time (ms)", "Gold Price", "Date"}
    if not needed.issubset(df.columns):
        raise ExtractError(f"Kolom CSV Antam tidak sesuai. Ditemukan: {list(df.columns)}")
    return df


def extract_wgc(path):
    """Kembalikan DataFrame panjang: sheet, label (mis. Q1'10), nilai_ton. 63 kuartal x 2 sheet."""
    if not path.exists():
        raise ExtractError(f"File WGC tidak ditemukan: {path}")
    wb = load_workbook(path, data_only=True)
    rows = []
    for sheet in WGC_SHEETS:
        if sheet not in wb.sheetnames:
            raise ExtractError(f"Sheet '{sheet}' tidak ada di file WGC")
        ws = wb[sheet]
        header = [c.value for c in ws[WGC_HEADER_ROW]]
        idr = None
        for r in range(WGC_HEADER_ROW + 1, ws.max_row + 1):
            if ws.cell(r, 2).value == WGC_COUNTRY:
                idr = r
                break
        if idr is None:
            raise ExtractError(f"Baris {WGC_COUNTRY} tidak ditemukan di sheet '{sheet}'")
        values = [c.value for c in ws[idr]]
        n = 0
        for h, v in zip(header, values):
            if isinstance(h, str) and h.startswith("Q"):
                rows.append((sheet, h, v))
                n += 1
        if n != EXPECTED_QUARTERS:
            raise ExtractError(f"Sheet '{sheet}': jumlah kuartal {n}, seharusnya {EXPECTED_QUARTERS}")
    return pd.DataFrame(rows, columns=["sheet", "label", "nilai_ton"])
