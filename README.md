# FileMind Pro

**A local-first desktop file intelligence and organization application designed and developed by Amirreza Rashtbari.**

> Created by **Amirreza Rashtbari** · [GitHub profile](https://github.com/AmirrezaRashtbari)

## Features

- Modern dark desktop interface using Python and Tkinter.
- Recursive or top-level folder scanning.
- Categorization of images, documents, videos, audio, archives, code, installers, and other files.
- Search by filename, path, or extension; filter by category.
- Storage overview and category metrics.
- Exact duplicate detection using SHA-256.
- CSV inventory export.
- Safe organization preview before moving files.
- Collision-safe destination naming; existing files are not overwritten.
- Best-effort rollback on organization failure and session-based undo.
- Local-only operation with no cloud upload or external runtime dependencies.

## Requirements

- Python 3.10+
- Tkinter (included with most Windows Python installations)

## Run

```bash
python main.py
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## Build Windows EXE

```bash
python -m pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name FileMindPro main.py
```

## Safety

Scanning and duplicate analysis are read-only. Duplicate detection never deletes files. File moves require a destination and explicit confirmation. Existing destination files are never overwritten. Undo is session-based. Keep backups before reorganizing important folders and avoid system folders.

## Author

**Amirreza Rashtbari**  
GitHub: https://github.com/AmirrezaRashtbari  
Project: https://github.com/AmirrezaRashtbari/FileMind-Pro

## License

MIT — see [LICENSE](LICENSE).
