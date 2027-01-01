#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
import re,sys
from pathlib import Path
text=Path(sys.argv[1]).read_text()
files=re.findall(r"^File: .*\(([^)]+)\)$",text,re.M)
classes=re.findall(r"^\s*Class:\s*(\S+)",text,re.M)
data=re.findall(r"^\s*Data:\s*(.*)$",text,re.M)
machine=re.findall(r"^\s*Machine:\s*(.*)$",text,re.M)
assert files and len(files)==len(classes)==len(data)==len(machine)
assert all(x=="ELF32" for x in classes) and all("big endian" in x for x in data) and all(x=="PowerPC" for x in machine)
print("KODI_FONT_ARCHIVE_HEADERS_PASS objects="+str(len(files)))
