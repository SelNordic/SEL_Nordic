#!/usr/bin/env python3
"""Tests how build_template.py picks the next template version.

Run: python3 tests/test_versions.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'build'))
from build_template import next_version  # noqa: E402


def template(content, version='0.0.0'):
    return {'metadata': {'version': version}, 'config': content}


def run(upstream, new, old):
    """`new` is each profile's content; `old` is its (content, version), if any."""
    templates = {name: template(content) for name, content in new.items()}
    committed = {name: template(*old[name]) if name in old else None for name in new}
    try:
        return '.'.join(map(str, next_version(upstream, templates, committed)))
    except SystemExit:
        return 'stopped'


A = {'no': 'a', 'se': 'b'}
OLD = {'no': ('a', '3.2.1302'), 'se': ('b', '3.2.1302')}
CASES = [
    ('first build', '3.2.13', A, {}, '3.2.1301'),
    ('nothing changed', '3.2.13', A, OLD, '3.2.1302'),
    ('edit without a new upstream version', '3.2.13', {'no': 'a', 'se': 'x'}, OLD, '3.2.1303'),
    ('new patch version', '3.2.14', {'no': 'x', 'se': 'x'}, OLD, '3.2.1401'),
    ('new minor version', '3.3.0', {'no': 'x', 'se': 'x'}, OLD, '3.3.1'),
    ('edit after x.y.0', '3.3.0', {'no': 'y'}, {'no': ('x', '3.3.1')}, '3.3.2'),
    ('new major version', '4.0.0', {'no': 'x', 'se': 'x'}, OLD, '4.0.1'),
    ('new profile', '3.2.13', {**A, 'dk': 'c'}, OLD, '3.2.1303'),
    ('versions out of step', '3.2.13', A, {**OLD, 'se': ('b', '3.2.1301')}, '3.2.1303'),
    ('upstream went back', '3.2.12', {'no': 'x', 'se': 'x'}, OLD, 'stopped'),
    ('out of revisions', '3.2.13', {'no': 'x'}, {'no': ('a', '3.2.1399')}, 'stopped'),
    ('unexpected version format', '3.2.14-beta', {'no': 'x'}, OLD, 'stopped'),
]

failures = 0
for name, upstream, new, old, expected in CASES:
    got = run(upstream, new, old)
    ok = got == expected
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {got}" + ('' if ok else f' (expected {expected})'))
print(f'\n{len(CASES) - failures}/{len(CASES)} passed')
sys.exit(1 if failures else 0)
