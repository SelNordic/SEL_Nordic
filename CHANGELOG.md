# Changelog

Upstream changes to the base template are in
[Tamtaro's changelog](https://github.com/Tam-Taro/SEL-Filtering-and-Sorting/blob/main/CHANGELOG.md)
and are picked up automatically. AIOStreams only accepts plain `X.Y.Z` versions, so template versions
are Tamtaro's with a two-digit revision added to the last number: Tamtaro 3.2.13 + revision 1 =
**3.2.1301**. Automatic updates aren't listed here.

## Template 3.2.1303 and Nordic files v1.1.0

- Release groups are now ranked in tiers, like Vidhin's English groups: T1 (+10000), T2 (+9900) and
  T3 (+1000). See the README for the lists.
- The Swedish and Danish versions now have priority groups too: T1 and T2, with OLLONBORRE (Swedish)
  and BALLIN (Danish) in T2 for their own language.
- PANDEMONiUM and RARE moved to T3, so they no longer have the priority sort bucket.
- Scene WEB groups get a small T3 bonus. Before, they only helped detect the language.
- Import the template again to get the new import descriptions and dub rule. The other changes arrive
  with the daily sync.

## Template 3.2.1302

- Fixed: importing a template also recorded Tamtaro's as installed, so AIOStreams could offer its
  updates too. Choosing one would have removed the Nordic setup. Import the template again to get this fix.

## Nordic files v1.0.0

- First release, with Norwegian, Swedish and Danish versions.
