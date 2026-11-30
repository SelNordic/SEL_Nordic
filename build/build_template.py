#!/usr/bin/env python3
"""Builds template/<profile>.json from Tamtaro's upstream template, one per
profile in build/nordic.py (norwegian, swedish, danish).

Upstream (Tam-Taro/SEL-Filtering-and-Sorting) is fetched fresh on every run
and only patched, never forked, so its filtering/sorting logic, SELect Engine
and Vidhin's regexes keep coming from their own synced URLs. The patch:

  * gives each template its own id/name so it sits next to Tamtaro's
  * defaults languages to the main language, the other two, then English
  * adds two import options: Nordic Priority (top/tier/off) and Nordic Dubs
  * syncs nordic/regexes.json + the profile's expressions.json into the ranked lists
  * for "top", puts the profile's preferred-expressions.json in front of Tamtaro's
    PSEs and keeps the "Stream Expressions" sort key (which runs before
    resolution) enabled, so Nordic releases sort above everything else

Versions are worked out from the last commit (see next_version), so a scheduled
run can publish upstream changes unattended. Whenever upstream no longer fits
the patch, the build stops and the published templates stay as they are.

Run: python3 build/build_template.py [--upstream path/to/upstream.json]
"""
import argparse
import copy
import json
import pathlib
import re
import subprocess
import sys
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nordic  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'template'

UPSTREAM_URL = (
    'https://raw.githubusercontent.com/Tam-Taro/SEL-Filtering-and-Sorting/'
    'refs/heads/main/Tamtaro-All-Templates-for-AIOStreams.json'
)
RAW = f'https://raw.githubusercontent.com/{nordic.REPO_NAME}/main'
REPO = f'https://github.com/{nordic.REPO_NAME}'
REGEX_URL = f'{RAW}/nordic/regexes.json'

NORDIC_ON = 'inputs.nordicPriority != off'
NORDIC_TOP = 'inputs.nordicPriority == top'
# Only the visible sorting section counts, as the hidden one keeps its default.
# AIOStreams conditions don't support parentheses; `and` binds tighter than `or`.
REMUX_BOOST = (
    'services and inputs.sorting.1080PRemuxBoost == default '
    'or !services and inputs.sortingP2P.1080PRemuxBoost == default'
)


def nordic_inputs(profile):
    language = nordic.PROFILES[profile]['language']
    priority = nordic.has_priority(profile)
    return [
        {
            'id': 'nordicPriority',
            'name': 'Nordic Priority',
            'description': (
                f'How strongly Nordic releases are prioritised, with {language} ranked highest. '
                '**Always on top** (default): Nordic + English multi-audio first, then Nordic-subbed releases, '
                + ('then other releases from priority groups, ' if priority else '')
                + 'then everything else, regardless of resolution or quality (cached still comes before uncached). '
                '**Within resolution/quality**: Nordic releases only win against releases of the '
                'same resolution and quality, like the upstream German/French profiles. '
                '**Off**: no Nordic logic, behaves exactly like Tamtaro\'s template.'
            ),
            'type': 'select',
            'required': False,
            'default': 'top',
            'options': [
                {'value': 'top', 'label': 'Always on top'},
                {'value': 'tier', 'label': 'Within resolution/quality'},
                {'value': 'off', 'label': 'Off'},
            ],
        },
        {
            'id': 'nordicDubs',
            'name': 'Boost Nordic Dubs',
            'description': (
                'Also boost Norwegian/Swedish/Danish dubs of foreign titles that carry no English '
                'or multi-audio marker (e.g. kids\' releases). They rank below Nordic-subbed '
                + ('and priority group ' if priority else '')
                + 'releases but above everything else. Ignored when Nordic Priority is Off.'
            ),
            'type': 'boolean',
            'required': False,
            'default': False,
        },
    ]


