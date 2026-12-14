#!/usr/bin/env python3
"""Acquire private review renditions from the fixed C2.4b official catalog queue."""
import argparse
import html
import json
import os
import re
import tempfile
import time
from importlib import import_module
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from external_dataset import digest, read_json, require

QUEUE = Path(__file__).resolve().parents[1] / 'datasets/c2-3b/c2-3b-candidates.json'
POLICIES = {
    'usda': 'https://www.ars.usda.gov/oc/images/copyright/',
    'usgs': 'https://www.usgs.gov/information-policies-and-instructions/acknowledging-or-crediting-usgs',
    'commons': 'https://commons.wikimedia.org/wiki/Commons:REUSE',
}
CC0 = 'https://creativecommons.org/publicdomain/zero/1.0/'
USER_AGENT = 'Dokslifernia C2.4b research/1.0 (https://github.com/mysticdan/dokslifernia)'
METADATA_CAP = 2_000_000
MEDIA_CAP = 10 * 1024**2
COMMONS_SEARCHES = {
    'architecture': ('architecture-infrastructure', 'viaduct'),
    'electronics': ('electronics', 'oscilloscope'),
    'food': ('food', 'vegetable'),
    'industrial': ('industrial-machinery', 'lathe'),
    'landscape': ('landscapes', 'lake'),
    'objects': ('everyday-objects', 'ceramic bowl'),
    'transport': ('transport', 'locomotive'),
    'wildlife': ('wildlife-botany', 'butterfly'),
}
INSTITUTIONAL_SEARCHES = {
    'livestock': ('usda', 'wildlife-botany', 'https://www.ars.usda.gov/oc/images/photos/photos-animals/'),
    'lab': ('usda', 'industrial-machinery', 'https://www.ars.usda.gov/oc/images/photos/photos-lab-research/'),
    'volcano': ('usgs', 'landscapes', 'https://www.usgs.gov/volcanoes/kilauea/multimedia'),
    'hazards': ('usgs', 'landscapes', 'https://www.usgs.gov/mission-areas/natural-hazards/multimedia'),
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Catalog:
    def __init__(self, root):
        self.root = root
        self.opener = build_opener(NoRedirect)
        self.last_request = 0

    def get(self, url, host, cap):
        parts = urlsplit(url)
        require(parts.scheme == 'https' and parts.netloc == host and not parts.fragment,
                'unexpected official endpoint')
        time.sleep(max(0, 1 + self.last_request - time.monotonic()))
        self.last_request = time.monotonic()
        with self.opener.open(Request(url, headers={'User-Agent': USER_AGENT}), timeout=25) as response:
            data = response.read(cap + 1)
        require(0 < len(data) <= cap, 'response exceeds byte limit')
        return data

    def metadata(self, url, host):
        data = self.get(url, host, METADATA_CAP)
        sha = digest(data)
        keep(self.root / 'snapshots' / sha, data)
        return data, sha


def keep(path, data):
    if path.exists():
        require(digest(path.read_bytes()) == digest(data), f'private file changed: {path.name}')
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        temporary.write(data)
    try:
        os.replace(temporary.name, path)
    finally:
        Path(temporary.name).unlink(missing_ok=True)


def plain(text):
    return ' '.join(html.unescape(re.sub(r'<[^>]*>', ' ', text)).split())


def usda(item, url, page):
    body = page.split('<!-- document content start -->', 1)[-1].split('<!-- document content end -->', 1)[0]
    record = re.escape(item['record_id'])
    require(re.search(r'Image\s+Number\s*:?\s*' + record + r'(?![\w-])', plain(body), re.I),
            'item page lacks matching ARS image number')
    require(not re.search(r'copyright|used (?:by|with) permission|all rights reserved|third.party', plain(body), re.I),
            'possible item-specific rights exception')
    credit = re.search(r'(?:Photo(?:graph)? by|Photo courtesy of)\s+(.{2,180}?)(?:</p>|<br)', body, re.I)
    require(credit, 'item page lacks a photo credit')
    display = re.search(r'<img[^>]+src="(/ARSUserFiles/oc/(?:graphics/photos|images/photos)/[^"\s]+?\.jpe?g)"',
                        body, re.I)
    require(display and re.fullmatch(record + r'(?:i|s|x)?\.jpe?g', Path(display[1]).name, re.I),
            'item page lacks its named display rendition')
    return (urljoin(url, html.unescape(display[1])), 'www.ars.usda.gov', 'Public Domain',
            'ARS Image Gallery item has a matching image number and photo credit under the gallery public-domain policy. Item content checked for exceptions.',
            plain(credit[0].rsplit('<', 1)[0]) + ' / USDA Agricultural Research Service')


def usgs(item, url, page):
    usage = re.search(r'<section class="source">(.*?)</section>', page, re.S)
    description = re.search(r'<section class="description">(.*?)</section>', page, re.S)
    require(usage and plain(usage[1]) == 'Sources/Usage Public Domain.' and description,
            'item page lacks an unqualified public-domain declaration')
    detail = plain(description[1])
    credit = re.search(r'USGS (?:photo(?:graph)?|image) by (.{2,100})$', detail, re.I)
    require(credit and not re.search(r'courtesy|third.party|with permission|copyright', detail, re.I),
            'item page lacks an unambiguous USGS photo credit')
    medium = re.findall(r"href='([^']+)'\s*>Medium</a>", page)
    require(len(medium) == 1 and '/styles/medium/public/media/images/' in medium[0],
            'item page lacks a single official medium rendition')
    return (html.unescape(medium[0]), 'd9-wret.s3.us-west-2.amazonaws.com', 'Public Domain',
            'USGS item Sources/Usage declares Public Domain and the item credits USGS authorship.',
            credit[0].strip())


def commons_records(catalog, items):
    url = 'https://commons.wikimedia.org/w/api.php?' + urlencode({
        'action': 'query', 'format': 'json', 'pageids': '|'.join(i['record_id'] for i in items),
        'prop': 'imageinfo', 'iiprop': 'url|size|timestamp|sha1|extmetadata',
        'iiextmetadatafilter': 'LicenseShortName|LicenseUrl|Credit|Artist|Restrictions', 'iiurlwidth': 480,
        'iiurlheight': 480,
    })
    data, sha = catalog.metadata(url, 'commons.wikimedia.org')
    return json.loads(data)['query']['pages'], sha


def commons(item, page):
    info, = page['imageinfo']
    values = {key: plain(row['value']) for key, row in info['extmetadata'].items()}
    require(values.get('LicenseShortName') == 'CC0' and
            values.get('LicenseUrl', '').replace('http:', 'https:', 1).startswith(CC0) and
            'own work' == values.get('Credit', '').casefold() and values.get('Artist') and
            not values.get('Restrictions') and
            info['timestamp'] == item['catalog_rendition']['revision'],
            'Commons file does not confirm pinned own-work CC0 rendition or has restrictions')
    url = info['thumburl'] if max(info['width'], info['height']) > 480 else info['url']
    original = item['catalog_rendition']['url']
    require(urlsplit(info['url']).path == urlsplit(original).path, 'Commons original URL changed')
    host = urlsplit(url).netloc
    require(host in {'thumb.wikimedia.org', 'upload.wikimedia.org'} and
            urlsplit(url).path.startswith('/wikipedia/commons/'), 'Commons unexpected media host or path')
    return (url, host, 'CC0', 'Pinned Commons file-version imageinfo identifies the uploader’s own CC0 work.',
            values['Artist'])


def commons_discovery(catalog, topic, offset, existing):
    stratum, term = COMMONS_SEARCHES[topic]
    url = 'https://commons.wikimedia.org/w/api.php?' + urlencode({
        'action': 'query', 'format': 'json', 'generator': 'search', 'gsrnamespace': 6,
        'gsrlimit': 50, 'gsroffset': offset, 'gsrsearch': 'incategory:"CC-Zero" filetype:bitmap ' + term,
        'prop': 'imageinfo', 'iiprop': 'url|mime|size|timestamp|extmetadata', 'iiurlwidth': 480,
        'iiurlheight': 480, 'iiextmetadatafilter': 'LicenseShortName|LicenseUrl|Credit|Artist|Restrictions',
    })
    raw, sha = catalog.metadata(url, 'commons.wikimedia.org')
    result = json.loads(raw)
    require('error' not in result, f'official Commons search error: {result.get("error", {}).get("code")}')
    pages = result.get('query', {}).get('pages', {})
    leads = []
    for record, page in sorted(pages.items()):
        id_ = 'commons:' + record
        info, = page['imageinfo']
        if id_ in existing or info['mime'] not in ('image/jpeg', 'image/png'):
            continue
        item = dict(candidate_id=id_, record_id=record, source='commons', stratum=stratum,
                    media_type='presumed-photograph', source_page=info['descriptionurl'],
                    catalog_rendition={'revision': info['timestamp'], 'url': info['url']})
        try:
            commons(item, page)
        except ValueError:
            continue
        leads.append(item)
    return leads, url, sha, len(pages)


def institutional_discovery(catalog, topic, existing):
    source, stratum, url = INSTITUTIONAL_SEARCHES[topic]
    data, sha = catalog.metadata(url, urlsplit(url).netloc)
    rows = dict(import_module('dataset-review').records(source, data))
    leads = []
    for record, item in sorted(rows.items()):
        id_ = f'{source}:{record}'
        if id_ in existing or re.search(r'researchers?|portrait|thermal map|\bestimate map\b|\bwebcam\b',
                                        item['title'], re.I):
            continue
        leads.append(dict(item, candidate_id=id_, source=source, stratum=stratum,
                          media_type='presumed-photograph'))
    return leads, url, sha, len(rows)


def discover(root, source, topic, offset):
    target = root / f'{source}-{topic}-{offset}.json'
    require(not target.exists(), 'official catalog snapshot is already frozen at this offset')
    (root / 'snapshots').mkdir(parents=True, exist_ok=True)
    catalog = Catalog(root)
    existing = {i['candidate_id'] for i in read_json(QUEUE)[0]['candidates']}
    if source == 'commons':
        leads, url, sha, count = commons_discovery(catalog, topic, offset, existing)
    else:
        leads, url, sha, count = institutional_discovery(catalog, topic, existing)
    keep(target, (json.dumps(dict(candidates=leads, discovery_url=url, snapshot_sha256=sha,
                                  discovered=count, eligible_leads=len(leads)), sort_keys=True) + '\n').encode())
    print(topic, offset, count, len(leads), sha)


def acquire(args):
    os.umask(0o077)
    root = args.root.resolve()
    queue = root / f'{args.source}-{args.topic}-{args.discovery_offset}.json' if args.topic else QUEUE
    manifest, queue_sha = read_json(queue)
    rows = [i for i in manifest['candidates'] if i['source'] == args.source
            and i['media_type'] == 'presumed-photograph']
    rows = rows[args.offset:args.offset + args.limit]
    if not rows:
        return
    for directory in ('snapshots', 'pending', 'receipts'):
        (root / directory).mkdir(parents=True, exist_ok=True)
    catalog = Catalog(root)
    source = args.source
    policy = POLICIES[source]
    _, policy_sha = catalog.metadata(policy, urlsplit(policy).netloc)
    paths = {i['candidate_id']: root / 'receipts' / (digest(i['candidate_id'].encode()) + '.json') for i in rows}
    rows = [i for i in rows if not paths[i['candidate_id']].exists()]
    for offset in range(0, len(rows), 20):
        batch = rows[offset:offset + 20]
        if source == 'commons':
            pages, snapshot = commons_records(catalog, batch)
        for item in batch:
            id_ = item['candidate_id']
            source_url = item['source_page']
            receipt = dict(id=id_, source=source, record_id=item['record_id'],
                           source_page=source_url, stratum=item['stratum'], queue_sha256=queue_sha,
                           policy_url=policy, policy_sha256=policy_sha, state='excluded',
                           captured_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
            try:
                if source == 'commons':
                    receipt['item_snapshot_sha256'] = snapshot
                    url, host, license_, basis, credit = commons(item, pages[item['record_id']])
                else:
                    require(urlsplit(source_url).path.startswith({'usgs': '/media/images/',
                            'usda': '/oc/images/photos/'}[source]), 'unexpected item path')
                    data, snapshot = catalog.metadata(source_url, {'usgs': 'www.usgs.gov',
                                                        'usda': 'www.ars.usda.gov'}[source])
                    receipt['item_snapshot_sha256'] = snapshot
                    parse = usda if source == 'usda' else usgs
                    url, host, license_, basis, credit = parse(item, source_url, data.decode('utf-8', 'replace'))
                receipt.update(rendition_url=url, license=license_, rights_basis=basis, credit=credit)
                data = catalog.get(url, host, MEDIA_CAP)
                codec = ('jpeg' if data.startswith(b'\xff\xd8\xff') else
                         'png' if data.startswith(b'\x89PNG\r\n\x1a\n') else None)
                require(codec, 'selected rendition is not JPEG or PNG')
                sha = digest(data)
                pending = 'pending/' + sha + '.' + codec
                keep(root / pending, data)
                receipt.update(state='awaiting-content-screen', sha256=sha, bytes=len(data), format=codec,
                               file=pending, rendition_id=item['record_id'] + '@' + digest(url.encode()),
                               rights_url=CC0 if license_ == 'CC0' else source_url)
            except HTTPError as error:
                if error.code in {401, 403, 429, 503}:
                    raise SystemExit(f'{source} halted on HTTP {error.code}; Retry-After: '
                                     f'{error.headers.get("Retry-After", "unspecified")}') from error
                if error.code != 404 and not 300 <= error.code < 400:
                    raise
                receipt['reason'] = f'HTTP {error.code}'
            except (URLError, TimeoutError) as error:
                raise SystemExit(f'{source} temporarily unavailable: {error}') from error
            except (ValueError, KeyError) as error:
                receipt['reason'] = str(error)
            keep(paths[id_], (json.dumps(receipt, ensure_ascii=False, sort_keys=True) + '\n').encode())
            print(id_, receipt['state'], receipt.get('reason', receipt.get('bytes')), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('source', choices=POLICIES)
    parser.add_argument('--offset', type=int, default=0)
    parser.add_argument('--limit', type=int, default=100)
    parser.add_argument('--topic', choices=(*COMMONS_SEARCHES, *INSTITUTIONAL_SEARCHES))
    parser.add_argument('--discovery-offset', type=int, default=0)
    parser.add_argument('--discover', action='store_true')
    args = parser.parse_args()
    require(args.offset >= 0 and 1 <= args.limit <= 100, 'use a batch of 1 to 100 catalog leads')
    if args.topic in COMMONS_SEARCHES:
        require(args.source == 'commons' and 0 <= args.discovery_offset <= 950
                and args.discovery_offset % 50 == 0, 'invalid fixed Commons search')
    elif args.topic:
        require(args.source == INSTITUTIONAL_SEARCHES[args.topic][0] and args.discovery_offset == 0,
                'invalid fixed institutional search')
    if args.discover:
        require(args.topic, 'select a predefined Commons topic')
        os.umask(0o077)
        discover(args.root.resolve(), args.source, args.topic, args.discovery_offset)
        return
    acquire(args)


if __name__ == '__main__':
    main()
