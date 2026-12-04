# For the independent reviewer: three sub-agents vote on the gold

You are the second provider's reviewer. The gold was drafted by a Claude model. Two other Claude models (Fable and Sonnet) vote on it apart from you, and your votes are the independent check from outside the Claude family.

## What to do

1. **Run three voters, `gpt-A`, `gpt-B` and `gpt-C`.**
   - Each votes on all 50 ballots by itself, following `VOTERS.md`.
   - Use sub-agents if your environment has them. Otherwise use three fresh conversations, each given this package.
   - A voter whose context runs short may work in two fresh sessions, one per half (`ballots-1.json`, `ballots-2.json`), and join the halves with `merge_votes.py`.
2. **Keep the voters apart.**
   - No voter sees another's file, notes or reasoning.
   - Do not coordinate, compare or correct their votes. Their disagreements are information.
3. **Check each file** with `python3 check_votes.py ballots.json votes-gpt-A.json` (and likewise B and C). A file that fails the check is not counted.
4. **Return:**
   - the three votes files;
   - a short note: any fault you found in the package, and any claim where the guidelines seemed not to decide. Write the note after all three files are done.

Do not change any file of the package. Do not search the web for this discussion's annotation or the WAG project.

## The text to give each voter

> You are voter gpt-A (gpt-B, gpt-C) on the WAG gold. The attached folder is your whole world: read VOTERS.md and follow it exactly. Read guidelines.md in full first. Do the blind first pass (show.py --blind) of every ballot (python3 show.py . --list) and write your own values down, all before any second pass; then do the second passes and vote accept, reject or abstain on every field. Give a value and a reason for every reject. Write votes-gpt-A.json from votes-template.json, with your exact model name in voter.model and "openai" in voter.provider. Run check_votes.py until it passes. Do not read any other voter's file.

## Why three, and what happens to the votes

- The three files are joined by majority, field by field, into one voter. A tie counts as no vote.
- They count as one voter because copies of one model tend to make the same mistakes. Three of them reduce one model's slips; they do not add three independent opinions.
- The owner then combines this voter with the two Claude voters by a Bayesian Dawid–Skene model, which learns how often each voter is right.
- The owner checks a random sample of fields, and every field the model is unsure of.
- A field the model accepts with probability at least 0.99 is verified. A field it puts at 0.05 or less goes back to be redrafted. Every other field goes to the owner.
