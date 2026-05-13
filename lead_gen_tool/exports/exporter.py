"""
Data Exporter
Handles exporting lead data to CSV, Excel (.xlsx), and JSON formats.
"""

import csv
import json
import logging
from pathlib import Path
from typing import List, Dict
from datetime import datetime

import pandas as pd

logger = logging.getLogger("Exporter")

# All possible fields in export order
EXPORT_FIELDS = [
    "name",
    "phone",
    "email",
    "address",
    "website",
    "facebook",
    "instagram",
    "linkedin",
    "maps_url",
    "rating",
    "reviews",
    "category",
    "hours",
]

FIELD_LABELS = {
    "name":      "Business Name",
    "phone":     "Phone Number",
    "email":     "Email Address",
    "address":   "Full Address",
    "website":   "Website URL",
    "facebook":  "Facebook URL",
    "instagram": "Instagram URL",
    "linkedin":  "LinkedIn URL",
    "maps_url":  "Google Maps URL",
    "rating":    "Google Rating",
    "reviews":   "Total Reviews",
    "category":  "Business Category",
    "hours":     "Opening Hours",
}


class DataExporter:
    """
    Exports lead data to multiple formats with proper formatting.
    
    Supports:
    - CSV (comma-separated values)
    - Excel (.xlsx) with formatting
    - JSON (structured)
    """

    def to_csv(self, leads: List[Dict], filepath: str) -> bool:
        """
        Export leads to CSV file.
        
        Args:
            leads: List of lead dictionaries
            filepath: Output file path
            
        Returns:
            True on success, False on failure
        """
        try:
            path = Path(filepath)
            path.parent.mkdir(parents=True, exist_ok=True)

            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                # Write BOM for Excel compatibility
                writer = csv.DictWriter(
                    f,
                    fieldnames=EXPORT_FIELDS,
                    extrasaction="ignore"
                )
                # Write header with human-readable labels
                writer.writerow(FIELD_LABELS)
                # Write data rows
                for lead in leads:
                    row = {field: lead.get(field, "") for field in EXPORT_FIELDS}
                    writer.writerow(row)

            logger.info(f"Exported {len(leads)} leads to CSV: {filepath}")
            return True

        except Exception as e:
            logger.error(f"CSV export failed: {e}")
            return False

    def to_excel(self, leads: List[Dict], filepath: str) -> bool:
        """
        Export leads to Excel file with formatting.
        
        Features:
        - Bold header row
        - Auto-sized columns
        - Color-coded headers
        - Frozen top row
        - Hyperlinks for URLs
        
        Args:
            leads: List of lead dictionaries
            filepath: Output .xlsx file path
        """
        try:
            import openpyxl
            from openpyxl.styles import (
                Font, PatternFill, Alignment, Border, Side
            )
            from openpyxl.utils import get_column_letter

            path = Path(filepath)
            path.parent.mkdir(parents=True, exist_ok=True)

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Leads"

            # ── Color scheme ─────────────────────────────────────────────────
            HEADER_BG   = "0A0E1A"
            HEADER_FG   = "00D4FF"
            ALT_ROW_BG  = "F2F8FF"
            URL_COLOR   = "0563C1"

            header_fill = PatternFill("solid", fgColor=HEADER_BG)
            alt_fill    = PatternFill("solid", fgColor=ALT_ROW_BG)

            thin_border = Border(
                bottom=Side(style="thin", color="DDDDDD"),
                right=Side(style="thin", color="EEEEEE"),
            )

            # ── Write headers ─────────────────────────────────────────────────
            headers = [FIELD_LABELS.get(f, f) for f in EXPORT_FIELDS]
            for col_idx, header in enumerate(headers, start=1):
                cell = ws.cell(row=1, column=col_idx, value=header)
                cell.font = Font(bold=True, color=HEADER_FG, size=11)
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                cell.border = thin_border

            # ── Write data rows ───────────────────────────────────────────────
            url_fields = {"website", "facebook", "instagram", "linkedin", "maps_url"}

            for row_idx, lead in enumerate(leads, start=2):
                fill = alt_fill if row_idx % 2 == 0 else None

                for col_idx, field in enumerate(EXPORT_FIELDS, start=1):
                    value = lead.get(field, "") or ""
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)
                    cell.alignment = Alignment(vertical="center", wrap_text=False)
                    cell.border = thin_border

                    if fill:
                        cell.fill = fill

                    # Hyperlinks for URL fields
                    if field in url_fields and value and value.startswith("http"):
                        cell.hyperlink = value
                        cell.font = Font(color=URL_COLOR, underline="single")
                    elif field == "email" and value and "@" in value:
                        cell.hyperlink = f"mailto:{value}"
                        cell.font = Font(color=URL_COLOR, underline="single")
                    elif field == "rating":
                        cell.alignment = Alignment(horizontal="center")
                    else:
                        cell.font = Font(size=10)

            # ── Auto-size columns ─────────────────────────────────────────────
            col_widths = {
                "name":      30,
                "phone":     18,
                "email":     32,
                "address":   40,
                "website":   35,
                "facebook":  35,
                "instagram": 30,
                "linkedin":  30,
                "maps_url":  40,
                "rating":    10,
                "reviews":   12,
                "category":  22,
                "hours":     30,
            }
            for col_idx, field in enumerate(EXPORT_FIELDS, start=1):
                width = col_widths.get(field, 20)
                ws.column_dimensions[get_column_letter(col_idx)].width = width

            # ── Freeze header row ─────────────────────────────────────────────
            ws.freeze_panes = "A2"

            # ── Auto-filter ───────────────────────────────────────────────────
            ws.auto_filter.ref = ws.dimensions

            # ── Row height ────────────────────────────────────────────────────
            ws.row_dimensions[1].height = 28
            for row_idx in range(2, len(leads) + 2):
                ws.row_dimensions[row_idx].height = 18

            # ── Add metadata sheet ────────────────────────────────────────────
            meta_ws = wb.create_sheet("Export Info")
            meta_ws["A1"] = "LeadHunter Pro — Export Report"
            meta_ws["A1"].font = Font(bold=True, size=14)
            meta_ws["A3"] = "Export Date:"
            meta_ws["B3"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            meta_ws["A4"] = "Total Leads:"
            meta_ws["B4"] = len(leads)
            meta_ws["A5"] = "Leads with Email:"
            meta_ws["B5"] = sum(1 for l in leads if l.get("email"))
            meta_ws["A6"] = "Leads with Phone:"
            meta_ws["B6"] = sum(1 for l in leads if l.get("phone"))
            meta_ws["A7"] = "Leads with Website:"
            meta_ws["B7"] = sum(1 for l in leads if l.get("website"))
            meta_ws.column_dimensions["A"].width = 20
            meta_ws.column_dimensions["B"].width = 25

            wb.save(path)
            logger.info(f"Exported {len(leads)} leads to Excel: {filepath}")
            return True

        except Exception as e:
            logger.error(f"Excel export failed: {e}", exc_info=True)
            return False

    def to_json(self, leads: List[Dict], filepath: str) -> bool:
        """
        Export leads to JSON file.
        
        Args:
            leads: List of lead dictionaries
            filepath: Output .json file path
        """
        try:
            path = Path(filepath)
            path.parent.mkdir(parents=True, exist_ok=True)

            export_data = {
                "export_info": {
                    "tool": "LeadHunter Pro",
                    "exported_at": datetime.now().isoformat(),
                    "total_leads": len(leads),
                    "leads_with_email": sum(1 for l in leads if l.get("email")),
                    "leads_with_phone": sum(1 for l in leads if l.get("phone")),
                    "leads_with_website": sum(1 for l in leads if l.get("website")),
                },
                "leads": [
                    {
                        FIELD_LABELS.get(k, k): v
                        for k, v in lead.items()
                        if k in EXPORT_FIELDS
                    }
                    for lead in leads
                ]
            }

            with open(path, "w", encoding="utf-8") as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)

            logger.info(f"Exported {len(leads)} leads to JSON: {filepath}")
            return True

        except Exception as e:
            logger.error(f"JSON export failed: {e}")
            return False

    def to_dataframe(self, leads: List[Dict]) -> "pd.DataFrame":
        """Convert leads to a pandas DataFrame."""
        rows = []
        for lead in leads:
            row = {FIELD_LABELS.get(f, f): lead.get(f, "") for f in EXPORT_FIELDS}
            rows.append(row)
        return pd.DataFrame(rows)
