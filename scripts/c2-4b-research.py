#!/usr/bin/env python3
"""Private C2.4b contact sheets, research admission, and full-gallery offline replay."""
import argparse
import json
import os
import resource
import shutil
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

from external_dataset import HISTORICAL, REVIEWS, digest, identifier, is_digest, require, write_new

sys.path.insert(0, str(Path(__file__).resolve().parent / 'copy-research'))
from candidates import read_run, score_plan
from fixtures import fixture_bytes
from quality import label_collisions
from study import CUTOFFS, PAYLOADS, PROTOCOL as STUDY_PROTOCOL, SOURCE, build_results, render, validate_cohort

SHEET = 'dokslifernia/c2-4b-screening-packet-v1'
ADMISSION = 'dokslifernia/c2-4b-research-admission-v1'
PLAN = 'dokslifernia/c2-4b-research-plan-v1'
METHODS = ('phash', 'luma', 'rgb', 'dct', 'haar-v1')
SOURCES = ('usda', 'usgs', 'commons', 'smithsonian', 'gbif', 'nasa', 'loc', 'aic', 'met')
PROTOCOL_PATH = Path('docs/evidence/c2-4b/protocol.md')
PROTOCOL = {key: STUDY_PROTOCOL[key] for key in ('raw_cap', 'cutoff_cap', 'warm_seed', 'warm_per_cell_side')}
PROTOCOL.update(version='c2-4b/1', methods=list(METHODS), fixed_cutoffs=CUTOFFS, luma_cutoff=None)
REPLAY_SOURCE = (*SOURCE, 'scripts/c2-4b-acquire.py', 'scripts/c2-4b-research.py', str(PROTOCOL_PATH))
ROLES = ('gallery', 'calibration-positive', 'calibration-negative', 'evaluation-positive', 'evaluation-negative')
MAX_INPUT = 1024**3
MAX_RENDER = 2 * 1024**3
MAX_STORAGE = 4 * 1024**3  # Combined staged originals and transient rendered queries.
MAX_QUERY_BATCH = 256  # Also leaves enough headroom for the existing 2 GiB render cap.
MAX_QUERY_SOURCES = 1024
MEDIA_TYPES = ('photograph', 'digitized-artwork', 'remote-sensing', 'digitized-document')
SAMPLING = 'c2-4b-source-stratum-v1'
STRATUM_NAMES = {'architecture-and-infrastructure': 'architecture-infrastructure',
                 'wildlife-and-botany': 'wildlife-botany'}


def read(path, cap=32 * 1024**2):
    with path.open('rb') as stream:
        raw = stream.read(cap + 1)
    require(len(raw) <= cap, f'private manifest too large: {path.name}')
    return json.loads(raw), digest(raw)


def private(root):
    root = root.resolve(strict=True)
    require(root.is_dir() and root.stat().st_mode & 0o077 == 0, 'use a private directory (0700)')
    return root


def receipt(root, path):
    row, sha = read(path, 32 * 1024)
    require(path.name == digest(row['id'].encode()) + '.json' and row['source'] in SOURCES,
            'unexpected receipt identity')
    return dict(row, receipt_sha256=sha)


def private_capture_metadata(image):
    exif = image.getexif()
    device = exif.get_ifd(34665)
    gps = exif.get_ifd(34853)
    return bool({1, 2, 3, 4} & gps.keys()) or any(exif.get(tag) or device.get(tag) for tag in (42033, 42037))


