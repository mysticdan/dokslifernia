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
epic = load('c2-4b-epic')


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

    def test_epic_uses_distinct_natural_observation_times(self):
        day = '2024-01-01'
        captures = []
        for hour in (3, 0, 2, 1):
            ident = f'20240101{hour:02d}0000'
            captures.append(dict(image=f'epic_1b_{ident}', identifier=ident,
                                 date=f'{day} {hour:02d}:00:00'))
        captures.append(dict(captures[0], image='enhanced_20240101030000'))
        captures.append(dict(captures[0], date='2024-01-02 00:00:00'))
        result = epic.select(captures, day)
        self.assertEqual([row[0].hour for row in result], [0, 2])
        self.assertEqual(epic.rendition(result[0][0], result[0][1]),
                         epic.EPIC + '/archive/natural/2024/01/01/thumbs/epic_1b_20240101000000.jpg')

    def test_epic_coarse_hash_alone_does_not_discard_a_distinct_view(self):
        self.assertTrue(epic.same_view((0, bytes([50, 60, 70])), (2, bytes([52, 61, 69]))))
        self.assertFalse(epic.same_view((0, bytes([50, 60, 70])), (0, bytes([50, 65, 90]))))
        self.assertFalse(epic.same_view((0, bytes([50, 60, 70])), (4095, bytes([50, 60, 70]))))

    def test_general_composition_applies_numeric_profile(self):
        profile, sha = research.read_profile()
        rows = []
        for index, category in enumerate(profile['categories']):
            collection = f'collection-{index // 2}'
            ground = category['id'] != 'non-person-art'
            template = dict(stratum=category['id'], collection=collection,
                            collection_url=f'https://example.org/{collection}',
                            source=('usda', 'commons', 'met')[index // 2 % 3],
                            media_type='photograph' if ground else 'digitized-artwork',
                            ground_camera=ground, dimensions=[256, 320], native_dimensions=[512, 640],
                            source_page='https://example.org/catalog', rendition_url='https://example.org/media',
                            resolution_basis='Fixture native dimensions.')
            for i in range(1035):
                role = ('calibration-positive' if i < 5 else 'evaluation-positive' if i < 15 else
                        'gallery' if i < 1000 else 'calibration-negative' if i < 1005 else
                        'evaluation-negative')
                id_ = f'{index}-{i}'
                rows.append(dict(template, id=id_, work=id_, role=role,
                                 subcategory=category['subcategories'][i % 4]))
        report = research.composition(rows, profile, sha)
        self.assertTrue(report['passed'], report['issues'])
        self.assertEqual(report['eligible_gallery'], 10000)
        rows[0]['native_dimensions'] = [128, 320]
        rows[1]['rendition_url'] = 'https://epic.gsfc.nasa.gov/imagery.jpg'
        rows[2]['collection'] = 'alias'
        rows[3]['rendition_url'] = None
        report = research.composition(rows, profile, sha)
        self.assertFalse(report['passed'])
        self.assertTrue(any('native short axis' in issue for issue in report['issues']))
        self.assertTrue(any('NASA EPIC' in issue for issue in report['issues']))
        self.assertTrue(any('inconsistent collection identity' in issue for issue in report['issues']))
        self.assertTrue(any('source or rendition provenance' in issue for issue in report['issues']))

    def test_historical_plan_cannot_pass_the_general_gate(self):
        with self.assertRaisesRegex(ValueError, 'missing general-purpose composition'):
            research.frozen_composition(self.example())

    def test_partial_scope_requires_an_eligible_undersized_gallery(self):
        profile, _ = research.read_profile()
        report = dict(passed=False, item_validation_errors=0, eligible_gallery=234)
        research.require_composition_scope(report, profile, partial=True)
        with self.assertRaisesRegex(ValueError, 'selected scope'):
            research.require_composition_scope(report, profile, partial=False)
        with self.assertRaisesRegex(ValueError, 'smaller eligible gallery'):
            research.require_composition_scope(dict(report, eligible_gallery=10_000), profile, partial=True)
        with self.assertRaisesRegex(ValueError, 'ineligible originals'):
            research.require_composition_scope(dict(report, item_validation_errors=1), profile, partial=True)

    def test_attribution_and_adaptation_license_required_for_research(self):
        row = dict(source_page='https://example.org/catalog', policy_url='https://example.org/policy',
                   rendition_url='https://example.org/image.jpg', credit='Fixture photographer',
                   rights_basis='The item license is declared in the fixture manifest.',
                   attribution_notices=['Copyright Fixture photographer'], source_changes='Unchanged source file.')
        for name, family, version in (('CC BY 4.0', 'by', '4.0'), ('CC BY-SA 3.0', 'by-sa', '3.0')):
            url = f'https://creativecommons.org/licenses/{family}/{version}/'
            licensed = dict(row, license=name, rights_url=url, adaptation_rights_url=url)
            self.assertTrue(research.research_rights(licensed))
            for key in ('credit', 'attribution_notices', 'source_changes', 'adaptation_rights_url'):
                self.assertFalse(research.research_rights(dict(licensed, **{key: None})), key)
            self.assertFalse(research.research_rights(dict(licensed, adaptation_rights_url='https://example.org/license')))
            self.assertFalse(research.research_rights(dict(licensed, license='CC BY-NC 4.0')))
        self.assertTrue(research.research_rights(dict(row, license='CC0', rights_url='https://example.org/cc0')))


if __name__ == '__main__':
    unittest.main()
