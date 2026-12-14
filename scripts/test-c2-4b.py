#!/usr/bin/env python3
"""Focused C2.4b tier separation and global family tests."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from external_dataset import validate_plan


def load(filename):
    spec = importlib.util.spec_from_file_location(filename, Path(__file__).with_name(filename + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


research = load('c2-4b-research')
acquire = load('c2-4b-acquire')


class Research(unittest.TestCase):
    def example(self):
        gallery, queries = [], []
        for i, name in enumerate(('calibration', 'evaluation')):
            sha = f'{i + 1:064x}'
            work = f'positive-{i}'
            gallery.append(dict(work=work, sha256=sha))
            queries.extend((
                dict(id=work, work=work, expected=sha, sha256=sha, source_sha256=sha, cohort=name,
                     kind='original', source='usda', stratum='plants'),
                dict(id=f'negative-{i}', work=f'negative-{i}', expected=None, sha256=f'{i + 10:064x}',
                     source_sha256=f'{i + 10:064x}', cohort=name, kind='original', source='usda', stratum='plants'),
            ))
        return dict(schema=research.PLAN, reporting_methods=list(research.METHODS), protocol=research.PROTOCOL,
                    protocol_sha256=research.digest(research.PROTOCOL_PATH.read_bytes()),
                    corpora={'research': dict(index=gallery, queries=queries,
                                             query_batches=[{'sources': 2, 'queries': 2}] * 2)})

    def test_research_plan_rejected_by_independent_final_gate(self):
        plan = self.example()
        research.validate(plan)
        with self.assertRaises((ValueError, KeyError)):
            validate_plan(plan)
        with self.assertRaisesRegex(ValueError, 'unqualified|public-domain'):
            acquire.usgs({}, '', '<section class="source">Sources/Usage © third party</section>')

    def test_family_leak_across_batches_rejected(self):
        plan = self.example()
        rows = plan['corpora']['research']['queries']
        rows[3]['work'] = rows[1]['work']
        with self.assertRaisesRegex(ValueError, 'family crosses query panels or batches'):
            research.validate(plan)

    def test_duplicate_gallery_and_unmatched_negatives_rejected(self):
        plan = self.example()
        corpus = plan['corpora']['research']
        corpus['index'][1]['work'] = corpus['index'][0]['work']
        with self.assertRaisesRegex(ValueError, 'repeated gallery family'):
            research.validate(plan)
        plan = self.example()
        plan['corpora']['research']['queries'][1]['stratum'] = 'food'
        with self.assertRaisesRegex(ValueError, 'matched source/stratum sides'):
            research.validate(plan)

    def test_receipt_and_plan_are_tier_specific(self):
        plan = self.example()
        with tempfile.TemporaryDirectory() as temp:
            manifest = Path(temp) / 'research.json'
            manifest.write_text(json.dumps(plan))
            with self.assertRaisesRegex(ValueError, 'bounded research-only admission'):
                research.collect([manifest])

    def test_item_specific_rights_and_rendition(self):
        url = 'https://www.usgs.gov/media/images/test'
        page = '''<section class="source"><h3>Sources/Usage</h3><p>Public Domain.</p></section>
        <section class="description"><p>Ground photo. USGS photo by J. Doe.</p></section>
        <a href='https://d9-wret.s3.us-west-2.amazonaws.com/styles/medium/public/media/images/p.jpg'>Medium</a>'''
        self.assertEqual(acquire.usgs({}, url, page)[2], 'Public Domain')
        with self.assertRaisesRegex(ValueError, 'authorship|credit'):
            acquire.usgs({}, url, page.replace('USGS photo by', 'photo by'))
        usda = '''<!-- document content start --><b>Image Number K7000-1</b>
        <img src="/ARSUserFiles/oc/graphics/photos/k7000-1i.jpg"><p>Photo by Photographer.</p>
        <!-- document content end -->'''
        self.assertEqual(acquire.usda({'record_id': 'K7000-1'}, 'https://www.ars.usda.gov', usda)[2],
                         'Public Domain')
        with self.assertRaisesRegex(ValueError, 'rights exception'):
            acquire.usda({'record_id': 'K7000-1'}, '', usda.replace('Photo by', 'Copyright. Photo by'))


if __name__ == '__main__':
    unittest.main()
