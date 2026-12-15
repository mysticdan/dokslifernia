#!/usr/bin/env python3
"""Private C2.4b contact sheets, research admission, and full-gallery offline replay."""
import argparse
import json
import os
import re
import resource
import shutil
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from urllib.parse import urlsplit

from external_dataset import HISTORICAL, REVIEWS, digest, identifier, is_digest, require, write_new

sys.path.insert(0, str(Path(__file__).resolve().parent / 'copy-research'))
from candidates import read_run, score_plan
from fixtures import fixture_bytes
from quality import label_collisions
from study import CUTOFFS, KINDS, PAYLOADS, PROTOCOL as STUDY_PROTOCOL, SOURCE, build_results, render, validate_cohort

SHEET = 'dokslifernia/c2-4b-screening-packet-v1'
ADMISSION = 'dokslifernia/c2-4b-research-admission-v1'
CURATED = 'dokslifernia/c2-4b-curated-selection-v1'
PLAN = 'dokslifernia/c2-4b-research-plan-v1'
METHODS = ('phash', 'luma', 'rgb', 'dct', 'haar-v1')
SOURCES = ('usda', 'usgs', 'commons', 'smithsonian', 'gbif', 'nasa', 'loc', 'aic', 'met', 'nps', 'google',
           'plantvillage', 'fruits-360', 'amazon', 'inaturalist', 'cma')
PROTOCOL_PATH = Path('docs/evidence/c2-4b/protocol.md')
PROFILE_PATH = Path('datasets/general-research-profile-v1.json')
COMPOSITION_FIELDS = ('collection', 'collection_url', 'subcategory', 'dimensions', 'native_dimensions',
                      'resolution_basis', 'ground_camera', 'source_page', 'rendition_url')
ATTRIBUTION_FIELDS = ('license', 'rights_url', 'credit', 'attribution_notices', 'source_changes',
                      'adaptation_rights_url', 'title', 'rights_basis', 'policy_url',
                      'item_snapshot_sha256', 'policy_sha256')
PROTOCOL = {key: STUDY_PROTOCOL[key] for key in ('raw_cap', 'cutoff_cap', 'warm_seed', 'warm_per_cell_side')}
PROTOCOL.update(version='c2-4b/1', methods=list(METHODS), fixed_cutoffs=CUTOFFS, luma_cutoff=None)
REPLAY_SOURCE = (*SOURCE, 'scripts/c2-4b-acquire.py', 'scripts/c2-4b-research.py', str(PROTOCOL_PATH))
GENERAL_REPLAY_SOURCE = (*REPLAY_SOURCE, str(PROFILE_PATH))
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


def inspect_rendition(root, row):
    from PIL import Image, ImageOps

    data = fixture_bytes(root, row)
    require(len(data) == row['bytes'], 'rendition length changed')
    with Image.open(root / row['file'], formats=['JPEG', 'PNG']) as original:
        require(original.format.lower() == row['format'] and max(original.size) <= 4096
                and original.width * original.height <= 6_000_000, 'format or dimensions exceed research limits')
        row['private_capture_metadata'] = private_capture_metadata(original)
        image = ImageOps.exif_transpose(original).convert('RGB')
    row['dimensions'] = list(image.size)
    row['raster_sha256'] = digest(json.dumps(image.size).encode() + image.tobytes())
    return image


def sheet(root, output, limit, previous):
    from PIL import Image, ImageDraw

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
        try:
            image = inspect_rendition(root, row)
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
    if not isinstance(url, str):
        return False
    parsed = urlsplit(url)
    return parsed.scheme == 'https' and parsed.hostname and not parsed.username and not parsed.password


def research_rights(row):
    if not (all(isinstance(row.get(key), str) and row[key].strip() for key in ('credit', 'rights_basis'))
            and all(https(row.get(key)) for key in ('source_page', 'rights_url', 'rendition_url', 'policy_url'))):
        return False
    license_ = row.get('license')
    if license_ in ('CC0', 'Public Domain'):
        return True
    if not isinstance(license_, str):
        return False
    match = re.fullmatch(r'CC (BY|BY-SA) (2\.0|2\.5|3\.0|4\.0)', license_)
    if not match:
        return False
    expected = f'https://creativecommons.org/licenses/{match[1].lower()}/{match[2]}/'
    notices = row.get('attribution_notices')
    changes = row.get('source_changes')
    return (row['rights_url'] == row.get('adaptation_rights_url') == expected
            and isinstance(notices, list) and all(isinstance(note, str) and note.strip() for note in notices)
            and isinstance(changes, str) and bool(changes.strip()))


