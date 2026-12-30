"""Write the English dialogue into the unpacked disc files. Untranslated lines keep their Japanese.

    python -X utf8 tools/insert.py     sizes of every dialogue bank against its room, without building"""
from concurrent.futures import ProcessPoolExecutor
import os
import struct

import corpus
import fit
import form
import markers


def dialogue_bank(doc, names, codec):
    """[(script number, instructions)] for one bank."""
    rows = {}
    for e in doc["entries"]:
        rows[e["id"]] = e | {"jp": e["_src"]["jp"]}
    scripts = []
    for script in doc["scripts"]:
        parts = [rows[p] for p in script["layout"] if p in rows]
        if all(e["en"] or not corpus.translatable(e) for e in (x for x in doc["entries"] if x["id"] in script["layout"])):
            tokens = fit.script(script["layout"], rows, lambda e: ENGLISH[e["id"]], names)
            body = fit.encode(tokens, codec)
        else:
            body = b"".join(codec.encode(rows[p]["jp"] if p in rows else p, "dialogue") for p in script["layout"])
        if len(body) > 10240:
            raise ValueError(f"{script['number']}: {len(body)} bytes, the script buffer holds 10240")
        scripts.append((script, body, len(parts)))
    return scripts


ENGLISH = {}


def banks():
    names, codec = form.speakers(), markers.load_codec()
    for path, doc in corpus.load(names):
        if doc["encoding"] == "dialogue":
            ENGLISH.update((e["id"], corpus.english(e)) for e in doc["entries"])
            yield path.stem, doc, dialogue_bank(doc, names, codec)


def packed_banks():
    """banks() with every script compressed, spread over a few processes."""
    found = list(banks())
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        streams = pool.map(markers.pack, [body for _, _, scripts in found for _, body, _ in scripts], chunksize=16)
        for name, doc, scripts in found:
            yield name, doc, [(script, body, next(streams)) for script, body, _ in scripts]


def install_dialogue(files):
    by_name = {f.name: data for f, data in files.items()}
    for name, doc, scripts in packed_banks():
        data, start = by_name[doc["file"]], doc["scripts"][0]["offset"]
        payload = bytearray()
        for script, _, stream in scripts:
            struct.pack_into("<I", data, script["ptr"], len(payload))
            payload += stream
        markers.put(data, start, doc["limit"], payload, name)


def report():
    over = 0
    for name, doc, scripts in packed_banks():
        room = doc["limit"] - doc["scripts"][0]["offset"]
        size = sum(len(stream) for _, _, stream in scripts)
        over += size > room
        print(f"{name:8} {size:7} of {room:7}  {size * 100 // room:3}%  raw {sum(len(b) for _, b, _ in scripts):7}"
              + ("  OVER" if size > room else ""))
    return 1 if over else 0


if __name__ == "__main__":
    raise SystemExit(report())
