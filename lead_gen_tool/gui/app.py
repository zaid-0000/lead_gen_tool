"""
LeadHunter Pro - Main GUI Application
Modern desktop interface built with CustomTkinter
"""

import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import threading
import os
import sys
import json
import time
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional

# Project imports
sys.path.insert(0, str(Path(__file__).parent.parent))
from scraper.maps_scraper import GoogleMapsScraper
from utils.data_manager import DataManager
from utils.logger import setup_logger
from exports.exporter import DataExporter

logger = setup_logger("GUI")

# ─── Theme Configuration ───────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Color Palette
COLORS = {
    "bg_primary":    "#0A0E1A",
    "bg_secondary":  "#0F1629",
    "bg_card":       "#141B2D",
    "bg_input":      "#1A2238",
    "accent":        "#00D4FF",
    "accent_green":  "#00FF88",
    "accent_red":    "#FF4560",
    "accent_orange": "#FF9F40",
    "text_primary":  "#E8F0FE",
    "text_secondary":"#8899AA",
    "border":        "#1E2D45",
    "progress_bg":   "#1A2238",
}


class AnimatedCounter(ctk.CTkLabel):
    """Animated number counter label."""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._target = 0
        self._current = 0

    def animate_to(self, target: int):
        self._target = target
        self._animate_step()

    def _animate_step(self):
        if self._current < self._target:
            step = max(1, (self._target - self._current) // 5)
            self._current = min(self._current + step, self._target)
            self.configure(text=str(self._current))
            self.after(30, self._animate_step)


class LogConsole(ctk.CTkTextbox):
    """Styled log console with color-coded messages."""

    LOG_COLORS = {
        "INFO":    "#00D4FF",
        "SUCCESS": "#00FF88",
        "WARNING": "#FF9F40",
        "ERROR":   "#FF4560",
        "DATA":    "#A78BFA",
    }

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.configure(state="disabled", wrap="word")
        # Configure tags
        for level, color in self.LOG_COLORS.items():
            self.tag_config(level, foreground=color)
        self.tag_config("TIMESTAMP", foreground="#556677")
        self.tag_config("NORMAL", foreground="#8899AA")

    def log(self, message: str, level: str = "INFO"):
        """Append a log message with color coding."""
        self.configure(state="normal")
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.insert("end", f"[{timestamp}] ", "TIMESTAMP")
        self.insert("end", f"[{level}] ", level)
        self.insert("end", f"{message}\n", "NORMAL")
        self.see("end")
        self.configure(state="disabled")

    def clear(self):
        self.configure(state="normal")
        self.delete("1.0", "end")
        self.configure(state="disabled")


class StatCard(ctk.CTkFrame):
    """Statistics display card."""

    def __init__(self, master, title: str, value: str = "0", icon: str = "📊", color: str = None, **kwargs):
        super().__init__(master, **kwargs)
        self.configure(fg_color=COLORS["bg_card"], corner_radius=12,
                        border_width=1, border_color=COLORS["border"])

        self._icon_label = ctk.CTkLabel(self, text=icon, font=ctk.CTkFont(size=24))
        self._icon_label.pack(pady=(12, 0))

        self._value_label = ctk.CTkLabel(
            self, text=value,
            font=ctk.CTkFont(family="Courier New", size=28, weight="bold"),
            text_color=color or COLORS["accent"]
        )
        self._value_label.pack()

        self._title_label = ctk.CTkLabel(
            self, text=title,
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_secondary"]
        )
        self._title_label.pack(pady=(0, 12))

    def set_value(self, value: str):
        self._value_label.configure(text=str(value))


class LeadsTable(ctk.CTkScrollableFrame):
    """Scrollable data table for displaying leads."""

    HEADERS = ["#", "Business Name", "Phone", "Email", "Rating", "Category", "Website"]
    COL_WIDTHS = [40, 200, 130, 200, 60, 150, 180]

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.configure(fg_color=COLORS["bg_card"])
        self._rows = []
        self._build_headers()

    def _build_headers(self):
        header_frame = ctk.CTkFrame(self, fg_color=COLORS["bg_input"], corner_radius=8)
        header_frame.pack(fill="x", padx=4, pady=(4, 2))
        for i, (h, w) in enumerate(zip(self.HEADERS, self.COL_WIDTHS)):
            lbl = ctk.CTkLabel(
                header_frame, text=h, width=w,
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=COLORS["accent"]
            )
            lbl.grid(row=0, column=i, padx=4, pady=6, sticky="w")

    def add_row(self, data: dict):
        row_num = len(self._rows) + 1
        bg = COLORS["bg_card"] if row_num % 2 == 0 else COLORS["bg_secondary"]
        row_frame = ctk.CTkFrame(self, fg_color=bg, corner_radius=6)
        row_frame.pack(fill="x", padx=4, pady=1)

        values = [
            str(row_num),
            data.get("name", "—")[:28],
            data.get("phone", "—")[:16],
            data.get("email", "—")[:26],
            str(data.get("rating", "—")),
            data.get("category", "—")[:18],
            data.get("website", "—")[:22],
        ]

        for i, (val, w) in enumerate(zip(values, self.COL_WIDTHS)):
            color = COLORS["accent_green"] if i == 3 and val != "—" else COLORS["text_primary"]
            lbl = ctk.CTkLabel(
                row_frame, text=val, width=w,
                font=ctk.CTkFont(size=10),
                text_color=color, anchor="w"
            )
            lbl.grid(row=0, column=i, padx=4, pady=4, sticky="w")

        self._rows.append(row_frame)

    def clear(self):
        for row in self._rows:
            row.destroy()
        self._rows = []


class LeadHunterApp:
    """Main application class for LeadHunter Pro."""

    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("LeadHunter Pro — Google Maps Lead Generator")
        self.root.geometry("1280x820")
        self.root.minsize(1100, 700)
        self.root.configure(fg_color=COLORS["bg_primary"])

        # State
        self.scraper: Optional[GoogleMapsScraper] = None
        self.scrape_thread: Optional[threading.Thread] = None
        self.is_scraping = False
        self.leads_data = []
        self.data_manager = DataManager()
        self.exporter = DataExporter()

        self._set_icon()
        self._build_ui()
        self._load_saved_session()

    def _set_icon(self):
        try:
            self.root.iconbitmap(default="")
        except Exception:
            pass

    # ─── UI Construction ───────────────────────────────────────────────────────

    def _build_ui(self):
        """Build the complete UI layout."""
        # Top bar
        self._build_topbar()
        # Main content
        content = ctk.CTkFrame(self.root, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        content.columnconfigure(0, weight=0)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        # Left panel
        self._build_left_panel(content)
        # Right panel
        self._build_right_panel(content)

    def _build_topbar(self):
        bar = ctk.CTkFrame(self.root, fg_color=COLORS["bg_secondary"],
                            height=60, corner_radius=0)
        bar.pack(fill="x", padx=0, pady=0)
        bar.pack_propagate(False)

        # Logo
        logo_frame = ctk.CTkFrame(bar, fg_color="transparent")
        logo_frame.pack(side="left", padx=20, pady=10)

        ctk.CTkLabel(
            logo_frame, text="⚡ LeadHunter Pro",
            font=ctk.CTkFont(family="Courier New", size=20, weight="bold"),
            text_color=COLORS["accent"]
        ).pack(side="left")

        ctk.CTkLabel(
            logo_frame, text="  Google Maps Lead Generator",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_secondary"]
        ).pack(side="left")

        # Right side - status indicator
        self.status_dot = ctk.CTkLabel(bar, text="● IDLE",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["text_secondary"])
        self.status_dot.pack(side="right", padx=20)

    def _build_left_panel(self, parent):
        panel = ctk.CTkFrame(parent, fg_color=COLORS["bg_secondary"],
                              width=340, corner_radius=16,
                              border_width=1, border_color=COLORS["border"])
        panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=0)
        panel.pack_propagate(False)
        panel.grid_propagate(False)

        # Search section
        self._build_search_section(panel)
        # Options section
        self._build_options_section(panel)
        # Control buttons
        self._build_control_buttons(panel)
        # Stats cards
        self._build_stats_section(panel)
        # Export section
        self._build_export_section(panel)

    def _build_search_section(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", padx=16, pady=(16, 8))

        ctk.CTkLabel(frame, text="SEARCH QUERY",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=COLORS["accent"]).pack(anchor="w")

        self.query_entry = ctk.CTkEntry(
            frame,
            placeholder_text="e.g. gyms in mumbai",
            font=ctk.CTkFont(size=14),
            fg_color=COLORS["bg_input"],
            border_color=COLORS["accent"],
            border_width=1,
            height=44,
            corner_radius=10
        )
        self.query_entry.pack(fill="x", pady=(6, 0))
        self.query_entry.bind("<Return>", lambda e: self.start_scraping())

        # Quick fill buttons
        quick_frame = ctk.CTkFrame(frame, fg_color="transparent")
        quick_frame.pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(quick_frame, text="Quick:",
            font=ctk.CTkFont(size=10),
            text_color=COLORS["text_secondary"]).pack(side="left")

        for label in ["gyms in mumbai", "restaurants in delhi", "salons in pune"]:
            btn = ctk.CTkButton(
                quick_frame, text=label.split(" in ")[0],
                width=70, height=22,
                font=ctk.CTkFont(size=10),
                fg_color=COLORS["bg_input"],
                hover_color=COLORS["border"],
                corner_radius=6,
                command=lambda q=label: self._set_query(q)
            )
            btn.pack(side="left", padx=(4, 0))

    def _build_options_section(self, parent):
        frame = ctk.CTkFrame(parent, fg_color=COLORS["bg_card"],
                              corner_radius=10, border_width=1,
                              border_color=COLORS["border"])
        frame.pack(fill="x", padx=16, pady=8)

        ctk.CTkLabel(frame, text="⚙  OPTIONS",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=COLORS["accent"]).pack(anchor="w", padx=12, pady=(10, 6))

        # Max results
        row1 = ctk.CTkFrame(frame, fg_color="transparent")
        row1.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(row1, text="Max Results:",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_primary"]).pack(side="left")
        self.max_results_var = tk.StringVar(value="100")
        max_entry = ctk.CTkEntry(row1, textvariable=self.max_results_var,
            width=60, height=28, fg_color=COLORS["bg_input"],
            font=ctk.CTkFont(size=11))
        max_entry.pack(side="right")

        # Toggles
        self.headless_var = tk.BooleanVar(value=False)
        self.extract_email_var = tk.BooleanVar(value=True)
        self.extract_social_var = tk.BooleanVar(value=True)
        self.auto_save_var = tk.BooleanVar(value=True)
        self.remove_dups_var = tk.BooleanVar(value=True)

        toggles = [
            ("Headless Browser", self.headless_var),
            ("Extract Emails", self.extract_email_var),
            ("Extract Social Media", self.extract_social_var),
            ("Auto-Save (5 min)", self.auto_save_var),
            ("Remove Duplicates", self.remove_dups_var),
        ]
        for label, var in toggles:
            row = ctk.CTkFrame(frame, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=2)
            ctk.CTkLabel(row, text=label,
                font=ctk.CTkFont(size=11),
                text_color=COLORS["text_primary"]).pack(side="left")
            ctk.CTkSwitch(row, variable=var, text="",
                width=40, height=20,
                progress_color=COLORS["accent"]).pack(side="right")

        # Delay slider
        delay_row = ctk.CTkFrame(frame, fg_color="transparent")
        delay_row.pack(fill="x", padx=12, pady=(4, 10))
        ctk.CTkLabel(delay_row, text="Delay (sec):",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_primary"]).pack(side="left")
        self.delay_var = tk.DoubleVar(value=2.0)
        self.delay_label = ctk.CTkLabel(delay_row, text="2.0",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLORS["accent"])
        self.delay_label.pack(side="right")
        delay_slider = ctk.CTkSlider(frame, from_=0.5, to=5.0,
            variable=self.delay_var, number_of_steps=9,
            progress_color=COLORS["accent"],
            command=lambda v: self.delay_label.configure(text=f"{v:.1f}"))
        delay_slider.pack(fill="x", padx=12, pady=(0, 10))

    def _build_control_buttons(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", padx=16, pady=8)

        self.start_btn = ctk.CTkButton(
            frame, text="▶  START SCRAPING",
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=COLORS["accent"], hover_color="#00AACC",
            text_color="#000000", height=44, corner_radius=10,
            command=self.start_scraping
        )
        self.start_btn.pack(fill="x", pady=(0, 6))

        btn_row = ctk.CTkFrame(frame, fg_color="transparent")
        btn_row.pack(fill="x")
        btn_row.columnconfigure((0, 1), weight=1)

        self.stop_btn = ctk.CTkButton(
            btn_row, text="⏹ STOP",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=COLORS["accent_red"], hover_color="#CC2040",
            height=36, corner_radius=10, state="disabled",
            command=self.stop_scraping
        )
        self.stop_btn.grid(row=0, column=0, padx=(0, 4), sticky="ew")

        clear_btn = ctk.CTkButton(
            btn_row, text="🗑 CLEAR",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=COLORS["bg_input"], hover_color=COLORS["border"],
            height=36, corner_radius=10,
            command=self.clear_results
        )
        clear_btn.grid(row=0, column=1, padx=(4, 0), sticky="ew")

        # Progress bar
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ctk.CTkProgressBar(parent, variable=self.progress_var,
            progress_color=COLORS["accent"], height=6, corner_radius=3)
        self.progress_bar.pack(fill="x", padx=16, pady=(4, 0))
        self.progress_label = ctk.CTkLabel(parent, text="Ready",
            font=ctk.CTkFont(size=10),
            text_color=COLORS["text_secondary"])
        self.progress_label.pack(anchor="w", padx=16)

    def _build_stats_section(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", padx=16, pady=8)
        frame.columnconfigure((0, 1), weight=1)

        self.stat_total = StatCard(frame, "Total Leads", "0", "🎯",
                                    COLORS["accent"])
        self.stat_total.grid(row=0, column=0, padx=(0, 4), sticky="ew")

        self.stat_emails = StatCard(frame, "Emails Found", "0", "📧",
                                     COLORS["accent_green"])
        self.stat_emails.grid(row=0, column=1, padx=(4, 0), sticky="ew")

        frame2 = ctk.CTkFrame(parent, fg_color="transparent")
        frame2.pack(fill="x", padx=16, pady=(4, 0))
        frame2.columnconfigure((0, 1), weight=1)

        self.stat_phones = StatCard(frame2, "Phone Numbers", "0", "📞",
                                     COLORS["accent_orange"])
        self.stat_phones.grid(row=0, column=0, padx=(0, 4), sticky="ew")

        self.stat_websites = StatCard(frame2, "Websites", "0", "🌐",
                                       "#A78BFA")
        self.stat_websites.grid(row=0, column=1, padx=(4, 0), sticky="ew")

    def _build_export_section(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", padx=16, pady=(8, 16))

        ctk.CTkLabel(frame, text="EXPORT DATA",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=COLORS["accent"]).pack(anchor="w", pady=(0, 6))

        btn_frame = ctk.CTkFrame(frame, fg_color="transparent")
        btn_frame.pack(fill="x")
        btn_frame.columnconfigure((0, 1, 2), weight=1)

        for i, (text, cmd) in enumerate([
            ("📊 CSV", self.export_csv),
            ("📗 Excel", self.export_excel),
            ("📋 JSON", self.export_json),
        ]):
            btn = ctk.CTkButton(
                btn_frame, text=text,
                font=ctk.CTkFont(size=11),
                fg_color=COLORS["bg_input"], hover_color=COLORS["border"],
                height=32, corner_radius=8,
                command=cmd
            )
            btn.grid(row=0, column=i,
                     padx=(0 if i == 0 else 2, 0),
                     sticky="ew")

        open_folder_btn = ctk.CTkButton(
            frame, text="📁  Open Results Folder",
            font=ctk.CTkFont(size=11),
            fg_color=COLORS["bg_card"], hover_color=COLORS["bg_input"],
            border_width=1, border_color=COLORS["accent"],
            text_color=COLORS["accent"],
            height=32, corner_radius=8,
            command=self.open_results_folder
        )
        open_folder_btn.pack(fill="x", pady=(6, 0))

    def _build_right_panel(self, parent):
        panel = ctk.CTkFrame(parent, fg_color=COLORS["bg_secondary"],
                              corner_radius=16, border_width=1,
                              border_color=COLORS["border"])
        panel.grid(row=0, column=1, sticky="nsew")
        panel.rowconfigure(1, weight=1)
        panel.columnconfigure(0, weight=1)

        # Tab header
        tab_frame = ctk.CTkFrame(panel, fg_color="transparent")
        tab_frame.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 0))

        self.active_tab = tk.StringVar(value="leads")
        for text, value in [("📋 Leads Table", "leads"), ("📟 Live Console", "console")]:
            btn = ctk.CTkButton(
                tab_frame, text=text,
                font=ctk.CTkFont(size=12),
                width=140, height=32, corner_radius=8,
                fg_color=COLORS["accent"] if value == "leads" else COLORS["bg_input"],
                hover_color=COLORS["accent"] if value == "leads" else COLORS["border"],
                text_color="#000" if value == "leads" else COLORS["text_primary"],
                command=lambda v=value: self._switch_tab(v)
            )
            btn.pack(side="left", padx=(0, 6))
            setattr(self, f"tab_btn_{value}", btn)

        # Content area
        self.content_frame = ctk.CTkFrame(panel, fg_color="transparent")
        self.content_frame.grid(row=1, column=0, sticky="nsew", padx=8, pady=8)
        self.content_frame.rowconfigure(0, weight=1)
        self.content_frame.columnconfigure(0, weight=1)

        # Leads table
        self.leads_table = LeadsTable(self.content_frame,
            fg_color=COLORS["bg_card"], corner_radius=12)
        self.leads_table.grid(row=0, column=0, sticky="nsew")

        # Console (hidden initially)
        self.log_console = LogConsole(self.content_frame,
            fg_color=COLORS["bg_card"],
            font=ctk.CTkFont(family="Courier New", size=11),
            corner_radius=12)

    def _switch_tab(self, tab: str):
        self.active_tab.set(tab)
        if tab == "leads":
            self.log_console.grid_forget()
            self.leads_table.grid(row=0, column=0, sticky="nsew")
            self.tab_btn_leads.configure(fg_color=COLORS["accent"], text_color="#000")
            self.tab_btn_console.configure(fg_color=COLORS["bg_input"], text_color=COLORS["text_primary"])
        else:
            self.leads_table.grid_forget()
            self.log_console.grid(row=0, column=0, sticky="nsew")
            self.tab_btn_console.configure(fg_color=COLORS["accent"], text_color="#000")
            self.tab_btn_leads.configure(fg_color=COLORS["bg_input"], text_color=COLORS["text_primary"])

    # ─── Actions ───────────────────────────────────────────────────────────────

    def _set_query(self, query: str):
        self.query_entry.delete(0, "end")
        self.query_entry.insert(0, query)

    def start_scraping(self):
        query = self.query_entry.get().strip()
        if not query:
            messagebox.showwarning("No Query", "Please enter a search query.")
            return
        if self.is_scraping:
            return

        self.is_scraping = True
        self.leads_data = []
        self.leads_table.clear()
        self.log_console.clear()
        self._update_stats()
        self._set_scraping_state(True)

        # Auto-switch to console during scraping
        self._switch_tab("console")
        self.log("▶ Starting scraper...", "INFO")
        self.log(f"  Query: {query}", "INFO")
        self.log(f"  Max results: {self.max_results_var.get()}", "INFO")
        self.log(f"  Headless: {self.headless_var.get()}", "INFO")

        self.scrape_thread = threading.Thread(
            target=self._run_scraper,
            args=(query,),
            daemon=True
        )
        self.scrape_thread.start()

        # Start auto-save if enabled
        if self.auto_save_var.get():
            self._schedule_autosave()

    def _run_scraper(self, query: str):
        try:
            config = {
                "headless": self.headless_var.get(),
                "max_results": int(self.max_results_var.get()),
                "delay": self.delay_var.get(),
                "extract_email": self.extract_email_var.get(),
                "extract_social": self.extract_social_var.get(),
                "remove_duplicates": self.remove_dups_var.get(),
            }

            self.scraper = GoogleMapsScraper(
                config=config,
                on_lead=self._on_lead_found,
                on_log=self.log,
                on_progress=self._update_progress,
                on_complete=self._on_scraping_complete,
            )
            self.scraper.scrape(query)

        except Exception as e:
            self.log(f"Scraper error: {e}", "ERROR")
            logger.error(f"Scraper error: {e}", exc_info=True)
            self.root.after(0, self._on_scraping_complete)

    def stop_scraping(self):
        if self.scraper:
            self.scraper.stop()
            self.log("⏹ Stop requested — finishing current item...", "WARNING")
        self.is_scraping = False
        self._set_scraping_state(False)

    def _on_lead_found(self, lead: dict):
        """Called from scraper thread when a new lead is found."""
        self.leads_data.append(lead)
        self.root.after(0, lambda: self._add_lead_to_ui(lead))

    def _add_lead_to_ui(self, lead: dict):
        self.leads_table.add_row(lead)
        self._update_stats()

    def _update_stats(self):
        total = len(self.leads_data)
        emails = sum(1 for l in self.leads_data if l.get("email"))
        phones = sum(1 for l in self.leads_data if l.get("phone"))
        websites = sum(1 for l in self.leads_data if l.get("website"))
        self.stat_total.set_value(total)
        self.stat_emails.set_value(emails)
        self.stat_phones.set_value(phones)
        self.stat_websites.set_value(websites)

    def _update_progress(self, current: int, total: int, message: str = ""):
        pct = (current / max(total, 1))
        self.progress_var.set(pct)
        label = f"{message} ({current}/{total})" if message else f"{current}/{total}"
        self.progress_label.configure(text=label)

    def _on_scraping_complete(self):
        self.is_scraping = False
        self._set_scraping_state(False)
        self.log(f"✅ Scraping complete! {len(self.leads_data)} leads found.", "SUCCESS")
        self.status_dot.configure(text="● DONE", text_color=COLORS["accent_green"])
        self._switch_tab("leads")
        # Auto-save final results
        if self.leads_data:
            self._autosave()

    def _set_scraping_state(self, active: bool):
        if active:
            self.start_btn.configure(state="disabled", text="⏳ SCRAPING...")
            self.stop_btn.configure(state="normal")
            self.status_dot.configure(text="● LIVE", text_color=COLORS["accent_green"])
        else:
            self.start_btn.configure(state="normal", text="▶  START SCRAPING")
            self.stop_btn.configure(state="disabled")
            if not self.is_scraping:
                self.status_dot.configure(text="● IDLE", text_color=COLORS["text_secondary"])

    def log(self, message: str, level: str = "INFO"):
        self.root.after(0, lambda: self.log_console.log(message, level))
        logger.info(f"[{level}] {message}")

    def clear_results(self):
        self.leads_data = []
        self.leads_table.clear()
        self.log_console.clear()
        self._update_stats()
        self.progress_var.set(0)
        self.progress_label.configure(text="Ready")

    # ─── Export ────────────────────────────────────────────────────────────────

    def _check_has_data(self) -> bool:
        if not self.leads_data:
            messagebox.showinfo("No Data", "No leads to export. Run scraper first.")
            return False
        return True

    def export_csv(self):
        if not self._check_has_data(): return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=f"leads_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        if path:
            self.exporter.to_csv(self.leads_data, path)
            self.log(f"📊 Exported CSV: {path}", "SUCCESS")
            messagebox.showinfo("Exported", f"CSV saved to:\n{path}")

    def export_excel(self):
        if not self._check_has_data(): return
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile=f"leads_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        )
        if path:
            self.exporter.to_excel(self.leads_data, path)
            self.log(f"📗 Exported Excel: {path}", "SUCCESS")
            messagebox.showinfo("Exported", f"Excel saved to:\n{path}")

    def export_json(self):
        if not self._check_has_data(): return
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")],
            initialfile=f"leads_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        if path:
            self.exporter.to_json(self.leads_data, path)
            self.log(f"📋 Exported JSON: {path}", "SUCCESS")
            messagebox.showinfo("Exported", f"JSON saved to:\n{path}")

    def open_results_folder(self):
        folder = Path("data").resolve()
        folder.mkdir(exist_ok=True)
        if sys.platform == "win32":
            os.startfile(folder)
        elif sys.platform == "darwin":
            os.system(f'open "{folder}"')
        else:
            os.system(f'xdg-open "{folder}"')

    # ─── Auto-save ─────────────────────────────────────────────────────────────

    def _autosave(self):
        if not self.leads_data:
            return
        try:
            save_path = Path("data") / "autosave_session.json"
            save_path.parent.mkdir(exist_ok=True)
            with open(save_path, "w") as f:
                json.dump({
                    "query": self.query_entry.get(),
                    "timestamp": datetime.now().isoformat(),
                    "leads": self.leads_data
                }, f, indent=2)
            self.log(f"💾 Auto-saved {len(self.leads_data)} leads", "INFO")
        except Exception as e:
            self.log(f"Auto-save failed: {e}", "WARNING")

    def _schedule_autosave(self):
        if self.is_scraping:
            self._autosave()
            self.root.after(300_000, self._schedule_autosave)  # every 5 min

    def _load_saved_session(self):
        try:
            save_path = Path("data") / "autosave_session.json"
            if save_path.exists():
                with open(save_path) as f:
                    data = json.load(f)
                prev_leads = data.get("leads", [])
                prev_query = data.get("query", "")
                ts = data.get("timestamp", "")
                if prev_leads:
                    ans = messagebox.askyesno(
                        "Resume Session",
                        f"Found saved session from {ts[:16]}\n"
                        f"Query: '{prev_query}'\n"
                        f"Leads: {len(prev_leads)}\n\n"
                        "Resume from last session?"
                    )
                    if ans:
                        self.leads_data = prev_leads
                        self.query_entry.insert(0, prev_query)
                        for lead in prev_leads:
                            self.leads_table.add_row(lead)
                        self._update_stats()
                        self.log(f"📂 Resumed session with {len(prev_leads)} leads", "SUCCESS")
        except Exception:
            pass

    def run(self):
        self.root.mainloop()