def check_snapshots(root, row):
    for key in ('item_snapshot_sha256', 'policy_sha256'):
        sha = row[key]
        require(is_digest(sha) and digest((root / 'snapshots' / sha).read_bytes()) == sha,
                'missing or changed rights snapshot')


def admitted_row(root, row, decision):
    check_snapshots(root, row)
    require(all(key not in decision for key in ('rights_reviewed', 'non_person_approved',
                'non_biometric_reviewed', 'review_reference')) and identifier(decision['family'])
            and decision['family_basis'].strip() and decision['media_type'] in MEDIA_TYPES
            and row['state'] == 'awaiting-content-screen' and research_rights(row),
            'missing research-only rights, rendition or family evidence')
    return dict(row, state='research-eligible', family=decision['family'],
                family_basis=decision['family_basis'], media_type=decision['media_type'],
                stratum=STRATUM_NAMES.get(row['stratum'], row['stratum']),
                copy_relation='original', screening_observation=decision['observation'])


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
        admitted.append(admitted_row(root, row, decision))
    require(sum(row['bytes'] for row in items) <= MAX_INPUT, 'screening batch byte cap exceeded')
    write_new(output, dict(schema=ADMISSION, packet_sha256=packet_sha, decision_sha256=decisions_sha,
                           screening_method=decisions['method'], dispositions=dispositions, items=admitted))


def admit_curated(root, selection_path, output):
    from PIL import Image

    resource.setrlimit(resource.RLIMIT_AS, (768 * 1024**2, 768 * 1024**2))
    Image.MAX_IMAGE_PIXELS = 6_000_000
    root = private(root)
    selected, sha = read(selection_path)
    decisions = selected['items']
    require(selected['schema'] == CURATED and 1 <= len(decisions) <= 1000
            and selected['method'].strip(), 'expected a bounded curated selection with documented curation')
    rows = [receipt(root, root / 'receipts' / (digest(d['id'].encode()) + '.json')) for d in decisions]
    require(len({r['id'] for r in rows}) == len(rows) and all(0 < r['bytes'] <= 10 * 1024**2 for r in rows)
            and sum(r['bytes'] for r in rows) <= MAX_INPUT, 'duplicate or oversized curated selection')
    admitted, dispositions = [], []
    for row, decision in zip(rows, decisions, strict=True):
        require((row['id'], row['sha256']) == (decision['id'], decision['sha256'])
                and decision['observation'].strip(), 'curated selection is not bound to the exact rendition')
        try:
            inspect_rendition(root, row)
            require(not row['private_capture_metadata'], 'private capture metadata')
            require(min(row['dimensions']) >= 256, 'short axis below 256 pixels')
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            dispositions.append(dict(decision, state='excluded', observation=str(error)))
            continue
        dispositions.append(dict(decision, state='research-eligible'))
        admitted.append(admitted_row(root, row, decision))
    write_new(output, dict(schema=ADMISSION, packet_sha256=sha, decision_sha256=sha,
                          screening_method=selected['method'], dispositions=dispositions, items=admitted))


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
                    and not {'rights_reviewed', 'non_person_approved', 'non_biometric_reviewed',
                             'review_reference'}.intersection(row)
                    and research_rights(row)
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


