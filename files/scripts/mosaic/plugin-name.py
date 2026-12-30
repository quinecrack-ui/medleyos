#!/usr/bin/env python3
"""Names the window decoration "MedleyOS" in place of "Breeze", which the file
has in every language. Usage: plugin-name.py breeze.json"""

import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
data = json.loads(path.read_text(encoding="utf-8"))
plugin = data["KPlugin"]
for key in [key for key in plugin if key.startswith(("Name", "Description"))]:
    del plugin[key]
plugin["Name"] = "MedleyOS"
plugin["Description"] = "Breeze, with buttons like the tiles of the MedleyOS logo"
plugin["Description[es]"] = "Brisa, con botones como las piezas del logotipo de MedleyOS"
path.write_text(json.dumps(data, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
