# Full data archive

The complete archive (660 MB) is attached to release `v1.0.0` in nine 80 MB
parts:

```
stability_screening_full.zip.part01
...
stability_screening_full.zip.part09
```

Download all nine parts into one directory, then rejoin them.

Windows (cmd):

```
copy /b stability_screening_full.zip.part01+stability_screening_full.zip.part02+stability_screening_full.zip.part03+stability_screening_full.zip.part04+stability_screening_full.zip.part05+stability_screening_full.zip.part06+stability_screening_full.zip.part07+stability_screening_full.zip.part08+stability_screening_full.zip.part09 stability_screening_full.zip
```

Linux / macOS:

```
cat stability_screening_full.zip.part* > stability_screening_full.zip
```

Verify before extracting:

```
SHA-256 46793b2649d866eb1dfc129f83ac274a5cfa5e805db7718a8590bc308f988e46
```

Then unzip and run:

```
python -m pip install -r requirements.txt
python processing/build_all.py
```

The archive contains `raw/` (MegaScale parquet and frozen predictions),
`data/` (processed tables), `processing/` (table builders), `pipeline/`
(analysis), and `tests/`. The repository itself omits `raw/` because of file
size limits; the parts above restore the complete archive.
