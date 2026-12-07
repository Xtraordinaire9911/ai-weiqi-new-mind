# 更新日志 / Changelog

本项目所有值得记录的改动都写在这里。格式遵循 [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/),版本号遵循[语义化版本 2.0.0](https://semver.org/lang/zh-CN/)。0.x 阶段何时升版本号,见 [docs/WORKFLOW.md](docs/WORKFLOW.md) 第 7 节。

All notable changes to this project are recorded here. The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/) and the version numbers follow [Semantic Versioning 2.0.0](https://semver.org/). When to bump the version during the 0.x phase is described in section 7 of [docs/WORKFLOW.md](docs/WORKFLOW.md).

## 未发布 / [Unreleased]

## [0.3] - 2026-12-07

### 新增 / Added

- 英文界面:桌面版左栏顶部、手机版“☰ 定式目录”里可切换 中文 / English,按钮、提示、组名和逐手讲解都有英文版,围棋术语统一用一份对照表(定式 joseki、星位 star point、三三 3-3 point、小飞挂 small knight approach、夹击 pincer、征子 ladder、引征 ladder breaker 等),英文译文已全部通读,有疑问的由第二人复核。README 和左栏写明两位讲解老师的段位与荣誉。

  English interface: a 中文 / English switch at the top of the left panel (in the ☰ 定式目录 drawer on a phone). Buttons, hints, group names and the per move notes all have an English version, Go terms follow one glossary (joseki, star point, 3-3 point, small knight approach, pincer, ladder, ladder breaker and so on), and all of the English text was read through, with a second reader on every doubtful entry. The README and the left panel give both teachers' ranks and titles.

- 逐手讲解:陈林涛三个系列和胡耀宇一课中老师讲到的着法,配有我们自己写的简短说明(没有可靠依据的留空),按手数逐步给出理由,不再只显示“讲解文字已省略”。老师原话仍只在私有数据里。

  Per move notes: the moves the teacher talks about in the three 陈林涛 series and the 胡耀宇 lesson have a short note in our own words (left empty where the source is unclear), giving the reasoning step by step, instead of a bare "commentary omitted". The teacher's own words stay in the private data.

- 新课程:胡耀宇《芈氏飞刀》一课,排在《定式大全》和《套路研究》之间,起手局面有名字和要点。

  New lesson: 胡耀宇's 芈氏飞刀, listed between 定式大全 and 套路研究, with named start positions and key points.

- 征子演示:只显示会影响选择的征子,也就是远处有没有子会改变结果、从而影响选哪个变化的征子;死在近处边角的不再列出。变化开头就有提示,按“演示征子”后用半透明粉色子画出逃跑路线。

  Ladder display: only ladders that matter to the choice are shown, meaning those where a distant stone changes the result and so the branch to pick. Ladders that end in the nearby corner or side are no longer listed. The hint appears from the start of a branch, and 演示征子 draws the escape path in translucent pink.

- 切换语言或刷新页面后停留在原来的组、原来的变化和手数,演示征子和训练模式的开关也保留(网址里记下组和局面)。

  Switching the language or reloading the page keeps the same group, branch and move, and keeps 演示征子 and training mode on if they were on (the group and position are kept in the address).

### 修复 / Fixed

- 棋盘下方手顺的编号、棋子上的数字和“第N手”现在一致,起手局面和脱先不再占号。

  The numbers in the move path, on the stones and in the move line now agree; start positions and tenuki no longer use up a number.

- 中文讲解又复核了一轮,改正数百处黑白说反、招法名称不对等错误,并补齐老师讲到而没有说明的约 2460 手。

  The Chinese notes were reviewed again: several hundred mistakes such as swapped colours and wrong move names are fixed, and about 2460 moves the teacher talks about that had no note now have one.

- 打包的网站补上了英文和征子需要的文件。

  The packaged site now includes the files that English and the ladders need.

- 手机上找不到左栏:以前要先点“更多”再点“目录”。现在顶部一直有“☰ 定式目录”按钮和当前组名,点开是整屏高的抽屉,语言、老师、搜索、全部分组、版本和算力都在里面,返回键、点外面或 ✕ 都能关闭。横屏补上了说明条、手顺和当前手数;触摸屏上的说明改成“长按 / 点一下”;长按出现的说明框不再被棋盘挡住。棋子上的数字重新居中。

  The left panel was hard to find on a phone, behind 更多 and then 目录. A "☰ 定式目录" button next to the current group name is now always in view and opens a full height drawer with the language switch, teachers, search, every group, the version and compute. The back button, a tap outside or ✕ closes it. Landscape phones get the legend, the path and the move line back, the legend talks about taps and long presses on touch screens, and the long press text no longer hides behind the board. The numbers on the stones are centred again.

- 第一次打开时默认显示左侧列表的第一组(《定式大全》第一组)的起手局面,不再是“星位-点三三”。

  On first open the viewer shows the start position of the first group in the list on the left (the first group of 定式大全) instead of 星位-点三三.

- 24 组棋谱对照视频修正:补回被提掉的扑和打入、T 线的棋子,以及被误切成单独起手的变化。

  24 groups corrected against the video: captured throw-ins and T line stones are back, and lines wrongly cut off as separate start positions are joined again.

- 拆分后的组丢失的要点已恢复;识谱漏掉的着法可以在节点前补插。

  Key points lost when groups were split are back, and moves the board reader missed can be inserted before a node.

- 分析节点上老师的下一手有 548 个（共 6211 个）不显示目差：强制评估其实做过，但写 SGF 时候选列表按目数只保留前 10 个，排得靠后的老师着法被截掉了。现在老师的着法总是保留。候选的先验原来是全盘策略的份额，四个空角还在时局部着法几乎都是 0%，现在显示为局部候选之间的份额（局部先验）。

  548 of the 6211 teacher moves at analysed nodes showed no score: the forced evaluation had been done, but the SGF writer kept only the 10 best candidates by score and cut the teacher moves ranked lower. Teacher moves now always stay. The prior shown for a candidate was its share of the whole board policy, which is about 0% for every local move while corners are still empty; it is now the share among the local candidates (局部先验).

- 棋盘上的列字母和行数字又小又淡（浅绿色、小字号），在木色棋盘上几乎看不清，手机上更小。现在改为深褐色粗体，字号约为一格的 0.4 倍（手机上不小于 10 像素），外加一圈浅色描边；棋盘左侧和上侧的边距加宽了 0.3 格，两位数的行号不会再压到第一条线上的棋子（界面 4.11）。

  The column letters and row numbers on the board were small and pale green, nearly unreadable on the wooden board and even smaller on a phone. They are now dark brown bold text about 0.4 cell high (at least 10 px on a phone) with a thin light outline, and the left and top margins are 0.3 cell wider so two digit row numbers no longer run into stones on the first visible line (interface 4.11).

### 变更 / Changed

- 看板重新整理:右侧只列当前局面的下一手(在根节点列出每个起手局面的第一手),用方向键或点击进入;每组的起手局面都摆出定式的关键棋子;AI 候选点悬停时在棋盘上醒目高亮,点击进入对应变化。

  The viewer is reorganised: the right panel lists only the next moves of the current position (at the root, the first move of each start position), entered with the arrow keys or a click; every group's start position shows the stones that define the joseki; hovering an AI candidate highlights its point clearly on the board, and a click enters that branch.

- 内容：《定式大全》重新分组为 35 组（“小目-小飞挂-三间低夹”和“小目-高挂-妖刀”各并入三间高夹，新增“星位-托角与一间高挂”），9 个视频按棋盘 T 列重新识谱，三个系列共 98 组重新做了 KataGo 局部分析。

  Content: 定式大全 is regrouped into 35 groups (the 3-4 point low approach with a three space low pincer and the high approach 妖刀 group now also cover the three space high pincer, and a new group covers the star point attach and one space high approach). Nine videos were read again including the T line of the board, and all 98 groups of the three series were analysed again with KataGo.

## [0.2] - 2026-12-05

### 新增 / Added

- 内容：陈林涛三个系列共 97 组全部生成，每组都与视频逐帧对照审查过（每个起手局面和每条变化的终点，两次独立审查加一次裁决），讲解转写全文校对，变化按名字列出（如“点三三”“芈氏飞刀:小尖”）。公开数据不含老师讲解文字，完整数据在私有仓库。

  Content: all 97 groups of the three 陈林涛 series, each reviewed against its video (every start position and the end of every line, two independent reviews and an adjudication), transcripts corrected in full, variations listed by name (for example 点三三, 芈氏飞刀:小尖). The public data has no teacher commentary; the full data is in the private repository.

- 对照视频审查工具 `tools/review/`，以及流水线读取审查结果的入口：`t_fix.json`（校对后的转写）和 `treefix_<组>.json`（dead、move、text_to、append、graft、label，按局面指纹定位）。

  The review against the video in `tools/review/`, and the pipeline inputs for its results: `t_fix.json` (corrected transcripts) and `treefix_<group>.json` (dead, move, text_to, append, graft, label, found by position key).

- README 改为真实查看器的动图和图示，由 `tools/capture_readme.py` 录制。

  The README shows animations and diagrams of the real viewer, recorded by `tools/capture_readme.py`.

### 修复 / Fixed

- 只有一个起手局面的组，打开时是空棋盘、起手被列成“脱先/他处”，空棋盘还做了无意义的 AI 分析。现在起手局面写进根节点，空根节点不再分析，查看器把起手列为“◇ 起手局面”（界面 4.10）。

  A group with one start position opened on an empty board with the start listed as "脱先/他处", and the empty board got a meaningless AI analysis. The start position now goes into the root, the empty root is no longer analysed, and the viewer lists starts as "◇ 起手局面" (interface 4.10).

- 按标题关键词分组放错的视频：45、46 号（小目守角）和 48 号（三三定式）单独成组，6 个组改为与内容相符的名字。

  Videos misplaced by title keywords: 45 and 46 (小目守角) and 48 (三三定式) have their own groups, and six groups are renamed to what they teach.

### 新增 / Added

- 私有数据方案:`tools/sync_private_data.ps1` 把生成的数据复制到私有数据仓库的本地克隆并提交,`tools/strip_commentary.py` 生成去掉老师讲解文字的副本,`docs/PRIVATE-DATA.md` 记录流程、待决事项和流水线切换说明。没有改动任何公开数据。

  Private data plan: `tools/sync_private_data.ps1` copies the generated data into the local clone of the private data repository and commits there, `tools/strip_commentary.py` makes a copy without the teacher commentary text, and `docs/PRIVATE-DATA.md` records the flow, the open decisions and the pipeline cutover notes. No public data is changed.

- `pipeline/run_queue.py`:下载、识谱、转写和 KataGo 分析各排各的队列,一个常驻引擎同时处理几个分组,视频先齐的分组先做。`pipeline/analyse_only.py` 只跑分析,不动 SGF。`pipeline/board_photo.py` 识别俯拍的实物木棋盘(手工摆子),需要单独运行,输出格式与 `board.py` 相同(只存 18 列)。

  `pipeline/run_queue.py` keeps separate queues for download, board reading, transcription and KataGo, with one engine that stays loaded and works on several groups at once, and whichever group has its videos first goes first. `pipeline/analyse_only.py` runs the analysis only and leaves the SGF files alone. `pipeline/board_photo.py` reads a photographed wooden board on which stones are placed by hand; it is run by hand and writes the same format as `board.py` (18 columns only).

- `pipeline/fixdict.json` 新增 77 条语音转写错字规则(共 380 条)。

  77 more transcription typo rules in `pipeline/fixdict.json` (380 in total).

- 分支模型:`main` 放已发布的版本,`develop` 做集成,另有 `feature/<topic>`、`fix/<topic>`、`data/<batch>`、`release/<version>` 和 `hotfix/<topic>`。步骤和命令见 `docs/WORKFLOW.md`。

  Branching model: `main` for released versions, `develop` for integration, `feature/<topic>`, `fix/<topic>`, `data/<batch>`, `release/<version>` and `hotfix/<topic>`. Steps and commands are in `docs/WORKFLOW.md`.

- `CONTRIBUTING.md`:提交信息的写法(Conventional Commits,简短、像人写的)、贡献条款(DCO 签署加一句重新授权的说明),以及 `.gitmessage` 模板。

  `CONTRIBUTING.md` with the commit message style (Conventional Commits, kept short and human), the contribution terms (DCO sign off plus a relicensing sentence), and a `.gitmessage` template.

- 一份简短的 PR 模板和三个 issue 表单(bug 报告、内容问题、视频建议)。

  A short pull request template and three issue forms (bug report, content issue, video suggestion).

- `tools/check_repo.py`:只需要 Python 3 的本地检查,涵盖 `index.html` 的引用、JSON 文件、`data/library.js` 与 SGF 文件是否一致、SGF 语法、Python 语法、不该提交的文件,以及一个粗略的令牌扫描。

  `tools/check_repo.py`, a local check that needs only Python 3: references in `index.html`, JSON files, `data/library.js` against the SGF files, SGF syntax, Python syntax, files that should not be committed, and a rough token scan.

- `docs/legal-notes.md`:许可证的决定(代码用 PolyForm Noncommercial,我们自己的数据和文档用 CC BY-NC-SA,要求署名,老师的讲解文字除外;更严的 PolyForm Strict 和 CC BY-NC-ND 考虑过但没有采用)以及背后的对比分析;`docs/COMPUTE-PLATFORMS.md`:云 GPU 方案清单,附 LRZ 说明。LICENSE 文件本身放在单独的 PR 里。

  `docs/legal-notes.md`, the license decision (PolyForm Noncommercial for the code, CC BY-NC-SA for our own data and docs, credit required, the teacher's commentary excluded; the stricter PolyForm Strict and CC BY-NC-ND were considered and not chosen) with the comparison behind it, and `docs/COMPUTE-PLATFORMS.md`, a list of cloud GPU options with notes on LRZ. The LICENSE files themselves come in a separate pull request.

- 文档采用双语形式:一段中文,紧跟对应的英文。

  The docs are bilingual, a Chinese paragraph followed by its English counterpart.

- `pipeline/layout.py`:棋盘识别现在对每个视频单独量出网格的位置(19 条格线的偏移和格距,精确到亚像素),不再只认 1134x720 的那一组常量。套路研究(1152 到 1158 宽)和避雷(1028 到 1174 宽)两个系列的视频因此可以识别。烧录进视频的字幕盖住棋盘最下面一行时,字幕的笔画不会再被读成棋子(一颗棋子周围的一圈必须几乎全是棋子的颜色);最后一手的标记是圆圈时也不会漏读棋子。

  `pipeline/layout.py`: board recognition now measures the position of the grid on every video (offset and pitch of the 19 grid lines, to a fraction of a pixel) instead of relying on the one set of constants for 1134x720. The videos of the series 套路研究 (1152 to 1158 px wide) and 避雷 (1028 to 1174 px wide) can be read this way. When a burned in subtitle covers the bottom line of the board, the strokes of the text are no longer read as stones (the band around a stone has to be almost completely stone coloured), and a last move marker shaped like a ring no longer hides the stone.

- `python wq.py fix-setup-turns [--work DIR] [--dry-run | --apply]`：列出每个分组里记错行棋方的起手局面；加 `--apply` 才会用 KataGo 只重新分析这些节点，并把改正后的条目写回 `a2.json`（先备份，保留树指纹）。`wq.py check` 也会报告这种情况。

  `python wq.py fix-setup-turns [--work DIR] [--dry-run | --apply]` lists, for every group, the set-up positions recorded for the wrong side; only with `--apply` does it ask KataGo again about just those nodes and write the corrected entries back into `a2.json` (backup first, tree fingerprint kept). `wq.py check` reports them too.

### 变更 / Changed

- `pipeline/board.py` 不再因为视频尺寸不是 1134x720 而拒绝它。1134x720 且符合第一种版式的视频照旧使用原来的常量,`b.json` 逐字节不变;其他视频先量出网格再识别。棋盘找不到、不是木色或在画面之间移动的视频仍然会被拒绝并写明原因。

  `pipeline/board.py` no longer rejects a video because its size is not 1134x720. Videos of 1134x720 that fit the first layout keep their old constants and their `b.json` stays byte for byte the same; all other videos get their grid measured first and are read afterwards. A video whose board is not found, not wood coloured or moves between frames is still rejected with a reason.

- `.gitignore` 现在还涵盖视频、音频、网络权重和凭据文件。新增的 `.gitattributes` 让 SGF 文件和 `data/library.js` 保持 LF 换行。

  `.gitignore` now also covers video, audio, network weights and credential files. New `.gitattributes` keeps SGF files and `data/library.js` on LF line endings.

- 查看器的视野改为完全由用户控制:去掉了「视角:自动」(它会在讲解提到征子、外势等词时自己切到全盘)。现在有「聚焦 / 扩大 / 全盘」三档,用棋盘下方的「－」「＋」逐档缩放,选择会记在浏览器里,换手、换棋谱集合都不变。聚焦范围仍按每个棋谱集合的棋子算一次。讲解提到的外围子如果在当前范围之外,提示条会写出来并带「显示全盘」按钮,由你决定要不要看。

  The viewer's zoom is now controlled by the user only. The "视角:自动" mode is gone: it switched to the full board by itself when the commentary mentioned things like 征子 or 外势. There are three steps (聚焦 focus / 扩大 wider / 全盘 full board), changed with the "－" and "＋" buttons under the board, remembered in the browser and unchanged when you step or switch collection. The focus crop is still computed once per collection from its stones. If outer stones mentioned in the commentary are outside the current view, the hint line says so and offers a "显示全盘" button, so you decide whether to look.

- 控制栏改成固定几何:每个按钮宽度固定,按钮位置不随手数、缩放、讲解或棋谱集合变化(「演示征子」不再隐藏,只是变灰),缩放按钮和步进按钮之间有空档和分隔线,说明条和手顺栏的空间是预留的,棋盘列在出现滚动条时也不会变窄。手机和平板上是 6 列 2 行的网格。

  The control bar now has a fixed geometry. Every button has a fixed width and keeps its place whatever the move, zoom, commentary or collection is (the ladder demo button is dimmed instead of hidden), the zoom buttons are set apart from the step buttons by a gap and a rule, the caption strip and the path bar have reserved space, and the board column keeps its width when a scrollbar appears. On phones and tablets the bar is a grid of 6 columns and 2 rows.

- 新增快进和快退:⏪ 后退 5 手,⏩ 前进 5 手(沿右侧列表选中的变化走,到终点为止),键盘用 PageUp、PageDown 或 Shift+左右方向键。「上一手」不再走到根节点之前的空棋盘上。

  Added fast rewind and fast forward: ⏪ back 5 moves, ⏩ forward 5 moves (along the variation selected in the right-hand list, up to the end of the line), with PageUp, PageDown or Shift with the left and right arrows on the keyboard. The previous button no longer steps past the first node onto an empty board.

### 修复 / Fixed

- 设置 `WEIQI_RETRY_REJECTED=1` 重试时，以前会删除旧的拒绝记录（`*.rej.json`）；现在只是忽略它，拒绝原因保留在磁盘上，再次被拒绝时由对应阶段覆盖。

  A retry with `WEIQI_RETRY_REJECTED=1` used to delete the old rejection records (`*.rej.json`). It now only ignores them, so the reasons stay on disk, and a stage that rejects the video again overwrites them.

- 云端批处理（`remote/`）落后于加固后的本机流水线：输出没有 `_meta`（树指纹、视角、完整标记），请求一次性全部写给引擎，也没有检查点。现在 `analyze_remote.py` 对每个分组直接调用 `pipeline/analyze2.py`，笔记本把它和 `treesync.py`、`wqutil.py` 一起写进工作目录，结果可以原样放进本机工作文件夹，不需要 `wq.py stamp`。新增 `remote/pack_inputs.py` 打包变化树（只含变化树，不含讲解文字），`setup_katago.py` 用发布页公布的 sha256 校验下载，笔记本核对权重文件的 sha256。测试在 `tests/test_remote_batch.py`。

  The cloud batch (`remote/`) had fallen behind the hardened local pipeline: its output had no `_meta` (tree fingerprint, perspective, complete flag), it wrote all requests to the engine at once and had no checkpoint. `analyze_remote.py` now calls `pipeline/analyze2.py` for every group, the notebook writes it into the working directory together with `treesync.py` and `wqutil.py`, and the results can be dropped into the local work folder as they are, no `wq.py stamp` needed. New `remote/pack_inputs.py` packs the variation trees (trees only, no commentary), `setup_katago.py` checks its download against the sha256 published on the release page, and the notebook checks the sha256 of the weights file. The tests are in `tests/test_remote_batch.py`.

  云端脚本还给没有着法的请求（摆子局面的节点）显式写入 `initialPlayer`：以前 KataGo 默认黑棋先走，老师接着走白棋的摆子局面按错误的一方分析了。规则与本机 `analyze2.py` 里的修复相同，测试在 `tests/test_remote_batch.py`。

  The cloud script also states `initialPlayer` explicitly for requests without moves (nodes of a position set up from stones): KataGo used to assume Black to move, so a set-up position where the teacher continues with White was analysed for the wrong side. The rule is the same as the fix in the local `analyze2.py`; the tests are in `tests/test_remote_batch.py`.

- `tools/build.ps1` 写出的占位 SGF 文件,文字里带有未转义的 `]`(就是 "C[]" 这几个字),所以不是合法的 SGF。现在改了文字,并且对分组名、来源名和视频标题做了转义。仓库里已有的 90 个占位文件没有动,等对应分组填充内容时会被替换,`tools/check_repo.py` 把它们汇总成一条警告。

  The placeholder SGF files written by `tools/build.ps1` contained an unescaped `]` in their text (the words "C[]"), so they were not valid SGF. The text is changed and group names, source names and video titles are now escaped. The 90 placeholders already in the repo are untouched, they get replaced when a group is filled in, and `tools/check_repo.py` reports them as one warning.

- 起手局面（视频开头直接摆在棋盘上、没有着法的局面）的分析请求没有带 `initialPlayer`，KataGo 自己猜先手，几乎总是黑棋，所以老师接下来走白棋的起手局面是按黑棋分析的，候选点、排序和训练题都在错误的一方。现在 `analyze2.query` 在没有着法时发送 `side_to_move()` 算出的颜色，续跑时旧检查点里记错的条目会被丢弃，合并时发现记错的条目会给出警告。不带区域外棋子的对照分析如果与主分析的行棋方不同，就不再拿它们的最优点作比较。详见 `docs/PREMORTEM.md` 的事件 12。

  The analysis request for a position set up from stones (no moves, as at the start of a video) carried no `initialPlayer`, so KataGo guessed who moves first, nearly always Black. A set-up position where the teacher plays White next was therefore analysed for Black, and its candidates, ranking and quiz questions were on the wrong side. `analyze2.query` now sends the colour from `side_to_move()` when there are no moves, a resumed run drops wrongly recorded entries from an old checkpoint, and the merge warns about them. The control run without the outside stones is no longer compared with the main run when the two are for different sides. See incident 12 in `docs/PREMORTEM.md`.

- 候选列表里同一个点可能出现两次、目差还不一样。现在老师着法的强制评估顶替主搜索里访问数很少的那一条,每个点只写一条。

  A candidate list could name the same point twice with two different losses. The forced evaluation of the teacher's move now replaces the few visit entry of the main search, one entry per point.

- 老师的某个变化由另一方先走(一方脱先)时,以前仍按行棋方做强制评估,正负号是错的。现在 `analyze2.py` 不再评估这种着法,合并时丢弃旧分析文件里的这类条目并在注释里写明未评估;查看器的变化列表和分支提示框只在子节点颜色等于行棋方时显示目差。

  A variation of the teacher that starts with the other colour (one side played elsewhere) was still force evaluated for the side to move, with the wrong sign. `analyze2.py` no longer searches such a move, the merge drops these entries from older analysis files and says in the comment that the move was not evaluated, and the variation list and the branch tooltip of the viewer show a loss only when the colour of the child is the side to move.

- 引擎崩溃时打到标准输出的内容现在按噪声处理:能按 JSON 解析但不是对象的行(例如单独一个数字)和非 UTF-8 字节,不会再让分析出错或让整个队列卡住。

  What a crashing engine prints on stdout is now treated as noise: a line that parses as JSON without being an object (a bare number, say) and bytes that are not UTF-8 no longer break the analysis or hang the queue.

- 在本机(`localhost`、`127.0.0.1`)打开页面时,`data/library.js` 改为先从服务器取,取不到才用缓存,重新打包后第一次刷新就是新数据;其他域名行为不变。界面版本 4.9。

  When the page is served from the local machine (`localhost`, `127.0.0.1`), `data/library.js` is now fetched from the server first, with the cache as fallback, so the first reload after a repack shows the new data. Other hosts behave as before. Interface version 4.9.

## [0.1] - 2026-11-01

第一个快照。之前的改动没有版本记录,无法重建,所以把当时的状态称为 v0.1(按语义化版本视为 0.1.0;已有的标签 `v0.1` 保持不变,之后的版本使用三段式,例如 `v0.2.0`)。

First snapshot. Earlier changes were not versioned and cannot be rebuilt, so the state at this point is called v0.1 (read as 0.1.0 under SemVer; the existing tag `v0.1` stays as it is and later versions use three numbers, such as `v0.2.0`).

### 新增 / Added

- 查看器 `index.html`:浏览 SGF 变化树;老师讲解、要点、引擎评估和周边子力的卡片;候选点悬停预览、点击固定;老师的着法用蓝色虚线圈加序号标出;视频时间点链接;局部聚焦和全盘两种视角,并带征子演示;版本号和数据时间戳。

  Viewer `index.html`: browse the SGF variation tree; cards for the teacher's commentary, key points, engine evaluation and nearby stones; hover preview and click to pin for candidate moves; the teacher's moves as dashed blue circles with sequence numbers; links to video time stamps; focused and whole board views with a ladder demo; version and data time stamps.

- 数据:陈林涛《定式大全》的四个分组已做成 SGF(其中一个带有新版引擎评估);视频清单和合并计划;约 300 条的错别字词典。

  Data: four groups of Chen Lintao's "Joseki Encyclopedia" as SGF (one of them with the new engine evaluation); the video list and merge plan; a typo dictionary of about 300 entries.

- 流水线:下载、Whisper 转写、OpenCV 识别棋盘、构建变化树、KataGo 局部分析(只分析分叉点,老师的着法一定会评估)、输出 SGF。

  Pipeline: download, Whisper transcription, OpenCV board recognition, variation tree, KataGo local analysis (branch points only, the teacher's moves always evaluated), SGF output.

### 修复 / Fixed

- 沿途发现并修复的严重错误:(1) KataGo 的目差是从黑方视角给出的,没有换算成行棋方视角,导致"最优"点选错;(2) 变化预览里的棋子颜色反了;(3) 没有显示老师的着法;(4) 缓存导致页面是旧的;(5) 局部搜索下的全盘胜率没有意义,已经去掉。

  Serious mistakes found along the way: (1) KataGo scores are from Black's point of view and were not converted, so the "best" move was wrong; (2) stone colors in variation previews were swapped; (3) the teacher's moves were not shown; (4) caching served an old page; (5) the whole board winrate is meaningless under a local search and was removed.

[Unreleased]: https://github.com/Xtraordinaire9911/ai-weiqi-new-mind/compare/v0.3...develop
[0.3]: https://github.com/Xtraordinaire9911/ai-weiqi-new-mind/releases/tag/v0.3
[0.2]: https://github.com/Xtraordinaire9911/ai-weiqi-new-mind/releases/tag/v0.2
[0.1]: https://github.com/Xtraordinaire9911/ai-weiqi-new-mind/releases/tag/v0.1
