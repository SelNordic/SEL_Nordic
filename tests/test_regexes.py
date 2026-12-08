#!/usr/bin/env python3
"""Runs the generated Nordic files against tests/cases.json.

Regexes are matched with Python's `re`, then each profile's expressions.json
and preferred-expressions.json in nordic/<profile>/ are evaluated with a small interpreter for the SEL subset they use. This isn't AIOStreams'
own parser, and what AIOStreams works out itself is stubbed per case:
  langs  detected languages, for language()
  audio  audio tracks from media info, for audioTrack() (none are commentary)
  junk   Vidhin's junk regexes that match, since they need JS lookbehinds
Names with an episode or season marker are treated as series.

Case fields: name, orig (original language), the expected bucket for each
profile (norwegian, swedish, danish; null for none; "Nordic Dub" also checks
that it's null while dubs are off), and optionally group (the group tier, "T1",
"T2" or "T3", as one value for every profile or per profile) and the stubs
above.

It also checks regex matches against tests/expected-matches.json (pass
--update to regenerate it), which tests/test_regexes.mjs uses to confirm
Node's RegExp (what AIOStreams runs) matches exactly the same way.

Run: python3 tests/test_regexes.py [--update]
"""
import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'build'))
import nordic  # noqa: E402

TOKEN = re.compile(r"\s*(?:('[^']*')|(==|!=|\[\]|[()?:,])|([A-Za-z]+))")


def compile_js(literal):
    body, flags = literal[1:].rsplit('/', 1)
    return re.compile(body, re.I if 'i' in flags else 0)


class Sel:
    """Evaluates one expression for a single stream; a result is [stream] or []."""

    def __init__(self, expression, stream, orig, regex_names):
        code = re.sub(r'/\*.*?\*/', '', expression).strip()
        self.tokens, pos = [], 0
        while pos < len(code):
            m = TOKEN.match(code, pos)
            if not m:
                raise SyntaxError(f'unexpected input: {code[pos:pos + 40]}')
            self.tokens.append(m.group().strip())
            pos = m.end()
        self.i, self.stream, self.orig, self.regex_names = 0, stream, orig, regex_names

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def take(self, expected=None):
        token = self.peek()
        if token is None or (expected and token != expected):
            raise SyntaxError(f'expected {expected}, got {token}')
        self.i += 1
        return token

    def run(self):
        result = self.ternary()
        if self.peek() is not None:
            raise SyntaxError(f'trailing {self.peek()}')
        return result

    def ternary(self):
        cond = self.either()
        if self.peek() != '?':
            return cond
        self.take('?')
        yes = self.ternary()
        self.take(':')
        no = self.ternary()
        return yes if cond else no

    def either(self):
        left = self.compare()
        while self.peek() == 'or':
            self.take()
            right = self.compare()
            left = left or right
        return left

    def compare(self):
        left = self.value()
        if self.peek() in ('==', '!='):
            op = self.take()
            right = self.value()
            return (left == right) if op == '==' else (left != right)
        return left

    def value(self):
        token = self.take()
        if token == '(':
            result = self.ternary()
            self.take(')')
            return result
        if token == '[]':
            return []
        if token.startswith("'"):
            return token[1:-1]
        if self.peek() == '(':
            self.take('(')
            args = [self.ternary()]
            while self.peek() == ',':
                self.take()
                args.append(self.ternary())
            self.take(')')
            return self.call(token, args)
        return {
            'streams': [self.stream],
            'originalLanguage': self.orig,
            'queryType': self.stream['type'],
            'isAnime': False,
        }[token]

    def call(self, fn, args):
        streams, names = args[0], set(args[1:]) if fn not in ('merge', 'negate') else None
        if fn == 'merge':
            return next((a for a in args if a), [])
        if fn == 'negate':
            return [] if args[0] else args[1]
        if fn == 'regexMatched':
            unknown = names - self.regex_names
            if unknown:
                raise NameError(f'unknown regex {unknown}')
            return [s for s in streams if names & s['regex']]
        if fn == 'rseMatched':
            return [s for s in streams if names & s['rse']]
        if fn == 'language':
            return [s for s in streams if names & s['langs']]
        if fn == 'audioTrack':
            if names - {'!commentary', '!visualImpaired'} != {args[1]} or not args[1].startswith('lang='):
                raise ValueError(f'unsupported audioTrack conditions {names}')
            return [s for s in streams if set(args[1][5:].split('|')) & s['audio']]
        if fn == 'uncached':
            return []  # every test stream is cached
        if fn == 'type':
            return streams
        raise NameError(f'unknown function {fn}')


