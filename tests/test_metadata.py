import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import metadata
import material

BV = 'BV1234567890'
URL = 'https://www.bilibili.com/video/' + BV


class Metadata(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_local(self):
        p = self.root/'私人名字'
        p.write_bytes(b'video')
        sid = metadata.source_id({'url': material.local_id(p)})
        self.assertEqual(sid, 'local:'+hashlib.sha256(b'video').hexdigest())
        self.assertIsNone(metadata.source_id({'url': str(p)}))

    def test_parts(self):
        key = metadata.source_id
        self.assertEqual(key(dict(url=URL)), key(dict(url=URL+'/?p=1&token=secret')))
        self.assertEqual(key(dict(url=URL+'?p=2')), 'bilibili:'+BV+':p2')
        self.assertNotEqual(key(dict(url=URL)), key(dict(url=URL+'?p=2')))
        with self.assertRaises(ValueError):
            key(dict(url=URL+'?p=2', part=1))

    def test_titles(self):
        a = dict(title='相同', url=URL)
        b = dict(title='相同', url='https://youtu.be/abcde123456?t=12')
        self.assertNotEqual(metadata.source_id(a), metadata.source_id(b))
        self.assertEqual(metadata.source_id(b), 'youtube:abcde123456')
        self.assertIsNone(metadata.source_id(dict(title='相同')))

    def test_legacy(self):
        note = self.root/'旧稿-视频总结.md'
        note.write_text('# 旧稿')
        original = note.read_bytes()
        self.assertEqual(metadata.inspect(note)['status'], 'pending')
        (self.root/'publication.json').write_text(json.dumps(dict(source=URL, note=note.name)))
        self.assertEqual(metadata.inspect(note)['source_id'], 'bilibili:'+BV+':p1')
        self.assertEqual(note.read_bytes(), original)
        note.write_text('---\nschema_version: 17\n---\n# old')
        self.assertEqual(metadata.inspect(note)['status'], 'unsupported')
        with self.assertRaises(ValueError):
            metadata.stage(note, dict(url=URL), 'new')

    def test_roundtrip(self):
        note = self.root/'index.md'
        body = '# 标题\r\n## 第一节\r\n'
        note.write_bytes(('---\ncustom: {items: [一, 2]}\nstatus: reading\n---\n'+body).encode())
        source = dict(url=URL, duration=90.5)
        metadata.stage(note, source, 'new')
        first = note.read_bytes()
        fields, actual = metadata.split(first.decode())
        self.assertEqual(actual, body)
        self.assertEqual(fields['custom'], {'items':['一', 2]})
        self.assertEqual(fields['status'], 'reading')
        self.assertIsNone(fields['reading_minutes'])
        self.assertEqual(fields['duration_seconds'], 90.5)
        self.assertEqual(fields['title'], '标题')
        self.assertEqual(fields['note_id'], 'new')
        for key in ('domain','topics','concepts','tags','prerequisites'):
            self.assertIn(key, fields)
        metadata.stage(note, source, 'new')
        self.assertEqual(note.read_bytes(), first)

    def test_invalid(self):
        for fields in ['a: !!python/object:bad {}', 'a: 1\na: 2', 'a: &a [*a]', '[1]']:
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                metadata.split('---\n'+fields+'\n---\n# Title')

    def test_mapping(self):
        note = self.root/'index.md'
        note.write_text('# 旧稿')
        self.assertEqual(metadata.inspect(note, self.root)['status'], 'pending')
        self.assertFalse((self.root/'.video-notes').exists())
        mapped = metadata.inspect(note, self.root, 'bilibili:'+BV+':p2')
        self.assertEqual(mapped['status'], 'ok')
        self.assertEqual(metadata.inspect(note, self.root), mapped)
        self.assertEqual(note.read_text(), '# 旧稿')
        note.write_text('# 改过')
        with self.assertRaises(ValueError):
            metadata.inspect(note, self.root)

    def test_conflict(self):
        note = self.root/'index.md'
        note.write_text('# 旧稿')
        (self.root/'source.json').write_text(json.dumps(dict(url=URL)))
        (self.root/'publication.json').write_text(json.dumps(dict(source=URL+'?p=2',note=note.name)))
        with self.assertRaises(ValueError):
            metadata.inspect(note, self.root, 'bilibili:'+BV+':p1')
        self.assertFalse((self.root/'.video-notes').exists())
