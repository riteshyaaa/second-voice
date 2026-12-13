$ErrorActionPreference='Stop'
Set-Location (Resolve-Path "$PSScriptRoot/../..")
if (!$env:SV_BENCH_ROOT) { throw 'Authorized external SV_BENCH_ROOT required' }
$clips = (Resolve-Path -LiteralPath "$env:SV_BENCH_ROOT/infrastructure/bench-clips").Path
$fixtures = @{
    'refs.jsonl' = '392AED57FA2F0D0EBDC268AC33A76B53C9E30994C65495080CA99890CD4F3FB3'
    'hi/hi_in_0.wav' = '217F3ABBD8E9CD3767D6E8B87D49FBF82421FC920A103DE026B4586D7E644DC5'
    'en/en_us_0.wav' = '33ACA50159EC2E3CBCC894EB26FAA916D6BADB1B49FB75994973561540A7F012'
}
foreach ($fixture in $fixtures.Keys) {
    if ((Get-FileHash -LiteralPath "$clips/$fixture").Hash -ne $fixtures[$fixture]) {
        throw 'Unexpected archive revision'
    }
}
@'
import asyncio, contextlib, io, json, resource, os, hashlib
from pathlib import Path
from argparse import Namespace
from scripts.phase4_typical_baseline import run
os.umask(0o077)
model = Path('/weights')
with (model/'model.bin').open('rb') as f:
    if hashlib.file_digest(f,'sha256').hexdigest() != '3fb5c3cf40b41940d9a8a75a90ff4659395580d7926181c8aa49d771e30695eb':
        raise ValueError('unexpected weights')
for i in range(2):
    out = Path('/tmp')/str(i)
    with contextlib.redirect_stdout(io.StringIO()) as log:
        asyncio.run(run(Namespace(model=model,output=out,languages=['hi','en'],max_samples=2,timeout_s=90)))
    data=json.loads(log.getvalue())
    print('Engineering only',json.loads((out/'summary.json').read_text())['local_subset_version'],data['model_load_latency_s'],resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    for arm in ['original','normalized']:
        r=data[arm]
        print(arm,r['attempted'],r['successful'],r['metrics']['normalized_wer'],r['asr_latency_s'],r['mean_real_time_factor'])
        if r['successful']!=2: raise ValueError('incomplete run')
'@ | docker run -i --rm --pull never --network none --read-only --tmpfs /tmp:mode=1777,size=128m --cpus 3 --memory 4g -e OMP_NUM_THREADS=3 -e LOCAL_ASR_COMPUTE=int8 -e HF_HUB_OFFLINE=1 -e PYTHONDONTWRITEBYTECODE=1 -v "${PWD}/backend/app:/bench/backend/app:ro" -v "${PWD}/backend/scripts:/bench/backend/scripts:ro" -v "${PWD}/docs/v3/datasets.registry.json:/bench/docs/v3/datasets.registry.json:ro" -e SV_BENCH_ROOT=/private -v "${clips}:/private/infrastructure/bench-clips:ro" -v "${PWD}/models/whisper-small-hindi-ct2:/weights:ro" -w /bench/backend --entrypoint python sha256:3798f6b64a6544676663dc2c6b2f947cae7ab5cd6b9ea72bd5afeb858b200335 -
if ($LASTEXITCODE) { throw 'Engineering probe failed' }
