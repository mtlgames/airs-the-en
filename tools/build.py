"""Build build/airs_en.bin + .cue from the pinned original disc."""
import argparse
import hashlib

import check_rom
import disc

ROM = check_rom.ROOT / "rom" / "Airs, The (Japan).bin"
OUT = check_rom.ROOT / "build" / "airs_en.bin"
CUE = f'FILE "{OUT.name}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--marker", action="store_true", help="install English font and diagnostic IDs")
    mode.add_argument("--orig", action="store_true", help="repack the unmodified original disc")
    parser.add_argument("--no-movies", action="store_true", help="skip STR movie subtitle installation (fast dev build)")
    args = parser.parse_args()
    check_rom.check()
    OUT.parent.mkdir(exist_ok=True)
    files = disc.unpack(ROM)
    if args.marker:
        import markers
        markers.install(files)
    elif not args.orig:
        import insert
        info = insert.install(files)
        n_str, raw_ram, pack_ram = info["strips"]
        print(f"inserted English: 25 dialogue banks, news {info['news'][0]}/{info['news'][1]} B, "
              f"EXE dict spare {info['dict_spare']} B, {n_str} narrow strips ({raw_ram} B -> {pack_ram} B)")
    disc.repack(ROM, OUT, files)
    if not args.marker and not args.orig and not args.no_movies:
        import movies
        n = movies.install(OUT)
        print(f"installed English movie subtitles and clean logo ({n} sectors)")
    OUT.with_suffix(".cue").write_text(CUE, encoding="ascii", newline="\r\n")
    with OUT.open("rb") as f:
        print(f"built {OUT.relative_to(check_rom.ROOT)} SHA-1 {hashlib.file_digest(f, 'sha1').hexdigest()}")


if __name__ == "__main__":
    main()
