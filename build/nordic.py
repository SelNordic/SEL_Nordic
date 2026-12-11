#!/usr/bin/env python3
"""Generates the Nordic synced files consumed by AIOStreams.

    nordic/regexes.json                            ranked regex patterns, shared (names only, score 0)
    nordic/<profile>/expressions.json              ranked stream expressions (scores + formatter tags)
    nordic/<profile>/preferred-expressions.json    preferred stream expressions ("always on top" buckets)

There's one profile per main language: norwegian, swedish and danish. They use
the same rules, with the main language ranked above the other two.

Patterns are compiled by AIOStreams with JavaScript's native RegExp. They are
kept to the subset that also behaves identically in Python's `re` (fixed-width
lookbehinds only, no named groups) so tests/test_regexes.py can verify them
locally; tests/test_regexes.mjs verifies them again with Node in CI.

Run: python3 build/nordic.py
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'nordic'
VERSION = '1.3.0'

# ---------------------------------------------------------------------------
# Building blocks
# ---------------------------------------------------------------------------
B = r'(?<![a-z0-9])'  # token start (\b treats "_" as a word char, release names don't)
E = r'(?![a-z0-9])'  # token end
SEP = r'[ ._\-\[\]()+,&]'
# "NORWEGiAN.SUBS" / "SWEDiSH.SUBPACK" are subtitle tags, not audio.
SUB = r'sub(?:s|bed|titles?|titled|pack)?'
NOT_SUB = rf'(?![ ._\-]?{SUB}{E})'
SUB_TAG = rf'[ ._\-]?(?:subs?|subbed|subtitle[sd]?|subpack){E}'

# Something that only appears after the title: year, episode marker.
ANCHOR = (
    r'(?:(?:19|20)\d{2}|S\d{1,2}(?:[ ._\-]?E\d{1,4})*|EP?\d{1,4}'
    r'|Season[ ._\-]?\d{1,2})'
)
# Or the tag sits right in front of technical tokens (no-year folder names).
TECH = (
    r'(?:\d{3,4}[pi]|4K|UHD|WEB(?:[ ._\-]?(?:DL|Rip))?|Blu[ ._\-]?Ray|BD(?:Rip)?|BRRip'
    r'|DVD(?:Rip|R|5|9)?|HDTV|PDTV|Remux|[xh][ .]?26[456]|HEVC|AVC|PAL|NTSC'
    r'|DDP?[ .]?\d|EAC3|AAC|AC3|DTS|TrueHD|iNTERNAL|PROPER|REPACK|READ[ .]?NFO'
    r'|SUBPACK|DUBBED|SUBBED|MULTi|DUAL|COMPLETE)'
)


def tagged(token, not_sub=True, tail_extra=''):
    """`token` used as a release tag, i.e. outside the title.

    "Nordic.Murders.S01E09.1080p" must not count as a NORDiC release, while
    "Movie.2023.NORDiC.1080p" and "Movie.NORDiC.1080p.WEB" must.
    """
    tail = E + (NOT_SUB if not_sub else '') + tail_extra
    # The second form only applies when no year/episode marker follows the
    # token: a tag never precedes the year, a title word ("Norwegian.Wood.2010") does.
    return (
        rf'(?:{B}{ANCHOR}{E}.*?{B}(?:{token}){tail}'
        rf'|{B}(?:{token}){tail}(?!.*{B}{ANCHOR}{E})(?:{SEP}+[a-z0-9]+){{0,2}}?{SEP}+{TECH}{E})'
    )


# AIOStreams' DEFAULT_REPOST_SUFFIXES (packages/core/src/utils/constants.ts). It
# strips these when parsing names, but ranked regexes see the raw name.
REPOST_SUFFIXES = [
    'RP', '1', 'NZBGeek', r'\[N-Z-B\]', 'Obfuscated', 'Obfuscation', 'Scrambled', 'sample',
    'Pre', 'postbot', 'xpost', 'Rakuv[a-z0-9]*', 'WhiteRev', 'BUYMORE', 'AsRequested',
    'AlternativeToRequested', 'GEROV', 'Z0iDS3N', 'Chamele0n', '4P', '4Planet', 'AlteZachen',
    'RePACKPOST', 'FTP', 'xpo',
]


def group(*groups):
    """Release group at the end of the name, optionally followed by a "(1)" copy
    marker, usenet repost suffixes ("-xpost") and a file extension on either
    side of those ("EGEN.mkv-xpost", "EGEN-xpost.mkv")."""
    return (
        rf'-(?:{"|".join(groups)})(?:\(\d+\))?(?:\.[a-z0-9]{{2,4}})?'
        rf'(?:-(?:{"|".join(REPOST_SUFFIXES)}))*(?:\.[a-z0-9]{{2,4}})?$'
    )


def js(body, flags='i'):
    return f'/{body}/{flags}'


# Three-letter / two-letter language codes seen in Nordic code lists
# ("NOR.ENG", "FI.NO.SE", "NO.SWE.DK"). Weak codes are also ordinary words, so
# they need more context.
LANGUAGES = {
    'Norwegian': {
        'code': 'NO',
        'strong': 'nor|nob|nno',
        'weak': 'no',
        'audio': 'norwegian|norsk|bokmaal|nynorsk',
        'sub_words': 'nor|norwegian|norsk',
        'sub_phrases': r'norsk[ ._\-]?(?:tekst|undertekst(?:er)?)',
        'groups': [
            'ALTiTV', 'ANKERHANSEN', 'BAKFYLLA', 'CURRYKETCHUP', 'ELIMINERING',
            'HENRETTELSE', 'KOSEKVELD', 'LEiEFiLM', 'LUSEKOFTA', 'NORKiDS', 'NORPiLT',
            'NORSTREAM', 'PRUTTEGUTT', 'SKRiTT', 'SMAAPLUKK', 'TvNORGE', 'WAEGGA',
        ],
    },
    'Swedish': {
        'code': 'SE',
        'strong': 'swe',
        'weak': 'se',
        'audio': 'swedish|svensk|svenska',
        'sub_words': 'swe|swedish|svensk',
        'sub_phrases': r'svensk[ ._\-]?text|svenska[ ._\-]?undertexter',
        'groups': [
            'AVRATTNING', 'CCCAM', 'DECAPiTATiON', 'NORUSH', 'OLLONBORRE', 'SWEKiDS', 'sweHD',
        ],
    },
    'Danish': {
        'code': 'DK',
        'strong': 'dan|dk',
        'weak': None,
        'audio': 'danish|dansk',
        'sub_words': 'dk|dan|danish|dansk',
        'sub_phrases': r'danske?[ ._\-]?(?:tekst|undertekster)',
        'groups': [
            'BALLIN', 'DANES', 'DiViSiON', 'DKD', 'DKiDS', 'FELTET', 'FRiSPARK', 'HYGGE',
            'iMCARE', 'INDKAST', 'SKANK', 'TVBYEN',
        ],
    },
}
# The group lists above only have groups that tagged a Nordic language on 100%
# of the releases sampled from PreDB (Nov 2026, 100 most recent releases each).
# Mixed-language groups (HDNORDiC, NORDiCHD, TUSAHD, TWA, PRiNCE, ...) are
# deliberately left out. This one releases in both Norwegian and Swedish, so it
# never counts as the main language by name alone.
MIXED_GROUPS = ['EXEKVERING']


def codes(language):
    lang = LANGUAGES[language]
    return '(?:' + '|'.join(filter(None, (lang['strong'], lang['weak']))) + ')'


ANY_NORDIC_CODE = rf'(?:fin|fi|{"|".join(codes(name) for name in LANGUAGES)})'
# Codes that are rarely words in a title. "no", "se", "fi" and "en" often are,
# and "Dan" is a name.
CLEAR_CODE = r'(?:nor|nob|nno|swe|dk)'
ANY_CODE = (
    r'(?:eng|en|nor|nob|nno|no|swe|se|sv|dan|dk|da|fin|fi|isl|ice|is'
    r'|ger|deu|de|fre|fra|fr|spa|es|ita|it|jpn|ja|kor|rus|pol|dut|nld|nl)'
)
# Prevent "ENG.NOR.DK.SUBS" from backtracking to "ENG.NOR" past ".DK". The
# separator before SUB is required: "NOR.ENG.NORSUB" is audio plus a subtitle tag.
CODE_NOT_SUB = rf'(?!(?:{SEP}{ANY_CODE})*{SEP}+{SUB}{E})'


def has(code, pool=ANY_CODE):
    """Lookahead: the code list starting here (made of `pool` codes) contains `code`."""
    return rf'(?=(?:{pool}{SEP})*{code}{E})'


def english_codes(language):
    """Code lists with English and `language`: "NOR.ENG", "ENG-SWE-DAN". "EN" is
    also a word ("En.No.Se.Que"), so it only counts with a clear Nordic code."""
    code = codes(language)
    return tagged(
        rf'eng(?:{SEP}{ANY_CODE})*?{SEP}{code}'
        rf'|{code}(?:{SEP}{ANY_CODE})*?{SEP}eng'
        rf'|{has("en")}{has(code)}{has(CLEAR_CODE)}{ANY_CODE}(?:{SEP}{ANY_CODE})+',
        not_sub=False,
        tail_extra=CODE_NOT_SUB,
    )


def nordic_codes(language):
    """Nordic-only code lists with `language`: "FI.NO.SE", "NO.SWE.DK". They need
    a clear code (or FIN), DAN in a list of 3+, or all of FI, NO and SE, so
    titles like "No.Se.Sabe", "Se.No.Se" and "Dan.No.More" don't match."""
    nordic = ANY_NORDIC_CODE
    fi_no_se = ''.join(has(c, nordic) for c in ('fi', 'no', 'se'))
    return tagged(
        rf'{has(codes(language), nordic)}(?:'
        rf'{has(f"(?:{CLEAR_CODE}|fin)", nordic)}{nordic}(?:{SEP}{nordic})+'
        rf'|(?:{has("dan", nordic)}|{fi_no_se}){nordic}(?:{SEP}{nordic}){{2,}})',
        not_sub=False,
        tail_extra=CODE_NOT_SUB,
    )


