"""build.py: build/airs_en.bin + .cue from the original dump.

Nothing is patched yet: phase 3 adds the unpack/repack of CDIMG.BIN and the EXE."""
import shutil

import check_rom

ROM = check_rom.ROOT / "rom" / "Airs, The (Japan).bin"
OUT = check_rom.ROOT / "build" / "airs_en.bin"
CUE = f'FILE "{OUT.name}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'


def main():
    check_rom.check()
    OUT.parent.mkdir(exist_ok=True)
    shutil.copyfile(ROM, OUT)
    OUT.with_suffix(".cue").write_text(CUE, encoding="ascii", newline="\r\n")
    print(f"built {OUT.relative_to(check_rom.ROOT)}")


if __name__ == "__main__":
    main()
