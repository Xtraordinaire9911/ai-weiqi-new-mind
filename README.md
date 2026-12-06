# ai-weiqi-new-mind

围棋定式、套路和避雷的学习库：把老师的视频课整理成可以一步步走的 SGF 变化树，每一手配上要点和 KataGo 局部评估，离线打开就能学。

A study library of Go joseki, trick openings and trap avoidance: a teacher's video lessons turned into SGF variation trees you can step through, with key points and a local KataGo evaluation on every move. It opens offline.

<p align="center"><img src="docs/img/browse.gif" width="820" alt="按名字进入变化并逐手播放 / Entering a named variation and stepping through it"></p>

**[→ 快速上手：一步一步打开使用 / Getting started, step by step](#快速上手--getting-started)**

## 快速上手 / Getting started

不需要懂编程，也不需要联网安装任何东西。按下面 4 步做，大约 3 分钟。

You need no programming and no installation from the internet. Follow the 4 steps below; it takes about 3 minutes.

> ⚠️ 在 GitHub 网页上点 `index.html` 只会看到一堆代码，那不是打开方式。必须先下载到自己电脑上。
>
> ⚠️ Clicking `index.html` on the GitHub web page only shows code; that is not how to open it. Download it to your computer first.

### 第 1 步：下载 / Step 1: download

1. 在本页顶部找到绿色的 **`<> Code`** 按钮，点一下。

   Find the green **`<> Code`** button at the top of this page and click it.

2. 在弹出的菜单最下面点 **Download ZIP**。浏览器会下载一个名为 `ai-weiqi-new-mind-main.zip` 的文件，通常在“下载”文件夹里。

   At the bottom of the menu, click **Download ZIP**. Your browser downloads a file named `ai-weiqi-new-mind-main.zip`, usually into your Downloads folder.

### 第 2 步：解压 / Step 2: unpack

**一定要先解压**。直接在压缩包里双击文件，打开的是一个缺了数据的临时副本，页面会是空的。

**Unpack it first.** Double-clicking a file inside the ZIP opens a temporary copy without the data, and the page stays empty.

| 系统 / System | 怎么做 / How |
|---|---|
| Windows | 右键点 ZIP 文件 → **全部解压缩…** → **解压缩**。 / Right-click the ZIP → **Extract All…** → **Extract**. |
| macOS | 双击 ZIP 文件，旁边会出现同名文件夹。 / Double-click the ZIP; a folder with the same name appears next to it. |
| Linux | 右键 → **在此处解压**，或在终端运行 `unzip ai-weiqi-new-mind-main.zip`。 / Right-click → **Extract Here**, or run `unzip ai-weiqi-new-mind-main.zip` in a terminal. |

解压后打开文件夹 `ai-weiqi-new-mind-main`，里面能看到 `index.html`、`start-windows.bat` 等文件，就对了。

Open the folder `ai-weiqi-new-mind-main`; if you see `index.html`, `start-windows.bat` and the other files, you are in the right place.

### 第 3 步：打开 / Step 3: open

| 系统 / System | 双击这个文件 / Double-click this file | 第一次会遇到 / The first time |
|---|---|---|
| Windows | `start-windows.bat` | 如果出现蓝色的“Windows 已保护你的电脑”，点 **更多信息** → **仍要运行**。 / If a blue "Windows protected your PC" box appears, click **More info** → **Run anyway**. |
| macOS | `start-mac.command` | 如果提示“无法打开，因为来自身份不明的开发者”，改为按住 Control 键点这个文件 → **打开** → 再点 **打开**。 / If it says it "cannot be opened because it is from an unidentified developer", Control-click the file → **Open** → **Open** again. |
| Linux | 在这个文件夹里打开终端，运行 `sh start-linux.sh` / Open a terminal in this folder and run `sh start-linux.sh` | 无 / Nothing special. |

会弹出一个黑色小窗口，显示“定式库已启动”，几秒后浏览器自动打开定式库。**用的时候别关这个黑窗口**，用完再关。

A small black window appears saying "The joseki library is running", and a few seconds later your browser opens the library. **Keep that black window open while you use it**, and close it when you are done.

<details>
<summary><b>提示“没有找到 Python”怎么办 / What if it says Python was not found</b></summary>

不装也能用：脚本会直接用浏览器打开 `index.html`，功能一样。你也可以自己双击 `index.html`。推荐用 Chrome 或 Edge 浏览器。

It still works without it: the script opens `index.html` in your browser directly, with the same features. You can also double-click `index.html` yourself. Chrome or Edge is recommended.

想装的话：到 https://www.python.org/downloads/ 下载安装。Windows 安装时**务必勾选**第一页下方的 **Add python.exe to PATH**。macOS 和大多数 Linux 已经自带 Python 3。

If you want to install it: download it from https://www.python.org/downloads/ . On Windows, **tick** **Add python.exe to PATH** at the bottom of the first installer page. macOS and most Linux systems already have Python 3.

</details>

### 第 4 步：开始学 / Step 4: start studying

1. 左边是定式列表，按系列分组。点一个名字，例如“星位-点三三”。

   On the left is the list of joseki, grouped by series. Click a name, for example 星位-点三三.

2. 右边“变化”列表里点一个变化（例如【点三三】），或用键盘 ↑↓ 选择、→ 进入。

   In the 变化 (variations) list on the right, click one (for example 【点三三】), or choose with ↑↓ and enter with →.

3. 用 ← → 或棋盘下方的按钮一手一手前进后退。右边会显示这一手的要点、AI 评估，点 ▶ 时间可以跳到视频里老师讲这一手的地方。

   Step with ← → or the buttons under the board. The right side shows the key points and the AI evaluation of the move; click a ▶ time to jump to that moment of the teacher's video.

4. 鼠标停在蓝色虚线圈上可以预览老师的整条变化，停在半透明棋子上可以看 AI 的下法。

   Hover a blue dashed ring to preview the teacher's whole line, or a translucent stone to see the AI's line.

### 常见问题 / Troubleshooting

| 现象 / What you see | 原因与解决 / Cause and fix |
|---|---|
| 页面是空白的，左边没有定式 / The page is blank, no joseki on the left | 多半是没解压就打开了。回到第 2 步解压后再打开。 / Most likely it was opened inside the ZIP. Go back to step 2, unpack, then open. |
| 双击 `.bat` 后窗口一闪就没了 / The `.bat` window flashes and closes | 右键 `start-windows.bat` → **在终端中打开**（或先打开“命令提示符”，把文件拖进去回车），就能看到提示。 / Right-click `start-windows.bat` → **Open in Terminal** (or open Command Prompt, drag the file in and press Enter) to read the message. |
| 浏览器没自动打开 / No browser opened | 把黑窗口里的地址（例如 `http://127.0.0.1:8765/`）复制到浏览器地址栏。 / Copy the address in the black window (for example `http://127.0.0.1:8765/`) into the browser's address bar. |
| 页面顶部出现“有新版本，点这里更新” / "有新版本，点这里更新" appears at the top | 点一下即可，这是更新查看器的提示。 / Click it; it updates the viewer. |
| 想在手机上用 / You want it on a phone | 手机上打开本地文件不方便，见 [docs/MOBILE-AND-HOSTING.md](docs/MOBILE-AND-HOSTING.md)。 / Opening local files on a phone is awkward; see [docs/MOBILE-AND-HOSTING.md](docs/MOBILE-AND-HOSTING.md). |
| 想用别的软件看棋谱 / You want the game records in another program | `data/sgf/` 里的 SGF 文件可以用 Sabaki、Lizzie 等软件打开。 / The SGF files in `data/sgf/` open in Sabaki, Lizzie and similar programs. |

## 一眼看懂 / At a glance

| | |
|---|---|
| <img src="docs/img/branches.gif" width="400" alt="老师变化预览 / Teacher branch preview"> | <img src="docs/img/ai.gif" width="400" alt="AI 局部候选 / Local AI candidates"> |
| **老师的变化**：蓝色虚线圈和序号是老师在视频里走过的分支，悬停即可预览整条分支，不用先点进去。<br><br>**Teacher's lines**: blue dashed rings with numbers are the branches the teacher plays in the video. Hover one to preview the whole branch without entering it. | **AI 局部候选**：半透明棋子是 KataGo 在这个角里的候选，数字表示比局部最优差几目，悬停查看它的变化图。<br><br>**Local AI candidates**: translucent stones are KataGo's candidates in this corner, and the number says how many points each is behind the local best. Hover one to see its line. |
| <img src="docs/img/quiz.gif" width="400" alt="训练模式 / Training mode"> | <img src="docs/img/phone.png" width="190" alt="手机布局 / Phone layout"> |
| **训练模式**：从库里按定式出题，你在棋盘上落子，答完可以对照老师和 AI 的下法，错题按间隔重复安排复习。<br><br>**Training mode**: problems drawn from the library, you place the move, and reviews follow spaced repetition. | **手机也能用**：窄屏自动换成手机布局，长按棋盘等于悬停。<br><br>**Works on a phone**: a narrow screen switches to the phone layout, and a long press on the board acts as hover. |

## 内容 / What is inside

讲解老师：**陈林涛**，业余7段（本人 B 站简介与所在棋院公布，2025 年升段），国家一级运动员（本人简介），2023 年传统体育国际交流大赛围棋公开组男子个人冠军，2019 年海峡两岸大学生业余围棋锦标赛个人第一；**胡耀宇**，中国职业八段，理光杯冠军（2007）、新人王战冠军（1999）、CCTV 杯冠军（2001），LG 杯世界棋王战亚军（2007），现为围甲上海队教练兼队员。来源见文末“讲解老师资料来源”。

Teachers: **Chen Lintao** (陈林涛), amateur 7-dan (his Bilibili profile and his Go school, promoted in 2025), national first-class athlete (self reported), men's individual Go champion of the 2023 International Traditional Sports Exchange Competition and individual winner of the 2019 Cross-Strait University Amateur Go Championship; **Hu Yaoyu** (胡耀宇), Chinese professional 8-dan, winner of the Ricoh Cup (2007), Xinren Wang (1999) and CCTV Cup (2001), runner-up of the LG Cup (2007), player-coach of the Shanghai team in the Chinese A League. Sources are listed under "Teacher facts: sources" at the end.

看板有中文和英文两种界面，左栏顶部（手机在“更多”里）可以切换“中文 / English”，选择会记在浏览器里，第一次打开时跟随浏览器语言。英文界面里的日语外来词（如 joseki、sente、hane）第一次出现时会注明中文和拼音，例如 “joseki (cn: 定式 dìngshì)”。

The viewer has a Chinese and an English interface. Switch with "中文 / English" at the top of the left panel (on a phone under "More"); the choice is remembered in the browser, and the first visit follows the browser language. In English, Japanese loanwords such as joseki, sente or hane are followed by the Chinese characters and pinyin at their first occurrence, for example "joseki (cn: 定式 dìngshì)".

| 系列 / Series | 分组 / Groups | 说明 / Notes |
|---|---|---|
| 陈林涛《定式大全》 | 35 | 星位、小目、高目各类挂角与夹击，小目守角，三三与目外定式；变化按名字列出，例如“点三三”“芈氏飞刀:小尖” / Star point, 3-4 point and high point approaches and pincers; 3-4 point enclosures, 3-3 and 5-3 point joseki; variations are listed by name |
| 胡耀宇《芈氏飞刀》 | 1 | 芈氏飞刀的详细分析，按变化名列出；接在《定式大全》的点三三之后学 / A detailed analysis of 芈氏飞刀 (the Mi Yuting flying knife), listed by variation name; study it after the 点三三 part of 《定式大全》 |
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

## 文件夹 / Folders

| 路径 / Path | 说明 / What it is |
|---|---|
| `index.html` | 查看器 / the viewer |
| `data/sgf/` | 生成的 SGF / generated SGF files |
| `data/sources/` | 视频清单与分组计划 / video lists and grouping plans |
| `pipeline/` | 流水线脚本 / pipeline scripts |
| `tools/` | 打包、录制 README 动图等工具 / bundling, README recording and other tools |
| `docs/` | 架构、引擎设置、手机与托管等说明 / architecture, engine setup, phone and hosting notes |

## 内容来源与版权 / Content sources and copyright

老师讲解来自 B 站 UP 主 **陈林涛** 的公开视频，以及 **胡耀宇** 老师在 B 站频道“围棋研究室”发布的芈氏飞刀讲解视频的语音转写。视频和讲解的版权归原作者，讲解文字不在本仓库任何许可证的范围内，仅用于个人学习研究；**原作者或权利人提出要求时会立即移除**。README 里的动图隐藏了讲解文字。仓库不含视频、KataGo 程序和权重。

The teacher's words come from transcribing the public videos of the Bilibili uploader **陈林涛** (Chen Lintao) and the 芈氏飞刀 lesson by **胡耀宇** (Hu Yaoyu) published on the Bilibili channel 围棋研究室. The copyright of the videos and the commentary stays with the author; the commentary text is outside every license of this repository and is used for personal study only. **It will be removed at once if the author or rights holder asks.** The animations in this README hide the commentary. No videos, KataGo program or weights are included.

## 讲解老师资料来源 / Teacher facts: sources

胡耀宇：中英文维基百科、新华网 2025-10-27 与上观新闻 2026-11 的报道（八段、教练兼队员）、新浪体育 2015 专访；理光杯冠军见维基百科“理光杯”条目。陈林涛：本人 B 站资料（业余7段、国家一级运动员，属自述）、厦门乌鹭棋院 2025-08 稿件（升业余7段）、腾讯围棋（2023 传统体育国际交流大赛冠军）、搜狐 2019-11（海峡两岸大学生赛个人第一）。“福建省冠军”的具体赛事没有可靠来源，因此没有写入。

Hu Yaoyu: Wikipedia (zh, en), Xinhua 2025-10-27 and Shanghai Observer 2026-11 reports (8-dan, player-coach), a Sina Sports interview from 2015; the Ricoh Cup title is listed in the Chinese Wikipedia article on the Ricoh Cup. Chen Lintao: his Bilibili profile (amateur 7-dan and national first-class athlete, self reported), a Xiamen Wulu Go school article from 2025-08 (promotion to 7-dan), Tencent Go news (2023 competition win), Sohu 2019-11 (Cross-Strait university championship). His profile also says "Fujian champion", but no reliable source names that event, so it is left out.

- https://zh.wikipedia.org/wiki/%E8%83%A1%E8%80%80%E5%AE%87 · https://en.wikipedia.org/wiki/Hu_Yaoyu · https://zh.wikipedia.org/wiki/%E7%90%86%E5%85%89%E6%9D%AF
- https://www.news.cn/sports/20251027/b17554b3cfdc44c98af06d077683e006/c.html · https://www.shobserver.cn/sgh/detail?id=4089741 · http://sports.sina.com.cn/go/2015-06-11/17297632115.shtml
- https://api.bilibili.com/x/web-interface/card?mid=160181458 · https://52weiqi.cn/nd.jsp?id=465 · https://news.txwq.qq.com/news/mlist/id/14873.html · https://www.sohu.com/a/356673143_764877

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
