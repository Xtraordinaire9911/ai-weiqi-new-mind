# Brief: adjudicate two independent reviews of one chunk

Two reviewers (A and B) checked the same chunk of generated joseki SGFs against the lesson videos, independently, with
the brief `D:\tmp\review\brief_review.md` (read it: same tools, same packet format, same fix operations). Their results
are given to you. You are a strong Go player and you decide what is true. Trust neither reviewer.

1. For every finding of A or B: verify it yourself with `sheet.py` (node frames, `--at` for other times) and the chunk
   file. Merge duplicates (same node and same problem). Decide `confirmed` or `rejected`; give the reason.
2. Where A and B disagree (one flags a node, the other checked it and saw no problem, or they propose different fixes),
   look closely and decide. When both missed something you notice while verifying, add it as a finding of your own.
3. For confirmed findings, give the final fix operation exactly in the brief's format. Prefer the smallest correct
   fix: `move` for a misread stone, `delete` only for a node or branch that is really not in the lesson. Key point
   note fixes must be correct Chinese Go language. If no automatic fix is right, use `{"op":"none"}` and say what a
   human must decide.
4. Report coverage honestly: if neither reviewer checked part of the chunk (see their `checked` and `unchecked`), say
   which part, and check the leaves there yourself if you can.

Write the final JSON also to `D:\tmp\review\out\<chunk>_final.json` with the Write tool. Do not edit any other file.
