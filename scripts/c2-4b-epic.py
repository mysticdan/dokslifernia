#!/usr/bin/env python3
"""Stage NASA DSCOVR EPIC natural-color observations for C2.4b."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from importlib import import_module
import json
import os
from pathlib import Path
import re
import resource
import shutil
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from external_dataset import HISTORICAL, REVIEWS, digest, require

EPIC = 'https://epic.gsfc.nasa.gov'
POLICY = 'https://www.nasa.gov/nasa-brand-center/images-and-media/'
API_DOC = EPIC + '/about/api'
MISSION = EPIC + '/about/epic'
METHOD = 'NASA EPIC natural-color collection provenance and whole-Earth instrument scope; bounded JPEG decode and automatic deduplication.'
SEED = 'c24b-epic-natural-v1'
IMAGE = re.compile(r'epic_1b_([0-9]{14})')
CAPTION = "This image was taken by NASA's EPIC camera onboard the NOAA DSCOVR spacecraft"
SPACE = 512 * 1024**2
PER_IMAGE = 128 * 1024
PER_DAY = 512 * 1024
LIMIT = 14_000
PACE = 0.17


def atomic(path, data):
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_bytes(data)
    temporary.replace(path)


def as_json(data):
    return (json.dumps(data, separators=(',', ':'), sort_keys=True) + '\n').encode()


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, url):
        return None


class Archive:
    def __init__(self, root):
        self.root = root
        self.stopped = threading.Event()
        self.lock = threading.Lock()
        self.last = 0.0
        self.backoff_until = 0.0
        self.service_failures = 0
        self.errors = []

    def fetch(self, url, maximum):
        with self.lock:
            if self.stopped.is_set():
                return None
            time.sleep(max(0, max(self.backoff_until, PACE + self.last) - time.monotonic()))
            if self.stopped.is_set():
                return None
            self.last = time.monotonic()
        try:
            with build_opener(NoRedirect).open(Request(url, headers={
                'User-Agent': 'Dokslifernia C2.4b research (https://github.com/mysticdan/dokslifernia)',
            }), timeout=20) as response:
                require(response.url == url, 'unexpected NASA response URL')
                data = response.read(maximum + 1)
            require(len(data) <= maximum, 'NASA response exceeds its byte bound')
            return data
        except HTTPError as error:
            self.errors.append((url, f'HTTP {error.code}', error.headers.get('Retry-After')))
            if error.code in {401, 403, 429} or error.headers.get('Retry-After'):
                self.stopped.set()
            elif error.code == 503:
                # Pause new requests after an unqualified transient 503. Leave its
                # item pending for a later pass and stop after repeated responses.
                with self.lock:
                    self.service_failures += 1
                    self.backoff_until = time.monotonic() + 60
                    if self.service_failures >= 3:
                        self.stopped.set()
        except (URLError, TimeoutError, ValueError, OSError) as error:
            self.errors.append((url, type(error).__name__, None))
        return None

    def snapshot(self, path, url, maximum):
        if path.exists():
            data = path.read_bytes()
            require(len(data) <= maximum, 'stored NASA snapshot exceeds its byte bound')
            return data
        data = self.fetch(url, maximum)
        if data is not None:
            atomic(path, data)
        return data

    def day(self, date):
        metadata = EPIC + '/api/natural/date/' + date
        raw = self.snapshot(self.root / 'catalog' / date, metadata, PER_DAY)
        if raw is None:
            return 0
        try:
            observations = select(json.loads(raw), date)
        except (ValueError, TypeError, KeyError) as error:
            self.errors.append((metadata, type(error).__name__, None))
            return 0
        count = 0
        for stamp, name, ident in observations:
            receipt = self.root / 'receipts' / (name + '.json')
            if receipt.exists():
                count += 1
                continue
            url = rendition(stamp, name)
            data = self.fetch(url, PER_IMAGE)
            if data is None:
                if self.stopped.is_set():
                    break
                continue
            if not data.startswith(b'\xff\xd8\xff'):
                self.errors.append((url, 'invalid JPEG signature', None))
                continue
            sha = digest(data)
            file = self.root / 'pending' / (sha + '.jpeg')
            with self.lock:
                if not file.exists():
                    atomic(file, data)
            atomic(receipt, as_json(dict(image=name, identifier=ident, capture=stamp.isoformat(),
                                        url=url, file='pending/' + file.name, bytes=len(data),
                                        sha256=sha, catalog_url=metadata, catalog_sha256=digest(raw))))
            count += 1
        return count


def rendition(stamp, image):
    date = stamp.strftime('%Y/%m/%d')
    return f'{EPIC}/archive/natural/{date}/thumbs/{image}.jpg'


def select(rows, day):
    candidates = []
    for row in rows:
        name, ident = row['image'], row['identifier']
        if not IMAGE.fullmatch(name) or not re.fullmatch(r'[0-9]{14}', ident):
            continue
        stamp = datetime.fromisoformat(row['date'])
        if stamp.date().isoformat() == day and name[8:16] == day.replace('-', ''):
            candidates.append((stamp, name, ident))
    # Distinct observing times, separated by at least two hours within each UTC date.
    selected = []
    for candidate in sorted(candidates):
        if not selected or candidate[0] - selected[-1][0] >= timedelta(hours=2):
            selected.append(candidate)
    return selected


def dates(raw):
    days = set(json.loads(raw))
    require(all(re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}', day) for day in days), 'invalid NASA date')
    return sorted(days, key=lambda day: digest(f'{SEED}:{day}'.encode()))


def acquire(root, target, workers):
    archive = Archive(root)
    for sub in ('catalog', 'receipts', 'pending'):
        (root / sub).mkdir(parents=True, exist_ok=True)
    for key, url in (('policy', POLICY), ('api', API_DOC), ('mission', MISSION)):
        require(archive.snapshot(root / ('nasa-' + key), url, 1024**2) is not None, 'missing NASA rights or scope source')
    raw = archive.snapshot(root / 'nasa-dates', EPIC + '/api/natural/available', PER_DAY)
    require(raw is not None, 'missing NASA date inventory')
    days = dates(raw)
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for offset in range(0, len(days), 32):
            count = sum(1 for _ in (root / 'receipts').glob('*.json'))
            if archive.stopped.is_set() or count >= target:
                break
            require(shutil.disk_usage(root).free >= SPACE, 'private staging reached its disk reserve')
            for _ in pool.map(archive.day, days[offset:offset + 32]):
                pass
            print(offset, 'dates prior', count, 'receipts prior', flush=True)
    usage = resource.getrusage(resource.RUSAGE_SELF)
    stamp = datetime.now().strftime('%Y%m%dT%H%M%S')
    atomic(root / f'fetch-run-{stamp}.json', as_json(dict(seconds=time.monotonic() - start, workers=workers,
           cpu=usage.ru_utime + usage.ru_stime, max_rss_kib=usage.ru_maxrss, errors=archive.errors,
           stopped=archive.stopped.is_set(), downloads=len(list((root / 'receipts').glob('*.json'))))))


def difference_hash(image):
    points = list(image.convert('L').resize((9, 9)).get_flattened_data())
    bits = 0
    for y in range(8):
        for x in range(8):
            i = y * 9 + x
            bits = (bits << 1) | (points[i] > points[i + 1])
            bits = (bits << 1) | (points[i] > points[i + 9])
    return bits


def same_view(left, right):
    signature, pixels = left
    other, previous = right
    if (signature ^ other).bit_count() > 10:
        return False
    return sum(abs(a - b) for a, b in zip(pixels, previous, strict=True)) <= 2 * len(pixels)


def admitted(root, existing, destination, target):
    # Decode only offline. Read the compressed bytes and one small raster at a time.
    from PIL import Image, ImageOps

    research = import_module('c2-4b-research')
    Image.MAX_IMAGE_PIXELS = 6_000_000
    resource.setrlimit(resource.RLIMIT_AS, (768 * 1024**2, 768 * 1024**2))
    old, _ = research.collect(existing)
    seen_bytes = {r['sha256'] for r in old}
    seen_bytes.update(r['original_sha256'] for r in old if r.get('original_sha256'))
    for name in HISTORICAL:
        seen_bytes.update(row['sha256'] for row in research.read(REVIEWS / name)[0]['items'])
    seen_rasters = {r['raster_sha256'] for r in old}
    seen_families = {r['family'] for r in old}
    hashes = []
    receipts = sorted((root / 'receipts').glob('*.json'),
                      key=lambda p: digest(f'{SEED}:{p.stem}'.encode()))
    scope = {name: digest((root / name).read_bytes()) for name in ('nasa-policy', 'nasa-api', 'nasa-mission', 'nasa-dates')}
    policy_sha = scope['nasa-policy']
    evidence_sha = digest(as_json(scope))
    rows, outcomes = [], {}
    destination.mkdir(mode=0o700)
    for receipt in receipts:
        raw = receipt.read_bytes()
        row = json.loads(raw)
        day = row['capture'][:10]
        metadata = (root / 'catalog' / day).read_bytes()
        catalog_items = json.loads(metadata)
        require(digest(metadata) == row['catalog_sha256']
                and (datetime.fromisoformat(row['capture']), row['image'], row['identifier'])
                in select(catalog_items, day), 'NASA item is missing from its pinned daily inventory')
        matching = [item for item in catalog_items if item['image'] == row['image']]
        if len(matching) != 1 or matching[0].get('caption') != CAPTION:
            outcomes[receipt.stem] = 'uncleared-source'
            continue
        sha = row['sha256']
        require(receipt.stem == row['image'] and row['file'] == f'pending/{sha}.jpeg'
                and row['url'] == rendition(datetime.fromisoformat(row['capture']), row['image']),
                'invalid NASA receipt identity')
        family = 'nasa-dscovr-' + row['identifier']
        encoded = research.fixture_bytes(root, row)
        require(len(encoded) == row['bytes'] <= PER_IMAGE, 'NASA rendition size changed')
        try:
            with Image.open(root / row['file'], formats=['JPEG']) as image:
                require(32 <= min(image.size) and max(image.size) <= 4096
                        and image.width * image.height <= 6_000_000, 'outside image dimensions')
                require(not research.private_capture_metadata(image), 'private EXIF')
                raster = ImageOps.exif_transpose(image).convert('RGB')
            raster_sha = digest(json.dumps(raster.size).encode() + raster.tobytes())
            width, height = raster.size
            center = raster.crop((width // 6, height // 6, width * 5 // 6, height * 5 // 6))
            signature = (difference_hash(raster), center.resize((24, 24)).tobytes())
        except (OSError, ValueError, Image.DecompressionBombError):
            outcomes[receipt.stem] = 'invalid-or-private'
            continue
        if sha in seen_bytes or raster_sha in seen_rasters or family in seen_families:
            outcomes[receipt.stem] = 'exact-or-family-duplicate'
            continue
        if any(same_view(signature, prior) for prior in hashes):
            outcomes[receipt.stem] = 'near-duplicate'
            continue
        seen_bytes.add(sha)
        seen_rasters.add(raster_sha)
        seen_families.add(family)
        hashes.append(signature)
        rows.append(dict(id='nasa:' + row['image'], record_id=row['identifier'],
                         rendition_id=row['image'] + '-thumb', format='jpeg', bytes=len(encoded),
                         file=row['file'], sha256=sha, raster_sha256=raster_sha, dimensions=list(raster.size),
                         source='nasa', stratum='earth-observation', media_type='remote-sensing',
                         state='research-eligible', copy_relation='original', family=family,
                         family_basis='NASA natural-color observation identifier and time; one archived rendition.',
                         source_page=row['catalog_url'], rendition_url=row['url'],
                         item_snapshot_sha256=row['catalog_sha256'], policy_sha256=policy_sha,
                         receipt_sha256=digest(raw), rights_url=POLICY, policy_url=POLICY, license='Public Domain',
                         rights_basis='NASA Goddard EPIC mission imagery from the federal natural-color archive.',
                         credit='NASA Goddard Space Flight Center / DSCOVR EPIC',
                         screening_observation=METHOD, capture=row['capture']))
        if len(rows) >= target:
            break
    for offset in range(0, len(rows), 500):
        batch = rows[offset:offset + 500]
        dispositions = [dict(id=r['id'], state=r['state'], sha256=r['sha256']) for r in batch]
        research.write_new(destination / f'epic-{offset // 500:03}.json',
                           dict(schema=research.ADMISSION, packet_sha256=evidence_sha,
                                decision_sha256=digest(as_json(dispositions)), screening_method=METHOD,
                                dispositions=dispositions, items=batch))
    research.write_new(destination / 'counts.json', dict(scope_sha256=scope, eligible=len(rows),
                       fetched=len(receipts), evaluated=len(rows) + len(outcomes), excluded=outcomes))
    print(len(rows), 'admitted', len(outcomes), 'excluded', flush=True)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('fetch', 'admit'))
    parser.add_argument('root', type=Path)
    parser.add_argument('--target', type=int, required=True)
    parser.add_argument('--workers', type=int, default=6)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--prior', type=Path, nargs='*', default=[])
    args = parser.parse_args()
    require(1 <= args.target <= LIMIT and 1 <= args.workers <= 8, 'invalid EPIC batch target or worker count')
    if args.mode == 'fetch':
        acquire(args.root.resolve(), args.target, args.workers)
    else:
        require(args.out is not None, 'admission needs a fresh output directory')
        admitted(args.root.resolve(), args.prior, args.out, args.target)


if __name__ == '__main__':
    main()