def sheet(root, output, limit, previous):
    from PIL import Image, ImageDraw, ImageOps

    resource.setrlimit(resource.RLIMIT_AS, (768 * 1024**2, 768 * 1024**2))
    Image.MAX_IMAGE_PIXELS = 6_000_000
    root = private(root)
    seen = set()
    for prior in previous:
        packet, _ = read(prior)
        require(packet['schema'] == SHEET, 'expected an earlier screening packet')
        seen.update(row['id'] for row in packet['items'])
    rows = [receipt(root, path) for path in sorted((root / 'receipts').glob('*.json'))]
    rows = sorted((r for r in rows if r['state'] == 'awaiting-content-screen' and r['id'] not in seen),
                  key=lambda r: (r['source'], r['stratum'], r['captured_utc'], r['id']))[:limit]
    require(rows, 'no unissued review renditions')
    output.mkdir(mode=0o700)
    canvas = Image.new('RGB', (1100, ((len(rows) + 3) // 4) * 218), 'white')
    labels = ImageDraw.Draw(canvas)
    for i, row in enumerate(rows):
        x, y = (i % 4) * 275, (i // 4) * 218
        raw = fixture_bytes(root, row)
        require(len(raw) == row['bytes'], 'rendition length changed')
        try:
            with Image.open(root / row['file'], formats=['JPEG', 'PNG']) as original:
                require(original.format.lower() == row['format'] and max(original.size) <= 4096
                        and original.width * original.height <= 6_000_000,
                        'format or dimensions exceed research limits')
                row['private_capture_metadata'] = private_capture_metadata(original)
                image = ImageOps.exif_transpose(original).convert('RGB')
            row['dimensions'] = list(image.size)
            row['raster_sha256'] = digest(json.dumps(image.size).encode() + image.tobytes())
            image.thumbnail((272, 190))
            canvas.paste(image, (x + (272 - image.width) // 2, y))
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            row['probe_error'] = str(error)
        if row.get('private_capture_metadata'):
            labels.text((x + 3, y + 175), 'EXIF location or serial present', fill='red')
        labels.text((x + 3, y + 191), f"{i + 1:02}  {row['id'][:33]}", fill='black')
        labels.text((x + 3, y + 204), row['stratum'][:35], fill='black')
    image_path = output / 'screen.png'
    canvas.save(image_path)
    write_new(output / 'packet.json', {'schema': SHEET, 'screen_sha256': digest(image_path.read_bytes()),
                                        'items': rows})


def https(url):
    parsed = urlsplit(url)
    return parsed.scheme == 'https' and parsed.hostname and not parsed.username and not parsed.password


def admit(root, packet_path, decisions_path, output):
    root = private(root)
    packet, packet_sha = read(packet_path)
    decisions, decisions_sha = read(decisions_path)
    items = packet['items']
    require(packet['schema'] == SHEET and 1 <= len(items) <= 1000
            and digest((packet_path.parent / 'screen.png').read_bytes()) == packet['screen_sha256']
            and decisions['packet_sha256'] == packet_sha, 'screening evidence changed')
    require(len(decisions['items']) == len(items), 'record a disposition for each issued item')
    require(isinstance(decisions['method'], str) and decisions['method'].strip(), 'missing screening method')
    admitted, dispositions = [], []
    for row, decision in zip(items, decisions['items'], strict=True):
        fields = ('id', 'sha256', 'raster_sha256', 'dimensions')
        require(all(decision.get(key) == row.get(key) for key in ('id', 'sha256'))
                and decision['state'] in ('excluded', 'research-eligible') and decision['observation'].strip(),
                'missing exact-rendition screening decision')
        dispositions.append(decision)
        if decision['state'] == 'excluded':
            continue
        saved = receipt(root, root / 'receipts' / (digest(row['id'].encode()) + '.json'))
        require(all(row.get(key) == value for key, value in saved.items())
                and 'probe_error' not in row and not row.get('private_capture_metadata')
                and all(row.get(key) for key in fields), 'unbound or excluded screened rendition')
        for key in ('item_snapshot_sha256', 'policy_sha256'):
            sha = row[key]
            require(is_digest(sha) and digest((root / 'snapshots' / sha).read_bytes()) == sha,
                    'missing or changed rights snapshot')
        require(all(key not in decision for key in ('rights_reviewed', 'non_person_approved',
                    'non_biometric_reviewed', 'review_reference')) and identifier(decision['family'])
                and decision['family_basis'].strip() and decision['media_type'] in MEDIA_TYPES
                and row['state'] == 'awaiting-content-screen' and row['license'] in ('CC0', 'Public Domain')
                and row['credit'].strip() and row['rights_basis'].strip()
                and all(https(row[key]) for key in ('source_page', 'rights_url', 'rendition_url', 'policy_url')),
                'missing research-only rights, rendition or family evidence')
        admitted.append(dict(row, state='research-eligible', family=decision['family'],
                             family_basis=decision['family_basis'], media_type=decision['media_type'],
                             stratum=STRATUM_NAMES.get(row['stratum'], row['stratum']),
                             copy_relation='original', screening_observation=decision['observation']))
    require(sum(row['bytes'] for row in items) <= MAX_INPUT, 'screening batch byte cap exceeded')
    write_new(output, dict(schema=ADMISSION, packet_sha256=packet_sha, decision_sha256=decisions_sha,
                           screening_method=decisions['method'], dispositions=dispositions, items=admitted))


def collect(admissions):
    items, bindings = [], []
    prior = {item['sha256'] for name in HISTORICAL for item in read(REVIEWS / name)[0]['items']}
    keys = set()
    byte_digests = set(prior)
    for path in admissions:
        batch, sha = read(path)
        require(batch.get('schema') == ADMISSION and is_digest(batch.get('packet_sha256'))
                and is_digest(batch.get('decision_sha256')) and batch['screening_method'].strip()
                and len(batch['dispositions']) <= 1000 and len(batch['items']) <= len(batch['dispositions'])
                and sum(r['bytes'] for r in batch['items']) <= MAX_INPUT,
                'expected a bounded research-only admission batch')
        bindings.append(sha)
        for row in batch['items']:
            require(row['state'] == 'research-eligible' and row['source'] in SOURCES
                    and row['copy_relation'] == 'original' and row['media_type'] in MEDIA_TYPES
                    and row['screening_observation'].strip() and row['family_basis'].strip()
                    and row['rights_basis'].strip() and row['credit'].strip()
                    and not {'rights_reviewed', 'non_person_approved', 'non_biometric_reviewed',
                             'review_reference'}.intersection(row)
                    and row['license'] in ('Public Domain', 'CC0')
                    and all(https(row[k]) for k in ('source_page', 'rights_url', 'rendition_url', 'policy_url'))
                    and all(identifier(row[k]) for k in ('family', 'source', 'stratum'))
                    and all(is_digest(row[k]) for k in ('sha256', 'raster_sha256', 'receipt_sha256',
                                                        'item_snapshot_sha256', 'policy_sha256'))
                    and row['format'] in ('jpeg', 'png') and 0 < row['bytes'] <= 10 * 1024**2
                    and row['file'] == f"pending/{row['sha256']}.{row['format']}",
                    'incomplete research admission')
            row_digests = {row['sha256'], row.get('original_sha256') or row['sha256']}
            require(all(is_digest(value) for value in row_digests) and not row_digests & byte_digests,
                    'duplicate original or rendition bytes, including the historical pilot')
            byte_digests.update(row_digests)
            for key in ('id', 'family', 'raster_sha256', 'rendition_id'):
                value = (row['source'], row[key]) if key == 'rendition_id' else row[key]
                require((key, value) not in keys, f'global duplicate {key}: {value}')
                keys.add((key, value))
            items.append(row)
    return items, bindings


def assign(admissions, output):
    items, _ = collect(admissions)
    cells = defaultdict(list)
    for row in items:
        cells[row['source'], row['stratum']].append(row['id'])
    assignments = {}
    for ids in cells.values():
        ids.sort(key=lambda id_: digest(f'{SAMPLING}:{id_}'.encode()))
        size = len(ids)
        calibration = max(1, size // 12) if size >= 4 else 0
        negatives = max(1, size // 3) if size >= 4 else 0
        positives = min(negatives, size - 2 * calibration - negatives)
        for role, count in (('calibration-positive', calibration), ('calibration-negative', calibration),
                            ('evaluation-negative', negatives), ('evaluation-positive', positives),
                            ('gallery', size - 2 * calibration - negatives - positives)):
            subset, ids = ids[:count], ids[count:]
            assignments.update(dict.fromkeys(subset, role))
    write_new(output, dict(sampling=SAMPLING, assignments=dict(sorted(assignments.items()))))


def validate(plan):
    require(plan.get('schema') == PLAN and plan['protocol'] == PROTOCOL
            and plan['protocol_sha256'] == digest(PROTOCOL_PATH.read_bytes())
            and plan['reporting_methods'] == list(METHODS), 'expected frozen research-only plan')
    corpus = plan['corpora']['research']
    require(set(plan['corpora']) == {'research'} and corpus['index'] and corpus['queries'], 'missing gallery or queries')
    require(len({r['work'] for r in corpus['index']}) == len(corpus['index']), 'repeated gallery family')
    gallery = {r['work']: r['sha256'] for r in corpus['index']}
    queries = corpus['queries']
    works = {}
    start = 0
    require(len({q['id'] for q in queries}) == len(queries), 'query IDs repeat')
    for batch in corpus['query_batches']:
        count = batch['queries']
        subset = queries[start:start + count]
        validate_cohort({'index': corpus['index'], 'queries': subset})
        require(0 < batch['sources'] <= MAX_QUERY_BATCH and count == len(subset)
                and len({r['work'] for r in subset}) == batch['sources'], 'invalid query batch')
        for q in subset:
            require(q['cohort'] in ('calibration', 'evaluation')
                    and gallery.get(q['work']) == q['expected'], 'leaked family or invalid target')
            require(works.setdefault(q['work'], (q['cohort'], start)) == (q['cohort'], start),
                    'family crosses query panels or batches')
        start += count
    require(start == len(queries) and len(works) <= MAX_QUERY_SOURCES, 'unreconciled query sources')
    for name in ('calibration', 'evaluation'):
        positive = {(r['source'], r['stratum']) for r in queries if r['cohort'] == name and r['expected']}
        negative = {(r['source'], r['stratum']) for r in queries if r['cohort'] == name and not r['expected']}
        require(positive and positive == negative, f'{name} requires matched source/stratum sides')


def freeze(root, admissions, roles_path, stage, benchmark):
    root = private(root)
    rows, bindings = collect(admissions)
    roles, roles_sha = read(roles_path)
    require(identifier(roles['sampling']) and set(roles['assignments']) == {r['id'] for r in rows},
            'role allocation must account for all eligible records')
    sources = []
    for row in sorted(rows, key=lambda r: r['id']):
        role = roles['assignments'][row['id']]
        require(role in ROLES, 'invalid research role')
        sources.append(dict(row, role=role))
    gallery = [r for r in sources if not r['role'].endswith('-negative')]
    queries = [r for r in sources if r['role'] != 'gallery']
    require(1 <= len(gallery) <= 10_000 and 1 <= len(queries) <= MAX_QUERY_SOURCES,
            'gallery or panel exceeds research capacity')
    input_bytes = sum(r['bytes'] for r in sources)
    require(input_bytes <= MAX_STORAGE and shutil.disk_usage(stage.parent).free >= input_bytes,
            'aggregate reviewed-input space exceeded')
    for panel in ('calibration', 'evaluation'):
        cells = {
            side: {(r['source'], r['stratum']) for r in queries if r['role'] == f'{panel}-{side}'}
            for side in ('positive', 'negative')
        }
        require(cells['positive'] and cells['positive'] == cells['negative'],
                f'{panel} requires matched source/stratum sides')
    require(not stage.exists(), 'freeze to a fresh private stage')
    base = stage / 'research'
    (base / 'files').mkdir(parents=True, mode=0o700)
    gallery_rows, panel_rows = [], []
    from subprocess import run
    for i, row in enumerate(sources):
        data = fixture_bytes(root, row)
        require(len(data) == row['bytes'], 'exact screened byte count changed')
        file = f"files/{row['sha256']}.{row['format']}"
        probe = run([benchmark, 'probe-copy-rendition', root, row['file'], row['sha256']],
                    capture_output=True, check=True, text=True, timeout=15)
        require(json.loads(probe.stdout) == dict(width=row['dimensions'][0], height=row['dimensions'][1],
                                               format=row['format'], bytes=row['bytes']), 'bounded decoder mismatch')
        (base / file).write_bytes(data)
        spec = dict(id=f'r{i:05d}', file=file, sha256=row['sha256'], bytes=len(data),
                    work=row['family'], source=row['source'], stratum=row['stratum'],
                    media_type=row['media_type'])
        if not row['role'].endswith('-negative'):
            gallery_rows.append(spec)
        if row['role'] != 'gallery':
            panel, side = row['role'].split('-')
            panel_rows.append(dict(spec, cohort=panel, expected=row['sha256'] if side == 'positive' else None))
    batches, all_queries = [], []
    rendered_bytes = 0
    for start in range(0, len(panel_rows), MAX_QUERY_BATCH):
        batch = panel_rows[start:start + MAX_QUERY_BATCH]
        require(sum(row['bytes'] for row in batch) <= MAX_INPUT, 'query input byte cap exceeded')
        name = f'batch-{len(batches):02d}'
        local = base / name
        (local / 'files').mkdir(parents=True)
        for row in batch:
            (local / row['file']).hardlink_to(base / row['file'])
        reserve = min(MAX_RENDER, len(batch) * 8 * 1024**2)
        require(shutil.disk_usage(base).free >= reserve and input_bytes + rendered_bytes + reserve <= MAX_STORAGE,
                'insufficient working space for another render batch')
        observations = render(local, benchmark, {row['id']: row for row in batch}, 'approved')
        count = observations['rendered_bytes']
        rendered_bytes += count
        require(count <= MAX_RENDER and input_bytes + rendered_bytes <= MAX_STORAGE, 'rendered output cap exceeded')
        all_queries.extend(dict(q, file=f"{name}/{q['file']}") for q in observations['queries'])
        batches.append(dict(sources=len(batch), queries=len(observations['queries']), rendered_bytes=count,
                            render_manifest_sha256=observations['render_manifest_sha256']))
    label_collisions(all_queries)
    corpus = dict(index=sorted(gallery_rows, key=lambda row: row['sha256']), queries=all_queries,
                  query_batches=batches, index_image_bytes=sum(r['bytes'] for r in gallery_rows))
    plan = dict(schema=PLAN, protocol=PROTOCOL, reporting_methods=list(METHODS), corpora={'research': corpus},
                protocol_sha256=digest(PROTOCOL_PATH.read_bytes()),
                admission_sha256=bindings, roles_sha256=roles_sha, sampling=roles['sampling'])
    validate(plan)
    write_new(stage / 'plan.json', plan)


def summarize(plan, sha, folder):
    collected, identity, runs = {}, None, {}
    for method in METHODS:
        if not (folder / method).exists():
            continue
        run, rows = read_run(folder / method, method, plan, (), PROTOCOL, plan_sha=sha,
                             source=REPLAY_SOURCE, payloads=PAYLOADS)
        build = (run['checkout_head'], run['benchmark_sha256'], run['source_sha256'])
        require(identity is None or identity == build, 'methods used different checkout or binary')
        identity = build
        runs[method], collected[method] = run, rows
    require({'phash', 'luma'}.issubset(collected), 'pHash and luma runs required')
    write_new(folder / 'summary.json', dict(schema=PLAN, plan_sha256=sha, luma_calibration=None,
              reports=build_results(plan, collected, CUTOFFS), runs=runs))


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_subparsers(dest='command', required=True)
    packet = command.add_parser('screen')
    packet.add_argument('root', type=Path)
    packet.add_argument('output', type=Path)
    packet.add_argument('--previous', type=Path, action='append', default=[])
    packet.add_argument('--limit', type=int, default=24)
    admission = command.add_parser('admit')
    for name in ('root', 'packet', 'decisions', 'output'):
        admission.add_argument(name, type=Path)
    assignment = command.add_parser('assign')
    assignment.add_argument('output', type=Path)
    assignment.add_argument('admissions', type=Path, nargs='+')
    freezing = command.add_parser('freeze')
    for name in ('root', 'roles', 'stage', 'benchmark'):
        freezing.add_argument(name, type=Path)
    freezing.add_argument('admissions', type=Path, nargs='+')
    scoring = command.add_parser('run')
    scoring.add_argument('stage', type=Path)
    scoring.add_argument('output', type=Path)
    scoring.add_argument('benchmark', type=Path)
    scoring.add_argument('method', choices=METHODS)
    summary = command.add_parser('summarize')
    summary.add_argument('stage', type=Path)
    summary.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.command == 'screen':
        require(1 <= args.limit <= 24, 'issue at most 24 renditions per sheet')
        sheet(args.root, args.output, args.limit, args.previous)
    elif args.command == 'admit':
        admit(args.root, args.packet, args.decisions, args.output)
    elif args.command == 'assign':
        assign(args.admissions, args.output)
    elif args.command == 'freeze':
        freeze(args.root, args.admissions, args.roles, args.stage, args.benchmark.resolve(strict=True))
    else:
        plan, sha = read(args.stage / 'plan.json')
        validate(plan)
        if args.command == 'summarize':
            summarize(plan, sha, args.output)
        else:
            return score_plan(args.stage, args.output / args.method, args.method,
                              args.benchmark, PROTOCOL, plan, sha, REPLAY_SOURCE)
    return 0


if __name__ == '__main__':
    sys.exit(main())