def check_upstream_regexes():
    """The junk rules use Vidhin's regex names. A renamed regex would silently
    match nothing, so stop the build instead. The German list, which the
    template switches to when German is selected, needs them too."""
    for language in ('English', 'German'):
        url = f'https://raw.githubusercontent.com/Vidhin05/Releases-Regex/main/{language}/regexes.json'
        with urllib.request.urlopen(url, timeout=60) as r:
            names = {item['name'] for item in json.load(r)}
        missing = [n for n in nordic.UPSTREAM_REGEXES if n not in names]
        if missing:
            raise SystemExit(f'{language} regexes no longer include {missing}; update build/nordic.py')


def load_upstream(path):
    if path:
        return json.loads(pathlib.Path(path).read_text())
    with urllib.request.urlopen(UPSTREAM_URL, timeout=60) as r:
        return json.load(r)


def find_input(inputs, input_id):
    for i, item in enumerate(inputs):
        if item.get('id') == input_id:
            return i, item
    raise KeyError(f'upstream template has no input {input_id!r}; patch needs updating')


def patch_metadata(meta, profile):
    """Sets everything except the version, which depends on the result."""
    upstream_version = meta['version']
    language = nordic.PROFILES[profile]['language']
    others = [name for name in nordic.LANGUAGES if name != language]
    meta['id'] = f'selnordic.{profile}'
    meta['name'] = f'Nordic SEL Setup - {language} (Tamtaro)'
    meta['author'] = 'SelNordic + Tamtaro'
    meta['changelogUrl'] = f'{RAW}/CHANGELOG.md'
    meta['description'] = (
        f'[Tamtaro\'s Complete SEL Setup](https://git.tamtaro.de) v{upstream_version} with '
        f'{language} and other Nordic releases prioritised. See [GitHub]({REPO}).\n\n'
        ' * Nordic + English multi-audio (e.g. NORDiC.ENG) → Nordic subs → everything else.\n'
        f' * {language} ranks above {"/".join(others)} within each tier.\n'
        ' * Choose how strongly Nordic releases are prioritised during import.\n'
        ' * Everything else is Tamtaro\'s template with [Vidhin\'s Regexes]'
        '(https://github.com/Vidhin05/Releases-Regex), unchanged and auto-synced.\n'
        ' * **ⓘ For catalogs, check out Tamtaro\'s GitHub for AIOMetadata configs.**'
    )

    inputs = meta['inputs']
    for header in ('header.intro', 'header.p2p'):
        _, item = find_input(inputs, header)
        item['name'] = f'Nordic ({language}) ' + item['name']

    _, languages = find_input(inputs, 'languages')
    languages['default'] = [language, *others, 'English']
    missing = set(languages['default']) - {o['value'] for o in languages['options']}
    if missing:
        raise SystemExit(f'upstream language options no longer include {missing}')

    # The patched conditions depend on these, and a missing one is just false.
    for section in ('sorting', 'sortingP2P'):
        _, item = find_input(inputs, section)
        _, boost = find_input(item['subOptions'], '1080PRemuxBoost')
        if 'default' not in {o['value'] for o in boost['options']}:
            raise SystemExit(f'{section}.1080PRemuxBoost no longer has a "default" option')

    idx, _ = find_input(inputs, 'strictLanguage')
    inputs[idx + 1:idx + 1] = nordic_inputs(profile)


def prepend(items, *new):
    items[0:0] = list(new)


def patch_sort(node):
    """Keep the "Stream Expressions" sort key whenever Nordic priority is "top".
    Returns how many sort keys were found."""
    found = 0
    if isinstance(node, dict):
        if node.get('key') == 'streamExpressionMatched':
            found += 1
            if '__if' in node:
                node['__if'] = f'{NORDIC_TOP} or {node["__if"]}'
        node = list(node.values())
    if isinstance(node, list):
        found += sum(patch_sort(value) for value in node)
    return found


