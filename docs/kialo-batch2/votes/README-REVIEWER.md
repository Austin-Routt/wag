# For an independent reviewer: three separate voters

A Claude model drafted the gold, and two other Claude models vote on it apart from you. Your votes are the check from outside that model family. D137 verifies no field without a voter from another provider.

## What to do

1. **Run three voters, `NAME-A`, `NAME-B` and `NAME-C`**, each in its own fresh session.
   - Use separate conversations, or sub-agents if your environment really has them. A session that cannot open new sessions should say so, and return one voter's votes, not three.
   - Each voter votes on all 50 ballots by itself, following `VOTERS.md`, or the Markdown parts' instructions if it can read only Markdown.
2. **Keep the voters apart.** No voter sees another's file, notes or reasoning, and no one coordinates, compares or corrects their votes.
3. **Use the Markdown route if a voter can read only Markdown.**
   - Give it `WAG-gold-vote-part-1.md` and `WAG-gold-vote-reference.md`.
   - Take its reply, and only then give it `WAG-gold-vote-part-2.md`.
   - Return both replies as they are. The owner reads them with `votes_from_md.py`.
4. **Check each votes file** (zip route) with `python3 check_votes.py ballots.json votes-NAME-A.json`. A file that fails the check is not counted.
5. **Return:**
   - the votes files, or the replies;
   - the exact model name of each voter;
   - a short note: any fault you found in the package, and any claim where the guidelines seemed not to decide. Write it after all votes are done.

Do not change any file of the package, and do not search the web for this discussion's annotation or the WAG project.

## The text to give each voter

> You are voter NAME-A (NAME-B, NAME-C) on the WAG gold. The files you are given are your whole world: follow VOTERS.md (or the Markdown part's instructions) exactly. Read the guidelines in full first. Do the blind first pass of every claim and write your own values down before you see any of the gold. Then vote on every field: accept, reservation, reject or abstain, with a value and a reason for every reservation and reject. Do not read any other voter's work.

## Why three, and what happens to the votes

- Copies of one model tend to make the same mistakes, so the three sessions are joined field by field into one voter by majority. A tie counts as no vote.
- They reduce one model's slips; they do not add three independent opinions. A voter of another provider (another model family) adds more than a fourth copy.
- The owner combines this voter with the Claude voters by a Bayesian Dawid–Skene model. It learns each voter's error rates from the claims the guidelines do not name.
- A field is verified at a posterior of 0.99 or above, only with a voter of another provider than the drafter's, and only if no voter made a reservation or abstained on it.
- A field at 0.05 or below goes back to be redrafted. Every other field goes to the owner, who also checks a random sample of the verified fields.
