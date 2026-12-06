#!/usr/bin/env python3
"""The one reader for physical-only instances, shared by placement and LVS.

`layout/digital/build.py` (the placement checker) and `layout/digital/lvs.py`
(the LVS reference writer) both need the tapcell/endcap/filler instances #171
inserted. The checker subtracts them from the DEF's `COMPONENTS` count before
comparing it against the as-built netlist; the reference writer puts them back
as power-only instances. Both read the same two sources -- which masters are
physical-only, from `klt place-and-route`'s own `power` report block, and which
DEF components instantiate them, from the committed DEF's `COMPONENTS` section
-- and used to do so through two hand-kept copies of the same lookup and the
same row syntax, so a change to the report fields or the accepted DEF rows
needed two edits (#1119). They live here once.

What stays with each caller
---------------------------
This module reads text and returns data. It opens no file, raises nothing and
decides nothing, so importing it loads neither CLI. The placement checker keeps
its own counting (zero for a named master the DEF does not instantiate, an
empty mapping for a DEF without the section) and the LVS writer its own
strictness (no read for an empty master list, `LvsFlowError` for an unreadable
section or a master list nothing instantiates, and sorting by instance name).

Standard library only.
"""

from __future__ import annotations

import re

#: A `COMPONENTS` entry opens with a `- <instance> <master>` line. Both fields
#: are wanted: the checker counts by master, the reference writer names the
#: instances.
_COMPONENT_ENTRY_RE = re.compile(r"^\s*-\s+(\S+)\s+(\S+)", re.M)


def physical_only_masters(power: dict | None) -> tuple[str, ...]:
    """The tapcell/endcap/filler masters this layout was built with, as `klt
    place-and-route`'s own `power` block names them.

    These are physical-only cells: they carry no logical function, and the
    `"route"` stage's `write_verilog` deliberately strips them from the
    as-built netlist (`-remove_cells`, so `trng_top.pnr.v` stays diffable
    against `klt synthesize`'s own netlist, which never contained them --
    klayout-tools' "Power delivery" docs). They are therefore present in the
    DEF's `COMPONENTS` count and absent from the netlist by design. Which
    masters those are is the tool's fact about the cell library, so it is read
    from its report rather than pattern-matched out of the DEF.
    """
    if not power:
        return ()
    named = [power.get("tapcell_master"), power.get("endcap_master")]
    named += list(power.get("filler_masters") or ())
    return tuple(name for name in named if name)


def component_rows(def_text: str) -> list[tuple[str, str]] | None:
    """`[(instance, master), ...]` for every entry of the DEF's `COMPONENTS`
    section, or `None` when the DEF has no complete one.

    DEF sections are line-oriented and never nested, so the header and its
    matching `END` line bound the section exactly -- which is what keeps a
    `NETS` entry, whose `- <name>` opening looks the same, from being read as
    a component. Every row is returned; which masters are physical-only, and
    what to make of a missing section, is the caller's decision.
    """
    start = def_text.find("\nCOMPONENTS ")
    if start == -1:
        return None
    end = def_text.find("\nEND COMPONENTS", start)
    if end == -1:
        return None
    return _COMPONENT_ENTRY_RE.findall(def_text[start:end])
