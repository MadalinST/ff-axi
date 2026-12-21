# A corrupted cache

Every file in `pinned/` has the name of a pinned input file and one line of dummy text. There is no
French data here. Use it to see the checksum error (exit 4) without a download:

    uv run ff-axi verify mm2017-I-A-Mkt-alpha --cache-dir tests/fixtures/corrupt-cache

Never add `--refresh`: it would replace these files with the real ones. A test fails if that happens.
