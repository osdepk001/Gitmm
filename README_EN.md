# Gitmm

> A graphical Git desktop client for **Gitee + GitHub**.

Gitmm is a pure GUI Git tool for Windows, built with **PyQt5 + PyQt-Fluent-Widgets**. It invokes the system Git command via `subprocess` under the hood, so you can use Git without touching the command line.

It supports PAT token login for both Gitee and GitHub, remote repository operations, remote file browsing, commit history, dynamic menus, and update checks.

[中文版本](README.md)

![License](https://img.shields.io/badge/license-MIT-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-blue)

## Features

- 🟢 **Zero Command Line** — Complete all operations through the GUI
- 🟠 **Gitee Integration** — PAT token login and remote repo operations
- ⚫ **GitHub Integration** — PAT token login, Fine-grained token support
- 🔑 **Token Management** — Encrypted storage via Windows Credential Manager (keyring)
- 👤 **Committer Identity** — Per-platform name + email configuration, with global defaults
- 📁 **Remote File Browsing** — Browse remote repo file trees and pull files on demand
- 🌐 **Network Detection** — Check GitHub / Gitee connectivity on startup
- 🎨 **Theme Switching** — Light / Dark / Auto (follow system)
- 🔄 **Update Check** — Check for new versions via the backend website

## Requirements

- Windows 10 1809+ / Windows 11
- Python 3.10+
- Git for Windows, or let Gitmm use the bundled Git automatically

## Quick Start

### 1. Clone the repository

```powershell
git clone https://github.com/osdepk/gitmm.git
cd gitmm
```

### 2. Create and activate a virtual environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

For development (testing, linting), install the optional dev dependencies:

```powershell
pip install -e ".[dev]"
```

### 4. Prepare Git

Gitmm prefers the system Git. Check if Git is installed:

```powershell
git --version
```

- If a version is printed, proceed to the next step.
- If Git is not installed, run the bundled Git download script:

```powershell
python scripts/setup_git.py
```

Or manually download and install [Git for Windows](https://git-scm.com/download/win).

### 5. Run the application

```powershell
python main.py
```

After the first launch, configuration is saved to `C:\Users\<username>\.gitmm\config.json`, and platform PAT tokens are stored in the Windows Credential Manager.

## Project Structure

```
Gitmm/
├── main.py                 # Application entry point
├── pyproject.toml          # Project configuration and dependencies
├── requirements.txt        # Runtime dependencies
├── app/                    # Application-level code (main window, config, theme)
├── core/                   # Core logic
│   ├── backend/            # Backend API client (updates, menus, user reporting)
│   ├── credential/         # Windows credential management (keyring)
│   ├── git_engine/         # Git command wrapper and bundled Git management
│   └── platform/           # Gitee / GitHub platform API abstraction
├── ui/                     # UI layer (pages, components, dialogs, workers)
├── scripts/                # Helper scripts (e.g. download bundled Git)
├── build/                  # PyInstaller / Inno Setup build configuration
└── tests/                  # Tests
```

## Usage

1. **Open a repository**: Go to the "Repository" page from the left navigation bar, choose a local repo folder, or clone a remote repository.
2. **Configure token**: Fill in your Gitee / GitHub PAT token in the "Committer / Token" area on the Repository page. The token is automatically stored in the Windows Credential Manager.
3. **Pull / Push**: After configuring the token, pull, push, or browse the remote file tree and pull selected files on demand.
4. **Theme switch**: Click the theme button at the bottom-left to toggle between light and dark themes.

## Build an Installer

### 1. Install build dependencies

```powershell
pip install -e ".[build]"
```

### 2. PyInstaller build

```powershell
pyinstaller --clean build/Gitmm.spec
```

Output directory: `dist/Gitmm/`

### 3. Inno Setup installer

Make sure [Inno Setup 7](https://jrsoftware.org/isinfo.php) is installed, then run:

```powershell
& "C:\Program Files\Inno Setup 7\ISCC.exe" build/installer.iss
```

Output file: `build/output/Gitmm-Setup-1.5.0.exe`

## Run Tests

```powershell
pytest
```

## Configuration and Data Locations

| Data | Location | Description |
|------|----------|-------------|
| App configuration | `~/.gitmm/config.json` | Theme, recent repos, committer metadata, etc. |
| Platform tokens | Windows Credential Manager | Encrypted by keyring, not written to config file |
| Menu cache | `~/.gitmm/menu_cache.json` | Offline cache for dynamic backend menus |

## Documentation

- [PLANNING.md](PLANNING.md) — Project architecture, module design, and implemented features
- [README.md](README.md) — Chinese version

## License

MIT © 2026 osdepk
