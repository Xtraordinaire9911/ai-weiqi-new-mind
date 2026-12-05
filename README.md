# ai-weiqi-new-mind

围棋定式、套路和避雷的学习库：把老师的视频课整理成可以一步步走的 SGF 变化树，每一手配上要点和 KataGo 局部评估，离线打开就能学。

A study library of Go joseki, trick openings and trap avoidance: a teacher's video lessons turned into SGF variation trees you can step through, with key points and a local KataGo evaluation on every move. It opens offline.

<p align="center"><img src="docs/img/browse.gif" width="820" alt="按名字进入变化并逐手播放 / Entering a named variation and stepping through it"></p>

## 一眼看懂 / At a glance

| | |
|---|---|
| <img src="docs/img/branches.gif" width="400" alt="老师变化预览 / Teacher branch preview"> | <img src="docs/img/ai.gif" width="400" alt="AI 局部候选 / Local AI candidates"> |
| **老师的变化**：蓝色虚线圈和序号是老师在视频里走过的分支，悬停即可预览整条分支，不用先点进去。<br><br>**Teacher's lines**: blue dashed rings with numbers are the branches the teacher plays in the video. Hover one to preview the whole branch without entering it. | **AI 局部候选**：半透明棋子是 KataGo 在这个角里的候选，数字表示比局部最优差几目，悬停查看它的变化图。<br><br>**Local AI candidates**: translucent stones are KataGo's candidates in this corner, and the number says how many points each is behind the local best. Hover one to see its line. |
| <img src="docs/img/quiz.gif" width="400" alt="训练模式 / Training mode"> | <img src="docs/img/phone.png" width="190" alt="手机布局 / Phone layout"> |
| **训练模式**：从库里按定式出题，你在棋盘上落子，答完可以对照老师和 AI 的下法，错题按间隔重复安排复习。<br><br>**Training mode**: problems drawn from the library, you place the move, and reviews follow spaced repetition. | **手机也能用**：窄屏自动换成手机布局，长按棋盘等于悬停。<br><br>**Works on a phone**: a narrow screen switches to the phone layout, and a long press on the board acts as hover. |

## 内容 / What is inside

| 系列 / Series | 分组 / Groups | 说明 / Notes |
|---|---|---|
| 陈林涛《定式大全》 | 34 | 星位、小目、高目各类挂角与夹击，小目守角，三三与目外定式；变化按名字列出，例如“点三三”“芈氏飞刀:小尖” / Star point, 3-4 point and high point approaches and pincers; 3-4 point enclosures, 3-3 and 5-3 point joseki; variations are listed by name |
| 陈林涛《套路研究》 | 18 | AI 时代的新下法与应对，一个视频一个 SGF / New AI-era moves and answers, one SGF per video |
| 陈林涛《避雷》 | 45 | 骗招与无理手的简明应对，一个视频一个 SGF / Simple answers to traps and overplays, one SGF per video |

每个 SGF 都和视频逐帧核对过：每个起手局面和每条变化的终点都对照视频截图检查，由两个独立的审查各看一遍，再由第三方裁决。

Every SGF was checked against its video: each start position and the end of each line were compared with frames from the video by two independent reviews, and a third pass decided between them.

## 每一手有什么 / What each move carries

```mermaid
flowchart LR
  M["一手棋 / a move"] --> T["老师讲解<br/>teacher's words<br/>(点时间跳回视频 / time links to the video)"]
  M --> K["要点与考量<br/>key points"]
  M --> A["AI 局部评估<br/>local AI evaluation"]
  M --> P["周边子力影响<br/>effect of outside stones"]
```

- **老师讲解**：视频语音逐句校对后的文字，带时间点，点一下回到视频那一秒。

  **Teacher's words**: the speech of the video, corrected sentence by sentence, with time links back to that second of the video.

- **要点与考量**：从讲解里提炼的取舍理由和避雷点。

  **Key points**: the trade-offs and traps, distilled from the explanation.

- **AI 局部评估**：KataGo 只在这个定式涉及的区域里搜索，给出比局部最优差几目；老师走的每一手都会单独评估。

  **Local AI evaluation**: KataGo searches only the area the joseki uses and reports points behind the local best. Every teacher move is evaluated on its own.

- **周边子力影响**：去掉区域外的子之后，结论是否改变（比如征子）。

  **Effect of outside stones**: whether the conclusion changes once the stones outside the area are removed, for example for a ladder.

## 怎么做出来的 / How it is made

```mermaid
flowchart LR
  V["视频<br/>video"] --> S["语音转写<br/>speech to text"]
  V --> B["逐帧识谱<br/>board from frames"]
  B --> G["变化树<br/>variation tree"]
  S --> R
  G --> K["KataGo 局部分析<br/>local analysis"]
  G --> R["对照视频审查<br/>review against the video"]
  R --> F["修正与命名<br/>fixes and names"]
  K --> O["SGF"]
  F --> O
  O --> W["查看器<br/>viewer"]
```