def composition(rows, profile, profile_sha):
    taxonomy = {c['id']: set(c['subcategories']) for c in profile['categories']}
    categories, providers, collections, media, dimensions, native_sizes = (Counter() for _ in range(6))
    subcategories, panels = defaultdict(Counter), defaultdict(Counter)
    collection_ids, collection_urls = {}, {}
    issues, ground, indexed = [], 0, 0
    for row in rows:
        category, subcategory = row['stratum'], row.get('subcategory')
        collection, url = row.get('collection'), row.get('collection_url')
        rendition_urls = [row.get(key) for key in ('source_page', 'rendition_url')]
        source, kind = row['source'], row['media_type']
        size, native = row.get('dimensions'), row.get('native_dimensions')
        role = row['role']
        issues_at_start = len(issues)
        for ok, reason in (
            (category in taxonomy and subcategory in taxonomy[category], 'category or subcategory'),
            (identifier(collection) and https(url), 'collection provenance'),
            (all(https(link) for link in rendition_urls), 'source or rendition provenance'),
            (kind in ('photograph', 'digitized-artwork') and kind not in profile['exclude_media']
             and not any(urlsplit(link).hostname == 'epic.gsfc.nasa.gov' for link in rendition_urls if https(link))
             and not row['work'].startswith('nasa-dscovr-'), 'excluded medium or NASA EPIC'),
            (row.get('ground_camera') is (kind == 'photograph'), 'ground-camera classification'),
            (all(isinstance(pair, list) and len(pair) == 2
                 and all(type(n) is int and n >= profile['min_original_short_axis_px'] for n in pair)
                 for pair in (size, native))
             and all(a <= b for a, b in zip(sorted(size), sorted(native)))
             and isinstance(row.get('resolution_basis'), str) and row['resolution_basis'].strip(),
             'native short axis or resolution evidence'),
        ):
            if not ok:
                issues.append(f"{row['id']}: {reason}")
        if len(issues) != issues_at_start:
            continue
        if (collection_ids.setdefault((source, collection), url) != url
                or collection_urls.setdefault((source, url), collection) != collection):
            issues.append(f"{row['id']}: inconsistent collection identity")
            continue
        if role != 'gallery':
            panels[role][category] += 1
        if role.endswith('-negative'):
            continue
        indexed += 1
        categories[category] += 1
        subcategories[category][subcategory] += 1
        providers[source] += 1
        collections[f'{source}/{collection}'] += 1
        media[kind] += 1
        dimensions[f'{size[0]}x{size[1]}'] += 1
        native_sizes[f'{native[0]}x{native[1]}'] += 1
        ground += row['ground_camera']

    def check(ok, message):
        if not ok:
            issues.append(message)

    invalid_rows = len(issues)
    balance, max_fraction = {}, Fraction(str(profile['max_subcategory_fraction_of_category']))
    for category in taxonomy:
        count = categories[category]
        balance[category] = {'count': count, 'target': profile['category_target'],
                             'subcategories': dict(subcategories[category])}
        check(profile['category_min'] <= count <= profile['category_max'],
              f'{category}: {count} gallery items outside category range')
        qualifying = sum(n >= profile['min_items_per_qualifying_subcategory']
                         for n in subcategories[category].values())
        check(qualifying >= profile['min_subcategories_per_category'],
              f'{category}: {qualifying} qualifying subcategories')
        for subcategory, n in subcategories[category].items():
            check(n <= count * max_fraction,
                  f'{category}/{subcategory}: {n}/{count} exceeds subcategory cap')
        for role in ROLES[1:]:
            panel, side = role.split('-')
            check(panels[role][category] >= profile[f'{panel}_min_{side}_families_per_category'],
                  f'{category}: {panels[role][category]} {role} families')
    check(indexed == profile['gallery_count'], f'{indexed} eligible gallery items')
    check(ground >= profile['min_ground_photographs'], f'{ground} ground photographs')
    check(len(providers) >= profile['min_distinct_providers'], f'{len(providers)} distinct providers')
    check(len(collections) >= profile['min_distinct_collections'], f'{len(collections)} distinct collections')
    for counts, key in ((providers, 'max_provider_items'), (collections, 'max_collection_items')):
        for name, count in counts.items():
            check(count <= profile[key], f'{name}: {count} exceeds {key}')
    for side in ('positive', 'negative'):
        count = sum(panels[f'evaluation-{side}'].values())
        check(count >= profile[f'evaluation_min_{side}_families_per_cell'],
              f'{count} distinct evaluation {side} families')
    return dict(profile_sha256=profile_sha, passed=not issues, issues=issues, item_validation_errors=invalid_rows,
                eligible_gallery=indexed,
                ground_photographs=ground, categories=balance, providers=dict(providers),
                collections=dict(collections), media=dict(media), selected_dimensions=dict(dimensions),
                native_dimensions=dict(native_sizes),
                panel_categories={role: dict(panels[role]) for role in ROLES[1:]})


def read_profile():
    profile, sha = read(PROFILE_PATH)
    require(profile['schema'] == 'dokslifernia/general-research-profile-v1', 'unexpected gallery profile')
    return profile, sha


def require_composition_scope(report, profile, partial):
    require(not report['item_validation_errors'], 'composition contains ineligible originals')
    require(report['passed'] != partial, 'allocation does not match the selected scope; use check-composition for details')
    if partial:
        require(0 < report['eligible_gallery'] < profile['gallery_count'],
                'partial comparison requires a smaller eligible gallery')


def verify_rendition(root, row, benchmark):
    from subprocess import run

    data = fixture_bytes(root, row)
    require(len(data) == row['bytes'], 'exact screened byte count changed')
    probe = run([benchmark, 'probe-copy-rendition', root, row['file'], row['sha256']],
                capture_output=True, check=True, text=True, timeout=15)
    require(json.loads(probe.stdout) == dict(width=row['dimensions'][0], height=row['dimensions'][1],
                                           format=row['format'], bytes=row['bytes']), 'bounded decoder mismatch')
    return data


