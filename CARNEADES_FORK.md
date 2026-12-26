# The Carneades-4 engine in `carneades-4/` and `GoCHR/`

Since 2026-11-22 WAG uses the engine of the schemes library,
[`Austin-Routt/walton-argumentation-schemes-for-carneades-4`](https://github.com/Austin-Routt/walton-argumentation-schemes-for-carneades-4),
which keeps Carneades-4 and the GoCHR rule engine together in its `third_party/`.
`wag/go.mod` reaches both through `replace` lines:

```
replace github.com/carneades/carneades-4 => ../carneades-4
replace github.com/hfried/GoCHR => ../GoCHR
```

The two must move together: the library's Carneades does not compile against upstream GoCHR.

| | |
|---|---|
| Library commit copied here | `024b86b` (library 0.4.1, engine 4.3.1+walton.8) |
| Upstream base of both | Carneades-4 `d19d543` (2024-10-15); GoCHR as the library's `sources.lock` records |
| Local patches | `tools/carneades-patches/`, applied in name order |

**The local patches.** The library lacks four fixes. Each patch is also meant for the library itself; delete it here once the library has taken it.

1. `00-empty-cumulative.patch`: a cumulative argument with no premises weighs 1.0, as in the linked weighing function, not 0/0 (NaN). From WAG's old fork (`8d1728d`).
2. `01-yaml-scalars.patch`: the YAML writer quotes every string with Go's ASCII quoting, so that text with backslashes (Kialo's `\(` maths), line breaks, control characters, DEL, C1 controls, noncharacters, `yes` or `123` comes back unchanged. Every valid Unicode character is tested. It replaces the JSON escaping of the old fork (`0005b19`), which failed on DEL, C1 controls and U+FFFE/U+FFFF and turned NEL into a space. Written by the external review of 2026-11-22.
3. `02-yaml-invalid-utf8.patch`: invalid UTF-8 becomes U+FFFD before quoting, instead of `\xNN`, which YAML would read back as a different valid character.
4. `03-nested-negation.patch` (WAG change 6 (b), B2, 24 December 2026): one identity for a proposition. `terms.NormalizeNegation`, which every statement key, `ReadFormula`, `MatchFormula` and the engine's re-keying go through, reads a negation written `¬X` or `not(X)` as one negation, and cancels double negations in either spelling and mixed. A formula's leading negation is its sign, written `¬` (`¬p` is `p`'s opposite; a formula that is wholly `not(p)` is `¬p`); a negation inside a term is written `not(X)`, the spelling WAG gives a statement that is the value of a variable (`StatementTerm`). Before, `not(...)` was an ordinary functor, so `asserts(w,¬p)` and `asserts(w,not(p))` were two statements, and two identical moves could end with opposite labels. `MatchFormula` keeps its documented behaviour: `X=¬p` makes the pattern `¬X` mean `p`, now also when the value is written `not(p)`. The rule store keeps `¬` as its explicit negation: Carneades gives it its facts and its rules' formulas with each negation written `¬` (`terms.SignedNegation`, `gochr.go`), so that contract 4 holds through a variable for a fact whose key writes `not(X)` inside. One expectation of the engine's own tests changed, as the rule's consequence: `TestNormalizeExplicitNegation`'s `[¬¬¬q,...]` is now `[not(q),...]`. Tests: `terms/negation_test.go`, `caes/nested_negation_test.go`. The patch changes the engine's fingerprint (`engine_sha256`): as after any change of the engine, a journaled game whose trace began on the engine before it is not resumed by a server on this one (its pins differ); its export loads and replays.

**WAG's fork regressions.** `carneades-4/src/test/fork_regression_test.go` (five tests from the old fork, and since 24 December 2026 three of the GoCHR solver path Carneades relies on: the set semantics it builds its rule store with, the default path's known fault, and that CAES sets it; the system review's STORY-9) is kept in the copy and runs on the library's engine.

**What changed for WAG.** The library's graph keeps two records the old fork did not: which assumptions a scheme added by default (`Defaults`) and which statements are questioned (`Questioned`). WAG's checkpoint, retraction and moderator code now keeps them consistent (`wag/internal/carneades`; a test fails if the engine's graph gains a field the checkpoint does not know). Thirty-three seeded reference games (`wag/internal/game/testdata/reference-digests.txt`) and 120 more seeded games gave the same move digests on the old fork and on the library's engine. The scripts that call the `carneades` command now see malformed input refused and exit statuses that tell invalid input, an inconsistent context, a limit and a cancellation apart.

**Admission** (`wag/internal/carneades/admission.go`, after the critical reviews of 2026-11-23 and 2026-11-24). A graph a YAML file authors (its statements, arguments, concrete issues and assumptions), and the graph a Kialo import builds, is labelled only if it is admitted. Its content passes the declared WAG profile, and the engine's `CheckContext` finds its assumptions consistent. Wrong instances and contradictory stipulated positions are refused before labelling.

The profile has explicit limits and adaptations:

- The theory (language and schemes as such) is checked separately by the game's lint and the catalogue's checks. WAG declares negated predicates (`¬p/1`), which the native validator reports as not predicate symbols. The patterns of a scheme an argument actually names must still be readable terms. This does not certify every theory for automatic inference.
- WAG spells an opposing statement `¬X` as `not(X)` inside a term. An argument whose scheme concludes a variable bound to `not(X)` may conclude `¬X` under this spelling convention. Since patch 03 the engine reads the two spellings as one negation itself, so such an argument is also an instance of its scheme to the engine's validator.
- A runtime answer (D075) made by `AnswerQuestion` concludes the claim it answers. Its scheme may conclude a one-place predicate of the answer variable; the runtime profile recognizes this adaptation through the recorded `wag_answer_variable`. **Authored YAML cannot authorize the adaptation by supplying that metadata.** Its conclusion must instantiate its scheme, subject only to the spelling convention above. Recorded game histories reconstruct runtime answers through the controller; this is not an import format for arbitrary folded answer graphs.
- **Issue schemes are unsupported by this WAG profile.** `CheckContext` examines their closure in a private graph, while WAG labels its existing graph without running native inference. Accepting the declaration would therefore allow a constraint to disappear before evaluation. Supply concrete issues instead; no blanket inference is performed during loading.

`CheckInvariants` checks the runtime profile after moves in the random-play, mode and simulation tests, and the Kialo tests check after an import. This is not a per-move admission guard in the server or `ExecuteTurn`. The earlier development round additionally reported 400 random games checked this way.

**Checks.** `tools/engine-tests.sh` runs GoCHR's and Carneades' own tests (with the five fork regressions) against the local GoCHR; CI runs it. WAG's own suite passes even without the engine patches, so this is the check that catches a lost one.

**Updating.** Run `tools/sync_carneades_fork.sh <library checkout> <commit>`, then `tools/engine-tests.sh`, regenerate the engine's fingerprint, which a game records as its `engine_sha256` pin (`WAG_UPDATE_ENGINE=1 go test -run TestEngineFingerprint ./internal/manifest/` in `wag/`), then `go test ./...` in `wag/`, and record the commit above. The old fork (branch `kialo-research`, commit `995768e`) stays in use by the Kialo argumentation project until it reruns its grid of 342 labellings on this engine.

**Licence:** Carneades-4 and GoCHR keep their own licences (`carneades-4/LICENSE`, `GoCHR/LICENSE`); Carneades is MPL-2.0, and the patched files are published under it.
