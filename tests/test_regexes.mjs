// Confirms JavaScript's RegExp (what AIOStreams compiles patterns with) gives
// exactly the matches tests/test_regexes.py recorded with Python's `re`.
// Run after the Python test: node tests/test_regexes.mjs
import { readFileSync } from 'node:fs';

const root = new URL('..', import.meta.url);
const read = (path) => JSON.parse(readFileSync(new URL(path, root), 'utf8'));

const regexes = read('nordic/regexes.json').map(({ name, pattern }) => {
  const end = pattern.lastIndexOf('/');
  return { name, regex: new RegExp(pattern.slice(1, end), pattern.slice(end + 1)) };
});

let failures = 0;
for (const { name, matches } of read('tests/expected-matches.json')) {
  const got = regexes.filter(({ regex }) => regex.test(name)).map((r) => r.name).sort();
  if (JSON.stringify(got) !== JSON.stringify(matches)) {
    failures++;
    console.log(`FAIL ${name}\n     python ${JSON.stringify(matches)}\n     node   ${JSON.stringify(got)}`);
  }
}
console.log(failures ? `${failures} mismatches` : 'node and python agree on every case');
process.exit(failures ? 1 : 0);
