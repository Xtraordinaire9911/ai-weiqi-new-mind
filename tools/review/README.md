# 对照视频审查 / Review against the video

这些工具把生成的 SGF 和原视频逐帧对照，找出错子、漏掉的变化、识别垃圾和放错组的视频，再把审查结论变成流水线在每次重建时都会套用的修正。路径（工作目录、项目目录）写在 `common.py` 开头，换机器时改那里。

These tools compare the generated SGF files with the source videos frame by frame, find wrong stones, missed lines, recognition junk and videos in the wrong group, and turn the findings into corrections that the pipeline applies on every rebuild. The paths (work folders, project folder) are set at the top of `common.py`; change them there on another machine.

## 流程 / Flow

1. `build_packets.py` 为每组写一份审查包（全部变化线、每手在视频里的时间、讲解和要点），以及 SGF 节点到流水线树节点的对照表。

   `build_packets.py` writes one review packet per group (every line, the video time of each move, the teacher text and the notes) and the map from SGF nodes to pipeline tree nodes.

2. `chunk.py` 把大组切块；`sheet.py` 截取节点对应的视频帧并标上坐标；`timeline.py` 按固定间隔走完整个视频，逐帧对照当时的 SGF 局面。

   `chunk.py` cuts large groups into chunks; `sheet.py` grabs the video frame of a node with coordinates drawn on it; `timeline.py` walks a whole video at a fixed step and shows the SGF position of each moment.

3. `workflow_review.js`（每块两个独立审查加一次裁决，外加转写校对）和 `workflow_coverage.js`（逐个视频走查覆盖）按 `brief_*.md` 的说明运行。

   `workflow_review.js` (two independent reviews and one adjudication per chunk, plus transcript correction) and `workflow_coverage.js` (a per-video coverage walk) run with the instructions in `brief_*.md`.

4. `apply_review.py` 把裁决后的结论写成 `treefix_<组>.json`、要点修改和 `t_fix.json`；`seed_part.py` 保留未变节点的 KataGo 结果，只重算改动的部分；`regroup.py` 重新分组和改名并带上缓存文件。

   `apply_review.py` writes the adjudicated findings as `treefix_<group>.json`, note edits and `t_fix.json`; `seed_part.py` keeps the KataGo results of unchanged nodes so only the changed part is analysed again; `regroup.py` regroups and renames groups together with their cache files.
