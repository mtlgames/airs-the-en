"""Build build/airs_en.bin + .cue from the pinned original disc."""
import hashlib

import check_rom
import disc

ROM = check_rom.ROOT / "rom" / "Airs, The (Japan).bin"
OUT = check_rom.ROOT / "build" / "airs_en.bin"
CUE = f'FILE "{OUT.name}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'


def main():
    check_rom.check()
    OUT.parent.mkdir(exist_ok=True)
    files = disc.unpack(ROM)
    disc.repack(ROM, OUT, files)
    OUT.with_suffix(".cue").write_text(CUE, encoding="ascii", newline="\r\n")
    with OUT.open("rb") as f:
        print(f"built {OUT.relative_to(check_rom.ROOT)} SHA-1 {hashlib.file_digest(f, 'sha1').hexdigest()}")


if __name__ == "__main__":
    main()