def load_allocation(admissions, roles_path):
    rows, bindings = collect(admissions)
    roles, roles_sha = read(roles_path)
    require(identifier(roles['sampling']) and set(roles['assignments']) == {r['id'] for r in rows},
            'role allocation must account for all eligible records')
    sources = []
    for row in sorted(rows, key=lambda r: r['id']):
        role = roles['assignments'][row['id']]
        require(role in ROLES, 'invalid research role')
        sources.append(dict(row, role=role, work=row['family']))
    return sources, bindings, roles, roles_sha


def composition_check(root, roles, output, benchmark, admissions):
    root = private(root)
    sources, bindings, _, roles_sha = load_allocation(admissions, roles)
    for row in sources:
        verify_rendition(root, row, benchmark)
    report = dict(composition(sources, *read_profile()), verified_renditions=len(sources),
                  admission_sha256=bindings, roles_sha256=roles_sha)
    write_new(output, report)
    return int(not report['passed'])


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
    if 'composition_sources' in plan and not plan.get('partial_gallery'):
        return
    for name in ('calibration', 'evaluation'):
        positive = {(r['source'], r['stratum']) for r in queries if r['cohort'] == name and r['expected']}
        negative = {(r['source'], r['stratum']) for r in queries if r['cohort'] == name and not r['expected']}
        require(positive and positive == negative, f'{name} requires matched source/stratum sides')


def frozen_composition(plan):
    sources = plan.get('composition_sources')
    require(sources and all(r['role'] in ROLES for r in sources), 'missing general-purpose composition')
    corpus = plan['corpora']['research']
    gallery, panels = {}, {}
    works, digests = set(), set()
    for row in sources:
        require(research_rights(row), 'missing frozen research attribution')
        require(row['work'] not in works and row['sha256'] not in digests, 'duplicate composition family or digest')
        works.add(row['work'])
        digests.add(row['sha256'])
        if not row['role'].endswith('-negative'):
            require(row['id'] not in gallery, 'duplicate gallery ID')
            gallery[row['id']] = row
        if row['role'] != 'gallery':
            require(row['id'] not in panels, 'duplicate panel ID')
            panels[row['id']] = row
    require(gallery == {r['id']: r for r in corpus['index']}, 'composition does not match frozen gallery')
    observed = set()
    for query in corpus['queries']:
        id_, _, kind = query['id'].partition('-')
        require(id_ in panels, 'query has no composition source')
        row = panels[id_]
        panel, side = row['role'].split('-')
        require(kind in KINDS and kind == query['kind'] and query['cohort'] == panel
                and query['source_sha256'] == row['sha256']
                and query['expected'] == (row['sha256'] if side == 'positive' else None)
                and all(query[k] == row[k] for k in ('source', 'stratum', 'work')),
                'composition does not match frozen query')
        observed.add((id_, kind))
    require(observed == {(id_, kind) for id_ in panels for kind in KINDS}, 'incomplete transformation panels')
    profile, sha = read_profile()
    report = composition(sources, profile, sha)
    require_composition_scope(report, profile, plan.get('partial_gallery', False))
    matches = defaultdict(lambda: {'positive': Counter(), 'negative': Counter()})
    for row in panels.values():
        panel, side = row['role'].split('-')
        matches[panel][side][f"{row['source']}/{row['stratum']}"] += 1
    return dict(report, verified_renditions=len(sources), source_category_panels=dict(matches),
                transform_cells=list(KINDS))