def patch_config(config, profile):
    # Upstream records its own template as applied here. AIOStreams adds this
    # template's record on import, so keeping upstream's would also offer its
    # updates, and applying one would remove the Nordic setup. It's emptied
    # rather than removed so that records from earlier imports are cleared too.
    config['appliedTemplates'] = []

    expr_url = f'{RAW}/nordic/{profile}/expressions.json'
    pse_url = f'{RAW}/nordic/{profile}/preferred-expressions.json'

    config['syncedRankedRegexUrls'].append({'__if': NORDIC_ON, '__value': [REGEX_URL]})
    config['syncedRankedStreamExpressionUrls'].append({'__if': NORDIC_ON, '__value': [expr_url]})

    ranked = config['rankedStreamExpressions']['__value']
    prepend(
        ranked,
        {'__if': NORDIC_ON, 'expression': f'/*#{nordic.HEADER}*/ []', 'score': 0, 'enabled': True},
        {'__if': NORDIC_ON, 'expression': f'<SYNCED: {expr_url}>', 'score': 0, 'enabled': True},
    )

    overrides = config['selOverrides']['__value']
    dub = next(e for e in nordic.expressions(profile) if e['expression'].startswith('/*Nordic Dub*/'))
    overrides.append({
        '__if': f'{NORDIC_ON} and inputs.nordicDubs',
        'expression': dub['expression'],
        'exprNames': ['Nordic Dub'],
        'disabled': False,
    })

    # Tamtaro's PSEs were always on and only took effect through the sort key;
    # now that "top" keeps the key on, gate them on their own option instead.
    upstream_pse_urls = config['syncedPreferredStreamExpressionUrls']
    if not upstream_pse_urls or not all(isinstance(url, str) for url in upstream_pse_urls):
        raise SystemExit('upstream syncedPreferredStreamExpressionUrls is no longer a plain list of URLs')
    for item in config['preferredStreamExpressions']:
        if '__if' in item:
            raise SystemExit('an upstream preferred expression now has its own condition')
        if '<SYNCED:' in item['expression'] or item['expression'].startswith('/*'):
            item['__if'] = REMUX_BOOST
        else:
            raise SystemExit(f'unexpected upstream preferred expression: {item["expression"][:80]}')
    config['syncedPreferredStreamExpressionUrls'] = [
        {'__if': NORDIC_TOP, '__value': [pse_url]},
        {'__if': REMUX_BOOST, '__value': list(upstream_pse_urls)},
    ]
    prepend(
        config['preferredStreamExpressions'],
        {'__if': NORDIC_TOP, 'expression': f'/*#{nordic.HEADER}*/ []', 'enabled': True},
        {'__if': NORDIC_TOP, 'expression': f'<SYNCED: {pse_url}>', 'enabled': True},
    )

    if patch_sort(config['sortCriteria']) < 3:  # cached, uncached and global
        raise SystemExit('upstream sort order has fewer "streamExpressionMatched" keys than expected')


def check_conditions(node, input_ids, path='template'):
    """Mirrors the `__if` checks in AIOStreams' template validator
    (packages/frontend/src/lib/templates/validator.ts), whose errors block the
    import. Also catches unbalanced parentheses; balanced ones can be part of
    a value, such as "Tamtaro (Default)"."""
    if isinstance(node, dict):
        if '__if' in node:
            condition = node['__if']
            if not isinstance(condition, str) or not condition.strip():
                raise SystemExit(f'{path}.__if must be a non-empty string')
            for part in re.split(r' and | or | xor ', condition.strip()):
                words = part.strip().removeprefix('!').split()
                ref = words[0] if words else ''
                ns, _, key = ref.partition('.')
                ok = ref == 'services' or (ns in ('inputs', 'services') and key)
                if ns == 'inputs':
                    ok = ok and key.split('.')[0] in input_ids
                if not ok or part.count('(') != part.count(')'):
                    raise SystemExit(f'{path}.__if: invalid condition {part!r} in {condition!r}')
        for key, value in node.items():
            check_conditions(value, input_ids, f'{path}.{key}')
    elif isinstance(node, list):
        for i, value in enumerate(node):
            check_conditions(value, input_ids, f'{path}[{i}]')


