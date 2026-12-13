# ADR 0028 · Public source and private evaluation inputs

Accepted for local publication remediation only, 2026-12-14. [ADR 0027](0027-internal-preview.md) and all original release requirements remain in force.

The [Google FLEURS dataset card](https://huggingface.co/datasets/google/fleurs) lists [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The license allows sharing and adaptation subject to credit, source and license information, preservation of supplied notices, indication of modifications and no additional restrictions on licensed rights. It does not settle every privacy or publicity issue. The archived selection lacks a pinned upstream revision and speaker mapping. The project [registry](../datasets.registry.json) permits evaluation only. No training, redistribution or third-party use was approved. A public repository already containing the clips does not establish approval.

Exclude audio, reference manifest and sample wording from the source snapshot. Keep metrics and reproducibility hashes. Private operators supply existing, authorized files separately. Public regression uses generated audio and synthetic cases. Do not replace speech with silence for accuracy, live recognition or latency comparisons. No automatic downloads, Git LFS pointers or private assets in images.

A deletion commit cannot make ancestor objects inaccessible. Withhold the old tag and any public push until the owner resolves the [history decision](../preview/publication.md). No remote cleanup or local tag replacement is authorized here.