def subtitles(language):
    """Subtitle tags ("NORSUB", "SWEDiSH.SUBS") and code lists with `language`
    before SUBS, which covers the whole list ("NO.SE.DK.SUBS"). A lone "NO.SUBS"
    or "ENG.NO.SUBS" may mean there are none, so a weak code needs a code after
    it or another Nordic one before."""
    lang = LANGUAGES[language]
    lists = rf'(?:{lang["strong"]})(?:{SEP}{ANY_CODE})*'
    if lang['weak']:
        others = '|'.join(codes(name) for name in LANGUAGES if name != language)
        lists += rf'|{lang["weak"]}(?:{SEP}{ANY_CODE})+|(?:fin|fi|{others}){SEP}{lang["weak"]}'
    return (
        rf'{B}(?:{lang["sub_words"]}){SUB_TAG}|{B}(?:{lang["sub_phrases"]}){E}|'
        + tagged(rf'(?:{lists}){SEP}+{SUB}', not_sub=False)
    )


# ---------------------------------------------------------------------------
# Profiles
# ---------------------------------------------------------------------------
# Group tiers, like Vidhin's English T1/T2/T3. Tamtaro sorts by resolution and
# source before score, so a tier only decides between releases of the same
# resolution and source.
#   T1/T2  hand-picked groups. They get a bonus even without a language tag,
#          and have their own "Priority Group" sort bucket.
#   T3     scene WEB groups that tag a Nordic language on everything. Only a
#          small bonus, so they don't join the priority bucket.
# T1 and T2 are the P2P groups, plus scene groups that cover something no one
# else does (Norwegian dubs of kids' films and series).
# Scene groups that release HDTV, SD or mostly sports (ALTiTV, NORPiLT, SKRiTT,
# TvNORGE, CCCAM, sweHD, DiViSiON, FELTET, FRiSPARK, iMCARE) get no tier;
# Tamtaro already ranks those sources lower. Names in SHARED_NAME_GROUPS are
# also used by unrelated non-Nordic groups (e.g. Liar.S01E06...-PANDEMONiUM),
# so they need a Nordic marker too.
# T1 and T2 match Vidhin's English Web T1/T2 (1700/1650), so a Nordic group
# counts as much as a good English one: enough to beat DV (1000) or a small
# audio step, not TrueHD Atmos over DD+.
GROUP_SCORES = {'T1': 1700, 'T2': 1650, 'T3': 1000}
PRIORITY_TIERS = ('T1', 'T2')
T1_GROUPS = ['CiUHD', 'EGEN', 'NORViNE']
T2_GROUPS = ['DUMMESCHWEDEN', 'GRANiTEN', 'VideoGod', 'YOLAND']
T3_GROUPS = [
    # Norwegian
    'ANKERHANSEN', 'BAKFYLLA', 'CURRYKETCHUP', 'ELIMINERING', 'HENRETTELSE', 'KOSEKVELD', 'LEiEFiLM',
    'LUSEKOFTA', 'NORKiDS', 'NORSTREAM', 'PRUTTEGUTT', 'SMAAPLUKK', 'WAEGGA',
    # Swedish
    'AVRATTNING', 'DECAPiTATiON', 'NORUSH', 'OLLONBORRE', 'SWEKiDS',
    # Danish
    'BALLIN', 'DANES', 'DKD', 'DKiDS', 'HYGGE', 'INDKAST', 'SKANK', 'TVBYEN',
    # Norwegian and Swedish
    'EXEKVERING',
]
SHARED_NAME_GROUPS = ['PANDEMONiUM', 'RARE']  # Nordic P2P groups
SHARED_NAME_TIER = 'T2'