def check_schema(template):
    """Limits from AIOStreams' TemplateSchema (packages/core/src/db/schemas.ts);
    a template breaking them is silently missing from the wizard."""
    meta = template['metadata']
    limits = {'id': 100, 'name': 100, 'description': 1000, 'author': 20, 'category': 20}
    for field, limit in limits.items():
        if not 1 <= len(meta[field]) <= limit:
            raise SystemExit(f'metadata.{field} is {len(meta[field])} chars, limit {limit}')
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', meta['version']):
        raise SystemExit(f'metadata.version {meta["version"]!r} is not X.Y.Z')
    ids = [i['id'] for i in meta['inputs']]
    if len(ids) != len(set(ids)):
        raise SystemExit('duplicate input ids')
    check_conditions(template, set(ids))
    if template['config'].get('appliedTemplates') != []:
        raise SystemExit('config.appliedTemplates must be empty')


def committed_template(profile):
    """The template in the last commit, or None if there isn't one."""
    path = f'template/{profile}.json'
    if not subprocess.run(
        ['git', 'ls-tree', '--name-only', 'HEAD', path], cwd=ROOT, capture_output=True, text=True,
    ).stdout.strip():
        return None
    result = subprocess.run(['git', 'show', f'HEAD:{path}'], cwd=ROOT, capture_output=True, check=True)
    return json.loads(result.stdout)[0]


def without_version(template):
    return {**template, 'metadata': {**template['metadata'], 'version': None}}


def parse_version(version):
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', version):
        raise SystemExit(f'upstream version {version!r} is not X.Y.Z')
    return tuple(int(part) for part in version.split('.'))


def next_version(upstream_version, templates, committed):
    """AIOStreams only offers a template update when its version goes up, and only
    accepts plain X.Y.Z. So the last number is upstream's times 100 plus a
    revision: 3.2.13 becomes 3.2.1301. The revision goes up when any template
    changes for another reason, including upstream edits without a new version.
    All profiles share one version."""
    major, minor, patch = parse_version(upstream_version)
    first = (major, minor, patch * 100 + 1)
    versions = [parse_version(t['metadata']['version']) for t in committed.values() if t]
    if not versions:
        return first
    current = max(versions)
    unchanged = all(
        committed[profile]
        and parse_version(committed[profile]['metadata']['version']) == current
        and without_version(committed[profile]) == without_version(template)
        for profile, template in templates.items()
    )
    if unchanged:
        return current
    if first > current:
        return first
    if (current[0], current[1], current[2] // 100) != (major, minor, patch):
        raise SystemExit(f'upstream went back from {current} to {upstream_version}; check it by hand')
    if current[2] % 100 == 99:
        raise SystemExit(f'no revisions left for upstream {upstream_version}')
    return (major, minor, current[2] + 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--upstream', help='use a local copy of the upstream template file')
    args = parser.parse_args()

    check_upstream_regexes()
    upstream = load_upstream(args.upstream)
    if len(upstream) != 1:
        raise SystemExit(f'expected 1 upstream template, got {len(upstream)}')

    templates = {}
    for profile in nordic.PROFILES:
        template = copy.deepcopy(upstream[0])
        patch_metadata(template['metadata'], profile)
        patch_config(template['config'], profile)
        templates[profile] = template

    committed = {profile: committed_template(profile) for profile in templates}
    version = next_version(upstream[0]['metadata']['version'], templates, committed)
    for template in templates.values():
        template['metadata']['version'] = '.'.join(map(str, version))
        check_schema(template)

    # Only write once every template has passed its checks.
    OUT.mkdir(exist_ok=True)
    for profile, template in templates.items():
        (OUT / f'{profile}.json').write_text(json.dumps([template], indent=2, ensure_ascii=False) + '\n')
        print(f'wrote template/{profile}.json ({template["metadata"]["version"]})')


if __name__ == '__main__':
    main()
