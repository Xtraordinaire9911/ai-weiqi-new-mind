# Brief: consolidate the coverage audit of one 定式大全 group

Per-video auditors walked through each video of this group (brief: D:\tmp\review\brief_coverage.md, read it for the
tools and formats). Their results are given to you. You are a strong Go player and you decide what is true.

1. Verify every finding and every `missing` / `misplaced` / `junk` entry yourself with the tools before you keep it:
   frames at the given times, the packet, the SGF node ids. Reject what you cannot confirm. Check the coordinates of
   every `append` move on a frame.
2. Merge the videos' tables of contents into one table of contents for the group: the start positions and the named
   variations in the order a learner should study them, each with the SGF node id where it starts.
3. Produce the final labels (`{"op":"label","node":N,"text":"..."}`, short Chinese names, one per start position and per
   named branch; no two siblings with the same name) and the final fixes.
4. Say clearly, in Chinese, for the owner: where each topic named in the group title and the video titles is found
   (start, branch, node), what is missing, what is junk, and which videos belong to another group.

Write the final JSON also to `D:\tmp\review\coverage\<KEY>_final.json`. Do not edit any other file.