def _tiers(t2_extra):
    """A version's group tiers. Groups promoted to T2 leave T3."""
    return {
        'T1': T1_GROUPS,
        'T2': sorted(T2_GROUPS + t2_extra, key=str.lower),
        'T3': [g for g in T3_GROUPS if g not in t2_extra],
    }


# BARNEFiLM and NORKiDS release Norwegian dubs of kids' films and series, so
# they're only priority groups in the Norwegian version. OLLONBORRE and BALLIN are the strongest current scene
# groups in their own language (1080p/2160p WEB, active in 2026).
PROFILES = {
    'norwegian': {'language': 'Norwegian', 'groups': _tiers(['BARNEFiLM', 'NORKiDS'])},
    'swedish': {'language': 'Swedish', 'groups': _tiers(['OLLONBORRE'])},
    'danish': {'language': 'Danish', 'groups': _tiers(['BALLIN'])},
}

REPO_NAME = 'SelNordic/SEL_Nordic'
HEADER = f'𝙽𝚘𝚛𝚍𝚒𝚌 𝚁𝚎𝚕𝚎𝚊𝚜𝚎𝚜 v{VERSION} [github.com/{REPO_NAME}]'

REGEXES = [
    # Header entry that never matches, same convention as upstream.
    {'name': HEADER, 'pattern': '/^(?!)$/i'},

    # --- language tags (audio) ---
    {'name': 'Nordic Tag', 'pattern': js(tagged(r'nordic'))},
    {'name': 'English Audio', 'pattern': js(tagged(r'eng|english'))},
    {'name': 'Multi Audio', 'pattern': js(tagged(r'multi|multi[ ._\-]?audio|dual[ ._\-]?audio|dual'))},
    {'name': 'Nordic Subs', 'pattern': js(rf'{B}nordic{SUB_TAG}')},

    # --- dubs and foreign-language editions ("DUBBED", "PLDUB", "SUBFRENCH", "VOSTFR") ---
    {
        'name': 'Foreign Version',
        'pattern': js(tagged(
            r'[a-z]{0,8}dub(?:bed|s)?|vost[a-z]{0,3}'
            r'|sub(?:french|german|ita|italian|spanish|esp|pl|cz|nl|dutch)'
            r'|(?:french|german|italian|spanish|polish|czech|dutch)[ ._\-]?sub(?:s|bed)?',
            not_sub=False,
        )),
    },
]
for _name, _lang in LANGUAGES.items():
    REGEXES += [
        {'name': f'{_name} Audio', 'pattern': js(tagged(_lang['audio']))},
        {'name': f'{_name}+English Codes', 'pattern': js(english_codes(_name))},
        {'name': f'{_name} Codes', 'pattern': js(nordic_codes(_name))},
        {'name': f'{_name} Subs', 'pattern': js(subtitles(_name))},
        # Fallback for untagged names.
        {'name': f'{_name} Groups', 'pattern': js(group(*_lang['groups']))},
    ]
