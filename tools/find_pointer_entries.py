"""List code addresses referenced from data pointer tables that are not known function starts.

Scans .data/.rodata of the ELF for runs of 3+ consecutive words pointing into .text, skips
switch jump tables already listed in the TOML config, and prints TOML entry_points lines for
every target that the Ghidra function map does not start a function at.
"""
import csv
import re
import struct
import sys

elf_path, csv_path, toml_path = sys.argv[1:4]
d = open(elf_path, "rb").read()
TEXT = (0x100000, 0x18A8A8)
DATA_VADDR, DATA_OFF, DATA_SIZE = 0x18A900, 0x8B900, 0xA621E

starts = set()
for row in csv.DictReader(open(csv_path)):
    if not row["Name"].startswith("entry_"):
        starts.add(int(row["Start"], 16))

toml = open(toml_path, encoding="utf-8-sig").read()
jump_table_addrs = {int(a, 16) for a in re.findall(r'address = "(0x[0-9a-fA-F]+)"', toml)}
existing = {int(a, 16) for a in re.findall(r'@0x([0-9A-Fa-f]+)', toml)}

words = struct.unpack_from("<%dI" % (DATA_SIZE // 4), d, DATA_OFF)
is_code = [TEXT[0] <= w < TEXT[1] and w % 4 == 0 for w in words]
targets = set()
i = 0
while i < len(words):
    if not is_code[i]:
        i += 1
        continue
    j = i
    while j < len(words) and is_code[j]:
        j += 1
    table_addr = DATA_VADDR + i * 4
    if j - i >= 3 and table_addr not in jump_table_addrs:
        targets.update(words[i:j])
    i = j

missing = sorted(t for t in targets if t not in starts and t not in existing)
for t in missing:
    print('  "ptr_%08X@0x%08X",' % (t, t))
print("# %d pointer targets, %d missing" % (len(targets), len(missing)), file=sys.stderr)