def freeze(root, admissions, roles_path, stage, benchmark, partial=False):
    root = private(root)
    sources, bindings, roles, roles_sha = load_allocation(admissions, roles_path)
    profile, sha = read_profile()
    report = composition(sources, profile, sha)
    require_composition_scope(report, profile, partial)
    gallery = [r for r in sources if not r['role'].endswith('-negative')]
    queries = [r for r in sources if r['role'] != 'gallery']
    require(1 <= len(gallery) <= 10_000 and 1 <= len(queries) <= MAX_QUERY_SOURCES,
            'gallery or panel exceeds research capacity')
    input_bytes = sum(r['bytes'] for r in sources)
    require(input_bytes <= MAX_STORAGE and shutil.disk_usage(stage.parent).free >= input_bytes,
            'aggregate reviewed-input space exceeded')
    require(not stage.exists(), 'freeze to a fresh private stage')
    base = stage / 'research'
    (base / 'files').mkdir(parents=True, mode=0o700)
    gallery_rows, panel_rows, composition_sources = [], [], []
    for i, row in enumerate(sources):
        data = verify_rendition(root, row, benchmark)
        file = f"files/{row['sha256']}.{row['format']}"
        (base / file).write_bytes(data)
        spec = dict(id=f'r{i:05d}', file=file, sha256=row['sha256'], bytes=len(data),
                    work=row['family'], source=row['source'], stratum=row['stratum'],
                    media_type=row['media_type'], role=row['role'],
                    **{key: row[key] for key in COMPOSITION_FIELDS},
                    **{key: row[key] for key in ATTRIBUTION_FIELDS if key in row})
        composition_sources.append(spec)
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
                admission_sha256=bindings, roles_sha256=roles_sha, sampling=roles['sampling'],
                composition_sources=composition_sources, partial_gallery=partial)
    validate(plan)
    report = frozen_composition(plan)
    write_new(stage / 'plan.json', plan)
    write_new(stage / 'composition.json', dict(report, plan_sha256=digest((stage / 'plan.json').read_bytes())))


def summarize(plan, sha, folder):
    collected, identity, runs = {}, None, {}
    source = GENERAL_REPLAY_SOURCE if 'composition_sources' in plan else REPLAY_SOURCE
    for method in METHODS:
        if not (folder / method).exists():
            continue
        run, rows = read_run(folder / method, method, plan, (), PROTOCOL, plan_sha=sha,
                             source=source, payloads=PAYLOADS)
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
    curated = command.add_parser('admit-curated')
    for name in ('root', 'selection', 'output'):
        curated.add_argument(name, type=Path)
    assignment = command.add_parser('assign')
    assignment.add_argument('output', type=Path)
    assignment.add_argument('admissions', type=Path, nargs='+')
    freezing = command.add_parser('freeze')
    for name in ('root', 'roles', 'stage', 'benchmark'):
        freezing.add_argument(name, type=Path)
    freezing.add_argument('admissions', type=Path, nargs='+')
    freezing.add_argument('--partial', action='store_true', help='freeze a smaller documented fallback gallery')
    checking = command.add_parser('check-composition')
    for name in ('root', 'roles', 'output', 'benchmark'):
        checking.add_argument(name, type=Path)
    checking.add_argument('admissions', type=Path, nargs='+')
    scoring = command.add_parser('run')
    scoring.add_argument('stage', type=Path)
    scoring.add_argument('output', type=Path)
    scoring.add_argument('benchmark', type=Path)
    scoring.add_argument('method', choices=METHODS)
    scoring.add_argument('--partial', action='store_true', help='score a frozen fallback gallery')
    summary = command.add_parser('summarize')
    summary.add_argument('stage', type=Path)
    summary.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.command == 'screen':
        require(1 <= args.limit <= 24, 'issue at most 24 renditions per sheet')
        sheet(args.root, args.output, args.limit, args.previous)
    elif args.command == 'admit':
        admit(args.root, args.packet, args.decisions, args.output)
    elif args.command == 'admit-curated':
        admit_curated(args.root, args.selection, args.output)
    elif args.command == 'assign':
        assign(args.admissions, args.output)
    elif args.command == 'freeze':
        freeze(args.root, args.admissions, args.roles, args.stage, args.benchmark.resolve(strict=True), args.partial)
    elif args.command == 'check-composition':
        return composition_check(args.root, args.roles, args.output, args.benchmark.resolve(strict=True),
                                 args.admissions)
    else:
        plan, sha = read(args.stage / 'plan.json')
        validate(plan)
        if args.command == 'summarize':
            summarize(plan, sha, args.output)
        else:
            composition_path = args.stage / 'composition.json'
            require(composition_path.is_file(), 'full scoring requires the frozen general-purpose composition report')
            require(args.partial is plan.get('partial_gallery', False), 'comparison scope must match frozen plan')
            report, _ = read(composition_path)
            require(report == dict(frozen_composition(plan), plan_sha256=sha),
                    'composition report does not match the frozen plan')
            for row in plan['composition_sources']:
                require(len(fixture_bytes(args.stage / 'research', row)) == row['bytes'],
                        'composition bytes changed after freeze')
            return score_plan(args.stage, args.output / args.method, args.method,
                              args.benchmark, PROTOCOL, plan, sha, GENERAL_REPLAY_SOURCE)
    return 0


if __name__ == '__main__':
    sys.exit(main())
