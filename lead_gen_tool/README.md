# ⚡ LeadHunter Pro

> **A professional Google Maps lead generation tool with a modern dark-mode GUI.**  
> Extract business leads automatically — name, phone, email, address, website, socials, ratings and more.

---

## 🖥️ Preview

```
┌─────────────────────────────────────────────────────────────────┐
│  ⚡ LeadHunter Pro   Google Maps Lead Generator       ● IDLE   │
├──────────────────┬──────────────────────────────────────────────┤
│ SEARCH QUERY     │  📋 Leads Table  │  📟 Live Console          │
│ [gyms in mumbai] │                                              │
│                  │  # │ Business    │ Phone │ Email │ Rating    │
│ ⚙ OPTIONS        │  1 │ Gold's Gym  │ +91.. │ info@ │  4.5     │
│ Max: 100         │  2 │ Fitness HQ  │ +91.. │ hello@│  4.2     │
│ ✓ Extract Email  │  3 │ Body Fit    │ ─     │ ─     │  4.8     │
│ ✓ Headless: Off  │                                              │
│                  │                                              │
│ [▶ START]        │                                              │
│ [⏹ STOP] [🗑 CLR]│                                              │
│ ████████░░ 80%   │                                              │
│                  │                                              │
│ 🎯 Total: 47     │                                              │
│ 📧 Emails: 23    │                                              │
│ 📞 Phones: 41    │                                              │
│ 🌐 Websites: 38  │                                              │
│                  │                                              │
│ [📊 CSV][📗 Excel]│                                              │
│ [📋 JSON]        │                                              │
│ [📁 Open Folder] │                                              │
└──────────────────┴──────────────────────────────────────────────┘
```

---

## ✨ Features

| Feature | Details |
|---------|---------|
| 🔍 **Google Maps Scraping** | Automatically searches, scrolls, and extracts all business listings |
| 📧 **Email Extraction** | Crawls websites, contact/about pages, footers |
| 📱 **Social Media Detection** | Facebook, Instagram, LinkedIn, Twitter, YouTube |
| 📊 **Export Formats** | CSV, Excel (.xlsx with formatting), JSON |
| 💾 **Auto-Save** | Saves progress every 5 minutes, resume from last session |
| 🎛️ **Modern GUI** | Dark-mode CustomTkinter UI with live stats and log console |
| 🔄 **Smart Deduplication** | Removes duplicate leads automatically |
| 🐌 **Rate Limiting** | Configurable delays to avoid blocking |
| 👁️ **Headless Mode** | Toggle between visible and headless browser |
| 📁 **Open Results Folder** | One-click to open export directory |

---

## 🚀 Installation

### Prerequisites
- **Python 3.8+** (3.10+ recommended)
- **pip** (comes with Python)
- **Git** (optional)

### Step 1: Clone / Download
```bash
git clone https://github.com/yourname/leadhunter-pro.git
cd leadhunter-pro
```

Or download and extract the ZIP file.

### Step 2: Create Virtual Environment (Recommended)
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Install Playwright Browser
```bash
# Install Playwright
pip install playwright

# Download Chromium browser (~100MB)
playwright install chromium
```

### Step 5: Run the App
```bash
python main.py
```

---

## 📖 Usage Guide

### Basic Workflow

1. **Enter a search query** in the search box:
   - `gyms in mumbai`
   - `restaurants in delhi`
   - `digital marketing agencies in dubai`
   - `hair salons in new york`

2. **Configure options** (optional):
   - Set max results (default: 100)
   - Toggle headless browser
   - Enable/disable email extraction
   - Set scraping delay

3. **Click "▶ START SCRAPING"**
   - Browser opens automatically
   - Results appear in real-time
   - Logs show in the console tab

4. **Export data** when done:
   - Click **📊 CSV** for spreadsheet use
   - Click **📗 Excel** for formatted Excel file
   - Click **📋 JSON** for API/developer use
   - Click **📁 Open Results Folder** to see all exports

---

