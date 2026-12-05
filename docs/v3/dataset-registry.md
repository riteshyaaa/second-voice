# Phase 3 dataset registry and private manifest

The [public JSON registry](datasets.registry.json) records candidate identity, version, owner source, license reference, access status, language and speech type, permitted evaluation/training/third-party/redistribution flags, manifest location, dataset checksum/size/acquisition date, preprocessing version and known restrictions. Unknown or unacquired values are `null`. `backend/app/research/phase3.py` validates the schema and rejects any enabled permission for an unapproved access status. Registry permissions describe the current project decision, not the broadest right that might be available under a source license. See the [source and access review](dataset-licensing.md).

Private samples use one JSON object per line. A minimum record is:

```json
{"sample_id":"pseudonymous-001","dataset_id":"fleurs","speaker_id":"randomized-speaker-key","audio_path":"audio/001.wav","reference_transcript":"example only","language":"en","duration_s":1.0,"sample_rate":16000,"channels":1,"license_ref":"https://huggingface.co/datasets/google/fleurs","audio_sha256":"64 lowercase hex characters"}
```

This example is a schema illustration, not an acquired FLEURS sample or a valid checksum. Optional fields are `session_id`, `utterance_id`, `source_sample_id`, `speech_characteristics`, `split`, `provenance` and `derivative`. Store actual reference text, speaker mapping and manifests outside Git and Docker context. Pseudonymize IDs before creating the manifest; keep any reidentification mapping separately under restricted access. Do not put diagnosis, names, age or exact location in public metadata. A reference transcript is sensitive speaker data even without a name.

From `backend/`, the offline commands are:

```powershell
..\.venv\Scripts\python.exe -m scripts.phase3_dataset registry
..\.venv\Scripts\python.exe -m scripts.phase3_dataset validate --manifest C:\private\samples.jsonl --data-root C:\private\audio --max-samples 20
..\.venv\Scripts\python.exe -m scripts.phase3_dataset split --manifest C:\private\samples.jsonl --data-root C:\private\audio --protocol generalization --seed 42 --output C:\private\split.jsonl
..\.venv\Scripts\python.exe -m scripts.phase3_dataset derive --manifest C:\private\split.jsonl --data-root C:\private\audio --derivative-root C:\private\derived --output C:\private\derived-manifest.jsonl
```

`validate` is a dry-run with no audio writes. It enforces field allowlists, finite positive duration/rate/channel values, relative root-contained paths including symlink resolution, readable files, maximum source bytes, supported Phase 2 WAV/MP3/Ogg Vorbis/FLAC decodability, source/manifest duration/rate/channel agreement, checksums, duplicate IDs and recordings, registry permissions, transcript presence and language/license consistency. `derive` invokes the existing Phase 2 normalizer, keeps source audio unchanged, writes only to a separate private directory and records source checksum, method, version, parameters, time and warnings. A `.partial` file is removed on error. Derivative quality and recognition benefit require authorized paired evaluation; no benefit is assumed.

An official split is preserved if all rows have one; a partial official split fails. Generalization groups by speaker; personalization groups by session where available or individual sample when no session exists. Both use a fixed seed. Cross-split identical checksums/source IDs fail; speaker overlap fails generalization; session and utterance overlap fail personalization. The CLI prints split counts and missing partitions; tiny datasets can yield an empty validation/test or calibration partition and must be reported as such. The final test partition must be locked before tuning; changing the random seed after seeing test results invalidates independence.

The CLI refuses to overwrite a source manifest and refuses to write outputs inside the checkout. `.gitignore` and root `.dockerignore` exclude private corpus/model/report directories; restricted data should additionally live outside the checkout with access control and deletion policies from the executed agreement. No dataset acquisition is automated.