REGEXES.append({'name': 'Mixed Nordic Groups', 'pattern': js(group(*MIXED_GROUPS))})
for _profile in PROFILES.values():
    for _tier, _groups in _profile['groups'].items():
        REGEXES.append({'name': f'{_profile["language"]} Group {_tier}', 'pattern': js(group(*_groups))})
REGEXES.append({'name': 'Shared Name Groups', 'pattern': js(group(*SHARED_NAME_GROUPS))})
for r in REGEXES:
    r['score'] = 0

# ---------------------------------------------------------------------------
# Shared SEL fragments
# ---------------------------------------------------------------------------
def matched(*names, streams='streams'):
    return f'regexMatched({streams}, ' + ', '.join(f"'{n}'" for n in names) + ')'


def track(*languages):
    """Streams whose media info lists a main audio track in one of `languages`."""
    return f"audioTrack(streams, 'lang={'|'.join(languages)}', '!commentary', '!visualImpaired')"


def both(a, b):
    """Streams in both `a` and `b`; SEL has no intersection function."""
    return f'negate(negate({b}, {a}), {a})'


def original(*languages):
    return '(' + ' or '.join(f"originalLanguage == '{name}'" for name in languages) + ')'


def rse(*names):
    """Streams that an earlier ranked expression already matched."""
    return 'rseMatched(streams, ' + ', '.join(f"'{n}'" for n in names) + ')'


