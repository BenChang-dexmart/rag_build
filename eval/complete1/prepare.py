"""Extract only approved runtime assets from the original DEMO pack; verify every byte."""
import hashlib
import json
from pathlib import Path
import tarfile

HERE = Path(__file__).resolve().parent
PACK = Path('/data/Dexmart/rag-post/gpu_job/mvp3_job_demo_2997be4.tgz')
RUNTIME = HERE / 'runtime'


def selected(name):
    p = Path(name)
    return (len(p.parts) == 1 and p.suffix == '.py'
            or name in {'demo/server.py', 'eval/benchmark.py', 'eval/bv2.py',
                        'eval/results/GPU1_freeze.json', 'terminology.json', 'short_refs.json',
                        'product_registry.json', 'corpus.json', 'demo_manifest.json',
                        'index/lookup_v3.jsonl'}
            or name.startswith('mvp4_prompts/') and p.suffix == '.txt'
            or name.startswith('corpus_v3/') and p.suffix in {'.md', '.json'}
            or name in {'index_mvp3/chunks.jsonl', 'index_mvp3/blocks.jsonl', 'index_mvp3/report.json',
                        'index_mvp3/embeddings/bge-m3/meta.json'})


def main():
    with tarfile.open(PACK) as archive:
        manifest = json.load(archive.extractfile('demo_manifest.json'))
        checked = {}
        for member in archive.getmembers():
            if not member.isfile() or not selected(member.name):
                continue
            name = member.name
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            data = archive.extractfile(member).read()
            digest = hashlib.sha256(data).hexdigest()
            if name != 'demo_manifest.json':
                assert manifest['files'][name] == digest, name
            dest = RUNTIME / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            checked[name] = digest
    chunks = RUNTIME / 'index_mvp3/chunks.jsonl'
    proof = {'pack': str(PACK), 'pack_sha256': hashlib.sha256(PACK.read_bytes()).hexdigest(),
             'revision': manifest['revision'], 'manifest_index': manifest['index'],
             'service_environment': manifest['service_environment'], 'extracted_files': checked,
             'chunk_count': len(chunks.read_text().splitlines()),
             'chunks_sha256': hashlib.sha256(chunks.read_bytes()).hexdigest()}
    assert proof['chunks_sha256'] == manifest['index']['reference_chunks_sha256']
    root = HERE.parent.parent
    host = json.loads((root / 'gpu_job/demo_2997be4/index_proof.json').read_text())
    assert proof['chunks_sha256'] == host['reference_chunks_sha256'] == host['candidate_chunks_sha256']
    (HERE / 'host_index_proof.json').write_text(json.dumps(host, indent=2) + '\n')
    service = PACK.parent / 'demo_2997be4/service-environment.txt'
    (HERE / 'host_service_environment.txt').write_text(service.read_text())
    current = root / 'index_mvp3/chunks.jsonl'
    proof['current_index'] = {'chunks': len(current.read_text().splitlines()),
                              'sha256': hashlib.sha256(current.read_bytes()).hexdigest()}
    (HERE / 'provenance.json').write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps({k: v for k, v in proof.items() if k != 'extracted_files'}, indent=2))


if __name__ == '__main__':
    main()
