#!/usr/bin/env python3
"""Oracolo metodo protetto originale CXBMCTinyXML::TryParse, diagnostica delle divergenze."""
import argparse
from pathlib import Path
PREFIX="KODI_WIIU_XML_TRYPARSE_"
EXPECTED=[
PREFIX+"EXPLICIT utf8=1 cp1252=1 entity_repair=1 used_charset=1",
PREFIX+"ORIGINAL exact_end_no_error_true=1 explicit_legacy_ascii=1",
PREFIX+"CONVERSION_FAILURE strict_utf16_bytes=1 malformed_alias=1 unsupported_alias=1 original_prior_tree_preserved=1",
PREFIX+"ERROR actual_xml_error=1 tree_cleared=1 original_used_charset_preserved=1 recovery=1",
PREFIX+"PASS rc=0 (bounded original XML TryParse)"
]
def classify(text):
    got=[x for x in text.splitlines() if x.startswith(PREFIX)]
    return got==EXPECTED,got
def main():
    p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("log",type=Path,nargs="?");a=p.parse_args()
    if a.self_test:
        assert classify("\n".join(EXPECTED))[0]
        for i in range(len(EXPECTED)):
            assert not classify("\n".join(EXPECTED[:i]+EXPECTED[i+1:]))[0]
            assert not classify("\n".join(EXPECTED[:i]+[EXPECTED[i]]+EXPECTED[i:]))[0]
        print(PREFIX+"ORACLE_SELF_TEST_PASS");return
    if not a.log:p.error("log host richiesto")
    ok,got=classify(a.log.read_text())
    if not ok:raise SystemExit("Oracolo charset static non corrispondente: "+repr(got))
    print(PREFIX+"HOST_ORACLE_PASS")
if __name__=="__main__":main()
