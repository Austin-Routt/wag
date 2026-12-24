# Frozen game data

Each folder here is the game's scheme data as it was before a change of the data's identity, named by
its fingerprint: the `data_sha256` that a saved game, an export and a model trace record. A folder is
laid out as `wag/data` (`schemes/core.yml`, `nascq/*.json`, `contexts.json`), so a game played with
that data replays exactly with `--data` on it:

    go run ./cmd/wag-server --data data/frozen/e7141ec8dea379bc
    go run ./cmd/wag-llm replay TRACE --data data/frozen/e7141ec8dea379bc

The fingerprint covers `core.yml` and the three NASCQ files; `contexts.json` is there because `--data`
reads it, and a game replays with the weights it recorded. The files are never edited: a test requires
each folder's fingerprint to be its name.

| Folder | The data | Kept for |
| --- | --- | --- |
| `e7141ec8dea379bc` | the game's data from 2026-10-15 to step C5.1's switch on 2026-11-26 ([`docs/c5-game.md`](../../../docs/c5-game.md)), when the files began to be generated from the catalogue with the same values | the games, exports and traces made with it; the generator's reproduction test |
| `afd3335a23f12f41` | the same values, as the generator wrote them from step C5.1's switch to step C5.2's | the games, exports and traces made with it; the tests of the game's mechanics, written with its schemes and questions, and the 33 reference games (D094 (h)) |
| `092b6a6f48a672d2` | the game's data from step C5.2's switch on 2026-11-27 to step C5.3's switch on 2026-11-28 ([`docs/c5-game.md`](../../../docs/c5-game.md)): the first family's schemes and questions, before the backup edge from negative consequences to CQ:side_effect and the bridges' question ending "If so, how?" (D099 (1), (5)) | the games, exports and traces made with it, among them the server's fixtures of `internal/server/testdata/e1-before` |
| `a0352a9944190d8b` | the game's data from step C5.3's switch on 2026-11-28 to change 5 on 2026-12-16 (proposal D173): before the exceptions that change 5 gives the consequence schemes, a better alternative and a net cost to positive consequences and a net benefit to negative consequences, each an exception that undercuts the argument once it is in, with no critical question of its own in the game | the games, exports and traces made with it, among them the server's fixture of `internal/server/testdata/d134-forfeit-before` |
| `8768b69a348c00dc` | the game's data from change 5 (proposal D173, version 2, 2026-12-16) to change 6 (a), 2026-12-24: before position_to_know's exception for a source sincere but not reliable on the claim, `unreliable_in_domain(W,D)` (D010, proposal D186), an exception that undercuts the argument once it is in, with no critical question of its own in the game; analogy's two-case form (D001, D057); sign's exception `more_reliable(A,B)` asked by CQ:other_event (D002); and the mark on sign's warrant to a practical conclusion that switches D103's rule on (`practical_warrant`) | the games, exports and traces made with it, among them revision 3's prompts (`internal/server/revision4_test.go`), and the replays of the releases made on it |
