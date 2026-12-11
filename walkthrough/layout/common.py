"""Paths shared by the layout scripts.

The layouts come from github.com/Feranno/tt-beyond-tinygpu: download the `tt_submission` artifact of a GDS run
on branch `two-warps` (beyond-tinygpu) and on `main` (tiny-gpu's design), unzip each into
$BUILDS/<build>/tt_submission/. $BUILDS defaults to walkthrough/layout/builds (ignored by git)."""
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILDS = Path(os.environ.get("BUILDS", HERE / "builds")).expanduser()
WORK = HERE / "work"                                 # intermediate files, ignored by git
ASSETS = HERE.parent / "page" / "assets"
WORK.mkdir(exist_ok=True)


def base(build="two-warps"):
    """The GDS and netlist of one build, without the extension."""
    return str(BUILDS / build / "tt_submission" / "tt_submission" / "tt_um_feranno_beyond_tinygpu")