## 📦 Data Fields Extracted

| Field | Description |
|-------|-------------|
| Business Name | Full business name |
| Phone Number | Primary contact number |
| Email Address | Found on business website |
| Full Address | Street address from Maps |
| Website URL | Official website |
| Facebook URL | Facebook page/profile |
| Instagram URL | Instagram profile |
| LinkedIn URL | LinkedIn company page |
| Google Maps URL | Direct Maps link |
| Google Rating | Star rating (e.g., 4.5) |
| Total Reviews | Number of Google reviews |
| Business Category | Type (e.g., "Gym", "Restaurant") |
| Opening Hours | Business hours |

---

## 🗂️ Project Structure

```
leadhunter-pro/
│
├── main.py                  # Entry point
├── requirements.txt         # Python dependencies
├── README.md               # This file
│
├── gui/
│   ├── __init__.py
│   └── app.py              # Main GUI (CustomTkinter)
│
├── scraper/
│   ├── __init__.py
│   └── maps_scraper.py     # Google Maps automation
│
├── extractors/
│   ├── __init__.py
│   ├── email_extractor.py  # Email scraping & validation
│   └── social_extractor.py # Social media URL detection
│
├── exports/
│   ├── __init__.py
│   └── exporter.py         # CSV / Excel / JSON export
│
├── utils/
│   ├── __init__.py
│   ├── logger.py           # Logging setup
│   └── data_manager.py     # Session & data management
│
├── logs/                   # Auto-created: log files
└── data/                   # Auto-created: saved sessions & exports
```

---

## ⚙️ Configuration

### Scraping Options

| Option | Default | Description |
|--------|---------|-------------|
| Max Results | 100 | Maximum listings to scrape |
| Headless Mode | Off | Hide browser window |
| Extract Emails | On | Crawl websites for emails |
| Extract Social | On | Find social media profiles |
| Auto-Save | On | Save progress every 5 minutes |
| Remove Duplicates | On | Skip duplicate businesses |
| Delay (sec) | 2.0 | Wait time between requests |

---

## 🏗️ Build Executable (PyInstaller)

Create a standalone `.exe` (Windows) or app (macOS):

```bash
# Install PyInstaller
pip install pyinstaller

# Build single-file executable
pyinstaller --onefile --windowed \
    --name "LeadHunterPro" \
    --icon assets/icon.ico \
    --add-data "assets:assets" \
    main.py

# Output will be in: dist/LeadHunterPro.exe (Windows)
#                    dist/LeadHunterPro     (Linux/macOS)
```

### Windows Build Script
```batch
@echo off
pip install pyinstaller
pyinstaller --onefile --windowed --name LeadHunterPro main.py
echo Build complete! Check the dist/ folder.
pause
```

---

## 🔧 Troubleshooting

### "Playwright not installed"
```bash
pip install playwright
playwright install chromium
```

### "No results found"
- Check your search query (use English)
- Try disabling headless mode
- Increase the delay slider
- Check your internet connection

### Browser doesn't open
- Make sure Playwright is installed: `playwright install chromium`
- Try headless mode as a fallback

### Emails not found
- Many websites hide emails (use contact forms)
- Try adjusting the crawl delay
- Some websites block automated crawling

### CAPTCHA detected
- The tool will pause and ask you to solve it manually
- Increase the delay between requests
- Consider using a proxy (advanced)

---

## ⚠️ Legal & Ethical Notice

This tool is for **legitimate business use only**.

- Only scrape **publicly available** information
- Respect robots.txt and website terms of service
- Use collected data in compliance with **GDPR**, **CAN-SPAM**, and local laws
- Do not spam or harass businesses
- The developer is not responsible for misuse

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| GUI | CustomTkinter (Python) |
| Browser Automation | Playwright (Chromium) |
| HTML Parsing | BeautifulSoup4 |
| Data Export | Pandas + OpenPyXL |
| Logging | Python logging (rotating files) |

---

## 📄 License

MIT License — Free for personal and commercial use.

---
