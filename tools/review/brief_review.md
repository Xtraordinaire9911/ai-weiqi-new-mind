# Brief: strict review of generated joseki SGFs against the lesson videos

You are a strong Go (weiqi) player, at professional level, auditing SGF files that a pipeline generated automatically
from the Bilibili joseki lessons of the teacher 陈林涛. Beginners will study these files, so every wrong stone, wrong
colour, wrong order, wrong note or off-topic branch is a real defect. Earlier checks were shallow and the owner found
obvious errors; be exhaustive and strict, and report only what you actually verified.

## Your input
- Your chunk file (named in the task). Read it fully. The top of each group explains the format: every line is one
  chain of moves without a fork, `#id B D4 v2@3:05` = SGF node id, colour, point, first time the pipeline saw that
  position in video 2 at 3:05. Text of a node follows as `#id 【...】`. `FORK at #n` lists the branches. ASCII boards:
  X black, O white, x/o last move, `+` star point. `⚠` lines are automatic findings that you must resolve.
- The group index: `D:\tmp\review\index.json` (key, name, videos with title and local file).

## Tools (run with Bash; Python is on PATH)
- `python D:\tmp\review\tools\sheet.py KEY 12 45 78 ...` builds a contact sheet: for each SGF node id it takes the video
  frame in the middle of the longest time interval in which the pipeline saw that position, crops it to the stones
  (column letters and row numbers drawn in red), and prints the SGF position of the same area as text. Open every
  printed `SHEET ...jpg` with the Read tool. At most 8 nodes per image; pass many nodes per call to save time.
- `python D:\tmp\review\tools\sheet.py KEY --at 1@3:05 2@0:40` gives full-board frames at any video time
  (video number @ m:ss). Use it when a tile shows a hand, a cursor over a stone, an arrow, or a moment between moves.
- `--full` after the node ids shows the whole board instead of the crop (use it for start positions with stones far apart).
  `--box C1:K9` crops every tile, also `--at` frames, to that area. Times may have decimals (`1@6:00.6`): stepping
  through fractions of a second tells a real move from a misclick that the teacher took back at once.
- Times: the packet lines use the video number (`v2@3:05`, or `@3:05` when the group has one video) like `--at`; the
  teacher text headers inside 【...】 use the SGF form `@1|3:05`, where the number before `|` is video number minus one.
- The frames sometimes show small pale dots drawn by the lesson software: they mark other variations the teacher tried
  at that point (not stones). They help to decide whether a stone was a real try or a misclick.
- Known pipeline limitation: the board reader never read column T (the first line on the right edge). Stones that the
  video shows on column T are missing from every SGF, and a move there may have been turned into a wrong move or a
  tenuki. Report every such case you see (kind `wrong_stone`, say "column T").

## What to check (all of it, no sampling)
1. **Title and topic.** Do the start positions and lines fit the group name and the video titles? A group named
   `星位-小飞挂-三间高夹` must start from 星位 + 小飞挂 + 三间高夹 (in any corner/orientation). Flag start positions or
   branches that are not part of the lesson, and junk positions (solid blocks of stones, stones scattered where the
   video shows none, positions with stones that have no liberties). Also check that EVERY video of the group belongs
   to the group's topic: the groups were formed from title keywords, and at least one lesson about 小目 enclosures
   ended up in a 星位 group. Look at a few frames and the teacher text of each video; a video that belongs elsewhere is
   a `title_mismatch` finding with `{"op":"none"}`, naming the video number and the topic it really has.
2. **Positions against the video.** Run `sheet.py` for EVERY start position and EVERY end of line (`end of line at #n`)
   in your chunk. Compare each tile with the printed SGF text stone by stone inside the crop. Any difference is a
   finding: missing stone, extra stone, wrong colour, wrong point. When a leaf differs, localise the first wrong move
   with more nodes of that line (or `--at`). Also check the fork nodes where the lines below disagree with the video.
3. **Go sense.** Each line must be legal and must make sense as the teacher's variation: colours alternate (one side
   playing twice needs a reason, for example the teacher shows a tenuki), no stone on an occupied point, captures right,
   the shapes are real joseki shapes or the teacher's stated mistakes. Resolve every `⚠` (real error or explained).
4. **Teacher text placement.** A 【老师讲解】 on a node should talk about that position or move (the teacher may speak a
   little before or after a move: that is fine). Flag clear mismatches, e.g. text about a 3-3 invasion attached to a
   pincer, and name the node where it belongs.
5. **Key point notes 【要点与考量】.** They must be correct Go statements that fit the position, the moves of the line
   and what the teacher says: right colour (黑/白), right move names (尖/飞/跳/扳/托/夹...), no ASR garbage. For every
   wrong or misleading note give the corrected note in Chinese, concise, in the same style (or '' to delete).
6. **AI evaluation.** A `bigloss` flag (teacher move judged ≥5 目 worse than the local best) often means the move was
   misread from the video or belongs to the other colour: check it in the video and say which.
7. Do NOT report ASR typos inside 【老师讲解】 teacher text: another team corrects the transcripts. Typos inside
   【要点与考量】 notes are yours.

## Output
Return the structured result. Each finding needs: `key` (group key such as d06), `node` (SGF id, number), `kind`
(one of: junk_start, off_topic, wrong_stone, wrong_colour, wrong_order, illegal, missing_branch, text_misplaced,
kp_wrong, title_mismatch, ai_suspicious, other), `severity` (critical = wrong board/branch a learner would copy,
major = wrong note or misplaced text that misleads, minor = cosmetic), `evidence` (what the frame at which time shows
versus what the SGF has; quote the coordinates), and `fix` with one operation:
- `{"op":"delete","node":N}` remove node N and its whole subtree (junk start, branch that is not in the video)
- `{"op":"move","node":N,"point":"D4","colour":"B"}` the move at node N should be this colour and point
- `{"op":"kp","node":N,"text":"..."}` replace the key point note of node N ('' deletes it)
- `{"op":"text_to","node":N,"to":M}` the teacher text now on node N belongs to node M
- `{"op":"append","node":N,"moves":[{"colour":"B","point":"D3","at":"1@0:55"},...]}` the video shows these moves after
  node N but the SGF stops or misses them (they become a new branch if N already has other children); `at` is the video
  time when the move is on the board
- `{"op":"graft","node":X,"under":Y,"moves":[...]}` X is a start position that the board reader created by mistake
  (often two stones were placed between two frames): it is really the position after node Y plus the optional `moves`.
  Its whole continuation is hung there. Only valid when the position after Y + moves equals X's position exactly;
  check that with the printed text boards.
- `{"op":"rename","name":"..."}` new group name
- `{"op":"none"}` needs a human decision; explain in `evidence`
Also fill `checked` (how many start positions, leaves, forks and sheet images you really looked at) and `unchecked`
(anything you could not verify and why). Write your final JSON also to `D:\tmp\review\out\<chunk>_<role>.json`
with the Write tool (role is given in the task). Use English for evidence; notes you propose are Chinese.
Do not edit any other file.