def evaluate(case, matched, files, regex_names, dubs):
    """Returns (bucket, matched ranked expression names, total score)."""
    junk = set(case.get('junk', []))
    if junk - set(nordic.UPSTREAM_REGEXES):
        raise NameError(f'unknown junk regex in case: {junk}')
    stream = {
        'regex': set(matched) | junk,
        'rse': set(),
        'langs': set(case.get('langs', [])),
        'audio': set(case.get('audio', [])),
        'type': 'series' if re.search(r'\bS\d{1,2}(?:E\d+)?\b|\bEP\d+\b', case['name']) else 'movie',
    }

    def hit(item):
        return Sel(item['expression'], stream, case['orig'], regex_names).run()

    def name_of(item):
        return re.match(r'/\*\s*(.*?)\s*\*/', item['expression']).group(1)

    score = 0
    for item in files['expressions']:
        if (item['enabled'] or (dubs and name_of(item) == 'Nordic Dub')) and hit(item):
            stream['rse'].add(name_of(item))
            score += item['score']
    for item in files['preferred-expressions']:
        if hit(item):
            return name_of(item), stream['rse'], score
    return None, stream['rse'], score


def check(case, matched, profile, files, regex_names):
    """Returns a description of what's wrong, or None."""
    expected = case[profile]
    group = case.get('group')
    group = group.get(profile) if isinstance(group, dict) else group
    group_names = set(nordic.group_names())
    scores = {
        re.match(r'/\*\s*(.*?)\s*\*/', item['expression']).group(1): item['score']
        for item in files['expressions']
    }
    got, rse, score = evaluate(case, matched, files, regex_names, dubs=True)
    default, _, _ = evaluate(case, matched, files, regex_names, dubs=False)
    expected_default = None if expected == 'Nordic Dub' else expected
    expected_score = (
        (scores[expected] if expected and expected != 'Priority Group' else 0)
        + (scores[f'Group {group}'] if group else 0)
    )
    tiers = rse - group_names - {'Nordic Dub'}
    if (
        got == expected
        and default == expected_default
        and rse & group_names == ({f'Group {group}'} if group else set())
        and not (rse & set(nordic.priority_names()) and 'Nordic Dub' in rse)
        and score == expected_score
        and len(tiers) <= 1
    ):
        return None
    return f'got {got}, default {default}, score {score} (expected {expected_score}), rse {rse}'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--update', action='store_true', help='update tests/expected-matches.json')
    args = parser.parse_args()

    load = lambda path: json.loads((ROOT / 'nordic' / path).read_text())  # noqa: E731
    profiles = {
        profile: {name: load(f'{profile}/{name}.json') for name in ('expressions', 'preferred-expressions')}
        for profile in nordic.PROFILES
    }
    regexes = [(r['name'], compile_js(r['pattern'])) for r in load('regexes.json')]
    regex_names = {name for name, _ in regexes} | set(nordic.UPSTREAM_REGEXES)
    cases = json.loads((ROOT / 'tests/cases.json').read_text())
    failures = 0
    snapshot = []
    for case in cases:
        matched = sorted(name for name, rx in regexes if rx.search(case['name']))
        snapshot.append({'name': case['name'], 'matches': matched})
        for profile, files in profiles.items():
            error = check(case, matched, profile, files, regex_names)
            failures += bool(error)
            print(f"{'FAIL' if error else 'ok  '} {profile:9} {str(case[profile]):14} {case['orig']:9} {case['name']}"
                  + (f'\n       {error}, regexes {matched}' if error else ''))

    snapshot_ok = True
    snap_path = ROOT / 'tests/expected-matches.json'
    if args.update:
        snap_path.write_text(json.dumps(snapshot, indent=2) + '\n')
        print(f'updated {snap_path.relative_to(ROOT)}')
    else:
        expected_snapshot = json.loads(snap_path.read_text())
        if snapshot != expected_snapshot:
            snapshot_ok = False
            print('FAIL tests/expected-matches.json differs (run with --update if intentional)')
    total = len(cases) * len(profiles)
    print(f'\n{total - failures}/{total} passed ({len(cases)} names, {len(profiles)} profiles)')
    return 1 if failures or not snapshot_ok else 0


if __name__ == '__main__':
    sys.exit(main())
