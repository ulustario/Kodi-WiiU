#!/usr/bin/env python3
"""Independent unlimited-precision arithmetic oracle, no file/share access."""
import pathlib
import sys
values = [-(1<<63), -(1<<63)+1, -4294967274, -51, -1, 0,
          1, 10, 50, 4294967274, 4294967328, (1<<63)-1]
lines = ["#pragma once", "#include <cstdint>",
         "struct SeekCase { int64_t current,length,delta,expected; int origin; bool valid; };",
         "inline constexpr SeekCase seek_cases[] = {"]
for origin in [0,1,2,-1]:
    for c in values:
        for n in values:
            for d in values:
                result = (c if origin==1 else n if origin==2 else 0)+d
                valid = c>=0 and n>=0 and origin>=0 and 0<=result<(1<<63)
                lit = lambda x: "INT64_MIN" if x==-(1<<63) else str(x)+"LL"
                lines.append("{%s,%s,%s,%s,%d,%s}," %
                             (lit(c),lit(n),lit(d),lit(result if valid else -9),origin,
                              "true" if valid else "false"))
lines.append("};")
pathlib.Path(sys.argv[1]).write_text("\n".join(lines)+"\n")
