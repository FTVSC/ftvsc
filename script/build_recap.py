from pathlib import Path
import re
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# Racine du dépôt (parent de ./script/)
BASE_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = BASE_DIR / "data" / "evenements.csv"
OUT_DIR = BASE_DIR / "output"
OUT_FILE = OUT_DIR / "evenements_recap_2027.xlsx"

MONTHS = [
    (1, "janvier", "FFF2CC"),     # Jaune
    (2, "février", "D9E1F2"),     # Bleu
    (3, "mars", "E2EFDA"),        # Vert
    (4, "avril", "FCE4D6"),       # Pêche / orange clair
    (5, "mai", "EDEDED"),         # Gris clair
    (6, "juin", "E8EAF6"),        # Lavande clair
    (7, "juillet", "FFF9C4"),     # Jaune citron
    (8, "août", "E0F2F1"),        # Menthe clair
    (9, "septembre", "F3E5F5"),   # Lilas clair
    (10, "octobre", "FFE0B2"),    # Abricot clair
    (11, "novembre", "E1F5FE"),   # Bleu ciel
    (12, "décembre", "F1F8E9"),   # Vert pâle
]


def parse_month(date_text: str) -> int | None:
    for token in str(date_text).split():
        parts = token.split("-")
        if len(parts) == 3 and parts[1].isdigit():
            return int(parts[1])
    return None


def normalize_category(title: str) -> str:
    """
    Extrait une catégorie normalisée depuis le titre de l'événement,
    tout en regroupant les variantes proches (ex. 'Parler du handicap' / 'Compenser le handicap').
    """
    t = re.sub(r"\s+", " ", str(title).strip().upper())

    if "TRANSPORT" in t and "LOGISTIQUE" in t:
        return "TRANSPORT&LOGISTIQUE"
    if "TRANSPORT" in t:
        return "TRANSPORT"
    if "LOGISTIQUE" in t:
        return "LOGISTIQUE"
    if "HANDICAP" in t:
        return "PARLER DU HANDICAP"
    if "MAINTENANCE INDUSTRIELLE" in t:
        return "LA MAINTENANCE INDUSTRIELLE"
    if "CHARPENTIER" in t or "COUVREUR" in t:
        return "FORMATION CHARPENTIER COUVREUR POE"
    if "TREMPLIN INTERIM" in t:
        return "TREMPLIN INTERIM"

    # Pour tout autre événement : nettoie les suffixes de réunion/description si présents
    cleaned = re.split(r"\s*-\s*RÉUNION|\s*-\s*REUNION|\s*\(H/F\)", t)[0].strip()
    return cleaned or t


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(CSV_FILE, sep=";", encoding="utf-8-sig")
    df["mois_num"] = df["date"].apply(parse_month)
    df["categorie"] = df["titre"].apply(normalize_category)

    # Catégories dynamiques : ordre d'apparition dans le CSV (ou triées avec sorted(...))
    categories = list(dict.fromkeys(df["categorie"].dropna()))

    wb = Workbook()
    ws = wb.active
    ws.title = "Recapitulatif Mois"

    thin = Side(border_style="thin", color="BFBFBF")
    med_top = Side(border_style="medium", color="595959")
    grid_border = Border(left=thin, right=thin, top=thin, bottom=thin)
    total_border = Border(left=thin, right=thin, top=med_top, bottom=med_top)

    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")

    headers = ["Mois"] + categories + ["Total Mois"]
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = grid_border
    ws.row_dimensions[1].height = 30

    for idx, (m_num, m_label, hex_color) in enumerate(MONTHS, start=2):
        fill = PatternFill(start_color=hex_color, end_color=hex_color, fill_type="solid")
        c_m = ws.cell(row=idx, column=1, value=m_label)
        c_m.fill = fill
        c_m.font = Font(name="Calibri", size=11, bold=True)
        c_m.alignment = Alignment(horizontal="left", vertical="center")
        c_m.border = grid_border

        for c_offset, cat in enumerate(categories, start=2):
            count = int(((df["mois_num"] == m_num) & (df["categorie"] == cat)).sum())
            cell = ws.cell(row=idx, column=c_offset, value=count if count > 0 else None)
            cell.fill = fill
            cell.font = Font(name="Calibri", size=11)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = grid_border

        last_cat_col = ws.cell(row=idx, column=len(categories) + 1).column_letter
        tot_col = len(categories) + 2
        c_tot = ws.cell(row=idx, column=tot_col, value=f"=SUM(B{idx}:{last_cat_col}{idx})")
        c_tot.fill = fill
        c_tot.font = Font(name="Calibri", size=11, bold=True)
        c_tot.alignment = Alignment(horizontal="center", vertical="center")
        c_tot.border = grid_border
        ws.row_dimensions[idx].height = 24

    total_row = len(MONTHS) + 2
    tot_fill = PatternFill(start_color="EDEDED", end_color="EDEDED", fill_type="solid")
    c_all = ws.cell(row=total_row, column=1, value="Total")
    c_all.fill = tot_fill
    c_all.font = Font(name="Calibri", size=11, bold=True)
    c_all.alignment = Alignment(horizontal="left", vertical="center")
    c_all.border = total_border

    for col_idx in range(2, len(categories) + 3):
        col_let = ws.cell(row=total_row, column=col_idx).column_letter
        cell = ws.cell(row=total_row, column=col_idx, value=f"=SUM({col_let}2:{col_let}{total_row - 1})")
        cell.fill = tot_fill
        cell.font = Font(name="Calibri", size=11, bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = total_border

    ws.column_dimensions["A"].width = 15
    for col_idx in range(2, len(categories) + 3):
        col_let = ws.cell(row=1, column=col_idx).column_letter
        ws.column_dimensions[col_let].width = 24

    wb.save(OUT_FILE)
    print(f"Fichier généré : {OUT_FILE}")


if __name__ == "__main__":
    main()