# Upstream penalises these with -10000, which the Nordic scores would cancel
# out, so they get no Nordic score or bucket. Ranked regexes run before ranked
# expressions, so Vidhin's names can be used here; build_template.py checks that
# they still exist. Conditions mirror upstream. x265 and device-specific
# penalties are preferences rather than junk, so they're left out.
JUNK_MOVIE = ['LQ (Radarr)', 'LQ (Release Title) (Radarr)', 'Extras (Radarr)', 'Generated Dynamic HDR']
JUNK_SERIES = ['LQ (Sonarr)', 'LQ (Release Title) (Sonarr)', 'Extras (Sonarr)']
JUNK_ANY = ['BR-DISK', 'Upscaled', '3D']
UPSTREAM_REGEXES = JUNK_MOVIE + JUNK_SERIES + JUNK_ANY

JUNK = (
    f"merge((queryType == 'movie' ? {matched(*JUNK_MOVIE)} : []), "
    f"(queryType == 'series' ? {matched(*JUNK_SERIES)} : []), "
    f"(isAnime ? [] : {matched(*JUNK_ANY)}))"
)
NOT_FOREIGN = "negate(regexMatched(streams, 'Foreign Version'), {})"


# ---------------------------------------------------------------------------
# Ranked stream expressions: each stream matches at most one Nordic tier; the
# priority group bonus comes on top. They run in order, so later ones can use
# rseMatched() to skip streams an earlier one took. Names inside /*...*/ show up in
# {stream.rseMatched} and are what the preferred expressions below refer to.
#
# Upstream scores add up (Atmos alone is 5000), so score gaps can't enforce the
# tier order. The preferred expressions do that.
# ---------------------------------------------------------------------------
def tier_names(profile):
    """The profile's tiers, best first, e.g. NO Multi, SE/DK Multi, NO Subs, SE/DK Subs."""
    main = PROFILES[profile]['language']
    main_code = LANGUAGES[main]['code']
    other = '/'.join(lang['code'] for name, lang in LANGUAGES.items() if name != main)
    return [f'{main_code} Multi', f'{other} Multi', f'{main_code} Subs', f'{other} Subs']


def group_names():
    """Ranked expression names for the group tiers, e.g. Group T1."""
    return [f'Group {tier}' for tier in GROUP_SCORES]


def priority_names():
    return [f'Group {tier}' for tier in PRIORITY_TIERS]


def has_priority(profile):
    return any(PROFILES[profile]['groups'][tier] for tier in PRIORITY_TIERS)


