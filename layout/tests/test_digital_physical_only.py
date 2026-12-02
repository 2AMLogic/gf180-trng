#!/usr/bin/env python3
"""Unit tests for `layout/digital/_physical_only.py`, the one reader both
`layout/digital/build.py` (placement) and `layout/digital/lvs.py` (LVS) take
their physical-only instance rows from (#1119).

The caller-side behaviour is covered where it lives (`ComponentCountsByMasterTests`
in test_digital_build_checks.py, `DefPhysicalOnlyInstancesTests` in
test_digital_lvs_reference.py). These tests pin the shared contract itself, so a
future edit to the reader fails here by name rather than as two caller failures:
every row of a complete `COMPONENTS` section with both its fields, `None` for a
section that is missing or unterminated, nothing from outside the section, and
an import that loads neither CLI.
"""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

LAYOUT_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = LAYOUT_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from layout.digital import _physical_only  # noqa: E402

PREFIX = "gf180mcu_fd_sc_mcu9t5v0__"
TAP = PREFIX + "filltie"
ENDCAP = PREFIX + "endcap"
FILL = PREFIX + "fill_1"
INV = PREFIX + "inv_1"

#: Component rows deliberately out of name order: the reader returns file
#: order, and sorting by instance is the LVS caller's job, not the reader's.
DEF = (
    "VERSION 5.8 ;\n"
    "DESIGN trng_top ;\n"
    "COMPONENTS 4 ;\n"
    f"    - u_logic {INV} + PLACED ( 0 0 ) N ;\n"
    f"    - TAP_2 {TAP} + PLACED ( 10 0 ) N ;\n"
    f"    - FILLER_0 {FILL} + SOURCE DIST + PLACED ( 30 0 ) N ;\n"
    f"    - PHY_EDGE_1 {ENDCAP} + PLACED ( 20 0 ) N ;\n"
    "END COMPONENTS\n"
    # A NETS entry opens exactly like a component and here even carries a
    # physical-only master as its name; it must not be read as a row.
    "NETS 1 ;\n"
    f"    - {TAP} ( u_logic I ) ;\n"
    "END NETS\n"
    "END DESIGN\n"
)


def def_text(body: str) -> str:
    """A DEF whose text begins with a newline, as the committed one does --
    the reader anchors the section header to a line start."""
    return "\n" + body


class ComponentRowsTests(unittest.TestCase):
    def test_every_row_with_instance_then_master_in_file_order(self):
        self.assertEqual(
            _physical_only.component_rows(def_text(DEF)),
            [("u_logic", INV), ("TAP_2", TAP), ("FILLER_0", FILL), ("PHY_EDGE_1", ENDCAP)],
        )

    def test_entries_outside_components_are_not_rows(self):
        rows = _physical_only.component_rows(def_text(DEF))
        self.assertEqual(len(rows), 4)
        self.assertNotIn(TAP, [instance for instance, _ in rows])

    def test_empty_components_section_gives_no_rows(self):
        body = "DESIGN x ;\nCOMPONENTS 0 ;\nEND COMPONENTS\nEND DESIGN\n"
        self.assertEqual(_physical_only.component_rows(def_text(body)), [])

    def test_missing_components_section_is_none(self):
        self.assertIsNone(_physical_only.component_rows(def_text("DESIGN x ;\nEND DESIGN\n")))

    def test_unterminated_components_section_is_none(self):
        body = f"DESIGN x ;\nCOMPONENTS 1 ;\n    - TAP_1 {TAP} ;\nEND DESIGN\n"
        self.assertIsNone(_physical_only.component_rows(def_text(body)))


class PhysicalOnlyMastersTests(unittest.TestCase):
    def test_masters_follow_the_report_dropping_unnamed(self):
        power = {"tapcell_master": TAP, "endcap_master": None, "filler_masters": ["", FILL, ENDCAP]}
        self.assertEqual(_physical_only.physical_only_masters(power), (TAP, FILL, ENDCAP))

    def test_no_power_block_is_empty(self):
        self.assertEqual(_physical_only.physical_only_masters(None), ())
        self.assertEqual(_physical_only.physical_only_masters({}), ())


class ImportsAloneTests(unittest.TestCase):
    def test_importing_the_reader_loads_neither_cli(self):
        """The reader must stay importable on its own (#1119): the placement
        checker and the LVS writer are CLIs with tool and PDK imports of their
        own, and neither may become a dependency of the shared code."""
        script = (
            f"import sys; sys.path.insert(0, {str(REPO_ROOT)!r}); "
            "import layout.digital._physical_only; "
            "loaded = sorted(m for m in sys.modules if m.rpartition('.')[2] in ('build', 'lvs')); "
            "print(loaded)"
        )
        done = subprocess.run(
            [sys.executable, "-I", "-c", script],
            capture_output=True,
            text=True,
            cwd=str(REPO_ROOT),
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.strip(), "[]")


if __name__ == "__main__":
    unittest.main()
