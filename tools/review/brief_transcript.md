# Brief: correct the speech recognition of 陈林涛's Go joseki lessons

The pipeline transcribed the teacher's speech with faster-whisper. The text has many recognition errors, mostly
homophones of Go terms, and no punctuation. You correct it so that a beginner can read it next to the board.

## Input
Your batch lists videos with the path of their transcript `t.json`: a JSON list of segments `{"s": start sec,
"e": end sec, "t": text}`. The video title and the joseki group name tell you the topic. Read every segment.

## Rules
- Fix every word that is clearly wrong in a Go lesson: homophones and near homophones of Go terms, names and numbers.
  Use the neighbouring segments, the title and Go knowledge to decide. Typical errors seen so far:
  黑鸡/黑击/黑机→黑棋, 白鸡/白击→白棋, 搬/班/斑/板→扳, 争子→征子, 拖鲜/脱鲜/托先→脱先, 脚上→角上, 点脚→点角,
  小木→小目, 木外→目外, 挂脚→挂角, 新位/心位→星位, 三间底下/三天之家→三间低夹, 二减→二间, 清零→轻灵, 沾→粘,
  骑行/起形→棋形, 监冲→尖冲, 煎→尖, 拖(when it means 托)→托, 加击→夹击, 打击(when it means 打吃)→打吃, 正子→征子.
  Common terms: 定式 星位 小目 目外 高目 超高目 三三 五五 挂角 小飞挂 大飞挂 一间高挂 二间高挂 一间低夹 一间高夹 二间低夹
  二间高夹 三间低夹 三间高夹 反夹 托 退 扳 连扳 断 粘 接 虎 尖 尖顶 尖冲 肩冲 飞 跳 拆 拆二 立二拆三 立 长 爬 压 挡 碰
  靠 顶 冲 挖 点 点角 点三三 打吃 叫吃 提 征子 引征 枷 劫 打劫 劫材 先手 后手 脱先 手筋 棋形 愚形 厚势 外势 实地
  薄味 轻灵 弃子 取势 取地 双飞燕 雪崩 大斜 妖刀 村正妖刀 芈氏飞刀 倒垂莲 大压梁 小鬼把门 无忧角 单关守角 小飞守角
  大飞守角 二间跳 二五侵分 觑 镇 封锁 出头 做活 净死 眼位 绝艺 AI 局部 定型 一路 二路 三路 四路.
- Keep the teacher's spoken words and style: do not paraphrase, shorten or add content. Add Chinese punctuation
  (，。？！、) in place of the spaces where it helps reading.
- If a passage is unclear and you cannot decide, keep it unchanged and list the segment index in `unclear`. A segment
  may be both fixed (clear words corrected) and unclear (one doubtful word left as it was).
- Write Go point names and lesson numbers the Chinese way: 33→三三, 55→五五, 拆2→拆二, 立2拆3→立二拆三. Keep Arabic
  numerals for scores, percentages and counts spoken as such (1.5目, 60%). A correction may change the number of
  characters (雾开→五五开). Remove garbage characters such as U+FFFD.
- When a move word is ambiguous (挡/当, 夹/加/尖, 长/站), you may look at the group's review packet
  `D:\tmp\review\packets\<key>.md` (key is in the batch): it lists the moves with the video time when each position
  appeared, so you can see what the teacher was placing at that moment.
- If the lesson's content does not fit the group it was put in (another opening, another corner shape), say so in
  `notes` and in the returned `topic_mismatch` field, quoting the segment indexes that show it.
- Never merge, split or reorder segments.

## Output
For each video write `D:\tmp\review\tfix\<vid>.json` with the Write tool, where vid is given in the batch:
`{"vid": "...", "fixed": {"<segment index, 0-based>": "corrected text of the whole segment", ...}, "unclear": [indexes],
"notes": "short remark"}`. List only segments you changed (punctuation alone counts as a change). Then return the
structured summary. Do not edit any other file.
