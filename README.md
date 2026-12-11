# SEL Nordic

[AIOStreams](https://github.com/Viren070/AIOStreams) templates that rank Norwegian, Swedish and Danish
releases first. There's one for each main language:

| Version | Order within each tier | Template |
|---|---|---|
| **Norwegian** | Norwegian, then Swedish/Danish | [`template/norwegian.json`](template/norwegian.json) |
| **Swedish** | Swedish, then Norwegian/Danish | [`template/swedish.json`](template/swedish.json) |
| **Danish** | Danish, then Norwegian/Swedish | [`template/danish.json`](template/danish.json) |

Everything else comes from
[Tamtaro's SEL Filtering & Sorting](https://github.com/Tam-Taro/SEL-Filtering-and-Sorting) template and
[Vidhin's Releases-Regex](https://github.com/Vidhin05/Releases-Regex): filtering, the SELect Engine,
quality tiers and formatter.

Nothing from upstream is forked. Each template is a snapshot of Tamtaro's template with a small patch,
and is [rebuilt automatically](#automatic-updates) when Tamtaro's changes. Vidhin's regexes and
Tamtaro's SELs still load from their own synced URLs.

## Ranking

The main language is the one the version is named after. The other two rank equally.

| Tier | What it matches | Example (Norwegian version) |
|---|---|---|
| **1. Nordic multi-audio** | A Nordic language plus English in the file's actual audio tracks or in a code list, a Nordic tag together with English or multi audio, a Nordic-language release of a Nordic-original title, an untagged release of a title originally in the main language, or any Nordic-original title with `NORDiC` or subs in the main language | `Movie.2023.NORDiC.ENG.1080p…`, `…NOR.ENG.DDP5.1…`, `Adventure.Film.2014.NORWEGiAN…` |
| **2. Nordic subs** | `NORDiC` on its own (original audio + Nordic subs), `NORDICSUBS`, `NORSUB`, `SWESUB`, `DKsubs`, Nordic code lists (`NO.SWE.DK`) | `The.Driver.1978.NORDiC.PAL.DVDR-TWA` |
| **3. Priority groups** | Anything else from T1 and T2 groups (below), including dubs from T2 groups in the version's own language | `Family.Movie.2024.NORWEGiAN…-BARNEFiLM` |
| 4. Everything else | Tamtaro's normal order (resolution → quality → SEL score → …) | |

In tiers 1 and 2, the main language ranks above the other two. `NORDiC` usually includes all three
languages, so it counts as the main language in every version. Code lists only count for the languages
they name: `SWE.DAN` is Swedish in the Swedish version, Danish in the Danish one, and ranks below
Norwegian in the Norwegian one.

With *Always on top*, each is its own sort bucket, so this holds regardless of resolution or score. With
*Within resolution/quality* only scores are used. Upstream scores add up (Atmos alone is 5000), so the
tier order isn't guaranteed there. The tags show up in the formatter's `rseMatched` line. In the
Norwegian version they're `NO Multi`, `SE/DK Multi`, `NO Subs`, `SE/DK Subs` and `Priority Group`, plus
`Group T1`, `Group T2` or `Group T3` for the release group.

### Group tiers

Release groups are ranked in tiers, the way Vidhin ranks English groups. T1 and T2 get the same bonus as
Vidhin's English Web T1 and T2 groups.

| Tier | Bonus | Groups |
|---|---|---|
| **T1** | +1700 | CiUHD, EGEN, NORViNE |
| **T2** | +1650 | DUMMESCHWEDEN, GRANiTEN, PANDEMONiUM, RARE, VideoGod, YOLAND, plus BARNEFiLM and NORKiDS (Norwegian version), OLLONBORRE (Swedish) and BALLIN (Danish) |
| **T3** | +1000 | Scene WEB groups: ANKERHANSEN, AVRATTNING, BAKFYLLA, BALLIN, CURRYKETCHUP, DANES, DECAPiTATiON, DKD, DKiDS, ELIMINERING, EXEKVERING, HENRETTELSE, HYGGE, INDKAST, KOSEKVELD, LEiEFiLM, LUSEKOFTA, NORKiDS, NORSTREAM, NORUSH, OLLONBORRE, PRUTTEGUTT, SKANK, SMAAPLUKK, SWEKiDS, TVBYEN, WAEGGA |

T1 and T2 are the P2P groups, plus scene groups that release Norwegian dubs of kids' films and series.
A scene group promoted to T2 in one version is only T2 there. T1 and T2 groups are boosted even when they
release dubs or leave out the language tag, and have their own sort bucket (tier 3 above). T3 groups
only get a small bonus and no bucket.

The bonus only decides between releases of the same resolution and quality, because Tamtaro sorts by
those first: a 2160p release from a T3 group beats a 1080p EGEN release in the same tier. Audio and
HDR scores add up too: a T1 bonus beats DV (1000) or DD+ over plain DD, but not TrueHD Atmos (5000)
over DD+, and the 50-point gap between T1 and T2 rarely decides anything. PANDEMONiUM and RARE share their names with unrelated non-Nordic groups, so they only count when
the name also has a Nordic tag.

Scene groups that release HDTV, SD or mostly sports (ALTiTV, CCCAM, DiViSiON, FELTET, FRiSPARK, iMCARE,
NORPiLT, SKRiTT, sweHD, TvNORGE) get no tier. Tamtaro already ranks those sources lower. Suggestions for
the tiers are welcome as issues.

Some things the template takes care of:

- **Title words aren't tags.** `Nordic.Murders.S01E09…` and `Norwegian.Wood.2010…` don't match. A tag only counts after the year or episode marker, or directly in front of technical tokens when there's no year.
- **Short codes can be ordinary words.** `NO`, `SE`, `FI`, `EN` and `DAN` need more context than `NOR` or `SWE`. `EN` only counts in a list with a clear Nordic code (`NOR`, `NOB`, `NNO`, `SWE` or `DK`), so `EN.NOR` works but `EN.NO` doesn't. `FI.NO.SE` counts, but two-code lists such as `NO.SE`, `FI.NO` and `DAN.NO` don't, because they also appear in titles (`No.Se.Sabe`).
- **`SUBS` after a code list covers the whole list.** `NO.SE.DK.SUBS` counts for all three languages. `NOR.ENG.NORSUB` is multi-audio with Norwegian subs. `NO.SUBS` and `ENG.NO.SUBS` are ignored, because they can mean there are no subs.
- **The built-in language parser can't tell audio from subtitles.** AIOStreams reads `NORDiC` as Danish + Finnish + Swedish + Norwegian *audio*, and `NORSUB` as Norwegian audio, so the tiers use this repo's own regexes instead. The one exception is untagged releases of titles originally in the main language.
- **Dubs of foreign titles** (such as `NORWEGiAN` with no English or multi marker, e.g. kids' releases) aren't boosted by default, except from priority groups. You can turn that on for all groups during import.
- **Media info is used when it's available.** AIOStreams' audio track list (not commentary) can put a release in tier 1 even if its name doesn't say so. Audio in only a Nordic language on a foreign title isn't boosted, because it can't be told apart from a dub.
- **Foreign versions aren't assumed to be what you want.** Dubbed or foreign-subbed releases (`DUBBED`, `SUBFRENCH`) don't count as untagged releases. For Norwegian, Swedish and Danish titles, a `NORDiC` tag, Nordic code list or subs in the main language alone doesn't put them in tier 1.
- **Junk gets no Nordic boost.** Vidhin's low-quality, full-disc, upscaled, 3D, extras and generated-HDR patterns block all Nordic scores and sort buckets, so upstream's -10000 penalty still applies. x265 and device-specific penalties don't block the boost.
- **Usenet repost suffixes** (`-xpost`, `-Obfuscated`…) after the group name are allowed.
- **Cached releases still come before uncached ones.** That's Tamtaro's top sort key, and it's kept so Nordic uncached torrents don't push playable cached streams down.

## Install

Pick the version you want:

| Version | Template URL |
|---|---|
| Norwegian | `https://raw.githubusercontent.com/SelNordic/SEL_Nordic/main/template/norwegian.json` |
| Swedish | `https://raw.githubusercontent.com/SelNordic/SEL_Nordic/main/template/swedish.json` |
| Danish | `https://raw.githubusercontent.com/SelNordic/SEL_Nordic/main/template/danish.json` |

### Self-hosted instance

Add its URL next to Tamtaro's in your environment, for example:

```
TEMPLATE_URLS=["https://git.tamtaro.de/complete", "https://raw.githubusercontent.com/SelNordic/SEL_Nordic/main/template/norwegian.json"]
```

The synced URLs these templates use live under `raw.githubusercontent.com/SelNordic/SEL_Nordic`. With
`REGEX_FILTER_ACCESS=all` and `SEL_SYNC_ACCESS=all` they're allowed automatically. Otherwise add
`nordic/regexes.json` to `WHITELISTED_REGEX_PATTERNS_URLS`, and the version's `expressions.json` and
`preferred-expressions.json` (such as `nordic/swedish/expressions.json`) to `WHITELISTED_SEL_URLS`, along
with the upstream URLs Tamtaro's README lists. Use full raw URLs.

### Any instance

Configure page → **About → Get Started → Use a Template → Import**, then paste the template URL.

### Import options

The wizard asks the same questions as Tamtaro's template, plus:

- **Required Languages** defaults to the main language, the other two Nordic languages, then English. That order is also the preferred-language order.
- **Nordic Priority**
  - *Always on top* (default): the Nordic tiers sort above everything else, regardless of resolution or quality.
  - *Within resolution/quality*: Nordic releases only beat releases of the same resolution and quality, the way upstream's German and French profiles work.
  - *Off*: plain Tamtaro.
- **Boost Nordic Dubs**: off by default. When on, dubs of foreign titles rank below the Nordic tiers and above everything else.

## How it works

| File | Synced into | Purpose |
|---|---|---|
| [`nordic/regexes.json`](nordic/regexes.json) | Ranked regexes | Shared by all versions. Names Nordic tags, subtitle tags, code lists and release groups (score 0, used by the SELs) |
| `nordic/<version>/expressions.json` | Ranked stream expressions | Scores the tiers. Each stream matches at most one language tier. The group tier bonus or the optional dub score can be added |
| `nordic/<version>/preferred-expressions.json` | Preferred stream expressions | Placed **before** Tamtaro's PSEs. The `Stream Expressions` sort key runs before resolution, so these buckets put Nordic releases on top |
| `template/<version>.json` | Template wizard | Tamtaro's template plus the patch in [`build/build_template.py`](build/build_template.py) |

All of these are generated. Edit [`build/nordic.py`](build/nordic.py) (languages, versions, patterns,
groups, scores) or `build/build_template.py` (template patch), then run:

```sh
python3 build/nordic.py            # nordic/
python3 build/build_template.py    # template/ (fetches upstream Tamtaro)
python3 tests/test_versions.py     # template version numbers
python3 tests/test_regexes.py      # tiers and scores in every version
node tests/test_regexes.mjs        # same regex matches with JS RegExp, what AIOStreams uses
```

To add coverage, add release names to [`tests/cases.json`](tests/cases.json) with the tier you expect in
each version, then run `python3 tests/test_regexes.py --update`. The Python test evaluates the generated
expressions with a small interpreter, not AIOStreams' own parser.

### Automatic updates

A [GitHub Actions workflow](.github/workflows/build.yml) checks Tamtaro's template every 6 hours and on
every push. If it changed, the workflow rebuilds all three templates, runs the tests and publishes the
result. The version goes up even when Tamtaro changes the template without a new version, so AIOStreams
can offer the update. You still need to import the new template to use it.

If an update doesn't fit the patch, a regex that the junk rules use is renamed, or a test fails, the run
fails and the published templates stay as they are until it's fixed. GitHub turns off schedules after 60
days without activity, so the workflow adds an empty commit if there hasn't been one for 45 days.

### Release groups

Apart from the group tiers, these language lists are only a fallback for releases without a language tag. Every fallback group tagged a Nordic
language on **all** of its 100 most recent releases on PreDB (sampled 2026-11-30). Mixed-language groups
such as HDNORDiC, NORDiCHD, TUSAHD, TWA and PRiNCE are deliberately left out, because their untagged
releases are often not Nordic.

## Credits

[Tamtaro](https://github.com/Tam-Taro/SEL-Filtering-and-Sorting) for the template and SELect Engine,
[Vidhin05](https://github.com/Vidhin05/Releases-Regex) for the release regexes and ranked expressions,
and [Viren070](https://github.com/Viren070/AIOStreams) for AIOStreams.
