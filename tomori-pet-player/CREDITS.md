# 致谢、素材出处与版权声明（CREDITS）

> **本项目是粉丝向非官方二创，与 BanG Dream! 官方、Bushiroad、Craft Egg、武士道及各版权方均无关联。**
> 代码以 MIT 许可开源（见 `LICENSE`）。但下面列出的**第三方素材 / 音乐 / 模型 / 画面 / 字体**版权归各自作者与权利人所有，**不适用 MIT 许可**，仅用于非商业的同人展示与学习交流。
> 如果你是权利人，不希望自己的作品被使用，请通过 GitHub Issue 或 B 站私信联系，我会立即删除并停止分发。
>
> 项目：**高松灯 · 咕咕嘎嘎桌宠播放器** ｜ GitHub：[Sukiyakiou/Interesting-ideas · tomori-pet-player](https://github.com/Sukiyakiou/Interesting-ideas/tree/main/tomori-pet-player)
> 维护者：Sukiyakiou ｜ 整理日期：2026-12-15

---

## 0. 角色与 IP

- **高松灯（Takamatsu Tomori）／ BanG Dream! It's MyGO!!!!!**：角色与作品版权归 © BanG Dream! Project、Bushiroad、Craft Egg, Inc.、武士道等原权利人所有。
- **「咕咕嘎嘎」企鹅梗 / 企鹅装高松灯**：来自 BanG Dream! 同人二创与网络迷因（咕咕嘎嘎企鹅 + 高松灯企鹅服二创），并非本项目原创。本项目里的企鹅形象参考了各位 UP 主的二创造型（见 §1、§6）。
- 本项目为**非商业、非官方**同人作品；如官方或权利人提出要求，会删除相关素材与内容。

---

## 1. 角色动画与参考视频

| 项目 | 内容 |
| --- | --- |
| 视频 | **🐧《说了再见》（完整版）🐧** — [BV1Mjgg6BEei](https://www.bilibili.com/video/BV1Mjgg6BEei/) ｜ UP：**夏日枯竭中** |
| 本项目用到的部分 | ① 桌宠角色动画：取自视频 **67.07s–70.20s** 的连续片段，抽 94 帧做去背、轮廓清理、去水印、补脚、裁切后作为 3.13 秒动作循环（`assets/tomori/loop/`）；② 角色头像（`assets/tomori/tomori_head.*`）；③ 壁纸里的 2D 企鹅角色；④《说了再见》现成 AI 翻唱音频（`library/说了再见/`）；⑤ 视频画面上原版字幕，用于重排《说了再见》歌词（`library/说了再见/song.lrc`）。 |
| 处理方式 | 二创修改：抽帧、抠像、去背、去水印、补脚、放大、重排字幕/歌词、合成进壁纸等。 |

---

## 2. 现成「高松灯 AI 翻唱」10 首（音频 / 歌词来源）

曲库里带「（高松灯）」的 10 首现成 AI 翻唱，音频与翻唱版本均来自下列 B 站 UP 主的视频；本项目只做播放器与展示，**没有冒充原创**。原曲的著作权归各原唱 / 词曲作者 / 版权方所有。

| 翻唱曲目 | 原曲 / 原唱 / 词曲（公开资料） | 翻唱视频（BV / UP 主） | 本项目使用 |
| --- | --- | --- | --- |
| 说了再见 | 周杰伦（词：古小力、黄凌嘉；曲：周杰伦） | [BV1Mjgg6BEei](https://www.bilibili.com/video/BV1Mjgg6BEei/) ｜ 夏日枯竭中 | 音频、动画帧、歌词字幕、壁纸 |
| 夏天的风 | 温岚（词：天天；曲：周杰伦） | [BV1u9HA6JEuS](https://www.bilibili.com/video/BV1u9HA6JEuS/) ｜ 夏日枯竭中 | 音频、歌词 |
| 晴天 | 周杰伦（词曲：周杰伦） | [BV1ykC9BvERQ](https://www.bilibili.com/video/BV1ykC9BvERQ/) ｜ 炸裂小拉沢 | 音频、歌词 |
| 小幸运 | 田馥甄（词：徐世珍、吴辉福；曲：JerryC） | [BV1P1swzoEe8](https://www.bilibili.com/video/BV1P1swzoEe8/) ｜ 炸裂小拉沢 | 音频、歌词 |
| 海屿你 | 原唱：马也_Crabbit、Cole先生；公开资料词曲：Fanko / 冯思源（署名有不同说法，见备注） | [BV1PyRjBfEQW](https://www.bilibili.com/video/BV1PyRjBfEQW/) ｜ 长碕素世 | 音频、歌词（视频字幕重排） |
| 琵琶行 | 奇然、沈谧仁（词：白居易；曲：徒有琴） | [BV1ugjm6fEQN](https://www.bilibili.com/video/BV1ugjm6fEQN/) ｜ 长碕素世 | 音频、歌词 |
| 月半小夜曲 | 李克勤（词：向雪怀；曲：河合奈保子；原曲《ハーフムーン・セレナーデ》） | [BV1E4XMBHE1A](https://www.bilibili.com/video/BV1E4XMBHE1A/) ｜ Mrcower | 音频、歌词（视频字幕重排） |
| 出山 | 花粥、王胜娚（词曲：花粥） | [BV1FztG6VEEr](https://www.bilibili.com/video/BV1FztG6VEEr/) ｜ 无法访问em | 音频、歌词（视频字幕重排） |
| Never Gonna Give You Up | Rick Astley（词曲：Stock Aitken Waterman） | [BV1VEPxehEnU](https://www.bilibili.com/video/BV1VEPxehEnU/) ｜ 是梅莉不是网骗 | 音频、歌词 |
| Reason | 玉置成実（词：shungo.；曲：y@suo ohtani） | [BV1j7yAzeEBT](https://www.bilibili.com/video/BV1j7yAzeEBT/) ｜ DX战龙 | 音频、歌词 |

备注：

- 上表「原曲 / 词曲」来自百度百科、维基百科、官方唱片页等公开资料；**如有出入，以版权方信息为准**。
- 《海屿你》公开资料中词曲署名有 Fanko / 冯思源 等不同说法，且存在版权争议报道；本项目仅作非商业粉丝二创引用，不主张任何权利，以版权方 / 司法认定为准。
- 翻唱音频、视频画面版权归各 UP 主与原权利人所有；本项目仅在本地播放器中使用，**不在开源仓库中分发音频文件**（见 `开源发布说明.md` 与 `.gitignore`）。

---

## 3. 曲库里的原唱 / 参考素材（非现成高松灯版）

这些歌用于原唱对照或 RVC 音色特化（`voices/` 缓存），同样来自 B 站视频，版权归原唱 / 版权方与 UP 主所有：

| 曲目 | 来源视频（BV / UP 主） | 用途 |
| --- | --- | --- |
| 光年之外 | [BV1MY411y7Gf](https://www.bilibili.com/video/BV1MY411y7Gf/) ｜ 唯一8090（G.E.M. 邓紫棋 MV 修复） | 原唱对照 / RVC 特化源 |
| 道别是一件难事 | [BV1E34y1679J](https://www.bilibili.com/video/BV1E34y1679J/) ｜ 上海彩虹室内合唱团 | 原唱对照 / RVC 特化源 |
| 天后 | [BV1pmo4BsESu](https://www.bilibili.com/video/BV1pmo4BsESu/) ｜ 八十万刁民总教头（视频标注 SUNO V5.5；原唱：陈势安） | 原唱对照 / RVC 特化源 |
| 三百六十五里路 | [BV1awwZeyE4h](https://www.bilibili.com/video/BV1awwZeyE4h/) ｜ NoteLight | 原唱对照 / RVC 特化源 |
| 小幸运（原唱视频） | [BV1Ax4y16785](https://www.bilibili.com/video/BV1Ax4y16785/) ｜ OVQOWD | 原唱对照 |
| 晴天（原唱 MV） | [BV1uk4y1x7yJ](https://www.bilibili.com/video/BV1uk4y1x7yJ/) ｜ 烤鱼老椰 | 原唱对照 |
| Never Gonna Give You Up（官方 MV） | [BV1GJ411x7h7](https://www.bilibili.com/video/BV1GJ411x7h7/) ｜ 索尼音乐中国 | 原唱对照 |

---

## 4. RVC 歌声模型与音色转换工具

| 名称 | 来源 | 许可 / 说明 |
| --- | --- | --- |
| **TogetsuDo/tomori-rvc** | [huggingface.co/TogetsuDo/tomori-rvc](https://huggingface.co/TogetsuDo/tomori-rvc) | RVC v2 40k 高松灯歌声音色模型（`voices/tomori2/tomori.pth` + `tomori.index`）。模型版权归 TogetsuDo 所有；仅用于学习交流，具体许可见原仓库。 |
| **Wanlau/RVC_BanGDream** | [huggingface.co/Wanlau/RVC_BanGDream](https://huggingface.co/Wanlau/RVC_BanGDream) | 旧版备用模型（`voices/tomori/Tomori_v2.pth` + index）。仓库说明：仅供学习交流试用，不可用于非法用途。模型版权归 Wanlau 所有。 |
| **rvc-python** | [github.com/daswer123/rvc-python](https://github.com/daswer123/rvc-python)（PyPI `rvc-python 0.1.5`） | MIT；本项目 `voice_worker.py` 用它做 RVC 推理。 |
| **RVC-Project / Retrieval-based-Voice-Conversion-WebUI** | [github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI) | MIT；RVC 算法、基础模型（hubert_base、rmvpe 等）来源。 |
| **Demucs** | [github.com/adefossez/demucs](https://github.com/adefossez/demucs)（4.1.0，Meta / adefossez） | MIT；用于人声分离；权重缓存 `.torch_home/`。 |
| **fairseq** | [github.com/facebookresearch/fairseq](https://github.com/facebookresearch/fairseq)（0.12.2） | MIT；RVC / Hubert 依赖。 |
| PyTorch / torchaudio | [pytorch.org](https://pytorch.org/)（2.6.0+cu124） | BSD 风格许可；GPU 推理（CUDA 12.4）。 |
| 其它音频依赖 | faiss-cpu 1.7.3 (MIT)、librosa 0.11.0 (ISC)、soundfile 0.14.0 (BSD-3)、pydub 0.25.1 (MIT)、torchcrepe 0.0.24 (MIT)、pyworld 0.3.5 | 各自开源许可。 |

> 说明：`voices/` 里的 `.pth` / `.index` 模型权重没有随开源仓库分发（见 `.gitignore`）；如需使用请从以上模型仓库自行下载，并遵守模型作者的许可。

---

## 5. 歌词与文本来源

- **网易云音乐**（公开搜索 / 歌词接口）：`晴天`、`小幸运`、`Never Gonna Give You Up`、`Reason`、`琵琶行`、`夏天的风` 的初始 LRC 来自网易云音乐公开接口；已过滤制作人员名单并对时间轴做小幅偏移。歌词版权归原词曲作者 / 版权方所有。
- **B 站视频画面字幕**（OCR / 人工转写 + 时间轴校正）：
  - 《说了再见》— 来自 BV1Mjgg6BEei 画面字幕（逐句提取并人工校对，51 句）；
  - 《月半小夜曲》— 来自 BV1E4XMBHE1A 画面字幕；
  - 《海屿你》— 来自 BV1PyRjBfEQW 画面字幕；
  - 《出山》— 来自 BV1FztG6VEEr 画面字幕（按 DJ 版实际分行/重复整理）。
- **《雨爱》**（用于「低模小屋」系列壁纸的字幕）：原唱 **杨丞琳**；词：Wonderful；曲：金大洲；版权归原权利人所有。
- 其余歌词出处见 §2、§3 各表；所有歌词仅用于桌宠显示与壁纸文字排版，非商业用途，如版权方要求会移除。

---

## 6. 桌面壁纸素材（`wallpapers/`，18 张 × 3 版）

壁纸由本项目排版制作，但包含以下第三方素材，版权归原作者 / 权利人所有：

### 6.1 第一组：风景演唱壁纸（01–08）

**4K 动漫风景背景**：来自壁纸聚合站 [uhdpaper.com](https://www.uhdpaper.com/)；原画作者/版权方为各原画师与制作公司，uhdpaper 为转载/聚合站，本项目未能确认每张原画的原始作者。仅用于个人非商业壁纸；**如你是原作者希望删除，请联系**。

| 背景文件名（下载时） | uhdpaper 原图直链 | 用到的壁纸 |
| --- | --- | --- |
| s4 | `https://img.uhdpaper.com/wallpaper/sunset-beach-sky-clouds-scenery-anime-art-654@0@f` | 01、06 |
| n1 | `https://img.uhdpaper.com/wallpaper/starry-night-sky-clouds-anime-art-scenery-9@0@j` | 02 |
| c2 | `https://img.uhdpaper.com/wallpaper/sunrise-cherry-blossom-rice-field-anime-scenery-5@0@h` | 03、08 |
| c3 | `https://img.uhdpaper.com/wallpaper/japanese-castle-cherry-blossom-raining-anime-art-412@0@h` | 04 |
| s1 | `https://img.uhdpaper.com/wallpaper/sunset-sea-anime-scenery-sky-clouds-222@5@i` | 05 |
| n2 | `https://img.uhdpaper.com/wallpaper/starry-stars-night-sky-anime-scenery-650@0@f` | 07 |

- 角色抠像：来自 BV1Mjgg6BEei（见 §1）。
- 音符、星屑、樱瓣、暗角、地面阴影、标题与歌词排版：本项目用 Python（Pillow）绘制/排版。
- **字体**（Windows 系统字体，未随项目分发字体文件）：华文楷体（STKAITI）、华文行楷（STXINGKA）、微软雅黑、等线、幼圆、Georgia、Segoe UI Symbol。字体版权归各字体厂商所有；若将壁纸用于商业用途，请自行取得字体授权。

### 6.2 第二组：劣质建模小屋子（09–18）

- **画面来源**：B 站 **时崎狂徒《🐧祈雨🐧》** — [BV1K41xzSEXZ](https://www.bilibili.com/video/BV1K41xzSEXZ/)。其中包含 3D 高松灯模型、低模 3D 小屋子/场景、动画与歌词字幕等；视频画面、3D 模型与场景版权归 **时崎狂徒** 及原作者/权利人所有。
- 使用到的画面时间点：

| 原视频时间 | 画面内容 | 做成的壁纸 |
| --- | --- | --- |
| 00:04（4.0s） | 客厅（紫沙发） | 16 原片·客厅 |
| 00:48（48.0s） | 餐桌（苹果/香蕉/香炉） | 10 纯背景·餐桌、14 企鹅·餐桌 |
| 01:04（64.0s） | 绿墙房间（书柜/木门/五斗柜/垃圾桶） | 17 原片·绿墙房间 |
| 01:27（86.8s） | 门厅 | 12 纯背景·门厅 |
| 03:10（190.0s） | 教室窗边 | 18 原片·教室 |
| 03:29（209.5s） | 走廊 | 09 纯背景·走廊、13 企鹅·走廊 |
| 04:05（245.0s） | 雨夜小屋外景 | 11 纯背景·雨夜、15 企鹅·雨夜 |

- 处理方式：裁成 16:10、裁掉原视频水印与原字幕、轻微锐化 / 胶片颗粒 / 暗角；重排标题与字幕（用《雨爱》歌词）；「企鹅版」把 §1 抠出的 2D 小企鹅合成进空房间；「原片版」保留视频里的 3D 高松灯并重排字幕。
- **建议**：如果要公开投稿 / 发布壁纸包，请先联系 UP 主 时崎狂徒 取得授权（至少注明出处与 BV 号，不商用、不二次售卖）；若权利人要求会删除。
- 字幕《雨爱》版权归原权利人（见 §5）。

---

## 7. 开源软件与工具

| 工具 / 库 | 版本 | 许可 | 用途 |
| --- | --- | --- | --- |
| Python | 3.12（主程序）/ 3.10（RVC 环境） | PSF | 运行环境 |
| PySide6 / Qt（含 QtMultimedia） | 6.12.1 | LGPLv3 / GPLv3 | 桌面窗口、播放、界面 |
| Pillow | 13.0.0 | HPND | 预览 GIF、壁纸合成、光标绘制、OCR 采样 |
| NumPy / SciPy | 2.5.5 / 1.17.1 | BSD-3 | 数值处理 |
| OpenCV (opencv-python-headless) | 5.1.0.95 | Apache-2.0 | 顶点/轮廓处理（素材脚本） |
| rembg | 2.0.92 | MIT | 抠像（`isnet-anime` 模型） |
| isnet-anime（SkyTNT/anime-segmentation） | ONNX | 见原仓库 | 动漫角色分割模型；经 rembg release 下载 |
| onnxruntime | 1.32.0 | MIT | 运行分割 / OCR 模型 |
| RapidOCR（rapidocr-onnxruntime） | 1.4.4 | Apache-2.0 | 视频字幕 OCR（低模小屋 / 歌词对齐；含 PaddleOCR 模型，Apache-2.0） |
| yt-dlp | 2026.07.04 | Unlicense | 从 B 站下载音频/视频 |
| FFmpeg（ffmpeg 9.0-full_build，gyan.dev） | 9.0 | LGPL/GPL（取决于构建） | 转码、混音、变声、抽帧 |
| rvc-python | 0.1.5 | MIT | RVC 推理 |
| fairseq / Demucs | 0.12.2 / 4.1.0 | MIT | RVC 依赖 / 人声分离 |
| PyTorch / torchaudio | 2.6.0+cu124 | BSD 风格 | GPU 推理 |
| faiss-cpu / librosa / soundfile / pydub / torchcrepe / pyworld | 见上 | MIT / ISC / BSD-3 / MIT / MIT / MIT | 音频处理 |

- 平台接口：B 站公开页面/接口（导入歌曲、参考画面与字幕）；网易云音乐公开搜索/歌词接口；均只做个人学习、非商业使用，请遵守平台条款，不要大规模抓取或二次分发。
- 本项目的代码部分以 MIT 许可开源（`LICENSE`）；以上第三方软件/模型/素材不适用 MIT，遵循各自许可。

---

## 8. 开源仓库说明（重要）

- **不随仓库分发**（`.gitignore` 已默认排除）：
  - 虚拟环境与缓存：`.venv/`、`.venv-rvc/`、`.uvpython/`、`.torch_home/`、`__pycache__/` 等；
  - 第三方音频与模型：`library/*/song.*`、`voices/*/*.pth`、`*.index`、`*.npy`、`*.m4a` 等；
  - 本地状态与处理中间文件：`state.json`、`.anim_work/`、临时目录。
- **保留在仓库中**（已在本文档注明出处；如担心版权可自行删除）：
  - 全部 Python 代码、`assets/cursors/`（本项目原创光标）、`wallpapers/`（18 张 × 3 版）、`assets/tomori/`（角色动画帧/头像）、`preview.gif` 与截图、`library/*/meta.json`（仅元数据，用于展示曲目列表）。
- 如果你已取得某些素材作者的授权，可以删掉 `.gitignore` 里对应行后再提交。
- 建议在仓库 About 里写明：**非官方同人 / 非商业 / 代码 MIT / 素材版权归原作者 / 侵删**，并附上 `CREDITS.md` 链接。

---

## 9. 联系方式与删除请求

- GitHub：[@Sukiyakiou](https://github.com/Sukiyakiou) ｜ 项目：[Interesting-ideas / tomori-pet-player](https://github.com/Sukiyakiou/Interesting-ideas/tree/main/tomori-pet-player)
- B 站：_[填你的 B 站昵称/UID]_
- 邮箱：_[可选：填你的联系邮箱]_

如你是素材（视频/翻唱/模型/画面/字体/音乐）的权利人，不希望被使用，请通过以上方式联系，我会尽快删除对应内容并停止分发。感谢所有原作者与 UP 主带来的作品。