def expressions(profile):
    main = PROFILES[profile]['language']
    others = [name for name in LANGUAGES if name != main]
    tiers = tier_names(profile)

    main_audio = matched(f'{main} Audio', f'{main} Groups')
    other_audio = matched(
        *(f'{name} Audio' for name in others), *(f'{name} Groups' for name in others),
        'Mixed Nordic Groups',
    )
    main_subs = ['Nordic Tag', 'Nordic Subs', f'{main} Codes', f'{main} Subs']
    other_codes = [f'{name} Codes' for name in others]

    # Tier 1: original Nordic audio, or Nordic + English multi-audio (from the
    # name or from the actual audio tracks).
    main_multi = 'merge(' + ', '.join([
        # Nordic title with subs in the main language: Nordic audio that viewers
        # can follow, unless it's marked as a foreign dub/sub edition.
        f'({original(*LANGUAGES)} ? {NOT_FOREIGN.format(matched(*main_subs))} : [])',
        # Untagged releases of titles in the main language have that audio,
        # unless they're dubbed or made for another language.
        f'({original(main)} ? merge({main_audio}, '
        + NOT_FOREIGN.format(f"language(streams, '{main}', 'Unknown')") + ') : [])',
        matched('English Audio', 'Multi Audio', streams=f"merge({matched('Nordic Tag')}, {main_audio})"),
        matched(f'{main}+English Codes'),
        both(track(main), track('English')),
    ]) + ')'
    other_multi = 'merge(' + ', '.join([
        f'({original(*others)} ? merge({other_audio}, {NOT_FOREIGN.format(matched(*other_codes))}) : [])',
        matched('English Audio', 'Multi Audio', streams=other_audio),
        matched(*(f'{name}+English Codes' for name in others)),
        both(track(*others), track('English')),
    ]) + ')'
    # Tier 2: Nordic subtitles (NORDiC alone is by convention original audio +
    # Nordic subs).
    other_subs = matched(*(f'{name} Subs' for name in others), *other_codes)
    matches = [main_multi, other_multi, matched(*main_subs), other_subs]

    result = [{'expression': f'/*#{HEADER}*/ []', 'score': 0, 'enabled': True}]
    for i, (name, streams, score) in enumerate(zip(tiers, matches, (11000, 10500, 10000, 9500))):
        skip = f'merge({JUNK}, {rse(*tiers[:i])})' if i else JUNK
        result.append({'expression': f'/*{name}*/ negate({skip}, {streams})', 'score': score, 'enabled': True})

    # Group tiers. Not limited to the tiers above: BARNEFiLM only releases
    # Norwegian dubs, which would otherwise get no boost at all.
    markers = ['Nordic Tag', 'Nordic Subs'] + [
        f'{name}{kind}' for name in LANGUAGES for kind in (' Audio', '+English Codes', ' Codes', ' Subs')
    ]
    for tier, score in GROUP_SCORES.items():
        parts = []
        if PROFILES[profile]['groups'][tier]:
            parts.append(matched(f'{main} Group {tier}'))
        if tier == SHARED_NAME_TIER:
            parts.append(matched(*markers, streams=matched('Shared Name Groups')))
        if not parts:
            continue
        streams = f"merge({', '.join(parts)})" if len(parts) > 1 else parts[0]
        result.append({
            'expression': f'/*Group {tier}*/ negate({JUNK}, {streams})', 'score': score, 'enabled': True,
        })

    # Nordic dub of a foreign title (no English/multi marker). Off by default.
    taken = tiers + (priority_names() if has_priority(profile) else [])
    result.append({
        'expression': (
            f'/*Nordic Dub*/ {original(*LANGUAGES)} ? [] : '
            f'negate(merge({JUNK}, {rse(*taken)}), merge({main_audio}, {other_audio}))'
        ),
        'score': 9000,
        'enabled': False,
    })
    return result


# ---------------------------------------------------------------------------
# Preferred stream expressions: placed before Tamtaro's PSEs so the
# `streamExpressionMatched` sort key (which runs before resolution) puts
# Nordic releases above everything else. First match wins, so the order here is
# the ranking. Ranked expressions are computed first, so rseMatched() works, and
# a disabled one (Nordic Dub) simply matches nothing. Uncached debrid is left to
# the upstream buckets, mirroring Tamtaro's own PSE layout.
# ---------------------------------------------------------------------------
def preferred_expressions(profile):
    # The "Priority Group" bucket takes T1 and T2 groups; T3 has no bucket.
    buckets = [(name, [name]) for name in tier_names(profile)]
    if has_priority(profile):
        buckets.append(('Priority Group', priority_names()))
    buckets.append(('Nordic Dub', ['Nordic Dub']))
    return [
        {'expression': f'/*#{HEADER}*/ []', 'enabled': True},
        {'expression': '/*#Nordic → Rest. Uses "Stream Expressions" in Sort Order*/ []', 'enabled': True},
    ] + [
        {'expression': f"/*{name}*/ negate(type(uncached(streams),'debrid'), {rse(*names)})", 'enabled': True}
        for name, names in buckets
    ]


def main():
    files = {'regexes.json': REGEXES}
    for profile in PROFILES:
        files[f'{profile}/expressions.json'] = expressions(profile)
        files[f'{profile}/preferred-expressions.json'] = preferred_expressions(profile)
    for name, data in files.items():
        path = OUT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
        print(f'wrote nordic/{name} ({len(data)} entries)')


if __name__ == '__main__':
    main()
