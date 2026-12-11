# Changelog

Upstream changes to the base template are in
[Tamtaro's changelog](https://github.com/Tam-Taro/SEL-Filtering-and-Sorting/blob/main/CHANGELOG.md)
and are picked up automatically. AIOStreams only accepts plain `X.Y.Z` versions, so template versions
are Tamtaro's with a two-digit revision added to the last number: Tamtaro 3.2.13 + revision 1 =
**3.2.1301**. Automatic updates aren't listed here.

## Template 3.2.1305 and Nordic files v1.3.0

- Lower group bonuses: T1 +1700 (was +10000) and T2 +1650 (was +9900), the same as Vidhin's English
  Web T1 and T2. Before, a T1 or T2 group beat any audio or HDR advantage at the same resolution and
  quality, and with *Within resolution/quality* it could lift a release above a better language tier.
  T3 stays at +1000, and the Priority Group sort bucket is unchanged.
- The changes arrive with the daily sync, and the template version only changes the header.

## Template 3.2.1304 and Nordic files v1.2.0

- PANDEMONiUM and RARE moved from T3 to T2, since they're Nordic P2P groups. They still only count
  when the name also has a Nordic tag.
- NORKiDS moved to T2 in the Norwegian version, like BARNEFiLM: Norwegian dubs of kids' series now
  get the priority sort bucket there.
- The changes arrive with the daily sync, and the template version only changes the header.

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
