# Brief: does the SGF contain what the video teaches? (定式大全, one video per agent)

You are a strong Go player (professional level). The owner, a beginner, found that groups of the series 定式大全
miss whole topics or show the wrong ones: "星位-点三三: where is the 3-3 invasion, where is 芈氏飞刀 (芈刀)? why is
三三定式 filed under another group? why are there piles of stones in a block?". Another team checks the SGF against
the video at the end of every line. Your job is the other direction: walk through the WHOLE video and make sure every
variation the teacher shows is in the SGF, in the right group, at the right place, and named so a beginner finds it.

## Tools (Bash, Python on PATH; open every printed SHEET image with the Read tool)
- `python D:\tmp\review\tools\timeline.py KEY VIDEO --step 6 [--from M:SS --to M:SS] [--box C1:K9] [--full]`
  frames of video VIDEO (number inside the group) every 6 s, next to the SGF node the pipeline matched to that moment:
  `#id label move` (label = branch path as in the packet, e.g. S1.c.a), `pruned` (seen briefly, dropped), or `-`
  (no recognised position). The text board is printed whenever the node changes. Run it over the whole video in parts
  of about 3 minutes (`--from/--to`); use a smaller step where the teacher plays fast.
- `python D:\tmp\review\tools\sheet.py KEY NODE ...` and `sheet.py KEY --at V@M:SS.s ...` (see D:\tmp\review\brief_review.md).
- Packet of the group: `D:\tmp\review\packets\KEY.md` (all lines with node ids, times, teacher text, notes).
- Transcript: `<work>\v\<idx>\t.json` (segments with times; raw speech recognition, many homophones) and, when present,
  `D:\tmp\review\tfix\<season>_<idx>.json` with corrections by segment index. Paths are in `D:\tmp\review\index.json`.

## What to produce
1. **Table of contents of the video**: every variation the teacher demonstrates, in order: start and end time, a
   proper Chinese name a Go teacher would use (e.g. "点三三-挡-爬-扳 (基本型)", "芈氏飞刀: 二路托后扳", "托角", "一间高挂",
   "三三定式: 肩冲"), the first moves in coordinates, and where it is in the SGF: the node id where the line starts and
   where it ends, or `missing` / `partial` (where it stops) / `misplaced` (it is in the SGF but under a wrong start or
   in a wrong group) / `junk` (the SGF shows something the video does not).
2. **Findings with fixes**, in the fix format of D:\tmp\review\brief_review.md (delete, move, kp, text_to, append,
   graft, none), for missing or wrong moves, junk start positions (blocks of stones, scattered stones), fake starts,
   misplaced lines. Use `append` with exact coordinates and times for lines that are missing, and only when the
   timeline frames show the moves clearly (step through with smaller steps or `--at` to get the order right).
3. **Labels**: for every start position and every branch that begins a named variation, a `{"op":"label","node":N,
   "text":"点三三"}` fix (short Chinese name, at most 12 characters), so the viewer can list the variations by name.
4. **Topic**: does this video belong to its group (group name and video title are in the packet)? If not, say which
   group it should go to, or which new group (e.g. "三三定式", "小目守角-单关守角").

Be exact: every coordinate you write must be checked on a frame. Do not report teacher-text typos. Write the result
also to `D:\tmp\review\coverage\<KEY>_v<VIDEO>.json` with the Write tool; do not edit any other file.
