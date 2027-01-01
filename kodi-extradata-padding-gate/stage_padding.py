#!/usr/bin/env python3
"""Stage differenziale: originale intatto e singolo azzeramento padding dopo copia riusata."""
import hashlib
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
def main():
    source=Path(sys.argv[1]).resolve(); stage=Path(sys.argv[2]).resolve()
    for name in ("original","corrected"):
        (stage/name).mkdir(parents=True,exist_ok=True)
        subprocess.check_call([sys.executable,"-B",str(ROOT/"kodi-extradata-gate/stage_extradata.py"),str(source),str(stage/name)])
    p=stage/"corrected/kodi_extradata_original.cpp"
    old=p.read_bytes()
    assert old==(stage/"original/kodi_extradata_original.cpp").read_bytes()
    assert hashlib.sha256(old).hexdigest()=="db5bdcd0fc482a5a11a71c6d960336aadde18e715b406dbb01b948660863bcc4"
    needle=b"      std::memcpy(m_data, other.m_data, other.m_size);\n      m_size = other.m_size;\n"
    replace=b"      std::memcpy(m_data, other.m_data, other.m_size);\n      std::memset(m_data + other.m_size, 0, AV_INPUT_BUFFER_PADDING_SIZE);\n      m_size = other.m_size;\n"
    assert old.count(needle)==1
    corrected=old.replace(needle,replace)
    assert corrected.replace(replace,needle)==old
    assert hashlib.sha256(corrected).hexdigest()=="4f3005498ede21a2afdfea946361bf79a0d0275eab5edd93bcc2421b978e7014"
    p.write_bytes(corrected)
    proof=("original_sha256="+hashlib.sha256(old).hexdigest()+"\ncorrected_sha256="+hashlib.sha256(corrected).hexdigest()+
      "\nchange=one memset after exact copy on reuse branch, old allocation >= new size + padding\n")
    (stage/"padding-source-proof.txt").write_text(proof)
    print("KODI_WIIU_EXTRADATA_PADDING_SOURCE_STAGE_PASS")
if __name__=="__main__":main()