流水线在 `pipeline/`：`orch2.py` 负责下载、转写、识谱、建树和合成 SGF，`analyze2.py` 运行 KataGo。审查得到的修正写在每组的 `treefix_<组>.json` 和 `t_fix.json` 里，重建时自动套用，所以修正不会因为重新生成而丢失。

The pipeline lives in `pipeline/`: `orch2.py` downloads, transcribes, reads the board, builds the tree and writes the SGF, and `analyze2.py` runs KataGo. Fixes from the review are kept per group in `treefix_<group>.json` and `t_fix.json` and are applied on every rebuild, so a regeneration never loses them.

## 看棋盘 / Reading the board

| 标记 / Mark | 意思 / Meaning |
|---|---|
| 红圈 / red ring | 最后一手 / the last move |
| 蓝色虚线圈 + 序号 / blue dashed ring + number | 老师走的变化，对应右侧列表 / a teacher's variation, same number as the list on the right |
| 半透明棋子 / translucent stone | AI 候选，颜色是行棋方 / AI candidate, colored as the side to move |
| 圈色与数字 / ring color and number | 比局部最优差几目，绿色在 0.3 目以内 / points behind the local best, green within 0.3 |
| 【名字】 / 【name】 | 变化名，例如“点三三” / variation name, for example 点三三 |

键盘：←→ 前进后退，↑↓ 选择变化。左上角显示界面版本和数据时间。

Keyboard: ←→ step, ↑↓ choose a variation. The top left shows the interface version and the data time.

## 使用 / Usage

双击 `index.html` 即可离线使用，数据在 `data/library.js`。如果浏览器限制 `file://`，运行 `python pipeline/serve.py`，然后打开 http://localhost:8765 。SGF 在 `data/sgf/` 下，也可以用 Sabaki、Lizzie 等软件打开。

Double-click `index.html` to use it offline; the data is in `data/library.js`. If your browser restricts `file://`, run `python pipeline/serve.py` and open http://localhost:8765 . The SGF files under `data/sgf/` also open in Sabaki, Lizzie and similar programs.

| 路径 / Path | 说明 / What it is |
|---|---|
| `index.html` | 查看器 / the viewer |
| `data/sgf/` | 生成的 SGF / generated SGF files |
| `data/sources/` | 视频清单与分组计划 / video lists and grouping plans |
| `pipeline/` | 流水线脚本 / pipeline scripts |
| `tools/` | 打包、录制 README 动图等工具 / bundling, README recording and other tools |
| `docs/` | 架构、引擎设置、手机与托管等说明 / architecture, engine setup, phone and hosting notes |

## 内容来源与版权 / Content sources and copyright

老师讲解来自 B 站 UP 主 **陈林涛** 公开视频的语音转写。视频和讲解的版权归原作者，讲解文字不在本仓库任何许可证的范围内，仅用于个人学习研究；**原作者或权利人提出要求时会立即移除**。README 里的动图隐藏了讲解文字。仓库不含视频、KataGo 程序和权重。

The teacher's words come from transcribing the public videos of the Bilibili uploader **陈林涛** (Chen Lintao). The copyright of the videos and the commentary stays with the author; the commentary text is outside every license of this repository and is used for personal study only. **It will be removed at once if the author or rights holder asks.** The animations in this README hide the commentary. No videos, KataGo program or weights are included.

## 许可证与署名 / License and credit

代码采用 PolyForm Noncommercial 1.0.0，为本项目编写的数据和文档采用 CC BY-NC-SA 4.0：可以非商业使用、修改和分享，但必须署名。商业使用请另行联系。完整说明见 [NOTICE.md](NOTICE.md)。

The code is under PolyForm Noncommercial 1.0.0 and the data and documents written for this project are under CC BY-NC-SA 4.0: noncommercial use, changes and sharing are allowed with credit. For commercial use, please ask. The full details are in [NOTICE.md](NOTICE.md).

```
基于 Xtraordinaire9911 的 ai-weiqi-new-mind（https://github.com/Xtraordinaire9911/ai-weiqi-new-mind），代码采用 PolyForm Noncommercial 1.0.0 许可，数据与文档采用 CC BY-NC-SA 4.0 许可
Based on ai-weiqi-new-mind by Xtraordinaire9911 (https://github.com/Xtraordinaire9911/ai-weiqi-new-mind), licensed under PolyForm Noncommercial 1.0.0 (code) and CC BY-NC-SA 4.0 (data and docs)
```

## 版本 / Versions

`v0.x` 阶段只在一大批内容完成后升版本，记录见 [CHANGELOG.md](CHANGELOG.md)。全部视频处理完、经过使用者测试并稳定之后才发布 `v1.0`。

On `v0.x` the version goes up only after a large batch of content is done; see [CHANGELOG.md](CHANGELOG.md). `v1.0` comes after all videos are finished, tested by users and stable.
